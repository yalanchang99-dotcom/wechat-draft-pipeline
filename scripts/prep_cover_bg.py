#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""封面主视觉预处理：去右下角 AI 水印 + 左侧压暗 + 暗角 + 裁成 2.35:1。

用法：
    python3 prep_cover_bg.py <源图> [输出图]
默认输出：images/cover/bg_clean.jpg（1800×766）。

源图建议：横版、主体在右侧、画面里没有任何文字（文字全部由 HTML 矢量渲染）。
"""
import os
import sys

import cv2
import numpy as np

TARGET_W, TARGET_H = 1800, 766  # 2.35:1


def main():
    if len(sys.argv) < 2:
        raise SystemExit("用法: python3 prep_cover_bg.py <源图> [输出图]")
    src = sys.argv[1]
    out = sys.argv[2] if len(sys.argv) > 2 else os.path.join("images", "cover", "bg_clean.jpg")

    img = cv2.imread(src)
    if img is None:
        raise SystemExit("[FAIL] 背景图读取失败: " + src)
    H, W = img.shape[:2]
    print("[INFO] 源图 %dx%d" % (W, H))

    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)

    # ---------- 1) 修复右下角 AI 水印（亮色文字区域整块 inpaint） ----------
    x0, y0 = int(W * 0.78), int(H * 0.86)
    roi = img[y0:, x0:]
    gray = cv2.cvtColor(roi, cv2.COLOR_BGR2GRAY)
    mask = np.zeros(gray.shape, np.uint8)
    mask[gray > 135] = 255
    mask = cv2.dilate(mask, np.ones((9, 9), np.uint8), iterations=2)
    n = int((mask > 0).sum())
    print("[INFO] 水印候选亮像素: %d" % n)
    if n > 0:
        full = np.zeros((H, W), np.uint8)
        full[y0:, x0:] = mask
        img = cv2.inpaint(img, full, 7, cv2.INPAINT_NS)
        print("[OK] 水印区域已 inpaint 修复")

    # ---------- 2) 左侧压暗 + 暗角 ----------
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV).astype(np.float32)
    h, s, v = hsv[:, :, 0], hsv[:, :, 1], hsv[:, :, 2]

    grad = np.ones(W, dtype=np.float32)
    left_end = int(W * 0.56)
    grad[:left_end] = np.linspace(0.30, 0.95, left_end, dtype=np.float32)
    grad[left_end:] = np.linspace(0.95, 1.0, W - left_end, dtype=np.float32)
    v = np.clip(v * grad[None, :], 0, 255)
    hsv[:, :, 2] = v
    img = cv2.cvtColor(hsv.astype(np.uint8), cv2.COLOR_HSV2BGR)

    lab = cv2.cvtColor(img, cv2.COLOR_BGR2LAB).astype(np.float32)
    lab[:, :, 1] = np.clip((lab[:, :, 1] - 128.0) * 1.18 + 128.0, 0, 255)
    img = cv2.cvtColor(lab.astype(np.uint8), cv2.COLOR_LAB2BGR)

    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    cx, cy = W / 2.0, H / 2.0
    rad = np.sqrt(((xx - cx) / cx) ** 2 + ((yy - cy) / cy) ** 2)
    vig = np.clip(1.0 - 0.32 * np.clip(rad - 0.35, 0, None) ** 1.5, 0.45, 1.0)
    img = np.clip(img.astype(np.float32) * vig[:, :, None], 0, 255).astype(np.uint8)

    # ---------- 3) 缩放到 1800×766 ----------
    scale = TARGET_W / W
    new_w, new_h = TARGET_W, int(H * scale)
    img = cv2.resize(img, (new_w, new_h), interpolation=cv2.INTER_AREA)
    if new_h > TARGET_H:
        img = img[:TARGET_H, :]
    else:
        img = cv2.copyMakeBorder(img, 0, TARGET_H - new_h, 0, 0, cv2.BORDER_REPLICATE)

    cv2.imwrite(out, img, [int(cv2.IMWRITE_JPEG_QUALITY), 94])
    print("[OK] 输出", out, img.shape[1], "x", img.shape[0])


if __name__ == "__main__":
    main()
