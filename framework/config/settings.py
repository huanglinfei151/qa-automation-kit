"""配置加载：config/config.yaml + 环境变量覆盖。

设计要点
--------
1. 单一入口 get_settings()，带缓存，全项目共享一份配置；
2. 环境变量优先级高于 YAML，便于 CI 与本地调试临时改地址；
3. 找不到配置文件时直接抛错，不允许静默使用默认值（避免"跑错环境"）。
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import yaml

# .../qa-automation-kit/  (settings.py -> config -> framework -> root)
ROOT: Path = Path(__file__).resolve().parents[2]
CONFIG_FILE: Path = ROOT / "config" / "config.yaml"


def _as_bool(value: str) -> bool:
    return str(value).strip().lower() in {"1", "true", "yes", "y", "on"}


@dataclass(frozen=True)
class Settings:
    """不可变配置对象，用例中只读使用。"""

    env: str
    api_base_url: str
    ui_base_url: str
    username: str
    password: str
    timeout: int
    browser: str
    headless: bool
    log_level: str
    data_dir: Path
    reports_dir: Path

    def describe(self) -> str:
        return (
            f"env={self.env} api={self.api_base_url} ui={self.ui_base_url} "
            f"browser={self.browser} headless={self.headless}"
        )


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    if not CONFIG_FILE.exists():
        raise FileNotFoundError(f"配置文件不存在：{CONFIG_FILE}")

    raw = yaml.safe_load(CONFIG_FILE.read_text(encoding="utf-8")) or {}
    env_name = os.getenv("QA_ENV") or raw.get("default_env", "mock")
    envs = raw.get("environments") or {}
    if env_name not in envs:
        raise KeyError(f"环境 '{env_name}' 未在 config.yaml 中定义，可选：{list(envs)}")
    env_cfg = envs[env_name]

    return Settings(
        env=env_name,
        api_base_url=os.getenv("QA_API_BASE_URL", env_cfg.get("api_base_url", "")),
        ui_base_url=os.getenv("QA_UI_BASE_URL", env_cfg.get("ui_base_url", "")),
        username=os.getenv("QA_USERNAME", env_cfg.get("username", "")),
        password=os.getenv("QA_PASSWORD", env_cfg.get("password", "")),
        timeout=int(os.getenv("QA_TIMEOUT", raw.get("timeout", 15))),
        browser=os.getenv("QA_BROWSER", raw.get("browser", "chromium")),
        headless=_as_bool(os.getenv("QA_HEADLESS", str(raw.get("headless", True)))),
        log_level=str(raw.get("log_level", "INFO")).upper(),
        data_dir=ROOT / "data",
        reports_dir=ROOT / "reports",
    )
