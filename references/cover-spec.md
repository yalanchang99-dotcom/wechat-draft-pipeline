# 公众号封面制作规范（黑金科技风 v1）

> 母版参考：一张黑金科技风教学类封面（纯黑底 + 金属金 + 人物主视觉 + 六区块信息）。
> 本文件是可复用的模板参数，脚本见 `scripts/make_cover.py` + `scripts/make_cover_template.html`。

---

## 一、硬性规格

| 项 | 值 |
|---|---|
| 比例 | **2.35 : 1**（微信列表封面标准） |
| 主图 | 1800 × 766 PNG（2× 渲染源） |
| 微信成品 | 900 × 383 JPG，**质量 92，控制在 100KB 以内** |
| 配色 | 纯黑底 `#000` + 金属金渐变 `#FFFFFF → #FFF6D8 → #FFE294 → #FFD25C → #EDAE2E` |
| 强调金 | `#E8B84B`（线框/图标）、`#C98A18`（深金/描边）、`#FFD97A`（徽章副标题） |
| 正文白 | `#FFFFFF`；辅助灰米 `#E4D9C2` / `#C9BFA8` / `#A89C86` |
| 禁止 | 微信绿 `#07c160`、红色强调、圆角卡通风、扁平插画风 |

---

## 二、版式结构（母版六区块，自上而下）

```
┌──────────────────────────────────────────────────────────┐
│ ①主标题(白+金强调)          ⑤数据面板(右上,黑金玻璃卡)   │
│ ②金色笔刷条(黑字)                   85%                 │
│ ③第三行大字(白+金)          ┌──────────────────────┐    │
│                            │ 折线图 ↑              │    │
│ ④四图标流程条(左下)        │ 四个方法 4 个         │    │
│  ⓘ » ⓘ » ⓘ » ⓘ           │ [缩][缩][缩][缩]        │    │
│ 合上书  间隔   穿插   错题   └──────────────────────┘    │
│                                    ⑥金环徽章(右下)      │
│                                    不用多学              │
│                                    当天见效              │
└──────────────────────────────────────────────────────────┘
```

| 区块 | 位置 | 字号 | 要点 |
|---|---|---|---|
| ① 主标题 | left 52 / top 112 | 104px 白 | 强调词用金色渐变 + 深金描边 `-webkit-text-stroke:1.6px rgba(120,72,8,.55)` |
| ② 笔刷条 | left 56 / top 252 | 84px 黑 | 金色不规则路径 + `feTurbulence` 位移做毛边；文字 `rotate(-1.2deg)` |
| ③ 第三行 | left 52 / top 392 | 96px 白 / 116px 金 | 与①形成字级落差 |
| ④ 四图标条 | left 56 / top 556 | 标题 30px / 副标 19px | 金描边圆 58px，内嵌 SVG 线性图标，图标间用 `»` 连接 |
| ⑤ 数据面板 | right 16 / top 20 | 宽 376 | `rgba(8,8,8,.88)` 半透明 + 金描边 + 折线图 + 缩略图标 |
| ⑥ 金环徽章 | right 496 / top 492 | 226px 圆 | 三行：铺垫语 / 金色大字 / 白字补充 |

---

## 三、内容填充规则

- **主标题**：前半白字给主体、后半金字给冲突或钩子；金色部分不超过 4 字。
- **笔刷条**：必须是「否定式转折短句」，以逗号结尾（母版「仅制作一次，」）。常用式：`不是XX，` / `只做一次，` / `不用XX，`
- **第三行**：给出结论性短语，金字落在实词上。
- **四图标条**：必须是**正文真实存在的方法/步骤**，每项两行——第一行方法名，第二行「换掉XX」（说明替换关系）。图标用细描边 SVG，不可用 emoji。
- **数据面板**：数字必须是正文提到的真实数据（如 85% 正确率）；不可编造收益/分数。
- **金环徽章**：三行结构 = 铺垫语 + 金色大字（4 字左右，最强承诺）+ 补充语。承诺强度不超过正文可支撑的范围。

---

## 四、技术实现链路

```
ImageGen 出主视觉（人物/场景，不带任何文字）
        ↓  prep_cover_bg.py
   去水印 + 压暗左侧 + 暗角  →  images/cover/bg_clean.jpg
        ↓  make_cover.py（读 cover_spec.json）
   HTML/CSS 精确排版 → Chrome headless 截图 → OpenCV 缩放
        ↓
 cover_master.png (1800×766)  +  cover_900x383.jpg (900×383)
```

**关键约束**

1. **主视觉只用 1 次 ImageGen**（约 5–10 credits），文字/图标/徽章全部矢量渲染——AI 生图必糊中文。
2. **AI 图右下角有 "AI生成 WORKBUDDY" 内嵌水印**，必须用矩形 mask + `cv2.inpaint(..., INPAINT_NS)` 整块清除（不要用亮度阈值，会漏检）。
3. **Chrome 无头截图**必须带：`--headless=new --no-sandbox --disable-gpu --hide-scrollbars --user-data-dir=/tmp/chrome_cover_profile --force-device-scale-factor=2`。缺 `--no-sandbox` 或无独立 `--user-data-dir` 会静默不产出文件。
4. **CSS 里的 `%` 与 Python `%` 格式化冲突** → 模板与代码分离，模板用 `__TOKEN__` 占位符，代码用 `.replace()`。
5. **金色文字不能用 `text-shadow`**：`background-clip:text` + 透明填充时，父级 `text-shadow` 会从字形镂空透出黑影，把金色压成灰橄榄色。金色层必须 `text-shadow:none`，改用 `-webkit-text-stroke` 深金描边。
6. **暗角/泛光层必须置于文字之下**（`bg` → `scrim` → `vig` → `glow` → 文字），否则整体压暗标题。
7. **中文字体**：模板使用 `PingFang SC` → `Hiragino Sans GB` → `Heiti SC` 回退链；Linux 上可补 `Noto Sans CJK SC`。

---

## 五、复用方式

```bash
# 1. 准备配置（完整示例见 scripts/example_spec.json）
# 2. 生成（在项目目录下运行；相对路径按 spec 所在目录解析）
python3 scripts/make_cover.py scripts/example_spec.json
```

图标可用：`book`（书+箭头）、`clock`（时钟+循环）、`shuffle`（交叉箭头）、`pen`（笔+对勾）。
需要新图标时在 `make_cover.py` 的 `ICONS` 字典加一条 44×44 viewBox 的 SVG path。

---

## 六、发布衔接

- 封面走微信官方 API `material/add_material`（永久素材）→ 拿到 `thumb_media_id` → `draft/add`（或 `draft/update`）。
- `media/uploadimg` 只返回 url，**不能当封面**。
- 个别账号 `draft/update` 会返回 47001（参数格式问题）；遇到就先 `draft/add` 新建，再核验、删旧稿。
- 核验必须断言 `thumb_media_id 非空且等于目标素材 id`——不要用「前后两次相等」判定（`"" == ""` 是假阳性）。
- 封面 ≤2MB；900×383 JPG 质量 92 时通常 <100KB。
