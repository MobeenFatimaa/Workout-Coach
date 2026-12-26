import cv2
import numpy as np
from collections import deque


# BGR colors
CYAN = (255, 220, 40)
MAGENTA = (210, 90, 255)
ORANGE = (0, 175, 255)
GREEN = (90, 255, 130)
WHITE = (248, 250, 252)
MUTED = (175, 185, 205)
PANEL_BG = (14, 16, 22)
PANEL_BORDER = (85, 95, 120)

BODY_CONNECTIONS = [
    ([(11, 13), (13, 15), (12, 14), (14, 16)], CYAN),
    ([(11, 12), (11, 23), (12, 24), (23, 24)], MAGENTA),
    ([(23, 25), (25, 27), (24, 26), (26, 28)], ORANGE),
]


class VideoVisualizer:
    def __init__(self, wave_len=90):
        self.wave_history = deque(maxlen=wave_len)

    def _panel(self, frame, pt1, pt2, alpha=0.76, border=PANEL_BORDER, radius=12):
        x1, y1 = int(pt1[0]), int(pt1[1])
        x2, y2 = int(pt2[0]), int(pt2[1])
        if x2 <= x1 or y2 <= y1:
            return

        overlay = frame.copy()
        cv2.rectangle(overlay, (x1, y1), (x2, y2), PANEL_BG, -1)
        cv2.addWeighted(overlay, alpha, frame, 1.0 - alpha, 0.0, frame)

        # Subtle top accent line for glassmorphism feel
        cv2.line(frame, (x1, y1), (x2, y1), (130, 145, 175), 2, cv2.LINE_AA)
        if border is not None:
            cv2.rectangle(frame, (x1, y1), (x2, y2), border, 1, cv2.LINE_AA)

    def draw_neon_skeleton(self, frame, landmarks, is_rep_bottom=False):
        h, w = frame.shape[:2]
        scale = max(0.7, min(w, h) / 720.0)
        pts = [(int(lm.x * w), int(lm.y * h), lm.visibility) for lm in landmarks]

        glow = frame.copy()
        glow_thick = max(8, int(14 * scale))
        core_thick = max(3, int(5 * scale))

        for edges, base_color in BODY_CONNECTIONS:
            col = GREEN if is_rep_bottom else base_color
            for i, j in edges:
                if pts[i][2] > 0.45 and pts[j][2] > 0.45:
                    cv2.line(glow, pts[i][:2], pts[j][:2], col, glow_thick, cv2.LINE_AA)
        cv2.addWeighted(glow, 0.28, frame, 0.72, 0.0, frame)

        for edges, base_color in BODY_CONNECTIONS:
            col = GREEN if is_rep_bottom else base_color
            for i, j in edges:
                if pts[i][2] > 0.45 and pts[j][2] > 0.45:
                    cv2.line(frame, pts[i][:2], pts[j][:2], col, core_thick, cv2.LINE_AA)

        r_outer = max(6, int(10 * scale))
        r_inner = max(3, int(5 * scale))
        for idx in [11, 12, 13, 14, 15, 16, 23, 24, 25, 26, 27, 28]:
            if pts[idx][2] > 0.45:
                p = pts[idx][:2]
                cv2.circle(frame, p, r_outer, GREEN if is_rep_bottom else CYAN, 2, cv2.LINE_AA)
                cv2.circle(frame, p, r_inner, WHITE, -1, cv2.LINE_AA)

    def draw_hud(self, frame, state, confidence):
        h, w = frame.shape[:2]
        is_vertical = h > w
        s = max(0.75, min(w, h) / 640.0)
        pad = int(18 * s)

        exercise = state["exercise"]
        count = state["count"]
        total_reps = state["total_reps"]
        stage = state["stage"]
        progress = int(max(0, min(100, state["progress"])))
        angle = float(state["angle"])
        feedback = state["feedback"]
        unit = state["unit"]
        is_bottom = state["is_rep_bottom"]

        self.wave_history.append(angle)

        # 1. Top-Left: Exercise Pill
        ex_w = int((0.54 if is_vertical else 0.34) * w)
        ex_h = int(96 * s)
        self._panel(frame, (pad, pad), (pad + ex_w, pad + ex_h))

        cv2.putText(
            frame, "EXERCISE", (pad + int(14 * s), pad + int(24 * s)),
            cv2.FONT_HERSHEY_SIMPLEX, 0.52 * s, MUTED, max(1, int(1.2 * s)), cv2.LINE_AA
        )

        # Auto-fit exercise title so long names never clip
        ex_scale = 1.05 * s
        while ex_scale > 0.55 * s:
            tw = cv2.getTextSize(exercise, cv2.FONT_HERSHEY_SIMPLEX, ex_scale, 2)[0][0]
            if tw <= ex_w - int(28 * s):
                break
            ex_scale -= 0.08
        cv2.putText(
            frame, exercise, (pad + int(14 * s), pad + int(62 * s)),
            cv2.FONT_HERSHEY_SIMPLEX, ex_scale, WHITE, max(2, int(2.2 * s)), cv2.LINE_AA
        )

        # Confidence bar
        bx1 = pad + int(14 * s)
        bx2 = pad + ex_w - int(66 * s)
        by1 = pad + int(75 * s)
        by2 = pad + int(85 * s)
        cv2.rectangle(frame, (bx1, by1), (bx2, by2), (45, 50, 65), -1)
        fill_w = int((max(0.0, min(100.0, confidence)) / 100.0) * (bx2 - bx1))
        cv2.rectangle(frame, (bx1, by1), (bx1 + fill_w, by2), CYAN, -1)
        cv2.putText(
            frame, f"{int(confidence)}%", (bx2 + int(10 * s), by2),
            cv2.FONT_HERSHEY_SIMPLEX, 0.52 * s, WHITE, max(1, int(1.2 * s)), cv2.LINE_AA
        )

        # 2. Top-Right: Rep Counter Card
        rep_w = int((0.36 if is_vertical else 0.24) * w)
        rep_h = ex_h
        rx1 = w - pad - rep_w
        ry1 = pad
        rx2 = w - pad
        ry2 = pad + rep_h
        self._panel(frame, (rx1, ry1), (rx2, ry2))

        cv2.putText(
            frame, unit, (rx1 + int(14 * s), ry1 + int(24 * s)),
            cv2.FONT_HERSHEY_SIMPLEX, 0.52 * s, MUTED, max(1, int(1.2 * s)), cv2.LINE_AA
        )
        num_color = GREEN if is_bottom else CYAN
        cv2.putText(
            frame, str(count), (rx1 + int(14 * s), ry1 + int(80 * s)),
            cv2.FONT_HERSHEY_SIMPLEX, 1.55 * s, num_color, max(3, int(3.5 * s)), cv2.LINE_AA
        )
        meta_x = rx1 + int(rep_w * 0.46)
        cv2.putText(
            frame, stage, (meta_x, ry1 + int(52 * s)),
            cv2.FONT_HERSHEY_SIMPLEX, 0.62 * s, WHITE, max(1, int(1.6 * s)), cv2.LINE_AA
        )
        cv2.putText(
            frame, f"TOT {total_reps}", (meta_x, ry1 + int(80 * s)),
            cv2.FONT_HERSHEY_SIMPLEX, 0.55 * s, MUTED, max(1, int(1.3 * s)), cv2.LINE_AA
        )

        # 3. Compact Rep Depth Bar (just beneath the Rep Card)
        gb_y1 = ry2 + int(12 * s)
        gb_y2 = gb_y1 + int(24 * s)
        self._panel(frame, (rx1, gb_y1), (rx2, gb_y2), alpha=0.65, border=None)
        g_fill = int((progress / 100.0) * (rx2 - rx1 - 6))
        cv2.rectangle(
            frame, (rx1 + 3, gb_y1 + 3), (rx1 + 3 + g_fill, gb_y2 - 3),
            GREEN if progress >= 90 else ORANGE, -1
        )
        cv2.putText(
            frame, f"DEPTH {progress}%", (rx1 + int(10 * s), gb_y2 - int(6 * s)),
            cv2.FONT_HERSHEY_SIMPLEX, 0.48 * s, WHITE, max(1, int(1.2 * s)), cv2.LINE_AA
        )

        # 4. Bottom Area: Waveform + Feedback (kept clear of bottom player bars)
        bottom_margin = int((0.18 if is_vertical else 0.06) * h)
        wave_h = int(105 * s)
        wy2 = h - bottom_margin
        wy1 = wy2 - wave_h

        if is_vertical:
            # Feedback pill above waveform, waveform across bottom
            fb_h = int(46 * s)
            fy2 = wy1 - int(10 * s)
            fy1 = fy2 - fb_h
            self._panel(frame, (pad, fy1), (w - pad, fy2), border=GREEN if is_bottom else PANEL_BORDER)
            fs = 0.68 * s
            ftw = cv2.getTextSize(feedback, cv2.FONT_HERSHEY_SIMPLEX, fs, 2)[0][0]
            cv2.putText(
                frame, feedback, ((w - ftw) // 2, fy1 + int(31 * s)),
                cv2.FONT_HERSHEY_SIMPLEX, fs, GREEN if is_bottom else WHITE, max(2, int(1.8 * s)), cv2.LINE_AA
            )

            self._panel(frame, (pad, wy1), (w - pad, wy2))
            wx1, wx2 = pad + int(14 * s), w - pad - int(14 * s)
        else:
            wave_w = int(0.38 * w)
            self._panel(frame, (pad, wy1), (pad + wave_w, wy2))
            wx1, wx2 = pad + int(14 * s), pad + wave_w - int(14 * s)

            fb_x1 = pad + wave_w + int(16 * s)
            fb_x2 = w - pad
            self._panel(frame, (fb_x1, wy1 + int(28 * s)), (fb_x2, wy2), border=GREEN if is_bottom else PANEL_BORDER)
            fs = 0.78 * s
            ftw, fth = cv2.getTextSize(feedback, cv2.FONT_HERSHEY_SIMPLEX, fs, 2)[0]
            cv2.putText(
                frame, feedback, (fb_x1 + (fb_x2 - fb_x1 - ftw) // 2, wy1 + int(28 * s) + (wy2 - wy1 - int(28 * s) + fth) // 2),
                cv2.FONT_HERSHEY_SIMPLEX, fs, GREEN if is_bottom else WHITE, max(2, int(2 * s)), cv2.LINE_AA
            )

        cv2.putText(
            frame, f"JOINT ANGLE  {int(angle)} deg", (wx1, wy1 + int(24 * s)),
            cv2.FONT_HERSHEY_SIMPLEX, 0.52 * s, MUTED, max(1, int(1.3 * s)), cv2.LINE_AA
        )

        if len(self.wave_history) > 2 and wx2 > wx1 + 10:
            py1 = wy1 + int(34 * s)
            py2 = wy2 - int(10 * s)
            pts = []
            n = len(self.wave_history)
            for idx, val in enumerate(self.wave_history):
                px = wx1 + int((idx / max(1, self.wave_history.maxlen - 1)) * (wx2 - wx1))
                norm = max(0.0, min(1.0, (val - 30.0) / 150.0))
                py = int(py2 - norm * (py2 - py1))
                pts.append([px, py])
            arr = np.array(pts, dtype=np.int32)
            cv2.polylines(frame, [arr], False, CYAN, max(2, int(2.5 * s)), cv2.LINE_AA)
