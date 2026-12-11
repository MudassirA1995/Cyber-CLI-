"""
CYBER CLI — Alternate Bootup Command Module (commands/boot_code1.py)
====================================================================
Drop this file into `cyber_cli/commands/` — no changes to `app_code.py` needed.
Type `reload` (or restart `app_code.py`), then run `boot1` / `boot_code1` or press F4.
"""

import array
import math
import random
import sys
import pygame

# ---------------------------------------------------------------------------
# Plugin Metadata (auto-discovered by app_code.py)
# ---------------------------------------------------------------------------
COMMAND_NAME = "boot1"
ALIASES = ["boot_code1", "boot_1"]
HOTKEY = pygame.K_F4
DESCRIPTION = "Alternate 5-stage CYBER CLI bootup (boot_code1)"

# ---------------------------------------------------------------------------
# Configuration & Crisp Cybersecurity CRT Palette (1280x720 Landscape)
# ---------------------------------------------------------------------------
WIDTH, HEIGHT = 1280, 720
FPS = 60

BG_CRT = (7, 13, 15)            # Deep obsidian-slate CRT glass
PANEL_BG = (10, 18, 22)         # Clean recessed console surface
CARD_BG = (12, 23, 28)          # Subsystem monitor card surface

CYAN_CORE = (224, 252, 255)     # Ultra-crisp bright highlight
CYAN_BRIGHT = (102, 226, 240)   # Primary cyber-cyan text / borders
CYAN_MAIN = (54, 184, 206)      # Secondary text / traces
CYAN_MID = (38, 126, 146)       # Muted matrix / diagnostic codes
CYAN_DIM = (22, 66, 80)         # Hairline borders & grids
CYAN_DARK = (13, 36, 44)        # Recessed bar / checkbox fill

OK_MINT = (72, 238, 168)        # ONLINE / VERIFIED / OK
OK_BG = (14, 54, 42)
WARN_AMBER = (255, 192, 68)     # SYNCING / WARNING keyword
ALERT_RED = (244, 82, 86)       # OFFLINE / DENY / CRITICAL
ALERT_BG = (76, 22, 26)


# ---------------------------------------------------------------------------
# Procedural Retro Audio Synthesizer (Pure stdlib + pygame.mixer)
# ---------------------------------------------------------------------------
class RetroSoundBank:
    """Synthesizes subtle CRT power-on, key clicks, packet blips, and OK chimes."""

    def __init__(self, sample_rate: int = 22050):
        self.enabled = False
        self.muted = False
        self.sr = sample_rate
        self.sounds = {}
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init(frequency=sample_rate, size=-16, channels=1, buffer=512)
            self._build_sounds()
            self.enabled = True
        except Exception:
            self.enabled = False

    def _make_sound(self, samples) -> pygame.mixer.Sound:
        buf = array.array("h", (max(-32767, min(32767, int(s * 32767))) for s in samples))
        return pygame.mixer.Sound(buffer=buf.tobytes())

    def _build_sounds(self):
        sr = self.sr

        n = int(sr * 0.50)
        s_power = []
        for i in range(n):
            t = i / sr
            env = math.exp(-t * 6.0)
            freq = 180 + 920 * math.exp(-t * 8.5)
            val = (
                0.26 * math.sin(2 * math.pi * freq * t)
                + 0.12 * math.sin(2 * math.pi * 60 * t)
                + 0.10 * (random.random() * 2 - 1) * math.exp(-t * 15.0)
            )
            s_power.append(val * env * 0.55)
        self.sounds["power_on"] = self._make_sound(s_power)

        n = int(sr * 0.022)
        s_click = []
        for i in range(n):
            t = i / sr
            env = math.exp(-t * 150.0)
            val = (0.40 * (random.random() * 2 - 1) + 0.35 * math.sin(2 * math.pi * 1950 * t)) * env
            s_click.append(val * 0.30)
        self.sounds["click"] = self._make_sound(s_click)

        n = int(sr * 0.028)
        s_blip = []
        for i in range(n):
            t = i / sr
            env = math.exp(-t * 95.0)
            s_blip.append(math.sin(2 * math.pi * 1040 * t) * env * 0.16)
        self.sounds["blip"] = self._make_sound(s_blip)

        n = int(sr * 0.16)
        s_ok = []
        for i in range(n):
            t = i / sr
            freq = 920 if t < 0.07 else 1380
            env = min(1.0, t / 0.008) * math.exp(-max(0.0, t - 0.07) * 20.0)
            s_ok.append(math.sin(2 * math.pi * freq * t) * env * 0.24)
        self.sounds["ok"] = self._make_sound(s_ok)

        n = int(sr * 1.5)
        s_hum = []
        for i in range(n):
            t = i / sr
            val = 0.06 * math.sin(2 * math.pi * 55 * t) + 0.03 * math.sin(2 * math.pi * 110 * t)
            s_hum.append(val)
        self.sounds["hum"] = self._make_sound(s_hum)

    def play(self, name: str, volume: float = 0.55, loops: int = 0):
        if self.enabled and not self.muted and name in self.sounds:
            snd = self.sounds[name]
            snd.set_volume(volume)
            snd.play(loops=loops)

    def stop_all(self):
        if self.enabled:
            pygame.mixer.stop()


# ---------------------------------------------------------------------------
# Razor-Sharp Retro CRT Post-Processing Pipeline (for standalone runs)
# ---------------------------------------------------------------------------
class CrispCRTProcessor:
    BLOOM_PRESETS = {
        "CRISP": 22,
        "RETRO": 52,
        "OFF": 0,
    }
    PRESET_ORDER = ("CRISP", "RETRO", "OFF")

    def __init__(self, width: int, height: int):
        self.w = width
        self.h = height
        self.enabled = True
        self.bloom_mode = "CRISP"
        self.scanlines = self._build_scanlines(width, height)
        self.vignette = self._build_vignette(width, height)

    def cycle_bloom(self):
        idx = self.PRESET_ORDER.index(self.bloom_mode)
        self.bloom_mode = self.PRESET_ORDER[(idx + 1) % len(self.PRESET_ORDER)]

    def _build_scanlines(self, w: int, h: int) -> pygame.Surface:
        surf = pygame.Surface((w, h), pygame.SRCALPHA)
        for y in range(0, h, 3):
            pygame.draw.line(surf, (0, 0, 0, 24), (0, y), (w, y))
        return surf

    def _build_vignette(self, w: int, h: int) -> pygame.Surface:
        sw, sh = w // 4, h // 4
        small = pygame.Surface((sw, sh), pygame.SRCALPHA)
        cx, cy = sw / 2.0, sh / 2.0
        for y in range(sh):
            dy = (y - cy) / cy
            for x in range(sw):
                dx = (x - cx) / cx
                dist = (abs(dx) ** 4.0 + abs(dy) ** 4.0) ** (1.0 / 4.0)
                if dist > 0.84:
                    alpha = min(115, int(((dist - 0.84) / 0.30) ** 1.5 * 115))
                    small.set_at((x, y), (0, 3, 5, alpha))
        return pygame.transform.smoothscale(small, (w, h))

    def apply(self, src: pygame.Surface, dest: pygame.Surface, elapsed: float):
        if not self.enabled:
            dest.blit(src, (0, 0))
            return

        dest.blit(src, (0, 0))

        strength = self.BLOOM_PRESETS[self.bloom_mode]
        if strength > 0:
            small = pygame.transform.smoothscale(src, (self.w // 4, self.h // 4))
            glow = pygame.transform.smoothscale(small, (self.w, self.h))
            k = max(1, int(strength * (0.95 + 0.05 * math.sin(elapsed * 38.0))))
            glow.fill((k, k, k), special_flags=pygame.BLEND_RGB_MULT)
            dest.blit(glow, (0, 0), special_flags=pygame.BLEND_RGB_ADD)

        dest.blit(self.scanlines, (0, 0))
        dest.blit(self.vignette, (0, 0))


# ---------------------------------------------------------------------------
# Stage 4 Helper: Symmetric Octagonal Cyber-Shield Circuit Generator
# ---------------------------------------------------------------------------
def build_cyber_circuit(cx: int, cy: int, radius: int):
    step = 18
    grid_r = radius // step
    segments = []
    rng = random.Random(4242)

    visited = set()
    for gx in range(0, grid_r + 1):
        for gy in range(2, grid_r + 1):
            if gx + gy > int(grid_r * 1.42) or max(gx, gy) > grid_r:
                continue
            if (gx, gy) in visited or rng.random() > 0.45:
                continue

            x, y = gx, gy
            trace_len = rng.randint(2, 6)
            dirs = [(1, 0), (0, 1), (1, 1), (-1, 1), (0, -1), (1, -1)]
            d = rng.choice(dirs)

            for _ in range(trace_len):
                nx, ny = x + d[0], y + d[1]
                if nx < 0 or ny < 2 or nx + ny > int(grid_r * 1.42) or max(nx, ny) > grid_r:
                    break
                if rng.random() < 0.35:
                    d = rng.choice(dirs)
                p1 = (x * step, y * step)
                p2 = (nx * step, ny * step)
                dist = math.hypot((x + nx) * 0.5, (y + ny) * 0.5) / grid_r
                node = rng.random() < 0.28

                for sx in (-1, 1):
                    for sy in (-1, 1):
                        a = (cx + sx * p1[0], cy + sy * p1[1])
                        b = (cx + sx * p2[0], cy + sy * p2[1])
                        segments.append((dist, a, b, node))

                visited.add((x, y))
                x, y = nx, ny

    oct_pts = [
        (cx - radius, cy - int(radius * 0.42)),
        (cx - int(radius * 0.42), cy - radius),
        (cx + int(radius * 0.42), cy - radius),
        (cx + radius, cy - int(radius * 0.42)),
    ]
    for i in range(len(oct_pts) - 1):
        segments.append((0.95, oct_pts[i], oct_pts[i + 1], False))
        a = (oct_pts[i][0], 2 * cy - oct_pts[i][1])
        b = (oct_pts[i + 1][0], 2 * cy - oct_pts[i + 1][1])
        segments.append((0.95, a, b, False))

    segments.sort(key=lambda item: item[0])
    return segments


# ---------------------------------------------------------------------------
# Main CYBER CLI Bootup Controller (Plugin + Standalone Compatible)
# ---------------------------------------------------------------------------
class CyberCLIBootup:
    T_STAGE_1 = 0.0
    T_STAGE_2 = 1.3
    T_STAGE_3 = 2.5
    T_STAGE_4 = 7.2
    T_STAGE_5 = 10.4

    MATRIX_CHARS = list("0123456789ABCDEF/:.#*")

    BOOT_INTRO_LINES = [
        ('BOOT_MODE "ZERO_TRUST_ENFORCED"', CYAN_BRIGHT),
        ('KERNEL    "LOADING SECCOMP-BPF SANDBOX..."', CYAN_MAIN),
        ('CRYPTO    "MOUNTING AES-256-GCM KEY VAULT..."', CYAN_MAIN),
        ('HSM_AUTH  "VERIFYING HARDWARE ROOT OF TRUST..."', CYAN_MAIN),
        ('NET_STACK "ISOLATING INGRESS / EGRESS INTERFACES..."', CYAN_MAIN),
        ('DAEMONS   "SPAWNING SOC TELEMETRY COLLECTORS..."', CYAN_MAIN),
        ('STATUS    "CORE HANDSHAKE VERIFIED."', OK_MINT),
        ("", CYAN_MAIN),
        ("CIPHER_SUITE = ( TLS1.3, CHACHA20, X25519, SHA384 )", CYAN_MID),
        ("POLICY_RING  = ( RING_0: LOCKED, RING_3: ISOLATED )", CYAN_MID),
        ("EXEC (SEC_BOOTSTRAP) -> VERIFY_INTEGRITY (ALL)", CYAN_MAIN),
        ("RETURN 0x00 // PASS", OK_MINT),
    ]

    SEC_AUDIT_SCRIPT = [
        ("MODULE ZERO_TRUST_BOOTSTRAP WHERE", None, None),
        ("IMPORT KERNEL.SECCOMP (ENFORCE_RING0)", None, None),
        ("IMPORT NET.FIREWALL (NFTABLES_RULESET)", None, None),
        ("", None, None),
        ("INIT_DEFENSE_STACK :: IO SEC_STATE", None, None),
        ("INIT_DEFENSE_STACK = DO", None, None),
        ("  HSM_OK <- VERIFY_TPM_ATTESTATION", None, None),
        ("  WHEN (NOT HSM_OK) $ DO", None, None),
        ('    LOG_ALERT "CRITICAL: HARDWARE ATTESTATION FAILED"', "CRITICAL", ALERT_RED),
        ("    LOCKDOWN_ALL_PORTS", "LOCKDOWN_ALL_PORTS", ALERT_RED),
        ('  LOG_INFO "ATTESTATION PASSED // LOADING FIREWALL"', "PASSED", OK_MINT),
        ("  APPLY_POLICY DEFAULT_INGRESS = DENY", "DENY", ALERT_RED),
        ("  APPLY_POLICY AUTH_TUNNEL     = ALLOW", "ALLOW", OK_MINT),
        ("  IDS_SIGS <- LOAD_SURICATA_RULESET (V2026.12)", None, None),
        ('  LOG_INFO "LOADED 48,920 INTRUSION SIGNATURES"', None, None),
        ("  VAULT_STATE <- UNSEAL_KMS_SHARDS (3 OF 5)", None, None),
        ('  LOG_INFO "VAULT STATUS: ENCRYPTED & SEALED"', "ENCRYPTED", OK_MINT),
        ("  EDR_AGENTS <- POLL_ENDPOINT_FLEET (NODES=128)", None, None),
        ("  WHEN (ANOMALY_SCORE > 0.75) $ DO", None, None),
        ('    LOG_WARN "WARNING: ISOLATING UNVERIFIED HOST"', "WARNING", WARN_AMBER),
        ("  SIEM_SYNC <- STREAM_TELEMETRY (TLS_MUTUAL)", None, None),
        ('  LOG_INFO "ALL PERIMETER DEFENSES HARDENED"', "HARDENED", OK_MINT),
        ("", None, None),
        ("CHECK_FIREWALL_CORE    :: IO STATUS  -> VERIFIED", "VERIFIED", OK_MINT),
        ("CHECK_IDS_IPS_ENGINE   :: IO STATUS  -> VERIFIED", "VERIFIED", OK_MINT),
        ("CHECK_SIEM_PIPELINE    :: IO STATUS  -> SYNCING", "SYNCING", WARN_AMBER),
        ("CHECK_ZERO_TRUST_IAM   :: IO STATUS  -> VERIFIED", "VERIFIED", OK_MINT),
        ("CHECK_AES256_VAULT     :: IO STATUS  -> ENCRYPTED", "ENCRYPTED", OK_MINT),
        ("CHECK_THREAT_INTEL     :: IO STATUS  -> SYNCING", "SYNCING", WARN_AMBER),
        ("CHECK_ENDPOINT_EDR     :: IO STATUS  -> VERIFIED", "VERIFIED", OK_MINT),
        ("CHECK_PACKET_SNIFFER   :: IO STATUS  -> ACTIVE", "ACTIVE", OK_MINT),
        ("CHECK_HONEYPOT_DECOY   :: IO STATUS  -> ARMED", "ARMED", WARN_AMBER),
        ("CHECK_QUANTUM_VPN      :: IO STATUS  -> ENCRYPTED", "ENCRYPTED", OK_MINT),
    ]

    CYBER_SYSTEMS = [
        ("FIREWALL CORE",    "FW-01",  0.4),
        ("IDS / IPS ENGINE", "IDS-02", 3.8),
        ("SIEM TELEMETRY",   "SIM-03", 12.2),
        ("ZERO-TRUST IAM",   "IAM-04", 6.2),
        ("AES-256 VAULT",    "KMS-05", 1.8),
        ("THREAT INTEL",     "CTI-06", 8.0),
        ("ENDPOINT EDR",     "EDR-07", 9.6),
        ("PACKET SNIFFER",   "DPI-08", 4.9),
        ("HONEYPOT NET",     "HNY-09", 10.8),
        ("QUANTUM VPN",      "VPN-10", 13.6),
    ]

    def __init__(self, width: int, height: int, sound: RetroSoundBank):
        self.w = width
        self.h = height
        self.sound = sound

        font_name = self._pick_mono_font()
        self.font_title = pygame.font.SysFont(font_name, 34, bold=True)
        self.font_header = pygame.font.SysFont(font_name, 20, bold=True)
        self.font_big = pygame.font.SysFont(font_name, 34, bold=True)
        self.font_matrix = pygame.font.SysFont(font_name, 18, bold=True)
        self.font_code = pygame.font.SysFont(font_name, 15, bold=True)
        self.font_small = pygame.font.SysFont(font_name, 14, bold=True)
        self.font_tiny = pygame.font.SysFont(font_name, 12, bold=True)

        self.cols = 54
        self.rows = 22
        self.matrix_grid = []
        self.matrix_reveal = []

        # Adapt mandala radius to the viewport height passed by app_code.py
        radius = min(245, int(height * 0.38))
        self.circuit_segments = build_cyber_circuit(width // 2, height // 2, radius)
        self.reset()

    @staticmethod
    def _pick_mono_font() -> str:
        available = {f.lower() for f in pygame.font.get_fonts()}
        for candidate in ("consolas", "dejavusansmono", "couriernew", "lucidaconsole", "monospace"):
            if candidate in available:
                return candidate
        return pygame.font.get_default_font()

    # --- Plugin lifecycle hooks called by app_code.py ---
    def on_enter(self):
        self.reset()

    def on_exit(self):
        self.sound.stop_all()

    def handle_event(self, event: pygame.event.Event) -> bool:
        if event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_r, pygame.K_SPACE):
                self.reset()
                return True
            if pygame.K_1 <= event.key <= pygame.K_5:
                self.jump_to_stage(event.key - pygame.K_0)
                return True
        return False

    def reset(self, start_time: float = 0.0):
        self.elapsed = start_time
        self.last_click_t = -1.0
        self.ok_played_fw = False
        self.ok_played_siem = False
        self.online_count_prev = 0

        self.matrix_grid = [
            [random.choice(self.MATRIX_CHARS) for _ in range(self.cols)]
            for _ in range(self.rows)
        ]
        self.matrix_reveal = [
            [random.uniform(0.0, 1.35) for _ in range(self.cols)]
            for _ in range(self.rows)
        ]

        self.sound.stop_all()
        if start_time < 0.2:
            self.sound.play("power_on", volume=0.55)
        self.sound.play("hum", volume=0.18, loops=-1)

    def jump_to_stage(self, stage: int):
        starts = {
            1: self.T_STAGE_1,
            2: self.T_STAGE_2,
            3: self.T_STAGE_3,
            4: self.T_STAGE_4,
            5: self.T_STAGE_5,
        }
        if stage in starts:
            self.reset(starts[stage])

    def update(self, dt: float):
        self.elapsed += dt

        if self.T_STAGE_3 <= self.elapsed < self.T_STAGE_4 - 0.6:
            for _ in range(38):
                r = random.randrange(self.rows)
                c = random.randrange(self.cols)
                self.matrix_grid[r][c] = random.choice(self.MATRIX_CHARS)
            if self.elapsed - self.last_click_t > 0.07:
                self.sound.play("blip", volume=0.12)
                self.last_click_t = self.elapsed

        if self.T_STAGE_2 <= self.elapsed < self.T_STAGE_2 + 0.9:
            if self.elapsed - self.last_click_t > 0.055:
                self.sound.play("click", volume=0.20)
                self.last_click_t = self.elapsed
        elif self.elapsed >= self.T_STAGE_5:
            t5 = self.elapsed - self.T_STAGE_5
            if (0.15 <= t5 < 1.9) or (5.4 <= t5 < 10.8):
                if self.elapsed - self.last_click_t > 0.055:
                    self.sound.play("click", volume=0.13)
                    self.last_click_t = self.elapsed

            online_now = sum(1 for _, _, thr in self.CYBER_SYSTEMS if t5 >= thr)
            if online_now > self.online_count_prev:
                self.sound.play("blip", volume=0.18)
                self.online_count_prev = online_now

    def draw(self, surf: pygame.Surface):
        surf.fill(BG_CRT)
        t = self.elapsed

        if t < self.T_STAGE_2:
            self._draw_stage1_crt_poweron(surf, t - self.T_STAGE_1)
        elif t < self.T_STAGE_3:
            self._draw_stage2_title_typein(surf, t - self.T_STAGE_2)
        elif t < self.T_STAGE_4:
            self._draw_stage3_cipher_matrix(surf, t - self.T_STAGE_3)
        elif t < self.T_STAGE_5:
            self._draw_stage4_cyber_mandala(surf, t - self.T_STAGE_4)
        else:
            self._draw_stage5_cyber_console(surf, t - self.T_STAGE_5)

    def _draw_stage1_crt_poweron(self, surf: pygame.Surface, lt: float):
        cx, cy = self.w // 2, self.h // 2

        if lt < 0.60:
            p = lt / 0.60
            half_w = int((self.w * 0.5) * (1.0 - 0.96 * (p ** 2.4)))
            thickness = max(2, int(7 * (1.0 - 0.65 * p)))
            for pad, col in ((10, CYAN_DIM), (4, CYAN_MID), (2, CYAN_MAIN)):
                pygame.draw.rect(
                    surf, col, (cx - half_w, cy - thickness // 2 - pad, half_w * 2, thickness + pad * 2)
                )
            pygame.draw.rect(
                surf, CYAN_CORE, (cx - half_w, cy - thickness // 2, max(4, half_w * 2), thickness)
            )
        elif lt < 1.05:
            p = (lt - 0.60) / 0.45
            r = max(2, int(9 * (1.0 - 0.55 * p)))
            pygame.draw.circle(surf, CYAN_MID, (cx, cy), r + 6)
            pygame.draw.circle(surf, CYAN_BRIGHT, (cx, cy), r + 2)
            pygame.draw.circle(surf, CYAN_CORE, (cx, cy), r)

    def _draw_stage2_title_typein(self, surf: pygame.Surface, lt: float):
        text = "INITIALIZING CYBER CLI"
        chars = min(len(text), int(lt / 0.042) + 1)
        shown = text[:chars] + ("_" if (int(lt * 10) % 2 == 0 and chars < len(text)) else "")
        self._draw_crisp_title(surf, self.font_title, shown, self.w // 2, self.h // 2)

    def _draw_stage3_cipher_matrix(self, surf: pygame.Surface, lt: float):
        cx, cy = self.w // 2, self.h // 2
        pad_x, pad_y = 54, 34
        cell_w = (self.w - pad_x * 2) / self.cols
        cell_h = (self.h - pad_y * 2) / self.rows

        if lt < 3.9:
            for r in range(self.rows):
                y = int(pad_y + r * cell_h)
                for c in range(self.cols):
                    x = int(pad_x + c * cell_w)
                    if abs(y - cy) < 36 and abs(x - cx) < 250:
                        continue
                    if lt >= self.matrix_reveal[r][c]:
                        h_val = (r * 29 + c * 19 + int(lt * 12)) % 13
                        col = OK_MINT if h_val == 0 else (CYAN_BRIGHT if h_val < 3 else (CYAN_MAIN if h_val < 7 else CYAN_MID))
                        img = self.font_matrix.render(self.matrix_grid[r][c], True, col)
                        surf.blit(img, (x, y))

        if lt < 1.3:
            label = "INITIALIZING CYBER CLI"
        elif lt < 2.4:
            target = "CYBER CLI // SEC-OS"
            p = (lt - 1.3) / 1.1
            locked = int(p * len(target))
            rng_local = random.Random(int(lt * 22))
            label = "".join(
                ch if (i < locked or ch in (" ", "/", "-")) else rng_local.choice("0123456789ABCDEF#")
                for i, ch in enumerate(target)
            )
        else:
            label = "CYBER CLI // SEC-OS"

        self._draw_crisp_title(surf, self.font_title, label, cx, cy)

    def _draw_stage4_cyber_mandala(self, surf: pygame.Surface, lt: float):
        cx, cy = self.w // 2, self.h // 2
        if lt > 2.85:
            return

        p = min(1.0, lt / 1.8)
        count = int(len(self.circuit_segments) * p)

        rail_len = int(240 * p)
        if rail_len > 10:
            for side in (-1, 1):
                x0 = cx + side * 270
                x1 = x0 + side * rail_len
                pygame.draw.line(surf, CYAN_DIM, (x0, cy), (x1, cy), 2)
                for offset_y in (-100, 100):
                    pygame.draw.line(
                        surf, CYAN_DIM, (x0 + side * 28, cy + offset_y), (x1 - side * 18, cy + offset_y), 1
                    )

        for i in range(count):
            dist, a, b, has_node = self.circuit_segments[i]
            age = p - dist * 0.75
            col = OK_MINT if age < 0.12 else (CYAN_BRIGHT if dist < 0.55 else CYAN_MAIN)
            pygame.draw.line(surf, col, a, b, 2)
            if has_node:
                pygame.draw.circle(surf, CYAN_CORE, b, 3)

        pygame.draw.rect(surf, BG_CRT, (cx - 210, cy - 30, 420, 60))
        self._draw_crisp_title(surf, self.font_title, "CYBER CLI // SEC-OS", cx, cy)

    def _draw_stage5_cyber_console(self, surf: pygame.Surface, lt: float):
        mx, my = 28, 16
        outer = pygame.Rect(mx, my, self.w - mx * 2, self.h - my * 2)
        pygame.draw.rect(surf, PANEL_BG, outer)
        pygame.draw.rect(surf, CYAN_MAIN, outer, 2)

        hdr_rect = pygame.Rect(outer.x + 14, outer.y + 10, outer.w - 28, 52)
        pygame.draw.rect(surf, CYAN_DARK, hdr_rect)
        pygame.draw.rect(surf, CYAN_MAIN, hdr_rect, 2)

        title_box = pygame.Rect(hdr_rect.x + 8, hdr_rect.y + 6, int(hdr_rect.w * 0.82), 26)
        pygame.draw.rect(surf, CYAN_BRIGHT, title_box)
        t_img = self.font_header.render("CYBER CLI // SECURITY OPERATIONS CONSOLE", True, BG_CRT)
        surf.blit(t_img, (title_box.x + 12, title_box.y + 2))

        sub_img = self.font_tiny.render(
            "ZERO-TRUST KERNEL v4.2   |   NODE: SOC-ALPHA-01   |   AES-256-GCM ENCRYPTED",
            True,
            CYAN_MAIN,
        )
        surf.blit(sub_img, (title_box.x + 10, title_box.bottom + 3))

        emblem_rect = pygame.Rect(title_box.right + 14, hdr_rect.y + 6, hdr_rect.right - title_box.right - 22, 40)
        self._draw_cyber_shield_emblem(surf, emblem_rect)

        body_y = hdr_rect.bottom + 12
        body_h = outer.bottom - body_y - 42
        gap = 14
        left_w = int((outer.w - 28 - gap) * 0.54)
        right_w = (outer.w - 28 - gap) - left_w

        cmd_rect = pygame.Rect(outer.x + 14, body_y, left_w, body_h)
        mon_rect = pygame.Rect(cmd_rect.right + gap, body_y, right_w, body_h)

        self._draw_panel_box(surf, cmd_rect, "SECURITY BOOT SEQUENCE")
        cmd_inner = pygame.Rect(cmd_rect.x + 14, cmd_rect.y + 36, cmd_rect.w - 28, cmd_rect.h - 46)

        if lt < 2.2:
            self._draw_phase_boot_log(surf, cmd_inner, lt)
        elif lt < 5.4:
            self._draw_phase_progress(
                surf,
                cmd_inner,
                lt - 2.2,
                header="INITIALIZING PERIMETER DEFENSES",
                label1="ARMING NEXT-GEN FIREWALL",
                label2="LOADING IDS/IPS SIGNATURE MATRIX",
                ok_flag="fw",
            )
        elif lt < 11.2:
            self._draw_phase_audit_scroll(surf, cmd_inner, lt - 5.4)
        else:
            self._draw_phase_progress(
                surf,
                cmd_inner,
                lt - 11.2,
                header="ACTIVATING THREAT INTELLIGENCE ENGINE",
                label1="SYNCING SIEM LOG PIPELINES",
                label2="LOCKING ZERO-TRUST ENDPOINTS",
                ok_flag="siem",
            )

        self._draw_panel_box(surf, mon_rect, "DEFENSE SYSTEMS MONITOR")
        self._draw_defense_monitor(surf, mon_rect, lt)

        foot_y = outer.bottom - 28
        pygame.draw.line(surf, CYAN_MAIN, (outer.x, foot_y - 4), (outer.right, foot_y - 4), 2)
        online_cnt = sum(1 for _, _, thr in self.CYBER_SYSTEMS if lt >= thr)
        pkts = 1420 + int(310 * math.sin(lt * 2.7) + 95 * math.sin(lt * 7.1))
        cpu = 18 + int(7 * math.sin(lt * 1.7) + 3 * math.sin(lt * 4.9))
        mem = 41 + int(4 * math.sin(lt * 0.8))

        left_str = f"TUNNEL: WG-256 ACTIVE   |   SYSTEMS ONLINE: {online_cnt:02d}/{len(self.CYBER_SYSTEMS):02d}"
        right_str = f"PKTS/S {pkts:04d}   CPU {cpu:02d}%   MEM {mem:02d}%   60Hz"
        left_txt = self.font_tiny.render(
            left_str, True, OK_MINT if online_cnt == len(self.CYBER_SYSTEMS) else CYAN_BRIGHT
        )
        right_txt = self.font_tiny.render(right_str, True, CYAN_BRIGHT)
        surf.blit(left_txt, (outer.x + 14, foot_y + 4))
        surf.blit(right_txt, (outer.right - right_txt.get_width() - 14, foot_y + 4))

    def _draw_panel_box(self, surf: pygame.Surface, rect: pygame.Rect, title: str):
        pygame.draw.rect(surf, (9, 17, 21), rect)
        pygame.draw.rect(surf, CYAN_MAIN, rect, 2)
        bar = pygame.Rect(rect.x, rect.y, rect.w, 26)
        pygame.draw.rect(surf, CYAN_BRIGHT, bar)
        lbl = self.font_code.render(title, True, BG_CRT)
        surf.blit(lbl, (bar.x + 12, bar.y + 4))

    def _draw_cyber_shield_emblem(self, surf: pygame.Surface, rect: pygame.Rect):
        pygame.draw.rect(surf, CYAN_DIM, rect, 1)
        cx, cy = rect.centerx, rect.centery
        shield = [
            (cx, cy - 13),
            (cx + 15, cy - 8),
            (cx + 12, cy + 5),
            (cx, cy + 14),
            (cx - 12, cy + 5),
            (cx - 15, cy - 8),
        ]
        pygame.draw.polygon(surf, OK_MINT, shield, 2)
        pygame.draw.line(surf, CYAN_BRIGHT, (cx - 6, cy + 1), (cx - 1, cy + 6), 2)
        pygame.draw.line(surf, CYAN_BRIGHT, (cx - 1, cy + 6), (cx + 7, cy - 4), 2)
        for side in (-1, 1):
            pygame.draw.line(surf, CYAN_MAIN, (cx + side * 24, cy - 9), (cx + side * 40, cy - 9), 2)
            pygame.draw.line(surf, CYAN_MAIN, (cx + side * 24, cy + 9), (cx + side * 40, cy + 9), 2)

    def _draw_phase_boot_log(self, surf: pygame.Surface, area: pygame.Rect, lt: float):
        lines_shown = min(len(self.BOOT_INTRO_LINES), int(lt * 7.5) + 1)
        y = area.y + 6
        for i in range(lines_shown):
            text, col = self.BOOT_INTRO_LINES[i]
            if i == lines_shown - 1:
                frac = (lt * 7.5) - i
                text = text[: max(1, int(len(text) * min(1.0, frac * 1.4)))]
            surf.blit(self.font_code.render(text, True, col), (area.x + 4, y))
            y += 24

    def _draw_phase_progress(
        self, surf: pygame.Surface, area: pygame.Rect, lt: float, header: str, label1: str, label2: str, ok_flag: str
    ):
        surf.blit(self.font_header.render(header, True, CYAN_BRIGHT), (area.x + 4, area.y + 8))
        surf.blit(self.font_code.render(">> SECURITY HANDSHAKE IN PROGRESS...", True, CYAN_MAIN), (area.x + 4, area.y + 34))

        p1 = min(1.0, max(0.0, lt / 2.2))
        p2 = min(1.0, max(0.0, (lt - 0.35) / 2.15))

        if p1 >= 1.0 and p2 >= 1.0:
            if ok_flag == "fw" and not self.ok_played_fw:
                self.sound.play("ok", volume=0.42)
                self.ok_played_fw = True
            elif ok_flag == "siem" and not self.ok_played_siem:
                self.sound.play("ok", volume=0.42)
                self.ok_played_siem = True

        self._draw_progress_bar(surf, area.x + 4, area.y + 92, area.w - 8, label1, p1)
        self._draw_progress_bar(surf, area.x + 4, area.y + 210, area.w - 8, label2, p2)

        if p1 >= 1.0 and p2 >= 1.0:
            note = "CYBER CLI READY // ALL DEFENSES ONLINE" if ok_flag == "siem" else "PERIMETER ARMED // PROCEEDING TO POLICY AUDIT"
            note_col = OK_MINT
        else:
            note = "VERIFYING CRYPTOGRAPHIC CHECKSUMS & RULE TABLES..."
            note_col = CYAN_MID
        surf.blit(self.font_small.render(note, True, note_col), (area.x + 4, area.bottom - 26))

    def _draw_progress_bar(self, surf: pygame.Surface, x: int, y: int, w: int, label: str, progress: float):
        surf.blit(self.font_code.render(label, True, CYAN_BRIGHT), (x, y))
        bar_w = int(w * 0.78)
        bar_h = 36
        bar_rect = pygame.Rect(x, y + 26, bar_w, bar_h)
        pygame.draw.rect(surf, CYAN_DARK, bar_rect)
        pygame.draw.rect(surf, CYAN_BRIGHT, bar_rect, 2)

        pad = 4
        fill_w = int((bar_w - pad * 2) * progress)
        if fill_w > 0:
            pygame.draw.rect(
                surf,
                OK_MINT if progress >= 1.0 else CYAN_BRIGHT,
                (bar_rect.x + pad, bar_rect.y + pad, fill_w, bar_h - pad * 2),
            )
            for sx in range(bar_rect.x + pad + 14, bar_rect.x + pad + fill_w, 16):
                pygame.draw.line(surf, BG_CRT, (sx, bar_rect.y + pad), (sx, bar_rect.bottom - pad), 2)

        stat_txt = "OK" if progress >= 1.0 else f"{int(progress * 100)}%"
        stat_col = OK_MINT if progress >= 1.0 else CYAN_BRIGHT
        surf.blit(self.font_big.render(stat_txt, True, stat_col), (bar_rect.right + 16, bar_rect.y))

    def _draw_phase_audit_scroll(self, surf: pygame.Surface, area: pygame.Rect, lt: float):
        line_h = 20
        visible_lines = area.h // line_h
        scroll_lines = int(lt * 5.0)
        start_idx = max(0, min(len(self.SEC_AUDIT_SCRIPT) - visible_lines, scroll_lines - visible_lines + 6))
        end_idx = min(len(self.SEC_AUDIT_SCRIPT), start_idx + visible_lines)

        y = area.y + 4
        for idx in range(start_idx, end_idx):
            line, kw, kw_col = self.SEC_AUDIT_SCRIPT[idx]
            if kw and kw in line:
                pre, post = line.split(kw, 1)
                x = area.x + 4
                for part, col in ((pre, CYAN_MAIN), (kw, kw_col), (post, CYAN_MAIN)):
                    if part:
                        img = self.font_code.render(part, True, col)
                        surf.blit(img, (x, y))
                        x += img.get_width()
            else:
                col = CYAN_BRIGHT if line.startswith(("MODULE", "IMPORT", "  LOG_INFO")) else CYAN_MAIN
                surf.blit(self.font_code.render(line, True, col), (area.x + 4, y))
            y += line_h

    def _draw_defense_monitor(self, surf: pygame.Surface, mon_rect: pygame.Rect, lt: float):
        pad_x, pad_y = 14, 38
        col_gap, row_gap = 14, 10
        card_w = (mon_rect.w - pad_x * 2 - col_gap) // 2
        card_h = (mon_rect.h - pad_y - 14 - row_gap * 4) // 5

        for idx, (name, code, threshold) in enumerate(self.CYBER_SYSTEMS):
            col_i = idx // 5
            row_i = idx % 5
            x = mon_rect.x + pad_x + col_i * (card_w + col_gap)
            y = mon_rect.y + pad_y + row_i * (card_h + row_gap)
            is_online = lt >= threshold

            card_rect = pygame.Rect(x, y, card_w, card_h)
            pygame.draw.rect(surf, CARD_BG, card_rect)
            pygame.draw.rect(surf, CYAN_MAIN if is_online else CYAN_DIM, card_rect, 1)

            cb_size = min(42, card_h - 12)
            cb = pygame.Rect(x + 8, y + (card_h - cb_size) // 2, cb_size, cb_size)
            pygame.draw.rect(surf, CYAN_DARK, cb)
            pygame.draw.rect(surf, OK_MINT if is_online else ALERT_RED, cb, 2)
            if is_online:
                pygame.draw.lines(
                    surf, OK_MINT, False,
                    [(cb.x + 7, cb.centery), (cb.centerx - 2, cb.bottom - 9), (cb.right - 7, cb.y + 9)], 3,
                )
            else:
                pygame.draw.line(surf, ALERT_RED, (cb.x + 8, cb.y + 8), (cb.right - 8, cb.bottom - 8), 3)
                pygame.draw.line(surf, ALERT_RED, (cb.right - 8, cb.y + 8), (cb.x + 8, cb.bottom - 8), 3)

            bx = cb.right + 10
            bw = card_rect.right - bx - 8
            top_bar = pygame.Rect(bx, y + 6, bw, 24)
            pygame.draw.rect(surf, CYAN_MAIN if is_online else CYAN_DIM, top_bar)
            surf.blit(self.font_small.render(name, True, BG_CRT if is_online else CYAN_BRIGHT), (top_bar.x + 7, top_bar.y + 3))

            badge_rect = pygame.Rect(bx, top_bar.bottom + 6, 72, 19)
            if is_online:
                pygame.draw.rect(surf, OK_BG, badge_rect)
                pygame.draw.rect(surf, OK_MINT, badge_rect, 1)
                surf.blit(self.font_tiny.render("ONLINE", True, OK_MINT), (badge_rect.x + 8, badge_rect.y + 2))
            else:
                pygame.draw.rect(surf, ALERT_BG, badge_rect)
                pygame.draw.rect(surf, ALERT_RED, badge_rect, 1)
                surf.blit(self.font_tiny.render("OFFLINE", True, ALERT_RED), (badge_rect.x + 8, badge_rect.y + 2))

            surf.blit(self.font_tiny.render(code, True, CYAN_MID), (badge_rect.right + 8, badge_rect.y + 2))

    @staticmethod
    def _draw_crisp_title(surf: pygame.Surface, font: pygame.font.Font, text: str, x: int, y: int):
        img = font.render(text, True, CYAN_CORE)
        surf.blit(img, img.get_rect(center=(x, y)))


# ---------------------------------------------------------------------------
# Plugin Factory (required by app_code.py)
# ---------------------------------------------------------------------------
def create_screen(width: int, height: int, sound: RetroSoundBank):
    return CyberCLIBootup(width, height, sound)


# ---------------------------------------------------------------------------
# Standalone Entry Point
# ---------------------------------------------------------------------------
def main():
    pygame.mixer.pre_init(22050, -16, 1, 512)
    pygame.init()
    pygame.display.set_caption("CYBER CLI // SECURITY OPERATIONS CONSOLE (1280x720)")

    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    content_surf = pygame.Surface((WIDTH, HEIGHT))
    clock = pygame.time.Clock()

    sound = RetroSoundBank()
    crt = CrispCRTProcessor(WIDTH, HEIGHT)
    boot = CyberCLIBootup(WIDTH, HEIGHT, sound)

    running = True
    while running:
        dt = clock.tick(FPS) / 1000.0
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key in (pygame.K_ESCAPE, pygame.K_q):
                    running = False
                elif event.key == pygame.K_c:
                    crt.enabled = not crt.enabled
                elif event.key == pygame.K_b:
                    crt.cycle_bloom()
                elif event.key == pygame.K_m:
                    sound.muted = not sound.muted
                    if sound.muted:
                        sound.stop_all()
                else:
                    boot.handle_event(event)

        boot.update(dt)
        boot.draw(content_surf)
        crt.apply(content_surf, screen, boot.elapsed)
        pygame.display.flip()

    sound.stop_all()
    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    main()