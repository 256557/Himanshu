"""Apply vibrant_style.edit to every frame of each video (ffmpeg in/out, audio copied).
Usage: python3 vibrant_video.py in1.mp4 [...] [--out outdir]"""
import argparse, json, os, subprocess
import numpy as np
from vibrant_style import edit, HERE

ap = argparse.ArgumentParser(); ap.add_argument("inputs", nargs="+")
ap.add_argument("--out", default=os.path.join(HERE, "output_vibrant_videos")); a = ap.parse_args()
os.makedirs(a.out, exist_ok=True)
for p in a.inputs:
    # decode with rotation applied, so frames come out upright
    probe = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=r_frame_rate",
                            "-of", "json", p], capture_output=True, text=True).stdout
    fps = json.loads(probe)["streams"][0]["r_frame_rate"]
    frame = subprocess.run(["ffmpeg", "-v", "error", "-i", p, "-frames:v", "1", "-f", "image2pipe", "-vcodec", "png", "-"],
                           capture_output=True).stdout
    import cv2
    first = cv2.imdecode(np.frombuffer(frame, np.uint8), cv2.IMREAD_COLOR); h, w = first.shape[:2]
    dst = os.path.join(a.out, os.path.splitext(os.path.basename(p))[0] + "_edited.mp4")
    dec = subprocess.Popen(["ffmpeg", "-v", "error", "-i", p, "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], stdout=subprocess.PIPE)
    enc = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{w}x{h}", "-r", fps,
                            "-i", "-", "-i", p, "-map", "0:v", "-map", "1:a?", "-c:v", "libx264", "-crf", "18", "-preset",
                            "medium", "-pix_fmt", "yuv420p", "-c:a", "copy", "-movflags", "+faststart", dst], stdin=subprocess.PIPE)
    n = 0
    while True:
        buf = dec.stdout.read(w * h * 3)
        if len(buf) < w * h * 3: break
        out, _ = edit(np.frombuffer(buf, np.uint8).reshape(h, w, 3).copy())
        enc.stdin.write(out.tobytes()); n += 1
    enc.stdin.close(); enc.wait(); dec.wait()
    print(dst, n, "frames", flush=True)
