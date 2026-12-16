
import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv
from hindsight_client import Hindsight
from groq import Groq


PROJECT_DIRECTORY = Path(__file__).resolve().parent
ENV_FILE = PROJECT_DIRECTORY / ".env"

BANK_ID = "pulseloop-feedback"


@dataclass(frozen=True)
class Settings:
    hindsight_api_key: str
    hindsight_api_url: str
    groq_api_key: str


def get_settings() -> Settings:
    load_dotenv(dotenv_path=ENV_FILE, override=False)

    missing = []
    hindsight_api_key = os.getenv("HINDSIGHT_API_KEY")
    groq_api_key = os.getenv("GROQ_API_KEY")

    if not hindsight_api_key:
        missing.append("HINDSIGHT_API_KEY")

    if not groq_api_key:
        missing.append("GROQ_API_KEY")

    if missing:
        raise ValueError(
            "Missing settings in .env: " + ", ".join(missing)
        )

    return Settings(
        hindsight_api_key=hindsight_api_key,
        hindsight_api_url=os.getenv(
            "HINDSIGHT_API_URL",
            "https://api.hindsight.ai",
        ),
        groq_api_key=groq_api_key,
    )


def check_configuration() -> Settings:
    return get_settings()


def get_hindsight_client():
    settings = get_settings()
    return Hindsight(
        base_url=settings.hindsight_api_url,
        api_key=settings.hindsight_api_key,
    )


def get_groq_client():
    settings = get_settings()
    return Groq(api_key=settings.groq_api_key)
