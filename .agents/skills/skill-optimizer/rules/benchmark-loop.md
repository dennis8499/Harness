---
name: benchmark-loop
description: Paired comparisons with explicit controls and a fixed budget
---

# Compare like with like

- Set the budget and reserve a slot for each condition on each prompt. For 30 calls on one model, use ten prompts with no skill, the original, and the candidate. For cross-model claims, repeat the same matrix on each target model and report each separately.
- Cover core capabilities, an easy-to-miss requirement, a nearby negative control and a noisy request. Freeze the prompts, criteria and model settings. Use synthetic data and a clean project for each run.
- For discovery, leave the skill unnamed and record selection evidence. For instruction quality, supply the text directly and vary only the text. For a tool dependency, hold the skill constant while changing tool availability.
- Save the revision or digest, date, model, scenario, condition, outcome, and observed usage. Mark failed or missing runs separately. Compare matched runs only.

| Model and criterion | No skill | Original | Candidate | Candidate − original |
|---|---|---|---|---|
| Example, approval requested | 4/4 | 4/4 | 2/4 | −2/4 |

Report lost and gained cases separately. If every condition fails, check the fixture and rubric before rewriting the skill. A single small comparison can identify a regression but cannot establish that a rule is universally redundant.
