"""
CYBER CLI — Animated Server Fleet Grid Module (commands/grid_2.py)
==================================================================
Drop this file into `cyber_cli/commands/` — no changes to `app_code.py` needed.
Restart `app_code.py` (or type `reload`) and run `grid_2` (or press F10).

Features:
    - 4x3 animated grid of 12 distinct servers; each square renders a custom
      live animated schematic depicting that specific server's architecture:
        * Firewall packet barrier, Spine Switch crossbar, IAM verification ring,
          SIEM log ingestion bars, Neural GRU graph, K8s container pods,
          SQL cluster cylinders, NVMe drive sleds, HSM crypto vault,
          DNS radar sweep, Liquid Cooling turbines, and PSU/UPS waveform.
    - Interactive selection (click any server tile or use Arrow keys / TAB)
    - Right-hand live server inspector with rolling sparkline & fleet event log
    - Interactive Ping (`P`) and Alert/Failover simulation (`A`)

Controls inside Grid 2 screen:
    ARROWS / CLICK : Select server square in the 4x3 grid
    TAB            : Cycle to next server
    P              : Ping selected server (triggers pulse + telemetry reply)
    A              : Trigger / clear a simulated server alert on selected node
    SPACE          : Pause / resume animations
    R              : Reset all servers to nominal state
"""

import math
import random
import sys
from pathlib import Path
import pygame

_THIS_DIR = Path(__file__).resolve().parent
_APP_DIR = _THIS_DIR.parent if _THIS_DIR.name == "commands" else _THIS_DIR
if str(_APP_DIR) not in sys.path:
    sys.path.insert(0, str(_APP_DIR))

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

# ---------------------------------------------------------------------------
# Plugin Metadata (auto-discovered by app_code.py)
# ---------------------------------------------------------------------------
COMMAND_NAME = "grid_2"
ALIASES = ["grid2", "servers", "fleet", "nodes"]
HOTKEY = pygame.K_F10
DESCRIPTION = "Animated 4x3 grid of 12 distinct server nodes"


# ---------------------------------------------------------------------------
# Font Helper
# ---------------------------------------------------------------------------
def load_mono_font(size: int, bold: bool = False) -> pygame.font.Font:
    for name in ("consolas", "dejavusansmono", "liberationmono", "couriernew", "monospace"):
        path = pygame.font.match_font(name, bold=bold)
        if path:
            return pygame.font.Font(path, size)
    return pygame.font.SysFont(None, size, bold=bold)


# ---------------------------------------------------------------------------
# 12 Heterogeneous Server Definitions (4 cols x 3 rows)
# ---------------------------------------------------------------------------
SERVER_CATALOG = [
    {
        "id": "EDGE-FW-01",
        "role": "FIREWALL",
        "ip": "10.0.1.1",
        "kind": "firewall",
        "cpu": 48.0,
        "mem": 52.0,
        "temp": 41.0,
        "net": 64.0,
        "uptime": "142d 09h",
    },
    {
        "id": "CORE-SW-02",
        "role": "SPINE SWITCH",
        "ip": "10.0.1.2",
        "kind": "switch",
        "cpu": 34.0,
        "mem": 40.0,
        "temp": 38.0,
        "net": 182.0,
        "uptime": "219d 14h",
    },
    {
        "id": "AUTH-IAM-03",
        "role": "ZERO-TRUST IAM",
        "ip": "10.0.1.10",
        "kind": "iam",
        "cpu": 42.0,
        "mem": 58.0,
        "temp": 43.0,
        "net": 28.0,
        "uptime": "88d 04h",
    },
    {
        "id": "SIEM-LOG-04",
        "role": "SIEM INGEST",
        "ip": "10.0.2.14",
        "kind": "siem",
        "cpu": 74.0,
        "mem": 79.0,
        "temp": 54.0,
        "net": 115.0,
        "uptime": "64d 21h",
    },
    {
        "id": "AI-GRU-05",
        "role": "NEURAL GRU",
        "ip": "10.0.2.20",
        "kind": "neural",
        "cpu": 84.0,
        "mem": 86.0,
        "temp": 61.0,
        "net": 94.0,
        "uptime": "31d 11h",
    },
    {
        "id": "APP-K8S-06",
        "role": "K8S CLUSTER",
        "ip": "10.0.3.10",
        "kind": "k8s",
        "cpu": 66.0,
        "mem": 71.0,
        "temp": 51.0,
        "net": 78.0,
        "uptime": "105d 02h",
    },
    {
        "id": "DB-SQL-07",
        "role": "SQL PRIMARY",
        "ip": "10.0.3.25",
        "kind": "database",
        "cpu": 61.0,
        "mem": 82.0,
        "temp": 49.0,
        "net": 88.0,
        "uptime": "190d 18h",
    },
    {
        "id": "SAN-NVME-08",
        "role": "NVME STORAGE",
        "ip": "10.0.3.40",
        "kind": "storage",
        "cpu": 39.0,
        "mem": 64.0,
        "temp": 42.0,
        "net": 146.0,
        "uptime": "219d 14h",
    },
    {
        "id": "HSM-KMS-09",
        "role": "CRYPTO VAULT",
        "ip": "10.0.4.5",
        "kind": "vault",
        "cpu": 27.0,
        "mem": 33.0,
        "temp": 36.0,
        "net": 19.0,
        "uptime": "312d 07h",
    },
    {
        "id": "DNS-SINK-10",
        "role": "DNS RESOLVER",
        "ip": "10.0.4.12",
        "kind": "dns",
        "cpu": 31.0,
        "mem": 44.0,
        "temp": 37.0,
        "net": 52.0,
        "uptime": "176d 12h",
    },
    {
        "id": "COOL-CH-11",
        "role": "LIQUID CHILLER",
        "ip": "10.0.5.3",
        "kind": "cooling",
        "cpu": 56.0,
        "mem": 29.0,
        "temp": 23.5,
        "net": 8.0,
        "uptime": "219d 14h",
    },
    {
        "id": "UPS-PWR-12",
        "role": "REDUNDANT PSU",
        "ip": "10.0.5.9",
        "kind": "power",
        "cpu": 44.0,
        "mem": 22.0,
        "temp": 35.0,
        "net": 4.0,
        "uptime": "365d 00h",
    },
]


# ---------------------------------------------------------------------------
# Animated Server Fleet Grid Screen
# ---------------------------------------------------------------------------
class ServerGrid2Screen:
    """4x3 animated grid where each square depicts and animates a distinct server."""

    COLS = 4
    ROWS = 3

    def __init__(self, width: int, height: int, sound: RetroSoundBank):
        self.w = width
        self.h = height
        self.sound = sound

        self.elapsed = 0.0
        self.paused = False
        self.selected_idx = 0
        self.tile_rects: list[pygame.Rect] = []
        self.event_log: list[tuple[str, tuple[int, int, int]]] = []
        self.log_timer = 0.0
        self.spark_timer = 0.0

        # Live runtime state per server node
        self.nodes: list[dict] = []
        self._reset_fleet()

        # Layout regions (1280x720)
        self.grid_area = pygame.Rect(18, 78, 948, 570)
        self.side_rect = pygame.Rect(978, 78, 284, 570)

        # Fonts
        self.f_title = load_mono_font(20, bold=True)
        self.f_sub = load_mono_font(12, bold=False)
        self.f_hdr = load_mono_font(13, bold=True)
        self.f_bold = load_mono_font(12, bold=True)
        self.f_small = load_mono_font(11, bold=False)
        self.f_tiny = load_mono_font(10, bold=True)
        self.f_metric = load_mono_font(17, bold=True)

    def _reset_fleet(self):
        self.nodes = []
        for idx, cfg in enumerate(SERVER_CATALOG):
            self.nodes.append({
                "cfg": cfg,
                "cpu": cfg["cpu"],
                "mem": cfg["mem"],
                "temp": cfg["temp"],
                "net": cfg["net"],
                "status": "ONLINE",  # ONLINE | WARN | ALERT
                "phase": random.uniform(0.0, math.tau),
                "ping_flash": 0.0,
                "history": [cfg["cpu"] + random.uniform(-4.0, 4.0) for _ in range(36)],
                # Per-node animated seeds
                "seed": idx * 17 + 5,
            })
        self.event_log = [
            ("FLEET MATRIX INITIALIZED (12/12)", OK_MINT),
            ("HEARTBEAT SYNC: ALL NODES OK", CYAN_MAIN),
            ("TELEMETRY STREAM ACTIVE @ 60Hz", CYAN_BRIGHT),
        ]

    def _push_log(self, text: str, color: tuple[int, int, int] = CYAN_MAIN):
        self.event_log.append((text[:34], color))
        self.event_log = self.event_log[-10:]

    # -- Plugin lifecycle hooks ---------------------------------------------
    def on_enter(self):
        self.sound.play("relay_heavy", volume=0.40)
        self.sound.play("ok", volume=0.30)

    def on_exit(self):
        pass

    def handle_event(self, event: pygame.event.Event):
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_SPACE:
                self.paused = not self.paused
                self.sound.play("click", volume=0.35)
                self._push_log("ANIMATION PAUSED" if self.paused else "ANIMATION RESUMED", WARN_AMBER if self.paused else OK_MINT)
            elif event.key == pygame.K_RIGHT:
                self.selected_idx = (self.selected_idx + 1) % len(self.nodes)
                self.sound.play("click", volume=0.28)
            elif event.key == pygame.K_LEFT:
                self.selected_idx = (self.selected_idx - 1) % len(self.nodes)
                self.sound.play("click", volume=0.28)
            elif event.key == pygame.K_DOWN:
                self.selected_idx = (self.selected_idx + self.COLS) % len(self.nodes)
                self.sound.play("click", volume=0.28)
            elif event.key == pygame.K_UP:
                self.selected_idx = (self.selected_idx - self.COLS) % len(self.nodes)
                self.sound.play("click", volume=0.28)
            elif event.key == pygame.K_TAB:
                self.selected_idx = (self.selected_idx + 1) % len(self.nodes)
                self.sound.play("blip", volume=0.30)
            elif event.key == pygame.K_p:
                node = self.nodes[self.selected_idx]
                node["ping_flash"] = 1.0
                ms = random.uniform(0.35, 1.85)
                self._push_log(f"PING {node['cfg']['id']}: {ms:.2f}ms OK", OK_MINT)
                self.sound.play("ok", volume=0.35)
            elif event.key == pygame.K_a:
                node = self.nodes[self.selected_idx]
                if node["status"] == "ALERT":
                    node["status"] = "ONLINE"
                    self._push_log(f"{node['cfg']['id']} CLEARED -> ONLINE", OK_MINT)
                    self.sound.play("ok", volume=0.32)
                else:
                    node["status"] = "ALERT"
                    self._push_log(f"ALERT: {node['cfg']['id']} ANOMALY", ALERT_RED)
                    self.sound.play("relay_heavy", volume=0.45)
            elif event.key == pygame.K_r:
                self._reset_fleet()
                self.sound.play("ok", volume=0.35)

        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for idx, rect in enumerate(self.tile_rects):
                if rect.collidepoint(event.pos):
                    self.selected_idx = idx
                    self.nodes[idx]["ping_flash"] = 0.75
                    self.sound.play("blip", volume=0.32)
                    break

    # -- Update simulation --------------------------------------------------
    def update(self, dt: float):
        if self.paused:
            return
        self.elapsed += dt

        for node in self.nodes:
            cfg = node["cfg"]
            p = node["phase"]
            w = math.sin(self.elapsed * 1.5 + p) * 0.65 + math.sin(self.elapsed * 3.3 + p * 1.4) * 0.35
            alert_boost = 24.0 if node["status"] == "ALERT" else 0.0

            node["cpu"] = max(8.0, min(99.0, cfg["cpu"] + w * 8.5 + alert_boost))
            node["mem"] = max(10.0, min(98.0, cfg["mem"] + math.sin(self.elapsed * 0.7 + p) * 3.5 + alert_boost * 0.3))
            node["temp"] = max(18.0, min(86.0, cfg["temp"] + w * 2.6 + alert_boost * 0.5))
            node["net"] = max(1.0, cfg["net"] + w * (cfg["net"] * 0.16))

            if node["status"] != "ALERT":
                node["status"] = "WARN" if node["cpu"] > 85.0 or node["temp"] > 62.0 else "ONLINE"

            if node["ping_flash"] > 0.0:
                node["ping_flash"] = max(0.0, node["ping_flash"] - dt * 1.8)

        # Rolling sparkline sample (~8 Hz)
        self.spark_timer += dt
        if self.spark_timer >= 0.125:
            self.spark_timer = 0.0
            for node in self.nodes:
                node["history"].append(node["cpu"])
                node["history"] = node["history"][-36:]

        # Periodic fleet telemetry heartbeat event
        self.log_timer += dt
        if self.log_timer >= 3.2:
            self.log_timer = 0.0
            n = random.choice(self.nodes)
            cid = n["cfg"]["id"]
            if n["status"] == "ALERT":
                self._push_log(f"WARN {cid} CPU {n['cpu']:.0f}% SPIKE", ALERT_RED)
            else:
                self._push_log(f"SYNC {cid} {n['net']:.0f}Gbps OK", CYAN_MAIN)
            self.sound.play("muthur_chirp", volume=0.06)

    # -- Main Draw Routine --------------------------------------------------
    def draw(self, surf: pygame.Surface):
        surf.fill(BG_CRT)
        self._draw_header(surf)
        self._draw_server_grid(surf)
        self._draw_side_inspector(surf)
        self._draw_footer(surf)

    def _draw_header(self, surf: pygame.Surface):
        hdr = pygame.Rect(18, 12, self.w - 36, 56)
        pygame.draw.rect(surf, PANEL_BG, hdr)
        pygame.draw.rect(surf, CYAN_DIM, hdr, 1)

        title = self.f_title.render("CYBER CLI // SERVER FLEET MATRIX [GRID_2]", True, CYAN_CORE)
        surf.blit(title, (hdr.left + 14, hdr.top + 7))

        alerts = sum(1 for n in self.nodes if n["status"] == "ALERT")
        avg_cpu = sum(n["cpu"] for n in self.nodes) / len(self.nodes)
        tot_net = sum(n["net"] for n in self.nodes)
        sub_txt = (
            f"TOPOLOGY: 4x3 HETEROGENEOUS FLEET  |  ONLINE: {12 - alerts}/12  |  "
            f"AVG LOAD: {avg_cpu:4.1f}%  |  AGGREGATE BUS: {tot_net:5.0f} Gbps"
        )
        surf.blit(self.f_sub.render(sub_txt, True, CYAN_MAIN), (hdr.left + 14, hdr.top + 33))

        # Status pill on right
        pill = pygame.Rect(hdr.right - 224, hdr.top + 10, 210, 36)
        if alerts > 0:
            pygame.draw.rect(surf, ALERT_BG, pill)
            pygame.draw.rect(surf, ALERT_RED, pill, 1)
            surf.blit(self.f_bold.render(f"FLEET ALERT ({alerts} NODE)", True, ALERT_RED), (pill.left + 12, pill.top + 5))
            surf.blit(self.f_tiny.render("PRESS [A] TO CLEAR / INSPECT", True, CYAN_CORE), (pill.left + 12, pill.top + 20))
        else:
            pygame.draw.rect(surf, OK_BG, pill)
            pygame.draw.rect(surf, OK_MINT, pill, 1)
            surf.blit(self.f_bold.render("FLEET STATUS: NOMINAL", True, OK_MINT), (pill.left + 12, pill.top + 5))
            surf.blit(self.f_tiny.render("ALL 12 SERVERS STREAMING", True, CYAN_CORE), (pill.left + 12, pill.top + 20))

    def _draw_server_grid(self, surf: pygame.Surface):
        gap = 12
        tile_w = (self.grid_area.width - gap * (self.COLS - 1)) // self.COLS
        tile_h = (self.grid_area.height - gap * (self.ROWS - 1)) // self.ROWS
        self.tile_rects = []

        for idx, node in enumerate(self.nodes):
            col = idx % self.COLS
            row = idx // self.COLS
            tx = self.grid_area.left + col * (tile_w + gap)
            ty = self.grid_area.top + row * (tile_h + gap)
            rect = pygame.Rect(tx, ty, tile_w, tile_h)
            self.tile_rects.append(rect)
            self._draw_server_tile(surf, rect, node, idx == self.selected_idx)

    def _draw_server_tile(
        self, surf: pygame.Surface, rect: pygame.Rect, node: dict, is_selected: bool
    ):
        cfg = node["cfg"]
        status = node["status"]

        if status == "ALERT":
            accent = ALERT_RED
            bg_tint = (28, 12, 16)
        elif status == "WARN":
            accent = WARN_AMBER
            bg_tint = CARD_BG
        else:
            accent = OK_MINT if is_selected else CYAN_BRIGHT
            bg_tint = (14, 30, 36) if is_selected else CARD_BG

        pygame.draw.rect(surf, bg_tint, rect)
        border_col = CYAN_CORE if is_selected else (ALERT_RED if status == "ALERT" else CYAN_DIM)
        pygame.draw.rect(surf, border_col, rect, 2 if is_selected else 1)

        # Corner selection ticks
        if is_selected or node["ping_flash"] > 0.05:
            tk = 9
            tcol = OK_MINT if node["ping_flash"] > 0.05 else CYAN_CORE
            for x, y, dx, dy in (
                (rect.left, rect.top, 1, 1),
                (rect.right - 1, rect.top, -1, 1),
                (rect.left, rect.bottom - 1, 1, -1),
                (rect.right - 1, rect.bottom - 1, -1, -1),
            ):
                pygame.draw.line(surf, tcol, (x, y), (x + dx * tk, y), 2)
                pygame.draw.line(surf, tcol, (x, y), (x, y + dy * tk), 2)

        # Top header bar inside tile
        hdr_h = 24
        pygame.draw.rect(surf, PANEL_BG, (rect.left + 1, rect.top + 1, rect.width - 2, hdr_h))
        pygame.draw.line(surf, CYAN_DIM, (rect.left, rect.top + hdr_h), (rect.right, rect.top + hdr_h), 1)
        surf.blit(self.f_bold.render(cfg["id"], True, CYAN_CORE if is_selected else CYAN_BRIGHT), (rect.left + 8, rect.top + 5))

        # Blinking status LED
        blink = (math.sin(self.elapsed * (8.0 if status == "ALERT" else 3.2) + node["phase"]) > -0.2)
        led_col = accent if blink else CYAN_DARK
        pygame.draw.circle(surf, led_col, (rect.right - 12, rect.top + 12), 4)

        # Animated server schematic canvas (middle of square)
        anim_rect = pygame.Rect(rect.left + 8, rect.top + hdr_h + 6, rect.width - 16, rect.height - hdr_h - 46)
        pygame.draw.rect(surf, (8, 15, 19), anim_rect)
        pygame.draw.rect(surf, (18, 44, 54), anim_rect, 1)

        old_clip = surf.get_clip()
        surf.set_clip(anim_rect)
        self._draw_server_animation(surf, anim_rect, node, accent)
        surf.set_clip(old_clip)

        # Ping expanding ring overlay
        if node["ping_flash"] > 0.02:
            rad = int((1.0 - node["ping_flash"]) * (anim_rect.width * 0.45)) + 6
            pygame.draw.circle(surf, OK_MINT, anim_rect.center, rad, 1)

        # Bottom telemetry bar inside tile
        bot_y = rect.bottom - 34
        role_s = self.f_tiny.render(cfg["role"], True, CYAN_MID)
        surf.blit(role_s, (rect.left + 8, bot_y))
        temp_col = ALERT_RED if node["temp"] > 65 else (WARN_AMBER if node["temp"] > 56 else CYAN_MAIN)
        surf.blit(self.f_tiny.render(f"{node['temp']:4.1f}C", True, temp_col), (rect.right - 42, bot_y))

        # CPU mini-bar
        bar_r = pygame.Rect(rect.left + 8, rect.bottom - 16, rect.width - 58, 8)
        pygame.draw.rect(surf, CYAN_DARK, bar_r)
        fill_w = int(bar_r.width * (node["cpu"] / 100.0))
        bar_col = ALERT_RED if status == "ALERT" else (WARN_AMBER if node["cpu"] > 80 else OK_MINT)
        pygame.draw.rect(surf, bar_col, (bar_r.left, bar_r.top, fill_w, bar_r.height))
        pygame.draw.rect(surf, CYAN_DIM, bar_r, 1)
        surf.blit(self.f_tiny.render(f"{node['cpu']:3.0f}%", True, CYAN_BRIGHT), (rect.right - 40, rect.bottom - 18))

    # -- 12 Bespoke Per-Server Square Animations ----------------------------
    def _draw_server_animation(
        self, surf: pygame.Surface, r: pygame.Rect, node: dict, accent: tuple[int, int, int]
    ):
        kind = node["cfg"]["kind"]
        t = self.elapsed + node["phase"]
        cx, cy = r.centerx, r.centery

        if kind == "firewall":
            # Vertical glowing shield wall + incoming packets (allow mint / drop red)
            wall_x = cx + 8
            pygame.draw.line(surf, CYAN_BRIGHT, (wall_x, r.top + 8), (wall_x, r.bottom - 8), 2)
            for y in range(r.top + 12, r.bottom - 10, 12):
                pygame.draw.line(surf, accent, (wall_x - 4, y), (wall_x + 4, y), 1)
            for i in range(5):
                lane_y = r.top + 16 + i * ((r.height - 32) // 4)
                prog = (t * (0.55 + i * 0.08) + i * 0.23) % 1.0
                blocked = (i % 2 == 1)
                if blocked and prog > 0.52:
                    # Deflected spark
                    dx = int((prog - 0.52) * 55)
                    pygame.draw.circle(surf, ALERT_RED, (wall_x - 4 - dx, lane_y - dx // 2), 3)
                else:
                    px = r.left + 8 + int(prog * (r.width - 16))
                    col = ALERT_RED if blocked else OK_MINT
                    pygame.draw.line(surf, col, (px - 8, lane_y), (px, lane_y), 2)
                    pygame.draw.circle(surf, CYAN_CORE, (px, lane_y), 2)

        elif kind == "switch":
            # 4x4 crossbar fabric with animated routing links
            lx, rx = r.left + 26, r.right - 26
            ys = [r.top + 16 + i * ((r.height - 32) // 3) for i in range(4)]
            active_pair = int(t * 2.8) % 4
            for i in range(4):
                target = (i + active_pair) % 4
                is_hi = i == active_pair
                col = OK_MINT if is_hi else CYAN_DIM
                pygame.draw.line(surf, col, (lx, ys[i]), (rx, ys[target]), 2 if is_hi else 1)
                # Moving packet dot on active path
                p = (t * 1.8 + i * 0.25) % 1.0
                px = int(lx + (rx - lx) * p)
                py = int(ys[i] + (ys[target] - ys[i]) * p)
                pygame.draw.circle(surf, CYAN_CORE if is_hi else CYAN_MAIN, (px, py), 2)
                pygame.draw.rect(surf, CYAN_BRIGHT, (lx - 6, ys[i] - 3, 6, 6))
                pygame.draw.rect(surf, accent, (rx, ys[i] - 3, 6, 6))

        elif kind == "iam":
            # Concentric rotating zero-trust verification rings + keyhole core
            rad1 = min(r.width, r.height) // 2 - 10
            rad2 = int(rad1 * 0.68)
            pygame.draw.circle(surf, CYAN_DIM, (cx, cy), rad1, 1)
            pygame.draw.circle(surf, CYAN_MID, (cx, cy), rad2, 1)
            # Rotating arcs simulated with short polyline segments
            for ring_r, spd, col in ((rad1, 1.4, CYAN_BRIGHT), (rad2, -2.1, accent)):
                pts = []
                for k in range(10):
                    a = t * spd + k * 0.22
                    pts.append((cx + math.cos(a) * ring_r, cy + math.sin(a) * ring_r))
                pygame.draw.lines(surf, col, False, pts, 2)
            # Center key/shield reticle
            pygame.draw.circle(surf, OK_MINT, (cx, cy), 6, 1)
            pygame.draw.line(surf, CYAN_CORE, (cx, cy + 6), (cx, cy + 14), 2)

        elif kind == "siem":
            # Live scrolling log-ingestion bars + sweeping scanner line
            rows = 7
            step = (r.height - 16) // rows
            scan_row = int(t * 5.0) % rows
            for i in range(rows):
                y = r.top + 10 + i * step
                w_frac = 0.25 + 0.65 * (0.5 + 0.5 * math.sin(t * 2.4 + i * 1.3 + node["seed"]))
                bw = int((r.width - 28) * w_frac)
                col = CYAN_CORE if i == scan_row else (WARN_AMBER if w_frac > 0.82 else CYAN_MAIN)
                pygame.draw.rect(surf, col, (r.left + 14, y, bw, max(4, step - 6)))
            # Vertical ingest sweep
            sx = r.left + 10 + int(((t * 0.45) % 1.0) * (r.width - 20))
            pygame.draw.line(surf, OK_MINT, (sx, r.top + 4), (sx, r.bottom - 4), 1)

        elif kind == "neural":
            # Animated 3-layer Bi-GRU neural network with propagating pulses
            layers = [3, 4, 3]
            xs = [r.left + 28, cx, r.right - 28]
            coords = []
            for li, count in enumerate(layers):
                col_pts = []
                span = r.height - 26
                for ni in range(count):
                    ny = r.top + 13 + int((ni + 0.5) * (span / count))
                    col_pts.append((xs[li], ny))
                coords.append(col_pts)
            # Edges + signal pulses
            for li in range(2):
                for a_i, p1 in enumerate(coords[li]):
                    for b_i, p2 in enumerate(coords[li + 1]):
                        pygame.draw.line(surf, CYAN_DIM, p1, p2, 1)
                        if (a_i + b_i + int(t * 3)) % 4 == 0:
                            u = (t * 1.9 + (a_i * 0.21)) % 1.0
                            px = int(p1[0] + (p2[0] - p1[0]) * u)
                            py = int(p1[1] + (p2[1] - p1[1]) * u)
                            pygame.draw.circle(surf, accent, (px, py), 2)
            for col_pts in coords:
                for pt in col_pts:
                    pygame.draw.circle(surf, CYAN_CORE, pt, 4)
                    pygame.draw.circle(surf, CYAN_BRIGHT, pt, 4, 1)

        elif kind == "k8s":
            # 3x3 container pod cluster with breathing active pods
            pw, ph = 36, 22
            gx = cx - int(pw * 1.5) - 6
            gy = cy - int(ph * 1.5) - 6
            for rr in range(3):
                for cc in range(3):
                    px = gx + cc * (pw + 6)
                    py = gy + rr * (ph + 6)
                    val = 0.5 + 0.5 * math.sin(t * 2.6 + rr * 1.4 + cc * 0.9)
                    pod_r = pygame.Rect(px, py, pw, ph)
                    pygame.draw.rect(surf, CYAN_DARK, pod_r)
                    fill_h = int(ph * val)
                    pcol = WARN_AMBER if val > 0.85 else (OK_MINT if val > 0.45 else CYAN_MAIN)
                    pygame.draw.rect(surf, pcol, (px + 2, py + ph - fill_h, pw - 4, fill_h))
                    pygame.draw.rect(surf, CYAN_BRIGHT, pod_r, 1)

        elif kind == "database":
            # Dual stacked SQL cylinder stacks with live replication beam
            for idx_s, sx in enumerate((cx - 46, cx + 46)):
                for ring in range(3):
                    ry = r.top + 22 + ring * 24
                    ell = pygame.Rect(sx - 28, ry, 56, 16)
                    pygame.draw.ellipse(surf, CYAN_DARK, ell)
                    pygame.draw.ellipse(surf, CYAN_BRIGHT if idx_s == 0 else accent, ell, 1)
                pygame.draw.line(surf, CYAN_MID, (sx - 28, r.top + 30), (sx - 28, r.top + 78), 1)
                pygame.draw.line(surf, CYAN_MID, (sx + 28, r.top + 30), (sx + 28, r.top + 78), 1)
            # Replication pulse between primary and replica
            pygame.draw.line(surf, CYAN_DIM, (cx - 16, cy), (cx + 16, cy), 1)
            px = int((cx - 16) + ((t * 1.5) % 1.0) * 32)
            pygame.draw.circle(surf, OK_MINT, (px, cy), 3)

        elif kind == "storage":
            # 4 horizontal NVMe drive sleds with fast sweeping R/W heads
            sled_h = 16
            start_y = r.top + 14
            for i in range(4):
                sy = start_y + i * (sled_h + 6)
                sr = pygame.Rect(r.left + 16, sy, r.width - 32, sled_h)
                pygame.draw.rect(surf, PANEL_BG, sr)
                pygame.draw.rect(surf, CYAN_MID, sr, 1)
                # Sweeping R/W activity block
                pos = 0.5 + 0.46 * math.sin(t * (3.2 + i * 0.7) + i * 1.5)
                hx = sr.left + 6 + int(pos * (sr.width - 26))
                pygame.draw.rect(surf, accent if i % 2 == 0 else CYAN_BRIGHT, (hx, sy + 3, 14, sled_h - 6))
                # Drive LED
                led = OK_MINT if math.sin(t * 7.0 + i * 2.1) > 0 else CYAN_DARK
                pygame.draw.rect(surf, led, (sr.left + 4, sy + 5, 4, 6))

        elif kind == "vault":
            # Rotating octagonal HSM crypto vault seal
            rad = min(r.width, r.height) // 2 - 12
            for ring, mult, col in ((rad, 0.7, CYAN_BRIGHT), (int(rad * 0.62), -1.1, accent)):
                pts = []
                for k in range(8):
                    a = t * mult + k * (math.tau / 8.0)
                    pts.append((cx + math.cos(a) * ring, cy + math.sin(a) * ring))
                pygame.draw.polygon(surf, col, pts, 1)
            # Pulsing core hex glyph
            core_r = 7 + int(2.5 * math.sin(t * 4.0))
            pygame.draw.circle(surf, OK_MINT, (cx, cy), core_r, 1)
            pygame.draw.circle(surf, CYAN_CORE, (cx, cy), 3)

        elif kind == "dns":
            # Radial DNS query radar sweep with resolving blips
            rad = min(r.width, r.height) // 2 - 8
            for frac in (1.0, 0.66, 0.33):
                pygame.draw.circle(surf, CYAN_DIM, (cx, cy), int(rad * frac), 1)
            pygame.draw.line(surf, CYAN_DIM, (cx - rad, cy), (cx + rad, cy), 1)
            pygame.draw.line(surf, CYAN_DIM, (cx, cy - rad), (cx, cy + rad), 1)
            ang = t * 2.4
            ex = cx + int(math.cos(ang) * rad)
            ey = cy + int(math.sin(ang) * rad)
            pygame.draw.line(surf, OK_MINT, (cx, cy), (ex, ey), 2)
            # Resolving query blips
            for bi in range(3):
                ba = bi * 2.1 + 0.5
                br = rad * (0.35 + bi * 0.22)
                bx = cx + int(math.cos(ba) * br)
                by = cy + int(math.sin(ba) * br)
                diff = (ang - ba) % math.tau
                if diff < 1.8:
                    pygame.draw.circle(surf, CYAN_CORE if diff < 0.5 else accent, (bx, by), 3)

        elif kind == "cooling":
            # Dual rotating wireframe turbine fans + thermal wave bar
            fan_r = min(26, r.height // 2 - 16)
            for idx_f, fx in enumerate((cx - 44, cx + 44)):
                pygame.draw.circle(surf, CYAN_BRIGHT, (fx, cy - 4), fan_r, 1)
                spin = t * (5.5 if idx_f == 0 else -5.5)
                for b in range(4):
                    a = spin + b * (math.pi * 0.5)
                    pygame.draw.line(
                        surf,
                        OK_MINT,
                        (fx, cy - 4),
                        (fx + int(math.cos(a) * (fan_r - 2)), cy - 4 + int(math.sin(a) * (fan_r - 2))),
                        2,
                    )
                pygame.draw.circle(surf, CYAN_CORE, (fx, cy - 4), 3)
            # Coolant flow pulse along bottom pipe
            py = r.bottom - 10
            pygame.draw.line(surf, CYAN_DIM, (r.left + 12, py), (r.right - 12, py), 2)
            for k in range(3):
                u = (t * 0.7 + k / 3.0) % 1.0
                px = r.left + 12 + int(u * (r.width - 24))
                pygame.draw.circle(surf, OK_MINT, (px, py), 3)

        elif kind == "power":
            # Live dual-phase AC/DC power sine-wave oscilloscope
            pts1, pts2 = [], []
            amp = (r.height - 26) * 0.38
            for x in range(r.left + 10, r.right - 10, 4):
                u = (x - r.left) / max(1, r.width)
                y1 = cy + math.sin(u * math.tau * 2.0 - t * 5.0) * amp
                y2 = cy + math.cos(u * math.tau * 2.0 - t * 5.0) * (amp * 0.55)
                pts1.append((x, int(y1)))
                pts2.append((x, int(y2)))
            pygame.draw.line(surf, CYAN_DIM, (r.left + 8, cy), (r.right - 8, cy), 1)
            if len(pts1) > 1:
                pygame.draw.lines(surf, WARN_AMBER, False, pts1, 2)
                pygame.draw.lines(surf, CYAN_MAIN, False, pts2, 1)

    def _draw_side_inspector(self, surf: pygame.Surface):
        r = self.side_rect
        pygame.draw.rect(surf, PANEL_BG, r)
        pygame.draw.rect(surf, CYAN_DIM, r, 1)

        node = self.nodes[self.selected_idx]
        cfg = node["cfg"]
        status = node["status"]
        st_col = ALERT_RED if status == "ALERT" else (WARN_AMBER if status == "WARN" else OK_MINT)

        # Header
        pygame.draw.rect(surf, CARD_BG, (r.left + 1, r.top + 1, r.width - 2, 26))
        pygame.draw.line(surf, CYAN_DIM, (r.left, r.top + 27), (r.right, r.top + 27), 1)
        surf.blit(self.f_hdr.render("NODE INSPECTOR", True, CYAN_BRIGHT), (r.left + 10, r.top + 6))
        surf.blit(self.f_tiny.render(status, True, st_col), (r.right - 52, r.top + 8))

        y = r.top + 38
        surf.blit(self.f_metric.render(cfg["id"], True, CYAN_CORE), (r.left + 12, y))
        surf.blit(self.f_small.render(f"ROLE:   {cfg['role']}", True, CYAN_BRIGHT), (r.left + 12, y + 26))
        surf.blit(self.f_small.render(f"IP:     {cfg['ip']}", True, CYAN_MAIN), (r.left + 12, y + 44))
        surf.blit(self.f_small.render(f"UPTIME: {cfg['uptime']}", True, CYAN_MAIN), (r.left + 12, y + 62))

        # Telemetry bars
        bars = [
            ("CPU LOAD", node["cpu"], 100.0, f"{node['cpu']:4.1f}%", OK_MINT if node["cpu"] < 80 else WARN_AMBER),
            ("MEMORY", node["mem"], 100.0, f"{node['mem']:4.1f}%", CYAN_BRIGHT),
            ("THERMAL", node["temp"], 85.0, f"{node['temp']:4.1f}C", WARN_AMBER if node["temp"] > 56 else OK_MINT),
            ("NET I/O", node["net"], 220.0, f"{node['net']:4.0f}G", CYAN_MAIN),
        ]
        by = y + 92
        for lbl, val, vmax, vtxt, col in bars:
            surf.blit(self.f_tiny.render(lbl, True, CYAN_MID), (r.left + 12, by))
            surf.blit(self.f_tiny.render(vtxt, True, col), (r.right - 52, by))
            br = pygame.Rect(r.left + 12, by + 14, r.width - 24, 9)
            pygame.draw.rect(surf, CYAN_DARK, br)
            fw = int(br.width * max(0.0, min(1.0, val / vmax)))
            pygame.draw.rect(surf, ALERT_RED if status == "ALERT" and lbl == "CPU LOAD" else col, (br.left, br.top, fw, br.height))
            pygame.draw.rect(surf, CYAN_DIM, br, 1)
            by += 32

        # Live CPU sparkline for selected server
        sp_y = by + 6
        surf.blit(self.f_tiny.render("LIVE CPU LOAD TRACE", True, CYAN_BRIGHT), (r.left + 12, sp_y))
        sp_r = pygame.Rect(r.left + 12, sp_y + 16, r.width - 24, 72)
        pygame.draw.rect(surf, (8, 16, 20), sp_r)
        pygame.draw.rect(surf, CYAN_DIM, sp_r, 1)
        hist = node["history"]
        if len(hist) > 1:
            pts = []
            for i, v in enumerate(hist):
                px = sp_r.left + int((i / (len(hist) - 1)) * sp_r.width)
                py = sp_r.bottom - int(max(0.05, min(0.95, v / 100.0)) * sp_r.height)
                pts.append((px, py))
            pygame.draw.lines(surf, st_col, False, pts, 2)

        # Fleet Event Feed
        ev_y = sp_r.bottom + 14
        pygame.draw.line(surf, CYAN_DIM, (r.left + 8, ev_y), (r.right - 8, ev_y), 1)
        surf.blit(self.f_tiny.render("FLEET EVENT LOG", True, CYAN_BRIGHT), (r.left + 12, ev_y + 8))
        ly = ev_y + 26
        for msg, col in self.event_log[-8:]:
            surf.blit(self.f_tiny.render(f"> {msg}", True, col), (r.left + 10, ly))
            ly += 16

    def _draw_footer(self, surf: pygame.Surface):
        ftr = pygame.Rect(18, 658, self.w - 36, 46)
        pygame.draw.rect(surf, PANEL_BG, ftr)
        pygame.draw.rect(surf, CYAN_DIM, ftr, 1)

        controls = (
            "[ARROWS / CLICK] SELECT SERVER   [P] PING NODE   [A] TOGGLE ALERT   "
            "[SPACE] PAUSE   [R] RESET FLEET"
        )
        surf.blit(self.f_small.render(controls, True, CYAN_MAIN), (ftr.left + 14, ftr.top + 15))
        right_lbl = self.f_tiny.render("F1 HOME  |  F10 GRID_2", True, CYAN_MID)
        surf.blit(right_lbl, (ftr.right - right_lbl.get_width() - 14, ftr.top + 16))


# ---------------------------------------------------------------------------
# Plugin Factory Entrypoint (called by app_code.py)
# ---------------------------------------------------------------------------
def create_screen(width: int, height: int, sound: RetroSoundBank) -> ServerGrid2Screen:
    return ServerGrid2Screen(width, height, sound)


# ---------------------------------------------------------------------------
# Standalone Execution Support
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    pygame.mixer.pre_init(22050, -16, 1, 512)
    pygame.init()
    pygame.display.set_caption("CYBER CLI // GRID_2 SERVER FLEET MATRIX (STANDALONE)")
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    buf = pygame.Surface((WIDTH, HEIGHT))
    clock = pygame.time.Clock()
    snd = RetroSoundBank()
    crt = CrispCRTProcessor(WIDTH, HEIGHT)
    view = ServerGrid2Screen(WIDTH, HEIGHT, snd)
    view.on_enter()

    running = True
    while running:
        dt = clock.tick(FPS) / 1000.0
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                running = False
            elif ev.type == pygame.KEYDOWN and ev.key in (pygame.K_ESCAPE, pygame.K_q):
                running = False
            else:
                view.handle_event(ev)
        view.update(dt)
        view.draw(buf)
        crt.apply(buf, screen, view.elapsed)
        pygame.display.flip()
    snd.stop_all()
    pygame.quit()
    sys.exit()