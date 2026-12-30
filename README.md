<div align="center">

<img src="assets/logo.png" width="128" alt="ppt-skill logo" />

# 隙光 SEAM · 演示文稿技能

**一份 `deck.json`，两种交付：单文件 HTML 与原生 PPTX。**

[![Version](https://img.shields.io/badge/version-1.4.0-0B0B0C?style=flat-square)](SKILL.md)
[![License](https://img.shields.io/badge/license-MIT-0B0B0C?style=flat-square)](LICENSE)
[![Size](https://img.shields.io/badge/package-%3C%203%20MB-0B0B0C?style=flat-square)](scripts/check_size.py)
[![Python](https://img.shields.io/badge/python-3.9%2B-0B0B0C?style=flat-square)](https://www.python.org/)

[简体中文](README.md) · [English](README.en.md) · [繁體中文](README.zh-TW.md)

</div>

---

原创的黑白灰演示主题与两个零依赖构建器。所有页面只有黑、白、灰，不放装饰图形或色块：层级只由字号、字重、留白与发丝线建立。没有外部字体、图标、模板、代码片段或网络请求。

- **翻页克制**：HTML 与 PPTX 都是正常翻页。相邻两页里角色相同的元素从旧位置滑到新位置，其余元素原地淡入淡出；没有镜头推拉、缩放或逐项入场。
- **版面完整**：13 种版式覆盖封面、目录、章节、观点、要点、数据、对比、分栏、图版、引语、表格、时间线与收尾。
- **图片有规矩**：照片只进入 `image` 图版页——固定比例裁切、统一转灰阶、12px 留边 + 1px 发丝线外框，两端表现一致。
- **两端一致**：同一份 `deck.json` 构建 HTML 与 PPTX，颜色、字号、坐标共享同一套令牌（1600×900 px ↔ 13.333×7.5 in）。

## 安装

把整个 `ppt-skill/` 目录放进技能目录：

- Windows：`C:\Users\<你>\.workbuddy\skills\ppt-skill\`
- macOS / Linux：`~/.workbuddy/skills/ppt-skill/`

只需要 Python 3.9+ 标准库，无需 `pip install`；不装 Node，也不需要浏览器插件。裁剪 / 转灰 / 压缩素材的 `prep_image.py` 是可选工具（需要 Pillow），不装也能直接构建。

## 快速开始

```bash
cd ppt-skill
cp templates/starter.json out/my-deck.json        # 改成你的内容
python scripts/validate_deck.py -i out/my-deck.json
python scripts/build_html.py -i out/my-deck.json -o out/my-deck.html
python scripts/build_pptx.py -i out/my-deck.json -o out/my-deck.pptx
```

装好技能后，直接对助手说「做一份关于 ×× 的演示」：它会先问交付 HTML 还是 PPTX，再按主题写内容、校验、构建。

## 命令

| 命令 | 作用 |
| --- | --- |
| `python scripts/validate_deck.py -i deck.json` | 只校验，不构建；`--json` 回显解析后的结构 |
| `python scripts/build_html.py -i deck.json -o deck.html` | 单文件 HTML；`--theme <id>` 可换主题 |
| `python scripts/build_pptx.py -i deck.json -o deck.pptx` | PPTX；`--theme`、`--transition-ms 0` 可关转场 |
| `python scripts/prep_image.py -i raw.jpg -o plate.jpg --ratio 3:2 --focus center --width 1600` | 可选：裁到目标比例、转灰阶、缩到 1600px、去 EXIF 并压成 JPEG |
| `python scripts/check_size.py [--zip out/ppt-skill.zip]` | 测量压缩 / 解压体积并打包，超过 3MB 退出码 2 |
| `python scripts/pack_market.py` | 一次产出 WorkBuddy（`ppt-skill.zip`）与 SkillHub（`ppt-skill-skillhub.zip`）两个上架包 |

## 交付物

**HTML** — 一个文件，10–14 页纯文字约 50–70KB（每张图版另加约原文件 1/3 的 base64 体积）。双击即开，1600×900 自适应缩放；键盘、滚轮、触屏、全屏、进度 HUD 均可用。参数：`?slide=7` 或 `#7` 直达第 7 页，`?still=1` 静态模式，`?motion=off` 关动效保留导航。

**PPTX** — 每页为原生形状；只有 `image` 图版页嵌入本地图片（`ppt/media/`，`a:srcRect` 裁切 + `a:grayscl` 转灰）。切页为原生 `p159:morph option="byObject"`（700ms），形状以 `!!` 前缀命名，相邻页同名对象连续补间，旧版自动回退为淡入。可继续在 PowerPoint 里改字、换图。

## 示例与模板

| 文件 | 说明 |
| --- | --- |
| `templates/showcase.json` | 15 页「主题白皮书」，覆盖全部 13 种版式（含一张原创灰阶图版） |
| `templates/starter.json` | 10 页起稿模板，封面居中 |
| `templates/assets/plate-light.jpg` | 程序生成的原创灰阶示例图（约 19KB） |
| `examples/minimal.json` | 6 页最小可用示例 |
| `examples/minimal.html` / `.pptx` | 上述示例的构建产物，可直接打开 |

## 目录

```
ppt-skill/
├── SKILL.md                 技能说明与工作流（助手入口）
├── README.md  README.en.md  README.zh-TW.md
├── LICENSE  .gitignore
├── assets/logo.png          技能图标
├── scripts/                 校验、构建器、OOXML 写入器、图片预处理、体积检查、市场打包
├── themes/mono-seam/        主题包：theme.json / theme.css / deck.js
├── templates/               showcase.json / starter.json / assets/
├── examples/                minimal.json 与产物
└── references/              字段规范、内容规范、主题规范、设计原则、QA 清单
```

## 约束

- **体积**：整个目录压缩与解压后都小于 3MB；`__pycache__`、`qa/`、`dist/` 不进入压缩包。
- **原创**：主题、代码、图形、模板文案与示例图版均为原创；不包含也不引用任何第三方字体、图标、模板或代码。设计只遵循通用的界面原则（层级、留白、对比、一致性、可读性、可选动效、键盘可达）。
- **兼容**：HTML 需要近三年的 Chrome / Edge / Safari / Firefox；PPTX 的平滑换页需要 PowerPoint 2019/365 或支持 Morph 的新版 WPS，其余版本正常显示静态页面。

## 许可

代码、主题与文档采用 [MIT License](LICENSE)：可自由使用、修改与再分发，保留版权与许可声明即可。

**名称与品牌**：「隙光」「SEAM」「mono-seam」是本项目的主题名。MIT 不涉及商标；改版或二次分发请换一个名字，不要把修改版当作原主题发布。

<div align="center">

**[⬆ 回到顶部](#)**

</div>
