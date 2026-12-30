# 交付前检查清单

按顺序做，任何一步失败都不要交付。命令在技能根目录（`ppt-skill/`）执行。

## 1. 校验内容

```bash
python scripts/validate_deck.py -i path/to/deck.json
```

必须输出 `✓ 校验通过`。报错信息精确到「第 N 页 字段」，逐条改 JSON，不要改校验器。

## 2. 构建两端

```bash
python scripts/build_html.py -i path/to/deck.json -o path/to/deck.html
python scripts/build_pptx.py -i path/to/deck.json -o path/to/deck.pptx
```

记下各自输出的 KB 与页数；两份页数必须相同。

## 3. HTML 静态自检

体积很小，直接用无头浏览器逐页截图抽查（Chrome 路径按平台替换）：

```bash
chrome --headless=new --disable-gpu --hide-scrollbars --force-device-scale-factor=1 \
  --window-size=1600,900 --screenshot=qa/s01.png \
  "file:///绝对路径/deck.html?slide=1&still=1"
```

`?still=1` 关闭动效与 HUD，`?slide=N` 直达第 N 页。至少看：封面、目录、一个内容页、一个深色页、收尾。

逐页目视检查：

- [ ] 没有任何文字溢出画幅或互相重叠；页面上没有多余的色块或图形。
- [ ] 标题与相邻元素的间距与其它页一致；长标题没有撞到右上角 `lead`。
- [ ] 封面居中模式（如使用）：标题与 meta 居中、垂直重心居中、副题没有挤成细条。
- [ ] 对照页右栏细线框为 1px 且无填充；页脚线、列表线没有粗细不匀。
- [ ] 目录项数与行高匹配，列表没有压到页脚；`page` 指向的页码真实存在。
- [ ] 要点页 2/3/4 列的文字都控制在 2 行左右；错落偏移没有让末列掉进页脚。
- [ ] 数据页条形都落在轨道内，数值与条形长度成比例，`chart.max` ≥ 所有 bar。
- [ ] 分栏页正文 3 行以内时列表没有被正文挤压或重叠，列表右端不越过 964px。
- [ ] 引语与大字陈述在 46–92px 档位下都居中/左对齐整齐，没有孤字成行。
- [ ] 表格 6 行时仍不与注记、页脚相撞；列宽比例合理，长单元格没有撑破。
- [ ] 时间线 4 步时每步正文两行内，没有越过画幅右边。
- [ ] 图版页（如有）：图片按比例铺满、无拉伸或白边，主体没有被裁掉（必要时调 `focus` / `ratio`）；画面为灰阶；12px 留边四边等宽、外框为 1px 发丝线；图注单行且不压页脚；深色图版页留边随页面变墨黑、外框换反白发丝线。
- [ ] 图版页在浏览器里等图片解码完成后再截图核对（加 `--virtual-time-budget=3000`），避免把「尚未解码」误判成空白。

再打开一次不带 `?still=1` 的页面，确认：

- [ ] 翻页是正常翻页：没有镜头推拉、缩放或逐项入场动画；相邻两页同名元素（如 `Eyebrow`、`Page_Title`、页码、`Plate_Figure`）从旧位置滑到新位置，其余元素原地淡入淡出，没有闪白。
- [ ] 连按 `→` 快速翻页不会卡住或跳页；停下后当前页所有元素完全不透明、无残留位移（DevTools 里没有 `is-leaving`，也没有内联 `transform`）。
- [ ] 新元素的 `data-k` 与 PPTX 形状名一致；同一页里没有两个元素共用同一个角色名（对照页右栏整体用 `Compare_Panel`，其内部不再挂角色）。
- [ ] 键盘 `→ ← Space Home End M F` 都生效；`Home` 后上一页按钮禁用，`End` 后下一页按钮禁用。
- [ ] 滚轮与触屏滑动不会一次跳多页；HUD 2.8 秒后自动隐藏，移动鼠标恢复。
- [ ] 系统开启「减少动态效果」后，或访问 `?motion=off`，翻页改为直接切换（无动画，不是快速淡入）。

## 4. PPTX 打开与完整性

1. 用 PowerPoint（2019/365）打开：不应出现「修复」「损坏」提示。
2. 幻灯片浏览视图确认页数、顺序、深/浅交替正确。
3. 抽查封面、目录、要点、数据、表格、收尾：文字均在页面内，行距不过分松/紧，页码与标题位置和 HTML 接近。
4. 若含图版页：确认照片按比例裁切、无变形、呈灰阶、外框 1px 且四边留边一致；与 HTML 同页对照裁切位置。`ppt/media/` 里只应有 `deck.json` 声明过的本地图片（数量 = 图版页数）。
5. 无 PowerPoint 时的替代检查（可选，需要 `lxml` 或 `python-pptx`）：

```bash
python -c "import zipfile; z=zipfile.ZipFile('deck.pptx'); print(len([n for n in z.namelist() if n.startswith('ppt/slides/slide') and n.endswith('.xml')]), 'slides'); print([n for n in z.namelist() if 'slide1.xml' in n]); print('morph' in z.read('ppt/slides/slide1.xml').decode())"
```

最后一项应为 `True`；再解压 `slide1.xml` 看 `<p159:morph option="byObject"/>` 是否位于 `mc:Choice` 内、`p:fade` 位于 `mc:Fallback` 内。

6. 在「切换 → 平滑」里确认每页都识别为平滑；放映时切页应是连续补间，而不是淡入。
7. 用 `--transition-ms 0` 重新构建一次，确认无转场文件也能正常打开（排查损坏时可用来二分）。

## 5. 体积

```bash
python scripts/check_size.py
python scripts/check_size.py --zip ../dist/ppt-skill.zip
```

压缩后与解压后都必须小于 3MB。打包前确认 `ppt-skill/` 内没有 `__pycache__`、截图、`qa/`、示例渲染缓存。

## 6. 原创与合规

- [ ] 没有新增任何来自外部的字体、图片、图标、模板或代码片段；`templates/assets/plate-light.jpg` 是程序生成的原创灰阶图，用户 deck 的图片由用户提供并只存于其项目目录。
- [ ] HTML 里没有 `http://`、`https://`、`<link rel="stylesheet"`、外部 `<script src>` 或 `url(http`；图版图片为 `data:image/...` 内嵌，不是外链。
- [ ] PPTX 没有嵌入字体（`ppt/fonts/` 不存在）；`ppt/media/` 只包含 `deck.json` 声明的本地图片，没有图标、模板或多余素材。
- [ ] 文案没有编造的数据、客户名或来源；示例数据在 `note` / `chart.foot` 标明。
- [ ] 没有从网络抓取配图；没有使用图库、品牌 Logo、带水印或来源不明的图片。
- [ ] 没有模仿任何品牌的标识与版式，没有复制任何第三方指南的文本或素材。

## 7. 交付说明（给用户）

五行内：页数、所选格式、动画机制（两端都是正常翻页 + 共享元素补间；PPTX 平滑换页需 2019+）、文件绝对路径、示例数据的标注。
