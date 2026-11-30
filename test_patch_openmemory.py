from __future__ import annotations

import sys
from pathlib import Path

import pytest

import patch_openmemory

CATEGORIZATION = '''from openai import OpenAI

openai_client = OpenAI()


def get_categories_for_memory(memory: str):
    try:
        completion = openai_client.chat.completions.with_response_format(
            response_format=MemoryCategories
        ).create(
            model="gpt-4o-mini",
            messages=messages,
            temperature=0
        )
        return completion
    except Exception:
        raise
'''

MCP_SERVER = '''async def list_memories() -> str:
    memories = memory_client.get_all(user_id=uid)
    return memories
'''

LIST_CALL = "get_all(user_id=uid, limit={})"


def _app(tmp_path: Path) -> Path:
    app = tmp_path / "app"
    (app / "utils").mkdir(parents=True)
    (app / "utils" / "categorization.py").write_text(
        CATEGORIZATION, encoding="utf-8"
    )
    (app / "mcp_server.py").write_text(MCP_SERVER, encoding="utf-8")
    return app


def test_patch_fixes_categories_call(tmp_path: Path) -> None:
    app = _app(tmp_path)
    assert patch_openmemory.main(["patch", str(app)]) == 0
    source = (app / "utils" / "categorization.py").read_text(encoding="utf-8")
    assert "with_response_format" not in source
    assert "openai_client.beta.chat.completions.parse(" in source
    assert "response_format=MemoryCategories," in source
    assert 'model="gpt-4o-mini"' in source
    assert "temperature=0," in source


def test_patch_raises_list_limit(tmp_path: Path) -> None:
    app = _app(tmp_path)
    assert patch_openmemory.main(["patch", str(app)]) == 0
    source = (app / "mcp_server.py").read_text(encoding="utf-8")
    want = LIST_CALL.format(patch_openmemory.LIST_LIMIT)
    assert want in source
    assert patch_openmemory.LIST_LIMIT > 100


def test_second_run_fails_so_changed_base_image_is_noticed(
    tmp_path: Path,
) -> None:
    app = _app(tmp_path)
    assert patch_openmemory.main(["patch", str(app)]) == 0
    assert patch_openmemory.main(["patch", str(app)]) == 1


def test_changed_upstream_code_fails(tmp_path: Path) -> None:
    app = _app(tmp_path)
    (app / "mcp_server.py").write_text(
        "async def list_memories():\n    pass\n", encoding="utf-8"
    )
    assert patch_openmemory.main(["patch", str(app)]) == 1


def test_missing_file_fails(tmp_path: Path) -> None:
    app = _app(tmp_path)
    (app / "mcp_server.py").unlink()
    assert patch_openmemory.main(["patch", str(app)]) == 1


if __name__ == "__main__":
    sys.exit(pytest.main([__file__, "-q"]))
