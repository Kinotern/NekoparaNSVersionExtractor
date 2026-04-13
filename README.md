# 111tixihua Batch Extraction Toolkit

## Purpose

This toolkit consolidates the existing extraction workflow into one deployable folder.

It supports:

- selecting a source folder
- extracting all `*_info.psb.m` archives into `out`
- preserving relative folder relationships from the source folder
- creating one output subdirectory per original archive file
- secondary processing for extracted image PSBs and script bytecode when detected
- logging and basic error handling for missing files and permission failures

## Folder Layout

- `batch_extract.py`: main entry point
- `run_batch_extract.bat`: Windows launcher
- `dump_nut_bytecode.py`: SQIR/Squirrel bytecode dumper
- `tools/freemote`: bundled FreeMote toolchain
- `out`: extraction output root
- `logs`: run logs

## How To Run

### Option 1: folder picker

Double-click:

- `run_batch_extract.bat`

If no path argument is passed, the tool tries to open a folder picker.

### Option 2: command line

```cmd
python C:\Users\Kino\Desktop\nsp\111tixihua\batch_extract.py C:\Users\Kino\Desktop\nsp\base_romfs
```

## Output Rules

If the selected source folder is:

- `C:\Users\Kino\Desktop\nsp\base_romfs`

and the tool finds:

- `C:\Users\Kino\Desktop\nsp\base_romfs\image_info.psb.m`

the primary extraction output is written to:

- `C:\Users\Kino\Desktop\nsp\111tixihua\out\base_romfs\image_info.psb.m`

This keeps:

- the source folder identity
- the original relative path
- one dedicated output folder per original archive file

Secondary outputs are created inside that archive folder:

- `__images`
- `__script_dump`

## Error Handling

The tool stops cleanly for:

- missing source folders
- source path not being a directory
- missing bundled tools
- permission denied on source reads
- permission denied on output writes

All failures are written to:

- `logs\<source-folder-name>.log`

## Notes

- Primary archive extraction requires matching `*_body.bin` files beside the `*_info.psb.m` files.
- Secondary image extraction runs only for extracted archive folders named like `image`.
- Secondary script dumping runs only for extracted archive folders named like `script`.
- If some archives fail while others succeed, the process returns a non-zero exit code and logs the failed items.
