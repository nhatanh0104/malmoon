"""LLM calls via the Amazon Bedrock Converse API (model-agnostic: Nova, Mistral, Llama, Qwen, ...)."""

import json
import re
from functools import lru_cache
from typing import Literal, TypeVar

import boto3
from pydantic import BaseModel, ValidationError

from app.config import settings

T = TypeVar("T", bound=BaseModel)
Tier = Literal["fast", "smart"]


class LLMError(RuntimeError):
    pass


@lru_cache
def client():
    return boto3.Session(profile_name=settings.aws_profile, region_name=settings.aws_region).client("bedrock-runtime")


def _model(tier: Tier) -> str:
    return settings.model_fast if tier == "fast" else settings.model_smart


def _to_converse(messages: list[dict]) -> list[dict]:
    return [{"role": m["role"], "content": [{"text": m["content"]}]} for m in messages]


def ask(
    messages: list[dict],
    system: str,
    tier: Tier = "fast",
    max_tokens: int = 4000,
    temperature: float = 0.7,
) -> str:
    resp = client().converse(
        modelId=_model(tier),
        system=[{"text": system}],
        messages=_to_converse(messages),
        inferenceConfig={"maxTokens": max_tokens, "temperature": temperature},
    )
    if resp["stopReason"] in ("guardrail_intervened", "content_filtered"):
        raise LLMError("Model declined the request")
    blocks = resp["output"]["message"]["content"]
    text = "".join(b.get("text", "") for b in blocks).strip()
    if not text:
        raise LLMError(f"Empty response (stopReason={resp['stopReason']})")
    return text


def extract_json(text: str) -> dict:
    """Pull the first JSON object out of a reply (tolerates ```json fences / stray prose)."""
    fenced = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", text, re.S)
    candidate = fenced.group(1) if fenced else text[text.find("{") : text.rfind("}") + 1]
    return json.loads(candidate)


def _unwrap(data: dict, schema: type[BaseModel]) -> dict:
    """The model sometimes copies the schema's shape and nests its answer under "properties"."""
    inner = data.get("properties")
    return inner if isinstance(inner, dict) and "properties" not in schema.model_fields else data


def ask_json(
    prompt: str,
    schema: type[T],
    system: str,
    tier: Tier = "fast",
    history: list[dict] | None = None,
    temperature: float = 0.7,
) -> T:
    """Ask for JSON matching `schema`; one repair retry if parsing/validation fails."""
    shape = json.dumps(schema.model_json_schema(), ensure_ascii=False)
    sys = f"{system}\n\nRespond with ONLY one JSON object matching this JSON Schema, no prose:\n{shape}"
    messages = [*(history or []), {"role": "user", "content": prompt}]
    text = ask(messages, sys, tier, temperature=temperature)
    try:
        return schema.model_validate(_unwrap(extract_json(text), schema))
    except (ValueError, ValidationError) as e:
        retry = [
            *messages,
            {"role": "assistant", "content": text},
            {"role": "user", "content": f"That was not valid JSON for the schema ({e}). Reply with only the corrected JSON object."},
        ]
        text = ask(retry, sys, tier, temperature=0)
        try:
            return schema.model_validate(_unwrap(extract_json(text), schema))
        except (ValueError, ValidationError) as e2:
            raise LLMError(f"Could not get valid JSON: {e2}") from e2
