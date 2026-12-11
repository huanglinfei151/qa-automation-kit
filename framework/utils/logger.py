"""统一日志：控制台 + reports/logs/run.log 双写。

Windows 控制台默认 GBK，中文日志会抛 UnicodeEncodeError，
这里强制把 stdout/stderr 切成 UTF-8，保证跨平台输出一致。
"""

from __future__ import annotations

import logging
import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[2]
_FMT = "%(asctime)s | %(levelname)-7s | %(name)-12s | %(message)s"
_DATE = "%Y-%m-%d %H:%M:%S"
_configured = False


def _force_utf8() -> None:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]
        except Exception:  # noqa: BLE001 - 已被重定向的流无法 reconfigure，忽略
            pass


def _configure() -> None:
    global _configured
    if _configured:
        return

    _force_utf8()
    formatter = logging.Formatter(_FMT, _DATE)

    root = logging.getLogger("qa")
    root.setLevel(logging.INFO)
    root.propagate = False

    console = logging.StreamHandler(sys.stdout)
    console.setFormatter(formatter)
    root.addHandler(console)

    log_dir = _ROOT / "reports" / "logs"
    log_dir.mkdir(parents=True, exist_ok=True)
    file_handler = logging.FileHandler(log_dir / "run.log", encoding="utf-8")
    file_handler.setFormatter(formatter)
    root.addHandler(file_handler)

    _configured = True


def get_logger(name: str = "qa") -> logging.Logger:
    """获取统一格式的 logger，name 自动挂在 qa.* 命名空间下。"""
    _configure()
    full_name = name if name.startswith("qa") else f"qa.{name}"
    return logging.getLogger(full_name)
