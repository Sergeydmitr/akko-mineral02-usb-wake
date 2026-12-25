# A6 · Local build instructions for coding agents

Help the user build from their own factory backup. Reply in the user's language. This workflow ends with local verification. It does not authorize device access, flashing, publishing or uploading dumps.

## 1. Identify the input

- Ask for the local path to the original wired Akko Mineral 02 REV0009 backup if missing. Leave the original untouched. Work in a fresh local copy of this repository. Keep all firmware files out of Git, chat, cloud tools and logs.
- Require a raw 262144-byte BIN. A HEX file, a partial read, a previously patched keyboard or another revision is a different input. The reference USB descriptor at offset `0x1163E` reports VID/PID `342D:E4DB` and bcdDevice `0009`. These identifiers alone cannot prove compatibility.
- Compare the input against the reference hash before copying. If two independent reads are available, require them to match. Never pad, truncate, or rewrite the input to force a match.

Run the following from the fresh project root in PowerShell. Replace the placeholder with the supplied path.

```powershell
$ErrorActionPreference = 'Stop'
$src = Get-Item -LiteralPath '<local path>'
$factory = '16af4ed9986adb00383764feffc9811d402231def8a475699d4268f3f383e0b7'
$inputHash = (Get-FileHash -Algorithm SHA256 -LiteralPath $src.FullName).Hash
if ($src.Length -ne 262144 -or $inputHash -ne $factory) {
    throw "Unsupported input ($($src.Length) bytes, SHA-256 $inputHash)"
}
$stock = Join-Path $PWD 'Akko-Mineral02-REV0009-256KiB.bin'
if (Test-Path -LiteralPath $stock) { throw 'Use a clean project copy' }
Copy-Item -LiteralPath $src.FullName -Destination $stock
```

## 2. Build only on an exact match

Use Zig 0.14.1 and Python with the pinned dependencies in requirements.txt. Prefer a local virtual environment. With dependencies already installed, the build needs no network. Keep Python assertions enabled. Do not use an optimized interpreter or weaken any checks.

```powershell
$zig = (Get-Command zig -CommandType Application).Source
if ((& $zig version) -ne '0.14.1') { throw 'Expected Zig 0.14.1' }
python -m venv .venv
if ($LASTEXITCODE) { throw 'venv failed' }
$py = (Resolve-Path .\.venv\Scripts\python.exe).Path
& $py -m pip install -r requirements.txt
if ($LASTEXITCODE) { throw 'Dependency installation failed' }
.\build6.ps1 $zig $py
if ($LASTEXITCODE) { throw 'Build or tests failed' }
```

The script compiles the hooks and payload, applies the patch in memory and runs a6_test.py and a6_boot.py. An output file can exist before the boot checks finish. Reject the result if either test fails.

## 3. Verify the result

```powershell
$out = Get-Item -LiteralPath '.\Akko-REV0009-A6-Stock-USB.bin'
$hash = (Get-FileHash -Algorithm SHA256 -LiteralPath $out.FullName).Hash
if ($out.Length -ne 262144 -or $hash -ne '86a800a83acbf388c647915985ebeac63df3239bde60d799ca3aa82ef6cc3937') {
    throw "Unexpected A6 output $hash"
}
if ((Get-FileHash -LiteralPath $src.FullName).Hash -ne $factory) { throw 'Source changed' }
```

- Expect 459 emulation checks, five boot cases per image, a 988-byte payload and 920 changed bytes. The only permitted offsets are `0x35F0–0x35F3`, `0x41DA–0x41DD` and `0x12400–0x127DB` inclusive. The vector table must match the input.
- Report the local output path, sizes, both hashes, test results and any discrepancies. Distinguish this full backup-sized output from the shorter release BIN. Neither emulation nor a matching checksum proves that hardware wake will work.
- Warn about possible loss of settings or device failure. Do not issue flash commands. Preserve the original backup.

## 4. If the dump differs

Stop the standard build and report the observed size and hash. Do not replace the expected digest, disable assertions, copy the reference hooks into an unknown image or recommend the release BIN. Different hashes alone cannot identify the reason.

If the user requests a port, start with a read-only comparison against a trusted local reference when available. Identify differing regions, distinguish code from settings using evidence, and check the vector table, instruction boundaries, branch targets, RAM addresses, clock and USB registers, interrupt masks, and space for the payload. Review the assumptions in a6.c, a6_hooks.S and a6.ld. A region of zeros alone is insufficient proof of free space. Document unresolved assumptions before proposing changes.

For a verified new revision, use a separate target with its own expected input, original instruction bytes, allowed ranges and regression tests. Preserve all unrelated bytes from the user's image. Keep the REV0009 checks intact. Never present an unverified port as compatible.

## Кратко для русскоязычного пользователя

Укажите путь к локальной копии заводского дампа. Ассистент должен сверить размер и SHA-256, собрать образ в отдельной папке и показать результаты тестов. Если хеш отличается, сначала нужен анализ совместимости. Не подменяйте хеш в тестах. Сборка не включает запись в клавиатуру.
