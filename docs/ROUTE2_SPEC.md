# Route 2 Specification — HR/Stress Auto State Machine & Band 9 Pro Lua Feasibility

## 1. GTA 6 Wanted Progression & Strict Star Color Rules

Exact state progression order:

`正常 (idle, 0★)` → `双蓝圈 (blue_circles)` → `双圈红蓝双闪 / 纯红双圆 (red_circles)` → `红块 (red_zone)`

| State | Map Overlay | Star Color & Fill | Heat Badges (`hanger` / `witness` / `car`) | Wallet HR Readout |
|---|---|---|---|---|
| `idle` | None (clean matte Vice City map) | `0★` lit | Dimmed | Live HR |
| `blue_circles` | Borderless dual concentric cobalt-blue circles | **WHITE** (`#FFFFFF`, solid if `≥1` clue checked, hollow if `0`) | Active per clues | Live HR |
| `red_circles` (`inSight = true`) | Borderless dual concentric circles alternating **as a unified pair (all-red ↔ all-blue)** — never split inner/outer colors | **WHITE** (`#FFFFFF`, solid/hollow per clues — **never red**) | Active per clues | Live HR |
| `red_circles` (`inSight = false`) | Borderless dual concentric **solid crimson-red circles** | **WHITE** (`#FFFFFF`, solid/hollow per clues — **never red**) | Active per clues | Live HR |
| `red_zone` | Street-grid patrol polygon w/ `1.8px` `#881318` border | **RED** (`#EF4444`, solid/hollow per clues) for `1–5★`; **`6★` ONLY appears as SOLID WHITE (`#FFFFFF`)** (never red, never hollow, even with `0` clues) | Active per clues | Live HR |

> **6★ 固定实心白星 Rule:** Whenever `litStars === 6` (highest wanted level), all 6 stars are enforced as **solid white** (`#FFFFFF`) regardless of zone (`red_zone` included) or clue count (`0` clues included).

> **Vitals Divider Rule:** Only the top-left **Health (Pink)** bar renders a 50% vertical divider (`#FFFFFF` normally, `#EF4444` at `≤20%`). **Stamina (Mint)** and **Focus (Purple)** have **zero** midpoint dividers in both normal and `0%` depleted states.

> **Day / Night Minimap GPS Route Rule:** Both daytime and nighttime routes are **clean solid static strokes** fading near the player chevron (ZERO flowing shimmer/dashes):
> - **Daytime (`06:00–18:59`)**: Solid **Pink (`#FF2D95`)** mission route ending at the pink circular **`BD`** badge.
> - **Nighttime (`19:00–05:59`)**: Solid **Cyan (`#36F2D9`)** waypoint route ending at a **Gun Shop pistol icon** on a dark disc surrounded by a **cyan 4-arc target reticle** (no pink `BD` badge).
> - Tapping the minimap (`#tapMinimap`) toggles directly between `pink` (Daytime `BD`) and `cyan` (Nighttime Gun Shop) — initialized automatically from current local hour (`06:00–18:59` → `pink`, `19:00–05:59` → `cyan`, zero `'off'` state). In the `.bin` build, `minimap_route` binds `Shape="31"` `ImageList` to `SRC 0811` (Hour) for automatic 06:00 / 19:00 switching.

---

## 2. Route 2 State Machine (`auto` + `manual`)

### 2.1 Auto Mode (`state.mode = 'auto'`, default)
Driven by **Heart Rate (`55–185 BPM`)** and **Stress (`0–100`)** with hysteresis to prevent boundary flicker:

| Current Zone | Escalate Threshold | Hold Range | Drop Threshold | Output Stars & Sub-State |
|---|---|---|---|---|
| `idle` | `≥ 95` → `blue_circles`<br>`≥ 120` → `red_circles`<br>`≥ 150` → `red_zone` | `< 95` | — | `0★` |
| `blue_circles` | `≥ 120` → `red_circles`<br>`≥ 150` → `red_zone` | `90 – 119` | `< 90` → `idle` | `1★` (`<107`), `2★` (`≥107`), white |
| `red_circles` | `≥ 150` → `red_zone` | `112 – 149` | `< 112` → `blue_circles`<br>`< 90` → `idle` | `3★` (`<135`), `4★` (`≥135`), **white**;<br>`inSight = true` when `stress ≥ 65` or HR rapid rise (`+8 BPM` in `1.6s`), else `false` |
| `red_zone` | — | `≥ 142` | `< 142` → `red_circles`<br>`< 112` → `blue_circles`<br>`< 90` → `idle` | `5★` (`<166`, red), **`6★` (`≥166`, fixed solid white)** |

- **Clean Hysteresis Cool-Down (`≥ 150 → < 142 / < 112 / < 90`):** Dropping HR from peak `red_zone` (`≥ 150`) transitions directly down the hysteresis ladder (`红块 → 双红圆 → 双蓝圈 → 正常`) with zero artificial out-of-zone detour.
- **Smooth Wallet Readout:** The bottom-right Wallet numeric display smoothly tracks live HR (`55–185 BPM`).

### 2.2 Manual Override (`#tapWantedArea` Tap) & 15s Auto-Return
Tapping the top-right wanted star region (`#tapWantedArea`) switches `state.mode = 'manual'`, starts a **15-second auto-return countdown** (displayed strictly in the debug panel, never on the watchface screen), and cycles in exact order:

1. `双蓝圈 (白星)`
2. `红蓝双闪 (目视·白星)`
3. `纯红双圆 (脱离·白星)`
4. `红块 (红星)`
5. `无星 (正常)`
6. `回归自动 (Auto)`

---

## 3. Mi Band 9 Pro (`DeviceType="367"`) Native Implementation Feasibility: XML vs. Lua

Verified directly against `toolchain/band9pro_deviceinfo.xml` (`EasyFace` v4.51 `DeviceInfo.db`) and `m0tral/MiWatchLuaWatchfaces` (`MiBand9Pro/`):

| Route 2 Requirement | Pure `.fprj` XML (`Shape="30/31/32/42"`) | EasyFace + Lua (`app/lua/main.lua` on NuttX + LVGL) |
|---|---|---|
| **Static/Threshold 4-State Assets** | Supported via `Shape="31"` `ImageList` mapped to `0822` (HR) | Supported via `lvgl.Image` + asset switching |
| **HR Hysteresis (different up/down thresholds)** | **Not supported** (stateless `Index_Src` LUT only) | **Supported** (stateful Lua variables + `dataman.subscribe("healthHeartRate", ...)`) |
| **HR + Stress (`0x2208` + `0x2608`) `inSight` Fusion** | **Not supported** (`ImageList` binds to 1 `Index_Src`) | **Supported** (dual `dataman.subscribe` callbacks in Lua) |
| **Red ↔ Blue Unified Flashing (`inSight = true`)** | Limited (`FrameAnimation` Type `4`, no conditional trigger) | **Supported** (`lvgl.Timer` alternating the entire dual-circle pair all-red ↔ all-blue) |
| **Top-Right Star Tap Override (`#tapWantedArea`)** | **Not supported** in Band 9 Pro `DeviceInfo.db` event list | **Supported** (`obj:add_flag(lvgl.FLAG.CLICKABLE)` + `obj:onevent(lvgl.EVENT.PRESSED, ...)` or `indev:get_point()`) |
| **15s Auto-Return Countdown** | **Not supported** | **Supported** (`lvgl.Timer { period = 1000, cb = ... }` + `pageOnPause`/`pageOnResume`) |

### Verified Band 9 Pro Lua Entry & `dataman` Bindings
Confirmed in `m0tral/MiWatchLuaWatchfaces/MiBand9Pro/ImageBarTest/ImageBarTest.fprj` and `Compass/app/lua/main.lua`:
- **`.fprj` Bootstrap (`DeviceType="367"`):**
  ```xml
  <FaceProject DeviceType="367">
    <Screen Title="GTA6_ViceHUD" Bitmap="preview.png">
      <Widget Shape="34" Name="app_lua%2Fmain.lua" X="0" Y="0" Width="336" Height="480" Alpha="0" Visible_Src="0" />
    </Screen>
  </FaceProject>
  ```
- **Verified `dataman` Data Source Names (`MiBand8Pro/dataman_dataSrc_list.txt`):**
  - `healthHeartRate` (`0x2208`), `healthPressureIndex` (`0x2608` — stress `0–100`)
  - `healthStepCount` (`0x2108`), `healthStepProgress` (`0x2110`), `healthCalorieProgress` (`0x2310`)
  - `systemStatusBattery` (`0x4108`), `systemStatusCharge` (`0x4110`), `systemStatusDisturb` (`0x4118`), `systemStatusBluetooth` (`0x4120`)
  - `timeHour` (`0x1108`), `timeMinute` (`0x1110`), `timeSecond` (`0x1118`), `dateMonth` (`0x1210`), `dateDay` (`0x1218`), `dateWeek` (`0x1220`)

**Conclusion:**
- `generate_watchface.py` produces the pure-XML release `.bin` (`GTA6_ViceCity_Band9Pro_v1.2.1.bin`) using `Shape="30/31/32/42"` widgets and HR-zone thresholds for reliable physical watch installation.
- Implementing full **Route 2** (hysteresis + Stress `inSight` + `#tapWantedArea` tap override + 15s auto-return) on physical Mi Band 9 Pro hardware requires the EasyFace-packed Lua runtime (`app/lua/main.lua`), which remains deferred because the offline `EasyFace_Gen2_CompilerV451\Compiler.exe` CLI does not bundle `luac`.
