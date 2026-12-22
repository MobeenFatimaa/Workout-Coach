import cv2
import numpy as np
from collections import deque


# Color-coded skeleton connections (BGR format)
BODY_CONNECTIONS = {
    "arms": (
        [(11, 13), (13, 15), (12, 14), (14, 16)],
        (255, 220, 0),  # Neon Cyan
    ),
    "torso": (
        [(11, 12), (11, 23), (12, 24), (23, 24)],
        (200, 80, 255),  # Neon Magenta
    ),
    "legs": (
        [(23, 25), (25, 27), (24, 26), (26, 28)],
        (0, 165, 255),  # Neon Orange
    ),
}

ACTIVE_GREEN = (80, 255, 120)
DARK_BG = (18, 18, 24)
CARD_BORDER = (70, 75, 95)


class VideoVisualizer:
    def __init__(self, wave_len=110):
        self.wave_history = deque(maxlen=wave_len)

    def _draw_glass_rect(self, frame, pt1, pt2, alpha=0.68, color=DARK_BG, border=CARD_BORDER):
        overlay = frame.copy()
        cv2.rectangle(overlay, pt1, pt2, color, -1)
        cv2.addWeighted(overlay, alpha, frame, 1 - alpha, 0, frame)
        cv2.rectangle(frame, pt1, pt2, border, 1, cv2.LINE_AA)

    def draw_neon_skeleton(self, frame, landmarks, is_rep_bottom=False):
        h, w = frame.shape[:2]
        pts = [(int(lm.x * w), int(lm.y * h), lm.visibility) for lm in landmarks]

        # Glow layer
        glow = frame.copy()
        for group_name, (edges, color) in BODY_CONNECTIONS.items():
            draw_color = ACTIVE_GREEN if is_rep_bottom else color
            for i, j in edges:
                if pts[i][2] > 0.4 and pts[j][2] > 0.4:
                    cv2.line(glow, pts[i][:2], pts[j][:2], draw_color, 9, cv2.LINE_AA)
        cv2.addWeighted(glow, 0.35, frame, 0.65, 0, frame)

        # Crisp core lines
        for group_name, (edges, color) in BODY_CONNECTIONS.items():
            draw_color = ACTIVE_GREEN if is_rep_bottom else color
            for i, j in edges:
                if pts[i][2] > 0.4 and pts[j][2] > 0.4:
                    cv2.line(frame, pts[i][:2], pts[j][:2], draw_color, 3, cv2.LINE_AA)

        # Joint nodes
        for idx in [11, 12, 13, 14, 15, 16, 23, 24, 25, 26, 27, 28]:
            if pts[idx][2] > 0.4:
                cv2.circle(frame, pts[idx][:2], 6, (255, 255, 255), -1, cv2.LINE_AA)
                cv2.circle(
                    frame,
                    pts[idx][:2],
                    8,
                    ACTIVE_GREEN if is_rep_bottom else (0, 220, 255),
                    2,
                    cv2.LINE_AA,
                )

    def draw_hud(self, frame, state, confidence):
        h, w = frame.shape[:2]
        exercise = state["exercise"]
        count = state["count"]
        total_reps = state["total_reps"]
        stage = state["stage"]
        progress = state["progress"]
        angle = state["angle"]
        feedback = state["feedback"]
        unit = state["unit"]
        is_bottom = state["is_rep_bottom"]

        self.wave_history.append(angle)

        # 1. Top-Left: Active Exercise Card
        self._draw_glass_rect(frame, (20, 20), (340, 125))
        cv2.putText(
            frame, "DETECTED EXERCISE", (36, 48),
            cv2.FONT_HERSHEY_SIMPLEX, 0.5, (160, 170, 190), 1, cv2.LINE_AA
        )
        cv2.putText(
            frame, exercise, (36, 84),
            cv2.FONT_HERSHEY_SIMPLEX, 0.95, (255, 255, 255), 2, cv2.LINE_AA
        )
        # Confidence bar
        bar_w = int((confidence / 100.0) * 200)
        cv2.rectangle(frame, (36, 98), (236, 108), (50, 55, 70), -1)
        cv2.rectangle(frame, (36, 98), (36 + bar_w, 108), (0, 220, 255), -1)
        cv2.putText(
            frame, f"{int(confidence)}%", (248, 108),
            cv2.FONT_HERSHEY_SIMPLEX, 0.45, (200, 210, 225), 1, cv2.LINE_AA
        )

        # 2. Top-Right: Rep Counter Card
        self._draw_glass_rect(frame, (w - 260, 20), (w - 20, 140))
        cv2.putText(
            frame, unit, (w - 242, 48),
            cv2.FONT_HERSHEY_SIMPLEX, 0.52, (160, 170, 190), 1, cv2.LINE_AA
        )
        cv2.putText(
            frame, str(count), (w - 242, 105),
            cv2.FONT_HERSHEY_SIMPLEX, 1.85,
            ACTIVE_GREEN if is_bottom else (0, 220, 255), 4, cv2.LINE_AA
        )
        cv2.putText(
            frame, f"STAGE: {stage}", (w - 145, 72),
            cv2.FONT_HERSHEY_SIMPLEX, 0.5, (235, 235, 245), 1, cv2.LINE_AA
        )
        cv2.putText(
            frame, f"TOTAL: {total_reps}", (w - 145, 100),
            cv2.FONT_HERSHEY_SIMPLEX, 0.5, (180, 190, 210), 1, cv2.LINE_AA
        )

        # 3. Right Side: Vertical Rep Depth Progress Gauge
        gx1, gy1, gx2, gy2 = w - 58, 165, w - 24, h - 130
        if gy2 > gy1 + 60:
            self._draw_glass_rect(frame, (gx1, gy1), (gx2, gy2), alpha=0.55)
            fill_h = int((progress / 100.0) * (gy2 - gy1 - 8))
            bar_color = ACTIVE_GREEN if progress >= 90 else (0, 190, 255)
            cv2.rectangle(
                frame, (gx1 + 4, gy2 - 4 - fill_h), (gx2 - 4, gy2 - 4), bar_color, -1
            )
            cv2.putText(
                frame, f"{progress}%", (gx1 - 6, gy1 - 8),
                cv2.FONT_HERSHEY_SIMPLEX, 0.48, (240, 245, 255), 1, cv2.LINE_AA
            )

        # 4. Bottom-Left: Live Joint Angle Waveform Chart
        cx1, cy1, cx2, cy2 = 20, h - 135, 360, h - 20
        self._draw_glass_rect(frame, (cx1, cy1), (cx2, cy2))
        cv2.putText(
            frame, f"LIVE JOINT ANGLE: {int(angle)} deg", (cx1 + 12, cy1 + 22),
            cv2.FONT_HERSHEY_SIMPLEX, 0.45, (180, 195, 215), 1, cv2.LINE_AA
        )
        if len(self.wave_history) > 2:
            plot_w = (cx2 - cx1) - 24
            plot_h = (cy2 - cy1) - 40
            pts = []
            for idx, val in enumerate(self.wave_history):
                px = cx1 + 12 + int(idx / (self.wave_history.maxlen - 1) * plot_w)
                norm = max(0.0, min(1.0, (val - 30.0) / 150.0))
                py = cy2 - 12 - int(norm * plot_h)
                pts.append((px, py))
            cv2.polylines(
                frame, [np.array(pts, dtype=np.int32)], False,
                (0, 230, 255), 2, cv2.LINE_AA
            )

        # 5. Bottom-Center: Form Feedback Pill
        fx1, fy1, fx2, fy2 = int(w * 0.5) - 180, h - 72, int(w * 0.5) + 180, h - 24
        if fx1 > cx2 + 10:
            self._draw_glass_rect(frame, (fx1, fy1), (fx2, fy2))
            text_size = cv2.getTextSize(feedback, cv2.FONT_HERSHEY_SIMPLEX, 0.65, 2)[0]
            tx = fx1 + (fx2 - fx1 - text_size[0]) // 2
            ty = fy1 + (fy2 - fy1 + text_size[1]) // 2
            cv2.putText(
                frame, feedback, (tx, ty),
                cv2.FONT_HERSHEY_SIMPLEX, 0.65,
                ACTIVE_GREEN if is_bottom else (255, 220, 80), 2, cv2.LINE_AA
            )
