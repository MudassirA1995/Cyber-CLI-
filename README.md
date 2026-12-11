
# CYBER CLI — Modular Retro CRT Cybersecurity Terminal

A razor-sharp widescreen (`1280x720`) retro CRT cybersecurity operations terminal built with Python and Pygame, inspired by the Weyland-Yutani MU/TH/UR 9000 aesthetic.

CYBER CLI uses a **drop-in plugin architecture**: `app_code.py` runs the terminal shell, CRT post-processor, and shared procedural sound bank, while every screen or command lives in its own standalone module under `commands/`. Adding new modules requires **zero edits** to `app_code.py`.

---

## Key Features

- **Crisp Retro CRT Pipeline (`CrispCRTProcessor`)**: Pixel-sharp widescreen text with intensity-scaled phosphor glow (`CRISP`, `RETRO`, `OFF`), light 1px scanlines, and a subtle corner vignette.
- **Procedural MU/TH/UR 9000 Sound Bank (`RetroSoundBank`)**: Pure Python standard-library + `pygame.mixer` synthesizer generating breaker relays, rising CRT flyback whine, solenoid teletype clicks, quantized FM telemetry chirps, vector-plotter sweeps, and a low mainframe transformer hum.
- **Auto-Discovering Plugin Loader**: Drop any `.py` command module into `commands/` and type `reload` inside the terminal (or restart `app_code.py`) to register its command, aliases, and hotkey automatically.
- **Standalone Mode**: Every command module can also be executed directly (`python commands/<module>.py`) for fast testing.

---

## Project Structure

```text
cyber_cli/
├── app_code.py                  # Main terminal host, CLI shell & plugin auto-loader
├── cooling_stat.mp4             # Optional video feed for cooling_stat (mp4/mov/avi/mkv/webm)
├── rack_stat.mp4                # Optional video feed for rack_stat (mp4/mov/avi/mkv/webm)
├── fire_stat.mp4                # Optional video feed for fire_stat (mp4/mov/avi/mkv/webm)
├── data/
│   └── scm_siem_logs_dataset.csv  # Optional SIEM/SCM CSV dataset auto-loaded by attack_p
├── commands/
│   ├── __init__.py
│   ├── boot_code.py             # F2  / boot          — 5-stage CRT bootup + MU/TH/UR SFX
│   ├── grid_code.py             # F3  / grid          — 4x2 SOC defense node telemetry grid
│   ├── boot_code1.py            # F4  / boot1         — Alternate 5-stage CRT bootup
│   ├── cooling_stat.py          # F5  / cooling_stat  — Cooling loop video feed & thermal stats
│   ├── rack_stat.py             # F6  / rack_stat     — Server rack telemetry & video feed
│   ├── fire_stat.py             # F7  / fire_stat     — Firewall telemetry & video feed
│   ├── attack_p.py              # F8  / attack_p      — SIEM/SCM neural attack predictor (Bi-GRU / Bi-LSTM)
│   ├── server_dash.py           # F9  / server_dash   — Interactive 3D wireframe server schematic
│   └── grid_2.py                # F10 / grid_2        — Animated 4x3 fleet grid of 12 distinct servers
└── README.md
```

---

## Requirements & Installation

- **Python 3.10+**
- **Core dependency** (required for `app_code.py` and all procedural screens):
  ```bash
  pip install pygame
  ```
- **Optional video dependency** (required only for `cooling_stat`, `rack_stat`, and `fire_stat` video playback):
  ```bash
  pip install opencv-python
  ```

---

## Quick Start

```bash
cd cyber_cli
python app_code.py
```

To run an individual module standalone without the host shell:

```bash
python commands/server_dash.py
```

---

## Loaded Commands & Hotkeys

| Hotkey | Command | Aliases | Module | Description |
| :--- | :--- | :--- | :--- | :--- |
| `F1` | `home` | `terminal`, `term`, `cli` | `app_code.py` | Terminal Home shell & loaded module list |
| `F2` | `boot` | `bootup`, `init` | `commands/boot_code.py` | 5-stage CYBER CLI retro CRT bootup sequence with MU/TH/UR audio |
| `F3` | `grid` | `nodes`, `net`, `matrix` | `commands/grid_code.py` | Live 4x2 Cyber Defense Node & Telemetry Grid |
| `F4` | `boot1` | `boot_code1`, `boot_1` | `commands/boot_code1.py` | Alternate 5-stage CYBER CLI bootup sequence |
| `F5` | `cooling_stat` | `cooling`, `cool`, `thermal` | `commands/cooling_stat.py` | Cooling loop video feed & thermal telemetry |
| `F6` | `rack_stat` | `rack`, `racks`, `server` | `commands/rack_stat.py` | Server rack telemetry & `rack_stat` video feed |
| `F7` | `fire_stat` | `fire`, `firewall`, `fw` | `commands/fire_stat.py` | Firewall defense telemetry & `fire_stat` video feed |
| `F8` | `attack_p` | `attack`, `predict`, `pred`, `ml` | `commands/attack_p.py` | SIEM/SCM neural attack predictor (Bi-GRU / Bi-LSTM) |
| `F9` | `server_dash` | `server`, `srv`, `schematic`, `wireframe`, `dash` | `commands/server_dash.py` | Interactive 3D wireframe animated schematic of the 42U server system |
| `F10` | `grid_2` | `grid2`, `servers`, `fleet`, `nodes` | `commands/grid_2.py` | Animated 4x3 grid of 12 heterogeneous server nodes |

> **Note:** Video modules (`cooling_stat`, `rack_stat`, `fire_stat`) automatically locate `<command_name>.<ext>` (`.mp4`, `.mov`, `.avi`, `.mkv`, `.webm`) in the same folder as `app_code.py`.

---

## Global Terminal Controls & Built-In Shell Commands

### Global Shortcuts
- `F1`–`F10` — Switch directly between Terminal Home and loaded modules
- `TAB` or `/` — Focus the bottom CLI command bar from any screen
- `Ctrl+C` — Toggle CRT scanlines & vignette on/off
- `Ctrl+B` — Cycle bloom preset (`CRISP` / `RETRO` / `OFF`)
- `Ctrl+M` — Mute / unmute procedural retro sound effects
- `ESC` — Return to Terminal Home (press again on Home to quit)

### Built-In Shell Commands
- `help` / `list` / `ls` — Show all built-in and dynamically loaded commands
- `reload` — Hot-reload all command plugins from `commands/` without restarting
- `crt` — Toggle CRT scanlines and vignette
- `bloom` — Cycle phosphor bloom intensity
- `mute` — Toggle audio mute
- `clear` — Clear terminal output history
- `exit` / `quit` / `shutdown` — Close CYBER CLI

---

## Module-Specific Controls

- **`boot` / `boot1`**: `SPACE` or `R` replay sequence; `1`–`5` jump directly to Stage 1–5.
- **`grid`**: `1`–`8` or click to select a node; `SPACE` simulate threat; `X` isolate node; `R` reset.
- **`cooling_stat` / `rack_stat` / `fire_stat`**: `SPACE` pause/resume video; `R` restart feed.
- **`attack_p`**: `M` switch model (`Bi-GRU` / `Bi-LSTM`); `N` analyze next SIEM/SCM log; `SPACE` pause/resume stream; `R` reset graphs.
- **`server_dash`**: `SPACE` toggle auto-orbit; `V` cycle camera preset (`ORBIT`, `ISO FRONT`, `SIDE PROFILE`, `TOP-DOWN`); `X` toggle Exploded Schematic View; `1`–`6` / `TAB` / click bay to isolate; `Arrow keys` or mouse drag to rotate; `R` reset.
- **`grid_2`**: `Arrow keys` / `TAB` / click to select a server square; `P` ping selected server; `A` toggle simulated alert; `SPACE` pause/resume animations; `R` reset fleet.

---

## Creating a New Command Plugin

Drop a new `.py` file into `commands/` (for example, `commands/my_tool.py`) implementing the plugin contract below, then run `reload` in the terminal:

```python
import pygame
from commands.boot_code import BG_CRT, CYAN_BRIGHT, RetroSoundBank

COMMAND_NAME = "my_tool"
ALIASES = ["tool", "mt"]
HOTKEY = pygame.K_F11          # Optional (or None)
DESCRIPTION = "Custom CYBER CLI module"


class MyToolScreen:
    def __init__(self, width: int, height: int, sound: RetroSoundBank):
        self.w = width
        self.h = height
        self.sound = sound
        self.elapsed = 0.0

    def on_enter(self):
        self.sound.play("ok", volume=0.35)

    def on_exit(self):
        pass

    def handle_event(self, event: pygame.event.Event):
        pass

    def update(self, dt: float):
        self.elapsed += dt

    def draw(self, surf: pygame.Surface):
        surf.fill(BG_CRT)
        pygame.draw.rect(surf, CYAN_BRIGHT, (40, 40, self.w - 80, self.h - 80), 1)


def create_screen(width: int, height: int, sound: RetroSoundBank) -> MyToolScreen:
    return MyToolScreen(width, height, sound)
```
