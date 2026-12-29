---
name: verify-requirements
description: 新增功能、修改既有行為、重構、修正 Bug 或檢查需求可行性時主動使用。包括使用者只描述異常並要求修好，或直接請求實作的情況。自動準備使用者專用驗證環境，用雙向對帳、Z3、Hypothesis 和 CrossHair 驗證需求，逐題釐清歧義並產生開發規格。純解說、現況查詢、PR 審查和已驗證的實作交接除外。
---

# 需求可行性驗證

「幫我新增取消訂單」、「重構付款流程，結果要一樣」和「重送會扣款兩次，請修好」都適用。若專案和個人技能同名，同一工作只選一份，優先使用專案版。保留使用者要求的後續實作範圍。

1. **查證現況。** 找出入口、資料流、既有契約、測試及依賴限制。分清產品決定與讀碼推論，保留來源位置。新功能確認可行的正常路徑與拒絕邊界。重構釐清須維持的行為。修正先找能重現問題的最小輸入，再找應維持原樣的對照組。已存在工作時先依下方指令檢查版本，接續未決項目。
2. **獨立對帳。** 依[雙向對帳](references/double-entry.md)在目標專案 `docs/specs/<工作代號>/verification/ledger.json` 建立需求及驗收。沿用使用者指定的工作代號，否則依主題取簡短英文代號。從決議與獨立算例求預期值，再寫候選模型。逐項核對未入帳的原始需求、狀態變化及副作用。數量移轉須實算分錄。
3. **執行驗證。** 依[驗證與補證](references/verification.md)準備並檢閱每項可建模行為的 Python 純函式、獨立預期值及約束。按下方方式啟動，自動建立或修復環境，更新工作目錄內的驗證紀錄與開發文件。
4. **解決差異。** 先自行查證資料、修正模型或工具問題。只有使用者能裁決的歧義，依[逐題詰問](references/questioning.md)每輪問一題，等答覆後更新決議和算例，重跑全部檢查。缺實證則保存草稿、說明所缺證據，取得後續驗。無關的驗收照常推進。
5. **交付。** 核對 [開發文件模板](assets/development-spec.md)產生的 `development-spec.md` 與原始需求。回覆狀態、文件連結、驗證範圍、限制及未決事項。只在必要規則均已涵蓋、驗收獨立、證據有效且工具回報 `VERIFIED` 時定稿。發現遺漏須入帳重跑。模型驗證不代表產品已通過實測。產出文件本身不授權修改產品。

## 自動啟動

在目標專案根目錄操作。以下以本儲存庫根目錄為例。其他目標專案請使用本技能腳本的絕對路徑，並將 `order-cancel` 改為工作代號。透過 Harness 安裝器部署時，使用 `.agents/skills/harness/scripts/bootstrap.py`。先確認工作區外可信 Python 的版本，依平台檢查 `python`、`py -3.14` 或 `python3`。選擇 3.11～3.14，優先 3.14。無合適 Python 或啟動失敗時，讀[安裝步驟與排錯](references/installation.md)。只有 uv 時，用 `uv run --no-project --python 3.14 python` 取代下方指令的 `python`。兩者皆缺就提供對應平台的 Python 安裝步驟。

```sh
python -I -B legacy/verify-requirements/scripts/bootstrap.py docs/specs/order-cancel
python -I -B legacy/verify-requirements/scripts/bootstrap.py --status docs/specs/order-cancel
```

第一條會在使用者家目錄的 `.harness/environments/<hash>` 下準備 uv 和鎖定套件再驗證。`--setup-only` 會輸出 `READY` 及實際直譯器路徑。工作區內的舊環境會保留且不會執行。第二條只查既有證據，限用已安裝的直譯器，不下載或安裝。僅準備環境時，將第一條的工作目錄換成 `--setup-only`。若宿主僅允許讀取，在對話中保留可交接的草稿與缺口。未執行的檢查仍屬未驗證。
