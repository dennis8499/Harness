"""Synthetic evidence for disposable lifecycle tests only."""
from delivery import journal, last


def synthetic_notes(work, keys, subject=None):
    events = journal(work) if subject else []
    notes = {}
    for index, key in enumerate(sorted(keys)):
        event = last(events, "check", check=key, subject=subject)
        path = event["proof"] if event else (
            "plan.json" if key.startswith(("SRC-", "TASK-", "TEST-")) else "verification/ledger.json")
        content = (work/path).read_text("utf-8-sig")
        marker = '"result"' if event else '"request"' if path == "plan.json" else '"goal"'
        quote = next(line.strip() for line in content.splitlines() if marker in line)
        notes[key] = dict(judgment=f"合成觀測 {index} 僅供流程測試", evidence=dict(file=path, quote=quote))
    return notes
