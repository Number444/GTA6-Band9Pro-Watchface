#!/usr/bin/env python3
"""
Modular offline build pipeline for Xiaomi Smart Band 9 Pro (DeviceType=367, 336x480)
watchfaces using EasyFace Gen2 Compiler (Compiler.exe).
"""
from __future__ import annotations

import argparse
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
COMPILER = ROOT / "toolchain" / "EasyFace_Gen2_CompilerV451" / "Compiler.exe"
TMP_DIR = ROOT / "toolchain" / "_tmp"
DEFAULT_FACE_ID = "1461256429"


def compile_fprj(fprj_path: Path, out_dir: Path | None = None, out_name: str | None = None, face_id: str = DEFAULT_FACE_ID) -> tuple[Path, Path]:
    fprj_path = fprj_path.resolve()
    if not fprj_path.is_file():
        raise FileNotFoundError(f".fprj not found: {fprj_path}")
    if not COMPILER.is_file():
        raise FileNotFoundError(f"Compiler.exe not found: {COMPILER}")

    project_dir = fprj_path.parent
    out_dir = (out_dir or (project_dir / "output")).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    # Compiler.exe expects <project_dir>\output to exist when writing .info metadata.
    compiler_out_dir = (project_dir / "output").resolve()
    compiler_out_dir.mkdir(parents=True, exist_ok=True)
    TMP_DIR.mkdir(parents=True, exist_ok=True)

    stem = fprj_path.stem
    out_name = out_name or f"{stem}.bin"
    if not out_name.endswith(".bin"):
        out_name += ".bin"

    env = os.environ.copy()
    env["TEMP"] = str(TMP_DIR)
    env["TMP"] = str(TMP_DIR)

    log_path = out_dir / f"{stem}_compile.log"
    # Redirect stdout/stderr to a file so any background adb.exe child spawned by
    # Compiler.exe does not hold a pipe handle open after Compiler.exe exits.
    with open(log_path, "w", encoding="utf-8", errors="replace") as logf:
        proc = subprocess.run(
            [str(COMPILER), "-b", str(fprj_path), str(compiler_out_dir), out_name, str(face_id)],
            cwd=str(COMPILER.parent),
            env=env,
            stdin=subprocess.DEVNULL,
            stdout=logf,
            stderr=subprocess.STDOUT,
            timeout=120,
        )

    # Clean up adb.exe daemon if Compiler.exe started one during emulator upload check
    subprocess.run(
        ["taskkill", "/F", "/IM", "adb.exe"],
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )

    log_text = log_path.read_text(encoding="utf-8", errors="replace")
    print(log_text, end="")

    if proc.returncode != 0 or "Errors:" in log_text:
        raise RuntimeError(f"Compilation failed (rc={proc.returncode}). See {log_path}")

    compiled_bin = compiler_out_dir / out_name
    compiled_info = compiler_out_dir / f"{Path(out_name).stem}.info"
    if not compiled_bin.is_file() or compiled_bin.stat().st_size == 0:
        raise RuntimeError(f"Expected .bin output missing or empty: {compiled_bin}")

    bin_path = out_dir / out_name
    info_path = out_dir / f"{Path(out_name).stem}.info"
    if compiler_out_dir != out_dir:
        import shutil
        shutil.copy2(compiled_bin, bin_path)
        if compiled_info.is_file():
            shutil.copy2(compiled_info, info_path)

    return bin_path, info_path


def main() -> int:
    ap = argparse.ArgumentParser(description="Compile Mi Band 9 Pro .fprj project to .bin")
    ap.add_argument(
        "fprj",
        nargs="?",
        default=str(ROOT / "smoke" / "GTA6_Smoke.fprj"),
        help="Path to .fprj project file (default: smoke/GTA6_Smoke.fprj)",
    )
    ap.add_argument("-o", "--output-dir", default=None, help="Output directory (default: <project>/output)")
    ap.add_argument("-n", "--name", default=None, help="Output .bin filename (default: <fprj_stem>.bin)")
    ap.add_argument("--id", default=DEFAULT_FACE_ID, help=f"Face ID (default: {DEFAULT_FACE_ID})")
    args = ap.parse_args()

    out_dir = Path(args.output_dir) if args.output_dir else None
    bin_path, info_path = compile_fprj(Path(args.fprj), out_dir=out_dir, out_name=args.name, face_id=args.id)
    print(f"[OK] Built {bin_path} ({bin_path.stat().st_size} bytes)")
    if info_path.is_file():
        print(f"[OK] Info: {info_path.read_text(encoding='utf-8', errors='replace').strip()}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
