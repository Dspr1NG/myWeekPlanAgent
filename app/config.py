from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv


PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_ENV_FILE = PROJECT_ROOT / ".env"
DEFAULT_ANTHROPIC_BASE_URL = "https://api.minimaxi.com/anthropic"
DEFAULT_MINIMAX_MODEL = "MiniMax-M2.7"
DEFAULT_AMAP_BASE_URL = "https://restapi.amap.com"


@dataclass(frozen=True)
class Settings:
    anthropic_base_url: str
    anthropic_api_key: str = field(repr=False)
    minimax_model: str
    amap_base_url: str
    amap_key: str = field(repr=False)

    @property
    def anthropic_api_key_configured(self) -> bool:
        return bool(self.anthropic_api_key)

    @property
    def amap_key_configured(self) -> bool:
        return bool(self.amap_key)


def load_settings() -> Settings:
    env_file = os.getenv("MY_WEEK_PLAN_AGENT_ENV_FILE")
    if env_file is None:
        load_dotenv(DEFAULT_ENV_FILE, override=False)
    elif env_file:
        load_dotenv(env_file, override=False)

    return Settings(
        anthropic_base_url=os.getenv("ANTHROPIC_BASE_URL", DEFAULT_ANTHROPIC_BASE_URL),
        anthropic_api_key=os.getenv("ANTHROPIC_API_KEY", ""),
        minimax_model=os.getenv("MINIMAX_MODEL", DEFAULT_MINIMAX_MODEL),
        amap_base_url=os.getenv("AMAP_BASE_URL", DEFAULT_AMAP_BASE_URL),
        amap_key=os.getenv("AMAP_KEY", ""),
    )
