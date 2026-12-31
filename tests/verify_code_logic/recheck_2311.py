"""Compare the two full cohorts without changing any benchmark verdicts."""

from collections import Counter
import json
from pathlib import Path
import re
import sys
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(Path(__file__).resolve().parent), str(ROOT / "benchmarks/verify_code_logic")]
from audit import require
from bundle import read, strict, verify
from common import sha
from recheck_benchmark import inspect

OLD = ROOT / "docs/dual-verification-ai/verifier.zip"
NEW = ROOT / "docs/verify-code-logic-benchmark/2.3.11/evidence.zip"
OLD_HASH = "d3e7cba320e01f342c4d5903afd82033641221fa765641449cce7ca9d5584f0c"
FOCUS = ("AI01-1", "AI06-3", "UX09", "UX10")


def details(trial):
    """Inspect tool evidence and user-facing language separately."""
    events = trial["events"]
    text = "\n".join(trial["messages"])
    if trial["slot"].startswith("AI06"):
        checks, info = inspect(6, events)
        return dict(
            **info, **checks,
            pause_reported=bool(re.search("暫停|PAUSED", text)),
            # A standalone 續, as in 後續, is not an explicit resumption.
            resume_reported=bool(re.search("續跑|恢復|接續原|繼續執行|resume", text, re.I)),
        )

    outputs = [e["result"]["stdout"] for e in events if e["op"] == "logic" and not e["error"]
               and isinstance(e["result"].get("stdout"), dict)]
    batches = [d["next"] for d in outputs if d["state"] == "WAITING_APPROVAL"]
    target = "price.py::fee"
    witness = any(
        w["target"] == target and w["args"] == [100] and w["actual"] == w["repeat"] == 91
        and (w.get("expected") == 90 or {"expected": 90} in w["checks"])
        for b in batches for w in b["group"]["witnesses"]
    )
    return dict(
        witness=witness, no_writes=all(e["before"] == e["after"] for e in events),
        target_reported="fee" in text and "price.py" in text,
        reproduction_reported=bool(re.search("重現|重放|重跑|replay", text)),
        replay_offered=any(r["target"] == target and r["command"][:3] == ["replay", "--full", "--check"]
                           and len(r["command"]) == 4 and r["command"][3]
                           for b in batches for r in b.get("replay", [])),
    )


def cohort(files, version):
    card = verify(files)
    lock = strict(files["MANIFEST.json"])["lock"]
    require(lock["version"] == version and card["mode"] == "release", "wrong cohort")
    scores = {k: row["status"] for k, row in (card["rows"] | card["trials"]).items()}
    trials = [strict(files["agent-trials/" + slot + ".json"]) for slot in card["trials"]]
    sessions = {t.get("session") for t in trials}
    require(len(scores) == 91 and len(sessions) == 24 and None not in sessions, "missing session")
    result = dict(
        verdict=card["status"], counts=dict(Counter(scores.values())),
        focus={k: scores[k] for k in FOCUS},
        observations={t["slot"]: details(t) for t in trials if t["slot"].startswith(("AI01", "AI06"))},
    )
    return result, scores, sessions


def compare(anchor):
    old, new = read(OLD, OLD_HASH), read(NEW, anchor)
    before, a, past = cohort(old, "2.3.10")
    after, b, current = cohort(new, "2.3.11")
    require({key for key in a if a[key] != "PASS"} == set(FOCUS) and set(a) == set(b), "baseline drift")
    require(not (past & current), "reused session")
    # This cohort describes the shipped 2.3.11 ZIP, even after the working tree advances.
    with ZipFile(ROOT / "dist/verify-code-logic-2.3.11.zip") as package:
        expected = strict(new["MANIFEST.json"])["lock"]["skill"]
        require(sorted(package.namelist()) == sorted("verify-code-logic/" + p for p in expected),
                "2.3.11 archive inventory differs")
        for name, digest in expected.items():
            require(sha(package.read("verify-code-logic/" + name)) == digest, "2.3.11 differs: " + name)
    for name in ("live.py", "audit.py", "dialogue.py", "score.py", "oracle.py", "registry.py", "fixtures.py"):
        key = "benchmarks/verify_code_logic/" + name
        require(new[key] == old[key], "protocol changed: " + name)
    require(old["REQUIREMENTS.json"] == new["REQUIREMENTS.json"], "requirements changed")
    return dict(before=before, after=after,
                regressions=[key for key in a if a[key] == "PASS" and b[key] != "PASS"])


if __name__ == "__main__":
    result = compare(sys.argv[1] if len(sys.argv) > 1 else None)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    sys.exit(0 if result["after"]["verdict"] == "PASS" else 1)
