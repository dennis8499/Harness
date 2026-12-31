# Codex skill invocation

For the layout and supported settings see the [Codex skill guide](https://learn.chatgpt.com/docs/build-skills).

## Choose who starts the workflow

Every SKILL.md requires a name and description. Choose a stable, task-specific name. Describe when to use the skill and its nearest exclusion.

By default, Codex can select a skill implicitly. Users can also name it explicitly. To require an explicit request in Codex, put this in the skill's agents/openai.yaml file, preserving existing fields.

```yaml
policy:
  allow_implicit_invocation: false
```

For example, an optional release checklist could require a direct `$release-check` request. Test both a routine review and a named request in fresh sessions. A failed read or missing file is a setup problem, so verify installation before interpreting non-selection.

## Know what the model receives

Codex CLI 0.176.0 and later omit descriptions from the initial skill list by default. Names and locations still matter. The picker can display descriptions, and clients or settings can differ. Check the target client before attributing an activation change to a description.

A repository skill belongs in `.agents/skills/<name>/SKILL.md` along the path from the project root to the working directory. A distribution under `skills/` needs installation before testing discovery. Check for duplicate installations, especially when comparing revisions.

## Decide whether to split

Give a branch its own skill when it has an independent trigger and useful outcome. Otherwise link to a reference at the decision point. Keep shared procedures available in each independently installed package. A router can suggest a named skill to the user when explicit invocation is required.
