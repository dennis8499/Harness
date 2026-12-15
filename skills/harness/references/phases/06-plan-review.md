# 06 計畫審查

取得 status.revision，交給[獨立審查](../workflow.md)。從原始需求反查兩帳，再檢查模型邊界、預期值推導獨立性、設計可行性、依賴、修改範圍、消費端、復原及可執行測試。不要只審章節是否存在。

以 `workflow.py review-plan <id> --file plan-review.json` 記錄這一版結果。修正阻擋項後重驗並重審完整版本。READY 可交付計畫，逐項列明待實測事項。只要求規劃時在此結束，已有實作指示則帶本版 revision 接續。
