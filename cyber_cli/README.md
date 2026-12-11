# CYBER CLI — Modular Pygame Terminal

## Folder Structure

```text
cyber_cli/
├── app_code.py            # Main terminal runner + automatic plugin loader
├── commands/
│   ├── __init__.py
│   ├── boot_code.py       # F2 / `boot`  — 5-stage CYBER CLI retro CRT bootup
│   └── grid_code.py       # F3 / `grid`  — Live 4x2 SOC defense node grid
└── README.md
```

## Quick Start

```bash
pip install pygame
python app_code.py
```

## Controls

- `F1` — Terminal Home (CLI shell + loaded module list)
- `F2` / `boot` — 5-stage CYBER CLI bootup sequence (`1`–`5` jump stages, `R`/`SPACE` replay)
- `F3` / `grid` — Interactive 4×2 Defense Node Grid (`1`–`8`/click select, `SPACE` simulate threat, `X` isolate, `R` reset)
- `TAB` or `/` — Focus the bottom CLI command bar from any screen
- `Ctrl+C` — Toggle CRT scanlines & vignette
- `Ctrl+B` — Cycle bloom preset (`CRISP` / `RETRO` / `OFF`)
- `Ctrl+M` — Mute / unmute procedural retro sound
- `ESC` — Return to Terminal Home (press again on Home to quit)

## Adding New Command Files Later

Drop any new `.py` file into `commands/` (for example `commands/scanner_code.py`) using this minimal template, then type `reload` in the terminal (or restart `app_code.py`):

```python
import pygame

COMMAND_NAME = "scan"
ALIASES = ["scanner", "ports"]
HOTKEY = pygame.K_F4          # Optional (auto-assigned if omitted)
DESCRIPTION = "Live network port scanner"

class ScannerScreen:
    def __init__(self, width, height, sound):
        self.w, self.h, self.sound = width, height, sound

    def on_enter(self):
        pass

    def handle_event(self, event):
        return False

    def update(self, dt):
        pass

    def draw(self, surf):
        surf.fill((7, 13, 15))

def create_screen(width, height, sound):
    return ScannerScreen(width, height, sound)
```
