"""Vibrant edit: richer greens, more contrast and saturation, and a separate
boost on faces (contrast, saturation, slight warmth) so the person stands out.

Usage: python3 vibrant_style.py in1.jpg [in2.jpg ...] [--out outdir]
"""
import argparse, os
import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))


def global_grade(img):
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV).astype(np.float32)
    h, s, v = hsv[..., 0], hsv[..., 1], hsv[..., 2]
    green = np.clip(1 - np.abs(h - 55) / 25, 0, 1)            # OpenCV hue: green about 35..80
    h += green * (60 - h) * 0.3                                 # pull yellow-greens toward pure green
    s *= 1.25 + 0.35 * green                                    # all colours +25 %, greens up to +60 %
    v *= 1 - 0.06 * green                                       # greens a touch deeper
    hsv[..., 1] = np.clip(s, 0, 255)
    out = cv2.cvtColor(np.clip(hsv, 0, 255).astype(np.uint8), cv2.COLOR_HSV2BGR)
    # local + global contrast on lightness
    lab = cv2.cvtColor(out, cv2.COLOR_BGR2LAB)
    L = cv2.createCLAHE(clipLimit=1.6, tileGridSize=(8, 8)).apply(lab[..., 0])
    Lf = L.astype(np.float32) / 255
    Lf = np.clip(Lf + 0.35 * (Lf - 0.5) * (1 - np.abs(2 * Lf - 1)), 0, 1)
    lab[..., 0] = (Lf * 255).astype(np.uint8)
    return cv2.cvtColor(lab, cv2.COLOR_LAB2BGR)


YUNET = os.path.join(HERE, "models", "face_detection_yunet_2023mar.onnx")


def face_mask(img):
    """Soft elliptical mask over each detected face (YuNet detector)."""
    sc = 1280 / max(img.shape[:2])
    small = cv2.resize(img, None, fx=sc, fy=sc)
    det = cv2.FaceDetectorYN.create(YUNET, "", (small.shape[1], small.shape[0]), 0.6)
    _, faces = det.detect(small)
    faces = [] if faces is None else faces
    m = np.zeros(img.shape[:2], np.float32)
    for f in faces:
        x, y, w, hh = f[:4] / sc
        cv2.ellipse(m, (int(x + w / 2), int(y + hh / 2)), (int(w * 0.7), int(hh * 0.8)), 0, 0, 360, 1, -1)
    if len(faces):
        k = int(max(img.shape[:2]) * 0.03) | 1
        m = cv2.GaussianBlur(m, (k, k), 0)
    return m, len(faces)


def face_boost(img):
    lab = cv2.cvtColor(img, cv2.COLOR_BGR2LAB).astype(np.float32)
    L = lab[..., 0] / 255
    L = np.clip(L + 0.5 * (L - 0.5) * (1 - np.abs(2 * L - 1)) + 0.02, 0, 1)
    lab[..., 0] = L * 255
    lab[..., 1] = 128 + (lab[..., 1] - 128) * 1.2 + 1.5        # a bit more colour, slightly warm
    lab[..., 2] = 128 + (lab[..., 2] - 128) * 1.2 + 2.5
    return cv2.cvtColor(np.clip(lab, 0, 255).astype(np.uint8), cv2.COLOR_LAB2BGR)


def edit(img):
    out = global_grade(img)
    m, n = face_mask(img)
    if n:
        f = face_boost(out).astype(np.float32)
        out = (out * (1 - m[..., None]) + f * m[..., None]).astype(np.uint8)
    return out, n


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("inputs", nargs="+")
    ap.add_argument("--out", default=os.path.join(HERE, "output_vibrant"))
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    for p in a.inputs:
        img = cv2.imread(p)
        out, n = edit(img)
        dst = os.path.join(a.out, os.path.splitext(os.path.basename(p))[0] + "_edited.jpg")
        cv2.imwrite(dst, out, [cv2.IMWRITE_JPEG_QUALITY, 95])
        print(dst, "faces:", n)
