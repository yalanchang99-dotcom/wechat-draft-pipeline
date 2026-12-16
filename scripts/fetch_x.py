#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""抓取 X / Twitter 长文（Article）为结构化 JSON + 原图。

用法：
    python3 fetch_x.py https://x.com/<user>/status/<id> --out work/

输出：
    work/source.json     fxtwitter 原始响应（含 blocks / entityMap / media_entities）
    work/media/<id>.jpg  原文配图（原始大图）

只读取公开内容；不需要登录，也不需要 API Key。抓不到时检查链接是否含 Article。
"""
import argparse
import json
import os
import re
import sys
import urllib.request

UA = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)"}


def parse_url(url):
    m = re.search(r"(?:x|twitter)\.com/([^/]+)/status/(\d+)", url)
    if m:
        return m.group(1), m.group(2)
    m = re.search(r"/status/(\d+)", url)
    if m:
        return "i", m.group(1)
    raise SystemExit("无法解析链接: " + url)


def get_json(url):
    rq = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(rq, timeout=40) as r:
        return json.loads(r.read().decode())


def download(url, dst):
    rq = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(rq, timeout=90) as r, open(dst, "wb") as f:
        f.write(r.read())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("url")
    ap.add_argument("--out", default="work")
    args = ap.parse_args()
    user, sid = parse_url(args.url)

    api = "https://api.fxtwitter.com/%s/status/%s" % (user, sid)
    d = get_json(api)
    tw = d.get("tweet", {})
    art = tw.get("article")
    if not art:
        raise SystemExit("[FAIL] 这条推文不含 Article（长文）。普通推文请直接复制正文，或改用其他抓取方式。")

    os.makedirs(os.path.join(args.out, "media"), exist_ok=True)
    json.dump(d, open(os.path.join(args.out, "source.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)

    blocks = art.get("content", {}).get("blocks", [])
    medias = art.get("media_entities", []) or []
    print("[OK] 标题:", art.get("title", ""))
    print("[OK] blocks:", len(blocks), "| media:", len(medias))

    n = 0
    for m in medias:
        mi = m.get("media_info", {})
        u = mi.get("original_img_url") or mi.get("url") or ""
        if not u:
            continue
        ext = ".jpg"
        name = "media/%s%s" % (m.get("media_id"), ext)
        dst = os.path.join(args.out, name)
        if not os.path.exists(dst):
            download(u, dst)
        n += 1
        print("[OK] 图片 %d: %s  %sx%s" % (n, dst, mi.get("original_img_width", "?"), mi.get("original_img_height", "?")))
    print("[OK] 输出目录:", args.out)


if __name__ == "__main__":
    main()
