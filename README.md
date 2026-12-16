# 公众号自动出稿流水线（Skill）

把「一条 X 长文链接」变成「一篇进公众号草稿箱的文章」的完整流程，封装为可复用的 Agent Skill。

**8 步走完**：抓原文 → 判来源 → 改写降重 → 起标题 → 黑金封面 → 拼正文 HTML → 微信官方接口推草稿 → 回拉断言 → 人工发表。

## 能力范围

| 能力 | 说明 |
|---|---|
| 抓原文 | X / Twitter Article → 结构化 JSON + 原图（fxtwitter 公开接口，无需 Key） |
| 改写降重 | 8-gram 重合率量化；保留全部图片、数据、结构，只改措辞；目标 <25%（实操 5%–15%） |
| 起标题 | 四步流程 + 四种爆款结构 + 64 字节硬红线 |
| 黑金封面 | 2.35:1，1800×766 主图 + 900×383 微信成品；HTML/CSS 矢量排版 + Chrome 无头截图，中文零糊 |
| 推草稿 | 微信官方接口：token → 正文图 `media/uploadimg` → 封面 `material/add_material` → `draft/add\|update` |
| 回拉断言 | `draft/get` 逐项核验：标题、封面、图片数、外链、必含文字、尾图位置 |

## 安装

```bash
# 1) 拷贝到 WorkBuddy / Claude 技能目录
cp -r wechat-draft-pipeline ~/.workbuddy/skills/

# 2) 依赖（Python 3.9+）
pip3 install -r requirements.txt

# 3) 浏览器：需要本机 Chrome / Chromium（找不到时 export CHROME_BIN=/path/to/chrome）
```

## 凭证（不要提交到仓库）

```bash
export WECHAT_APP_ID=wx...
export WECHAT_APP_SECRET=...
```

公众号后台「设置与开发 → 基本配置」拿 AppID / AppSecret，并把**当前出口 IP** 加进 IP 白名单。
个人主体账号只能写草稿（`freepublish/submit` 返回 48001），**发表由人在后台点**。

## 快速开始

```bash
# 1. 抓原文
python3 scripts/fetch_x.py "https://x.com/user/status/123" --out work/

# 2. 封面：准备主视觉后（生图得一张无文字横图）
python3 scripts/prep_cover_bg.py work/bg_raw.jpg images/cover/bg_clean.jpg
python3 scripts/make_cover.py scripts/example_spec.json

# 3. 推送并回拉断言
python3 scripts/publish_wechat.py \
  --html article.html --title "标题" --digest "摘要" \
  --cover images/cover/cover_900x383.jpg \
  --need-text "本文来源" --need-text "关于本文" --expect-images 9
```

## 目录结构

```
wechat-draft-pipeline/
├── SKILL.md                      # 技能主文件（工作流 + Gotchas）
├── README.md
├── requirements.txt
├── LICENSE
├── references/
│   ├── cover-spec.md             # 黑金封面六区块参数与内容红线
│   ├── rewrite-rules.md          # 转载改写规则 + 声明模板
│   ├── title-playbook.md         # 标题四步 / 四结构 / 字节红线
│   ├── publish-verify.md         # 微信接口顺序 / 错误码 / 断言
│   └── checklist.md              # 发布前 12 项检查
└── scripts/
    ├── fetch_x.py                # 抓 X Article
    ├── overlap.py                # 8-gram 重合率
    ├── prep_cover_bg.py          # 主视觉去水印 + 压暗 + 裁切
    ├── make_cover.py             # 封面生成（读 spec → HTML → 截图 → 两档输出）
    ├── make_cover_template.html  # 封面六区块模板（__TOKEN__ 占位）
    ├── publish_wechat.py         # 推草稿 + 回拉断言
    └── example_spec.json         # 封面配置示例
```

## 设计要点

- **中文不进生图模型**：主视觉只生图 1 次，文字 / 图标 / 数字 / 徽章全部 HTML/CSS 矢量渲染。
- **先判来源再动笔**：转载与原创走两条路；撞库是内容问题，不是排版问题。
- **不认"成功"提示，只认回拉结果**：任何一项断言失败即视为未完成。
- **三处必须人工**：审稿改稿、起标题（可让 AI 出备选但由人定稿）、后台点发表。

## License

MIT
