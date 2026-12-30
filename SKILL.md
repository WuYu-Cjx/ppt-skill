---
name: "ppt-skill"
version: "1.4.0"
display_name: "隙光 SEAM · 演示文稿技能"
display_name_en: "SEAM · Monochrome Presentation Skill"
description: "用原创黑白灰主题「隙光 SEAM」制作高级简约的演示文稿，交付单文件 HTML（正常翻页 + 共享元素连续补间）或 PowerPoint .pptx（原生“平滑 / Morph”换页）。需要配图时按图版规范裁剪、转灰阶、加发丝线细框。当用户要求做 PPT、幻灯片、演示文稿、deck、汇报、路演、提案、课程或主题分享时使用。开始创作前必须先询问用户要 HTML 还是 PPTX。"
description_zh: "用原创黑白灰主题「隙光 SEAM」制作高级简约的演示文稿，交付单文件 HTML（正常翻页 + 共享元素连续补间）或 PowerPoint .pptx（原生“平滑 / Morph”换页）。需要配图时按图版规范裁剪、转灰阶、加发丝线细框。当用户要求做 PPT、幻灯片、演示文稿、deck、汇报、路演、提案、课程或主题分享时使用。开始创作前必须先询问用户要 HTML 还是 PPTX。"
description_en: "Build minimalist monochrome presentations with the original SEAM theme. Deliver a single-file HTML deck (normal page turns with shared-element continuity) or a native PowerPoint .pptx (Morph transitions), with photos cropped, desaturated and framed to the image-plate spec. Use for slides, decks, pitches, proposals or talks. Always ask first whether the user wants HTML or PPTX."
author: "隙光 SEAM"
examples_zh: ["用隙光主题做一份 10 页的产品发布会演示，交付 HTML", "把这份季度汇报做成 PPTX，黑白灰极简风", "给这页配一张图，帮我裁剪、转灰阶、加细边框"]
examples_en: ["Build a 10-slide product launch deck with the SEAM theme as HTML", "Turn this quarterly report into a minimalist black-and-white PPTX", "Add a photo to this page, cropped, desaturated and framed with a hairline border"]
---

# 隙光 SEAM · 演示文稿技能

一套自带的主题包与两个构建器：同一份 `deck.json`（内容 + 版式），可以产出单文件 HTML 或原生 PPTX。
所有页面只有黑、白、灰，不放任何装饰图形或色块：层级只由字号、字重、留白与发丝线建立。需要照片或截图时，它们只能进入 `image` 图版页，并统一裁切、转灰阶、装进 1px 发丝线细框。没有外部字体、图标、模板或网络请求。

## 第一步：先问交付格式（不可跳过）

收到任何演示需求后，**先提问，再动手**。不要替用户默认，也不要先写内容再问。

用提问工具给出三个选项：

| 选项 | 说明 |
| --- | --- |
| **HTML（推荐）** | 单个 `.html` 文件，双击即开；正常翻页，相邻页的同名元素从旧位置滑到新位置，其余元素原地淡入淡出；键盘与触屏可翻页。适合投屏、分享、发链接。 |
| **PPTX** | 原生 `.pptx`；相邻页共享同名对象，切页时由 PowerPoint「平滑 / Morph」完成连续过渡（需要 PowerPoint 2019/365 或新版 WPS；旧版本自动降级为淡入）。适合需要二次编辑的场合。 |
| **两者都要** | 同一份 `deck.json` 构建两次，内容与版式完全一致，区别只在动画机制。 |

用户明确回答之前，不写 `deck.json`、不生成文件。用户如果已经在上一轮说明了格式，直接沿用，不再追问。

## 工作流程

1. **确认格式**（见上）。
2. **定大纲**：问清受众、场合、时长（或页数上限）。按 `references/content-guide.md` 把内容拆成「一页一个结论」。不编造数据；用户没给的数据留占位并明确标注。
3. **写 `deck.json`**：从 `templates/showcase.json`（15 页，13 种版式全覆盖）或 `templates/starter.json`（10 页起稿模板）复制。字段规范见 `references/layout-schema.md`。
4. **配图（可选）**：只有照片 / 截图本身就是内容时才加图版。先按下方「图片：先处理，再上页」裁切、转灰阶、压到 600KB 内，再填入 `image` 版式。
5. **校验**：`python scripts/validate_deck.py -i deck.json`，按报错逐条改到通过。不要绕过校验器。
6. **构建**：
   - HTML：`python scripts/build_html.py -i deck.json -o out/deck.html`
   - PPTX：`python scripts/build_pptx.py -i deck.json -o out/deck.pptx`
   - 产物默认放当前工作目录的 `out/`，文件名用主题或用户给的名字。
7. **自检与交付**：HTML 至少用无头浏览器抽查封面、目录、一个内容页、图版页（如有）、收尾；PPTX 用 PowerPoint 打开确认文件完整。汇报时写明：页数、所选格式、动画机制、文件路径与体积。

## 主题包

- 位置：`themes/mono-seam/`，三个文件缺一不可：`theme.json`（令牌与规则）、`theme.css`（HTML 版式）、`deck.js`（翻页与交互）。
- **不要**在请求里临时改颜色、字体或字号。需要调整观感时改 `theme.json` + `theme.css` + `build_pptx.py` 三处，并核对对比度。
- 新增主题：在 `themes/` 下建新目录，提供同构的三个文件，`deck.json` 的 `"theme"` 指向新 id 即可。`build_pptx.py` 的形状绘制与主题弱相关，沿用默认。
- 主题细节见 `references/theme-spec.md`。

## 十三种版式

| `type` | 用途 | 默认色调 | 关键限制 |
| --- | --- | --- | --- |
| `cover` | 封面，`align`: `left`（默认）或 `center` | 深色 | title ≤17、eyebrow ≤34、latin ≤38、subtitle ≤52；meta ≤3 项 |
| `toc` | 目录 | 浅色 | 2–6 项；title ≤6、lead ≤42、item.title ≤12、desc ≤26 |
| `section` | 章节隔页 | 深色 | no ≤2、title ≤17、body ≤48 |
| `statement` | 一句核心判断，大字停顿 | 浅色 | text ≤54、support ≤58、note ≤22 |
| `points` | 2–4 列并列要点 | 浅色 | 有 lead 时 title ≤13；item.title ≤12、body ≤64 |
| `metrics` | 2–3 个关键数字 + 横向条形图 | 深色 | value ≤8、label ≤16；bars 2–5 条 |
| `compare` | 左右对照（右栏细线框收束） | 浅色 | 每侧 points 2–4 条；kicker ≤20、title ≤14、point ≤30 |
| `split` | 判断段 + 依据列表 | 浅色 | body ≤76；points ≤3、每条 ≤18 |
| `image` | 图版：单张照片或截图（裁切 + 灰阶 + 细框） | 浅色 | 每页 1 张；eyebrow ≤28；image.src 为本地文件、alt ≤60、caption ≤56；ratio / focus 见图片规则 |
| `quote` | 引语，唯一允许居中的内页 | 深色 | quote ≤58、source ≤40 |
| `table` | 2–4 列、1–6 行表格 | 浅色 | 表头 ≤10、单元格 ≤24；`widths` 为正数、和为 1 |
| `timeline` | 3–4 步横向时间线 | 浅色 | step.title ≤9、step.body ≤36（建议手动换行成两行） |
| `closing` | 收尾，与封面呼应 | 深色 | title ≤15、subtitle ≤48、latin ≤36 |

长度上限按「全角字宽」估算：1 个汉字 = 1，1 个拉丁字母 / 数字 ≈ 0.54。单页正文里的 `\n` 是强制换行。
每页可加 `tone`（`light` / `dark`）覆盖默认色调；非封面页可加 `source` 作为页脚左侧来源，≤56。

## 图片：先处理，再上页（硬规则）

默认不放图。只有照片或截图本身就是内容时，才启用 `image` 图版页：一页一张，安静地当内容，不当装饰。

- **只进图版**：图片只能出现在 `image` 版式；其余十二种版式一律纯文字。不做多图墙、不做背景大图、不做右对齐拼贴、不在文字页角落塞小图。
- **先裁剪**：`ratio` 从 `3:2`（默认）/ `16:9` / `4:3` / `1:1` / `21:9` / `4:5` / `3:4` / `2:3` 中选一个；`focus` 用 `center`（默认）/ `top` / `bottom` / `left` / `right` 指定保留哪一侧。HTML 与 PPTX 两端都按 cover 铺满画框：不留白边、不拉伸变形、不把整张图缩小塞进去。
- **统一灰阶**：本主题只允许黑白灰。构建器会自动把图转灰阶并轻微提对比（HTML 用 CSS filter，PPTX 用 `a:grayscl`），原图不必手动去色；不要加彩色蒙版、双色调或额外滤镜。
- **修好边框**：每张图都由版式装进「12px 纸面留边 + 1px 发丝线外框」——浅色页纸白留边、深色页墨黑留边，发丝线自动换反白。禁止圆角、阴影、粗描边、贴纸式白边或在图上叠字。
- **压到轻量**：短边 ≥600px，单张 ≤600KB，全部图片合计 ≤4MB（HTML 单文件会内嵌，太大翻页就卡）。素材超标先跑 `python scripts/prep_image.py -i 原图 -o assets/plate.jpg --ratio 3:2 --width 1600`：它裁到目标比例、转灰阶、缩到 1600px 宽、去掉 EXIF 并压成 JPEG（需要本机有 Pillow；构建器本身不需要）。
- **写清图注**：`alt` 必填（≤60，描述画面事实，供读屏）；`caption` ≤56，写「图版编号 + 这张图说明了什么」，不写「美丽的图片」这类空话；需要署名或来源时写到本页 `source`。
- **禁止**：图库、品牌 Logo、带水印或来源不明的图片；裁掉主体或拉伸变形的裁切；带 EXIF 旋转标记的原图（校验直接报错，先跑 `prep_image.py` 重导）；外链 URL（只接受本地文件，构建时内嵌）。
- 图片版权由用户负责；用户没给图就不要自行从网上抓图，宁可保持纯文字版式。

## 版面与对齐

- 画幅 1600×900（16:9）。PPTX 页面 13.333in × 7.5in，`1px = 0.6pt = 7620 EMU`。
- 左右安全边距 104px，内容宽 1392px；封面居中时用 140px 边距。所有内页左对齐，只有 `quote` 居中。
- 封面：`align: left` 时文字全部左对齐；`align: center` 时标题、副题、meta 全部居中。两种模式都不放图形，只有文字。
- 图版：图框固定左下基线 (104, 140)，高 592px、宽 = 592 × 比例，外框含 12px 留边与 1px 发丝线；图注在 (104, 752)，与左基线对齐，压在页脚线（y=818）之上。`3:2` 是默认比例，横图优先；竖图只在内容确实需要时用，右侧留白不补东西。
- 一份演示建议 8–20 页，硬上限 60 页。页序惯例：封面 → 目录 → 章节 → 内容 → 收尾；`section` 之后紧跟属于它的内容页；图版页放在 `split` 或 `quote` 前后，作为呼吸与证据。

## 一镜到底的动效：正常翻页 + 共享元素补间

**原则**：不做镜头推拉、不做缩放、不做逐项入场动画。每次换页就是一次正常翻页：新旧两页叠放，**有对应关系的元素**从旧位置连续滑到新位置，其余元素原地淡入淡出，约 0.6–0.7 秒完成。两端使用同一套角色名，所以关联关系在 HTML 与 PPTX 中完全一致。

- **什么算「有关联」**：同一个元素角色在相邻两页都出现。HTML 里是带相同 `data-k` 的元素，PPTX 里是带相同 `!!` 名字的形状（`!!BG_Backdrop`、`!!Eyebrow`、`!!Page_Title`、`!!Hero_Title`、`!!Hero_Latin`、`!!Hero_Subtitle`、`!!Meta_*`、`!!Folio_Rule`、`!!Folio_Left`、`!!Folio_Right`、`!!Section_No`、`!!Section_Body`、`!!Points_Lead`、`!!TOC_Lead`、`!!TOC_n_Row`、`!!CmpL_*`、`!!Compare_Panel`、`!!Split_Body`、`!!Split_Row_n`、`!!Plate_Figure`、`!!Plate_Caption`、`!!Quote_*`、`!!Table_*`、`!!TL_*` 等）。页面里没有同名角色的元素只淡入淡出。
- **HTML**：`themes/mono-seam/deck.js`。翻页前记录旧页每个 `data-k` 的屏幕位置；切页后把新页同名元素用 `translate` 从旧位置滑到新位置并淡入（640ms，`cubic-bezier(0.22, 0.61, 0.36, 1)`），旧页元素原地淡出，背景用独立的 `.slide-bg` 层淡变；没有共同角色的两页就是一次普通的交叠淡入淡出。所有页面叠放在同一位置，没有水平展廊、没有摄影机。
- **PPTX**：每页换页是 `mc:AlternateContent` 里的原生 `p159:morph option="byObject"`（700ms；旧版本回退为 `p:fade`）。`build_pptx.py` 给所有形状加 `!!` 前缀，PowerPoint 只对相邻页同名形状做补间（位置、尺寸、颜色），其余原地淡入淡出。`--transition-ms 0` 可彻底关闭转场。
- **新增元素**：如果希望某个新元素在翻页时连续，HTML 写 `data-k="Your_Role"`，PPTX 里用同一个名字 `sb.text("Your_Role", …)`；不同元素不要复用同一个名字，否则会被误配对。
- **克制动效**：尊重 `prefers-reduced-motion`；`?motion=off` 或按 `M` 改为直接切换；`?still=1` 同时关闭动效与 HUD。交付时告诉用户：PPTX 的平滑换页需要在幻灯片放映中查看。

## 交互与无障碍

- 键盘：`→ ↓ PageDown 空格` 下一页；`← ↑ PageUp` 上一页；`Home` `End` 首尾；`M` 开关动效；`F` 全屏；`Esc` 退出全屏。
- 滚轮与触屏滑动翻页；底部 HUD 提供进度、上/下页与全屏按钮，2.8 秒自动隐藏；`aria-live` 播报当前页。
- 每页是带 `aria-label` 的 `role="group"`，非当前页 `inert`；`?still=1` 关闭所有动效与 HUD，`?slide=7` 或 `#7` 直达第 7 页，`?motion=off` 关闭动效但保留导航。
- 纯文本对比度：浅色页 17.71:1 / 6.17:1，深色页 19.67:1 / 8.31:1，均高于 WCAG AA。

## 原创与版权红线

- 本技能全部代码、主题、图形与模板文案均为原创；`templates/assets/plate-light.jpg` 是程序生成的原创灰阶图，不是外部素材。**不要**向技能目录或产物中加入任何第三方模板、图标、图片、字体文件、代码片段或网络引用。
- HTML 产物是单文件：不引用 CDN、不加载网络字体、不发任何请求；图版照片以 data URI 内嵌在文件里。PPTX 只写系统字体名（`Arial` / `Microsoft YaHei` / `Consolas` / `STSong`），图片只写入 `ppt/media/`。
- 不模仿任何品牌的标识、版式或界面；不复制任何第三方设计指南的正文、截图或示例。
- 遵循的是通用的界面设计原则：清晰层级、克制配色、系统字体、可读对比度、可选动效、键盘可达；图片一律裁切、灰阶、装发丝线框，也属于同一套版面秩序。映射说明见 `references/design-principles.md`。
- 用户提供的数据、文案与图片由其负责；不要编造来源、客户名、统计口径，不要自行从网上抓配图。

## 体积预算

技能整体在**压缩后和解压后都必须小于 3MB**。当前不含字体文件与第三方图片（示例图版约 20KB），余量很大。加素材前先跑：

```bash
python scripts/check_size.py                          # 仅测量
python scripts/check_size.py --zip ../dist/ppt-skill.zip   # 同时打包
```

`__pycache__`、`qa/`、`dist/` 不会进入压缩包。不要把截图、Chrome 缓存或 `qa/` 产物放进 `ppt-skill/`。用户 deck 的图片属于用户项目，只进入构建产物，不进技能目录。

## 文件结构

```
ppt-skill/
├── SKILL.md                      本文件
├── README.md  README.en.md  README.zh-TW.md   安装、命令、示例（简中 / 英 / 繁中）
├── LICENSE                       MIT 许可
├── assets/logo.png               技能图标
├── scripts/
│   ├── deck_core.py              加载、文本工具、图片元数据、校验器
│   ├── build_html.py             → 单文件 HTML
│   ├── build_pptx.py             → PPTX 版式绘制
│   ├── pptx_writer.py            纯标准库 OOXML 写入器
│   ├── prep_image.py             可选：图版素材裁切 / 转灰 / 压缩（需 Pillow）
│   ├── validate_deck.py          仅校验 deck.json
│   ├── check_size.py             体积检查与打包
│   └── pack_market.py            同时产出 WorkBuddy 与 SkillHub 两个市场包
├── themes/mono-seam/
│   ├── theme.json  theme.css  deck.js
├── templates/
│   ├── starter.json              10 页起始模板（居中封面）
│   ├── showcase.json             15 页主题白皮书（13 种版式全覆盖）
│   └── assets/plate-light.jpg    程序生成的原创灰阶示例图版
├── examples/                     最小可用示例与产物
└── references/
    ├── layout-schema.md          每种版式的字段与示例
    ├── content-guide.md          写作规范与改写对照
    ├── theme-spec.md             令牌、字号、网格、对比度
    ├── design-principles.md      设计原则与实现坐标
    └── qa-checklist.md           交付前检查清单
```

## 常见问题

- **「JSON 格式错误：第 x 行」**：按行列号修 JSON（常见是尾逗号、中文引号）。
- **「过长（建议不超过 N 个全角字宽）」**：删字，不要指望自动缩小。字号由主题固定。
- **图版裁切没保住主体**：改 `image.focus`（`top` / `bottom` / `left` / `right`）；仍不合适就换 `ratio`。不要拉伸图片。
- **「带 EXIF 旋转标记」/「分辨率偏小」/「超过单张上限」**：先跑 `scripts/prep_image.py` 重导素材（裁切、转灰、缩到 1600px、去 EXIF）；没有 Pillow 就在系统看图工具里重新导出。
- **PPTX 某行换行与 HTML 不同**：两端的断行估算有差异；给长句手动加 `\n` 或用更短的句子。
- **PPTX 没有平滑动画**：确认 PowerPoint 为 2019/365，且「切换 → 平滑」存在；WPS 需新版。文件本身不损坏。
- **HUD 不见了**：移动鼠标、触摸或按任意导航键会重新显示；`?still=1` 下 HUD 永久隐藏。
- **想换风格**：不要改现有主题。新建一个 `themes/<id>/`，保持黑白灰与同一套网格，再逐项核对对比度。
