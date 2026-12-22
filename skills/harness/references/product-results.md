# 產品測試報告

搭配 [v6 逐項承諾、證據與變更對照](consistency.md) 使用。

開工前在 `plan.json` 的自動檢查填入 `cases` 和 `case_tests`，兩者的 CASE 集合必須相同。每個 CASE 列出至少一個完整測試名稱。同一庫內不同 CASE 使用不同名稱，參數化測試需能辨識各筆資料。避免使用包含敏感資料的測試名稱。這份對照會寫入計畫及 `scenarios.json`。

## .NET TRX

下列欄位加到 `kind=auto` 的檢查。將示例名稱換成 TRX 的 `UnitTestResult.testName`，保留專案需要的篩選條件。`local` 基準也能使用相同的命令及 `report`，基準省略 `cases`、`case_tests`。

~~~json
{
  "report": "trx",
  "argv": ["dotnet", "test", "tests/App.Tests.csproj", "--filter", "Category=Unit",
           "--logger", "trx", "--results-directory", "{results}"],
  "minimum": 37,
  "cases": ["CASE-01", "CASE-02"],
  "case_tests": {
    "CASE-01": ["App.Tests.Rotation.Prepared"],
    "CASE-02": ["App.Tests.Rotation.Activate"]
  }
}
~~~

`{results}` 必須是獨立參數，執行時會替換成本次專用的空白暫存目錄。工具逐份解析該目錄的 TRX，核對摘要與逐例結果。主控台語言不影響判定。

反例驗收時，TRX 的 `Failed` 也可能來自執行期例外。Harness 會檢查錯誤訊息開頭是否有可辨識的斷言標記，例如 `Assert.Equal() Failure` 或 `AssertFailedException`，並比對指定測試與預期訊息片段。只有 `Expected`、`Unexpected` 或「預期」等文字不足以證明斷言失敗。框架無法提供明確標記時，請用能區分失敗類型的 JSON 適配器。

## Python 與其他專案

- `report=unittest` 使用 `python -m unittest ... -v`，以 `模組.類別.方法` 精確比對。測試方法有說明字串時，下一行的簡短說明與執行結果仍歸屬同一方法。`count` 正規式只有一個擷取群組，`success` 代表成功。參考[會員範例](../assets/member/plan.json)。
- `report=json` 使用已檢閱的專案適配器，傳入 `{results}`，依測試框架實際輸出在該目錄建立 `results.json`。格式為 `[{"name":"App.Tests.Rotation.Prepared","outcome":"Passed"}]`。每項結果須有唯一名稱，未通過保留 `Failed`、`NotExecuted` 或 `Error`。不得從預期清單產生通過結果。

## 證據與驗收

`workflow.py test <id> --only TEST-1 --stage red` 保留對應 CASE 的失敗觀測，審查者核對實際斷言及原因。`--stage green` 保留修正後的結果。重構後以 `workflow.py test <id>` 執行最終回歸，預設 `--stage final`。

`status.runs` 列出本版各階段最近的產品指紋和封存路徑。`evidence/` 中保留命令模板、產品指紋、報告摘要雜湊、測試數和每一項對應結果。紅綠燈僅供追溯。只有當前產品的最終結果能滿足驗收。測試不足、缺漏、重名、跳過、失敗、版本不符或報告無效均無法驗收。
