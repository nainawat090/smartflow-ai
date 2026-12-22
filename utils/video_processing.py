import tempfile
from collections import Counter, defaultdict
import cv2
import imageio_ffmpeg
from .detection import CLASSES, COLORS, load_model, track

MIN_FRAMES = 3  # a tracked vehicle must be seen this often to be counted

def draw(frame, detections):
    for d in detections:
        x1, y1, x2, y2 = d["box"]
        color = COLORS[d["label"]]
        cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)
        tag = f'{d["label"]} {d["conf"]:.0%}' + (f' #{d["id"]}' if d["id"] else "")
        (w, h), _ = cv2.getTextSize(tag, cv2.FONT_HERSHEY_SIMPLEX, .5, 1)
        top = max(y1 - h - 8, 0)
        cv2.rectangle(frame, (x1, top), (x1 + w + 6, top + h + 8), color, -1)
        cv2.putText(frame, tag, (x1 + 3, top + h + 3), cv2.FONT_HERSHEY_SIMPLEX, .5, (10, 10, 20), 1, cv2.LINE_AA)
    return frame

def analyse(path, confidence=0.35, skip=1):
    """Yields (annotated RGB frame, progress 0-1, stats) for each processed frame."""
    cap = cv2.VideoCapture(str(path))
    writer = None
    try:
        ok, frame = cap.read()
        if not ok:
            raise ValueError("This video could not be read. Try another MP4 file.")
        model = load_model()
        total = max(int(cap.get(cv2.CAP_PROP_FRAME_COUNT)), 1)
        fps = cap.get(cv2.CAP_PROP_FPS) or 25
        scale = min(1.0, 960 / frame.shape[1])
        size = (int(frame.shape[1] * scale) // 2 * 2, int(frame.shape[0] * scale) // 2 * 2)
        out = tempfile.NamedTemporaryFile(suffix=".mp4", delete=False).name
        writer = imageio_ffmpeg.write_frames(out, size, fps=fps / skip, macro_block_size=2)
        writer.send(None)
        seen = defaultdict(Counter)  # track id -> labels seen
        peak, index = 0, 0
        while ok:
            if index % skip == 0:
                frame = cv2.resize(frame, size)
                found = track(model, frame, confidence)
                for d in found:
                    if d["id"] is not None:
                        seen[d["id"]][d["label"]] += 1
                peak = max(peak, len(found))
                counts = {name: 0 for name in CLASSES.values()}
                for labels in seen.values():
                    if sum(labels.values()) >= MIN_FRAMES:
                        counts[labels.most_common(1)[0][0]] += 1
                rgb = cv2.cvtColor(draw(frame, found), cv2.COLOR_BGR2RGB)
                writer.send(rgb.copy(order="C"))
                stats = {"counts": counts, "total": sum(counts.values()), "current": len(found),
                         "peak": peak, "output": out}
                yield rgb, min((index + 1) / total, 1.0), stats
            ok, frame = cap.read()
            index += 1
    finally:
        cap.release()
        if writer:
            writer.close()
