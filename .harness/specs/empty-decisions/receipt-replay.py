"""Replay review12 against the two local release ZIPs, each in a fresh interpreter."""
import hashlib
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
OLD = HERE.with_name("review12")


def read(path):
    return json.loads(path.read_bytes())


def replay(row, losses):
    archive = HERE.parents[2] / "dist" / row["archive"]
    if hashlib.sha256(archive.read_bytes()).hexdigest() != row["sha256"]:
        raise ValueError(f"Release archive changed: {archive}")
    sys.path.insert(0, str(archive / "skills" / "harness" / "scripts"))
    import test_protection

    plan = read(OLD / "plan.json")
    ledger = read(OLD / "verification" / "ledger.json")
    review = read(OLD / "implementation-review.json")
    proof = "evidence/a162408cd7f7581bfa9767cea873f5a2b418b5eebca28f506c5830253b686b01.json"
    if ledger["decisions"] != [] or not (OLD / proof).is_file():
        raise ValueError("Historical evidence is unavailable")

    def check(data=ledger, notes=review, proofs=None):
        if proofs is None:
            proofs = {"TEST-2": proof}
        try:
            test_protection.validate(OLD, plan, data, losses, notes, proofs)
        except ValueError as exc:
            return str(exc)
        return "PASS"

    result = check()
    print(row["version"], result, flush=True)
    if row["version"] == "7.0.3":
        if result != "decisions 不可空白":
            raise AssertionError(result)
        return
    if result != "PASS":
        raise AssertionError(result)
    key, = losses
    note = review["test_protection"][key]
    variants = [{}, {key: dict(note, quote="wrong")}, {key: dict(note, test="missing")},
                {key: dict(note, decision="DEC-NONE", basis="wrong")}]
    invalid = [check(notes=dict(review, test_protection=item)) for item in variants]
    malformed = (None, {}, False, "", [None], [{}], [{"id": "X"}, {"id": "X"}])
    invalid.extend(check(data=dict(ledger, decisions=value)) for value in malformed)
    invalid.append(check(data={k: v for k, v in ledger.items() if k != "decisions"}))
    invalid.append(check(proofs={}))
    if "PASS" in invalid or len(invalid) != 13:
        raise AssertionError(invalid)
    print(len(invalid), "invalid variants blocked")


if __name__ == "__main__":
    record = read(HERE / "receipt-replay.json")
    if len(sys.argv) == 1:
        for i in (0, 1):
            subprocess.run([sys.executable, "-I", "-B", "-X", "utf8", __file__, str(i)], check=True)
    else:
        replay(record["results"][int(sys.argv[1])], record["losses"])
