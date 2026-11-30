"""Fix two bugs in the OpenMemory MCP server of mem0/openmemory-mcp.

1. utils/categorization.py calls ``chat.completions.with_response_format``,
   which does not exist in openai 1.88.0. Use ``beta.chat.completions.parse``.
2. mcp_server.py ``list_memories`` calls ``get_all`` with mem0's default
   limit of 100. Pass a higher limit.

Usage: python patch_openmemory.py [app directory]
Default app directory: /usr/src/openmemory/app
Exits non-zero unless every expected snippet is found exactly once, so a
Docker build fails loudly when the upstream image changes.
"""

from __future__ import annotations

import sys
from pathlib import Path

DEFAULT_APP = Path("/usr/src/openmemory/app")
LIST_LIMIT = 1000

OLD_CATEGORIES = (
    "        completion = openai_client.chat.completions."
    "with_response_format(\n"
    "            response_format=MemoryCategories\n"
    "        ).create(\n"
    '            model="gpt-4o-mini",\n'
    "            messages=messages,\n"
    "            temperature=0\n"
    "        )"
)

OLD_LIST = "memories = memory_client.get_all(user_id=uid)"
NEW_LIST = (
    f"memories = memory_client.get_all(user_id=uid, limit={LIST_LIMIT})"
)

EDITS = [
    (
        "utils/categorization.py",
        OLD_CATEGORIES,
        """        completion = openai_client.beta.chat.completions.parse(
            model="gpt-4o-mini",
            messages=messages,
            temperature=0,
            response_format=MemoryCategories,
        )""",
    ),
    (
        "mcp_server.py",
        OLD_LIST,
        NEW_LIST,
    ),
]


def patch(app_dir: Path) -> list[str]:
    """Apply every edit. Returns a list of problems (empty on success)."""
    problems = []
    for relative, old, new in EDITS:
        path = app_dir / relative
        if not path.exists():
            problems.append(f"missing file {path}")
            continue
        source = path.read_text(encoding="utf-8")
        count = source.count(old)
        if count != 1:
            problems.append(f"expected 1 match in {path}, found {count}")
            continue
        path.write_text(source.replace(old, new), encoding="utf-8")
    return problems


def main(argv: list[str]) -> int:
    app_dir = Path(argv[1]) if len(argv) > 1 else DEFAULT_APP
    problems = patch(app_dir)
    if problems:
        for problem in problems:
            print("openmemory-tz: " + problem, file=sys.stderr)
        return 1
    print(f"openmemory-tz: patched OpenMemory app in {app_dir}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
