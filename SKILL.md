---
name: wechat-draft-pipeline
description: 把 X/Twitter 长文或他人文章做成公众号草稿：抓全文配图、判转载改写降重、起标题、生成黑金封面、拼声明与尾图、走微信官方接口推草稿并回拉断言。用户说"发公众号/做成公众号文章/转载改写/做封面/推草稿箱"时使用。
version: 1.0.0
---

# 公众号自动出稿流水线

## 核心定位

把「一条 X 长文链接」变成「一篇进草稿箱的公众号文章」的完整 8 步流水线：
抓原文 → 判来源 → 改写降重 → 起标题 → 出黑金封面 → 拼正文 → 官方接口推草稿 → 回拉断言 → 人工发表。

- **适用**：X/Twitter Article 或他人公众号文章转载、公众号排版、黑金封面制作、草稿箱写入。
- **不适用**：从零原创写作（可直接写正文，跳过抓取与降重）、非微信平台发布、视频/音频内容。

参考文档（用到哪步读哪份）：
- `references/cover-spec.md`：黑金封面六区块参数与红线
- `references/rewrite-rules.md`：转载判定、改写规则、声明模板
- `references/title-playbook.md`：标题四步、四种结构、64 字节红线
- `references/publish-verify.md`：微信接口顺序、错误码、回拉断言
- `references/checklist.md`：发布前 12 项检查
- `scripts/`：`fetch_x.py` / `overlap.py` / `prep_cover_bg.py` / `make_cover.py` / `publish_wechat.py`

---

## 触发场景

- 「帮我发这个公众号：https://x.com/...（或别人文章链接）」
- 「把这篇文章改一下发到公众号，图片保留、文字去重」
- 「给这篇文章做一张黑金封面」/「封面按这个标准来做」
- 「把草稿推到公众号草稿箱」「检查一下草稿发对了没」

---

## 工作流

### Step 1：抓全原文

```bash
python3 scripts/fetch_x.py "https://x.com/<user>/status/<id>" --out work/
```

产出 `work/source.json`（blocks / entityMap / media_entities）与 `work/media/*.jpg`。
不是 X 文章或其他来源时，改为手工整理正文、图片到本地。**先核对字数、图数与页面一致**，表格结构要还原（不要被压平成一坨文本）。

### Step 2：判来源定路径

用 8-gram 对照原文与已有正文（若用户明确是转载，或原文已有其他号发过，直接按转载处理）：

```bash
python3 scripts/overlap.py --orig work/source.json --new draft.html
```

- **原创**：直接排版，可勾「原创并声明」。
- **转载**：走 Step 3 改写 + 保留原文声明，**不勾「原创并声明」**（撞库是内容问题，改格式救不了）。

### Step 3：改写降重（仅转载）

按 `references/rewrite-rules.md` 逐段换句式、换用词、口语化重述：
- **保留**：来源行、文末「关于本文」声明、全部图片原位、段落顺序、小节、数据表、事实与数字。
- **改写**：措辞、句式、标题、摘要；可把原文加粗改为自己的强调样式。
- **不做**：删段、合并小节、压缩成摘要、改数据、删原图。
- 每改完一轮跑 `overlap.py`：重合率 **< 25%**（实操 5%–15%）才继续；偏高就继续改措辞，不靠删内容。

### Step 4：起标题

按 `references/title-playbook.md` 四步走（通读核心主题 → 找情绪点 → 匹配结构 → 产出 3–5 条备选并自评）。
硬红线：标题 **≤ 64 字节 ≈ 21 汉字**（微信草稿接口上限），承诺必须在正文兑现，标题与摘要同步改写防撞库。

### Step 5：出黑金封面

1. 准备主视觉：用一次生图得到**不含任何文字**的横版图（如需新主视觉），跑预处理：

```bash
python3 scripts/prep_cover_bg.py <主视觉源图> images/cover/bg_clean.jpg
```

2. 写 `cover_spec.json`（六区块：`title` / `brush` / `line3` / `steps` 4 项 / `panel` / `badge`；示例见 `scripts/example_spec.json`）。
3. 生成：

```bash
python3 scripts/make_cover.py cover_spec.json
```

输出 `images/cover/<out_base>_master.png`（1800×766）与 `<out_base>_900x383.jpg`（900×383，质量 92，一般 <100KB）。
内容红线：面板数字、四步方法、徽章承诺**必须是正文真实存在的**，不得编造。

### Step 6：拼正文 HTML

按顺序拼成一份完整 HTML：
**开头来源行 → 正文（含金色重点、原文图原位）→ 「关于本文」声明块 → 文末引流尾图（永远最后一张）**。
图片 `src` 用本地相对路径即可（推送脚本会自动上传并替换）；不要留外链图片。
本地预览可用手机宽度核对排版、图序与声明位置。

### Step 7：推草稿（官方接口）

准备凭证（不写进脚本、不进仓库）：

```bash
export WECHAT_APP_ID=wx...
export WECHAT_APP_SECRET=...
```

```bash
python3 scripts/publish_wechat.py \
  --html article.html --title "标题" --digest "摘要" \
  --cover images/cover/cover_900x383.jpg \
  --media-id "<已有草稿的 media_id，可空>" \
  --need-text "本文来源" --need-text "关于本文" \
  --footer-text "资料包" --expect-images 9
```

脚本流程：token → `media/uploadimg` 上传正文本地图 → `material/add_material` 上传封面拿永久素材 id → `draft/add` 或 `draft/update` → `draft/get` 回拉断言。
错误处置见 `references/publish-verify.md`（40164 = IP 白名单/用错 appid；48001 = 个人主体不能群发）。

### Step 8：回拉断言 + 人工发表

- 只有脚本输出 `RESULT 全部断言通过` 才算推送完成；失败项逐条修复后重跑（`draft/update` 用同一 `media_id` 覆盖）。
- 后台草稿箱预览一次：标题、封面、图片、声明、尾图都在。
- 个人主体不能调 `freepublish/submit`（返回 48001），**最后一步由人在后台点发表**；转载稿**不勾「原创并声明」**。

---

## 输出格式

一次完整交付包含：

1. **成稿**：`article.html`（正文 HTML，图片用本地路径或已替换为图床地址）
2. **封面**：`images/cover/<base>_master.png`（1800×766）+ `<base>_900x383.jpg`（900×383）
3. **配置**：`cover_spec.json`
4. **核验报告**（脚本 stdout 保留），示例：

```
[OK] token
[OK] 正文图 -> https://mmbiz.qpic.cn/... (shot-01.jpg)
[OK] 封面永久素材 thumb_media_id: xxxxxxxx
[OK] draft/add 新建草稿: xxxxxxxx
[VERIFY] 标题: 每天 25 分钟出稿：一条可照做的流水线
[VERIFY] 封面匹配: True
[VERIFY] 图片数: 9 | mmbiz: 9 | 外链: 0
[VERIFY] 含 '本文来源': True
[VERIFY] 含 '关于本文': True
[VERIFY] 尾图在末: True
[RESULT] 全部断言通过
```

5. **给用户的一句话结论**：草稿已进箱 / 还需用户在后台点发布；以及需要用户做的唯一动作（如去白名单加 IP、后台人工发表）。

---

## Gotchas

1. **金色文字不能用 `text-shadow`**：`background-clip:text` + 透明填充时，父级阴影会从字形镂空透出黑影，把金属金压成灰橄榄色。金色层必须 `text-shadow:none`，改用 `-webkit-text-stroke` 深金描边。
2. **覆盖层必须在文字之下**：暗角、压暗、泛光顺序是 `bg → scrim → vig → glow → 文字`；放上面会把标题压暗。
3. **笔刷条滤镜不能挂在容器上**：`filter:url(#rough)` 只能作用在 `.brush svg` 色块上；挂在 `.brush` 容器会把里面的黑字一起扭曲、推出笔刷条。文字层加 `white-space:nowrap`。笔刷条文案 ≤4 个汉字。
4. **Chrome 无头必须带 `--no-sandbox`、独立 `--user-data-dir`、`--hide-scrollbars`、`--force-device-scale-factor=2`**；少了会静默不产出截图文件。找不到浏览器时设置 `CHROME_BIN`。
5. **AI 图右下角有水印**：用矩形 mask + `cv2.inpaint(..., INPAINT_NS)` 整块清除，不要用亮度阈值（会漏检）。
6. **主视觉只生图 1 次，中文不进生图模型**：文字、图标、数字、徽章全部 HTML/CSS 矢量渲染，AI 直接生中文必糊。
7. **CSS 的 `%` 与 Python `%` 格式化冲突**：模板与代码分离，模板用 `__TOKEN__` 占位符 + `.replace()`，别用 `%` 格式化整份 HTML。
8. **标题不是按字数，是按字节**：微信草稿接口硬上限约 64 字节（≈21 汉字）。`len(title.encode())` 复核；30 字等诉求只能当创作收束目标，不能突破接口上限。
9. **撞库不是格式问题**：原文被别人发过，整篇搬进草稿会被判「原创检测异常」。正确做法是实质改写降重（见 `references/rewrite-rules.md`），不是改排版、删格式。发表时**不勾「原创并声明」**；被拦点「申诉」，**不要绕过提示群发**。
10. **`thumb_media_id` 不能假阳性**：不要用「前后两次相等」判未变（`"" == ""` 为真）。必须断言：非空且等于本次 `material/add_material` 返回的 `media_id`。
11. **`media/uploadimg` 只返回 url，不能当封面**；封面必须走 `material/add_material?type=image` 拿永久素材 id。
12. **40164 先查两件事**：后台 IP 白名单是否加了这个出口 IP；以及 `WECHAT_APP_ID` 是否真是当前这个公众号的（多账号混用时，另一个号的 appid 与 secret 错配会表现为「白名单不对」）。
13. **48001 说明没有群发权限**：个人主体不能自动发布，只能写草稿 + 人工点发表。
