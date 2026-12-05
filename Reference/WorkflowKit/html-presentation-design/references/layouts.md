# 呈現方式與版型

## 整份簡報怎麼讀

| 情境 | 適合的形式與理由 | 觀眾看得到的操作 |
|---|---|---|
| 講師投影，帶全班依序練習 | 翻頁式。固定畫面便於同時看同一個重點，逐步揭示配合口述節奏。 | 以方向鍵或按鈕走下一步。頁碼與步數說明目前位置，總覽可搜尋章節並跳頁。 |
| 參加者在手機上自行讀行前說明 | 捲動敘事。單欄文字能隨螢幕重排，讀者可停在自己的進度。 | 章節目錄連到小標題，每節顯示名稱和次序，節末可回目錄。保留瀏覽器的捲動、縮放及返回操作。 |
| 工作坊成員依角色選任務 | 分支導覽。讀者先選與自己有關的路徑，每條路都有明確出口。 | 首頁列角色，各分支標示目前所在的角色與任務，提供返回選單和前往共同結語的連結。 |

**捲動範例。** 訪客用手機打開展覽導讀，從目錄點「工藝展區」便能讀到第二節的展品說明。將連結目標放在標題，鍵盤焦點與閱讀位置就能一起移動。內容和圖片依視窗寬度重排。

```html
<nav id="contents" aria-label="章節目錄" tabindex="-1"><a href="#craft">工藝展區</a></nav>
<section aria-labelledby="craft">
  <h2 id="craft" tabindex="-1">第 2 節 · 工藝展區</h2>
  <p>從展櫃左側的陶坯開始，看同一件器物在上釉前後的差別。</p>
  <a href="#contents">回章節目錄</a>
</section>
```

**分支範例。** 工作坊入口提供「接待」和「場務」兩條路。接待人員讀完報到任務後，可以換角色或進入共同結語。將入口、各分支和結語放在同一份文件，列印時每段都有標題和可讀的順序。

```html
<nav id="roles" aria-label="選擇角色" tabindex="-1">
  <a href="#welcome">接待</a> · <a href="#venue">場務</a>
</nav>
<section><h2 id="welcome" tabindex="-1">接待 · 報到</h2><p>核對名單並發放識別證。</p>
  <a href="#roles">重選角色</a> · <a href="#debrief">共同結語</a></section>
<section><h2 id="venue" tabindex="-1">場務 · 開場</h2><p>確認座位與投影設備。</p>
  <a href="#roles">重選角色</a> · <a href="#debrief">共同結語</a></section>
<h2 id="debrief" tabindex="-1">共同結語</h2><p>各角色回報待處理事項。</p>
```

## 一頁要說明什麼

| 讀者要回答的問題 | 呈現手法 | 實作重點 |
|---|---|---|
| 兩個選項差在哪裡？ | 並排比較 | 使用相同的比較項目和順序。翻頁範本可用 `.two` 與 `.panel`。 |
| 數值如何變動？ | 折線圖或長條圖 | 標明軸、單位、期間和來源，另以一句話說明結論。精確數值供查閱時用有欄名的表格。 |
| 何時發生、下一步做什麼？ | 時間軸或逐步流程 | 時間軸標日期，流程標動作與負責角色。需要講者解說的轉折才設揭示步驟。 |
| 誰和誰交換什麼？ | 關係圖、流程圖或時序圖 | 箭頭說明方向與傳遞物。內嵌 SVG 設 `viewBox`、可讀的標題及文字說明，圖形與箭頭 ID 全檔唯一。 |
| 要核對哪些細節？ | 表格、清單或附錄 | 表格以 `th scope` 表示列欄關係。密集資料拆頁，附錄可從總覽直達。 |

## 翻頁範本的編輯約定

- 範本使用 1600 × 900 畫布與一組示例配色。依主題調整顏色與字體。投影片依播放順序放在 `#stage > section.slide`，每張含唯一 ID、`header`、`main`、`footer` 及選用的 `aside.speaker-notes`。標題過長可分到副標，內容過密就拆頁。
- `data-label` 對應投影片標題，`data-chapter` 供總覽搜尋，`data-group` 為 `main` 或 `appendix`。頁腳依組別重算，如 `01 / 04`、`A01 / 02`。工具列及網址 `#s=3&step=2` 使用全檔頁序。程式可呼叫 `window.PresentationDeck.go(3, 2)` 定位，以 `window.PresentationDeck.state()` 讀取狀態。
- 靜態頁使用 `data-steps="0"` 和空的 `data-cues`。逐步頁的 `data-steps` 是總步數，`data-at` 從 1 連續編號，`data-cues` 以 `|` 分隔每一步的控制列提示。相關圖形和文字可共用步號。初次向前進入多步頁先顯示第一步，已揭示內容逐步累積。下面的器材點交頁有三步。

```html
<section id="equipment" class="slide main" data-label="設備點交" data-chapter="器材管理"
         data-group="main" data-steps="3" data-cues="清點器材|記錄異常|雙方簽認">
  <header><h1>設備點交</h1></header>
  <main><ol>
    <li data-at="1">清點器材</li>
    <li data-at="2">記錄異常</li>
    <li data-at="3">雙方簽認</li>
  </ol></main>
  <footer><span>器材點交</span><span class="page">02 / 02</span></footer>
  <aside class="speaker-notes"><p>請學員描述現場發現的故障，再揭示第二步。</p></aside>
</section>
```

- 講者備註開在同一螢幕，分享畫面時觀眾也能看見。列印時以完整揭示狀態輸出每張投影片。若使用者偏好減少動態，預設呈現完整內容。 [可離線預覽的翻頁範本](../assets/deck-template.html)
