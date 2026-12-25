from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=BACKEND_DIR / ".env", extra="ignore")

    aws_profile: str | None = None
    aws_region: str = "ap-northeast-1"
    model_fast: str = "mistral.mistral-large-3-675b-instruct"
    model_smart: str = "mistral.mistral-large-3-675b-instruct"
    polly_voice: str = "Seoyeon"
    polly_voice_b: str = "Jihye"  # second speaker in dialogues

    azure_speech_key: str = ""
    azure_speech_region: str = "koreacentral"

    level: str = "TOPIK 1-2 (basic)"
    data_dir: Path = BACKEND_DIR / "data"

    @property
    def audio_dir(self) -> Path:
        return self.data_dir / "audio"


settings = Settings()
settings.audio_dir.mkdir(parents=True, exist_ok=True)
