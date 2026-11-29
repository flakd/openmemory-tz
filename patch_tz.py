"""Make mem0's memory timestamps use a configurable time zone instead of US/Pacific.

mem0ai 0.1.x (the version bundled in the mem0/openmemory-mcp image) stamps
created_at / updated_at with ``datetime.now(pytz.timezone("US/Pacific"))``.
This script rewrites those calls in the installed package to use
``MEM0_TIMEZONE``, then ``TZ``, then UTC. Invalid names fall back to UTC
instead of failing the write.

Usage: python patch_tz.py [site-packages/mem0 directory]
Exits non-zero if nothing was patched or any US/Pacific call is left, so a
Docker build fails loudly when the upstream image changes.
"""

from __future__ import annotations

import sys
from pathlib import Path

HARDCODED = 'pytz.timezone("US/Pacific")'
REPLACEMENT = "_mem0_configured_tz()"
TARGETS = ("memory/main.py", "vector_stores/redis.py")
HELPER = '''

def _mem0_configured_tz():  # added by openmemory-tz
    """Time zone for memory timestamps: MEM0_TIMEZONE, then TZ, then UTC."""
    import os

    import pytz

    for name in (os.environ.get("MEM0_TIMEZONE"), os.environ.get("TZ")):
        if name:
            try:
                return pytz.timezone(name)
            except pytz.UnknownTimeZoneError:
                pass
    return pytz.utc
'''


def patch(package_dir: Path) -> int:
    """Patch every target file under package_dir. Returns the number of calls replaced."""
    replaced = 0
    for relative in TARGETS:
        path = package_dir / relative
        if not path.exists():
            continue
        source = path.read_text(encoding="utf-8")
        count = source.count(HARDCODED)
        if count == 0 or "_mem0_configured_tz" in source:
            continue
        path.write_text(source.replace(HARDCODED, REPLACEMENT) + HELPER, encoding="utf-8")
        replaced += count
    return replaced


def remaining(package_dir: Path) -> list[str]:
    return [
        str(path)
        for path in package_dir.rglob("*.py")
        if HARDCODED in path.read_text(encoding="utf-8", errors="replace")
    ]


def main(argv: list[str]) -> int:
    if len(argv) > 1:
        package_dir = Path(argv[1])
    else:
        import mem0

        package_dir = Path(mem0.__file__).parent
    replaced = patch(package_dir)
    left = remaining(package_dir)
    print(f"openmemory-tz: replaced {replaced} US/Pacific call(s) in {package_dir}")
    if left:
        print("openmemory-tz: still hardcoded in: " + ", ".join(left), file=sys.stderr)
        return 1
    if replaced == 0:
        print("openmemory-tz: nothing to patch (already patched or upstream changed)", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
