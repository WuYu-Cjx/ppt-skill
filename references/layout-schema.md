# deck.json 字段规范

一份演示 = 一个 JSON 对象：顶层 `meta`、`theme`、`slides`。所有字段名区分大小写；文本里的 `\n` 表示强制换行。长度限制一律按「全角字宽」估算：汉字 1，大写拉丁 0.64，其他拉丁/数字/符号 0.54，空格 0.3。

## 顶层

```json
{
  "meta": {
    "title": "演示标题（≤36，必填）",
    "subtitle": "一句说明（可选，用于 HTML 的 title/描述）",
    "description": "HTML meta description（可选）",
    "footer": "页脚左侧默认文字（≤46，可选）",
    "author": "作者（可选）",
    "lang": "zh-CN"
  },
  "theme": "mono-seam",
  "slides": [ ... ]
}
```

- 页脚左侧的取值顺序：页面自己的 `source`（或 `eyebrow`，封面/目录/收尾之外的页面支持 `source`）→ `meta.footer` → `meta.title`。页脚右侧是自动的 `页码 / 总页数`。
- 任意幻灯片都可以写 `"tone": "light" | "dark"` 覆盖该版式的默认色调。默认色调见下表。
- 每页的 `type` 必须是下面 13 种之一。缺少必填字段、类型错误、超长都会让构建直接失败并给出精确到页的报错。
- 只有 `image` 版式可以引用图片；其余版式保持纯文字。图片只接受本地文件，不支持 URL。

| `type` | 默认 `tone` | 需要的字段 |
| --- | --- | --- |
| `cover` | dark | title, eyebrow, latin, subtitle, meta |
| `toc` | light | eyebrow, title, lead, items |
| `section` | dark | no, eyebrow, title, body |
| `statement` | light | eyebrow, text, support, note |
| `points` | light | eyebrow, title, lead, items |
| `metrics` | dark | eyebrow, title, metrics, chart |
| `compare` | light | eyebrow, title, left, right |
| `split` | light | eyebrow, title, body, points |
| `image` | light | eyebrow, image（src, alt, ratio, focus, caption） |
| `quote` | dark | quote, source |
| `table` | light | eyebrow, title, headers, widths, rows, note |
| `timeline` | light | eyebrow, title, steps |
| `closing` | dark | eyebrow, title, latin, subtitle, meta |

---

## cover — 封面

| 字段 | 必填 | 限制 | 说明 |
| --- | --- | --- | --- |
| `eyebrow` | 是 | ≤34 | 左上角小标签，建议「英文 / 中文」 |
| `title` | 是 | ≤17 | 主标题，可用 `\n` 断行。字号按**最宽一行**的字宽自动分档：`align:center` 为 4 / 7 / 10 字宽 → 188 / 132 / 104px，其余 82px；`align:left` 为 3 / 4 / 6 / 7 字宽 → 188 / 132 / 104 / 82px，其余 68px。左对齐只有 620px 宽，单行超过 9 字宽请用 `\n` 主动断行，或改用居中封面 |
| `latin` | 否 | ≤38 | 等宽字距的副标，如 `STRUCTURE OVER DECORATION` |
| `subtitle` | 否 | ≤52 | 一句完整的话；居中模式自动换行宽度 760px |
| `align` | 否 | `left`(默认) / `center` | 居中模式：所有文字居中；两种模式都不放图形，只有文字 |
| `meta` | 否 | 最多 3 项 | `[{"k":"汇报人","v":"你的名字"}]`，k ≤8，v ≤16 |

```json
{ "type": "cover", "eyebrow": "MONOCHROME PRESENTATION SYSTEM / 主题白皮书",
  "title": "隙光", "latin": "STRUCTURE OVER DECORATION",
  "subtitle": "在黑白之间，只留必要的形状。",
  "meta": [{ "k": "版本", "v": "1.3" }, { "k": "页数", "v": "15" }, { "k": "主题", "v": "mono-seam" }] }
```

## toc — 目录

| 字段 | 必填 | 限制 | 说明 |
| --- | --- | --- | --- |
| `title` | 否 | ≤6 | 默认「目录」 |
| `eyebrow` | 是 | ≤30 | |
| `lead` | 否 | ≤42 | 标题右侧的一段引导句 |
| `items` | 是 | 2–6 项 | 超过 4 项自动切紧凑模式 |
| `items[].no` | 是 | ≤2 | `01`…`06`，衬线斜体序号 |
| `items[].title` | 是 | ≤12 | 章节名 |
| `items[].desc` | 否 | ≤26 | 一行说明 |
| `items[].page` | 是 | ≤7 | 如 `P.03`，与真实页码对应 |

```json
{ "type": "toc", "eyebrow": "CONTENTS / 目录", "title": "目录",
  "lead": "三个章节，一条连贯的叙事；每页只留一个重点。",
  "items": [
    { "no": "01", "title": "看见", "desc": "先把问题看对，再谈设计。", "page": "P.03" },
    { "no": "02", "title": "秩序", "desc": "把判断放进一套可复用的结构。", "page": "P.08" }
  ] }
```

## section — 章节隔页

`no`（≤2，衬线斜体巨号水印）、`eyebrow`（≤32）、`title`（≤17，可用 `\n` 分两行）、`body`（≤48，位于左下）。标题 ≤12 字用 88px，否则 76px。页面只有文字与发丝线，没有图形。

```json
{ "type": "section", "no": "01", "eyebrow": "CHAPTER 01 / 看见",
  "title": "黑不是空，\n是光的容器。", "body": "先承认一件事：留白不是没内容，而是把注意力留给最重要的内容。" }
```

## statement — 核心判断

大字陈述，一页只说一句话。

| 字段 | 必填 | 限制 | 说明 |
| --- | --- | --- | --- |
| `eyebrow` | 是 | ≤28 | |
| `text` | 是 | ≤54 | 主体大字；≤30 字宽用 92px，≤42 用 78px，其余 66px |
| `support` | 否 | ≤58 | 下方解释，前面有一条 64px 短横线 |
| `note` | 否 | ≤22 | 右下角等宽小注，建议 2 行内 |

```json
{ "type": "statement", "eyebrow": "核心判断 / THESIS",
  "text": "高级感不是加出来的。\n它是删到只剩必要之后，\n仍然成立的东西。",
  "support": "每加一个元素，都要回答它替读者省掉了什么。", "note": "SEAM 原则 01" }
```

## points — 并列要点

| 字段 | 必填 | 限制 | 说明 |
| --- | --- | --- | --- |
| `eyebrow` | 是 | ≤28 | |
| `title` | 是 | ≤20 | 有 `lead` 时建议 ≤13；无 lead 且 >16 字宽自动降字号 |
| `lead` | 否 | ≤38 | 右上角说明 |
| `items` | 是 | 2–4 项 | 2 列 42px 标题、3 列 36px、4 列 31px；各列依次下移错落 |
| `items[].no` | 否 | ≤2 | 缺省自动 `01`… |
| `items[].title` | 是 | ≤12 | |
| `items[].body` | 是 | ≤64 | 建议 2 行，每行 ≤16 字 |

```json
{ "type": "points", "eyebrow": "方法 / PRINCIPLES", "title": "三条原则，撑起一份干净的报告",
  "lead": "顺序不要乱：先删，再对齐，最后才谈风格。",
  "items": [
    { "no": "01", "title": "删到剩下结论", "body": "标题写结论，不写主题词。\n背景只留影响判断的部分。" },
    { "no": "02", "title": "对齐成一条线", "body": "所有文字共用一条左基线。\n位置固定，读者才不用找。" },
    { "no": "03", "title": "把动效当标点", "body": "只让有关系的元素滑动，\n一次到位；页面内部保持安静。" }
  ] }
```

## metrics — 关键数字 + 条形图

| 字段 | 必填 | 限制 | 说明 |
| --- | --- | --- | --- |
| `eyebrow` | 是 | ≤28 | |
| `title` | 是 | ≤18 | ≤14 字宽 72px，≤18 用 64px，其余 56px |
| `metrics` | 是 | 2–3 项 | 第一项字号 128px，其余 86px；每项占均分高度 |
| `metrics[].value` | 是 | ≤8 | 字符串，可带 `%`、`×`、`+` |
| `metrics[].label` | 是 | ≤16 | |
| `metrics[].note` | 否 | ≤20 | 口径说明 |
| `chart.title` | 是 | ≤26 | 图表左上标题（等宽大写） |
| `chart.unit` | 否 | ≤20 | 右上角单位/口径说明 |
| `chart.max` | 否 | 正数 | 条形图满格值；缺省取最大值 ×1.12；任何 bar 不得大于它 |
| `chart.value_suffix` | 否 | 短字符串 | 追加在每个数值后，如 `%` |
| `chart.bars` | 是 | 2–5 项 | `{"label":≤12,"value":数字≥0}`；最大的一条加深显示 |
| `chart.foot` | 否 | ≤30 | 图表底部注记 |

```json
{ "type": "metrics", "eyebrow": "证据 / EVIDENCE", "title": "三个数字，说明这套主题有效",
  "metrics": [
    { "value": "92%", "label": "首稿与终稿一致率", "note": "结构不再反复推翻" },
    { "value": "41%", "label": "制作耗时下降", "note": "以 20 页演示为样本" }
  ],
  "chart": { "title": "结构贡献 / INDEX", "unit": "占最终得分的百分比", "max": 100, "value_suffix": "%",
    "bars": [ { "label": "结构与层级", "value": 46 }, { "label": "留白与节奏", "value": 24 },
              { "label": "字体一致性", "value": 14 } ],
    "foot": "示例数据，请替换为真实口径与来源。" } }
```

## compare — 左右对照

| 字段 | 必填 | 限制 | 说明 |
| --- | --- | --- | --- |
| `eyebrow` | 是 | ≤28 | |
| `title` | 是 | ≤17 | >8 字宽自动降字号 |
| `left.kicker` / `right.kicker` | 是 | ≤20 | 等宽小标签 |
| `left.title` / `right.title` | 是 | ≤14 | 两边的立场名 |
| `left.points[]` / `right.points[]` | 是 | 2–4 条，每条 ≤30 | 左侧纸面直排；右侧用 1px 细线框收住（视觉上「推荐」的一侧） |

```json
{ "type": "compare", "eyebrow": "对照 / TWO MINDSETS", "title": "装饰思维，还是结构思维",
  "left":  { "kicker": "DECORATION", "title": "装饰思维",
             "points": ["先想加什么元素，再考虑放哪", "每页都在换构图，读者要重新找"] },
  "right": { "kicker": "STRUCTURE", "title": "结构思维",
             "points": ["先把结论放稳，再决定要不要元素", "版式固定，注意力留给内容"] } }
```

## split — 判断与依据

| 字段 | 必填 | 限制 | 说明 |
| --- | --- | --- | --- |
| `eyebrow` | 是 | ≤28 | |
| `title` | 是 | ≤14 | ≤10 字宽 68px，否则 56px |
| `body` | 是 | ≤76 | 判断段，宽 860px，约 3 行内 |
| `points` | 否 | ≤3 条，每条 ≤18 | 依据列表，宽 860px；列表位置按正文实际高度自动下移（最小 462px） |

整页只有左对齐的文字与发丝线；不设右侧图形位——需要配图请另起 `image` 图版页，不要在 JSON 里塞 URL。

```json
{ "type": "split", "eyebrow": "版式 / SPLIT", "title": "一张幻灯片，\n只回答一个问题",
  "body": "如果标题写不出一句结论，说明这一页还没想清楚。把问题拆到相邻页，而不是把字缩小。",
  "points": ["标题写结论，不写主题词", "正文只保留支撑结论的部分", "依据是证据，不是装饰"] }
```

## image — 图版

一页一张照片或截图。图片统一按 `ratio` 裁切铺满画框、自动转灰阶、装进「12px 纸面留边 + 1px 发丝线外框」；只接受本地文件。

| 字段 | 必填 | 限制 | 说明 |
| --- | --- | --- | --- |
| `eyebrow` | 是 | ≤28 | 左上小标签，如 `图版 / PLATE` |
| `image.src` | 是 | 本地路径 | 相对 `deck.json` 所在目录；JPEG / PNG；不支持 URL |
| `image.alt` | 是 | ≤60 | 画面事实描述，供读屏；不要写「图片」 |
| `image.caption` | 否 | ≤56 | 图注，位于图框下方 (104, 752)，写编号与信息；署名可写到本页 `source` |
| `image.ratio` | 否 | `3:2`(默认) / `16:9` / `4:3` / `1:1` / `21:9` / `4:5` / `3:4` / `2:3` | 图框高固定 592px，宽 = 592 × 比例；按此比例居中裁切，不拉伸 |
| `image.focus` | 否 | `center`(默认) / `top` / `bottom` / `left` / `right` | 裁切时保留哪一侧 |

文件要求：短边 ≥600px、单张 ≤600KB、全部图片合计 ≤4MB、不能带 EXIF 旋转标记（校验会报错，先跑 `scripts/prep_image.py`）。素材超标或方向不对时：

```bash
python scripts/prep_image.py -i raw.jpg -o assets/plate.jpg --ratio 3:2 --focus center --width 1600
```

```json
{ "type": "image", "eyebrow": "图版 / PLATE",
  "image": { "src": "assets/plate-light.jpg",
             "alt": "一道斜向的光折过灰色平面，从左下暗部过渡到右上受光面",
             "ratio": "3:2", "focus": "center",
             "caption": "图版 01 — 照片只做三件事：裁成 3:2、转灰阶、装进 1px 细框。" } }
```

排版坐标：图框左下基线 (104, 140)，高 592px；图注 (104, 752)，宽 1392px，单行；页脚线 y=818。`tone: dark` 时留边自动变为墨黑、外框换反白发丝线。

## quote — 引语

`quote`（必填，≤58；≤32 字宽 62px，≤42 用 54px，其余 46px）、`source`（可选，≤40，等宽大写，前有 56px 短横线）。整页居中，是唯一允许居中的内页。

```json
{ "type": "quote", "tone": "light", "quote": "把复杂，\n留给结构。", "source": "替换为你的主张 / 2026" }
```

## table — 表格

| 字段 | 必填 | 限制 | 说明 |
| --- | --- | --- | --- |
| `eyebrow` | 是 | ≤28 | |
| `title` | 是 | ≤20 | |
| `headers` | 是 | 2–4 列，每项 ≤10 | 表头 |
| `widths` | 否 | 列数一致、正数、总和为 1 | 缺省均分；总宽 1392px，列间距 28px |
| `rows` | 是 | 1–6 行，列数与 headers 一致，单元格 ≤24 | 首列加粗；6 行时自动收紧行高与字号 |
| `note` | 否 | ≤64 | 表下注记 |

```json
{ "type": "table", "eyebrow": "边界 / SCOPE", "title": "一张表，讲清边界",
  "headers": ["阶段", "动作", "产出", "负责人"], "widths": [0.14, 0.3, 0.34, 0.22],
  "rows": [ ["01 对齐", "确认问题、对象与成功标准", "一页纸的范围说明", "项目负责人"],
            ["02 设计", "比较方案，确定结构与节奏", "评审通过的目录", "主设计师"] ],
  "note": "删除多余的行；一页表格不超过六行、四列。" }
```

## timeline — 时间线

| 字段 | 必填 | 限制 | 说明 |
| --- | --- | --- | --- |
| `eyebrow` | 是 | ≤28 | |
| `title` | 是 | ≤18 | |
| `steps` | 是 | 3–4 项 | 每步占 348px 列宽，位于一条 1392px 水平线上方 |
| `steps[].no` | 是 | ≤2 | 衬线斜体大号序号 |
| `steps[].title` | 是 | ≤9 | 步骤名 |
| `steps[].body` | 是 | ≤36 | 建议手动断成两行，每行 ≤12 字 |

```json
{ "type": "timeline", "eyebrow": "流程 / FOUR STEPS", "title": "一次交付，四步到位",
  "steps": [
    { "no": "01", "title": "先问格式", "body": "HTML 还是 PPTX？\n不替用户猜。" },
    { "no": "02", "title": "选定主题", "body": "加载 mono-seam，\n不改令牌。" },
    { "no": "03", "title": "填入结构", "body": "一页一个结论，\n超长就删。" },
    { "no": "04", "title": "构建校验", "body": "先校验后构建，\n两端都过一遍。" }
  ] }
```

## closing — 收尾

| 字段 | 必填 | 限制 | 说明 |
| --- | --- | --- | --- |
| `eyebrow` | 是 | ≤34 | |
| `title` | 是 | ≤15 | 建议一句短告别，可用 `\n` 断行。按最宽一行分档：4 / 6 / 7 字宽 → 132 / 104 / 82px，其余 68px |
| `latin` | 否 | ≤36 | 如 `QUESTIONS & DISCUSSION` |
| `subtitle` | 否 | ≤48 | |
| `meta` | 否 | ≤3 项 | 同封面 |

只有文字与页脚，不放图形；与封面同构。

```json
{ "type": "closing", "eyebrow": "THANK YOU / 谢谢", "title": "把复杂，\n留给结构。",
  "latin": "QUESTIONS & DISCUSSION", "subtitle": "把重点，留给读者。",
  "meta": [{ "k": "主题", "v": "mono-seam" }, { "k": "格式", "v": "HTML / PPTX" }] }
```

---

## 写 JSON 的规矩

1. 用半角双引号，不要尾逗号；`\n` 必须是转义写法，不能直接回车换行。
2. 不确定就先跑 `python scripts/validate_deck.py -i deck.json`，报错会指出第几页哪个字段。
3. 超长时优先删字或换版式，不要反复压字号——所有字号由主题决定。
4. 数据必须真实或明确标注为示例；`note` / `chart.foot` 是标注口径的位置。
5. 图片路径写成相对 `deck.json` 的路径（如 `assets/plate.jpg`）；换了目录就要同步搬图片。每页最多一张图；图版页不需要 `title`，说明写进 `caption`。
