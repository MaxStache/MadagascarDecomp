import argparse
import os
import subprocess
import sys
from pathlib import Path
import threading
import time
from watchdog.observers import Observer
from watchdog.events import RegexMatchingEventHandler

from tools.build.util import BuildError, say

__version__ = "1.1.0"

IS_WINDOWS = sys.platform == "win32"

ROOT = Path(__file__).resolve().parent
BUILD_DIR = ROOT / "src" / "console" / "game_framework" / "win32" / "bin" / "Win32 D3D Release"
GAME_EXE = BUILD_DIR / "Game.exe"
VENV = ROOT / ".venv"
TOTAL = 8244

WINE_BIN = Path.home() / "Applications" / "Wine Staging.app" / "Contents" / "Resources" / "wine" / "bin"


class CMDWatchHandler(RegexMatchingEventHandler):
    """Only records that something changed; cmd_watch does the actual check.

    A single save fires several events (created + modified + modified ...), and
    running the check inside the handler queued one full build per event.
    """

    def __init__(self) -> None:
        super().__init__(
            regexes=[r".*\.(c|cpp|h|hpp|inl|vcproj)$"],
            # ignore anything inside any "bin" directory, at any depth
            ignore_regexes=[r"(^|.*[/\\])bin([/\\].*)?$"],
            ignore_directories=True,
        )
        self.lock = threading.Lock()
        self.last_event = 0.0  # monotonic time of the latest change, 0 = none pending
        self.changed: set[str] = set()

    def on_any_event(self, event):
        if event.event_type not in ("created", "modified", "deleted", "moved"):
            return
        with self.lock:
            self.changed.add(os.fsdecode(event.dest_path or event.src_path))
            self.last_event = time.monotonic()

    def take_if_settled(self, quiet: float) -> set[str] | None:
        """Return the changed paths once no event arrived for `quiet` seconds."""
        with self.lock:
            if not self.last_event or time.monotonic() - self.last_event < quiet:
                return None
            changed, self.changed, self.last_event = self.changed, set(), 0.0
            return changed


# ---------- environment ----------
def wine_env() -> dict[str, str]:
    env = os.environ.copy()
    env["PATH"] = f"{WINE_BIN}{os.pathsep}{env.get('PATH', '')}"
    env.setdefault("WINEPREFIX", str(Path.home() / ".wine-vs2003"))
    env.setdefault("WINEDEBUG", "-all")
    return env


def run_env() -> dict[str, str] | None:
    return None if IS_WINDOWS else wine_env()


def venv_tool(name: str) -> Path:
    if IS_WINDOWS:
        return VENV / "Scripts" / f"{name}.exe"
    return VENV / "bin" / name


# ---------- build ----------
def build_defines(args: argparse.Namespace) -> list[str]:
    defines = ["WITH_AUDIO"]

    if args.no_audio:
        defines.remove("WITH_AUDIO")

    if args.release:
        return defines

    
    if not args.no_console:
        defines.append("DECOMP_ENABLE_CONSOLE")
    if not args.no_window:
        defines.append("DECOMP_DEBUG_WINDOWED")

    return defines


def do_build(args: argparse.Namespace) -> Path | None:
    defines = build_defines(args)

    if IS_WINDOWS:
        from tools.build.cli import build

        try:
            output = build({"configuration": "D3D Release","pdb": True, "keep_unused": True, "define": defines})
        except BuildError as e:
            say(f"error: {e}", "red")
            return None
        return Path(output) if output else None

    cmd = [str(ROOT / "build-wine.sh"), "--pdb", "--keep-unused"]
    for d in defines:
        cmd += ["--define", d]
    if subprocess.call(cmd, cwd=ROOT) != 0:
        return None
    return GAME_EXE


def run_exe(exe: Path) -> int:
    cmd = [str(exe)] if IS_WINDOWS else [str(WINE_BIN / "wine"), str(exe)]
    p = subprocess.Popen(
        cmd,
        cwd=exe.parent,
        env=run_env(),
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
    )
    assert p.stdout

    for line in p.stdout:
        sys.stdout.buffer.write(line)
        sys.stdout.flush()
    return p.wait()


# ---------- commands ----------
def cmd_build(args: argparse.Namespace) -> int:
    output = do_build(args)
    if output is None:
        return 1
    if args.run:
        return run_exe(output)
    return 0

def cmd_watch(args: argparse.Namespace) -> int:
    cmd_check(args)

    path = "./src"  # folder to watch
    handler = CMDWatchHandler()
    observer = Observer()
    observer.schedule(handler, path, recursive=True)
    observer.start()
    print(f"Watching {path} ... Ctrl+C to stop")
    try:
        while True:
            time.sleep(0.2)
            changed = handler.take_if_settled(quiet=0.5)
            if not changed:
                continue
            for p in sorted(changed):
                print(f"Changed: {p}")
            # Saves made while this runs are collected and trigger exactly one more check.
            cmd_check(args)
            print(f"Watching {path} ... Ctrl+C to stop")
    except KeyboardInterrupt:
        observer.stop()
    observer.join()

    return 0

def cmd_check(args: argparse.Namespace) -> int:
    reccmp = venv_tool("reccmp-reccmp")
    if not reccmp.exists():
        say(f"No reccmp in {VENV}. Run: python -m venv .venv && pip install reccmp (inside the venv)", "red")
        return 1
    if not (ROOT / "reccmp-user.yml").exists():
        say("No reccmp-user.yml - see the setup note at the top of reccmp-check.py.", "red")
        return 1

    build_out = None
    if not args.no_build:
        say("BUILDING...", "cyan")
        build_out = do_build(args)
        if build_out is None:
            say("BUILD FAILED - skipping reccmp.", "red")
            return 1

    env = run_env()
    # reccmp CLI plus our extra matching passes (tools/reccmpHooks).
    hooked = [str(venv_tool("python")), str(ROOT / "tools" / "reccmpHooks")]
    say("CHECKING...", "cyan")
    if args.address:
        cmd = [*hooked, "reccmp", "--target", "GAME", "--verbose", args.address]
    else:
        cmd = [*hooked, "reccmp", "--target", "GAME", "--total", str(TOTAL), "--nolib", "--html", str(ROOT / "report.html")]
    rc = subprocess.call(cmd, cwd=BUILD_DIR, env=env)

    if args.vtable:
        say("CHECKING VTABLES...", "cyan")
        rc = subprocess.call([*hooked, "vtable", "--target", "GAME"], cwd=BUILD_DIR, env=env) or rc

    if args.run:
        if build_out:
            run_exe(build_out)
        else:
            say("SKIPPING RUN BECAUSE BUILD WAS SKIPPED, RUN EXE MANUALLY", "red")

    return rc


# ---------- parser ----------
def add_define_args(p: argparse.ArgumentParser) -> None:
    p.add_argument(
        "--release",
        action="store_true",
        help="build without the debug defines (DECOMP_ENABLE_CONSOLE, DECOMP_DEBUG_WINDOWED)",
    )
    p.add_argument("--no-console", action="store_true", help="don't define DECOMP_ENABLE_CONSOLE")
    p.add_argument("--no-window", action="store_true", help="don't define DECOMP_DEBUG_WINDOWED")
    p.add_argument("--no-audio", action="store_true", help="don't define WITH_AUDIO")


def add_check_args(p):
    p.add_argument("address", nargs="?", help="show a verbose asm diff for this address, e.g. 0x464ef0")
    p.add_argument("--vtable", action="store_true", help="also check vtables")
    p.add_argument("--no-build", action="store_true", help="skip the build, just compare")
    p.add_argument("--run", action="store_true", help="run the built executable on success")
    add_define_args(p)

def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="reccmp-check",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")

    sub = parser.add_subparsers(dest="command", required=True, metavar="COMMAND")

    p_check = sub.add_parser(
        "check",
        help="(default) build, then compare against the original with reccmp",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    add_check_args(p_check)
    p_check.set_defaults(func=cmd_check)

    p_watch = sub.add_parser(
        "watch",
        help="Wait for modification of files, then: build, then compare against the original with reccmp",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    add_check_args(p_watch)
    p_watch.set_defaults(func=cmd_watch)


    p_build = sub.add_parser(
        "build",
        help="build with --pdb --keep-unused and the debug defines",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    add_define_args(p_build)
    p_build.add_argument("--run", action="store_true", help="run the built executable on success")
    p_build.set_defaults(func=cmd_build)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    argv = sys.argv[1:] if argv is None else list(argv)

    if not argv or argv[0] not in ("check", "watch", "build", "-h", "--help", "--version"):
        argv = ["build" if "--run" in argv else "check", *argv]
    args = parser.parse_args(argv)

    try:
        return args.func(args)
    except KeyboardInterrupt:
        return 130


if __name__ == "__main__":
    sys.exit(main())
