"""
CYBER CLI — Firewall Status Video Feed Module (commands/fire_stat.py)
=====================================================================
Drop this file into `cyber_cli/commands/` — no changes to `app_code.py` needed.
Place `fire_stat.mp4` (or .mov / .avi / .mkv / .webm) in the SAME directory
as `app_code.py`, then restart `app_code.py` (or type `reload`) and run
`fire_stat` (or press F7).

Requires:
    pip install pygame opencv-python

Controls inside Fire Stat screen:
    SPACE : Pause / resume video playback
    R     : Restart video from beginning
    F     : Toggle Fit vs Fill framing
"""

import math
import sys
from pathlib import Path
import pygame

try:
    import cv2
except ImportError:
    cv2 = None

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
COMMAND_NAME = "fire_stat"
ALIASES = ["fire", "firewall", "fw"]
HOTKEY = pygame.K_F7
DESCRIPTION = "Firewall defense telemetry & fire_stat video feed"

VIDEO_EXTENSIONS = (".mp4", ".mov", ".avi", ".mkv", ".webm")


def resolve_video_path(stem: str) -> Path | None:
    """Finds `<stem>.<ext>` in the app_code.py directory (with cwd fallback)."""
    for folder in (_APP_DIR, Path.cwd(), _THIS_DIR):
        for ext in VIDEO_EXTENSIONS:
            candidate = folder / f"{stem}{ext}"
            if candidate.is_file():
                return candidate
    return None


# ---------------------------------------------------------------------------
# Firewall Stat Screen (Looping Video Feed + Right-Hand Firewall Telemetry)
# ---------------------------------------------------------------------------
class FireStatScreen:
    """Plays `fire_stat.*` from the app_code.py directory with live firewall stats."""

    def __init__(self, width: int, height: int, sound: RetroSoundBank):
        self.w = width
        self.h = height
        self.sound = sound
        self.elapsed = 0.0

        font_name = self._pick_mono_font()
        self.font_hdr = pygame.font.SysFont(font_name, 18, bold=True)
        self.font_val = pygame.font.SysFont(font_name, 22, bold=True)
        self.font_small = pygame.font.SysFont(font_name, 13, bold=True)
        self.font_tiny = pygame.font.SysFont(font_name, 11, bold=True)

        self.video_path = resolve_video_path("fire_stat")
        self.cap = None
        self.video_fps = 30.0
        self.frame_accum = 0.0
        self.current_frame = None
        self.frame_index = 0
        self.total_frames = 0
        self.paused = False
        self.fill_mode = False
        self.error_msg = ""

    @staticmethod
    def _pick_mono_font() -> str:
        available = {f.lower() for f in pygame.font.get_fonts()}
        for c in ("consolas", "dejavusansmono", "couriernew", "lucidaconsole", "monospace"):
            if c in available:
                return c
        return pygame.font.get_default_font()

    def _open_video(self):
        self._close_video()
        self.error_msg = ""
        self.frame_accum = 0.0
        self.frame_index = 0
        self.current_frame = None

        if cv2 is None:
            self.error_msg = "opencv-python not installed (run: pip install opencv-python)"
            return

        self.video_path = resolve_video_path("fire_stat")
        if self.video_path is None:
            self.error_msg = f"Video not found: place fire_stat.mp4 in {_APP_DIR}"
            return

        cap = cv2.VideoCapture(str(self.video_path))
        if not cap.isOpened():
            self.error_msg = f"Unable to open video: {self.video_path.name}"
            return

        self.cap = cap
        fps = cap.get(cv2.CAP_PROP_FPS)
        self.video_fps = fps if (fps and 1.0 <= fps <= 120.0) else 30.0
        self.total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
        self._read_next_frame()

    def _close_video(self):
        if self.cap is not None:
            self.cap.release()
            self.cap = None

    def _read_next_frame(self):
        if self.cap is None:
            return
        ok, frame = self.cap.read()
        if not ok:
            self.cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
            ok, frame = self.cap.read()
            self.frame_index = 0
            if not ok:
                return
        self.frame_index = int(self.cap.get(cv2.CAP_PROP_POS_FRAMES) or self.frame_index + 1)
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        h, w = rgb.shape[:2]
        self.current_frame = pygame.image.frombuffer(rgb.tobytes(), (w, h), "RGB").convert()

    # --- Plugin lifecycle hooks called by app_code.py ---
    def on_enter(self):
        self.paused = False
        self._open_video()
        self.sound.play("blip", volume=0.22)

    def on_exit(self):
        self._close_video()

    def handle_event(self, event: pygame.event.Event) -> bool:
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_SPACE:
                self.paused = not self.paused
                self.sound.play("click", volume=0.18)
                return True
            if event.key == pygame.K_r:
                if self.cap is not None:
                    self.cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
                    self._read_next_frame()
                else:
                    self._open_video()
                self.paused = False
                self.sound.play("ok", volume=0.25)
                return True
            if event.key == pygame.K_f:
                self.fill_mode = not self.fill_mode
                self.sound.play("click", volume=0.18)
                return True
        return False

    def update(self, dt: float):
        self.elapsed += dt
        if self.cap is None or self.paused:
            return

        step = 1.0 / self.video_fps
        self.frame_accum += dt
        steps = 0
        while self.frame_accum >= step and steps < 2:
            self.frame_accum -= step
            self._read_next_frame()
            steps += 1

    def draw(self, surf: pygame.Surface):
        surf.fill(BG_CRT)
        mx, my = 28, 16
        outer = pygame.Rect(mx, my, self.w - mx * 2, self.h - my * 2)
        pygame.draw.rect(surf, PANEL_BG, outer)
        pygame.draw.rect(surf, CYAN_MAIN, outer, 2)

        hdr = pygame.Rect(outer.x + 12, outer.y + 10, outer.w - 24, 34)
        pygame.draw.rect(surf, CYAN_DARK, hdr)
        pygame.draw.rect(surf, CYAN_MAIN, hdr, 1)
        surf.blit(
            self.font_hdr.render("PERIMETER DEFENSE // FIRE_STAT FIREWALL FEED", True, CYAN_BRIGHT),
            (hdr.x + 12, hdr.y + 6),
        )
        c_img = self.font_tiny.render("SPACE: PAUSE   |   R: RESTART   |   F: FIT/FILL", True, CYAN_MID)
        surf.blit(c_img, (hdr.right - c_img.get_width() - 12, hdr.y + 10))

        body_y = hdr.bottom + 12
        body_h = outer.bottom - body_y - 40
        gap = 14
        vid_w = int((outer.w - 24 - gap) * 0.68)
        side_w = (outer.w - 24 - gap) - vid_w

        vid_box = pygame.Rect(outer.x + 12, body_y, vid_w, body_h)
        side_box = pygame.Rect(vid_box.right + gap, body_y, side_w, body_h)

        self._draw_video_panel(surf, vid_box)
        self._draw_firewall_sidebar(surf, side_box)

        foot_y = outer.bottom - 26
        pygame.draw.line(surf, CYAN_DIM, (outer.x + 12, foot_y - 4), (outer.right - 12, foot_y - 4), 1)
        src_name = self.video_path.name if self.video_path else "NO SIGNAL"
        state_lbl = "PAUSED" if self.paused else ("LIVE LOOP" if self.cap else "OFFLINE")
        left_info = f"FEED: {src_name}   |   STATE: {state_lbl}   |   POLICY: DEFAULT DENY"
        surf.blit(
            self.font_tiny.render(left_info, True, OK_MINT if self.cap and not self.paused else WARN_AMBER),
            (outer.x + 14, foot_y + 2),
        )

        if self.total_frames > 0:
            right_info = f"FRAME {self.frame_index:04d} / {self.total_frames:04d}   |   {self.video_fps:.1f} FPS"
            r_img = self.font_tiny.render(right_info, True, CYAN_MID)
            surf.blit(r_img, (outer.right - r_img.get_width() - 14, foot_y + 2))

    def _draw_video_panel(self, surf: pygame.Surface, rect: pygame.Rect):
        pygame.draw.rect(surf, BG_CRT, rect)
        pygame.draw.rect(surf, CYAN_MAIN, rect, 2)
        self._draw_corner_brackets(surf, rect, CYAN_CORE, size=12)

        inner = rect.inflate(-12, -12)
        if self.current_frame is not None:
            fw, fh = self.current_frame.get_size()
            if self.fill_mode:
                scaled = pygame.transform.smoothscale(self.current_frame, (inner.w, inner.h))
                surf.blit(scaled, inner.topleft)
            else:
                scale = min(inner.w / max(1, fw), inner.h / max(1, fh))
                tw, th = max(1, int(fw * scale)), max(1, int(fh * scale))
                scaled = pygame.transform.smoothscale(self.current_frame, (tw, th))
                tx = inner.x + (inner.w - tw) // 2
                ty = inner.y + (inner.h - th) // 2
                surf.blit(scaled, (tx, ty))

            rec_col = WARN_AMBER if self.paused else OK_MINT
            pygame.draw.circle(surf, rec_col, (inner.x + 14, inner.y + 14), 5)
            lbl = "PAUSED" if self.paused else "NGFW-EDGE-01 // LIVE"
            surf.blit(self.font_tiny.render(lbl, True, CYAN_CORE), (inner.x + 26, inner.y + 8))
        else:
            msg1 = self.font_hdr.render("NO VIDEO SIGNAL // FIRE_STAT", True, ALERT_RED)
            msg2 = self.font_small.render(self.error_msg or "Waiting for video stream...", True, CYAN_MAIN)
            msg3 = self.font_tiny.render(
                "Supported formats: .mp4, .mov, .avi, .mkv, .webm  (press R to retry)", True, CYAN_MID
            )
            surf.blit(msg1, msg1.get_rect(center=(inner.centerx, inner.centery - 24)))
            surf.blit(msg2, msg2.get_rect(center=(inner.centerx, inner.centery + 8)))
            surf.blit(msg3, msg3.get_rect(center=(inner.centerx, inner.centery + 34)))

    def _draw_firewall_sidebar(self, surf: pygame.Surface, rect: pygame.Rect):
        pygame.draw.rect(surf, CARD_BG, rect)
        pygame.draw.rect(surf, CYAN_MAIN, rect, 2)

        bar = pygame.Rect(rect.x, rect.y, rect.w, 26)
        pygame.draw.rect(surf, CYAN_BRIGHT, bar)
        surf.blit(self.font_small.render("FIREWALL TELEMETRY", True, BG_CRT), (bar.x + 10, bar.y + 5))

        t = self.elapsed
        ingress_gbps = 18.4 + 3.2 * math.sin(t * 1.3) + 1.1 * math.sin(t * 4.1)
        blocked_pps = 1420 + int(380 * math.sin(t * 2.1 + 0.7) + 140 * math.sin(t * 5.7))
        sessions_k = 12.6 + 1.4 * math.sin(t * 0.7)
        dpi_load = 48.0 + 9.0 * math.sin(t * 1.5 + 1.2)
        threat_score = max(8.0, 24.0 + 14.0 * math.sin(t * 0.9 + 2.0))

        metrics = [
            ("INGRESS THROUGHPUT", f"{ingress_gbps:04.1f} Gbps",  ingress_gbps / 30.0,  CYAN_BRIGHT),
            ("PACKETS DROPPED",    f"{blocked_pps:,} /S",          blocked_pps / 2500.0, ALERT_RED),
            ("ACTIVE SESSIONS",    f"{sessions_k:04.1f} K",        sessions_k / 20.0,    OK_MINT),
            ("DPI ENGINE LOAD",    f"{dpi_load:04.1f} %",          dpi_load / 100.0,     CYAN_BRIGHT),
            ("THREAT PRESSURE",    f"{threat_score:04.1f} %",      threat_score / 100.0, WARN_AMBER if threat_score > 30 else OK_MINT),
        ]

        y = bar.bottom + 16
        for label, value, ratio, col in metrics:
            surf.blit(self.font_tiny.render(label, True, CYAN_MID), (rect.x + 14, y))
            surf.blit(self.font_val.render(value, True, CYAN_CORE), (rect.x + 14, y + 14))

            seg_y = y + 42
            segs = 18
            bar_w = rect.w - 28
            seg_w = (bar_w - (segs - 1) * 3) // segs
            lit = int(max(0.0, min(1.0, ratio)) * segs)
            for s in range(segs):
                sx = rect.x + 14 + s * (seg_w + 3)
                pygame.draw.rect(surf, col if s < lit else CYAN_DARK, (sx, seg_y, seg_w, 10))
            y += 72

        pill = pygame.Rect(rect.x + 14, rect.bottom - 42, rect.w - 28, 28)
        pygame.draw.rect(surf, OK_BG if threat_score <= 34 else ALERT_BG, pill)
        pygame.draw.rect(surf, OK_MINT if threat_score <= 34 else ALERT_RED, pill, 1)
        status_txt = "PERIMETER SHIELD: ARMED" if threat_score <= 34 else "MITIGATION: ACTIVE DROP"
        st = self.font_small.render(status_txt, True, OK_MINT if threat_score <= 34 else ALERT_RED)
        surf.blit(st, st.get_rect(center=pill.center))

    @staticmethod
    def _draw_corner_brackets(surf: pygame.Surface, rect: pygame.Rect, color, size: int = 12):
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
    return FireStatScreen(width, height, sound)


# ---------------------------------------------------------------------------
# Standalone Execution Support
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    pygame.mixer.pre_init(22050, -16, 1, 512)
    pygame.init()
    pygame.display.set_caption("CYBER CLI // FIRE_STAT (STANDALONE)")
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    buf = pygame.Surface((WIDTH, HEIGHT))
    clock = pygame.time.Clock()
    snd = RetroSoundBank()
    crt = CrispCRTProcessor(WIDTH, HEIGHT)
    view = FireStatScreen(WIDTH, HEIGHT, snd)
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
    view.on_exit()
    snd.stop_all()
    pygame.quit()
    sys.exit()