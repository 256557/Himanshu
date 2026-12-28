"""Apply the same grade to videos: colour stats come from sampled frames,
the grade is baked into a 3D LUT and ffmpeg applies it (audio is copied).
Usage: python3 video_style.py in1.mp4 [in2.mp4 ...] [--out outdir] [--strength 0.8]"""
import argparse, glob, os, subprocess, tempfile
import cv2, numpy as np
from apply_style import lab_stats, grade, HERE

def frame_stats(path, n=12):
    cap = cv2.VideoCapture(path); tot = int(cap.get(cv2.CAP_PROP_FRAME_COUNT)); px = []
    for i in np.linspace(0, tot - 1, n).astype(int):
        cap.set(cv2.CAP_PROP_POS_FRAMES, i); ok, f = cap.read()
        if ok:
            f = cv2.resize(f, (400, int(400 * f.shape[0] / f.shape[1])))
            px.append(cv2.cvtColor(f, cv2.COLOR_BGR2LAB).reshape(-1, 3).astype(np.float32))
    px = np.concatenate(px); return px.mean(0), px.std(0) + 1e-6

def write_lut(path, rm, rs, strength, stats, N=33):
    v = np.linspace(0, 255, N)
    b, g, r = np.meshgrid(v, v, v, indexing="ij")          # r changes fastest in .cube
    img = np.stack([b, g, r], -1).reshape(1, -1, 3).astype(np.uint8)
    out = grade(img, rm, rs, strength, stats).reshape(-1, 3)[:, ::-1] / 255.0
    with open(path, "w") as fh:
        fh.write(f"LUT_3D_SIZE {N}\n"); fh.writelines(f"{x:.5f} {y:.5f} {z:.5f}\n" for x, y, z in out)

ap = argparse.ArgumentParser(); ap.add_argument("inputs", nargs="+")
ap.add_argument("--out", default=os.path.join(HERE, "output_videos")); ap.add_argument("--strength", type=float, default=0.8)
a = ap.parse_args(); os.makedirs(a.out, exist_ok=True)
rm, rs = lab_stats(sorted(glob.glob(os.path.join(HERE, "reference", "*"))))
for p in a.inputs:
    lut = tempfile.mktemp(suffix=".cube"); write_lut(lut, rm, rs, a.strength, frame_stats(p))
    dst = os.path.join(a.out, os.path.splitext(os.path.basename(p))[0] + "_styled.mp4")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", p, "-vf", f"lut3d={lut}", "-c:v", "libx264", "-crf", "18",
                    "-preset", "medium", "-pix_fmt", "yuv420p", "-c:a", "copy", "-movflags", "+faststart", dst], check=True)
    print(dst)
