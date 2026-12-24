"""Build the native kernels' library (core/native/src -> core/native/lib/<platform>/).

    python tools/build/build_native.py            # compile with zig cc, copy the library into core/native/lib
    python tools/build/build_native.py --check    # is each committed library built from the current sources?

The library embeds the hash of the sources, flags and ABI it was built from (core/native.source_hash); the loader
refuses one whose hash is not the checkout's, so after changing a source run this and commit the library. zig is
local.ini's `zig` (or ZIG, or zig on the PATH). Its work and cache go to
<work_dir>/native; only the library is copied into the checkout.
"""

import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from core import native  # noqa: E402
from core.app import local_config  # noqa: E402


def build(zig: Path, work: Path) -> list[Path]:
    """Compile the library for every target into the checkout; returns the files written."""
    digest = native.source_hash()
    sources = [str(path) for path in native.source_files() if path.suffix == ".c"]
    cache = work / "cache"
    env = {**os.environ, "ZIG_GLOBAL_CACHE_DIR": str(cache), "ZIG_LOCAL_CACHE_DIR": str(cache)}
    written = []
    for tag, (target, cpu) in native.TARGETS.items():
        folder = work / tag
        folder.mkdir(parents=True, exist_ok=True)
        built = folder / native.FILES[tag]
        command = [str(zig), "cc", "-target", target, f"-mcpu={cpu}", *native.FLAGS,
                   f'-DHF_SOURCE_HASH="{digest}"', "-o", str(built), *sources]
        result = subprocess.run(command, env=env, capture_output=True, text=True)
        if result.returncode:
            raise SystemExit(f"zig cc failed for {tag}:\n{result.stdout}{result.stderr}")
        if native.embedded_hash(built) != digest:
            raise SystemExit(f"{built} does not hold the source hash")
        destination = native.library_path(tag)
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(built, destination)
        written.append(destination)
    return written


def stale() -> list[str]:
    """The targets whose committed library is missing or built from other sources."""
    digest = native.source_hash()
    return [tag for tag in native.TARGETS if native.embedded_hash(native.library_path(tag)) != digest]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--check", action="store_true", help="only check the committed libraries against the sources")
    args = parser.parse_args()
    if args.check:
        old = stale()
        if old:
            raise SystemExit(f"stale native library ({', '.join(old)}): run python tools/build/build_native.py")
        print("native libraries match their sources")
        return
    zig = local_config.zig()
    if zig is None:
        raise SystemExit("zig not found: winget install zig.zig --version 0.17.0, then "
                         "python tools/build/setup_local.py --detect")
    for path in build(zig, local_config.load().work_dir / "native"):
        print(f"wrote {path.relative_to(ROOT).as_posix()}")


if __name__ == "__main__":
    main()
