# 參考來源與設計取捨

本次設計以提供的九組專案及 OpenAI Cookbook 為素材。規劃時逐檔讀取 6,508 個實體檔案。1,917 個文字檔完成全文與結構掃描，包含 102 份 `SKILL.md`。12 個 ZIP 另讀取 391 個成員。4,465 個 Git 內部檔與 114 個二進位或鎖檔作格式盤點。9 組 pack/index 和 7 份發行雜湊通過核對。規範與實作、測試及歷史結果交叉核對，歷史通過紀錄只用於設計案例。

| 來源 | 採用的決策 | 由哪裡驗證 |
| --- | --- | --- |
| WorkflowKit | 需求未定時先問能改變驗收的問題。核准前的計畫審查與核准後的交付審查各有輸入。 | 探索訪談、實作手交、負面審查案例。[計畫審查](../Reference/WorkflowKit/plan-check/references/plan-review.md) |
| MattPocok_Skills | 經真實介面做一個小切片，用能區分兩種業務解讀的例子測試。 | 兩庫共用異動樣本與公開命令列入口。[TDD](../Reference/MattPocok_Skills/skills/engineering/tdd/SKILL.md) |
| BMAD | 對可查證的主張做驗收，回顧要追查上輪行動項，改善要能推廣到新題。 | Retro 連至下一輪，以及原版與候選的配對評測。[Retro 判定](../Reference/BMAD/skills/method/bmad-retrospective/references/acceptance-verdict.md) |
| Megin | 區分要改和只驗證的消費端，以同一組產品內容驗收，保留尚未取得的必要證據。 | 拿掉已知消費端、補上未追蹤產品輸入、單純追加證據三個對照。[Group 影響分析](../Reference/Megin/.agents/skills/megin/references/group-impact.md) |
| DevWeave | 核准綁定具體計畫版本，工作進度可從持久紀錄恢復。 | 同一唯讀狀態入口供日常使用與 POC 重播。[可靠性設計](../Reference/DevWeave/docs/reliability.md) |
| CommitReviewer | 把人工決策及報告綁定當時審查的版本。 | 舊版本核准、同一 Git HEAD 但工作樹已變動的對照。[固定證據工作流](../Reference/CommitReviewer/skills/commit-reviewer/references/workflow.md) |
| MergeReviewer | 每項缺陷需有觸發條件、可觀察結果及兩端證據。保留正常輸入作誤報對照。 | 獨立審查正確與錯誤的組合。[品質案例](../Reference/MergeReviewer/tests/review_quality_cases.md) |
| ReleaseReviewer | 沿實際資料流決定共同交付成員，未取得的必要來源須具體指出。 | 本機 Group、單庫入口、版本漂移與盲評。[Group 審查](../Reference/ReleaseReviewer/skills/release-reviewer/references/group-review.md) |
| code-base-llm-wiki | 架構取捨連回原始碼。只將有長期價值的決定保存在適當層級。 | 探索與架構手交保留檔案、輸入、替代方案及理由。[決策紀錄](../Reference/code-base-llm-wiki/.agents/skills/codebase-wiki/references/adr-workflow.md) |
| OpenAI Cookbook | 按風險選工件，分別保存原計畫和實際發生的事，用真實失敗決定是否改善。 | 五份短 Skill、機械檢查、現場 AI 證據及有限範圍的評測結論。[工作流程](https://developers.openai.com/cookbook/examples/codex/iterating-development-workflows-with-codex) · [Skills 指南](https://learn.chatgpt.com/docs/build-skills) · [Skill 評測](https://developers.openai.com/blog/eval-skills) |

核心介面是 Markdown、JSON、JSON Lines 與本機 Git 工作樹。Group 名稱可明列，也可來自既有本機 remote。CI、IDE、模型、工單系統及發布服務由採用者選擇。執行時只需這份專案的原創實作。
