#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""公众号封面生成器（黑金科技风 2.35:1）。

用法：
    python3 make_cover.py cover_spec.json

流程：读 spec → 渲染 HTML → Chrome 无头截图 → OpenCV 缩放输出两档尺寸
     （1800×766 PNG 主图 + 900×383 JPG 微信成品）。

spec 里的相对路径按 spec 文件所在目录解析；输出默认落在 spec 同级的 images/cover/。
"""
import json
import os
import shutil
import subprocess
import sys

import cv2

HERE = os.path.dirname(os.path.abspath(__file__))
TPL = os.path.join(HERE, "make_cover_template.html")
TMP_PNG = "/tmp/wechat_cover_render.png"

W, H = 1800, 766

GOLD_HI = "#FFE9A8"
GOLD = "#E8B84B"
GOLD_DEEP = "#C98A18"

# ---- 图标库：44×44 viewBox 的细描边 SVG path ----
ICONS = {
    "book": '<path d="M11 12h9a4 4 0 0 1 4 4v20a3 3 0 0 0-3-3h-10z"/>'
            '<path d="M11 12v21"/><path d="M15 12v21"/>'
            '<path d="M36 14v-8m0 0-3.5 3.5M36 6l3.5 3.5"/>',
    "clock": '<circle cx="21" cy="23" r="12"/><path d="M21 16v8l5 3"/>'
             '<path d="M9 9a15 15 0 0 1 25 1"/><path d="M34 10v6h-6"/>',
    "shuffle": '<path d="M5 12h6l15 20h8"/><path d="M5 32h6l4-5"/>'
               '<path d="M23 17l4-5h7"/><path d="M31 8l3.5 4L31 16"/>'
               '<path d="M14 22h-3M26 22h3"/>',
    "pen": '<path d="M11 33l-1.5 5 5-1.5L32 19l-3.5-3.5z"/><path d="M26 13.5l3.5 3.5"/>'
           '<path d="M28 29l3 3 8-9"/>',
    "target": '<circle cx="22" cy="22" r="13"/><circle cx="22" cy="22" r="6"/>'
              '<path d="M22 4v6M22 34v6M4 22h6M34 22h6"/>',
    "gauge": '<path d="M8 30a15 15 0 1 1 28 0"/><path d="M22 30l8-9"/>'
             '<circle cx="22" cy="30" r="2.4"/>',
    "layers": '<path d="M22 6l16 8-16 8-16-8z"/><path d="M6 22l16 8 16-8"/>'
              '<path d="M6 30l16 8 16-8"/>',
    "chart": '<path d="M8 36V8"/><path d="M8 36h28"/>'
             '<path d="M13 30l7-9 6 5 9-13"/>',
    "arrow": '<path d="M8 34L20 20l7 6 12-14"/><path d="M30 12h9v9"/>',
    "bulb": '<path d="M22 6a12 12 0 0 1 7 21.5V33H15v-5.5A12 12 0 0 1 22 6z"/>'
            '<path d="M17 37h10"/>',
}


def icon_svg(key, color="E8B84B", w="2.1"):
    if key not in ICONS:
        raise SystemExit("[FAIL] 未知图标: %s，可用: %s" % (key, ", ".join(ICONS)))
    return ('<svg viewBox="0 0 44 44" fill="none" stroke="#%s" stroke-width="%s" '
            'stroke-linecap="round" stroke-linejoin="round">%s</svg>' % (color, w, ICONS[key]))


def resolve_bg(spec, spec_path):
    """bg 字段支持绝对路径与相对 [spec 所在目录] 的路径；缺省用 spec 同级的 images/cover/bg_clean.jpg。"""
    raw = spec.get("bg", "images/cover/bg_clean.jpg")
    if os.path.isabs(raw):
        bg = raw
    else:
        bg = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(spec_path)), raw))
    if not os.path.exists(bg):
        raise SystemExit(
            "[FAIL] 找不到背景图: %s\n"
            "       请先用 prep_cover_bg.py 处理一张主视觉，或在 cover_spec.json 里用 \"bg\" 指向它。" % bg)
    return bg


def build_html(spec, out_html, spec_path):
    steps = spec.get("steps") or []
    if len(steps) != 4:
        raise SystemExit("[FAIL] steps 必须正好 4 项（四图标流程条），当前 %d 项" % len(steps))

    step_html = []
    for i, s in enumerate(steps):
        step_html.append(
            '<div class="step">'
            '<div class="ico">%s</div>'
            '<div class="st">%s</div>'
            '<div class="ss">%s</div>'
            '</div>' % (icon_svg(s.get("icon", "book")), s["title"], s.get("sub", "")))
        if i < len(steps) - 1:
            step_html.append('<div class="chev">&raquo;</div>')

    thumbs = "".join('<div class="th">%s</div>' % icon_svg(s.get("icon", "book")) for s in steps)

    p = spec.get("panel", {})
    b = spec.get("badge", {})
    t = spec.get("title", {})
    l3 = spec.get("line3", {})

    repl = {
        "__W__": str(W), "__H__": str(H),
        "__BG__": "file://" + resolve_bg(spec, spec_path),
        "__GOLD_HI__": GOLD_HI, "__GOLD__": GOLD, "__GOLD_DEEP__": GOLD_DEEP,
        "__L1W__": t.get("white", ""), "__L1G__": t.get("gold", ""),
        "__BRUSH__": spec.get("brush", ""),
        "__L3W__": l3.get("white", ""), "__L3G__": l3.get("gold", ""),
        "__FLOW__": "".join(step_html),
        "__THUMBS__": thumbs,
        "__P_LAB__": p.get("label", ""), "__P_SUB__": p.get("sub", ""),
        "__P_NUM__": p.get("num", ""), "__P_NUM_SUF__": p.get("num_suffix", ""),
        "__P_UP__": p.get("up", ""),
        "__P_L2__": p.get("label2", ""), "__P_V2__": p.get("value2", ""),
        "__P_V2EM__": p.get("value2_note", ""),
        "__P_TH__": p.get("thumb_label", ""),
        "__SPARK__": "block" if p.get("spark", True) else "none",
        "__SPARK_LABEL__": p.get("spark_label", ""),
        "__B1__": b.get("l1", ""), "__B2__": b.get("l2", ""), "__B3__": b.get("l3", ""),
    }

    html = open(TPL, encoding="utf-8").read()
    for k, v in repl.items():
        html = html.replace(k, str(v))
    with open(out_html, "w", encoding="utf-8") as f:
        f.write(html)
    return out_html


def find_chrome():
    """按 CHROME_BIN、常见安装路径、PATH 顺序找 Chrome/Chromium。"""
    cands = [os.environ.get("CHROME_BIN", "").strip()]
    cands += [
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
        "/Applications/Chromium.app/Contents/MacOS/Chromium",
        "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    ]
    for n in ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "msedge"):
        p = shutil.which(n)
        if p:
            cands.append(p)
    for c in cands:
        if c and os.path.exists(c):
            return c
    raise SystemExit("[FAIL] 找不到 Chrome/Chromium。请设置环境变量 CHROME_BIN 指向浏览器可执行文件。")


def render(html_path, out_png):
    chrome = find_chrome()
    if os.path.exists(out_png):
        os.remove(out_png)
    cmd = [chrome, "--headless=new", "--no-sandbox", "--disable-gpu",
           "--disable-dev-shm-usage", "--hide-scrollbars",
           "--user-data-dir=/tmp/chrome_cover_profile",
           "--force-device-scale-factor=2",
           "--window-size=%d,%d" % (W, H),
           "--screenshot=" + out_png,
           "file://" + os.path.abspath(html_path)]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=180)
    if not os.path.exists(out_png):
        sys.stderr.write((r.stderr or "")[-1500:])
        raise SystemExit("[FAIL] Chrome 渲染失败（通常：缺少 --no-sandbox / 未给独立 --user-data-dir / 浏览器路径不对）")


def postprocess(spec, spec_path):
    base = spec.get("out_base", "cover")
    out_dir = spec.get("out_dir", "images/cover")
    if not os.path.isabs(out_dir):
        out_dir = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(spec_path)), out_dir))
    os.makedirs(out_dir, exist_ok=True)

    img = cv2.imread(TMP_PNG)
    if img is None:
        raise SystemExit("[FAIL] 读入渲染图失败")
    img = cv2.resize(img, (W, H), interpolation=cv2.INTER_AREA)

    png = os.path.join(out_dir, base + "_master.png")
    jpg = os.path.join(out_dir, base + "_900x383.jpg")
    cv2.imwrite(png, img, [int(cv2.IMWRITE_PNG_COMPRESSION), 6])
    small = cv2.resize(img, (900, 383), interpolation=cv2.INTER_AREA)
    cv2.imwrite(jpg, small, [int(cv2.IMWRITE_JPEG_QUALITY), 92])
    print("[OK]", png, os.path.getsize(png) // 1024, "KB")
    print("[OK]", jpg, os.path.getsize(jpg) // 1024, "KB")
    return png, jpg


def main():
    spec_path = sys.argv[1] if len(sys.argv) > 1 else "cover_spec.json"
    spec = json.load(open(spec_path, encoding="utf-8"))
    html_out = os.path.join(os.path.dirname(os.path.abspath(spec_path)), "cover.html")
    build_html(spec, html_out, spec_path)
    print("[OK] HTML:", html_out)
    render(html_out, TMP_PNG)
    print("[OK] 渲染完成")
    postprocess(spec, spec_path)


if __name__ == "__main__":
    main()
