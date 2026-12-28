from collections import Counter, deque
import numpy as np


def calculate_angle(a, b, c):
    """Calculate the angle (in degrees) at vertex b given 3 (x, y) points."""
    a, b, c = np.array(a[:2]), np.array(b[:2]), np.array(c[:2])
    radians = np.arctan2(c[1] - b[1], c[0] - b[0]) - np.arctan2(
        a[1] - b[1], a[0] - b[0]
    )
    angle = np.abs(radians * 180.0 / np.pi)
    if angle > 180.0:
        angle = 360.0 - angle
    return float(angle)


class ExerciseDetector:
    def __init__(self, history_len=24, smooth_len=9):
        self.angle_history = {
            "elbow": deque(maxlen=history_len),
            "knee": deque(maxlen=history_len),
            "hip": deque(maxlen=history_len),
            "shoulder": deque(maxlen=history_len),
            "knee_diff": deque(maxlen=history_len),
        }
        self.pred_history = deque(maxlen=smooth_len)
        self.current_exercise = "DETECTING..."
        self.confidence = 0.0

    def _get_landmark(self, lm, idx):
        p = lm[idx]
        return (p.x, p.y, p.visibility)

    def detect(self, landmarks):
        """
        Analyze MediaPipe pose landmarks and return:
        (exercise_name, confidence, angles_dict)
        """
        left_vis = (
            landmarks[11].visibility + landmarks[23].visibility + landmarks[25].visibility
        )
        right_vis = (
            landmarks[12].visibility + landmarks[24].visibility + landmarks[26].visibility
        )

        if left_vis >= right_vis:
            sh = self._get_landmark(landmarks, 11)
            el = self._get_landmark(landmarks, 13)
            wr = self._get_landmark(landmarks, 15)
            hp = self._get_landmark(landmarks, 23)
            kn = self._get_landmark(landmarks, 25)
            ak = self._get_landmark(landmarks, 27)
        else:
            sh = self._get_landmark(landmarks, 12)
            el = self._get_landmark(landmarks, 14)
            wr = self._get_landmark(landmarks, 16)
            hp = self._get_landmark(landmarks, 24)
            kn = self._get_landmark(landmarks, 26)
            ak = self._get_landmark(landmarks, 28)

        elbow_angle = calculate_angle(sh, el, wr)
        knee_angle = calculate_angle(hp, kn, ak)
        hip_angle = calculate_angle(sh, hp, kn)
        shoulder_angle = calculate_angle(hp, sh, el)

        l_knee = calculate_angle(
            self._get_landmark(landmarks, 23),
            self._get_landmark(landmarks, 25),
            self._get_landmark(landmarks, 27),
        )
        r_knee = calculate_angle(
            self._get_landmark(landmarks, 24),
            self._get_landmark(landmarks, 26),
            self._get_landmark(landmarks, 28),
        )
        knee_diff = abs(l_knee - r_knee)

        angles = {
            "elbow": elbow_angle,
            "knee": knee_angle,
            "hip": hip_angle,
            "shoulder": shoulder_angle,
            "left_knee": l_knee,
            "right_knee": r_knee,
            "knee_diff": knee_diff,
        }

        for k in ("elbow", "knee", "hip", "shoulder", "knee_diff"):
            self.angle_history[k].append(angles[k])

        def rng(key):
            vals = self.angle_history[key]
            return (max(vals) - min(vals)) if len(vals) >= 6 else 0.0

        elbow_rng = rng("elbow")
        knee_rng = rng("knee")
        hip_rng = rng("hip")
        shoulder_rng = rng("shoulder")
        avg_knee_diff = (
            float(np.mean(self.angle_history["knee_diff"]))
            if len(self.angle_history["knee_diff"]) >= 6
            else knee_diff
        )

        # Horizontal torso covers bench press, planks, and push-ups
        torso_dx = abs(sh[0] - hp[0])
        torso_dy = abs(sh[1] - hp[1])
        is_horizontal = torso_dx > torso_dy * 0.92

        wrist_above_shoulder = wr[1] < sh[1] - 0.03
        hip_visible = hp[2] > 0.45 and kn[2] > 0.45

        raw_pred = "IDLE"
        if is_horizontal:
            if wrist_above_shoulder and elbow_rng > 18:
                raw_pred = "DUMBBELL PRESS"
            elif elbow_rng < 16 and shoulder_rng < 16 and hip_rng < 16:
                raw_pred = "PLANK"
            elif elbow_rng >= 16:
                raw_pred = "PUSH-UP"
            else:
                raw_pred = "PLANK"
        else:
            if hip_visible and knee_rng > 22 and hip_rng > 16:
                if avg_knee_diff > 22 or max(l_knee, r_knee) - min(l_knee, r_knee) > 32:
                    raw_pred = "LUNGE"
                else:
                    raw_pred = "SQUAT"
            elif wrist_above_shoulder and shoulder_rng > 18:
                raw_pred = "SHOULDER PRESS"
            elif elbow_rng > 18:
                raw_pred = "BICEP CURL"
            else:
                raw_pred = "IDLE"

        self.pred_history.append(raw_pred)

        counts = Counter(self.pred_history)
        top_ex, top_count = counts.most_common(1)[0]
        if top_ex == "IDLE" and len(counts) > 1:
            second_ex, second_count = counts.most_common(2)[1]
            if second_count >= len(self.pred_history) * 0.30:
                top_ex, top_count = second_ex, second_count

        self.current_exercise = top_ex
        self.confidence = round((top_count / len(self.pred_history)) * 100, 1)

        return self.current_exercise, self.confidence, angles
