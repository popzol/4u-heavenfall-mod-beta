"""Build the song kernel's WebAssembly module (core/native/src/song*.c -> editions/beta/overlay/web/song.wasm), which
makes the player's songs on the web page.

    python tools/build/build_song_wasm.py            # compile with zig cc, write the module into the checkout
    python tools/build/build_song_wasm.py --check    # was the committed module built from the current sources?

The C is the native library's, unchanged, with its flags; core/native/web/song_memory.c is its malloc. The module asks
its host for nothing (no imports) and holds, in a custom section, the hash of what it was built from. zig is found, and
its cache kept, as in tools/build/build_native.py.
"""

import argparse
import hashlib
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from core import native  # noqa: E402
from core.app import local_config  # noqa: E402

MODULE = ROOT / "editions" / "beta" / "overlay" / "web" / "song.wasm"
MEMORY = ROOT / "core" / "native" / "web" / "song_memory.c"
UNITS = ("song.c", "song_adpcm.c", "song_fft.c", "song_loop.c", "song_resample.c")
HEADERS = ("hf_song.h", "heavenfall_native.h", "song_internal.h")
EXPORTS = ("malloc", "hf_song_room", "hf_song_make")
FLAGS = ("-target", "wasm32-wasi", "-mexec-model=reactor", *(flag for flag in native.FLAGS if flag != "-shared"),
         *(f"-Wl,--export={name}" for name in EXPORTS))
SECTION = b"heavenfall-source"


def source_hash() -> str:
    """sha256 of the sources (line ends made LF) and the flags."""
    digest = hashlib.sha256(" ".join(FLAGS).encode())
    for path in [MEMORY, *(native.SOURCES / name for name in (*UNITS, *HEADERS))]:
        digest.update(path.name.encode() + b"\0" + path.read_bytes().replace(b"\r\n", b"\n") + b"\0")
    return digest.hexdigest()


def _section(digest: str) -> bytes:
    """The custom section that ends the module: its id (0), its size, its name with its length, the hash. Both lengths
    are under 128, one byte each."""
    body = bytes([len(SECTION)]) + SECTION + digest.encode()
    assert len(body) < 128
    return bytes([0, len(body)]) + body


def is_current(module: Path = MODULE) -> bool:
    return module.is_file() and module.read_bytes().endswith(_section(source_hash()))


def build(zig: Path, work: Path) -> Path:
    """Compile the module into the checkout; returns its path."""
    cache = work / "cache"
    env = {**os.environ, "ZIG_GLOBAL_CACHE_DIR": str(cache), "ZIG_LOCAL_CACHE_DIR": str(cache)}
    built = work / "wasm" / MODULE.name
    built.parent.mkdir(parents=True, exist_ok=True)
    command = [str(zig), "cc", *FLAGS, f"-I{native.SOURCES}", "-o", str(built), str(MEMORY),
               *(str(native.SOURCES / name) for name in UNITS)]
    result = subprocess.run(command, env=env, capture_output=True, text=True)
    if result.returncode:
        raise SystemExit(f"zig cc failed:\n{result.stdout}{result.stderr}")
    MODULE.write_bytes(built.read_bytes() + _section(source_hash()))
    return MODULE


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--check", action="store_true", help="only check the committed module against the sources")
    args = parser.parse_args()
    if args.check:
        if not is_current():
            raise SystemExit("stale song module: run python tools/build/build_song_wasm.py")
        print("the song module matches its sources")
        return
    zig = local_config.zig()
    if zig is None:
        raise SystemExit("zig not found: winget install zig.zig --version 0.17.0, then "
                         "python tools/build/setup_local.py --detect")
    print(f"wrote {build(zig, local_config.load().work_dir / 'native').relative_to(ROOT).as_posix()}")


if __name__ == "__main__":
    main()
