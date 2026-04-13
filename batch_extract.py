import argparse
import logging
import subprocess
import sys
import traceback
from pathlib import Path


DEFAULT_KEY = "38757621acf82"
DEFAULT_KEY_LENGTH = "131"
SUPPORTED_ARCHIVE_SUFFIX = "_info.psb.m"


def configure_logging(log_path: Path) -> None:
    log_path.parent.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s",
        handlers=[
            logging.FileHandler(log_path, encoding="utf-8"),
            logging.StreamHandler(sys.stdout),
        ],
    )


def select_folder_gui() -> Path | None:
    try:
        import tkinter as tk
        from tkinter import filedialog
    except Exception:
        return None

    root = tk.Tk()
    root.withdraw()
    root.attributes("-topmost", True)
    folder = filedialog.askdirectory(title="Select Source Folder")
    root.destroy()
    return Path(folder) if folder else None


def ensure_readable_dir(path: Path) -> None:
    if not path.exists():
        raise FileNotFoundError(f"Source folder not found: {path}")
    if not path.is_dir():
        raise NotADirectoryError(f"Source path is not a directory: {path}")
    try:
        next(path.iterdir(), None)
    except PermissionError as exc:
        raise PermissionError(f"Permission denied reading source folder: {path}") from exc


def ensure_writable_dir(path: Path) -> None:
    path.mkdir(parents=True, exist_ok=True)
    probe = path / ".write_test"
    try:
        probe.write_text("ok", encoding="utf-8")
        probe.unlink()
    except PermissionError as exc:
        raise PermissionError(f"Permission denied writing output folder: {path}") from exc


def run_command(cmd: list[str], cwd: Path | None = None) -> None:
    logging.info("Running: %s", " ".join(f'"{c}"' if " " in c else c for c in cmd))
    result = subprocess.run(cmd, cwd=str(cwd) if cwd else None, check=False)
    if result.returncode != 0:
        raise RuntimeError(f"Command failed with exit code {result.returncode}: {' '.join(cmd)}")


def is_image_archive_dir(path: Path) -> bool:
    name = path.name.lower()
    return name == "image" or name.startswith("image_")


def is_script_archive_dir(path: Path) -> bool:
    name = path.name.lower()
    return name == "script" or name.startswith("script_")


def root_dir() -> Path:
    return Path(__file__).resolve().parent


def freemote_dir() -> Path:
    preferred = root_dir() / "tool" / "freemote"
    if preferred.exists():
        return preferred
    return root_dir() / "tools" / "freemote"


def psb_decompile_exe() -> Path:
    exe = freemote_dir() / "PsbDecompile.exe"
    if not exe.exists():
        raise FileNotFoundError(f"Missing tool: {exe}")
    return exe


def archive_output_dir(source_root: Path, file_path: Path, out_root: Path) -> Path:
    rel_parent = file_path.parent.relative_to(source_root)
    return out_root / source_root.name / rel_parent / file_path.name


def dump_output_dir(source_root: Path, file_path: Path, out_root: Path, suffix: str) -> Path:
    rel_parent = file_path.parent.relative_to(source_root)
    return out_root / source_root.name / rel_parent / f"{file_path.name}{suffix}"


def extract_archive(source_root: Path, info_file: Path, out_root: Path, key: str, key_length: str) -> Path:
    out_dir = archive_output_dir(source_root, info_file, out_root)
    ensure_writable_dir(out_dir)
    cmd = [
        str(psb_decompile_exe()),
        "info-psb",
        "-k",
        key,
        "-l",
        str(key_length),
        "-o",
        str(out_dir),
        str(info_file),
    ]
    run_command(cmd)
    return out_dir


def extract_image_folder(input_dir: Path, output_dir: Path) -> None:
    ensure_writable_dir(output_dir)
    image_files = sorted(input_dir.rglob("*.psb.m"))
    if not image_files:
        image_files = sorted(input_dir.rglob("*.psb"))
    for idx, file_path in enumerate(image_files, 1):
        logging.info("Image extract [%s/%s]: %s", idx, len(image_files), file_path.name)
        cmd = [str(psb_decompile_exe()), "image", "-o", str(output_dir), str(file_path)]
        run_command(cmd)


def decode_psb_file(file_path: Path, output_dir: Path) -> None:
    ensure_writable_dir(output_dir)
    cmd = [str(psb_decompile_exe()), "-o", str(output_dir), str(file_path)]
    run_command(cmd)


def dump_sqir_file(dumper: Path, file_path: Path, output_base: Path) -> None:
    txt_out = output_base / f"{file_path.name}.txt"
    json_out = output_base / f"{file_path.name}.json"
    ensure_writable_dir(output_base)
    cmd = [
        sys.executable,
        str(dumper),
        str(file_path),
        "-o",
        str(txt_out),
        "--json",
        str(json_out),
    ]
    run_command(cmd)


def process_script_folder(input_dir: Path, output_dir: Path) -> None:
    dumper = root_dir() / "dump_nut_bytecode.py"
    if not dumper.exists():
        raise FileNotFoundError(f"Missing helper script: {dumper}")
    files = sorted(input_dir.rglob("*.nut.m"))
    for idx, file_path in enumerate(files, 1):
        logging.info("Bytecode dump [%s/%s]: %s", idx, len(files), file_path.name)
        rel_parent = file_path.parent.relative_to(input_dir)
        dump_sqir_file(dumper, file_path, output_dir / rel_parent)


def process_decoded_files(extracted_root: Path) -> None:
    decoded_root = extracted_root / "__decoded"
    image_root = extracted_root / "__images"
    script_root = extracted_root / "__script_dump"

    candidates = [
        p for p in extracted_root.rglob("*")
        if p.is_file()
        and "__decoded" not in p.parts
        and "__images" not in p.parts
        and "__script_dump" not in p.parts
        and (
            p.name.lower().endswith(".psb.m")
            or p.name.lower().endswith(".psb")
            or p.name.lower().endswith(".txt.m")
        )
    ]

    for idx, file_path in enumerate(candidates, 1):
        logging.info("Secondary decode [%s/%s]: %s", idx, len(candidates), file_path)
        rel_parent = file_path.parent.relative_to(extracted_root)
        safe_name = file_path.name.replace(":", "_")

        if file_path.name.lower().endswith(".nut.m"):
            dump_sqir_file(root_dir() / "dump_nut_bytecode.py", file_path, script_root / rel_parent)
            continue

        target_dir = decoded_root / rel_parent / safe_name
        decode_psb_file(file_path, target_dir)

        if is_image_archive_dir(file_path.parent):
            extract_image_folder(file_path.parent, image_root)


def summarize_directory(path: Path) -> dict[str, int]:
    files = sum(1 for p in path.rglob("*") if p.is_file())
    dirs = sum(1 for p in path.rglob("*") if p.is_dir())
    return {"files": files, "dirs": dirs}


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Batch extraction toolchain for M2/PSB resources. Select a source folder and extract into the local out directory."
    )
    parser.add_argument("source", nargs="?", help="Source folder. If omitted, a folder picker is used when available.")
    parser.add_argument("--key", default=DEFAULT_KEY, help="Archive key prefix.")
    parser.add_argument("--key-length", default=DEFAULT_KEY_LENGTH, help="Archive key length.")
    args = parser.parse_args()

    selected = Path(args.source).resolve() if args.source else select_folder_gui()
    if not selected:
        print("No source folder selected.", file=sys.stderr)
        return 1

    out_root = root_dir() / "out"
    log_path = root_dir() / "logs" / f"{selected.name}.log"
    configure_logging(log_path)

    logging.info("Source folder: %s", selected)
    logging.info("Output root: %s", out_root)

    try:
        ensure_readable_dir(selected)
        ensure_writable_dir(out_root)

        archive_files = sorted(selected.rglob(f"*{SUPPORTED_ARCHIVE_SUFFIX}"))
        if not archive_files:
            raise FileNotFoundError(f"No {SUPPORTED_ARCHIVE_SUFFIX} files found under {selected}")

        extracted_dirs: list[Path] = []
        failures: list[tuple[Path, str]] = []

        for idx, info_file in enumerate(archive_files, 1):
            logging.info("Archive [%s/%s]: %s", idx, len(archive_files), info_file)
            try:
                out_dir = extract_archive(selected, info_file, out_root, args.key, args.key_length)
                extracted_dirs.append(out_dir)
                stats = summarize_directory(out_dir)
                logging.info("Archive extracted: %s (files=%s, dirs=%s)", out_dir, stats["files"], stats["dirs"])
            except Exception as exc:
                failures.append((info_file, str(exc)))
                logging.exception("Archive extraction failed: %s", info_file)

        for extracted in extracted_dirs:
            nested_dirs = [p for p in extracted.iterdir() if p.is_dir()]
            for nested in nested_dirs:
                try:
                    if is_image_archive_dir(nested):
                        img_out = extracted / "__images"
                        logging.info("Secondary image extraction: %s -> %s", nested, img_out)
                        extract_image_folder(nested, img_out)
                    elif is_script_archive_dir(nested):
                        script_out = extracted / "__script_dump"
                        logging.info("Secondary script dump: %s -> %s", nested, script_out)
                        process_script_folder(nested, script_out)
                except Exception as exc:
                    failures.append((nested, str(exc)))
                    logging.exception("Secondary processing failed: %s", nested)

            try:
                process_decoded_files(extracted)
            except Exception as exc:
                failures.append((extracted, str(exc)))
                logging.exception("Recursive decode failed: %s", extracted)

        if failures:
            logging.warning("Completed with %s failure(s). See log for details.", len(failures))
            for path, message in failures:
                logging.warning("Failed: %s | %s", path, message)
            return 2

        logging.info("Completed successfully.")
        return 0
    except (FileNotFoundError, NotADirectoryError, PermissionError) as exc:
        logging.error(str(exc))
        return 1
    except Exception:
        logging.error("Unexpected failure.\n%s", traceback.format_exc())
        return 1


if __name__ == "__main__":
    sys.exit(main())
