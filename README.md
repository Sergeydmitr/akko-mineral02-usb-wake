# Akko Mineral 02 · USB wake (A6)

**Wired keyboard works in BIOS but stops responding before Windows login?** On the tested Mineral 02, the backlight went dark and pressing a key could make the white indicator blink without restoring input. After a cold start, the keyboard sometimes stayed asleep from the outset. Unplugging and reconnecting USB brought it back.

A6 lets USB activity wake the **keyboard** when the PC starts or restarts, including when the port supplies standby power. It keeps the factory sleep timer (about 10 seconds) and normal key wake behavior. This patch does not turn on the PC.

[Русский](#русский) · [A6 release and checksums](https://github.com/Sergeydmitr/akko-mineral02-usb-wake/releases/tag/A6) · [AI build guide](AGENTS.md)

> [!CAUTION]
> **FLASH AT YOUR OWN RISK.** Unofficial, experimental firmware tested on one **Akko Mineral 02 REV0009**. Flashing can erase settings or leave the keyboard unusable. The authors provide no warranty and accept no liability for damage, data loss or other consequences to the extent permitted by law.

> [!WARNING]
> **Stop if the factory SHA-256 differs.** The model name alone is insufficient. V7 and other revisions are unsupported. Keep a verified backup and confirm a recovery method first. Holding Esc at startup can reset settings and may fail if startup code is damaged.

## Build with an AI assistant

Open this repository in a local coding assistant that can run commands. Keep your backup private. Give the assistant a local path and this prompt.

> Follow [AGENTS.md](AGENTS.md). Check my factory dump at `<local path>` and build A6 offline if compatible. Report the hashes, changed ranges and test results. If the dump differs, explain what needs review. Do not flash the keyboard or upload my dump.

## Build and verify

Use PowerShell, Zig 0.14.1 and Python with the dependencies in `requirements.txt`. Put your original 262144-byte dump beside the build script as `Akko-Mineral02-REV0009-256KiB.bin`. Check the SHA-256 first. Even different saved settings can change the hash. If it differs, stop and do not bypass the check.

| Image | SHA-256 |
| --- | --- |
| Factory input | `16af4ed9986adb00383764feffc9811d402231def8a475699d4268f3f383e0b7` |
| A6 output | `86a800a83acbf388c647915985ebeac63df3239bde60d799ca3aa82ef6cc3937` |

```powershell
Get-FileHash .\Akko-Mineral02-REV0009-256KiB.bin
python -m pip install -r requirements.txt
.\build6.ps1
Get-FileHash .\Akko-REV0009-A6-Stock-USB.bin
```

The build only creates local files. The **256 KiB** output hash above covers the full image. The **75,740-byte** release BIN omits trailing zeros. Check that download against [SHA256SUMS.txt](https://github.com/Sergeydmitr/akko-mineral02-usb-wake/releases/download/A6/SHA256SUMS.txt). The test keyboard was updated in separate blocks. Writing the release BIN in one pass has not been tested on hardware.

## What changes

- Two hooks at flash offsets `0x35F0` and `0x41DA` call the 988-byte payload at `0x12400`. The reference build changes 920 bytes. The vector table and factory sleep timer stay intact.
- Before WFI, the patch checks wired suspend state, clocks, USB line state and availability of EXTI18. It arms USB detection with IRQ35 while interrupts are masked.
- After the factory restore sequence it releases the temporary route. On evidence of USB activity it enables the first start-of-frame interrupt for the original USB handler. There is no retry timer or forced reconnect.

The Unicorn tests exercise the factory and patched code with simulated registers, timing and wake events. They cannot verify electrical signals, physical sleep or host enumeration. To test on hardware, leave USB standby power on, shut down and wait a minute. Check automatic connection during boot. Repeat after pressing a key while the PC is off and waiting for the indicator to go dark again.

## Русский

**Клавиатура работает в BIOS, а на экране входа Windows уже не реагирует?** На тестовой Mineral 02 при переходе от BIOS к Windows гасла подсветка. После нажатия клавиши белый индикатор мог мигать, но ввод не работал. При холодном запуске клавиатура иногда вообще не просыпалась. Помогало переподключение USB-кабеля.

A6 позволяет активности USB разбудить **клавиатуру** при включении или перезагрузке ПК, даже если порт продолжал подавать питание после выключения. Сохранены заводской таймер сна около 10 секунд и пробуждение клавишей.

> [!CAUTION]
> **ВСЕ ДЕЙСТВИЯ ВЫ ВЫПОЛНЯЕТЕ НА СВОЙ СТРАХ И РИСК.** Это неофициальная экспериментальная прошивка. Проверена на одном экземпляре **Akko Mineral 02 REV0009**. Возможны потеря настроек и полный отказ клавиатуры. Авторы не дают гарантий и в пределах, допускаемых законом, не несут ответственности за ущерб, потерю данных и другие последствия.

> [!WARNING]
> **Если SHA-256 заводского дампа отличается, остановитесь.** Одного совпадения названия модели недостаточно. V7 и другие ревизии не поддерживаются. Сохраните проверенную резервную копию и заранее уточните способ восстановления. Зажатая при подключении Esc может сбросить настройки. При повреждении стартового кода этот способ может не сработать.

### Сборка с ИИ

Откройте проект в локальном ИИ-ассистенте с доступом к файлам и терминалу. Замените путь в запросе на свой. Дамп оставьте на компьютере.

> Прочитай [AGENTS.md](AGENTS.md). Проверь мой заводской дамп по пути `<путь к файлу>`. Если он совместим, собери A6 локально. Покажи хеши, изменённые диапазоны и результаты тестов. Если дамп отличается, объясни, что нужно проверить. Не прошивай клавиатуру и никуда не отправляй дамп.

[Команды и контрольные суммы](#build-and-verify) относятся к полному образу 256 КиБ. В [релизе A6](https://github.com/Sergeydmitr/akko-mineral02-usb-wake/releases/tag/A6) у файла BIN удалены нули в конце, поэтому его размер составляет 75 740 байт. Сверяйте его с SHA256SUMS.txt из того же релиза. На тестовой клавиатуре запись шла отдельными блоками. Прошивка одним файлом на устройстве не проверялась.

Для проверки оставьте дежурное питание USB включённым (на тестовом ПК ErP Disabled). Выключите ПК, подождите минуту и проверьте подключение в BIOS и Windows. Повторите опыт, нажав клавишу при выключенном ПК. Дождитесь повторного засыпания и включите компьютер. Эмулятор не заменяет эту проверку.
