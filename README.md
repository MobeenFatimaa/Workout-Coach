![Push-Up Demo](assets/push_up_demo.gif)
# AI Workout Coach

An offline, zero-cost computer vision workout analyzer built with **MediaPipe Pose, OpenCV, and NumPy**. It processes raw workout videos and exports broadcast-style annotated videos with automatic exercise detection, repetition counting, form cues, and a live HUD overlay.
[![Watch the Demo](https://img.youtube.com/vi/GKBPjw4P-to/maxresdefault.jpg)](https://www.youtube.com/watch?v=GKBPjw4P-to)
No web dashboard, Docker setup, cloud deployment, or paid GPU hosting required.

## Key Features

- **Automatic Multi-Exercise Detection (`src/exercise_detector.py`):** Dynamically selects the more visible side of the body, calculates joint angles, tracks motion patterns across a rolling window, and applies majority-vote smoothing to classify `SQUAT`, `PUSH-UP`, `BICEP CURL`, `SHOULDER PRESS`, `LUNGE`, `PLANK`, and `IDLE` without label flickering.

- **State-Machine Rep Counter (`src/rep_counter.py`):** Tracks `UP`/`DOWN` transitions using hysteresis thresholds, calculates `0–100%` depth progress, measures plank hold duration, maintains cumulative repetition totals, and generates contextual form cues.

- **Broadcast HUD & Neon Visualizer (`src/visualizer.py`):** Renders glow-layered colored pose skeletons with peak-depth highlight shifts, translucent glassmorphic exercise and repetition cards, a vertical depth gauge, a live joint-angle waveform, and a bottom feedback pill.

- **Zero-Configuration Video Pipeline (`main.py`):** Automatically scans `input_videos/` for the first supported video, processes frames with progress logging, saves the annotated video as `<name>_coached.mp4` inside `output_videos/`, and generates a final workout session summary.

## Project Structure

```text
workout coach/
├── input_videos/             # Drop raw workout videos here
├── output_videos/            # Exported *_coached.mp4 videos
├── src/
│   ├── exercise_detector.py  # Angle math, motion windows & smoothing
│   ├── rep_counter.py        # Multi-exercise state machine & cues
│   └── visualizer.py         # Neon skeleton, HUD cards & waveform
├── main.py                   # Entry point for batch video processing
└── requirements.txt          # Python dependencies
```

## Tech Stack

| Technology | Purpose |
|---|---|
| Python | Core programming language |
| MediaPipe Pose | Real-time human pose estimation |
| OpenCV | Video processing and visualization |
| NumPy | Numerical computations and angle calculations |

## Setup & Usage

### 1. Clone the Repository

```bash
git clone https://github.com/MobeenFatimaa/AI-Workout-Coach.git
cd AI-Workout-Coach
```

### 2. Install Dependencies

Make sure your dependency file is named `requirements.txt` rather than `requirements.py`.

```bash
pip install -r requirements.txt
```

### 3. Add an Input Video

Place your workout video inside the `input_videos/` directory.

Supported formats:

- `.mp4`
- `.avi`
- `.mov`
- `.mkv`
- `.webm`

### 4. Run the Application

```bash
python main.py
```

### 5. View the Output

Once processing is complete, find your annotated workout video inside:

```text
output_videos/<your_video>_coached.mp4
```

## Supported Exercises & Tracking Logic

| Exercise | Metric / Signal | Output Tracked |
|---|---|---|
| `SQUAT` | Knee angle + hip motion | Reps, depth %, form cues |
| `LUNGE` | Knee angle + left/right knee asymmetry | Reps, depth %, balance cues |
| `PUSH-UP` | Horizontal torso + elbow angle | Reps, depth %, core cues |
| `BICEP CURL` | Upright torso + elbow flexion range | Reps, contraction %, cues |
| `SHOULDER PRESS` | Overhead wrist/elbow extension | Reps, lockout %, cues |
| `PLANK` | Horizontal torso + hip alignment | Hold seconds, posture cue |
| `IDLE` | Low motion / resting posture | Fallback state |

## How It Works

1. **Video Input:** Loads a workout video from the `input_videos/` directory.
2. **Pose Estimation:** MediaPipe Pose detects body landmarks in each video frame.
3. **Exercise Detection:** Calculates joint angles and analyzes movement patterns to identify the exercise being performed.
4. **Repetition Counting:** A state-machine approach tracks exercise transitions, repetitions, depth, and hold duration.
5. **Form Feedback:** Generates contextual feedback based on body alignment and movement metrics.
6. **Visualization:** OpenCV renders the pose skeleton, workout statistics, depth gauge, waveform, and feedback HUD.
7. **Video Export:** Saves the final annotated video and prints a workout session summary.

## Project Goals

- Make computer vision-based workout analysis accessible without paid services.
- Demonstrate practical human pose estimation using MediaPipe.
- Implement multi-exercise recognition through joint-angle analysis and motion tracking.
- Apply state-machine logic for repetition counting and exercise monitoring.
- Create an interactive, broadcast-style workout visualization using OpenCV.

## Author

**Mobeen Fatima**  
ML Engineer | Computer Vision | Artificial Intelligence

- **GitHub:** [@MobeenFatimaa](https://github.com/MobeenFatimaa)
- **Kaggle:** [@mobeenfatimah](https://www.kaggle.com/mobeenfatimah)
- **Portfolio:** [mobeenfatima.netlify.app](https://mobeenfatima.netlify.app/)

---

**If you find this project interesting, consider giving the repository a star!**
