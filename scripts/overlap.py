#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""8-gram 查重重合率：对比「原文」与「改写稿」。

用法：
    python3 overlap.py --orig source.json --new article.html
    python3 overlap.py --orig orig.txt --new new.html

说明：
- 8-gram = 去空白后的连续 8 字片段集合，看原文字面片段有多少比例出现在新稿里。
- 经验阈值：< 25% 才算实质改写（实操 5%–15%）；> 35% 易触发平台查重，应继续改措辞。
- 只改写措辞、不删内容时，重合率通常落在 5%–10%；若靠删段落达标，方法就是错的。
"""
import argparse
import html as _html
import json
import re
import sys

TAG_RE = re.compile(r"<[^>]+>")


def html_to_text(s):
    return re.sub(r"\s+", "", _html.unescape(TAG_RE.sub("", s)))


def from_source_json(path):
    d = json.load(open(path, encoding="utf-8"))
    # 兼容 fxtwitter 的 tweet.article.content.blocks 结构
    blocks = (d.get("tweet", {}).get("article", {}).get("content", {}).get("blocks")
              or d.get("blocks") or [])
    parts = []
    for b in blocks:
        if not isinstance(b, dict):
            continue
        if b.get("type") == "atomic":
            continue
        t = b.get("text", "")
        if t:
            parts.append(_html.unescape(TAG_RE.sub("", t)))
    return re.sub(r"\s+", "", "".join(parts))


def load_text(path):
    raw = open(path, encoding="utf-8", errors="ignore").read()
    if path.lower().endswith(".json"):
        return from_source_json(path)
    if path.lower().endswith((".html", ".htm")):
        return html_to_text(raw)
    return re.sub(r"\s+", "", raw)


def grams(s, n):
    return {s[i:i + n] for i in range(len(s) - n + 1)}


def overlap(orig, new, n=8):
    go, gn = grams(orig, n), grams(new, n)
    if not go:
        return 0.0, 0, 0
    hit = len(go & gn)
    return 100.0 * hit / len(go), hit, len(go)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--orig", required=True, help="原文 source.json 或纯文本")
    ap.add_argument("--new", required=True, help="改写稿 HTML 或纯文本")
    ap.add_argument("--n", type=int, default=8)
    args = ap.parse_args()

    orig = load_text(args.orig)
    new = load_text(args.new)
    pct, hit, total = overlap(orig, new, args.n)
    print("原文字数: %d | 新稿字数: %d | 比例: %.0f%%" % (len(orig), len(new), 100.0 * len(new) / max(1, len(orig))))
    print("%d-gram 重合率: %.1f%%（%d / %d）" % (args.n, pct, hit, total))
    print("判定:", "通过（<25%）" if pct < 25 else "偏高，继续改写措辞（不要靠删内容）")
    sys.exit(0 if pct < 25 else 2)


if __name__ == "__main__":
    main()
