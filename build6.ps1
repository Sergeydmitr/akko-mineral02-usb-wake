param([string]$zig="zig",[string]$python="python")
$ErrorActionPreference="Stop"
Set-Location $PSScriptRoot
foreach($src in 'a6_hooks.S','a6.c'){
 & $zig cc -target thumb-freestanding-eabi -mcpu=cortex_m3 -mthumb -Oz -ffreestanding -fno-stack-protector -Wall -Werror -c $src -o "$src.o"
 if($LASTEXITCODE){throw $src}
}
& $zig build-exe a6_hooks.S.o a6.c.o -O ReleaseSmall -target thumb-freestanding-eabi -mcpu=cortex_m3 -fno-strip -T a6.ld -fentry=wrap '-femit-bin=a6.elf'
if($LASTEXITCODE){throw 'link'}
& $zig objcopy -O binary a6.elf a6.raw
if($LASTEXITCODE){throw 'objcopy'}
& $python a6_test.py Akko-Mineral02-REV0009-256KiB.bin
if($LASTEXITCODE){throw 'test'}
& $python a6_boot.py Akko-Mineral02-REV0009-256KiB.bin
if($LASTEXITCODE){throw 'boot'}
