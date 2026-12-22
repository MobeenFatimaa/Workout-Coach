import os
import sys
import cv2
import mediapipe as mp

# Allow importing from src/
sys.path.append(os.path.join(os.path.dirname(__file__), "src"))

from exercise_detector import ExerciseDetector
from rep_counter import RepCounter
from visualizer import VideoVisualizer


INPUT_DIR = "input_videos"
OUTPUT_DIR = "output_videos"


def find_input_video():
    os.makedirs(INPUT_DIR, exist_ok=True)
    valid_ext = (".mp4", ".avi", ".mov", ".mkv", ".webm")
    for fname in os.listdir(INPUT_DIR):
        if fname.lower().endswith(valid_ext):
            return os.path.join(INPUT_DIR, fname)
    return None


def main():
    video_path = find_input_video()
    if not video_path:
        print(f"[ERROR] No video found in '{INPUT_DIR}/'. Please drop a video file there.")
        return

    os.makedirs(OUTPUT_DIR, exist_ok=True)
    base_name = os.path.splitext(os.path.basename(video_path))[0]
    output_path = os.path.join(OUTPUT_DIR, f"{base_name}_coached.mp4")

    cap = cv2.VideoCapture(video_path)
    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))

    fourcc = cv2.VideoWriter_fourcc(*"mp4v")
    out = cv2.VideoWriter(output_path, fourcc, fps, (width, height))

    mp_pose = mp.solutions.pose
    detector = ExerciseDetector()
    counter = RepCounter()
    viz = VideoVisualizer()

    print(f"[INFO] Processing: {video_path}")
    print(f"[INFO] Resolution: {width}x{height} @ {fps:.1f} FPS | Frames: {total_frames}")

    frame_idx = 0
    with mp_pose.Pose(
        min_detection_confidence=0.6,
        min_tracking_confidence=0.6,
        model_complexity=1,
    ) as pose:
        while cap.isOpened():
            ret, frame = cap.read()
            if not ret:
                break

            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            rgb.flags.writeable = False
            results = pose.process(rgb)

            if results.pose_landmarks:
                lm = results.pose_landmarks.landmark
                exercise, confidence, angles = detector.detect(lm)
                state = counter.update(exercise, angles)
                viz.draw_neon_skeleton(frame, lm, is_rep_bottom=state["is_rep_bottom"])
                viz.draw_hud(frame, state, confidence)
            else:
                empty_state = {
                    "exercise": "NO PERSON",
                    "count": 0,
                    "total_reps": sum(counter.reps.values()),
                    "stage": "--",
                    "progress": 0,
                    "angle": 0,
                    "feedback": "Step Into Camera View",
                    "is_rep_bottom": False,
                    "unit": "REPS",
                }
                viz.draw_hud(frame, empty_state, 0.0)

            out.write(frame)
            frame_idx += 1
            if frame_idx % 60 == 0 or frame_idx == total_frames:
                pct = (frame_idx / total_frames * 100) if total_frames else 0
                print(f"[PROGRESS] {frame_idx}/{total_frames} frames ({pct:.1f}%)")

    cap.release()
    out.release()
    print(f"\n[DONE] Saved annotated video to: {output_path}")
    print(f"[SUMMARY] Reps counted: {counter.reps} | Plank: {int(counter.plank_seconds)}s")


if __name__ == "__main__":
    main()
