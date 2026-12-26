"""python tools/reccmpHooks {reccmp,vtable} [reccmp args...]"""

import importlib
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from reccmpHooks import install  # noqa: E402

TOOLS = {"reccmp": "reccmp.tools.asmcmp", "vtable": "reccmp.tools.vtable"}


def main() -> int:
    if len(sys.argv) < 2 or sys.argv[1] not in TOOLS:
        print(f"usage: python tools/reccmpHooks {{{','.join(TOOLS)}}} [reccmp args...]", file=sys.stderr)
        return 2

    install()
    tool = sys.argv[1]
    sys.argv = [f"reccmp-{tool}", *sys.argv[2:]]
    return importlib.import_module(TOOLS[tool]).main()


if __name__ == "__main__":
    sys.exit(main())
