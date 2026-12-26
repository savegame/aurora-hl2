# Half-Life 2 for Aurora OS

English | [Русский](README.ru.md)

An unofficial, non-commercial port of Half-Life 2 for Aurora OS, based on a
publicly available fork of Valve's Source engine.
The upstream engine project is [nillerusr/source-engine](https://github.com/nillerusr/source-engine).
The Aurora-specific engine changes are kept on the `aurora` branch of the
`source-engine` submodule.

## Port author

I (sashikknox) port this and other games to Aurora OS. I also write about new
game ports in Russian on my [Telegram channel](https://t.me/auroraosgames).

## Game data

The RPM contains the engine, native libraries and launcher. Game data, including
levels, models, textures, sounds and VPK archives, must be supplied separately
from a legally obtained copy of [Half-Life 2 on Steam](https://store.steampowered.com/app/220/HalfLife_2/).
The original game data remains the property of its rights holders.

This port has been tested with the legacy Steam version (`steam_legacy`). Copy
the `hl2` and `platform` directories from that installation to a folder on your
Aurora OS device. In the built-in launcher, select the parent folder containing
`hl2/gameinfo.txt` and `platform/`.

The launcher remembers the selected data path and render resolution. Game
settings, saves and generated configuration files are stored in the application's
sandbox.

## Port features

- OpenGL ES 3 renderer (ToGLES) adapted for mobile GPUs.
- Rendering through an intermediate framebuffer (FBO) with automatic screen
  rotation and an adjustable 3D rendering scale from 25% to 200%.
- Built-in Dear ImGui launcher for resource selection and render settings.
- Multitouch controls with a floating movement stick, camera control, editable
  layout and physically sized buttons based on the display's DPI. Action
  buttons can also control the camera while held.
- Toggle controls for sprinting, crouching and suit zoom, a flashlight, active
  state highlighting and quick switching to the last used weapon.
- Touch controls are hidden during cutscenes and other non-playable states.
- SDL gamepad, keyboard and mouse input, and SDL audio.
- Aurora OS integration with MCE display keepalive, automatic single-player
  pause and audio suspension when the application is minimized, and RPM
  packaging for ARMv7 hard-float and AArch64.

## Building

Initialize the submodules with the following command.

```sh
git submodule update --init --recursive
```

The release targets are Aurora OS SDK 5.1.3.85 for **armv7hl** and **aarch64**.
Use the `sfdk` commands below for the required architecture.

```sh
# AArch64
~/AuroraOS/bin/sfdk -c target=AuroraOS-5.1.3.85-MB2-aarch64 build-init
~/AuroraOS/bin/sfdk -c target=AuroraOS-5.1.3.85-MB2-aarch64 build

# ARMv7 hard-float
~/AuroraOS/bin/sfdk -c target=AuroraOS-5.1.3.85-MB2-armv7hl build-init
~/AuroraOS/bin/sfdk -c target=AuroraOS-5.1.3.85-MB2-armv7hl build
```

Build dependencies are declared in `rpm/ru.sashikknox.hl2.spec`. Build artifacts
are placed in `build/`, and the RPM packages are written to `RPMS/`.

Sign the resulting RPM with the SDK's `rpmsign-external` and a suitable signing
certificate and key. Run `rpm-validator` before installing the package through
Aurora OS Application Package Manager (APM).

## License

This project is distributed as a free, non-commercial port. The Source engine
fork and Valve Source SDK include the **Source 1 SDK License** and third-party
legal notices. See `source-engine/LICENSE`, `hl2/LICENSE` and the respective
`thirdpartylegalnotices.txt` files for the terms and notices.

Half-Life 2 and its original game content are the property of Valve and their
respective rights holders.

## Third-party library licenses

- SDL2 (`libsdl/`) — zlib license.
- Dear ImGui (`source-engine/launcher_main/imgui/`) — MIT license.
- Noto Sans Bold (`source-engine/launcher_main/fonts/`) — SIL Open Font License 1.1.
- Other bundled libraries retain their own licenses and notices in their
  respective source directories.
