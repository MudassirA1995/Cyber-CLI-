"""
CYBER CLI — Modular Retro CRT Terminal Runner (app_code.py)
===========================================================
Core terminal host that renders the crisp CRT shell, manages the interactive
CLI command bar, and dynamically discovers command/screen plugins.

How to add new commands later:
    1. Create a new `.py` file inside the `commands/` folder (e.g. `radar_code.py`)
       or in this root folder ending with `_code.py`.
    2. Define `COMMAND_NAME`, optional `HOTKEY` / `ALIASES` / `DESCRIPTION`,
       and `create_screen(width, height, sound)` returning an object with
       `update(dt)` and `draw(surface)`.
    3. Restart `app_code.py` (or type `reload` in the terminal) — your new
       command is automatically registered and runnable!

Controls:
    F1          : Terminal Home (CLI log & command overview)
    F2 / F3 ... : Jump directly to loaded command screens (boot, grid, ...)
    TAB or /    : Focus the bottom CLI prompt from any command screen
    ENTER       : Run typed command
    UP / DOWN   : Browse command history
    CTRL+C      : Toggle CRT scanlines & vignette
    CTRL+B      : Cycle bloom preset (CRISP / RETRO / OFF)
    CTRL+M      : Mute / unmute procedural retro audio
    ESC         : Return to Terminal Home (press again on Home to quit)
"""

import importlib.util
import math
import sys
import time
from pathlib import Path
import pygame

# Ensure local directory is importable for shared helpers
ROOT_DIR = Path(__file__).resolve().parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from commands.boot_code import (
    BG_CRT,
    PANEL_BG,
    CYAN_CORE,
    CYAN_BRIGHT,
    CYAN_MAIN,
    CYAN_MID,
    CYAN_DIM,
    CYAN_DARK,
    OK_MINT,
    WARN_AMBER,
    ALERT_RED,
    CrispCRTProcessor,
    RetroSoundBank,
)

WIDTH, HEIGHT = 1280, 720
FPS = 60
HEADER_H = 44
FOOTER_H = 48
VIEW_H = HEIGHT - HEADER_H - FOOTER_H


# ---------------------------------------------------------------------------
# Dynamic Command Plugin Loader
# ---------------------------------------------------------------------------
class CommandRegistry:
    """Auto-discovers command modules in `commands/*.py` and root `*_code.py`."""

    def __init__(self, root_dir: Path, view_w: int, view_h: int, sound: RetroSoundBank):
        self.root_dir = root_dir
        self.view_w = view_w
        self.view_h = view_h
        self.sound = sound

        self.commands = {}      # canonical name -> dict(name, aliases, hotkey, description, screen, path)
        self.alias_map = {}     # alias -> canonical name
        self.hotkey_map = {}    # pygame key -> canonical name
        self.load_errors = []

    def discover(self):
        self.commands.clear()
        self.alias_map.clear()
        self.hotkey_map.clear()
        self.load_errors.clear()

        candidates = []
        cmd_dir = self.root_dir / "commands"
        if cmd_dir.is_dir():
            candidates.extend(sorted(p for p in cmd_dir.glob("*.py") if not p.name.startswith("_")))

        # Also auto-discover any `*_code.py` dropped directly into the root folder
        candidates.extend(
            sorted(
                p
                for p in self.root_dir.glob("*_code.py")
                if p.name != Path(__file__).name and not p.name.startswith("_")
            )
        )

        # Fallback auto-assigned function keys (F2..F12) if a plugin omits HOTKEY
        next_auto_fkeys = [
            pygame.K_F2, pygame.K_F3, pygame.K_F4, pygame.K_F5, pygame.K_F6,
            pygame.K_F7, pygame.K_F8, pygame.K_F9, pygame.K_F10, pygame.K_F11, pygame.K_F12,
        ]

        for path in candidates:
            try:
                mod_name = f"cyber_cmd_{path.stem}"
                spec = importlib.util.spec_from_file_location(mod_name, str(path))
                if spec is None or spec.loader is None:
                    continue
                module = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(module)

                cmd_name = getattr(module, "COMMAND_NAME", None)
                factory = getattr(module, "create_screen", None)
                if not cmd_name or not callable(factory):
                    continue

                cmd_key = str(cmd_name).strip().lower()
                screen = factory(self.view_w, self.view_h, self.sound)
                aliases = [str(a).strip().lower() for a in getattr(module, "ALIASES", [])]
                desc = str(getattr(module, "DESCRIPTION", "Custom CYBER CLI screen module"))
                hotkey = getattr(module, "HOTKEY", None)

                if hotkey is None:
                    for fk in next_auto_fkeys:
                        if fk not in self.hotkey_map:
                            hotkey = fk
                            break

                entry = {
                    "name": cmd_key,
                    "aliases": aliases,
                    "hotkey": hotkey,
                    "description": desc,
                    "screen": screen,
                    "path": path.name,
                }
                self.commands[cmd_key] = entry
                self.alias_map[cmd_key] = cmd_key
                for a in aliases:
                    self.alias_map[a] = cmd_key
                if hotkey is not None:
                    self.hotkey_map[hotkey] = cmd_key

            except Exception as exc:
                self.load_errors.append(f"{path.name}: {exc}")

    def resolve(self, token: str):
        key = self.alias_map.get(token.strip().lower())
        return self.commands.get(key) if key else None


# ---------------------------------------------------------------------------
# Built-In Terminal Home Screen (F1)
# ---------------------------------------------------------------------------
class TerminalHomeScreen:
    """Interactive CLI console showing command output, system info, and loaded modules."""

    def __init__(self, width: int, height: int):
        self.w = width
        self.h = height
        font_name = self._pick_mono_font()
        self.font_hdr = pygame.font.SysFont(font_name, 19, bold=True)
        self.font_body = pygame.font.SysFont(font_name, 16, bold=True)
        self.font_small = pygame.font.SysFont(font_name, 14, bold=True)
        self.lines = []
        self.max_lines = 26

    @staticmethod
    def _pick_mono_font() -> str:
        available = {f.lower() for f in pygame.font.get_fonts()}
        for c in ("consolas", "dejavusansmono", "couriernew", "lucidaconsole", "monospace"):
            if c in available:
                return c
        return pygame.font.get_default_font()

    def log(self, text: str, color=CYAN_MAIN):
        self.lines.append((text, color))
        if len(self.lines) > self.max_lines:
            self.lines = self.lines[-self.max_lines:]

    def clear(self):
        self.lines.clear()

    def draw(self, surf: pygame.Surface, registry: CommandRegistry):
        surf.fill(BG_CRT)
        mx, my = 28, 18
        outer = pygame.Rect(mx, my, self.w - mx * 2, self.h - my * 2)
        pygame.draw.rect(surf, PANEL_BG, outer)
        pygame.draw.rect(surf, CYAN_MAIN, outer, 2)

        # Left pane: Interactive CLI output log
        split_x = int(outer.w * 0.68)
        log_rect = pygame.Rect(outer.x + 12, outer.y + 12, split_x - 20, outer.h - 24)
        mod_rect = pygame.Rect(log_rect.right + 14, outer.y + 12, outer.right - log_rect.right - 26, outer.h - 24)

        self._draw_box(surf, log_rect, "CYBER CLI // COMMAND SHELL")
        y = log_rect.y + 38
        for text, col in self.lines:
            if y > log_rect.bottom - 22:
                break
            surf.blit(self.font_body.render(text, True, col), (log_rect.x + 14, y))
            y += 22

        # Right pane: Auto-discovered command modules
        self._draw_box(surf, mod_rect, "LOADED COMMAND MODULES")
        y = mod_rect.y + 40
        for name, entry in registry.commands.items():
            fk = pygame.key.name(entry["hotkey"]).upper() if entry["hotkey"] else "--"
            card = pygame.Rect(mod_rect.x + 12, y, mod_rect.w - 24, 68)
            pygame.draw.rect(surf, (12, 23, 28), card)
            pygame.draw.rect(surf, CYAN_DIM, card, 1)

            hdr = f"[{fk}]  {name.upper()}"
            surf.blit(self.font_small.render(hdr, True, OK_MINT), (card.x + 10, card.y + 7))
            surf.blit(self.font_small.render(entry["path"], True, CYAN_MID), (card.right - 135, card.y + 7))
            desc = entry["description"][:42]
            surf.blit(self.font_small.render(desc, True, CYAN_MAIN), (card.x + 10, card.y + 34))
            y += 78

        # Quick drop-in hint at bottom of right pane
        hint_y = mod_rect.bottom - 52
        pygame.draw.line(surf, CYAN_DIM, (mod_rect.x + 12, hint_y - 8), (mod_rect.right - 12, hint_y - 8), 1)
        surf.blit(self.font_small.render("DROP NEW .PY FILES INTO commands/", True, CYAN_BRIGHT), (mod_rect.x + 14, hint_y))
        surf.blit(self.font_small.render("TYPE 'reload' TO LOAD LIVE", True, CYAN_MID), (mod_rect.x + 14, hint_y + 20))

    def _draw_box(self, surf: pygame.Surface, rect: pygame.Rect, title: str):
        pygame.draw.rect(surf, (9, 17, 21), rect)
        pygame.draw.rect(surf, CYAN_MAIN, rect, 2)
        bar = pygame.Rect(rect.x, rect.y, rect.w, 26)
        pygame.draw.rect(surf, CYAN_BRIGHT, bar)
        surf.blit(self.font_small.render(title, True, BG_CRT), (bar.x + 10, bar.y + 4))


# ---------------------------------------------------------------------------
# Main Modular Terminal Application
# ---------------------------------------------------------------------------
class CyberCLITerminalApp:
    def __init__(self):
        pygame.mixer.pre_init(22050, -16, 1, 512)
        pygame.init()
        pygame.display.set_caption("CYBER CLI // MODULAR SECURITY TERMINAL (1280x720)")

        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        self.frame_surf = pygame.Surface((WIDTH, HEIGHT))
        self.view_surf = pygame.Surface((WIDTH, VIEW_H))
        self.clock = pygame.time.Clock()

        font_name = TerminalHomeScreen._pick_mono_font()
        self.font_hdr = pygame.font.SysFont(font_name, 16, bold=True)
        self.font_cli = pygame.font.SysFont(font_name, 17, bold=True)
        self.font_tiny = pygame.font.SysFont(font_name, 13, bold=True)

        self.sound = RetroSoundBank()
        self.crt = CrispCRTProcessor(WIDTH, HEIGHT)
        self.home = TerminalHomeScreen(WIDTH, VIEW_H)
        self.registry = CommandRegistry(ROOT_DIR, WIDTH, VIEW_H, self.sound)
        self.registry.discover()

        self.active_view = "terminal"   # "terminal" or a command name from registry
        self.cli_focused = True
        self.input_text = ""
        self.history = []
        self.history_idx = -1
        self.elapsed = 0.0
        self.running = True

        self._print_welcome()

        # Start automatically in `boot` if boot_code.py is loaded
        if "boot" in self.registry.commands:
            self.switch_view("boot")

    def _print_welcome(self):
        self.home.log("CYBER CLI // MODULAR SECURITY TERMINAL v4.2 READY", OK_MINT)
        self.home.log("Type a command name below or press F1–F12 to switch screens.", CYAN_MAIN)
        self.home.log("Built-in: help | list | reload | clear | crt | bloom | mute | exit", CYAN_MID)
        loaded = ", ".join(self.registry.commands.keys()) or "(none)"
        self.home.log(f"Loaded plugins ({len(self.registry.commands)}): {loaded}", CYAN_BRIGHT)
        for err in self.registry.load_errors:
            self.home.log(f"[PLUGIN ERROR] {err}", ALERT_RED)
        self.home.log("", CYAN_MAIN)

    def switch_view(self, target: str):
        if target == self.active_view:
            if target != "terminal":
                scr = self.registry.commands[target]["screen"]
                if hasattr(scr, "on_enter"):
                    scr.on_enter()
            return

        # Exit previous screen
        if self.active_view != "terminal" and self.active_view in self.registry.commands:
            prev = self.registry.commands[self.active_view]["screen"]
            if hasattr(prev, "on_exit"):
                prev.on_exit()

        self.active_view = target
        self.cli_focused = (target == "terminal")

        if target != "terminal" and target in self.registry.commands:
            nxt = self.registry.commands[target]["screen"]
            if hasattr(nxt, "on_enter"):
                nxt.on_enter()

    def execute_command(self, raw: str):
        cmd_line = raw.strip()
        if not cmd_line:
            return
        self.history.append(cmd_line)
        self.history_idx = -1
        self.home.log(f"root@cyber-cli:~$ {cmd_line}", CYAN_CORE)

        parts = cmd_line.split()
        cmd = parts[0].lower()

        if cmd in ("exit", "quit", "shutdown"):
            self.running = False
            return
        if cmd in ("home", "terminal", "term", "cli"):
            self.switch_view("terminal")
            return
        if cmd == "clear":
            self.home.clear()
            self.switch_view("terminal")
            return
        if cmd == "crt":
            self.crt.enabled = not self.crt.enabled
            self.home.log(f"CRT filter: {'ON' if self.crt.enabled else 'OFF'}", OK_MINT)
            return
        if cmd == "bloom":
            self.crt.cycle_bloom()
            self.home.log(f"Bloom preset: {self.crt.bloom_mode}", OK_MINT)
            return
        if cmd == "mute":
            self.sound.muted = not self.sound.muted
            if self.sound.muted:
                self.sound.stop_all()
            self.home.log(f"Audio: {'MUTED' if self.sound.muted else 'ACTIVE'}", OK_MINT)
            return
        if cmd == "reload":
            self.switch_view("terminal")
            self.registry.discover()
            loaded = ", ".join(self.registry.commands.keys()) or "(none)"
            self.home.log(f"Reloaded plugins ({len(self.registry.commands)}): {loaded}", OK_MINT)
            for err in self.registry.load_errors:
                self.home.log(f"[PLUGIN ERROR] {err}", ALERT_RED)
            return
        if cmd in ("help", "list", "ls"):
            self.switch_view("terminal")
            self.home.log("AVAILABLE COMMANDS:", CYAN_BRIGHT)
            for name, entry in self.registry.commands.items():
                fk = pygame.key.name(entry["hotkey"]).upper() if entry["hotkey"] else "--"
                self.home.log(f"  {name:<10} [{fk}]  {entry['description']}", CYAN_MAIN)
            self.home.log("  reload     [--]  Scan commands/ for new .py command files", CYAN_MID)
            self.home.log("  crt/bloom  [--]  Toggle CRT scanlines or cycle bloom mode", CYAN_MID)
            self.home.log("  mute/clear [--]  Toggle audio or clear terminal log", CYAN_MID)
            return

        entry = self.registry.resolve(cmd)
        if entry is not None:
            self.home.log(f"Launching module [{entry['name'].upper()}] ({entry['path']})...", OK_MINT)
            self.switch_view(entry["name"])
        else:
            self.switch_view("terminal")
            self.home.log(f"Unknown command: '{cmd}'. Type 'help' to list loaded commands.", ALERT_RED)

    def handle_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
                return

            if event.type == pygame.MOUSEBUTTONDOWN:
                # Clicking the bottom CLI bar focuses it; clicking the viewport focuses the active plugin
                if event.pos[1] >= HEIGHT - FOOTER_H:
                    self.cli_focused = True
                elif self.active_view != "terminal":
                    self.cli_focused = False
                    # Translate mouse position into viewport coordinates for the active plugin
                    adj = pygame.event.Event(
                        event.type,
                        {**event.dict, "pos": (event.pos[0], event.pos[1] - HEADER_H)},
                    )
                    scr = self.registry.commands[self.active_view]["screen"]
                    if hasattr(scr, "handle_event"):
                        scr.handle_event(adj)

            elif event.type == pygame.KEYDOWN:
                mods = pygame.key.get_mods()

                # Global hotkeys (work regardless of focus)
                if event.key == pygame.K_F1:
                    self.switch_view("terminal")
                    continue
                if event.key in self.registry.hotkey_map:
                    self.switch_view(self.registry.hotkey_map[event.key])
                    continue
                if (mods & pygame.KMOD_CTRL) and event.key == pygame.K_c:
                    self.crt.enabled = not self.crt.enabled
                    continue
                if (mods & pygame.KMOD_CTRL) and event.key == pygame.K_b:
                    self.crt.cycle_bloom()
                    continue
                if (mods & pygame.KMOD_CTRL) and event.key == pygame.K_m:
                    self.sound.muted = not self.sound.muted
                    if self.sound.muted:
                        self.sound.stop_all()
                    continue
                if event.key == pygame.K_ESCAPE:
                    if self.active_view != "terminal":
                        self.switch_view("terminal")
                    else:
                        self.running = False
                    continue

                # TAB or '/' toggles CLI focus when viewing a plugin screen
                if event.key == pygame.K_TAB and self.active_view != "terminal":
                    self.cli_focused = not self.cli_focused
                    continue
                if not self.cli_focused and event.unicode == "/":
                    self.cli_focused = True
                    continue

                if self.cli_focused:
                    self._handle_cli_key(event)
                elif self.active_view != "terminal":
                    scr = self.registry.commands[self.active_view]["screen"]
                    if hasattr(scr, "handle_event"):
                        scr.handle_event(event)

    def _handle_cli_key(self, event: pygame.event.Event):
        if event.key == pygame.K_RETURN:
            text = self.input_text
            self.input_text = ""
            self.execute_command(text)
        elif event.key == pygame.K_BACKSPACE:
            self.input_text = self.input_text[:-1]
        elif event.key == pygame.K_UP:
            if self.history:
                self.history_idx = min(len(self.history) - 1, self.history_idx + 1)
                self.input_text = self.history[-(self.history_idx + 1)]
        elif event.key == pygame.K_DOWN:
            if self.history_idx > 0:
                self.history_idx -= 1
                self.input_text = self.history[-(self.history_idx + 1)]
            else:
                self.history_idx = -1
                self.input_text = ""
        elif event.unicode and event.unicode.isprintable():
            self.input_text += event.unicode
            self.sound.play("click", volume=0.14)

    def draw_header(self, surf: pygame.Surface):
        bar = pygame.Rect(0, 0, WIDTH, HEADER_H)
        pygame.draw.rect(surf, (9, 18, 22), bar)
        pygame.draw.line(surf, CYAN_MAIN, (0, HEADER_H - 1), (WIDTH, HEADER_H - 1), 2)

        brand = self.font_hdr.render("CYBER CLI", True, OK_MINT)
        surf.blit(brand, (16, 12))

        # Dynamic hotkey tabs (F1:TERM + every loaded plugin)
        x = 138
        tabs = [("terminal", "F1:TERM")]
        for name, entry in self.registry.commands.items():
            fk = pygame.key.name(entry["hotkey"]).upper() if entry["hotkey"] else "--"
            tabs.append((name, f"{fk}:{name.upper()}"))

        for view_id, label in tabs:
            active = (view_id == self.active_view)
            lbl_img = self.font_tiny.render(label, True, BG_CRT if active else CYAN_BRIGHT)
            tab_w = lbl_img.get_width() + 18
            tab_rect = pygame.Rect(x, 8, tab_w, 28)
            pygame.draw.rect(surf, CYAN_BRIGHT if active else CYAN_DARK, tab_rect)
            pygame.draw.rect(surf, CYAN_MAIN, tab_rect, 1)
            surf.blit(lbl_img, (tab_rect.x + 9, tab_rect.y + 6))
            x += tab_w + 8

        # Right-side status: Bloom mode + live clock
        clock_str = time.strftime("%H:%M:%S")
        right_str = f"CRT:{self.crt.bloom_mode if self.crt.enabled else 'OFF'}  |  {clock_str}"
        r_img = self.font_tiny.render(right_str, True, CYAN_MAIN)
        surf.blit(r_img, (WIDTH - r_img.get_width() - 16, 14))

    def draw_footer(self, surf: pygame.Surface):
        y = HEIGHT - FOOTER_H
        bar = pygame.Rect(0, y, WIDTH, FOOTER_H)
        pygame.draw.rect(surf, (8, 16, 20), bar)
        pygame.draw.line(surf, CYAN_BRIGHT if self.cli_focused else CYAN_DIM, (0, y), (WIDTH, y), 2)

        prompt = "root@cyber-cli:~$ "
        p_img = self.font_cli.render(prompt, True, OK_MINT if self.cli_focused else CYAN_MID)
        surf.blit(p_img, (16, y + 13))

        t_img = self.font_cli.render(self.input_text, True, CYAN_CORE)
        tx = 16 + p_img.get_width()
        surf.blit(t_img, (tx, y + 13))

        # Blinking block cursor when CLI has focus
        if self.cli_focused and int(self.elapsed * 2.4) % 2 == 0:
            cx = tx + t_img.get_width() + 2
            pygame.draw.rect(surf, OK_MINT, (cx, y + 13, 10, 20))

        hint = "TAB: focus CLI  |  'help'  |  'reload'  |  ESC: home"
        h_img = self.font_tiny.render(hint, True, CYAN_MID)
        surf.blit(h_img, (WIDTH - h_img.get_width() - 16, y + 16))

    def run(self):
        while self.running:
            dt = self.clock.tick(FPS) / 1000.0
            self.elapsed += dt
            self.handle_events()

            # Update & draw active viewport
            if self.active_view == "terminal":
                self.home.draw(self.view_surf, self.registry)
            else:
                scr = self.registry.commands[self.active_view]["screen"]
                scr.update(dt)
                scr.draw(self.view_surf)

            # Compose full terminal frame + crisp CRT pass
            self.frame_surf.fill(BG_CRT)
            self.frame_surf.blit(self.view_surf, (0, HEADER_H))
            self.draw_header(self.frame_surf)
            self.draw_footer(self.frame_surf)

            self.crt.apply(self.frame_surf, self.screen, self.elapsed)
            pygame.display.flip()

        self.sound.stop_all()
        pygame.quit()
        sys.exit()


if __name__ == "__main__":
    CyberCLITerminalApp().run()
