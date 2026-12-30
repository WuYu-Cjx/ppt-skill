# 主题规范 · 隙光 SEAM（mono-seam v1.4.0）

主题包是唯一的设计来源。`theme.json` 存令牌，`theme.css` 与 `deck.js` 管 HTML 的版式与翻页，`build_pptx.py` 把同一套坐标换算成 OOXML。三处必须同步。

## 1. 概念

**纯版面 Typographic Only**：整套演示不放任何装饰图形——没有面板、没有色块、没有插画、没有图标库、没有装饰框。层级只由四件事建立：字号、字重、留白、发丝线（1px 分隔线与柱状轨道）。

照片是唯一允许进入版面的非文字内容，而且只以 **灰阶图版** 的形式出现：固定比例裁切、纸面留边、1px 发丝线外框，安静地当内容，不当装饰。

> v1.1.0 删除了 1.5px 光缝与开合动画；v1.2.0 进一步删除了面板图形、索引板与分栏底板；v1.3.0 新增 `image` 图版版式——图片必须裁切、转灰阶、装发丝线框后才允许上页；v1.4.0 把翻页改为「正常翻页 + 共享元素补间」：去掉水平展廊、摄影机推拉与逐项入场动画。

## 2. 画幅与坐标

| 项 | HTML | PPTX |
| --- | --- | --- |
| 页面 | 1600 × 900 px | 13.333in × 7.5in（12192000 × 6858000 EMU） |
| 单位换算 | 1 px | 0.6 pt = 7620 EMU |
| 安全边距 | 104 px | 左基线 x=104 |
| 内容宽度 | 1392 px | 同左 |
| 页面叠放 | 所有页叠在 `.stage` 同一位置；换页是共享元素补间 | 每页一张幻灯片；换页是 `p159:morph` |

封面中间对齐时左右边距 140 px；主标题宽 1320 px。所有内页、章节页、目录页左对齐。

## 3. 颜色令牌

| 名称 | 值 | 角色 |
| --- | --- | --- |
| ink | `#0B0B0C` | 深色页背景 / 浅色页主文字 |
| ink_2 | `#141416` | 深色微调 |
| graphite | `#232326` | 深色次级层次（备用） |
| smoke | `#5A5A5F` | 浅色页次级文字 |
| mist | `#8B8B90` | 深色页辅助标签 / 图注 |
| fog | `#D9D9DC` | 浅色页引号、次级层次（备用） |
| paper | `#F3F3F1` | 浅色页背景 |
| white | `#FFFFFF` | 深色页主文字 |
| on_dark | `#A8A8AD` | 深色页次级文字 |

规则一律是 16% 透明度的前景色；水印/引号为低透明度同色系。没有彩色、没有渐变色、没有第三方色值。

**对比度（实测）**：ink/paper 17.71:1，smoke/paper 6.17:1，white/ink 19.67:1，on_dark/ink 8.31:1，mist/ink 5.80:1。全部 ≥ WCAG AA（正文 4.5:1），主文 ≥ AAA。

**色调分工**：`cover`、`section`、`metrics`、`quote`、`closing` 默认深色；`toc`、`statement`、`points`、`compare`、`split`、`image`、`table`、`timeline` 默认浅色。深浅交替出现，形成翻页节奏；可用 `"tone"` 覆盖，但避免连续三页同色。

## 4. 字体与字号

不携带字体文件，只写系统字体栈：

| 用途 | HTML 栈 | PPTX 字体名 |
| --- | --- | --- |
| 无衬线（标题/正文） | Helvetica Neue → Arial → Segoe UI → Microsoft YaHei → PingFang SC | Arial / Microsoft YaHei |
| 等宽（索引/标签/页脚） | SF Mono → Menlo → Consolas → Liberation Mono | Consolas / Microsoft YaHei |
| 衬线（只用于数字与引号） | Georgia → Times New Roman → Songti SC → STSong | Georgia / STSong |

| 令牌 | px | 约合 pt | 用在哪 |
| --- | --- | --- | --- |
| display_xl | 188 | 112.8 | 封面短标题（居中 ≤4 字宽 / 左对齐 ≤3 字宽） |
| display_lg | 132 | 79.2 | 封面次短（居中 5–7 / 左对齐 4 字宽）、收尾 ≤4 字宽 |
| display_md | 104 | 62.4 | 封面 8–10 字宽（左对齐 5–6）、收尾 5–6 字宽 |
| display_sm | 82 | 49.2 | 封面、收尾的长标题（居中 >10 字宽 / 左对齐 7 字宽） |
| display_xs | 68 | 40.8 | 左对齐封面 / 收尾单行 8–9 字宽；再长请手动 `\n` 断行 |
| statement | 92 | 55.2 | 大字陈述（≤30 字宽），逐级 78 / 66 |
| h1 | 72 | 43.2 | 内页标题，按字数 64 / 56 |
| h2 | 46 | 27.6 | 对照侧标题，分栏 68 / 56 |
| h3 | 36 | 21.6 | 2 列要点标题（4 列降至 31） |
| lead | 28 | 16.8 | 引导句、分栏正文（26） |
| body | 24 | 14.4 | 正文 23–25，表格 21–22 |
| small | 21 | 12.6 | 要点正文、数字标签 |
| label | 17 | 10.2 | eyebrow、页码、kicker、表头（≥16） |
| micro | 14 | 8.4 | 图注、meta 键名（12–15） |

规矩：标题收紧字距（-0.022em 至 -0.05em），正文 0～0.01em；小字号不用细体，最小不低于 12px（PPTX 7.2pt）只出现在图注与竖排标签；正文级不小于 17px。

## 5. 图形克制

页面里允许出现的非文字元素只有四类：

| 元素 | 规格 | 用在哪 |
| --- | --- | --- |
| 发丝线 | 1px，`--rule`（前景 16% 透明度）或 `--fg`（强线） | 要点列顶线、列表分隔、目录行线、页脚线、时间线、表格线 |
| 细线框 | 1px `--rule`，无填充 | `compare` 右栏（820, 222）676 × 572；`image` 图版外框 |
| 图表条形 | 10px 高、2px 轨道，主项 `--fg`、其余 `--fg-3` | 仅 `metrics` |
| 图版照片 | 灰阶，按比例 cover 裁切；12px 纸面留边 + 1px 发丝线外框；无圆角、无阴影 | 仅 `image` |

封面、章节、分栏、收尾没有任何图形元素；居中的封面与收尾同样只有文字。图版照片不是装饰：每页只能一张，不能做背景、拼贴、多图墙或文字页角标。

### 5.1 图片处理规范（两端一致）

| 步骤 | HTML | PPTX |
| --- | --- | --- |
| 裁切 | `object-fit: cover` + `object-position`（按 `focus` 映射 50%/0%/100%） | `a:srcRect`（按 `cover_crop` 算 l/t/r/b 千分比） |
| 灰阶 | `filter: grayscale(1) contrast(1.04) brightness(0.99)` | `<a:blip><a:grayscl/></a:blip>` |
| 边框 | `padding:12px; border:1px solid var(--rule)`，留边露出页面底色 | 同位置无填充 1px 线框矩形，照片内缩 13px |
| 内嵌 | 单文件 HTML 内以 `data:image/...;base64` 内嵌 | `ppt/media/slideN_imgM.jpeg|png`，经 slide rels 关联 |

`deck_core.py` 用标准库读取 PNG IHDR / JPEG SOF 得到真实像素尺寸，并解析 EXIF orientation；非 1 的方向在校验阶段直接拒绝，避免两端旋转不一致。图片上限：单张 600KB、合计 4MB、短边 600px。

## 6. 版式网格要点

- **目录**：标题 (104, 110)，引导句 (700, 138) 宽 700；列表 (104, 268) 高 518、宽 1392，页码右对齐至 x=1496。列表行高 = 518 / 项数，4 项以上切紧凑字号。
- **章节**：巨号斜体序号作为水印 (88, 116)；标题 (104, 424) 最宽 1300；正文 (104, 644) 宽 760。
- **陈述**：大字起点 (100, 184) 宽 1350；支撑句 (104, 634)；右下角等宽注记。
- **要点**：网格起点 top 336（2 列 352、4 列 316），列距 24；每列顶部一条 1px 线；第 2/3/4 列依次下移 36 / 72 / 108 px（4 列时为 20 / 40 / 60），形成错落。
- **数据**：左侧数字列 (104, 280) 宽 492；首项 flex 1.27、128px；右侧图表 (670, 286) 宽 826，行高 82，标签列 212、轨道 482、数值 92；最大条加深。
- **对照**：左栏 (104, 300) 宽 620；右栏细线框 (820, 222) 676 × 572，内边距 48/54，无填充。
- **分栏**：判断段 (104, 304) 宽 860；依据列表自 462px 起随正文高度下移，宽 860。
- **图版**：外框 (104, 140)，高 592，宽 = 592 × 比例（3:2 → 888×592；16:9 → 1052.4×592；1:1 → 592×592；竖幅 4:5 → 473.6×592）；框内 12px 留边 + 1px 线；照片实际区域为 (117, 153) 宽 W-26 高 H-26；图注 (104, 752) 宽 1392，18px/1.55，`--fg-2`。
- **引语**：整组 (240, 184) 宽 1120 居中；引号 186px Georgia；短横线 56 × 2。
- **表格**：起点 top 264（6 行时 246），表头底线 1.5px，列距 28。
- **时间线**：水平线 y 454，宽 1392；每步列宽 310、步距 348，从 x 104 起；序号 86px 斜体衬线。
- **收尾**：文字左下，与封面同构；只有文字与页脚。

## 7. 翻页与共享元素

页面不做镜头推拉、缩放或逐项入场：一页到位时所有元素都是最终状态。换页时：

- **HTML**：页面全部叠放在 `.stage` 的同一位置，`.slide-bg` 是独立背景层；`.slide` 默认 `visibility:hidden; opacity:0`，只有 `.is-active`（新页，z-index 3）与过渡中的 `.is-leaving`（旧页，z-index 2）可见。`deck.js` 在切页前读取旧页每个 `data-k` 的 `getBoundingClientRect()`，切页后对新页同名元素做 `translate(旧位置 - 新位置) → 0`、`opacity 0 → 1` 的 WAAPI 动画；旧页的 `data-k` 元素原地 `opacity 1 → 0`（0.4D），新页背景 `opacity 0 → 1`（0.55D，ease-out），无同名角色的新元素延迟 0.3D 后淡入（0.5D）；同位置共享角色延迟 0.2D 淡入（0.5D）。`D = 640ms`，缓动 `cubic-bezier(0.22, 0.61, 0.36, 1)`；`?still=1`、`?motion=off`、`prefers-reduced-motion` 时直接切换。
- **HTML 角色名（`data-k`）**：`Eyebrow`、`Hero_Title`、`Hero_Latin`、`Hero_Subtitle`、`Meta`、`Page_Title`、`TOC_Lead`、`TOC_n_Row`、`Section_No`、`Section_Body`、`Statement_Text`、`Statement_Support`、`Statement_Note`、`Points_Lead`、`Point_n`、`Metric_n`、`Bar_n`、`Chart_Head`、`Chart_Foot`、`CmpL_Kicker`、`CmpL_Title`、`CmpL_Point_n`、`Compare_Panel`、`Split_Body`、`Split_Row_n`、`Plate_Figure`、`Plate_Caption`、`Quote_Mark`、`Quote_Text`、`Quote_Rule`、`Quote_Source`、`Table_Head`、`Table_Row_n`、`Table_Note`、`TL_Line`、`TL_n_No`、`TL_n_Node`、`TL_n_Title`、`TL_n_Body`、`Folio_Rule`、`Folio_Left`、`Folio_Right`。与 `build_pptx.py` 的形状名一一对应。
- **PPTX**：换页 700ms（`theme.motion.pptx_duration_ms`），`p159:morph option="byObject"`；只有相邻页同名的 `!!` 形状被补间，其余形状淡入淡出。`--transition-ms` 可覆盖，`0` 关闭。
- **减少动效**：`prefers-reduced-motion: reduce` 自动生效；HTML 参数 `?motion=off`、`?still=1`；按 `M` 可手动切换。

## 8. 扩展主题的底线

1. 仍然只有黑、白、灰与一个中性纸白；主文字对比度 ≥7:1，次级文字 ≥4.5:1。
2. 仍然只有系统字体；不引入字体文件。
3. 仍然不放装饰图形；需要强调时用字号、字重、留白与发丝线，不要加色块或插画。
4. 图片只能走 `image` 图版：必须裁切、转灰阶、装 12px 留边 + 1px 发丝线框；不引入彩色、圆角、阴影或拼贴。
5. 仍然遵循 16:9、104px 边距与 1392 内容宽。
6. 改完主题后必须重新渲染 HTML 与 PPTX 并逐页对照（见 `qa-checklist.md`）。
