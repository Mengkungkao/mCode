# Toolchains and boards

mCode drives the official tools; it does not bundle compilers. Install what
your boards need from **Settings › Development tools** (LCD or desktop IDE)
or with the commands below. Everything installs as your user, never with
sudo.

| Tool | mCode installs it | Where | For |
|---|---|---|---|
| Arduino CLI | yes: GitHub release, SHA-256 checked against the release's checksum file | `<data>/tools/bin/arduino-cli` | Arduino-framework projects for every board in the catalogue |
| Arduino cores | yes: `arduino-cli core install` from the official index | `~/.arduino15` (shared with the Arduino IDE) | the board definitions and compilers |
| PlatformIO Core | yes: `pip install platformio` from PyPI into mCode's own venv | `<data>/tools/venv` (platforms and toolchains in `~/.platformio`) | PlatformIO projects, `pio test`, `pio check` |
| esptool | yes: from PyPI into the same venv; the Arduino ESP32 core also ships one | `<data>/tools/venv/bin/esptool` | chip detection, erase, ESP-IDF flashing |
| ESP-IDF | yes: the newest stable release tag, `git clone --recursive` from github.com/espressif/esp-idf, then its own `install.sh` and `idf_tools.py install cmake ninja` (about 6 GB: 0.8 GB source, 4.3 GB compilers, 0.7 GB downloads kept by Espressif's tools; 20–60 min or more on a Pi) | `~/esp/v<version>/esp-idf`, compilers and Python environment in `~/.espressif` (Espressif's standard places; outside mCode's data folder, which mFruit OS copies before every update) | ESP-IDF projects |
| make, gcc | no: `sudo apt install build-essential` | system | Generic C/C++ projects, PlatformIO native tests |
| cppcheck | no: `sudo apt install cppcheck` | system | static analysis of Arduino sketches |
| ccache | no: `sudo apt install ccache` | system | faster ESP-IDF rebuilds (used automatically when installed) |

`<data>` is `~/.whisplay-os/apps/mcode/data` under mFruit OS and
`~/.local/share/mcode` otherwise. `./run.sh cli tools` lists what mCode
finds; `./run.sh --diagnose` says what is missing and how to get it.

## By hand

```bash
# Arduino CLI (official script; mCode's own installer does the same with a checksum check)
curl -fsSL https://raw.githubusercontent.com/arduino/arduino-cli/master/install.sh | BINDIR=~/.local/bin sh
arduino-cli core update-index --additional-urls https://espressif.github.io/arduino-esp32/package_esp32_index.json
arduino-cli core install esp32:esp32 --additional-urls https://espressif.github.io/arduino-esp32/package_esp32_index.json
arduino-cli core install arduino:avr          # Uno, Mega, Nano, Leonardo, Micro
arduino-cli core install arduino:sam          # Due
arduino-cli core install arduino:esp32        # Nano ESP32
arduino-cli core install arduino:mbed_rp2040  # Raspberry Pi Pico

# PlatformIO Core (any Python venv works; tell mCode where pio is in Settings)
python3 -m venv ~/.local/share/mcode/tools/venv
~/.local/share/mcode/tools/venv/bin/pip install platformio esptool

# ESP-IDF (a stable release tag; several GB; takes a long time on a Pi)
mkdir -p ~/esp && cd ~/esp
git clone -b v6.1.1 --recursive --depth 1 https://github.com/espressif/esp-idf.git
./esp-idf/install.sh esp32,esp32s2,esp32s3,esp32c3,esp32c6,esp32h2
# then Settings > ESP-IDF folder = ~/esp/esp-idf (or export IDF_PATH)
```

mCode's installer (Settings › Development tools › ESP-IDF) runs these same
steps for you: it picks the newest stable tag (`git ls-remote`, no GitHub
API), or the newest 5.x on Python 3.9 (ESP-IDF 6 needs Python 3.10), checks
for about 7 GB of free space, downloads into `~/esp/v<tag>/esp-idf` through
a temporary `esp-idf.mcode-partial` folder (an unfinished download never
looks like a real ESP-IDF, and the next attempt removes it), and never
changes an ESP-IDF folder it did not make. It needs `git` and
`python3-venv`; nothing needs sudo, because CMake and Ninja come from
Espressif's tools.

v6.1.1 was the newest stable tag on 2026-11-27. If Espressif's
[Get Started guide](https://docs.espressif.com/projects/esp-idf/) gives
different installation steps for your release, follow it; mCode needs a
folder with `tools/idf.py` and `export.sh`, and the tools installed by
`install.sh`.

Checked on 2026-11-27 on the dev machine (Jetson, aarch64, Python 3.12):
mCode's installer put ESP-IDF v6.1.1 in place (0.8 GB source, 5.1 GB in
`~/.espressif`), and mCode's ESP-IDF projects built with it for the
ESP32-C5 (RISC-V, 122 s) and the ESP32-S3 (Xtensa, 110 s). Flashing with
`idf.py flash` has **not** been run on a board yet.

## Boards

The catalogue lists only combinations the tools themselves define. ESP32
board IDs were checked against the Espressif Arduino core 3.3.12 and the AVR
IDs against the Arduino AVR core mCode installed on 2026-11-27; the Due,
Nano ESP32 and Pico IDs come from Arduino's documentation and have not been
checked against an installed core
(`tests/test_projects.py` compares every catalogue FQBN with any installed
core's `boards.txt`).

| Board | MCU | Arduino CLI FQBN | PlatformIO board (frameworks) | ESP-IDF target |
|---|---|---|---|---|
| ESP32 DevKit | ESP32 | `esp32:esp32:esp32` | `esp32dev` (arduino, espidf) | `esp32` |
| ESP32-S2 | ESP32-S2 | `esp32:esp32:esp32s2` | `esp32-s2-saola-1` (arduino, espidf) | `esp32s2` |
| ESP32-S3 | ESP32-S3 | `esp32:esp32:esp32s3` | `esp32-s3-devkitc-1` (arduino, espidf) | `esp32s3` |
| ESP32-C3 | ESP32-C3 | `esp32:esp32:esp32c3` | `esp32-c3-devkitm-1` (arduino, espidf) | `esp32c3` |
| ESP32-C5 | ESP32-C5 | `esp32:esp32:esp32c5` | — (no C5 board in the official platform, checked 8.0.0) | `esp32c5` (ESP-IDF 5.5 or newer) |
| ESP32-C6 | ESP32-C6 | `esp32:esp32:esp32c6` | `esp32-c6-devkitc-1` (espidf only) | `esp32c6` |
| ESP32-H2 | ESP32-H2 | `esp32:esp32:esp32h2` | — (no H2 board in the official platform, checked 8.0.0) | `esp32h2` |
| Arduino Uno | ATmega328P | `arduino:avr:uno` | `uno` | — |
| Arduino Mega 2560 | ATmega2560 | `arduino:avr:mega:cpu=atmega2560` | `megaatmega2560` | — |
| Arduino Nano | ATmega328P | `arduino:avr:nano:cpu=atmega328` | `nanoatmega328new` | — |
| Arduino Nano (old bootloader) | ATmega328P | `arduino:avr:nano:cpu=atmega328old` | `nanoatmega328` | — |
| Arduino Leonardo | ATmega32U4 | `arduino:avr:leonardo` | `leonardo` | — |
| Arduino Micro | ATmega32U4 | `arduino:avr:micro` | `micro` | — |
| Arduino Due (programming port) | AT91SAM3X8E | `arduino:sam:arduino_due_x_dbg` | `due` | — |
| Arduino Nano ESP32 | ESP32-S3 | `arduino:esp32:nano_nora` | `arduino_nano_esp32` | — |
| Raspberry Pi Pico | RP2040 | `arduino:mbed_rp2040:pico` | `pico` | — |
| Nucleo-F401RE | STM32F401RE | — | `nucleo_f401re` (arduino) | — |
| Nucleo-F411RE | STM32F411RE | — | `nucleo_f411re` (arduino) | — |
| Nucleo-F446RE | STM32F446RE | — | `nucleo_f446re` (arduino) | — |
| Nucleo-L476RG | STM32L476RG | — | `nucleo_l476rg` (arduino) | — |
| Nucleo-G431RB | STM32G431RB | — | `nucleo_g431rb` (arduino) | — |
| Generic C/C++ | any | — | — | — (make) |

Not claimed: every clone and third-party board. A clone that behaves like one
of these usually works with that entry (Nano clones often need the old
bootloader). Other boards supported by an installed core can be used by
opening an existing project folder; they are not offered in the wizard.

The official PlatformIO `espressif32` platform has no Arduino framework for
the C6, so mCode offers the Arduino CLI (Espressif core 3.x) or ESP-IDF for
it; it has no ESP32-C5 or ESP32-H2 board at all (checked `espressif32`
8.0.0; mCode offered PlatformIO for the H2 until 0.4.0, which could not
build), so those offer the Arduino CLI (Espressif core 3.3 or newer) or
ESP-IDF. A
real ESP32-C5 Arduino build (`esp32:esp32:esp32c5:CDCOnBoot=cdc`, core
3.3.12, Arduino CLI 1.6.0) succeeded on the dev machine on 2026-11-27. Uploading to the Raspberry Pi Pico (UF2) and to the Nano ESP32
(DFU) goes through the Arduino CLI's own upload tools; neither has been
tested on hardware.

### STM32

STM32 projects are **Nucleo-64 boards through PlatformIO** (official
`ststm32` platform, Arduino framework = the STM32duino core; board IDs
checked against `ststm32` 20.0.0 on 2026-11-30, also by
`tests/test_projects.py` whenever a PlatformIO platform is installed). One USB
cable does everything: the Nucleo's on-board ST-LINK is the serial port
(`Serial` is the ST-LINK's virtual COM port) and the uploader (PlatformIO's
`stlink` protocol, OpenOCD). mCode recognises the ST-LINK's USB IDs
(`0483:374b`, `0483:374e`, `0483:374f`, `0483:3753`, `0483:3754`) as "an
STM32 Nucleo's ST-LINK", never as a particular Nucleo, so the flash check
asks you to make sure it is the right board.

The Arduino CLI's STM32 core is **not** offered: it uploads with
STM32CubeProgrammer, which mCode does not install. Boards without an
on-board ST-LINK (Blue Pill, Black Pill) are not in the catalogue yet: an
ST-LINK V2 dongle has no serial port, and mCode's flash flow needs one.

The first STM32 build downloads PlatformIO's ARM toolchain and the STM32duino
core: **about 1.5 GB on disk** (toolchain 790 MB, STM32duino 690 MB,
CMSIS 17 MB) plus OpenOCD (12 MB) at the first upload. The toolchain needs
glibc 2.25 or newer.

Uploading talks to the ST-LINK over raw USB, which the `dialout` group does
not cover. Install the udev rules that come with PlatformIO once (they let
every user open ST-LINK and other debug probes), then replug the board:

```bash
sudo cp <data>/tools/venv/lib/python3*/site-packages/platformio/assets/system/99-platformio-udev.rules /etc/udev/rules.d/
sudo udevadm control --reload-rules && sudo udevadm trigger
```

Without them the upload fails with `LIBUSB_ERROR_ACCESS`, and mCode says
so.

Checked on the dev machine (Jetson, aarch64) on 2026-11-30 with PlatformIO
6.2.0 and `ststm32` 20.0.0: mCode's default Nucleo-F401RE project, created
with `./run.sh cli new --platform stm32`, built through mCode (`cli build`,
13 s with the packages downloaded; the very first build with its downloads
took 103 s; firmware 14 KB) and its host tests passed (`cli build --action
test`); OpenOCD 0.12.0+dev from PlatformIO's registry runs on aarch64
(`--version`). **Not run:** an upload to a real Nucleo, the udev rules on a
board, and any STM32 build on a Whisplay board.

## What each action runs

| Action | Arduino CLI | PlatformIO | ESP-IDF | Make |
|---|---|---|---|---|
| Build | `compile --fqbn F --build-path .mcode/build` | `pio run -e ENV` | `idf.py set-target T` (first time), `idf.py build` | `make` |
| Rebuild | `compile --clean` | `-t clean`, then build | `fullclean`, then build | `make clean`, `make` |
| Clean | removes `.mcode/build` | `pio run -t clean` | `idf.py fullclean` | `make clean` |
| Test | compile check with all warnings (+ cppcheck if installed) | `pio test -e native` when the project has a native env, else a test build | compile check | `make test` |
| Static analysis | cppcheck | `pio check` | — | — |
| Upload | `upload -p PORT --input-dir .mcode/build` (`--verify` for AVR/SAM) | `pio run -t nobuild -t upload --upload-port PORT` | `esptool write-flash @flash_args` | — |

Uploads write the firmware that was built and checked; they never rebuild
first.
