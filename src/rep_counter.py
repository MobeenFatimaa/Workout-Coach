EXERCISE_CONFIG = {
    "SQUAT": {
        "angle_key": "knee",
        "down_thresh": 100,
        "up_thresh": 155,
        "invert": False,  # DOWN = low angle, UP = high angle
        "feedback_down": "Great Depth!",
        "feedback_mid": "Go Lower",
        "feedback_up": "Squeeze & Stand Tall",
    },
    "LUNGE": {
        "angle_key": "knee",
        "down_thresh": 105,
        "up_thresh": 155,
        "invert": False,
        "feedback_down": "Hold Good Balance!",
        "feedback_mid": "Drop Back Knee Lower",
        "feedback_up": "Push Through Front Heel",
    },
    "PUSH-UP": {
        "angle_key": "elbow",
        "down_thresh": 95,
        "up_thresh": 155,
        "invert": False,
        "feedback_down": "Good Chest Depth!",
        "feedback_mid": "Lower Your Chest",
        "feedback_up": "Keep Core Tight",
    },
    "DUMBBELL PRESS": {
        "angle_key": "elbow",
        "down_thresh": 90,
        "up_thresh": 160,
        "invert": True,  # Pressing UP = high angle, lowering = low angle
        "feedback_down": "Lock Out Overhead!",
        "feedback_mid": "Press Smoothly",
        "feedback_up": "Control the Descent",
    },
    "BICEP CURL": {
        "angle_key": "elbow",
        "down_thresh": 45,
        "up_thresh": 145,
        "invert": False,  # Flexed = low angle
        "feedback_down": "Peak Contraction!",
        "feedback_mid": "Curl Higher",
        "feedback_up": "Full Extension",
    },
    "SHOULDER PRESS": {
        "angle_key": "elbow",
        "down_thresh": 90,
        "up_thresh": 160,
        "invert": True,  # Extending UP = high angle
        "feedback_down": "Lock Out Overhead!",
        "feedback_mid": "Press Higher",
        "feedback_up": "Control the Descent",
    },
}


class RepCounter:
    def __init__(self):
        self.reps = {ex: 0 for ex in EXERCISE_CONFIG}
        self.stages = {ex: "UP" for ex in EXERCISE_CONFIG}
        self.plank_seconds = 0.0

    def update(self, exercise, angles, dt=1.0 / 30.0):
        """
        Update rep count / timer for the detected exercise using video time `dt`.
        Returns a dictionary with state, counts, progress (0..100), active_angle, and feedback.
        """
        if exercise == "PLANK":
            self.plank_seconds += max(0.0, float(dt))
            hip = angles.get("hip", 180.0)
            feedback = "Great Straight Line!" if hip > 155 else "Raise/Lower Hips"
            return {
                "exercise": exercise,
                "count": int(self.plank_seconds),
                "total_reps": sum(self.reps.values()),
                "stage": "HOLD",
                "progress": min(100, int((self.plank_seconds % 60) / 60 * 100)),
                "angle": hip,
                "feedback": feedback,
                "is_rep_bottom": True,
                "unit": "SEC",
            }

        if exercise not in EXERCISE_CONFIG:
            return {
                "exercise": exercise,
                "count": 0,
                "total_reps": sum(self.reps.values()),
                "stage": "--",
                "progress": 0,
                "angle": angles.get("knee", 0.0),
                "feedback": "Start Moving to Begin",
                "is_rep_bottom": False,
                "unit": "REPS",
            }

        cfg = EXERCISE_CONFIG[exercise]
        angle = angles.get(cfg["angle_key"], 0.0)
        down_t = cfg["down_thresh"]
        up_t = cfg["up_thresh"]
        stage = self.stages[exercise]
        is_bottom = False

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
            "unit": "REPS",
        }
