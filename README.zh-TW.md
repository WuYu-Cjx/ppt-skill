<div align="center">

<img src="assets/logo.png" width="128" alt="ppt-skill logo" />

# 隙光 SEAM · 簡報技能

**一份 `deck.json`，兩種交付：單檔 HTML 與原生 PPTX。**

[![Version](https://img.shields.io/badge/version-1.4.0-0B0B0C?style=flat-square)](SKILL.md)
[![License](https://img.shields.io/badge/license-MIT-0B0B0C?style=flat-square)](LICENSE)
[![Size](https://img.shields.io/badge/package-%3C%203%20MB-0B0B0C?style=flat-square)](scripts/check_size.py)
[![Python](https://img.shields.io/badge/python-3.9%2B-0B0B0C?style=flat-square)](https://www.python.org/)

[简体中文](README.md) · [English](README.en.md) · [繁體中文](README.zh-TW.md)

</div>

---

原創的黑白灰簡報主題與兩個零依賴建置器。所有頁面只有黑、白、灰，不放裝飾圖形或色塊：層級只由字級、字重、留白與細線建立。沒有外部字型、圖示、範本、程式碼片段或網路請求。

- **翻頁克制**：HTML 與 PPTX 都是正常翻頁。相鄰兩頁裡角色相同的元素從舊位置滑到新位置，其餘元素原地淡入淡出；沒有鏡頭推拉、縮放或逐項入場。
- **版面完整**：13 種版面涵蓋封面、目錄、章節、論點、要點、數據、對比、分欄、圖版、引語、表格、時間軸與結尾。
- **圖片有規矩**：照片只進入 `image` 圖版頁——固定比例裁切、統一轉灰階、12px 留白加上 1px 細線外框，兩端表現一致。
- **兩端一致**：同一份 `deck.json` 建置 HTML 與 PPTX，顏色、字級、座標共用同一套令牌（1600×900 px ↔ 13.333×7.5 in）。

## 安裝

把整個 `ppt-skill/` 目錄放進技能目錄：

- Windows：`C:\Users\<你>\.workbuddy\skills\ppt-skill\`
- macOS / Linux：`~/.workbuddy/skills/ppt-skill/`

只需要 Python 3.9+ 標準函式庫，無需 `pip install`；不裝 Node，也不需要瀏覽器外掛。裁切／轉灰／壓縮素材的 `prep_image.py` 是選用工具（需要 Pillow），不裝也能直接建置。

## 快速開始

```bash
cd ppt-skill
cp templates/starter.json out/my-deck.json        # 改成你的內容
python scripts/validate_deck.py -i out/my-deck.json
python scripts/build_html.py -i out/my-deck.json -o out/my-deck.html
python scripts/build_pptx.py -i out/my-deck.json -o out/my-deck.pptx
```

裝好技能後，直接對助手說「做一份關於 ×× 的簡報」：它會先問交付 HTML 還是 PPTX，再依主題寫內容、驗證、建置。

## 指令

| 指令 | 作用 |
| --- | --- |
| `python scripts/validate_deck.py -i deck.json` | 只驗證，不建置；`--json` 回傳解析後的結構 |
| `python scripts/build_html.py -i deck.json -o deck.html` | 單檔 HTML；`--theme <id>` 可換主題 |
| `python scripts/build_pptx.py -i deck.json -o deck.pptx` | PPTX；`--theme`、`--transition-ms 0` 可關閉轉場 |
| `python scripts/prep_image.py -i raw.jpg -o plate.jpg --ratio 3:2 --focus center --width 1600` | 選用：裁到目標比例、轉灰階、縮到 1600px、移除 EXIF 並壓成 JPEG |
| `python scripts/check_size.py [--zip out/ppt-skill.zip]` | 量測壓縮／解壓體積並封裝，超過 3MB 回傳代碼 2 |
| `python scripts/pack_market.py` | 一次產出 WorkBuddy（`ppt-skill.zip`）與 SkillHub（`ppt-skill-skillhub.zip`）兩個上架包 |

## 交付物

**HTML** — 單一檔案，10–14 頁純文字約 50–70KB（每張圖版另加約原始檔 1/3 的 base64 體積）。雙擊即開，1600×900 自適應縮放；鍵盤、滾輪、觸控、全螢幕、進度 HUD 均可用。參數：`?slide=7` 或 `#7` 直達第 7 頁，`?still=1` 靜態模式，`?motion=off` 關閉動效但保留導覽。

**PPTX** — 每頁為原生形狀；只有 `image` 圖版頁嵌入本機圖片（`ppt/media/`，以 `a:srcRect` 裁切、`a:grayscl` 轉灰）。切頁為原生 `p159:morph option="byObject"`（700ms），形狀以 `!!` 前綴命名，相鄰頁同名物件連續補間，舊版自動退回淡入。可繼續在 PowerPoint 裡改字、換圖。

## 範例與範本

| 檔案 | 說明 |
| --- | --- |
| `templates/showcase.json` | 15 頁「主題白皮書」，涵蓋全部 13 種版面（含一張原創灰階圖版） |
| `templates/starter.json` | 10 頁起稿範本，封面置中 |
| `templates/assets/plate-light.jpg` | 程式生成的原創灰階示意圖（約 19KB） |
| `examples/minimal.json` | 6 頁最小可用範例 |
| `examples/minimal.html` / `.pptx` | 上述範例的建置產物，可直接開啟 |

## 目錄

```
ppt-skill/
├── SKILL.md                 技能說明與工作流程（助手入口）
├── README.md  README.en.md  README.zh-TW.md
├── LICENSE  .gitignore
├── assets/logo.png          技能圖示
├── scripts/                 驗證、建置器、OOXML 寫入器、圖片預處理、體積檢查、市場封裝
├── themes/mono-seam/        主題包：theme.json / theme.css / deck.js
├── templates/               showcase.json / starter.json / assets/
├── examples/                minimal.json 與產物
└── references/              欄位規範、內容規範、主題規範、設計原則、QA 清單
```

## 約束

- **體積**：整個目錄壓縮與解壓後都小於 3MB；`__pycache__`、`qa/`、`dist/` 不進入壓縮包。
- **原創**：主題、程式碼、圖形、範本文案與範例圖版皆為原創；不包含也不引用任何第三方字型、圖示、範本或程式碼。設計只遵循通用的介面原則（層級、留白、對比、一致性、可讀性、可選動效、鍵盤可達）。
- **相容性**：HTML 需要近三年的 Chrome / Edge / Safari / Firefox；PPTX 的平滑換頁需要 PowerPoint 2019/365 或支援 Morph 的新版 WPS，其餘版本正常顯示靜態頁面。

## 授權

程式碼、主題與文件採用 [MIT License](LICENSE)：可自由使用、修改與再散布，保留著作權與授權聲明即可。

**名稱與品牌**：「隙光」「SEAM」「mono-seam」是本專案的主題名。MIT 不涉及商標；改版或二次散布請換一個名字，不要把修改版當作原主題發布。

<div align="center">

**[⬆ 回到頂端](#)**

</div>
