"""Version-8 independent evidence. Neither the host log nor the signers come from the work."""
from __future__ import annotations
import json
import os
from pathlib import Path
import subprocess
import tempfile

from reconcile import read_json, require, text
from report import digest, encode
from workspace import child


def statement(work, data, stage):
    """The producer exports this statement after observing the review and its output."""
    binding = read_json(child(work, "evidence-policy.json"))
    # These indexes are derived after submission from the separately checked inputs.
    body = {k:v for k,v in data.items() if k not in ("signature", "group_reviews","reference_hashes")}
    if body.get("grouped"):
        body.pop("coverage",None)
    return dict(schema=1, work=work.name, instance=binding["instance"], stage=stage,
                subject=data["subject"], by=data["by"], dispatch_id=data["delegation"]["dispatch_id"],
                sha256=digest(encode(body)))


def external(work, key):
    value = os.environ.get(key)
    require(text(value), f"缺少外部可信來源 {key}")
    source = Path(value)
    require(source.is_absolute() and source.resolve() == source and source.is_file()
            and not source.is_relative_to(work.parents[2]), f"{key} 必須來自專案外的可信唯讀檔")
    return source


def confirm(work, data, stage):
    envelope = statement(work, data, stage)
    who = data["by"]
    if data["delegation"]["selection"] != "human":
        log = external(work, "HARNESS_HOST_EVENTS")
        matches = []
        with log.open(encoding="utf-8-sig") as source:
            for line in source:
                record = json.loads(line)
                if record["dispatch_id"] == envelope["dispatch_id"]:
                    matches.append(record)
        require(matches == [envelope], "宿主派工查無唯一同版審查輸出")
        return
    signers = external(work, "HARNESS_ALLOWED_SIGNERS")
    sig = data.get("signature")
    require(text(sig) and sig.startswith("-----BEGIN SSH SIGNATURE-----")
            and len(sig) < 16384, "缺少獨立真人 SSH 簽署")
    with tempfile.TemporaryDirectory(prefix="harness-verify-") as directory:
        path = Path(directory) / "statement.sig"
        path.write_bytes(sig.replace("\r\n","\n").encode("ascii"))
        try:
            result = subprocess.run(["ssh-keygen","-Y","verify","-f",str(signers),"-I",who,
                                     "-n","harness-review-v8","-s",str(path)],
                                    input=encode(envelope),capture_output=True,timeout=15)
        except subprocess.TimeoutExpired as exc:
            raise ValueError("驗證真人簽署逾時") from exc
        require(result.returncode == 0, "真人審查者或簽署不符")
