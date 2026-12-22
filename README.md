# SmartFlow AI
Runs fully on your own Windows PC. No Docker, no paid API.

## Setup (Command Prompt, inside this folder)
Install Python 3.11 or 3.12 from python.org (tick "Add Python to PATH").

    py -m venv venv
    venv\Scripts\activate
    python -m pip install --upgrade pip
    pip install -r requirements.txt

Download the AI model once (needs internet; saved in models/):

    python -c "from utils.detection import load_model; load_model()"

Run:

    streamlit run app.py

Open http://localhost:8501. Next time, only run `venv\Scripts\activate` and `streamlit run app.py`.

## Sample videos
Download a free traffic video (pexels.com or pixabay.com) and put the MP4 in `sample_videos/`.
A fixed camera looking down at a road works best. Start with a 10–30 second clip.

## Explaining it to judges
- YOLO11n is pretrained on the COCO dataset; we did not train it.
- Unique counts use ByteTrack IDs seen in at least 3 frames. Hidden vehicles may be counted twice.
- Density uses the peak number of vehicles in one frame, not speed or road space.
- Signals are a simulation: 15/25/40 s green, busiest direction first, everyone gets a turn.

## Problems
- "py is not recognized": reinstall Python with the PATH option.
- Slow: set "Analyse every Nth frame" to 2.
- The clock and fonts use your PC; fonts fall back if you are offline.
