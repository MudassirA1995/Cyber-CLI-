"""
CYBER CLI — Server System Wireframe Schematic Dashboard (commands/server_dash.py)
=================================================================================
Drop this file into `cyber_cli/commands/` — no changes to `app_code.py` needed.
Restart `app_code.py` (or type `reload`) and run `server_dash` (or press F9).

Features:
    - Real-time 3D wireframe animated schematic of a 42U server rack system:
        * Structural 42U rack cabinet & CAD coordinate floor grid
        * 6 modular bays: Edge Switch, Compute Blades A/B, NVMe SAN,
          Liquid Cooling Manifold (with 3D rotating turbine fans), and Redundant PSU
        * Animated fiber-optic data packets & coolant conduit flow
        * Sweeping vertical laser scan plane & CAD callout leader lines
        * Smooth Exploded View (`X`) to separate bays for internal inspection
    - Interactive 6-bay subsystem inspector (click rows or press 1–6 / TAB)
    - Dual-trace backplane throughput & thermal oscilloscope

Controls inside Server Dash screen:
    SPACE       : Toggle auto-orbit
    V           : Cycle camera view (ORBIT / ISO FRONT / SIDE / TOP-DOWN)
    X           : Toggle Exploded Schematic View
    1 - 6 / TAB : Focus & inspect a specific server bay (0 = All Systems)
    ARROWS/DRAG : Manually rotate wireframe schematic
    R           : Reset camera, view & telemetry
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
COMMAND_NAME = "server_dash"
ALIASES = ["server", "srv", "schematic", "wireframe", "dash"]
HOTKEY = pygame.K_F9
DESCRIPTION = "3D wireframe animated schematic of the server system"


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
# 3D Wireframe Math Helpers
# ---------------------------------------------------------------------------
def make_box_edges(
    cx: float, cy: float, cz: float, sx: float, sy: float, sz: float
) -> list[tuple[tuple[float, float, float], tuple[float, float, float]]]:
    """Returns the 12 edges of an axis-aligned 3D wireframe box."""
    hx, hy, hz = sx * 0.5, sy * 0.5, sz * 0.5
    v = [
        (cx - hx, cy - hy, cz - hz),  # 0
        (cx + hx, cy - hy, cz - hz),  # 1
        (cx + hx, cy + hy, cz - hz),  # 2
        (cx - hx, cy + hy, cz - hz),  # 3
        (cx - hx, cy - hy, cz + hz),  # 4
        (cx + hx, cy - hy, cz + hz),  # 5
        (cx + hx, cy + hy, cz + hz),  # 6
        (cx - hx, cy + hy, cz + hz),  # 7
    ]
    idx = [
        (0, 1), (1, 2), (2, 3), (3, 0),  # back face
        (4, 5), (5, 6), (6, 7), (7, 4),  # front face
        (0, 4), (1, 5), (2, 6), (3, 7),  # connecting struts
    ]
    return [(v[a], v[b]) for a, b in idx]


def make_circle_edges(
    cx: float,
    cy: float,
    cz: float,
    radius: float,
    segments: int = 12,
    plane: str = "xy",
    angle_offset: float = 0.0,
) -> list[tuple[tuple[float, float, float], tuple[float, float, float]]]:
    """Returns edges approximating a 3D wireframe circle in the chosen plane."""
    pts = []
    for i in range(segments):
        a = angle_offset + (2.0 * math.pi * i) / segments
        ca, sa = math.cos(a) * radius, math.sin(a) * radius
        if plane == "xy":
            pts.append((cx + ca, cy + sa, cz))
        elif plane == "xz":
            pts.append((cx + ca, cy, cz + sa))
        else:  # yz
            pts.append((cx, cy + ca, cz + sa))
    return [(pts[i], pts[(i + 1) % segments]) for i in range(segments)]


def lerp_color(
    c1: tuple[int, int, int], c2: tuple[int, int, int], t: float
) -> tuple[int, int, int]:
    t = max(0.0, min(1.0, t))
    return (
        int(c1[0] + (c2[0] - c1[0]) * t),
        int(c1[1] + (c2[1] - c1[1]) * t),
        int(c1[2] + (c2[2] - c1[2]) * t),
    )


# ---------------------------------------------------------------------------
# Server Rack Subsystem Definitions (Top to Bottom inside 42U Cabinet)
# ---------------------------------------------------------------------------
BAYS = [
    {
        "id": "SW-01",
        "slot": "U39-U42",
        "name": "CORE EDGE SWITCH",
        "role": "400GbE Spine Fabric / BGP Routing",
        "y_center": 1.62,
        "height": 0.44,
        "explode_y": 0.62,
        "base_load": 54.0,
        "base_temp": 39.0,
        "base_power": 420.0,
        "base_bw": 184.0,
        "kind": "switch",
        "specs": ["PORTS: 32x QSFP-DD", "LATENCY: 0.42 us", "FABRIC: NON-BLOCKING"],
    },
    {
        "id": "CMP-A",
        "slot": "U29-U38",
        "name": "COMPUTE BLADES A",
        "role": "Zero-Trust App & Virtualization Nodes",
        "y_center": 0.96,
        "height": 0.66,
        "explode_y": 0.36,
        "base_load": 71.0,
        "base_temp": 52.0,
        "base_power": 1240.0,
        "base_bw": 96.0,
        "kind": "blades",
        "specs": ["NODES: 4x 64-CORE", "RAM: 2.0 TB ECC", "HYPERVISOR: HARDENED"],
    },
    {
        "id": "CMP-B",
        "slot": "U19-U28",
        "name": "AI / GRU CLUSTER",
        "role": "SIEM/SCM Real-Time Neural Inference",
        "y_center": 0.22,
        "height": 0.66,
        "explode_y": 0.12,
        "base_load": 83.0,
        "base_temp": 58.0,
        "base_power": 1580.0,
        "base_bw": 142.0,
        "kind": "blades",
        "specs": ["ACCEL: 8x TENSOR GPU", "MODEL: Bi-GRU v4.2", "QUEUE: 14,200 EV/S"],
    },
    {
        "id": "SAN-01",
        "slot": "U11-U18",
        "name": "NVME SAN ARRAY",
        "role": "AES-256 Encrypted Telemetry Vault",
        "y_center": -0.46,
        "height": 0.54,
        "explode_y": -0.14,
        "base_load": 46.0,
        "base_temp": 41.0,
        "base_power": 610.0,
        "base_bw": 118.0,
        "kind": "storage",
        "specs": ["DRIVES: 24x U.3 NVMe", "RAID: Z3 + HSM KEY", "IOPS: 1.84M R/W"],
    },
    {
        "id": "CLG-01",
        "slot": "U05-U10",
        "name": "LIQUID COOLING UNIT",
        "role": "Closed-Loop Manifold & Dual Turbines",
        "y_center": -1.06,
        "height": 0.50,
        "explode_y": -0.38,
        "base_load": 62.0,
        "base_temp": 24.5,
        "base_power": 380.0,
        "base_bw": 12.0,
        "kind": "cooling",
        "specs": ["FLOW: 14.8 L/MIN", "FANS: 3,420 RPM", "LOOP: GLYCOL-DIELECTRIC"],
    },
    {
        "id": "PSU-01",
        "slot": "U01-U04",
        "name": "REDUNDANT PSU / UPS",
        "role": "N+2 Dual-Feed 48V DC Bus & Battery",
        "y_center": -1.62,
        "height": 0.44,
        "explode_y": -0.62,
        "base_load": 58.0,
        "base_temp": 36.0,
        "base_power": 4230.0,
        "base_bw": 4.0,
        "kind": "psu",
        "specs": ["FEED: A+B 240V AC", "EFFICIENCY: 96.4%", "UPS HOLD: 42 MIN"],
    },
]

CAMERA_PRESETS = [
    ("ORBIT", 0.55, 0.24, True),
    ("ISO FRONT", 0.42, 0.20, False),
    ("SIDE PROFILE", 1.48, 0.14, False),
    ("TOP-DOWN", 0.45, 0.88, False),
]


# ---------------------------------------------------------------------------
# Server Wireframe Schematic Dashboard Screen
# ---------------------------------------------------------------------------
class ServerDashScreen:
    """Interactive 3D wireframe animated schematic of the CYBER CLI server system."""

    def __init__(self, width: int, height: int, sound: RetroSoundBank):
        self.w = width
        self.h = height
        self.sound = sound

        self.elapsed = 0.0
        self.auto_orbit = True
        self.preset_idx = 0
        self.yaw = 0.55
        self.pitch = 0.24
        self.target_yaw = 0.55
        self.target_pitch = 0.24
        self.cam_dist = 7.4

        self.exploded = False
        self.explode_t = 0.0  # 0.0 = assembled, 1.0 = exploded

        # Selected bay index (None = ALL SYSTEMS overview, 0..5 = specific bay)
        self.selected_bay: int | None = None
        self.bay_row_rects: list[pygame.Rect] = []

        # Mouse drag rotation inside viewport
        self.dragging = False
        self.last_mouse = (0, 0)

        # Animated telemetry state per bay
        self.bay_stats: list[dict[str, float]] = []
        self._init_telemetry()

        # Animated packets along backplane bus & cooling conduits
        self.data_packets = [
            {
                "lane": i % 3,
                "t": (i / 14.0),
                "speed": random.uniform(0.28, 0.55),
                "dir": 1 if i % 2 == 0 else -1,
                "kind": "data" if i < 10 else "coolant",
            }
            for i in range(14)
        ]

        # Oscilloscope rolling history
        self.bw_history = [520.0 + 35.0 * math.sin(i * 0.25) for i in range(72)]
        self.temp_history = [43.0 + 3.0 * math.cos(i * 0.20) for i in range(72)]
        self.scope_timer = 0.0
        self.chirp_timer = 0.0
        self.last_edge_count = 0

        # Layout rects (1280x720)
        self.viewport_rect = pygame.Rect(18, 82, 820, 566)
        self.inspector_rect = pygame.Rect(850, 82, 412, 172)
        self.rackmap_rect = pygame.Rect(850, 264, 412, 212)
        self.scope_rect = pygame.Rect(850, 486, 412, 162)

        # Fonts
        self.f_title = load_mono_font(20, bold=True)
        self.f_sub = load_mono_font(12, bold=False)
        self.f_hdr = load_mono_font(13, bold=True)
        self.f_body = load_mono_font(13, bold=False)
        self.f_bold = load_mono_font(13, bold=True)
        self.f_small = load_mono_font(11, bold=False)
        self.f_tiny = load_mono_font(10, bold=True)
        self.f_metric = load_mono_font(18, bold=True)

    def _init_telemetry(self):
        self.bay_stats = []
        for bay in BAYS:
            self.bay_stats.append({
                "load": bay["base_load"],
                "temp": bay["base_temp"],
                "power": bay["base_power"],
                "bw": bay["base_bw"],
                "phase": random.uniform(0.0, math.tau),
            })

    # -- Plugin lifecycle hooks ---------------------------------------------
    def on_enter(self):
        self.sound.play("relay_heavy", volume=0.45)
        self.sound.play("ok", volume=0.30)

    def on_exit(self):
        self.dragging = False

    def handle_event(self, event: pygame.event.Event):
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_SPACE:
                self.auto_orbit = not self.auto_orbit
                self.sound.play("click", volume=0.35)
            elif event.key == pygame.K_v:
                self.preset_idx = (self.preset_idx + 1) % len(CAMERA_PRESETS)
                _, ty, tp, orb = CAMERA_PRESETS[self.preset_idx]
                self.target_yaw = ty
                self.target_pitch = tp
                self.auto_orbit = orb
                self.sound.play("click", volume=0.40)
            elif event.key == pygame.K_x:
                self.exploded = not self.exploded
                self.sound.play("circuit_sweep", volume=0.35)
                self.sound.play("click", volume=0.35)
            elif event.key == pygame.K_r:
                self.preset_idx = 0
                self.target_yaw = 0.55
                self.target_pitch = 0.24
                self.auto_orbit = True
                self.exploded = False
                self.selected_bay = None
                self.sound.play("ok", volume=0.35)
            elif event.key == pygame.K_0:
                self.selected_bay = None
                self.sound.play("click", volume=0.35)
            elif pygame.K_1 <= event.key <= pygame.K_6:
                idx = event.key - pygame.K_1
                self.selected_bay = None if self.selected_bay == idx else idx
                self.sound.play("blip", volume=0.35)
            elif event.key == pygame.K_TAB:
                if self.selected_bay is None:
                    self.selected_bay = 0
                elif self.selected_bay >= len(BAYS) - 1:
                    self.selected_bay = None
                else:
                    self.selected_bay += 1
                self.sound.play("blip", volume=0.32)

        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.viewport_rect.collidepoint(event.pos):
                self.dragging = True
                self.auto_orbit = False
                self.last_mouse = event.pos
            else:
                for idx, rect in enumerate(self.bay_row_rects):
                    if rect.collidepoint(event.pos):
                        self.selected_bay = None if self.selected_bay == idx else idx
                        self.sound.play("blip", volume=0.35)
                        break

        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            self.dragging = False

        elif event.type == pygame.MOUSEMOTION and self.dragging:
            dx = event.pos[0] - self.last_mouse[0]
            dy = event.pos[1] - self.last_mouse[1]
            self.last_mouse = event.pos
            self.target_yaw += dx * 0.0085
            self.target_pitch = max(-0.35, min(1.15, self.target_pitch + dy * 0.0065))

    # -- Update simulation --------------------------------------------------
    def update(self, dt: float):
        self.elapsed += dt

        # Keyboard continuous camera rotation
        keys = pygame.key.get_pressed()
        rot_speed = 1.35
        if keys[pygame.K_LEFT] or keys[pygame.K_a]:
            self.auto_orbit = False
            self.target_yaw -= rot_speed * dt
        if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
            self.auto_orbit = False
            self.target_yaw += rot_speed * dt
        if keys[pygame.K_UP] or keys[pygame.K_w]:
            self.auto_orbit = False
            self.target_pitch = min(1.15, self.target_pitch + rot_speed * 0.7 * dt)
        if keys[pygame.K_DOWN] or keys[pygame.K_s]:
            self.auto_orbit = False
            self.target_pitch = max(-0.35, self.target_pitch - rot_speed * 0.7 * dt)

        if self.auto_orbit:
            self.target_yaw += 0.34 * dt

        # Smooth camera & explode interpolation
        smooth = min(1.0, dt * 7.5)
        self.yaw += (self.target_yaw - self.yaw) * smooth
        self.pitch += (self.target_pitch - self.pitch) * smooth
        goal_exp = 1.0 if self.exploded else 0.0
        self.explode_t += (goal_exp - self.explode_t) * min(1.0, dt * 6.5)

        # Update live bay telemetry smoothly
        total_bw = 0.0
        peak_temp = 0.0
        for bay, st in zip(BAYS, self.bay_stats):
            p = st["phase"]
            wave = math.sin(self.elapsed * 1.4 + p) * 0.6 + math.sin(self.elapsed * 3.1 + p * 1.7) * 0.4
            st["load"] = max(12.0, min(98.0, bay["base_load"] + wave * 7.5))
            st["temp"] = max(18.0, min(78.0, bay["base_temp"] + wave * 2.4))
            st["power"] = max(120.0, bay["base_power"] + wave * (bay["base_power"] * 0.05))
            st["bw"] = max(1.0, bay["base_bw"] + wave * (bay["base_bw"] * 0.14))
            total_bw += st["bw"]
            peak_temp = max(peak_temp, st["temp"])

        # Update packets
        for pkt in self.data_packets:
            pkt["t"] = (pkt["t"] + pkt["speed"] * dt * pkt["dir"]) % 1.0

        # Update oscilloscope history at ~12 Hz
        self.scope_timer += dt
        if self.scope_timer >= 0.085:
            self.scope_timer = 0.0
            self.bw_history.append(total_bw + random.uniform(-12.0, 12.0))
            self.bw_history = self.bw_history[-72:]
            self.temp_history.append(peak_temp + random.uniform(-0.6, 0.6))
            self.temp_history = self.temp_history[-72:]

        # Subtle periodic MU/TH/UR telemetry chirp
        self.chirp_timer += dt
        if self.chirp_timer >= 2.8:
            self.chirp_timer = 0.0
            self.sound.play("muthur_chirp", volume=0.07)

    # -- 3D Projection Engine -----------------------------------------------
    def _project(
        self, x: float, y: float, z: float, cx: float, cy: float, scale: float
    ) -> tuple[float, float, float]:
        """Rotates (x, y, z) by yaw/pitch and returns (screen_x, screen_y, depth)."""
        cyaw, syaw = math.cos(self.yaw), math.sin(self.yaw)
        cpitch, spitch = math.cos(self.pitch), math.sin(self.pitch)

        # Rotate around Y (yaw)
        x1 = x * cyaw - z * syaw
        z1 = x * syaw + z * cyaw

        # Rotate around X (pitch)
        y2 = y * cpitch - z1 * spitch
        z2 = y * spitch + z1 * cpitch

        depth = self.cam_dist + z2
        if depth < 1.2:
            depth = 1.2
        factor = scale / depth
        return (cx + x1 * factor, cy - y2 * factor, depth)

    # -- Wireframe Geometry Builder -----------------------------------------
    def _build_scene_edges(
        self,
    ) -> tuple[
        list[tuple[tuple[float, float, float], tuple[float, float, float], tuple[int, int, int], int]],
        list[tuple[int, tuple[float, float, float]]],
    ]:
        """
        Builds all 3D wireframe edges for the server rack, modular bays,
        rotating cooling turbines, backplane buses, and CAD floor grid.
        Returns (edges, bay_anchors) where each edge is (p1, p2, color, width).
        """
        edges: list[
            tuple[tuple[float, float, float], tuple[float, float, float], tuple[int, int, int], int]
        ] = []
        anchors: list[tuple[int, tuple[float, float, float]]] = []

        exp = self.explode_t
        rack_w = 1.95
        rack_h = 3.92 + exp * 1.18
        rack_d = 1.65

        # 1. CAD Perspective Floor Grid (y = -rack_h/2 - 0.14)
        floor_y = -rack_h * 0.5 - 0.14
        grid_half = 3.2
        grid_step = 0.64
        n_lines = int(round((grid_half * 2) / grid_step))
        for i in range(n_lines + 1):
            offset = -grid_half + i * grid_step
            col = CYAN_DIM if i % 2 == 0 else (16, 46, 56)
            edges.append(((-grid_half, floor_y, offset), (grid_half, floor_y, offset), col, 1))
            edges.append(((offset, floor_y, -grid_half), (offset, floor_y, grid_half), col, 1))

        # 2. Outer 42U Server Cabinet Wireframe Frame
        frame_col = CYAN_MID if self.selected_bay is None else CYAN_DIM
        for p1, p2 in make_box_edges(0.0, 0.0, 0.0, rack_w, rack_h, rack_d):
            edges.append((p1, p2, frame_col, 1))

        # Inner front/rear vertical mounting rails (shift slightly out when exploded)
        rail_z = rack_d * 0.44 + exp * 0.22
        rail_x = rack_w * 0.45 + exp * 0.14
        for sx in (-rail_x, rail_x):
            for sz in (-rail_z, rail_z):
                edges.append(((sx, -rack_h * 0.49, sz), (sx, rack_h * 0.49, sz), CYAN_DIM, 1))

        # Rear high-speed fiber backbone spines (3 vertical channels)
        spine_z = -rack_d * 0.48 - exp * 0.18
        for lx in (-0.36, 0.0, 0.36):
            edges.append(((lx, -rack_h * 0.44, spine_z), (lx, rack_h * 0.44, spine_z), CYAN_MID, 1))

        # Side liquid cooling intake & return manifolds
        cool_x = rack_w * 0.54 + exp * 0.20
        edges.append(((cool_x, -1.18 - exp * 0.42, 0.16), (cool_x, 1.15 + exp * 0.42, 0.16), OK_MINT, 1))
        edges.append(((cool_x, -1.18 - exp * 0.42, -0.16), (cool_x, 1.15 + exp * 0.42, -0.16), CYAN_MAIN, 1))

        # Sweeping horizontal scan plane height
        scan_y = math.sin(self.elapsed * 0.95) * (rack_h * 0.48)
        scan_box = [
            (-rack_w * 0.54, scan_y, -rack_d * 0.54),
            (rack_w * 0.54, scan_y, -rack_d * 0.54),
            (rack_w * 0.54, scan_y, rack_d * 0.54),
            (-rack_w * 0.54, scan_y, rack_d * 0.54),
        ]
        for i in range(4):
            edges.append((scan_box[i], scan_box[(i + 1) % 4], OK_MINT, 1))

        # 3. Modular Server Bays
        bw = rack_w * 0.86
        bd = rack_d * 0.82
        for idx, bay in enumerate(BAYS):
            by = bay["y_center"] + bay["explode_y"] * exp
            bh = bay["height"]
            st = self.bay_stats[idx]

            is_sel = self.selected_bay == idx
            dimmed = self.selected_bay is not None and not is_sel
            near_scan = abs(by - scan_y) < (bh * 0.55)

            if is_sel:
                main_col = CYAN_CORE
                sub_col = OK_MINT
                edge_w = 2
            elif dimmed:
                main_col = CYAN_DIM
                sub_col = (18, 52, 64)
                edge_w = 1
            else:
                main_col = CYAN_CORE if near_scan else CYAN_BRIGHT
                sub_col = OK_MINT if bay["kind"] == "cooling" else CYAN_MAIN
                edge_w = 1

            # Main chassis box
            for p1, p2 in make_box_edges(0.0, by, 0.0, bw, bh, bd):
                edges.append((p1, p2, main_col, edge_w))

            # Anchor point on right-front corner for CAD callout leader
            anchors.append((idx, (bw * 0.52, by, bd * 0.50)))

            # Internal wireframe details per subsystem kind
            kind = bay["kind"]
            fz = bd * 0.50  # front faceplate Z

            if kind == "switch":
                # Front QSFP port dividers + blinking link indicators
                for p in range(-3, 4):
                    px = p * 0.20
                    edges.append(((px, by - bh * 0.34, fz), (px, by + bh * 0.34, fz), sub_col, 1))
                # Top diagonal cross-brace
                edges.append(((-bw * 0.45, by + bh * 0.5, -bd * 0.45), (bw * 0.45, by + bh * 0.5, bd * 0.45), sub_col, 1))

            elif kind == "blades":
                # 4 vertical blade server cartridges inside the bay
                slot_w = bw / 4.0
                for b_i in range(4):
                    bx = -bw * 0.5 + slot_w * (b_i + 0.5)
                    # Blade divider wall
                    if b_i > 0:
                        div_x = -bw * 0.5 + slot_w * b_i
                        edges.append(((div_x, by - bh * 0.48, fz), (div_x, by + bh * 0.48, fz), sub_col, 1))
                        edges.append(((div_x, by - bh * 0.48, -fz), (div_x, by + bh * 0.48, -fz), CYAN_DIM, 1))
                    # Pulsing load indicator bar on front of each blade
                    pulse = 0.25 + 0.65 * (0.5 + 0.5 * math.sin(self.elapsed * 3.8 + b_i * 1.1 + idx))
                    bar_h = (bh * 0.68) * pulse * (st["load"] / 100.0)
                    bar_col = WARN_AMBER if st["temp"] > 56.0 else sub_col
                    edges.append(((bx, by - bh * 0.34, fz + 0.02), (bx, by - bh * 0.34 + bar_h, fz + 0.02), bar_col, 2 if is_sel else 1))

            elif kind == "storage":
                # 3 horizontal NVMe drive sleds with activity scan ticks
                for r in (-0.15, 0.0, 0.15):
                    ry = by + r
                    edges.append(((-bw * 0.46, ry, fz), (bw * 0.46, ry, fz), sub_col, 1))
                for c in range(-2, 3):
                    cx = c * 0.28
                    edges.append(((cx, by - bh * 0.42, fz), (cx, by + bh * 0.42, fz), CYAN_MID if not is_sel else sub_col, 1))

            elif kind == "cooling":
                # Dual 3D rotating wireframe turbine fans on the front manifold
                fan_r = min(bh * 0.38, bw * 0.20)
                spin = self.elapsed * 5.2
                for fx in (-bw * 0.24, bw * 0.24):
                    for p1, p2 in make_circle_edges(fx, by, fz + 0.02, fan_r, segments=12, plane="xy"):
                        edges.append((p1, p2, sub_col, 1))
                    # 4 rotating blades per turbine
                    for bl in range(4):
                        ang = spin + bl * (math.pi * 0.5)
                        ex = fx + math.cos(ang) * (fan_r * 0.92)
                        ey = by + math.sin(ang) * (fan_r * 0.92)
                        edges.append(((fx, by, fz + 0.02), (ex, ey, fz + 0.02), CYAN_CORE if is_sel else OK_MINT, 1))
                # Internal radiator zig-zag coil
                for k in range(-3, 4):
                    kx = k * 0.20
                    edges.append(((kx, by - bh * 0.36, 0.0), (kx + 0.10, by + bh * 0.36, 0.0), CYAN_MID, 1))

            elif kind == "psu":
                # Dual N+2 PSU modules & bus bars
                edges.append(((0.0, by - bh * 0.48, fz), (0.0, by + bh * 0.48, fz), sub_col, 1))
                edges.append(((0.0, by - bh * 0.48, -fz), (0.0, by + bh * 0.48, -fz), CYAN_DIM, 1))
                # Power bus cross ticks
                for px in (-bw * 0.25, bw * 0.25):
                    for p1, p2 in make_circle_edges(px, by, fz + 0.02, bh * 0.26, segments=8, plane="xy"):
                        edges.append((p1, p2, WARN_AMBER if not dimmed else CYAN_DIM, 1))

            # Rear connection jumper from each bay to the fiber spine
            edges.append(((0.0, by, -bd * 0.5), (0.0, by, spine_z), sub_col, 1))

        return edges, anchors

    # -- Main Draw Routine --------------------------------------------------
    def draw(self, surf: pygame.Surface):
        surf.fill(BG_CRT)
        self._draw_header(surf)
        self._draw_wireframe_viewport(surf)
        self._draw_inspector_panel(surf)
        self._draw_rack_map_panel(surf)
        self._draw_oscilloscope_panel(surf)
        self._draw_footer(surf)

    def _draw_panel_box(self, surf: pygame.Surface, rect: pygame.Rect, title: str, badge: str = ""):
        pygame.draw.rect(surf, PANEL_BG, rect)
        pygame.draw.rect(surf, CYAN_DIM, rect, 1)
        # Crisp corner ticks
        tk = 8
        for x, y, dx, dy in (
            (rect.left, rect.top, 1, 1),
            (rect.right - 1, rect.top, -1, 1),
            (rect.left, rect.bottom - 1, 1, -1),
            (rect.right - 1, rect.bottom - 1, -1, -1),
        ):
            pygame.draw.line(surf, CYAN_BRIGHT, (x, y), (x + dx * tk, y), 1)
            pygame.draw.line(surf, CYAN_BRIGHT, (x, y), (x, y + dy * tk), 1)

        # Header strip
        hdr_h = 26
        pygame.draw.rect(surf, CARD_BG, (rect.left + 1, rect.top + 1, rect.width - 2, hdr_h))
        pygame.draw.line(surf, CYAN_DIM, (rect.left, rect.top + hdr_h), (rect.right, rect.top + hdr_h), 1)
        t_surf = self.f_hdr.render(title, True, CYAN_BRIGHT)
        surf.blit(t_surf, (rect.left + 10, rect.top + 6))
        if badge:
            b_surf = self.f_tiny.render(badge, True, OK_MINT)
            surf.blit(b_surf, (rect.right - b_surf.get_width() - 10, rect.top + 8))

    def _draw_header(self, surf: pygame.Surface):
        hdr = pygame.Rect(18, 12, self.w - 36, 58)
        pygame.draw.rect(surf, PANEL_BG, hdr)
        pygame.draw.rect(surf, CYAN_DIM, hdr, 1)

        title = self.f_title.render("CYBER CLI // SERVER SYSTEM WIREFRAME SCHEMATIC", True, CYAN_CORE)
        surf.blit(title, (hdr.left + 14, hdr.top + 8))

        view_name = CAMERA_PRESETS[self.preset_idx][0] if self.auto_orbit or not self.dragging else "MANUAL"
        exp_lbl = "EXPLODED" if self.exploded else "ASSEMBLED"
        sub_txt = (
            f"NODE: CORE-DC-01  |  CHASSIS: 42U BLADE CLUSTER  |  "
            f"VIEW: {view_name}  |  MODE: {exp_lbl}"
        )
        sub = self.f_sub.render(sub_txt, True, CYAN_MAIN)
        surf.blit(sub, (hdr.left + 14, hdr.top + 35))

        # Cluster status pill on the right
        total_pwr = sum(st["power"] for st in self.bay_stats[:-1])  # exclude PSU total
        avg_load = sum(st["load"] for st in self.bay_stats) / len(self.bay_stats)
        pill = pygame.Rect(hdr.right - 254, hdr.top + 11, 240, 36)
        pygame.draw.rect(surf, OK_BG, pill)
        pygame.draw.rect(surf, OK_MINT, pill, 1)
        p_txt = self.f_bold.render(f"CLUSTER NOMINAL  {avg_load:4.1f}%", True, OK_MINT)
        surf.blit(p_txt, (pill.left + 12, pill.top + 4))
        p_sub = self.f_tiny.render(f"DRAW: {total_pwr / 1000.0:.2f} kW  |  6/6 BAYS ONLINE", True, CYAN_CORE)
        surf.blit(p_sub, (pill.left + 12, pill.top + 20))

    def _draw_wireframe_viewport(self, surf: pygame.Surface):
        vr = self.viewport_rect
        focus_lbl = "ALL 6 BAYS" if self.selected_bay is None else f"FOCUS: {BAYS[self.selected_bay]['id']}"
        self._draw_panel_box(surf, vr, "3D WIREFRAME SCHEMATIC // CORE-DC-01", focus_lbl)

        # Clip to interior of viewport
        inner = pygame.Rect(vr.left + 2, vr.top + 28, vr.width - 4, vr.height - 30)
        old_clip = surf.get_clip()
        surf.set_clip(inner)

        # Subtle engineering crosshair background
        cx = inner.centerx - 45
        cy = inner.centery + 8
        scale = 615.0 if not self.exploded else 525.0

        pygame.draw.line(surf, (13, 30, 36), (inner.left + 12, cy), (inner.right - 12, cy), 1)
        pygame.draw.line(surf, (13, 30, 36), (cx, inner.top + 12), (cx, inner.bottom - 12), 1)

        # Build & project 3D edges
        edges, anchors = self._build_scene_edges()
        projected_edges = []
        for p1, p2, col, width in edges:
            sx1, sy1, d1 = self._project(*p1, cx, cy, scale)
            sx2, sy2, d2 = self._project(*p2, cx, cy, scale)
            avg_d = (d1 + d2) * 0.5
            projected_edges.append((avg_d, sx1, sy1, sx2, sy2, col, width))

        # Painter's sort: draw farthest edges first
        projected_edges.sort(key=lambda item: item[0], reverse=True)
        self.last_edge_count = len(projected_edges)

        for avg_d, sx1, sy1, sx2, sy2, col, width in projected_edges:
            # Gentle depth cueing so front edges pop sharply over rear edges
            depth_fade = max(0.38, min(1.0, 1.32 - (avg_d - 4.8) * 0.14))
            c = (
                int(col[0] * depth_fade),
                int(col[1] * depth_fade),
                int(col[2] * depth_fade),
            )
            pygame.draw.line(surf, c, (int(sx1), int(sy1)), (int(sx2), int(sy2)), width)

        # Draw animated data & coolant packets in 3D space
        exp = self.explode_t
        rack_h = 3.92 + exp * 1.18
        spine_z = -1.65 * 0.48 - exp * 0.18
        cool_x = 1.95 * 0.54 + exp * 0.20
        for pkt in self.data_packets:
            if pkt["kind"] == "data":
                lx = (-0.36, 0.0, 0.36)[pkt["lane"]]
                py = -rack_h * 0.44 + pkt["t"] * (rack_h * 0.88)
                px, pz = lx, spine_z
                pcol = CYAN_CORE
            else:
                py = (-1.18 - exp * 0.42) + pkt["t"] * (2.33 + exp * 0.84)
                px = cool_x
                pz = 0.16 if pkt["dir"] > 0 else -0.16
                pcol = OK_MINT
            sx, sy, _ = self._project(px, py, pz, cx, cy, scale)
            pygame.draw.circle(surf, pcol, (int(sx), int(sy)), 3)

        # Draw crisp CAD callout leader lines on right side of viewport
        callout_x = inner.right - 186
        for idx, anchor_3d in anchors:
            if self.selected_bay is not None and self.selected_bay != idx:
                continue
            ax, ay, _ = self._project(*anchor_3d, cx, cy, scale)
            bay = BAYS[idx]
            st = self.bay_stats[idx]
            label_y = inner.top + 38 + idx * 82
            is_sel = self.selected_bay == idx
            line_col = OK_MINT if is_sel else CYAN_MID

            # Target reticle at 3D anchor
            pygame.draw.circle(surf, line_col, (int(ax), int(ay)), 4, 1)
            mid_x = callout_x - 18
            pygame.draw.line(surf, line_col, (int(ax), int(ay)), (mid_x, label_y + 10), 1)
            pygame.draw.line(surf, line_col, (mid_x, label_y + 10), (callout_x, label_y + 10), 1)

            # Callout tag
            tag_rect = pygame.Rect(callout_x, label_y - 2, 174, 34)
            pygame.draw.rect(surf, CARD_BG, tag_rect)
            pygame.draw.rect(surf, OK_MINT if is_sel else CYAN_DIM, tag_rect, 1)
            t1 = self.f_tiny.render(f"[{idx + 1}] {bay['id']} // {bay['slot']}", True, CYAN_CORE if is_sel else CYAN_BRIGHT)
            t2 = self.f_tiny.render(f"LD {st['load']:4.1f}%  {st['temp']:4.1f}C", True, OK_MINT if st["temp"] < 56 else WARN_AMBER)
            surf.blit(t1, (tag_rect.left + 6, tag_rect.top + 4))
            surf.blit(t2, (tag_rect.left + 6, tag_rect.top + 18))

        # Viewport HUD corner overlay (Yaw/Pitch & Axis Triad)
        hud_txt = self.f_tiny.render(
            f"YAW {math.degrees(self.yaw) % 360:05.1f}  PITCH {math.degrees(self.pitch):+05.1f}  EDGES {self.last_edge_count}",
            True,
            CYAN_MID,
        )
        surf.blit(hud_txt, (inner.left + 10, inner.bottom - 18))

        # Mini 3D axis triad in bottom-left of viewport
        ox, oy = inner.left + 44, inner.bottom - 48
        for vec, lbl, col in (
            ((0.35, 0, 0), "X", ALERT_RED),
            ((0, 0.35, 0), "Y", OK_MINT),
            ((0, 0, 0.35), "Z", CYAN_BRIGHT),
        ):
            ex, ey, _ = self._project(*vec, ox, oy, 180.0)
            # Re-center triad around (ox, oy)
            ox0, oy0, _ = self._project(0, 0, 0, ox, oy, 180.0)
            tx, ty = ox + (ex - ox0), oy + (ey - oy0)
            pygame.draw.line(surf, col, (ox, oy), (int(tx), int(ty)), 1)
            surf.blit(self.f_tiny.render(lbl, True, col), (int(tx) + 2, int(ty) - 6))

        surf.set_clip(old_clip)

    def _draw_inspector_panel(self, surf: pygame.Surface):
        r = self.inspector_rect
        if self.selected_bay is None:
            self._draw_panel_box(surf, r, "SCHEMATIC INSPECTOR // CLUSTER", "OVERVIEW")
            total_pwr = sum(st["power"] for st in self.bay_stats[:-1])
            total_bw = sum(st["bw"] for st in self.bay_stats)
            avg_load = sum(st["load"] for st in self.bay_stats) / len(self.bay_stats)
            max_temp = max(st["temp"] for st in self.bay_stats)

            metrics = [
                ("AVG LOAD", f"{avg_load:4.1f}%", CYAN_CORE),
                ("PEAK TEMP", f"{max_temp:4.1f} C", WARN_AMBER if max_temp > 57 else OK_MINT),
                ("BACKPLANE", f"{total_bw:5.0f} Gbps", CYAN_BRIGHT),
                ("POWER DRAW", f"{total_pwr / 1000.0:4.2f} kW", OK_MINT),
            ]
            for i, (k, v, col) in enumerate(metrics):
                mx = r.left + 12 + (i % 2) * 196
                my = r.top + 38 + (i // 2) * 58
                box = pygame.Rect(mx, my, 186, 48)
                pygame.draw.rect(surf, CARD_BG, box)
                pygame.draw.rect(surf, CYAN_DIM, box, 1)
                surf.blit(self.f_tiny.render(k, True, CYAN_MID), (box.left + 8, box.top + 5))
                surf.blit(self.f_metric.render(v, True, col), (box.left + 8, box.top + 20))

            tip = self.f_small.render("Press 1-6 or click a bay below to isolate wireframe.", True, CYAN_MAIN)
            surf.blit(tip, (r.left + 12, r.bottom - 18))
        else:
            bay = BAYS[self.selected_bay]
            st = self.bay_stats[self.selected_bay]
            self._draw_panel_box(surf, r, f"INSPECTOR // {bay['id']} ({bay['slot']})", "ONLINE")

            surf.blit(self.f_bold.render(bay["name"], True, CYAN_CORE), (r.left + 12, r.top + 34))
            surf.blit(self.f_small.render(bay["role"], True, CYAN_MAIN), (r.left + 12, r.top + 52))

            # 4 inline telemetry readouts
            stats_line = (
                f"LOAD {st['load']:4.1f}%   TEMP {st['temp']:4.1f}C   "
                f"PWR {st['power']:4.0f}W   IO {st['bw']:4.0f}G"
            )
            surf.blit(self.f_bold.render(stats_line, True, OK_MINT), (r.left + 12, r.top + 76))

            # Hardware specs
            for i, sp in enumerate(bay["specs"]):
                surf.blit(self.f_small.render(f"> {sp}", True, CYAN_BRIGHT), (r.left + 14, r.top + 102 + i * 18))

            surf.blit(self.f_tiny.render("PRESS [0] FOR FULL CLUSTER OVERVIEW", True, CYAN_MID), (r.left + 12, r.bottom - 16))

    def _draw_rack_map_panel(self, surf: pygame.Surface):
        r = self.rackmap_rect
        self._draw_panel_box(surf, r, "42U RACK SUBSYSTEM MAP", "CLICK / 1-6")
        self.bay_row_rects = []

        row_h = 27
        start_y = r.top + 34
        for idx, (bay, st) in enumerate(zip(BAYS, self.bay_stats)):
            row = pygame.Rect(r.left + 10, start_y + idx * (row_h + 2), r.width - 20, row_h)
            self.bay_row_rects.append(row)
            is_sel = self.selected_bay == idx

            pygame.draw.rect(surf, (18, 42, 50) if is_sel else CARD_BG, row)
            pygame.draw.rect(surf, OK_MINT if is_sel else CYAN_DIM, row, 1)

            # Bay index & name
            lbl = self.f_small.render(f"[{idx + 1}] {bay['id']:6s} {bay['name'][:15]:15s}", True, CYAN_CORE if is_sel else CYAN_BRIGHT)
            surf.blit(lbl, (row.left + 6, row.top + 6))

            # Load mini-bar
            bar_x = row.left + 216
            bar_w = 82
            bar_r = pygame.Rect(bar_x, row.top + 8, bar_w, 10)
            pygame.draw.rect(surf, CYAN_DARK, bar_r)
            fill_w = int(bar_w * (st["load"] / 100.0))
            bar_col = WARN_AMBER if st["load"] > 80.0 else OK_MINT
            pygame.draw.rect(surf, bar_col, (bar_x, row.top + 8, fill_w, 10))
            pygame.draw.rect(surf, CYAN_DIM, bar_r, 1)

            # Temp readout
            t_col = WARN_AMBER if st["temp"] > 56.0 else CYAN_MAIN
            t_txt = self.f_small.render(f"{st['temp']:4.1f}C", True, t_col)
            surf.blit(t_txt, (row.right - 46, row.top + 6))

    def _draw_oscilloscope_panel(self, surf: pygame.Surface):
        r = self.scope_rect
        self._draw_panel_box(surf, r, "BACKPLANE BUS & THERMAL TRACE", "LIVE 12Hz")

        gx, gy = r.left + 12, r.top + 36
        gw, gh = r.width - 24, r.height - 62
        graph_rect = pygame.Rect(gx, gy, gw, gh)
        pygame.draw.rect(surf, (8, 16, 20), graph_rect)
        pygame.draw.rect(surf, CYAN_DIM, graph_rect, 1)

        # Horizontal & vertical oscilloscope grid
        for i in range(1, 4):
            y = gy + int(gh * i / 4)
            pygame.draw.line(surf, (16, 40, 48), (gx + 1, y), (gx + gw - 1, y), 1)
        for i in range(1, 6):
            x = gx + int(gw * i / 6)
            pygame.draw.line(surf, (16, 40, 48), (x, gy + 1), (x, gy + gh - 1), 1)

        # Plot Bandwidth trace (300..800 Gbps mapped to graph height)
        if len(self.bw_history) > 1:
            pts_bw = []
            for i, val in enumerate(self.bw_history):
                px = gx + int((i / (len(self.bw_history) - 1)) * gw)
                norm = max(0.05, min(0.95, (val - 320.0) / 480.0))
                py = gy + gh - int(norm * gh)
                pts_bw.append((px, py))
            pygame.draw.lines(surf, CYAN_BRIGHT, False, pts_bw, 2)

        # Plot Peak Thermal trace (20..75 C mapped to graph height)
        if len(self.temp_history) > 1:
            pts_tm = []
            for i, val in enumerate(self.temp_history):
                px = gx + int((i / (len(self.temp_history) - 1)) * gw)
                norm = max(0.05, min(0.95, (val - 20.0) / 55.0))
                py = gy + gh - int(norm * gh)
                pts_tm.append((px, py))
            pygame.draw.lines(surf, OK_MINT, False, pts_tm, 1)

        # Legend footer inside scope card
        cur_bw = self.bw_history[-1]
        cur_tm = self.temp_history[-1]
        surf.blit(self.f_tiny.render(f"-- BUS: {cur_bw:5.1f} Gbps", True, CYAN_BRIGHT), (gx, r.bottom - 18))
        surf.blit(self.f_tiny.render(f"-- PEAK TEMP: {cur_tm:4.1f} C", True, OK_MINT), (gx + 178, r.bottom - 18))

    def _draw_footer(self, surf: pygame.Surface):
        ftr = pygame.Rect(18, 658, self.w - 36, 46)
        pygame.draw.rect(surf, PANEL_BG, ftr)
        pygame.draw.rect(surf, CYAN_DIM, ftr, 1)

        controls = (
            "[SPACE] ORBIT   [V] VIEW   [X] EXPLODE   [1-6 / CLICK] INSPECT BAY   "
            "[ARROWS / DRAG] ROTATE   [R] RESET"
        )
        surf.blit(self.f_small.render(controls, True, CYAN_MAIN), (ftr.left + 14, ftr.top + 15))
        right_lbl = self.f_tiny.render("F1 HOME  |  F9 SERVER_DASH", True, CYAN_MID)
        surf.blit(right_lbl, (ftr.right - right_lbl.get_width() - 14, ftr.top + 16))


# ---------------------------------------------------------------------------
# Plugin Factory Entrypoint (called by app_code.py)
# ---------------------------------------------------------------------------
def create_screen(width: int, height: int, sound: RetroSoundBank) -> ServerDashScreen:
    return ServerDashScreen(width, height, sound)


# ---------------------------------------------------------------------------
# Standalone Execution Support
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    pygame.mixer.pre_init(22050, -16, 1, 512)
    pygame.init()
    pygame.display.set_caption("CYBER CLI // SERVER_DASH WIREFRAME SCHEMATIC (STANDALONE)")
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    buf = pygame.Surface((WIDTH, HEIGHT))
    clock = pygame.time.Clock()
    snd = RetroSoundBank()
    crt = CrispCRTProcessor(WIDTH, HEIGHT)
    view = ServerDashScreen(WIDTH, HEIGHT, snd)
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