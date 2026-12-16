# 推送与回拉核验（微信公众号官方接口）

发布通道只有一个：**微信公众平台官方接口**（`https://api.weixin.qq.com/cgi-bin`）。
不接第三方建稿连接器。脚本：`scripts/publish_wechat.py`。

## 一、准备

1. 公众号后台「设置与开发 → 基本配置」拿到 **AppID**、**AppSecret**。
2. 同一页找到 **IP 白名单**，把**本机当前出口 IP** 加进去并保存（改完立刻生效，但见下方 Gotchas）。
3. 环境变量（不要写进脚本，不要提交仓库）：

```bash
export WECHAT_APP_ID=wx...
export WECHAT_APP_SECRET=...
```

4. 草稿 API 需要账号有草稿/素材写权限；个人订阅号可以用草稿箱接口。

## 二、接口顺序

| 步骤 | 接口 | 作用 | 关键点 |
|---|---|---|---|
| 1 | `GET /token?grant_type=client_credential&appid=&secret=` | 换取 access_token | 失败先看 errcode 40164 |
| 2 | `POST /media/uploadimg` | 正文图上传到 mmbiz 图床 | 返回 `url`；单张 ≤1MB；**不能当封面** |
| 3 | `POST /material/add_material?type=image` | 封面转永久素材 | 返回 `media_id`，这就是 `thumb_media_id` |
| 4 | `POST /draft/add` 或 `/draft/update` | 新建草稿 / 覆盖已有草稿 | `update` 需 `media_id`；`add` 返回新 id |
| 5 | `POST /draft/get` | 回拉草稿内容 | 必须逐项断言，不认接口的「成功」提示 |

字段要点（`articles` 对象）：
`title`、`author`、`digest`、`content`（HTML）、`content_source_url`、`thumb_media_id`、`need_open_comment`、`only_fans_can_comment`、`show_cover_pic`。

## 三、回拉断言清单（断一项即未完成）

- [ ] `title` 与提交的一致
- [ ] `thumb_media_id` **非空**且**等于本次封面的永久素材 id**（不要用「前后两次相等」判未变：`"" == ""` 是假阳性）
- [ ] 图片总数 = 期望值（含文末尾图）
- [ ] 所有 `<img>` 都是 `mmbiz.qpic` 图床地址；外链图片（非 mmbiz 的 `https://`）为 0
- [ ] 正文包含必须保留的文字（转载稿：来源行、声明块；用户约定模块）
- [ ] 正文不含禁止出现的文字（如已要求去除的声明或作者信息）
- [ ] 尾图 / 固定模块在正文最后（用特征文字检查 content 末尾 1200 字符）
- [ ] 字数 / 金色重点数符合预期（用于对照降重或格式要求）

`publish_wechat.py` 已内置以上大部分断言，参数：
`--expect-images`、`--need-text`（可多次）、`--forbid-text`（可多次）、`--footer-text`。

## 四、常见错误码与处置

| 现象 | 原因 | 处置 |
|---|---|---|
| `40164 invalid ip x.x.x.x not in whitelist` | 出口 IP 不在白名单，或**用错了公众号的 appid** | ① 确认后台白名单加了报错里的 IP；② 若同时管多个公众号，确认 `WECHAT_APP_ID` 是当前这个号的（不同号的 secret 不能混用） |
| `48001 api unauthorized`（`freepublish/submit` 等） | 个人主体没有群发/发布权限 | 只能写草稿，**最后一步在后台人工点发表** |
| `40001` / `40125` invalid credential | AppSecret 错 | 后台重置或重新复制，注意别带空格 |
| `47001` 数据格式错误 | 个别账号 `draft/update` 参数兼容问题 | 改用 `draft/add` 新建草稿，再回拉核验、删旧稿 |
| `45009` reach max api daily quota | 当日接口配额用尽 | 次日再试，或减少反复重试 |
| 正文图片在手机不显示 | 直接引用了 `mmbiz` 图床但带 Referer 限制 / 未上传 | 全部图走 `media/uploadimg` 换成图床地址再写入正文 |
| 原创检测异常（撞库） | 与已发表内容重复度过高 | 做实质降重（见 `rewrite-rules.md`）；必要时点「申诉」，**不要绕过提示群发** |

## 五、发表前

- 页面预览一次：标题、封面、九宫格图、声明、尾图都在
- 转载 / 改写稿：**不勾「原创并声明」**
- 个人主体：脚本只负责进草稿箱，发表由人在后台点
