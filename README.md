# Akko Mineral 02 · USB wake (A6)

Experimental firmware patch for **Mineral 02 REV0009** in wired mode. [По-русски](#русский)

On the affected keyboard, the PC could reach the Windows login screen while the keyboard stayed asleep. Reconnecting the cable restored input. A6 adds a USB wake source to the factory deep sleep path so the keyboard can detect host activity when the PC starts, even if the port remained powered.

**Only one keyboard has been tested.** This project is independent of Akko. It contains patch source and tests. Bring your own matching factory backup. Never upload personal dumps or use an image from another keyboard.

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

The build runs locally and never writes to a device. Keep a verified backup and establish a recovery method before modifying flash. A full image may include settings. Blindly writing it can erase them or leave the keyboard unusable. Booting with Esc held depends on working startup code and can reset settings.

## What changes

- Two hooks at flash offsets `0x35F0` and `0x41DA` call the 988-byte payload at `0x12400`. The reference build changes 920 bytes. The vector table and factory sleep timer stay intact.
- Before WFI, the patch checks wired suspend state, clocks, USB line state and availability of EXTI18. It arms USB detection with IRQ35 while interrupts are masked.
- After the factory restore sequence it releases the temporary route. On evidence of USB activity it enables the first start-of-frame interrupt for the original USB handler. There is no retry timer or forced reconnect.

The Unicorn tests exercise the factory and patched code with simulated registers, timing and wake events. They cannot verify electrical signals, physical sleep or host enumeration. To test on hardware, leave USB standby power on, shut down and wait a minute. Check automatic connection during boot. Repeat after pressing a key while the PC is off and waiting for the indicator to go dark again.

## Русский

A6 добавляет пробуждение по активности USB при включении ПК. На исходной клавиатуре после загрузки Windows приходилось переподключать кабель. Заводской таймер сна около 10 секунд и обработка клавиш сохранены. Проверено на одном экземпляре Mineral 02 REV0009.

Для сборки нужен собственный заводской дамп 256 КиБ. Сверьте SHA-256 с таблицей выше. Если он отличается, остановитесь. Даже настройки клавиатуры могут влиять на хеш. Команды выше собирают образ и запускают тесты без записи на устройство. Дампы и готовая прошивка в репозиторий не входят.

Перед прошивкой сохраните проверенную резервную копию и убедитесь, что сможете восстановить клавиатуру. Запись полного образа может стереть настройки или вывести устройство из строя. Вход через Esc зависит от исправности стартового кода и может сбросить настройки.

Для проверки оставьте дежурное питание USB включённым (на тестовом ПК ErP Disabled). Выключите ПК, подождите минуту и проверьте подключение в BIOS и Windows. Повторите опыт, нажав клавишу при выключенном ПК. Дождитесь повторного засыпания и включите компьютер. Эмулятор не заменяет эту проверку.
