EXERCISE_CONFIG = {
    "SQUAT": {
        "angle_key": "knee",
        "down_thresh": 105,
        "up_thresh": 152,
        "invert": False,
        "feedback_down": "Great Depth!",
        "feedback_mid": "Go Lower",
        "feedback_up": "Squeeze & Stand Tall",
    },
    "LUNGE": {
        "angle_key": "knee",
        "down_thresh": 112,
        "up_thresh": 152,
        "invert": False,
        "feedback_down": "Clean Split Depth!",
        "feedback_mid": "Drop Back Knee Lower",
        "feedback_up": "Drive Through Front Heel",
    },
    "PUSH-UP": {
        "angle_key": "elbow",
        "down_thresh": 105,
        "up_thresh": 150,
        "invert": False,
        "feedback_down": "Good Chest Depth!",
        "feedback_mid": "Lower Your Chest",
        "feedback_up": "Keep Core Braced",
    },
    "DUMBBELL PRESS": {
        "angle_key": "elbow",
        "down_thresh": 95,
        "up_thresh": 148,
        "invert": True,
        "feedback_down": "Strong Lockout!",
        "feedback_mid": "Press Smoothly",
        "feedback_up": "Control the Lowering",
    },
    "BICEP CURL": {
        "angle_key": "elbow",
        "down_thresh": 65,
        "up_thresh": 135,
        "invert": False,
        "feedback_down": "Peak Contraction!",
        "feedback_mid": "Curl Higher",
        "feedback_up": "Full Extension",
    },
    "SHOULDER PRESS": {
        "angle_key": "elbow",
        "down_thresh": 95,
        "up_thresh": 152,
        "invert": True,
        "feedback_down": "Overhead Lockout!",
        "feedback_mid": "Press Higher",
        "feedback_up": "Control the Descent",
    },
}


class RepCounter:
    def __init__(self):
        self.reps = {ex: 0 for ex in EXERCISE_CONFIG}
        self.stages = {ex: "UP" for ex in EXERCISE_CONFIG}
        self.plank_seconds = 0.0
        self.rep_flash_frames = 0

    def update(self, exercise, angles, dt=1.0 / 30.0):
        if self.rep_flash_frames > 0:
            self.rep_flash_frames -= 1

        if exercise == "PLANK":
            self.plank_seconds += max(0.0, float(dt))
            hip = angles.get("hip", 180.0)
            feedback = "Locked Straight Plank!" if hip > 150 else "Align Hips & Core"
            return {
                "exercise": exercise,
                "count": int(self.plank_seconds),
                "total_reps": sum(self.reps.values()),
                "stage": "HOLD",
                "progress": min(100, int((self.plank_seconds % 60) / 60 * 100)),
                "angle": hip,
                "feedback": feedback,
                "is_rep_bottom": True,
                "rep_flash": False,
                "unit": "SEC",
            }

        if exercise not in EXERCISE_CONFIG:
            return {
                "exercise": exercise,
                "count": 0,
                "total_reps": sum(self.reps.values()),
                "stage": "--",
                "progress": 0,
                "angle": angles.get("elbow", angles.get("knee", 0.0)),
                "feedback": "Ready for Movement",
                "is_rep_bottom": False,
                "rep_flash": False,
                "unit": "REPS",
            }

        cfg = EXERCISE_CONFIG[exercise]
        angle = angles.get(cfg["angle_key"], 0.0)
        down_t = cfg["down_thresh"]
        up_t = cfg["up_thresh"]
        stage = self.stages[exercise]
        is_bottom = False
        rep_flash = False

        if not cfg["invert"]:
            progress = int(max(0, min(100, (up_t - angle) / (up_t - down_t) * 100)))
            if angle > up_t:
                self.stages[exercise] = "UP"
                feedback = cfg["feedback_up"]
            elif angle < down_t:
                is_bottom = True
                if stage == "UP":
                    self.stages[exercise] = "DOWN"
                    self.reps[exercise] += 1
                    self.rep_flash_frames = 14
                    rep_flash = True
                feedback = cfg["feedback_down"]
            else:
                feedback = cfg["feedback_mid"]
        else:
            progress = int(max(0, min(100, (angle - down_t) / (up_t - down_t) * 100)))
            if angle < down_t:
                self.stages[exercise] = "DOWN"
                feedback = cfg["feedback_up"]
            elif angle > up_t:
                is_bottom = True
                if stage == "DOWN":
                    self.stages[exercise] = "UP"
                    self.reps[exercise] += 1
                    self.rep_flash_frames = 14
                    rep_flash = True
                feedback = cfg["feedback_down"]
            else:
                feedback = cfg["feedback_mid"]

        return {
            "exercise": exercise,
            "count": self.reps[exercise],
            "total_reps": sum(self.reps.values()),
            "stage": self.stages[exercise],
            "progress": progress,
            "angle": angle,
            "feedback": feedback,
            "is_rep_bottom": is_bottom,
            "rep_flash": rep_flash or self.rep_flash_frames > 0,
            "unit": "REPS",
        }
