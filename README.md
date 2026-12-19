# 和貓共好 AI 浪貓餵養鄰里調解員

2026 法國皇家 AI for Pets 創新徵件（流浪動物福利）的 3 分鐘 Demo 影片專案

一條台灣老社區的巷子 晚上十點 阿姨蹲下來倒飼料 浪貓圍過來 樓上的窗戶亮著。手機拍一張餵食點 系統標出殘食 髒碗 排泄物 未絕育的貓 算出衛生分數 排出 TNR 順序 最後產出一頁調解報告。兩週後 同一條巷子 同一個角度 乾淨了 投訴從 23 件降到 6 件

## 內容

| 資料夾 | 放什麼 |
|---|---|
| `scripts/` | Blender 場景、動畫、運鏡、穿模與貼地檢查、渲染流程 |
| `video/` | 疊 UI 的合成程式（Playwright 逐格截圖）、鏡頭清單 `shots_v2.json` |
| `video/ui/` | UI 疊層 `overlay_v2.html`、字型 |
| `media/` | 粗稿影片 |
| `docs/` | 待確認事項、檢查用截圖 |

## 流程

1. **建場景：** `scripts/build_scene.py` 建巷子、道具和貓 `scripts/scene_v2.py` 加上窗戶燈、阿姨倒飼料與走路、貓走進畫面、貼地修正
2. **檢查：** `scripts/clip_check.py` 逐格檢查穿模 `scripts/ground_fix.py` 讓阿姨和貓的腳剛好踩在地上，不陷也不浮
3. **運鏡：** `scripts/shots_v2.py` 定義 14 顆鏡頭（推軌、環繞、低角度仰拍、滑動變焦、手持感、焦點轉移）
4. **渲染：** `scripts/render_shot_v2.py` 用 Cycles 逐顆渲染，`scripts/pipeline_hq.sh` 是高畫質版流程，可中斷續跑
5. **合成：** `video/render_video.js` 把 3D 畫面和 UI 疊層逐格合成，再用 ffmpeg 輸出 MP4

## 沒有放進來的

3D 模型（Tripo 產生的 GLB，單檔最大約 150 MB）和 Blender 專案檔超過 GitHub 單檔 100 MB 的限制，所以沒有放進來。腳本裡的路徑都寫成 `/home/user/ccp-demo/`，要在別台電腦重跑，需要先把 `assets/` 放回去再改路徑

## 設計與文案

- UI 依照 [hallmark](https://github.com/nutlope/hallmark) 規範：白紙 黑字 單一青綠色代表「完成」，問題用墨線框不用紅色
- 中文文案依照 [speak-human-tw](https://github.com/Raymondhou0917/speak-human-tw)
- 標題字：[饅頭黑體 MantouSans](https://github.com/mant0u0/MantouSans)（SIL OFL 1.1，授權檔在 `video/ui/fonts_mantou/OFL.txt`）
- 內文字：Noto Sans TC（SIL OFL 1.1）

## 工具

Blender 4.5 LTS（Cycles）  Tripo 3D（模型、骨架、走路動作）  Playwright  ffmpeg

## 用 Google Colab 渲染成片

`colab/` 是渲染包：場景（`scene.blend` 拆成兩段，筆記本會自動接回）、渲染與合成程式、14 顆鏡頭清單、UI 疊層和旁白。

打開 https://colab.research.google.com/github/ChewyChloe/paws-and-peace/blob/main/colab/colab_render.ipynb ，選 T4 GPU，按全部執行。成片存在 Google Drive 的 `paws_and_peace/render/`。
