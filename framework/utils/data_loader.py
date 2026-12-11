"""数据驱动：从 data/ 目录加载 YAML 用例数据。

用法：
    cases = load_cases("api/login_cases.yaml")
    @pytest.mark.parametrize("case", cases, ids=case_id)
    def test_xxx(case): ...

YAML 结构支持两种写法：
    cases:            # 推荐，带 key
      - id: xxx
        ...
    或者直接是列表：
    - id: xxx
"""

from __future__ import annotations

from typing import Any

import yaml

from framework.config import get_settings


def load_cases(relative_path: str, key: str = "cases") -> list[dict[str, Any]]:
    path = get_settings().data_dir / relative_path
    if not path.exists():
        raise FileNotFoundError(f"用例数据文件不存在：{path}")

    raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    if isinstance(raw, dict):
        raw = raw.get(key)
    if not isinstance(raw, list) or not raw:
        raise ValueError(f"用例数据为空或格式不正确：{path}（需要非空列表，或含 '{key}' 键的映射）")
    return raw


def case_id(case: dict[str, Any]) -> str:
    """pytest 用例 ID：优先 id，其次 title，最后兜底。"""
    return str(case.get("id") or case.get("title") or "case")
