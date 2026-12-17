# 11 回顧改善

從 PLAN.md、progress.jsonl、反例與審查證據重建「原本預期／實際發生／造成影響」三者。確認前輪行動項是否落實。每一個有證據的改善建議寫明歸屬、優先度、驗證方法及下次檢查時機。無實質問題時可記錄觀察範圍及無需改動的理由。

將可重用的術語或決策列為 Wiki、ADR、回歸測試或 Skill 更新建議。先保存於 retrospective.md，執行 `workflow.py retro <id>`。沒有額外授權時不直接改動共享規範。

用 `workflow.py summary <id>` 核對回顧與驗收仍屬當前版本。僅在 `COMPLETE` 時報告驗收與回顧均已完成。若缺件，依 `next` 回到對應階段。
