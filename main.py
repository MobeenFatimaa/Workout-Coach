import argparse
from collections import Counter
import os
import sys
import cv2
import mediapipe as mp

# Allow importing from src/
sys.path.append(os.path.join(os.path.dirname(__file__), "src"))

from exercise_detector import ExerciseDetector
from rep_counter import EXERCISE_CONFIG, RepCounter
from visualizer import VideoVisualizer


INPUT_DIR = "input_videos"
OUTPUT_DIR = "output_videos"
VALID_EXT = (".mp4", ".avi", ".mov", ".mkv", ".webm")
VALID_EXERCISES = sorted(list(EXERCISE_CONFIG.keys()) + ["PLANK", "IDLE"])


def normalize_exercise_name(name):
    if not name:
        return None
    cleaned = name.strip().upper().replace("_", " ").replace("-", " ")
    if cleaned == "PUSH UP":
        return "PUSH-UP"
    if cleaned in VALID_EXERCISES:
        return cleaned
    return None


def get_videos_to_process(video_arg=None):
    os.makedirs(INPUT_DIR, exist_ok=True)

    if video_arg:
        candidate = (
            video_arg if os.path.isabs(video_arg) else os.path.join(INPUT_DIR, video_arg)
        )
        if not os.path.exists(candidate):
            print(f"[ERROR] Video not found: {candidate}")
            return []
        return [candidate]

    files = [
        os.path.join(INPUT_DIR, fname)
        for fname in os.listdir(INPUT_DIR)
        if fname.lower().endswith(VALID_EXT)
    ]
    files.sort(
        key=lambda p: (
            0 if os.path.splitext(os.path.basename(p))[0].isdigit() else 1,
            int(os.path.splitext(os.path.basename(p))[0])
            if os.path.splitext(os.path.basename(p))[0].isdigit()
            else os.path.basename(p).lower(),
        )
    )
    return files


def process_single_video(
    video_path,
    mp_pose,
    forced_exercise=None,
    lock_exercise=True,
    max_infer_width=1280,
):
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    base_name = os.path.splitext(os.path.basename(video_path))[0]
    output_path = os.path.join(OUTPUT_DIR, f"{base_name}_coached.mp4")

    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        print(f"[ERROR] Could not open video: {video_path}")
        return

    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    dt = 1.0 / fps
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))

    fourcc = cv2.VideoWriter_fourcc(*"mp4v")
    out = cv2.VideoWriter(output_path, fourcc, fps, (width, height))

    short_clip = 0 < total_frames < 90
    detector = ExerciseDetector(
        history_len=12 if short_clip else 24,
        smooth_len=5 if short_clip else 9,
    )
    counter = RepCounter()
    viz = VideoVisualizer()

    locked_exercise = forced_exercise
    lock_candidates = []
    lock_threshold = 5 if short_clip else 14
    exercise_counts = Counter()

    print(f"\n[INFO] Processing: {video_path}")
    print(f"[INFO] Resolution: {width}x{height} @ {fps:.1f} FPS | Frames: {total_frames}")
    if forced_exercise:
        print(f"[INFO] Forced exercise override: {forced_exercise}")
    elif lock_exercise:
        print(f"[INFO] Set-lock enabled (locks after {lock_threshold} active frames)")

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

            if width > max_infer_width:
                scale = max_infer_width / float(width)
                infer_frame = cv2.resize(frame, (max_infer_width, int(height * scale)))
            else:
                infer_frame = frame

            rgb = cv2.cvtColor(infer_frame, cv2.COLOR_BGR2RGB)
            rgb.flags.writeable = False
            results = pose.process(rgb)

            if results.pose_landmarks:
                lm = results.pose_landmarks.landmark
                detected_ex, confidence, angles = detector.detect(lm)

                if forced_exercise:
                    active_ex = forced_exercise
                    display_conf = 100.0
                elif lock_exercise:
                    if locked_exercise is None:
                        if detected_ex != "IDLE":
                            lock_candidates.append(detected_ex)
                            top_ex, top_cnt = Counter(lock_candidates).most_common(1)[0]
                            if top_cnt >= lock_threshold:
                                locked_exercise = top_ex
                                print(f"[LOCK] {base_name} locked to {locked_exercise}")
                        active_ex = detected_ex
                        display_conf = confidence
                    else:
                        active_ex = locked_exercise
                        display_conf = (
                            100.0
                            if detected_ex == locked_exercise
                            else max(confidence, 75.0)
                        )
                else:
                    active_ex = detected_ex
                    display_conf = confidence

                exercise_counts[active_ex] += 1
                state = counter.update(active_ex, angles, dt=dt)
                viz.draw_neon_skeleton(
                    frame,
                    lm,
                    is_rep_bottom=state["is_rep_bottom"],
                    rep_flash=state.get("rep_flash", False),
                )
                viz.draw_hud(frame, state, display_conf)
            else:
                empty_state = {
                    "exercise": locked_exercise or forced_exercise or "NO PERSON",
                    "count": 0,
                    "total_reps": sum(counter.reps.values()),
                    "stage": "--",
                    "progress": 0,
                    "angle": 0,
                    "feedback": "Step Into Camera View",
                    "is_rep_bottom": False,
                    "rep_flash": False,
                    "unit": "REPS",
                }
                viz.draw_hud(frame, empty_state, 0.0)

            out.write(frame)
            frame_idx += 1
            if frame_idx % 60 == 0 or frame_idx == total_frames:
                pct = (frame_idx / total_frames * 100) if total_frames else 0
                print(
                    f"[PROGRESS] {base_name}: {frame_idx}/{total_frames} frames ({pct:.1f}%)"
                )

    cap.release()
    out.release()
    print(f"[DONE] Saved: {output_path}")
    print(
        f"[SUMMARY] {base_name} -> Reps: {counter.reps} | Plank: {counter.plank_seconds:.1f}s"
    )
    print(f"[FRAMES]  {base_name} -> {dict(exercise_counts)}")


def main():
    parser = argparse.ArgumentParser(description="AI Workout Coach video processor")
    parser.add_argument(
        "video",
        nargs="?",
        default=None,
        help="Optional filename inside input_videos/ (e.g., 1.mp4). Omit to run all in order.",
    )
    parser.add_argument(
        "--exercise",
        default=None,
        help=f"Force exercise label ({', '.join(VALID_EXERCISES)}).",
    )
    parser.add_argument(
        "--no-lock",
        action="store_true",
        help="Disable locking onto the first confirmed exercise per video.",
    )
    parser.add_argument(
        "--max-infer-width",
        type=int,
        default=1280,
        help="Max width passed to MediaPipe Pose for speed (output stays original resolution).",
    )
    args = parser.parse_args()

    forced_exercise = None
    if args.exercise:
        forced_exercise = normalize_exercise_name(args.exercise)
        if not forced_exercise:
            print(
                f"[ERROR] Invalid --exercise '{args.exercise}'. "
                f"Choose from: {', '.join(VALID_EXERCISES)}"
            )
            return

    videos = get_videos_to_process(args.video)
    if not videos:
        print(f"[ERROR] No video found in '{INPUT_DIR}/'.")
        return

    mp_pose = mp.solutions.pose
    for idx, video_path in enumerate(videos, start=1):
        print(f"\n=== [{idx}/{len(videos)}] {os.path.basename(video_path)} ===")
        process_single_video(
            video_path,
            mp_pose,
            forced_exercise=forced_exercise,
            lock_exercise=not args.no_lock,
            max_infer_width=args.max_infer_width,
        )


if __name__ == "__main__":
    main()
