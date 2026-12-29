# Simulator & Emulator Feasibility Notes (Mi Band 9 Pro · `336×480`)

This document records verified findings for previewing and debugging `GTA6-Band9Pro-Watchface` locally on Windows / WSL2 without flashing hardware on every edit.

---

## 1. Summary Matrix

| Tool | Supports `Mi Band 9 Pro` (`336×480`, `DeviceType="367"`)? | Runs Lua (`app/lua/main.lua`)? | Recommendation |
|---|---|---|---|
| **Headless Edge + `preview/gta6-watchface-preview.html`** | Yes (exact `336×480`, `R=28` OLED preview) | Emulates exact Route 2 JS logic | **Primary UI & Route 2 logic verifier** |
| **EasyFace Gen2 (`EasyFace_en.exe` + `Compiler.exe` v4.51)** | Yes (`DeviceType="367"`) | Packs `app/lua/main.lua` into `.bin`; does **not** run Lua | **Use for `.fprj` → `.bin` compilation** |
| **`m0tral/MiWatchEmulator` (`v1.0`)** | **No** (`Redmi Watch 4`, `Redmi Watch 5`, `Watch S3` only) | Yes (on supported RW4/RW5/S3 images) | **Do not download** (~700 MB) for Band 9 Pro |
| **LVGL PC Simulator + `_simulator/RW4/dataman.lua` (WSL2/Ubuntu)** | Adaptable (`336×480` display config) | Yes (Lua + mock `dataman`) | **Use for Phase 3 Lua layout/timer smoke checks** |
| **Xiaomi Vela AIoT-IDE / NuttX Simulator** | Yes (configurable `336×480` Vela target) | Yes (full NuttX + LVGL + Lua stack) | **Recommended native Vela simulator before device flash** |

---

## 2. Verified Details

### 2.1 `m0tral/MiWatchEmulator` (`v1.0`)
- Verified from `m0tral/MiWatchEmulator/README.md` (`master`):
  - Ready emulator images are **Redmi Watch 4**, **Redmi Watch 5**, and **Xiaomi Watch S3 (S1/S2/S4 compatible)**.
  - The README notes *"Will add Mb8Pro/Mb9Pro soon"*; no `MiBand9Pro` (`336×480` / `DeviceType 367`) image exists in `v1.0`, and open repository issues (#2–#4) note launch errors (`kernel-ranchu` missing) on some setups.
  - Note: `Compiler.exe` automatically tries `adb push` to a running emulator if detected, which `build_watchface.py` cleanly terminates after `.bin` output so offline builds never hang.

### 2.2 EasyFace Gen2 (`toolchain/EasyFace_Gen2_CompilerV451/`)
- `Compiler.exe` compiles both pure-XML `.fprj` projects and Lua-hosted `.fprj` projects (`<Widget Shape="34" Name="app_lua%2Fmain.lua" ... />`) for `DeviceType="367"`, outputting `<name>.bin` and `<name>.info` (`DeciceTypeName="MiBand9Pro"`, `Size="1875887"` ceiling).
- `EasyFace_en.exe` is a Windows GUI `.fprj` editor/packager; it does not execute Vela NuttX Lua scripts.

### 2.3 Cross-Platform Lua Simulation (WSL2 LVGL / Xiaomi Vela AIoT-IDE)
- `m0tral/MiWatchLuaWatchfaces/_simulator/RW4/diffusion/` provides a lightweight `dataman.lua` mock table for testing LVGL+Lua watchface logic on PC under WSL2/Ubuntu.
- For full **Route 2** Lua testing (`app/lua/main.lua`), mock `dataman.subscribe("healthHeartRate", ...)` and `dataman.subscribe("healthPressureIndex", ...)` in a local shim or run inside Xiaomi Vela **AIoT-IDE** configured to `336×480`, then verify on physical Mi Band 9 Pro hardware via **AstroBox** / **米坛社区 BandBBS** install flow before public release.
