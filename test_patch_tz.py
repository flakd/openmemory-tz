from __future__ import annotations

import importlib.util
import sys
from datetime import datetime
from pathlib import Path

import pytest

import patch_tz

pytz = pytest.importorskip("pytz")

MAIN = '''import pytz
from datetime import datetime


def created():
    return datetime.now(pytz.timezone("US/Pacific")).isoformat()


def updated():
    return datetime.now(pytz.timezone("US/Pacific")).isoformat()
'''


def _package(tmp_path: Path) -> Path:
    pkg = tmp_path / "mem0"
    (pkg / "memory").mkdir(parents=True)
    (pkg / "memory" / "main.py").write_text(MAIN, encoding="utf-8")
    return pkg


def _load(path: Path):
    spec = importlib.util.spec_from_file_location(f"patched_{id(path)}", path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_patch_replaces_every_call_and_reports_success(tmp_path: Path) -> None:
    pkg = _package(tmp_path)
    assert patch_tz.main(["patch_tz", str(pkg)]) == 0
    source = (pkg / "memory" / "main.py").read_text(encoding="utf-8")
    assert "US/Pacific" not in source
    assert source.count("datetime.now(_mem0_configured_tz())") == 2


def test_second_run_fails_so_a_changed_base_image_is_noticed(
    tmp_path: Path,
) -> None:
    pkg = _package(tmp_path)
    assert patch_tz.main(["patch_tz", str(pkg)]) == 0
    assert patch_tz.main(["patch_tz", str(pkg)]) == 1


@pytest.mark.parametrize(
    ("env", "expected"),
    [
        (
            {"MEM0_TIMEZONE": "America/New_York", "TZ": "Asia/Tokyo"},
            "America/New_York",
        ),
        ({"TZ": "America/New_York"}, "America/New_York"),
        ({}, "UTC"),
        ({"MEM0_TIMEZONE": "Not/AZone"}, "UTC"),
        ({"MEM0_TIMEZONE": "Not/AZone", "TZ": "Europe/Paris"}, "Europe/Paris"),
    ],
)
def test_timestamps_use_the_configured_zone(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    env: dict[str, str],
    expected: str,
) -> None:
    pkg = _package(tmp_path)
    patch_tz.patch(pkg)
    for name in ("MEM0_TIMEZONE", "TZ"):
        monkeypatch.delenv(name, raising=False)
    for name, value in env.items():
        monkeypatch.setenv(name, value)
    module = _load(pkg / "memory" / "main.py")
    stamp = datetime.fromisoformat(module.created())
    want = datetime.now(pytz.timezone(expected)).utcoffset()
    assert stamp.utcoffset() == want


def test_missing_targets_fail(tmp_path: Path) -> None:
    (tmp_path / "mem0").mkdir()
    assert patch_tz.main(["patch_tz", str(tmp_path / "mem0")]) == 1


if __name__ == "__main__":
    sys.exit(pytest.main([__file__, "-q"]))
