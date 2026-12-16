#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把一篇 HTML 成稿推送到微信公众号草稿箱，并回拉逐项断言。

用法：
    export WECHAT_APP_ID=wx...        # 公众号后台「设置与开发 → 基本配置」
    export WECHAT_APP_SECRET=...      # 同一页；别提交到仓库里

    python3 publish_wechat.py \
        --html article.html \
        --title "标题（≤64 字节 ≈ 21 汉字）" \
        --digest "摘要（可选）" \
        --cover images/cover/cover_900x383.jpg \
        --media-id "<已有草稿的 media_id，可选；填了就是覆盖>" \
        --need-text "本文来源" --need-text "关于本文" \
        --footer-text "AI 实战资料包" \
        --expect-images 9

做什么：
1) token → media/uploadimg 逐张上传正文里的本地图，替换成图床地址
2) material/add_material(type=image) 上传封面，拿永久素材 thumb_media_id
3) draft/add（新稿）或 draft/update（已有草稿）
4) draft/get 回拉核验：标题 / 封面 / 图片数 / 无外链 / 必含文字 / 尾图在最后一张
任何一项断言失败都以非 0 退出。
"""
import argparse
import json
import os
import re
import sys
import time
import urllib.request

BASE = "https://api.weixin.qq.com/cgi-bin"
APP_ID = os.environ.get("WECHAT_APP_ID", "").strip()
APP_SECRET = os.environ.get("WECHAT_APP_SECRET", "").strip()


def die(msg):
    print("[FAIL]", msg)
    sys.exit(1)


def api_get(url):
    with urllib.request.urlopen(url, timeout=40) as r:
        return json.loads(r.read().decode())


def api_post(url, payload):
    data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    rq = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(rq, timeout=60) as r:
        return json.loads(r.read().decode())


def upload_file(url, path, field="media"):
    boundary = "----WX" + str(int(time.time() * 1000))
    fn = os.path.basename(path)
    ctype = "image/png" if fn.lower().endswith(".png") else "image/jpeg"
    body = (("--%s\r\n" % boundary).encode()
            + ('Content-Disposition: form-data; name="%s"; filename="%s"\r\n' % (field, fn)).encode()
            + ("Content-Type: %s\r\n\r\n" % ctype).encode()
            + open(path, "rb").read()
            + ("\r\n--%s--\r\n" % boundary).encode())
    rq = urllib.request.Request(url, data=body,
                                headers={"Content-Type": "multipart/form-data; boundary=%s" % boundary})
    with urllib.request.urlopen(rq, timeout=180) as r:
        return json.loads(r.read().decode())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--html", required=True, help="正文 HTML（图片 src 用本地路径或 https 图床地址）")
    ap.add_argument("--title", required=True)
    ap.add_argument("--digest", default="")
    ap.add_argument("--author", default="")
    ap.add_argument("--cover", required=True, help="封面 JPG（900×383，≤100KB 为宜）")
    ap.add_argument("--media-id", default="", help="已有草稿 media_id；省略则新建草稿")
    ap.add_argument("--source-url", default="", help="阅读原文链接，可空")
    ap.add_argument("--comment", type=int, default=1, help="need_open_comment 0/1")
    ap.add_argument("--need-text", action="append", default=[], help="回拉正文必须包含的文字；可多次")
    ap.add_argument("--forbid-text", action="append", default=[], help="回拉正文不得包含的文字；可多次")
    ap.add_argument("--footer-text", default="", help="尾图应带的文字（用于核对尾图在最后一张）")
    ap.add_argument("--expect-images", type=int, default=0, help="期望的正文图片数；0 = 不校验数量")
    ap.add_argument("--save-back", default="", help="把回拉到的 content 另存为文件（可选）")
    args = ap.parse_args()

    if not APP_ID or not APP_SECRET:
        die("请先设置环境变量 WECHAT_APP_ID 和 WECHAT_APP_SECRET（不要写进脚本或提交到仓库）")
    if not os.path.exists(args.html):
        die("找不到 HTML 文件: " + args.html)
    if not os.path.exists(args.cover):
        die("找不到封面文件: " + args.cover)

    # 0) token
    tok = api_get("%s/token?grant_type=client_credential&appid=%s&secret=%s" % (BASE, APP_ID, APP_SECRET))
    if "access_token" not in tok:
        die("获取 token 失败: %s" % json.dumps(tok, ensure_ascii=False))
    t = tok["access_token"]
    print("[OK] token")

    # 1) 上传正文里的本地图
    content = open(args.html, encoding="utf-8").read()
    local_imgs = re.findall(r'<img[^>]+src="([^"]+)"', content)
    local_imgs = [s for s in local_imgs if not re.match(r"^(https?:|data:)", s)]
    for p in dict.fromkeys(local_imgs):
        abs_p = p if os.path.isabs(p) else os.path.join(os.getcwd(), p)
        if not os.path.exists(abs_p):
            die("正文引用了不存在的本地图: " + p)
        res = upload_file("%s/media/uploadimg?access_token=%s" % (BASE, t), abs_p)
        if "url" not in res:
            die("uploadimg 失败 %s: %s" % (p, json.dumps(res, ensure_ascii=False)))
        content = content.replace('src="%s"' % p, 'src="%s"' % res["url"])
        print("[OK] 正文图 -> %s (%s)" % (res["url"][:70], os.path.basename(p)))

    leftover = [p for p in local_imgs if 'src="%s"' % p in content]
    if leftover:
        die("正文仍有本地路径未替换: %s" % leftover)
    if not re.search(r"https?://", content):
        print("[WARN] 正文里没有任何图片 URL（如果没有图，忽略这条）")

    # 2) 封面上传为永久素材
    mat = upload_file("%s/material/add_material?access_token=%s&type=image" % (BASE, t), args.cover)
    if "media_id" not in mat:
        die("封面 add_material 失败: %s" % json.dumps(mat, ensure_ascii=False))
    cover_id = mat["media_id"]
    print("[OK] 封面永久素材 thumb_media_id:", cover_id)
    print("[INFO] 封面 URL:", mat.get("url", "")[:90])

    title_bytes = len(args.title.encode("utf-8"))
    if title_bytes > 64:
        print("[WARN] 标题 %d 字节，超过接口常见上限 64 字节（≈21 汉字），可能写入失败" % title_bytes)

    article = {
        "title": args.title,
        "author": args.author,
        "digest": args.digest,
        "content": content,
        "content_source_url": args.source_url,
        "thumb_media_id": cover_id,
        "need_open_comment": args.comment,
        "only_fans_can_comment": 0,
        "show_cover_pic": 0,
    }

    # 3) 写草稿
    if args.media_id:
        r = api_post("%s/draft/update?access_token=%s" % (BASE, t), {
            "media_id": args.media_id, "index": 0, "articles": article})
        if r.get("errcode", 0) != 0:
            die("draft/update 失败: %s" % json.dumps(r, ensure_ascii=False))
        media_id = args.media_id
        print("[OK] draft/update 覆盖草稿:", media_id)
    else:
        r = api_post("%s/draft/add?access_token=%s" % (BASE, t), {"articles": [article]})
        if r.get("errcode", 0) != 0 or not r.get("media_id"):
            die("draft/add 失败: %s" % json.dumps(r, ensure_ascii=False))
        media_id = r["media_id"]
        print("[OK] draft/add 新建草稿:", media_id)

    # 4) 回拉断言
    time.sleep(2)
    back = None
    for _ in range(12):
        got = api_post("%s/draft/get?access_token=%s" % (BASE, t), {"media_id": media_id})
        if got.get("news_item"):
            back = got["news_item"][0]
            break
        time.sleep(2)
    if not back:
        die("draft/get 回拉失败")

    c = back.get("content", "")
    if args.save_back:
        open(args.save_back, "w", encoding="utf-8").write(c)

    plain = re.sub(r"<[^>]+>", "", c)
    imgs = re.findall(r'<img[^>]*(?:data-)?src="([^"]+)"', c)
    mmbiz = len(re.findall(r"mmbiz\.qpic", c))
    ext = len(re.findall(r'(?<!data-)src="https?://(?!mmbiz)', c))
    tail_ok = True if not args.footer_text else (args.footer_text in c[-1200:])
    thumb_ok = bool(back.get("thumb_media_id")) and back.get("thumb_media_id") == cover_id

    fails = []
    if back.get("title") != args.title:
        fails.append("标题不一致")
    if not thumb_ok:
        fails.append("封面 thumb_media_id 非空且等于本次素材")
    if args.expect_images and len(imgs) != args.expect_images:
        fails.append("图片数 %d ≠ 期望 %d" % (len(imgs), args.expect_images))
    if args.expect_images and mmbiz != len(imgs):
        fails.append("存在非 mmbiz 图床图片（mmbiz %d / 总 %d）" % (mmbiz, len(imgs)))
    if ext:
        fails.append("存在外链图片 %d 个" % ext)
    for t_ in args.need_text:
        if t_ not in c:
            fails.append("缺少必需文字: %s" % t_)
    for t_ in args.forbid_text:
        if t_ in c:
            fails.append("出现禁止文字: %s" % t_)
    if not tail_ok:
        fails.append("尾图标记 %r 不在正文末尾" % args.footer_text)

    print("[VERIFY] 标题:", back.get("title"))
    print("[VERIFY] 封面匹配:", thumb_ok)
    print("[VERIFY] 图片数: %d | mmbiz: %d | 外链: %d" % (len(imgs), mmbiz, ext))
    print("[VERIFY] 可见字数:", len(re.sub(r"\s+", "", plain)))
    print("[VERIFY] 尾图在末:", tail_ok)
    for t_ in args.need_text:
        print("[VERIFY] 含 %r: %s" % (t_, t_ in c))
    print("[MEDIA_ID]", media_id)
    if fails:
        print("[RESULT] 断言未通过:")
        for f in fails:
            print("   -", f)
        sys.exit(1)
    print("[RESULT] 全部断言通过")


if __name__ == "__main__":
    main()
