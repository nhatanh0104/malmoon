# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

Single-user app for everyday conversational Korean (listening and speaking first): FastAPI + SQLite in `backend/` (Python 3.12, managed with `uv`), React + Vite + TypeScript in `frontend/`. There is no auth or multi-user support.

## Commands

Backend (run from `backend/`):
```bash
uv run uvicorn app.main:app --reload --port 8000
uv run pytest
uv run pytest tests/test_core.py::test_streak     # single test
uv run python -m evals.tips_eval                  # pronunciation tips against word lists, no cloud calls
uv run python -m evals.tutor_eval test 3          # tutor corrections, 120 billable calls; tune prompts on `dev`, not `test`
uv run python -m app.scripts.check_services       # live smoke test of Bedrock, Polly, Transcribe, Azure (makes real, billable calls)
```

Frontend (run from `frontend/`; no test suite):
```bash
npm install
npm run dev       # http://localhost:5173, proxies /api to 127.0.0.1:8000
npm run build     # type-checks (tsc -b), then builds
npm run lint      # oxlint
```

Config lives in `backend/.env` (template: `.env.example`), loaded by `app/config.py`. AWS credentials come from the normal `~/.aws` chain via `AWS_PROFILE`; `iam-policy.json` is the policy that user needs. The tests need no credentials: they cover pure functions, plus API tests on an in-memory SQLite DB. Don't enter `TestClient` as a context manager there, since startup touches the real DB.

## Architecture

`app/routers/` handles HTTP and persistence; `app/services/` holds cloud calls and pure logic and never touches the DB.

**LLM (`services/llm.py`)**: all model calls go through the Bedrock Converse API, so any Converse-compatible model works by changing `MODEL_FAST` / `MODEL_SMART`; keep this code model-agnostic. Structured output is prompt-based: `ask_json` puts a Pydantic model's JSON Schema in the system prompt, validates the reply, and retries once. `Field(description=...)` on those models is therefore prompt text. `settings.level` is injected into every content/tutor prompt.

**Lessons**: dialogues, simplified news articles (from RSS) and weak-sound drills all share the `LessonBody` shape (`services/content.py`), stored as a JSON column on `Lesson`; fields added later (`spoken`, `questions`) are missing from older rows. `GET /api/lessons/today` generates and saves a lesson if none exists for the day (article on Sundays, falling back to dialogue), so a GET can trigger an LLM call.

**Pronunciation loop**, spanning several files:
1. `frontend/src/audio.ts` converts the browser recording to 16 kHz mono 16-bit PCM WAV, the format both speech services take. All other voice input uses the same path, but goes to `services/transcribe.py`: Amazon Transcribe streaming over a hand-rolled WebSocket client, because boto3 has none and AWS's Python streaming SDKs are unmaintained or in preview. To avoid a wait, `frontend/src/live.ts` streams the mic to `/api/speech/live` during recording and passes the transcript along as `heard`/`text`. This is only a head start: if it fails (or in Firefox, which can't do it), the endpoints transcribe the uploaded WAV.
2. `services/speech.py` runs Azure assessment, which is optional. With no key or a rejected one it raises `AzureUnavailable`, and the router falls back to `services/match.py` (share of words Transcribe understood) until restart. `Attempt.method` records which was used; the two scales must not be averaged together. Azure's ko-KR results have scores but empty syllable/phoneme labels, so `_label_units` recovers them by decomposing the Hangul into jamo, only when counts match; otherwise scoring falls back to word level.
3. `routers/pronunciation.py` saves an `Attempt` plus a `Mistake` row for each result of `speech.weak_units` (Azure only), with tips from `services/tips.py`.
4. `routers/stats.py` aggregates `Mistake` rows into weak units, which `POST /api/stats/drill` turns into a new `drill` lesson. The frontend shows it by passing it from Progress to the Lesson tab through `App.tsx` state.

**Hand-written language facts**: the LLM proved unreliable at explaining Korean (wrong contraction origins, wrong phonetics, mixed-up speaker roles), so these are fixed data or rules: `reductions.py` (contractions), `sounds.py` (written → spoken, by the 표준 발음법 rules plus a word list for unpredictable compounds) and `tips.py` (pronunciation tips built on it), `phrases.py`, `quick_prompts.py`, `missions.py`. The LLM only writes sentences around them and judges replies. Keep it that way when adding content. A phrase's `ko` is its flashcard key.

**Daily plan** (`routers/home.py`): computed from attempts, chat messages and the `Activity` table, which logs finished exercises that have no table of their own (its `score` unit depends on `kind`).

**Tutor**: the reply and the grammar check (`tutor.check`) are two parallel LLM calls; asked for both at once, the model "corrected" most good sentences. The full chat history is resent each turn (to the reply only). Chats open with a canned assistant message, so `routers/tutor.py` prepends a placeholder user turn because the history must start with the user. A correction is stored on the *user's* message, not the reply. In missions the model reports `goals_done` each turn; the router accumulates them so goals never un-complete.

**TTS**: Polly MP3s are cached in `data/audio/`, keyed by a hash of voice, speed and cleaned text. Voice `a`/`b` maps to `POLLY_VOICE`/`POLLY_VOICE_B`; speeds are generated by Polly, not stretched in the browser. `tts.spoken` cleans the text first. Changing the SSML or engine in `tts.py` does not invalidate existing files.

**Frontend**: tabs are plain state in `App.tsx`, with no router or state library. Each tab is a "subway line": `[data-line]` in `index.css` sets `--line`, which components use for their accent colour. All audio goes through `play()` in `util.ts`, which uses one long-lived `AudioContext`, stops the previous clip and resolves false when interrupted. `src/api.ts` is the hand-written API client, and its types must be kept in sync with the backend models by hand.

## Gotchas

- Migrations are minimal: `create_all` adds new tables but never alters existing ones. A new column on an existing table must also be added to `ADDED_COLUMNS` in `db.py`. `backend/data/korean.db` holds the user's real practice history.
- `created_at` timestamps are UTC, while lesson days, due dates and streaks use the local date. Convert with `models.local_day`.
- `LLMError`, `SpeechError` and boto errors are mapped to 502 with a `detail` string in `main.py`, which the frontend displays. Raise these from services rather than `HTTPException`.
