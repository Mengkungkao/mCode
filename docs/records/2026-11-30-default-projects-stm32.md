# Validation record — 2026-11-30, development machine (default projects, STM32, 0.4.0)

| | |
|---|---|
| Date | 2026-11-30 |
| Revision | mCode Studio 0.4.0, working tree on top of `b84956f` (not committed) |
| Machine | NVIDIA Jetson Orin Nano developer kit, aarch64, Ubuntu, kernel 6.8.12-tegra, glibc 2.39 |
| Python / PlatformIO | 3.12.3 / PlatformIO Core 6.2.0 (mCode's own venv) |
| STM32 packages | `ststm32` 20.0.0, toolchain-gccarmnoneeabi 1.120301.0 (GCC 12.3.1), framework-arduinoststm32 4.30000, tool-openocd 3.1200.7, all in a **scratch** `PLATFORMIO_CORE_DIR` (the owner's `~/.platformio` was not changed) |
| Browser | Playwright's Chromium (headless) — **not Safari / WebKit** |
| Whisplay boards, STM32 board, iPhone | **none** (boards .130 and .248 did not answer SSH: "No route to host") |

## The report

The owner: "when I try to create new project, it will copy the previous one
… if the previous one is 1000 lines of code, it will need a lot of time to
read code before writing new code."

Not reproduced. In the source, every *New project* path (LCD wizard,
desktop/phone wizard, `cli new`) goes through `ProjectManager.create`, which
writes only `templates.files_for(project)` into a new folder with a new id
(so a new AI conversation and backups). The only copying paths are
*Duplicate* and *Import (copy)*. Asking the AI Engineer for something new
while a big project is open does make Claude work in (and read) that
project. The device's own projects could not be inspected (boards
unreachable). What changed in response: the default project (two presses),
*Start a new project* in an empty AI conversation and *New project* in the
LCD's AI menu, and a regression test that pins "a new project never starts
from another project".

## Automated

| Check | Result |
|---|---|
| `bash tools/check.sh` | all 11 checks passed |
| Unit and integration suite | 231 tests OK (was 218) |
| New tests | `test_projects`: STM32 catalogue, a default board per platform, PlatformIO board IDs against installed platforms, STM32 template, defaults per platform, connected → last project → catalogue order, **a new project never starts from another project**; `test_hardware`: ST-LINK identification, `board_ids`, ST-LINK only for STM32 projects, OpenOCD failure hints; `test_web`: `/api/boards/defaults`, empty name → suggested name; `test_lcd`: *Default project* in two presses |
| Negative control | `test_a_new_project_never_starts_from_another_project` **failed** when `create` was patched to copy the previous project's sources (script in the session scratchpad) |
| Catalogue against real platforms | `test_platformio_boards_exist_in_installed_platforms` with the scratch `ststm32` 20.0.0: all five Nucleo boards exist. With the owner's `~/.platformio` (`espressif32` 8.0.0) it found that **`esp32-h2-devkitm-1` does not exist**: ESP32-H2 no longer offers PlatformIO |
| LCD previews | 44 screens; *2 · Board* shows *Default project* with "ESP32-S3 · PlatformIO" / "Nucleo-F401RE · PlatformIO" (fits after shortening the Nucleo names); *1 · Platform* lists STM32 (5); *AI menu* has *New project* |

## STM32 on aarch64 (real tools)

| Step | Result |
|---|---|
| `./run.sh cli new --platform stm32` (twice, scratch data folder) | "Nucleo-F401RE project" and "… project 2" (names before the boards were renamed read "STM32 Nucleo-F401RE project") |
| `./run.sh cli build <project>` | succeeded, 12.6 s (packages already downloaded); the very first build of a probe project with all downloads took 103 s |
| `./run.sh cli build <project> --action test` | `pio test -e native`: 2 test cases passed |
| Firmware | `firmware.bin` 14 088 bytes; RAM 1.3 %, flash 2.5 % of the F401RE |
| Disk for STM32 | toolchain 789 MB, STM32duino 691 MB, CMSIS + DSP 17 MB, OpenOCD 12 MB |
| glibc needed | toolchain `cc1plus` GLIBC_2.25, `arm-none-eabi-gcc` and `openocd` GLIBC_2.17 (Orange Pi image: 2.35) |
| OpenOCD | PlatformIO's aarch64 build runs (`--version`: xPack OpenOCD 0.12.0+dev) |
| Upload argument | `ststm32`'s builder ignores `--upload-port` for the `stlink` protocol (OpenOCD arguments only), read in `builder/main.py` |

## Browser checks (headless Chromium, demo studio)

| Viewport | Result |
|---|---|
| 1440×900 | dashboard: ESP32, Arduino, Raspberry Pi Pico, STM32, Generic C/C++; STM32 opened the wizard on Nucleo-F401RE + PlatformIO (Arduino), name placeholder "Nucleo-F401RE project"; *Create project* with an empty name created "Nucleo-F401RE project"; the ESP32 wizard then preselected the last ESP32 project's board and tool (ESP32-S3, PlatformIO Arduino) with the "only the board and tool; its files are not copied" note; no JavaScript error |
| iPhone 13 profile | wizard sheet, STM32 choice, no horizontal overflow (390 px), no JavaScript error |

## NOT VERIFIED

* An upload to a real STM32 Nucleo (OpenOCD over the ST-LINK), the udev
  rules, the serial monitor on the ST-LINK's port, and the OpenOCD error
  texts behind the two new hints (taken from OpenOCD's usual messages, not
  observed).
* Any STM32 build on a Whisplay board (Orange Pi Zero 2W: 1 GB RAM, SD card
  space for 1.5 GB).
* The *Default project* row and *AI menu › New project* on the real LCD
  (tests and previews only).
* iPhone Safari.
* The owner's exact "copy" case (how that project was created).
