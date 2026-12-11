"""
CYBER CLI — Defense Node Grid Command Module (commands/grid_code.py)
====================================================================
Interactive 4x2 SOC Defense Infrastructure Grid showing 8 live security nodes
with animated traffic waveforms, segmented load bars, and threat simulation.

Plugin metadata:
    COMMAND_NAME = "grid"
    ALIASES      = ["nodes", "net", "matrix"]
    HOTKEY       = F3

Controls inside Grid screen:
    1 - 8 / Click : Select a defense node
    SPACE         : Trigger a simulated threat / anomaly sweep
    X             : Isolate / restore the selected node
    R             : Reset all nodes to NOMINAL
"""

import math
import random
import sys
import pygame

from pathlib import Path
_ROOT = str(Path(__file__).resolve().parent.parent)
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

from commands.boot_code import (
    WIDTH,
    HEIGHT,
    FPS,
    BG_CRT,
    PANEL_BG,
    CARD_BG,
    CYAN_CORE,
    CYAN_BRIGHT,
    CYAN_MAIN,
    CYAN_MID,
    CYAN_DIM,
    CYAN_DARK,
    OK_MINT,
    OK_BG,
    WARN_AMBER,
    ALERT_RED,
    ALERT_BG,
    CrispCRTProcessor,
    RetroSoundBank,
)

# Plugin registration metadata read by app_code.py
COMMAND_NAME = "grid"
ALIASES = ["nodes", "net", "matrix"]
HOTKEY = pygame.K_F3
DESCRIPTION = "Live 4x2 Cyber Defense Node & Telemetry Grid"


class CyberGridScreen:
    """Interactive 4x2 SOC node grid with live waveforms & threat quarantine."""

    NODE_DEFS = [
        ("FIREWALL-01", "INGRESS EDGE",  "10.0.1.10", 42),
        ("IDS-CORE-02", "SURICATA DPI",  "10.0.1.22", 58),
        ("SIEM-HUB-03", "LOG PIPELINE",  "10.0.2.14", 65),
        ("IAM-GATE-04", "ZERO-TRUST",    "10.0.2.30", 31),
        ("VAULT-KMS-05","AES-256 HSM",   "10.0.3.08", 24),
        ("EDR-FLEET-06","128 ENDPOINTS", "10.0.4.19", 51),
        ("HONEYPOT-07", "DECOY SUBNET",  "10.0.9.99", 18),
        ("VPN-MESH-08", "WIREGUARD",     "10.0.5.04", 39),
    ]

    def __init__(self, width: int, height: int, sound: RetroSoundBank):
        self.w = width
        self.h = height
        self.sound = sound
        self.elapsed = 0.0
        self.selected = 0

        font_name = self._pick_mono_font()
        self.font_hdr = pygame.font.SysFont(font_name, 18, bold=True)
        self.font_card = pygame.font.SysFont(font_name, 15, bold=True)
        self.font_small = pygame.font.SysFont(font_name, 13, bold=True)
        self.font_tiny = pygame.font.SysFont(font_name, 11, bold=True)

        self.card_rects = []
        self.nodes = []
        self.reset_nodes()

    @staticmethod
    def _pick_mono_font() -> str:
        available = {f.lower() for f in pygame.font.get_fonts()}
        for c in ("consolas", "dejavusansmono", "couriernew", "lucidaconsole", "monospace"):
            if c in available:
                return c
        return pygame.font.get_default_font()

    def reset_nodes(self):
        self.nodes = []
        for idx, (name, role, ip, base_load) in enumerate(self.NODE_DEFS):
            self.nodes.append(
                {
                    "name": name,
                    "role": role,
                    "ip": ip,
                    "base_load": base_load,
                    "load": float(base_load),
                    "status": "NOMINAL",   # NOMINAL | ELEVATED | ALERT | ISOLATED
                    "phase": idx * 1.15,
                    "history": [base_load + random.uniform(-6, 6) for _ in range(36)],
                }
            )

    def on_enter(self):
        self.sound.play("blip", volume=0.22)

    def handle_event(self, event: pygame.event.Event) -> bool:
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for idx, rect in enumerate(self.card_rects):
                if rect.collidepoint(event.pos):
                    self.selected = idx
                    self.sound.play("click", volume=0.18)
                    return True
        elif event.type == pygame.KEYDOWN:
            if pygame.K_1 <= event.key <= pygame.K_8:
                self.selected = event.key - pygame.K_1
                self.sound.play("click", volume=0.18)
                return True
            if event.key == pygame.K_SPACE:
                # Simulate an intrusion spike on a random node
                target = random.randrange(len(self.nodes))
                self.nodes[target]["status"] = random.choice(["ELEVATED", "ALERT"])
                self.nodes[target]["load"] = random.uniform(82, 97)
                self.selected = target
                self.sound.play("blip", volume=0.30)
                return True
            if event.key == pygame.K_x:
                node = self.nodes[self.selected]
                if node["status"] == "ISOLATED":
                    node["status"] = "NOMINAL"
                    node["load"] = float(node["base_load"])
                    self.sound.play("ok", volume=0.30)
                else:
                    node["status"] = "ISOLATED"
                    node["load"] = 0.0
                    self.sound.play("click", volume=0.28)
                return True
            if event.key == pygame.K_r:
                self.reset_nodes()
                self.sound.play("ok", volume=0.30)
                return True
        return False

    def update(self, dt: float):
        self.elapsed += dt
        sample_tick = int(self.elapsed * 12) != int((self.elapsed - dt) * 12)

        for node in self.nodes:
            if node["status"] == "ISOLATED":
                target = 0.0
            elif node["status"] == "ALERT":
                target = 88.0 + 9.0 * math.sin(self.elapsed * 5.2 + node["phase"])
            elif node["status"] == "ELEVATED":
                target = 72.0 + 8.0 * math.sin(self.elapsed * 3.4 + node["phase"])
            else:
                target = node["base_load"] + 10.0 * math.sin(self.elapsed * 1.8 + node["phase"]) + 4.0 * math.sin(self.elapsed * 4.3 + node["phase"])

            node["load"] = max(0.0, min(100.0, target))
            if sample_tick:
                node["history"].append(node["load"])
                if len(node["history"]) > 36:
                    node["history"].pop(0)

    def draw(self, surf: pygame.Surface):
        surf.fill(BG_CRT)
        mx, my = 28, 16
        outer = pygame.Rect(mx, my, self.w - mx * 2, self.h - my * 2)
        pygame.draw.rect(surf, PANEL_BG, outer)
        pygame.draw.rect(surf, CYAN_MAIN, outer, 2)

        # Header strip
        hdr = pygame.Rect(outer.x + 12, outer.y + 10, outer.w - 24, 34)
        pygame.draw.rect(surf, CYAN_DARK, hdr)
        pygame.draw.rect(surf, CYAN_MAIN, hdr, 1)
        surf.blit(self.font_hdr.render("SOC DEFENSE NODE GRID // LIVE TELEMETRY (4x2)", True, CYAN_BRIGHT), (hdr.x + 12, hdr.y + 6))
        hint = "1-8 / CLICK: SELECT   |   SPACE: SIMULATE THREAT   |   X: ISOLATE   |   R: RESET"
        h_img = self.font_tiny.render(hint, True, CYAN_MID)
        surf.blit(h_img, (hdr.right - h_img.get_width() - 12, hdr.y + 10))

        # 4x2 Node Grid
        grid_top = hdr.bottom + 14
        grid_h = outer.bottom - grid_top - 48
        cols, rows = 4, 2
        gap_x, gap_y = 14, 14
        card_w = (outer.w - 24 - gap_x * (cols - 1)) // cols
        card_h = (grid_h - gap_y * (rows - 1)) // rows

        self.card_rects = []
        for idx, node in enumerate(self.nodes):
            c = idx % cols
            r = idx // cols
            x = outer.x + 12 + c * (card_w + gap_x)
            y = grid_top + r * (card_h + gap_y)
            rect = pygame.Rect(x, y, card_w, card_h)
            self.card_rects.append(rect)
            self._draw_node_card(surf, rect, idx, node, selected=(idx == self.selected))

        # Bottom summary strip for selected node
        sel = self.nodes[self.selected]
        foot_y = outer.bottom - 32
        pygame.draw.line(surf, CYAN_DIM, (outer.x + 12, foot_y - 4), (outer.right - 12, foot_y - 4), 1)
        summary = (
            f"SELECTED: [{self.selected + 1}] {sel['name']} ({sel['role']})   "
            f"IP: {sel['ip']}   LOAD: {sel['load']:04.1f}%   STATE: {sel['status']}"
        )
        col = self._status_color(sel["status"])
        surf.blit(self.font_small.render(summary, True, col), (outer.x + 14, foot_y + 4))

    def _draw_node_card(self, surf: pygame.Surface, rect: pygame.Rect, idx: int, node: dict, selected: bool):
        st = node["status"]
        st_col = self._status_color(st)

        pygame.draw.rect(surf, CARD_BG, rect)
        pygame.draw.rect(surf, CYAN_BRIGHT if selected else CYAN_DIM, rect, 2 if selected else 1)
        self._draw_corner_brackets(surf, rect, CYAN_CORE if selected else st_col, size=10)

        # Top title bar
        tbar = pygame.Rect(rect.x + 8, rect.y + 8, rect.w - 16, 24)
        pygame.draw.rect(surf, CYAN_DARK, tbar)
        surf.blit(self.font_card.render(f"{idx + 1}. {node['name']}", True, CYAN_CORE), (tbar.x + 8, tbar.y + 3))

        # Status badge
        badge = self.font_tiny.render(st, True, st_col)
        surf.blit(badge, (tbar.right - badge.get_width() - 8, tbar.y + 5))

        # Role & IP
        surf.blit(self.font_tiny.render(f"{node['role']}  //  {node['ip']}", True, CYAN_MID), (rect.x + 12, tbar.bottom + 8))

        # Live waveform box
        wf = pygame.Rect(rect.x + 12, tbar.bottom + 28, rect.w - 24, rect.h - 116)
        pygame.draw.rect(surf, BG_CRT, wf)
        pygame.draw.rect(surf, CYAN_DIM, wf, 1)

        # Subtle CAD grid inside waveform
        for gy in range(wf.y + 18, wf.bottom, 18):
            pygame.draw.line(surf, (14, 34, 42), (wf.x + 1, gy), (wf.right - 1, gy), 1)
        for gx in range(wf.x + 28, wf.right, 28):
            pygame.draw.line(surf, (14, 34, 42), (gx, wf.y + 1), (gx, wf.bottom - 1), 1)

        pts = []
        hist = node["history"]
        for i, val in enumerate(hist):
            px = wf.x + 4 + int((wf.w - 8) * (i / max(1, len(hist) - 1)))
            py = wf.bottom - 4 - int((wf.h - 8) * (val / 100.0))
            pts.append((px, py))
        if len(pts) >= 2:
            pygame.draw.lines(surf, st_col, False, pts, 2)

        # Segmented load bar at bottom of card
        bar_y = wf.bottom + 12
        surf.blit(self.font_tiny.render(f"TRAFFIC LOAD: {node['load']:04.1f}%", True, CYAN_MAIN), (rect.x + 12, bar_y))
        seg_y = bar_y + 16
        segs = 18
        seg_w = (rect.w - 24 - (segs - 1) * 3) // segs
        lit = int((node["load"] / 100.0) * segs)
        for s in range(segs):
            sx = rect.x + 12 + s * (seg_w + 3)
            col = st_col if s < lit else CYAN_DARK
            pygame.draw.rect(surf, col, (sx, seg_y, seg_w, 12))

    @staticmethod
    def _status_color(status: str):
        if status == "ALERT":
            return ALERT_RED
        if status == "ELEVATED":
            return WARN_AMBER
        if status == "ISOLATED":
            return CYAN_MID
        return OK_MINT

    @staticmethod
    def _draw_corner_brackets(surf: pygame.Surface, rect: pygame.Rect, color, size: int = 10):
        x1, y1, x2, y2 = rect.left, rect.top, rect.right - 1, rect.bottom - 1
        for pts in (
            [(x1, y1 + size), (x1, y1), (x1 + size, y1)],
            [(x2 - size, y1), (x2, y1), (x2, y1 + size)],
            [(x1, y2 - size), (x1, y2), (x1 + size, y2)],
            [(x2 - size, y2), (x2, y2), (x2, y2 - size)],
        ):
            pygame.draw.lines(surf, color, False, pts, 2)


# ---------------------------------------------------------------------------
# Plugin Factory (required by app_code.py)
# ---------------------------------------------------------------------------
def create_screen(width: int, height: int, sound: RetroSoundBank):
    return CyberGridScreen(width, height, sound)


# ---------------------------------------------------------------------------
# Standalone Execution Support
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    pygame.mixer.pre_init(22050, -16, 1, 512)
    pygame.init()
    pygame.display.set_caption("CYBER CLI // DEFENSE NODE GRID (STANDALONE)")
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    buf = pygame.Surface((WIDTH, HEIGHT))
    clock = pygame.time.Clock()
    snd = RetroSoundBank()
    crt = CrispCRTProcessor(WIDTH, HEIGHT)
    grid = CyberGridScreen(WIDTH, HEIGHT, snd)

    running = True
    while running:
        dt = clock.tick(FPS) / 1000.0
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                running = False
            elif ev.type == pygame.KEYDOWN and ev.key in (pygame.K_ESCAPE, pygame.K_q):
                running = False
            else:
                grid.handle_event(ev)
        grid.update(dt)
        grid.draw(buf)
        crt.apply(buf, screen, grid.elapsed)
        pygame.display.flip()
    snd.stop_all()
    pygame.quit()
    sys.exit()
