---
name: skill-optimizer
description: Compare skill revisions, diagnose missed or unwanted activation, and check for regressions before removing instructions or releasing a change.
metadata:
  tags: skills, optimization, benchmarking, activation, regressions, prompt-engineering
---

# Evaluate a skill change

1. Name the behavior to improve, a nearby task that should skip the skill, and the critical behaviors to preserve. Define pass and fail examples before reading results.
2. Use the [paired comparison](rules/benchmark-loop.md). Match the model, prompt, tools, and evidence across conditions. Measure discovery separately from following a supplied instruction. Record any missing runs.
3. For incorrect selection, inspect [activation](rules/activation-design.md). For missed steps after selection, isolate the instruction with [regression triage](rules/regression-triage.md). For repeated guidance, use the [context checklist](rules/context-budget.md).
4. Change one behavior at a time. Rerun the failing case, the neighboring control, then the comparison. Retain a rule if its removal weakens a critical behavior or the evidence is inconclusive.
5. Report the counts, differences, cost when measured, and limitations against the [release checks](rules/release-gates.md).

Example — If approval is requested on 4/4 controls and 2/4 revised runs, hold the revision even if its aggregate score rises. Identify the conflicting instruction, then test both a fresh request and a previously approved continuation.
