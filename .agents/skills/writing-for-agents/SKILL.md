---
name: writing-for-agents
description: Write or revise instructions for agents in SKILL.md, AGENTS.md, CLAUDE.md, and their linked references. Use skill-optimizer for measured comparisons.
---

# Write instructions an agent can follow

Identify the reader, the decision they must make, and the observable result. Start with a realistic request. Walk it through the proposed instructions and check that each step has a clear stopping condition.

## Place the rule where it is needed

- Keep one-off preferences in the request. Reserve repository guidance for durable conventions that apply throughout its directory scope and cannot be inferred cheaply from the project.
- For a reusable workflow, read [Codex skill mechanics](SKILL-MECHANICS.md) before choosing the name, description, and invocation policy.
- Keep steps every run needs in the entry point. Put branch-specific instructions and long tables in a linked reference. State the trigger, action, and destination in the same sentence.
- Keep a rule with its exceptions and its completion check. Choose a single authoritative source for each rule. Point to the command or manifest for facts that change with the environment.

Example — “When importing a legacy CSV, map the old headers using `references/legacy-columns.md` and report unmapped columns before writing.” In a real skill, verify that the relative link resolves in the installed copy.

## Make decisions checkable

1. Lead with the distinctive action or condition. Use the same term throughout. Combine synonyms, and name separate branches when they need different actions.
2. State what evidence completes a step and what to do if evidence is missing. “Account for each changed file in the review” gives a clearer endpoint than “review thoroughly.”
3. Keep permission boundaries explicit. Pair a required stop with the next safe action. If a later step causes premature work, move it behind its prerequisite.
4. Test a normal request, an exception, and a nearby task that should bypass the workflow. Check the paths the agent actually followed. Remove duplication, then compare behavior before deleting a unique rule.
