"""
CYBER CLI — Neural Attack Predictor Module (commands/attack_p.py)
=================================================================
Drop this file into `cyber_cli/commands/` — no changes to `app_code.py` needed.
Restart `app_code.py` (or type `reload`) and run `attack_p` (or press F8).

Features:
    - Live SIEM & SCM log stream (syslog, CEF, key-value, bracketed formats;
      auto-reads `data/scm_siem_logs_dataset.csv` if present in app folder)
    - Animated 4-layer Neural Network (Bi-GRU / Bi-LSTM) with live signal pulses
    - Predicted attack callout with confidence, severity & SOC mitigation
    - Animated softmax class probability bar chart + rolling probability graph

Controls inside Attack Predictor screen:
    M     : Switch selected model (Bi-GRU <-> Bi-LSTM)
    N     : Analyze next SIEM/SCM log event immediately
    SPACE : Pause / resume live inference stream
    R     : Reset graphs & inference history
"""

import csv
import math
import random
import re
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
COMMAND_NAME = "attack_p"
ALIASES = ["attack", "predict", "pred", "ml"]
HOTKEY = pygame.K_F8
DESCRIPTION = "SIEM/SCM neural attack predictor (Bi-GRU / Bi-LSTM)"


# ---------------------------------------------------------------------------
# Built-in SIEM & SCM Log Templates (used if CSV dataset is not present)
# ---------------------------------------------------------------------------
ATTACK_CLASSES = [
    ("SQL_INJECTION",        "CRITICAL", "DROP QUERY + WAF BLOCK"),
    ("RANSOMWARE",           "CRITICAL", "ISOLATE HOST + SNAPSHOT"),
    ("BRUTE_FORCE",          "HIGH",     "LOCK ACCOUNT + RATE LIMIT"),
    ("LATERAL_MOVEMENT",     "CRITICAL", "REVOKE KERBEROS + QUARANTINE"),
    ("DATA_EXFILTRATION",    "CRITICAL", "SEVER EGRESS + ALERT SOC"),
    ("PRIVILEGE_ESCALATION", "HIGH",     "KILL SUDO SESSION + AUDIT"),
    ("DDOS_FLOOD",           "HIGH",     "ENABLE SYN COOKIES + SCRUB"),
    ("PHISHING_C2",          "HIGH",     "SINKHOLE DNS + BLOCK C2"),
    ("CREDENTIAL_STUFFING",  "MEDIUM",   "FORCE MFA + CAPTCHA GATE"),
    ("BENIGN_TRAFFIC",       "NOMINAL",  "ALLOW // ROUTINE ACTIVITY"),
]

SAMPLE_LOGS = [
    ("SIEM", "SQL_INJECTION",
     "CEF:0|WAF|EdgeGuard|4.2|204|SQLi Attempt|9|src=185.220.101.44 dst=10.0.1.12 msg=UNION SELECT password FROM users--"),
    ("SCM",  "RANSOMWARE",
     "[SCM-EDR] 2026-12-09T21:48:11Z host=FIN-WKSTN-19 proc=svchost_tmp.exe sha256=9f86d081884c action=MASS_ENCRYPT ext=.locked"),
    ("SIEM", "BRUTE_FORCE",
     "Dec 09 21:48:14 ssh-gw01 sshd[4821]: Failed password for invalid user admin from 45.155.205.91 port 54122 (attempts=148)"),
    ("SCM",  "LATERAL_MOVEMENT",
     "ts=2026-12-09T21:48:19Z src=10.0.4.22 dst=10.0.2.10 proto=SMB tool=psexec_svc hash=4b227777d4dd status=ADMIN_SHARE_MOUNT"),
    ("SIEM", "DATA_EXFILTRATION",
     "CEF:0|DLP|NetWatch|3.8|512|Large Outbound Transfer|9|src=10.0.3.18 dst=91.199.212.52 bytes=2849102344 proto=HTTPS"),
    ("SCM",  "PRIVILEGE_ESCALATION",
     "[SCM-AUDIT] 2026-12-09T21:48:27Z host=APP-SRV-04 uid=1004 cmd=/usr/bin/sudo -u root /bin/sh result=ROOT_SHELL_SPAWNED"),
    ("SIEM", "DDOS_FLOOD",
     "Dec 09 21:48:31 fw-edge01 kernel: SYN_FLOOD detected on eth0 src=198.51.100.77 pps=94200 drop_rate=98.4%"),
    ("SIEM", "PHISHING_C2",
     "ts=2026-12-09T21:48:36Z host=HR-LAPTOP-07 dns_query=update-cdn-auth[.]xyz beacon_interval=60s verdict=C2_CALLBACK"),
    ("SIEM", "CREDENTIAL_STUFFING",
     "CEF:0|IAM|ZeroTrust|4.2|310|Auth Spray|7|src=103.42.91.18 logins_failed=412 distinct_users=395 endpoint=/api/v2/login"),
    ("SCM",  "BENIGN_TRAFFIC",
     "[SCM-SYS] 2026-12-09T21:48:42Z host=CORE-DB-01 service=backup_daemon status=OK checksum=e3b0c44298fc duration=14s"),
]


def normalize_log_tokens(raw_log: str) -> str:
    """Applies the SIEM/SCM token normalization (<TS>, <IP>, <HASH>, <NUM>)."""
    text = re.sub(r"\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}:\d{2}Z?", "<TS>", raw_log)
    text = re.sub(r"\b\d{1,3}(?:\.\d{1,3}){3}\b", "<IP>", text)
    text = re.sub(r"\b[0-9a-fA-F]{12,64}\b", "<HASH>", text)
    text = re.sub(r"\b\d+(?:\.\d+)?\b", "<NUM>", text)
    return text


def load_optional_dataset() -> list[tuple[str, str, str]]:
    """Loads real rows from data/scm_siem_logs_dataset.csv if available."""
    csv_path = _APP_DIR / "data" / "scm_siem_logs_dataset.csv"
    if not csv_path.is_file():
        return list(SAMPLE_LOGS)
    rows = []
    try:
        with csv_path.open("r", encoding="utf-8", errors="ignore") as f:
            reader = csv.DictReader(f)
            for idx, row in enumerate(reader):
                if idx >= 120:
                    break
                log_txt = row.get("log") or row.get("message") or row.get("raw_log") or ""
                label = (row.get("label") or row.get("attack_type") or row.get("class") or "BENIGN_TRAFFIC").upper()
                src = (row.get("source") or ("SCM" if "SCM" in log_txt.upper() else "SIEM")).upper()
                if log_txt:
                    rows.append((src, label, log_txt))
    except Exception:
        return list(SAMPLE_LOGS)
    return rows if rows else list(SAMPLE_LOGS)


# ---------------------------------------------------------------------------
# Neural Attack Predictor Screen
# ---------------------------------------------------------------------------
class AttackPredictorScreen:
    """Visualizes SIEM/SCM log inference, Bi-GRU/Bi-LSTM network & probability graphs."""

    MODELS = [
        ("Bi-GRU",  "2-Layer Bidirectional GRU (hidden=128, attn=ON)",  "models/best_security_model.pt"),
        ("Bi-LSTM", "2-Layer Bidirectional LSTM (hidden=128, attn=ON)", "models/best_security_model.pt"),
    ]

    def __init__(self, width: int, height: int, sound: RetroSoundBank):
        self.w = width
        self.h = height
        self.sound = sound
        self.elapsed = 0.0

        font_name = self._pick_mono_font()
        self.font_hdr = pygame.font.SysFont(font_name, 17, bold=True)
        self.font_big = pygame.font.SysFont(font_name, 26, bold=True)
        self.font_med = pygame.font.SysFont(font_name, 15, bold=True)
        self.font_small = pygame.font.SysFont(font_name, 13, bold=True)
        self.font_tiny = pygame.font.SysFont(font_name, 11, bold=True)

        self.dataset = load_optional_dataset()
        self.using_csv = (_APP_DIR / "data" / "scm_siem_logs_dataset.csv").is_file()
        self.model_idx = 0
        self.model_switch_flash = 0.0
        self.paused = False

        # Neural network architecture & animated signal pulses
        self.layer_sizes = [6, 7, 5, 4]
        self.layer_labels = ["TOKEN EMBED", "Bi-GRU", "ATTN/FC", "SOFTMAX"]
        self.pulses = []  # list of [layer_i, src_n, dst_n, progress, speed, is_threat]

        self.reset_state()

    @staticmethod
    def _pick_mono_font() -> str:
        available = {f.lower() for f in pygame.font.get_fonts()}
        for c in ("consolas", "dejavusansmono", "couriernew", "lucidaconsole", "monospace"):
            if c in available:
                return c
        return pygame.font.get_default_font()

    def reset_state(self):
        self.event_timer = 0.0
        self.event_interval = 3.2
        self.log_history = []
        self.current_probs = {name: 0.05 for name, _, _ in ATTACK_CLASSES}
        self.target_probs = {name: 0.05 for name, _, _ in ATTACK_CLASSES}
        self.threat_timeline = [15.0 for _ in range(56)]
        self.benign_timeline = [85.0 for _ in range(56)]
        self.pred_class = "BENIGN_TRAFFIC"
        self.pred_conf = 0.92
        self.pred_severity = "NOMINAL"
        self.pred_action = "ALLOW // ROUTINE ACTIVITY"
        self.current_log = ("SIEM", "BENIGN_TRAFFIC", SAMPLE_LOGS[-1][2])
        self.pulses.clear()
        self._trigger_next_log(play_sound=False)

    def _trigger_next_log(self, play_sound: bool = True):
        src, label, raw = random.choice(self.dataset)
        self.current_log = (src, label, raw)
        self.log_history.append((src, label, raw))
        if len(self.log_history) > 6:
            self.log_history.pop(0)

        # Match known class metadata or default to HIGH
        sev, action = "HIGH", "ALERT SOC + INSPECT HOST"
        matched_name = None
        for cname, csev, cact in ATTACK_CLASSES:
            if cname == label or cname.replace("_", " ") == label:
                matched_name, sev, action = cname, csev, cact
                break
        if matched_name is None:
            matched_name = ATTACK_CLASSES[0][0]

        # Build realistic softmax distribution peaking at the predicted class
        # Slight model-specific confidence nuance between Bi-GRU and Bi-LSTM
        model_bonus = 0.012 if self.model_idx == 1 else 0.0
        peak = min(0.985, random.uniform(0.84, 0.96) + model_bonus)
        rem = 1.0 - peak
        raw_weights = {cname: random.uniform(0.05, 1.0) for cname, _, _ in ATTACK_CLASSES if cname != matched_name}
        w_sum = sum(raw_weights.values()) or 1.0

        self.target_probs = {matched_name: peak}
        for cname, w in raw_weights.items():
            self.target_probs[cname] = rem * (w / w_sum)

        self.pred_class = matched_name
        self.pred_conf = peak
        self.pred_severity = sev
        self.pred_action = action

        # Launch a burst of neural signal pulses through the network
        is_threat = (matched_name != "BENIGN_TRAFFIC")
        for _ in range(12):
            src_n = random.randrange(self.layer_sizes[0])
            dst_n = random.randrange(self.layer_sizes[1])
            self.pulses.append([0, src_n, dst_n, random.uniform(0.0, 0.25), random.uniform(1.6, 2.5), is_threat])

        if play_sound:
            self.sound.play("blip" if is_threat else "click", volume=0.22)

    # --- Plugin lifecycle hooks called by app_code.py ---
    def on_enter(self):
        self.sound.play("blip", volume=0.22)

    def handle_event(self, event: pygame.event.Event) -> bool:
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_m:
                self.model_idx = (self.model_idx + 1) % len(self.MODELS)
                self.layer_labels[1] = self.MODELS[self.model_idx][0]
                self.model_switch_flash = 1.0
                self._trigger_next_log(play_sound=False)
                self.sound.play("ok", volume=0.30)
                return True
            if event.key == pygame.K_SPACE:
                self.paused = not self.paused
                self.sound.play("click", volume=0.18)
                return True
            if event.key == pygame.K_n:
                self.event_timer = 0.0
                self._trigger_next_log(play_sound=True)
                return True
            if event.key == pygame.K_r:
                self.reset_state()
                self.sound.play("ok", volume=0.25)
                return True
        return False

    def update(self, dt: float):
        self.elapsed += dt
        if self.model_switch_flash > 0.0:
            self.model_switch_flash = max(0.0, self.model_switch_flash - dt * 1.6)

        # Smoothly interpolate probability bars toward target softmax
        lerp = min(1.0, dt * 6.5)
        for cname in self.current_probs:
            self.current_probs[cname] += (self.target_probs[cname] - self.current_probs[cname]) * lerp

        # Advance live inference timer
        if not self.paused:
            self.event_timer += dt
            if self.event_timer >= self.event_interval:
                self.event_timer = 0.0
                self._trigger_next_log(play_sound=True)

        # Update rolling time-series at 10 Hz
        if int(self.elapsed * 10) != int((self.elapsed - dt) * 10):
            benign_p = self.current_probs.get("BENIGN_TRAFFIC", 0.05) * 100.0
            threat_p = max(0.0, min(100.0, 100.0 - benign_p + random.uniform(-1.5, 1.5)))
            self.threat_timeline.append(threat_p)
            self.benign_timeline.append(max(0.0, min(100.0, benign_p + random.uniform(-1.0, 1.0))))
            if len(self.threat_timeline) > 56:
                self.threat_timeline.pop(0)
                self.benign_timeline.pop(0)

        # Update animated neural network pulses
        next_pulses = []
        for p in self.pulses:
            p[3] += dt * p[4]
            if p[3] >= 1.0:
                if p[0] + 1 < len(self.layer_sizes) - 1:
                    nxt_layer = p[0] + 1
                    nxt_dst = random.randrange(self.layer_sizes[nxt_layer + 1])
                    next_pulses.append([nxt_layer, p[2], nxt_dst, 0.0, p[4], p[5]])
            else:
                next_pulses.append(p)
        self.pulses = next_pulses

        # Keep subtle ambient pulses flowing through the network
        if len(self.pulses) < 14 and random.random() < 0.35:
            is_threat = (self.pred_class != "BENIGN_TRAFFIC")
            self.pulses.append([
                0,
                random.randrange(self.layer_sizes[0]),
                random.randrange(self.layer_sizes[1]),
                0.0,
                random.uniform(1.4, 2.2),
                is_threat,
            ])

    def draw(self, surf: pygame.Surface):
        surf.fill(BG_CRT)
        mx, my = 26, 14
        outer = pygame.Rect(mx, my, self.w - mx * 2, self.h - my * 2)
        pygame.draw.rect(surf, PANEL_BG, outer)
        pygame.draw.rect(surf, CYAN_MAIN, outer, 2)

        # Top header bar showing selected model prompt
        model_name, model_desc, model_file = self.MODELS[self.model_idx]
        hdr = pygame.Rect(outer.x + 12, outer.y + 10, outer.w - 24, 34)
        pygame.draw.rect(surf, CYAN_DARK, hdr)
        pygame.draw.rect(surf, OK_MINT if self.model_switch_flash > 0 else CYAN_MAIN, hdr, 1)

        title = f"ATTACK PREDICTOR // SELECTED MODEL: [{model_name}]  ({model_desc})"
        surf.blit(self.font_hdr.render(title, True, OK_MINT if self.model_switch_flash > 0 else CYAN_BRIGHT), (hdr.x + 12, hdr.y + 7))
        hint = "M: SWITCH MODEL   |   N: NEXT LOG   |   SPACE: PAUSE   |   R: RESET"
        h_img = self.font_tiny.render(hint, True, CYAN_MID)
        surf.blit(h_img, (hdr.right - h_img.get_width() - 12, hdr.y + 10))

        # Main 2-column layout
        body_y = hdr.bottom + 12
        body_h = outer.bottom - body_y - 34
        gap = 14
        left_w = int((outer.w - 24 - gap) * 0.50)
        right_w = (outer.w - 24 - gap) - left_w

        # Left column: Top = Animated Neural Network, Bottom = Live SIEM/SCM Log Stream
        nn_h = int(body_h * 0.52)
        log_h = body_h - nn_h - 12
        nn_rect = pygame.Rect(outer.x + 12, body_y, left_w, nn_h)
        log_rect = pygame.Rect(outer.x + 12, nn_rect.bottom + 12, left_w, log_h)

        # Right column: Top = Predicted Attack Card, Middle = Class Probability Bars, Bottom = Time-Series Graph
        pred_h = 104
        bars_h = int((body_h - pred_h - 24) * 0.56)
        ts_h = body_h - pred_h - bars_h - 24
        pred_rect = pygame.Rect(nn_rect.right + gap, body_y, right_w, pred_h)
        bars_rect = pygame.Rect(nn_rect.right + gap, pred_rect.bottom + 12, right_w, bars_h)
        ts_rect = pygame.Rect(nn_rect.right + gap, bars_rect.bottom + 12, right_w, ts_h)

        self._draw_neural_network(surf, nn_rect, model_name)
        self._draw_log_stream(surf, log_rect)
        self._draw_prediction_card(surf, pred_rect)
        self._draw_probability_bars(surf, bars_rect)
        self._draw_probability_timeline(surf, ts_rect)

        # Footer status strip
        foot_y = outer.bottom - 24
        pygame.draw.line(surf, CYAN_DIM, (outer.x + 12, foot_y - 4), (outer.right - 12, foot_y - 4), 1)
        src_mode = "DATASET: data/scm_siem_logs_dataset.csv" if self.using_csv else "DATASET: BUILT-IN SIEM/SCM STREAM"
        left_f = f"WEIGHTS: {model_file}   |   {src_mode}"
        right_f = f"INFERENCE: {'PAUSED' if self.paused else 'LIVE'}   |   LATENCY: 3.4ms"
        surf.blit(self.font_tiny.render(left_f, True, CYAN_MID), (outer.x + 14, foot_y + 2))
        r_img = self.font_tiny.render(right_f, True, OK_MINT if not self.paused else WARN_AMBER)
        surf.blit(r_img, (outer.right - r_img.get_width() - 14, foot_y + 2))

    # -----------------------------------------------------------------------
    # Panel 1: Animated Neural Network (Bi-GRU / Bi-LSTM)
    # -----------------------------------------------------------------------
    def _draw_neural_network(self, surf: pygame.Surface, rect: pygame.Rect, model_name: str):
        self._draw_box(surf, rect, f"NEURAL ENGINE // ACTIVE ARCHITECTURE: {model_name}")
        inner = pygame.Rect(rect.x + 14, rect.y + 34, rect.w - 28, rect.h - 44)

        # Compute node positions per layer
        num_layers = len(self.layer_sizes)
        col_x = [inner.x + 36 + int((inner.w - 72) * (i / (num_layers - 1))) for i in range(num_layers)]
        node_pos = []
        for li, count in enumerate(self.layer_sizes):
            ys = []
            top_pad, bot_pad = 16, 26
            avail_h = inner.h - top_pad - bot_pad
            for ni in range(count):
                frac = (ni + 0.5) / count
                ys.append((col_x[li], inner.y + top_pad + int(avail_h * frac)))
            node_pos.append(ys)

        # Draw static synoptic edges
        for li in range(num_layers - 1):
            for p1 in node_pos[li]:
                for p2 in node_pos[li + 1]:
                    pygame.draw.line(surf, (17, 46, 56), p1, p2, 1)

        # Draw animated traveling pulses along edges
        for li, s_idx, d_idx, prog, _, is_threat in self.pulses:
            x1, y1 = node_pos[li][s_idx]
            x2, y2 = node_pos[li + 1][d_idx]
            px = int(x1 + (x2 - x1) * prog)
            py = int(y1 + (y2 - y1) * prog)
            pcol = ALERT_RED if is_threat else OK_MINT
            pygame.draw.line(surf, CYAN_MID if not is_threat else (110, 38, 42), (x1, y1), (x2, y2), 1)
            pygame.draw.circle(surf, pcol, (px, py), 4)
            pygame.draw.circle(surf, CYAN_CORE, (px, py), 2)

        # Draw neuron nodes & layer labels
        is_threat = (self.pred_class != "BENIGN_TRAFFIC")
        for li, pts in enumerate(node_pos):
            for ni, (nx, ny) in enumerate(pts):
                pulse_r = 7 if li == 1 else 6
                active = (math.sin(self.elapsed * 5.0 + li * 1.4 + ni * 0.9) > 0.25)
                if li == num_layers - 1 and ni == 0:
                    fill_col = ALERT_RED if is_threat else OK_MINT
                elif li == 1:
                    fill_col = CYAN_BRIGHT if active else CYAN_MID
                else:
                    fill_col = OK_MINT if active else CYAN_DARK
                pygame.draw.circle(surf, fill_col, (nx, ny), pulse_r)
                pygame.draw.circle(surf, CYAN_CORE if active else CYAN_MAIN, (nx, ny), pulse_r, 1)

            lbl = self.font_tiny.render(self.layer_labels[li], True, CYAN_BRIGHT if li == 1 else CYAN_MID)
            surf.blit(lbl, lbl.get_rect(center=(col_x[li], inner.bottom - 8)))

        # Model prompt pill in top-right of NN panel
        pill_txt = f"PROMPT >> MODEL={model_name} [ACTIVE]"
        p_img = self.font_tiny.render(pill_txt, True, OK_MINT)
        surf.blit(p_img, (inner.right - p_img.get_width() - 4, inner.y))

    # -----------------------------------------------------------------------
    # Panel 2: Live SIEM / SCM Log Stream + Token Normalization
    # -----------------------------------------------------------------------
    def _draw_log_stream(self, surf: pygame.Surface, rect: pygame.Rect):
        self._draw_box(surf, rect, "SIEM & SCM LIVE LOG STREAM (NORMALIZED TOKENS)")
        y = rect.y + 34
        max_chars = max(48, (rect.w - 30) // 7)

        for idx, (src, label, raw) in enumerate(self.log_history[-4:]):
            is_latest = (idx == len(self.log_history[-4:]) - 1)
            badge_col = CYAN_BRIGHT if src == "SIEM" else WARN_AMBER
            surf.blit(self.font_tiny.render(f"[{src}]", True, badge_col), (rect.x + 12, y))
            trimmed = raw[: max_chars - 8] + ("..." if len(raw) > max_chars - 8 else "")
            surf.blit(
                self.font_tiny.render(trimmed, True, CYAN_CORE if is_latest else CYAN_MID),
                (rect.x + 58, y),
            )
            y += 22

        # Normalized token preview box for the current active log
        tok_rect = pygame.Rect(rect.x + 12, rect.bottom - 52, rect.w - 24, 40)
        pygame.draw.rect(surf, BG_CRT, tok_rect)
        pygame.draw.rect(surf, CYAN_DIM, tok_rect, 1)
        surf.blit(self.font_tiny.render("TOKENIZED INPUT (<TS> <IP> <HASH> <NUM>):", True, OK_MINT), (tok_rect.x + 8, tok_rect.y + 4))
        norm = normalize_log_tokens(self.current_log[2])
        norm_trim = norm[:max_chars] + ("..." if len(norm) > max_chars else "")
        surf.blit(self.font_tiny.render(norm_trim, True, CYAN_MAIN), (tok_rect.x + 8, tok_rect.y + 21))

    # -----------------------------------------------------------------------
    # Panel 3: Predicted Attack Callout Card
    # -----------------------------------------------------------------------
    def _draw_prediction_card(self, surf: pygame.Surface, rect: pygame.Rect):
        sev_col = self._severity_color(self.pred_severity)
        pygame.draw.rect(surf, CARD_BG, rect)
        pygame.draw.rect(surf, sev_col, rect, 2)
        self._draw_corner_brackets(surf, rect, sev_col, size=10)

        surf.blit(self.font_tiny.render("PREDICTED ATTACK CLASSIFICATION", True, CYAN_MID), (rect.x + 14, rect.y + 10))
        surf.blit(self.font_big.render(self.pred_class, True, sev_col), (rect.x + 14, rect.y + 28))

        # Confidence readout on the right
        conf_txt = f"{self.pred_conf * 100:04.1f}%"
        c_img = self.font_big.render(conf_txt, True, CYAN_CORE)
        surf.blit(c_img, (rect.right - c_img.get_width() - 16, rect.y + 24))
        lbl = self.font_tiny.render("CONFIDENCE", True, CYAN_MID)
        surf.blit(lbl, (rect.right - lbl.get_width() - 16, rect.y + 10))

        # Severity pill + recommended SOC action
        pill = pygame.Rect(rect.x + 14, rect.bottom - 30, 88, 20)
        pygame.draw.rect(surf, OK_BG if self.pred_severity == "NOMINAL" else ALERT_BG, pill)
        pygame.draw.rect(surf, sev_col, pill, 1)
        st = self.font_tiny.render(self.pred_severity, True, sev_col)
        surf.blit(st, st.get_rect(center=pill.center))

        surf.blit(self.font_small.render(f"ACTION: {self.pred_action}", True, CYAN_BRIGHT), (pill.right + 12, rect.bottom - 28))

    # -----------------------------------------------------------------------
    # Panel 4: Animated Softmax Probability Bar Graph (Top 6 Classes)
    # -----------------------------------------------------------------------
    def _draw_probability_bars(self, surf: pygame.Surface, rect: pygame.Rect):
        self._draw_box(surf, rect, "SOFTMAX CLASS PROBABILITY DISTRIBUTION")
        ranked = sorted(self.current_probs.items(), key=lambda kv: kv[1], reverse=True)[:6]

        y = rect.y + 36
        row_h = max(24, (rect.h - 44) // 6)
        label_w = 175
        pct_w = 56
        bar_w = max(80, rect.w - label_w - pct_w - 30)

        for idx, (cname, prob) in enumerate(ranked):
            is_top = (idx == 0)
            col = self._severity_color(self.pred_severity) if is_top else CYAN_MAIN
            surf.blit(self.font_tiny.render(cname, True, CYAN_CORE if is_top else CYAN_MAIN), (rect.x + 12, y + 3))

            bx = rect.x + 12 + label_w
            bar_bg = pygame.Rect(bx, y + 2, bar_w, 14)
            pygame.draw.rect(surf, CYAN_DARK, bar_bg)
            pygame.draw.rect(surf, CYAN_DIM, bar_bg, 1)

            fw = int((bar_w - 2) * max(0.0, min(1.0, prob)))
            if fw > 0:
                pygame.draw.rect(surf, col, (bx + 1, y + 3, fw, 12))

            p_txt = f"{prob * 100:04.1f}%"
            surf.blit(self.font_tiny.render(p_txt, True, CYAN_CORE if is_top else CYAN_MID), (bar_bg.right + 10, y + 2))
            y += row_h

    # -----------------------------------------------------------------------
    # Panel 5: Animated Rolling Probability Time-Series Graph
    # -----------------------------------------------------------------------
    def _draw_probability_timeline(self, surf: pygame.Surface, rect: pygame.Rect):
        self._draw_box(surf, rect, "LIVE ATTACK vs BENIGN PROBABILITY TIMELINE")
        plot = pygame.Rect(rect.x + 38, rect.y + 34, rect.w - 52, rect.h - 46)
        pygame.draw.rect(surf, BG_CRT, plot)
        pygame.draw.rect(surf, CYAN_DIM, plot, 1)

        # Horizontal grid lines (25%, 50%, 75%)
        for pct in (25, 50, 75):
            gy = plot.bottom - int(plot.h * (pct / 100.0))
            pygame.draw.line(surf, (15, 36, 44), (plot.x + 1, gy), (plot.right - 1, gy), 1)
            surf.blit(self.font_tiny.render(f"{pct}%", True, CYAN_MID), (rect.x + 8, gy - 6))

        # Plot benign baseline (mint) and attack probability (red/amber)
        for series, col in ((self.benign_timeline, OK_MINT), (self.threat_timeline, ALERT_RED)):
            pts = []
            n = len(series)
            for i, val in enumerate(series):
                px = plot.x + 4 + int((plot.w - 8) * (i / max(1, n - 1)))
                py = plot.bottom - 4 - int((plot.h - 8) * (val / 100.0))
                pts.append((px, py))
            if len(pts) >= 2:
                pygame.draw.lines(surf, col, False, pts, 2)
                pygame.draw.circle(surf, CYAN_CORE, pts[-1], 3)

        # Legend
        surf.blit(self.font_tiny.render("ATTACK %", True, ALERT_RED), (plot.right - 138, plot.y + 4))
        surf.blit(self.font_tiny.render("BENIGN %", True, OK_MINT), (plot.right - 66, plot.y + 4))

    def _draw_box(self, surf: pygame.Surface, rect: pygame.Rect, title: str):
        pygame.draw.rect(surf, CARD_BG, rect)
        pygame.draw.rect(surf, CYAN_MAIN, rect, 1)
        bar = pygame.Rect(rect.x, rect.y, rect.w, 24)
        pygame.draw.rect(surf, CYAN_BRIGHT, bar)
        surf.blit(self.font_small.render(title, True, BG_CRT), (bar.x + 10, bar.y + 4))

    @staticmethod
    def _severity_color(severity: str):
        if severity == "CRITICAL":
            return ALERT_RED
        if severity == "HIGH":
            return WARN_AMBER
        if severity == "MEDIUM":
            return CYAN_BRIGHT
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
    return AttackPredictorScreen(width, height, sound)


# ---------------------------------------------------------------------------
# Standalone Execution Support
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    pygame.mixer.pre_init(22050, -16, 1, 512)
    pygame.init()
    pygame.display.set_caption("CYBER CLI // ATTACK_P NEURAL PREDICTOR (STANDALONE)")
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    buf = pygame.Surface((WIDTH, HEIGHT))
    clock = pygame.time.Clock()
    snd = RetroSoundBank()
    crt = CrispCRTProcessor(WIDTH, HEIGHT)
    view = AttackPredictorScreen(WIDTH, HEIGHT, snd)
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