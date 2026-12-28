"""Give new photos the moody, foggy, muted-green look of the reference photos.

Usage:
    python3 apply_style.py input1.jpg [input2.jpg ...] [--strength 0.8] [--out outdir]

Method: the colour statistics (mean and spread of each LAB channel) of the
reference photos are pooled, and each input photo is shifted towards them
(Reinhard colour transfer). Strength 1.0 copies the reference statistics fully;
lower values keep more of the original photo.
"""
import argparse, glob, os
import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))


def lab_stats(paths):
    px = []
    for p in paths:
        img = cv2.imread(p)
        img = cv2.resize(img, (400, int(400 * img.shape[0] / img.shape[1])))
        px.append(cv2.cvtColor(img, cv2.COLOR_BGR2LAB).reshape(-1, 3).astype(np.float32))
    px = np.concatenate(px)
    return px.mean(0), px.std(0)


def grade(img, ref_mean, ref_std, strength, src_stats=None):
    lab = cv2.cvtColor(img, cv2.COLOR_BGR2LAB).astype(np.float32)
    if src_stats is None:
        m, s = lab.reshape(-1, 3).mean(0), lab.reshape(-1, 3).std(0) + 1e-6
    else:
        m, s = src_stats
    out = (lab - m) / s * ref_std + ref_mean
    out[..., 0] = lab[..., 0]                      # keep original light/shadow detail
    out = lab + strength * (out - lab)
    # soft matte, foggy tone: compress contrast, lift blacks, dim highlights
    L = out[..., 0] / 255.0
    L = 0.12 + 0.78 * (0.5 + (L - 0.5) * 0.85)
    out[..., 0] = L * 255
    # mute colours and pull them slightly towards cool green-grey
    out[..., 1] = 128 + (out[..., 1] - 128) * 0.6 - 2
    out[..., 2] = 128 + (out[..., 2] - 128) * 0.55 - 3
    return cv2.cvtColor(np.clip(out, 0, 255).astype(np.uint8), cv2.COLOR_LAB2BGR)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("inputs", nargs="+")
    ap.add_argument("--strength", type=float, default=0.8)
    ap.add_argument("--out", default=os.path.join(HERE, "output"))
    a = ap.parse_args()
    refs = sorted(glob.glob(os.path.join(HERE, "reference", "*")))
    rm, rs = lab_stats(refs)
    os.makedirs(a.out, exist_ok=True)
    for p in a.inputs:
        img = cv2.imread(p)
        if img is None:
            print("skip (not an image):", p); continue
        dst = os.path.join(a.out, os.path.splitext(os.path.basename(p))[0] + "_styled.jpg")
        cv2.imwrite(dst, grade(img, rm, rs, a.strength), [cv2.IMWRITE_JPEG_QUALITY, 95])
        print(dst)


if __name__ == "__main__":
    main()
