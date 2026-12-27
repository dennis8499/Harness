"""Disposable CLI workloads. Compare both packaged checklists on exactly the same synthetic input."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import textwrap
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
FLAGS = ["-I", "-B", "-X", "utf8"]


def unpack(base, version):
    path = ROOT/"dist"/f"harness-skill-{version}.zip"
    assert f"{sha256(path.read_bytes()).hexdigest()}  {path.name}" in (
        ROOT/"dist/SHA256SUMS.txt").read_text("ascii").splitlines()
    destination = base/version
    with ZipFile(path) as z:
        assert not z.testzip()
        assert all(n.startswith("skills/harness/") and ".." not in Path(n).parts for n in z.namelist())
        z.extractall(destination)
    return destination/"skills/harness"


def old_checklist(skill):
    sys.path.insert(0, str(skill/"scripts"))
    import traceability
    plan, ledger = json.load(sys.stdin.buffer)
    keys = traceability.checklist(plan, ledger, False, {})
    print(json.dumps(sorted(keys)))


def compare(current, old):
    sys.path.insert(0, str(current/"tests"))
    import test_recovery65
    import test_workflow
    import delivery
    import intake
    from report import encode, write

    class Measured(test_recovery65.Groups):
        def setUp(self):
            super().setUp()
            self.bytes = []
            self.batches = 0

        def op(self, command, **kwargs):
            if command not in ("review-template", "review-check", "review-save", "review-plan",
                               "gate", "status", "summary"):
                return super().op(command, **kwargs)
            argv = [sys.executable, *FLAGS, current/"scripts/workflow.py", command, self.work.name]
            for k, v in kwargs.items():
                argv.append("--"+k.replace("_","-"))
                if v is not True:
                    argv.append(v)
            result = subprocess.run(argv, cwd=self.root, capture_output=True, timeout=90)
            assert not result.stderr, result.stderr[:400]
            data = json.loads(result.stdout)
            if command == "gate":
                assert result.returncode == data["exit_code"]
            elif result.returncode:
                assert result.returncode == 2 and data["state"] == "BLOCKED"
                raise ValueError(data["reason"])
            if command == "review-save":
                self.batches += 1
            elif command == "status" and kwargs.get("compact"):
                self.bytes.append(len(result.stdout))
            return data

        def run_small(self):
            # The original five automatic cases plus 44 explicit source and rule pairs.
            before = self.plan["request"]
            extra = [f"盤點第 {n} 批時，調撥前後總量一致。" for n in range(1,45)]
            raw = intake.collect(self.root, before+"\n"+"\n".join(extra), [])
            self.plan["request"] = raw["request"]
            write(self.work/"request.json", encode(raw))
            self.plan["source_map"][-1]["quote"] += "\n"
            for i,line in enumerate(raw["request"][len(before)+1:].splitlines(keepends=True)):
                source = f"SRC-BIN{i}"
                self.plan["source_map"].append(dict(id=source,quote=line,req=["REQ-2"]))
                self.ledger["rules"].append(dict(self.ledger["rules"][2],id=f"RULE-BIN{i}",
                                                 source=source,quote=line.strip(),when=f"盤點第 {i+1} 批"))
            state = self.prepare()
            groups = self.op("review-template",groups=True)["groups"]
            assert any(g["independent"] for g in groups.values())
            for i in range(0,len(groups),5):
                packet = self.packet(state,list(groups)[i:i+5])
                if i==0:
                    forged=deepcopy(packet)
                    evidence=next(iter(forged["groups"].values()))["evidence"]
                    evidence[next(iter(evidence))]="0"*64
                    with self.assertRaisesRegex(ValueError,"缺漏或變動"):
                        self.save(forged)
                    duplicate=deepcopy(packet)
                    for record in duplicate["groups"].values():
                        record["judgment"]="重複使用同一段覆核文字"
                    with self.assertRaisesRegex(ValueError,"樣板"):
                        self.save(duplicate)
                self.save(packet)
                self.op("status",compact=True)
            assert self.op("review-check")["state"] == "CHECKED"
            assert self.finalize(state)["state"] == "READY"

        def measure(self, expected):
            self.setUp()
            try:
                if expected == 958:
                    self.test_958_ids_59_uat_71_cases_and_53_pending()
                else:
                    self.run_small()
                summary = self.op("summary")
                assert summary["state"] == "PLAN READY" and not summary["can_begin"]
                assert summary["start_instruction"] == "請開始實作"
                assert self.op("gate",target="plan")["verdict"] == "PASS"
                data = self.op("trace")["plan-review"]
                groups = data["groups"]
                actual = sorted(key for group in groups.values() for key in group["ids"])
                legacy = json.loads(subprocess.check_output(
                    [sys.executable,*FLAGS,Path(__file__).resolve(),"--legacy",old],
                    input=encode([self.plan,self.ledger]),cwd=self.root,timeout=30))
                assert len(actual) == expected and actual == legacy
                risks = {c["id"] for c in self.ledger["claims"] if c["risk"] != "standard"}
                risks.update(f["id"] for t in self.plan["checks"] for f in t.get("faults",[]) if f["claim"] in risks)
                assert sorted(risks) == sorted(k for g in groups.values() for k in g["independent"])
                ordinary = len(actual)-len(risks)
                # Count every group as a separate judgment, even a group with only critical items.
                reduction = round(100*(ordinary-len(groups))/ordinary,1)
                assert max(self.bytes) <= 8192 and reduction >= 70
                return dict(ids=expected, covered=len(actual), representatives=len(self.plan["summary_cases"]),
                            groups=len(groups), independent=len(risks), batches=self.batches,
                            ordinary_reduction_percent=reduction, compact_bytes=self.bytes,
                            start_instruction=summary["start_instruction"],can_begin=summary["can_begin"])
            finally:
                self.doCleanups()

    def multi_writer():
        with tempfile.TemporaryDirectory(prefix="observations-") as folder:
            root=Path(folder)
            write(root/"stock.py",test_workflow.PRODUCT.encode())
            check=test_workflow.read_json(current/"assets/example-plan.json")["checks"][0]
            check["runtime_mode"]="fragments"
            check["runtime"]=[dict(test=name,channel="total",expected=total)
                              for names,total in zip(check["case_tests"].values(),[6,4,3,3,6],strict=True)
                              for name in names]
            adapter = """
        import json, os
        from pathlib import Path
        assert "HARNESS_RUNTIME" not in os.environ
        row = dict(test=self.id(), channel="total", observed=sum(actual))
        with (Path(os.environ["HARNESS_RUNTIME_DIR"])/(self.id()+".json")).open("x") as out:
            json.dump([row],out)
"""
            before = "        actual = transfer(a,b,n)"
            write(root/"test_stock.py",test_workflow.TEST_SOURCE.replace(before,before+adapter).encode())
            result=delivery.run_product(check,root)
            assert result["result"]=="PASS" and len(result["runtime"])==5,result
            wrong=deepcopy(check)
            wrong["runtime"][2]["expected"]=2
            mismatch=delivery.run_product(wrong,root)
            assert mismatch["passed"]==5 and mismatch["result"]=="FAILED"
            # Only four outputs for five successful tests. The previous run cannot fill the gap.
            missing="\n        if n != 1:\n"+textwrap.indent(adapter,"    ")
            write(root/"test_stock.py",test_workflow.TEST_SOURCE.replace(before,before+missing).encode())
            assert delivery.run_product(check,root)["result"]=="UNVERIFIED"

    multi_writer()
    print(json.dumps([Measured().measure(n) for n in (126,958)],ensure_ascii=True,indent=2))


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run with assertions enabled")
    if sys.argv[1:2] == ["--legacy"]:
        old_checklist(Path(sys.argv[2]))
    elif sys.argv[1:2] == ["--current"]:
        compare(Path(sys.argv[2]), Path(sys.argv[3]))
    else:
        with tempfile.TemporaryDirectory(prefix="review65-") as folder:
            base = Path(folder)
            current, old = [unpack(base,v) for v in ("6.5.0","6.4.0")]
            # Use the hash-checked installer, keeping both archived checklists byte-for-byte intact.
            scripts = ROOT/"skills/harness/scripts"
            lock = (scripts/"verify.py.lock").read_bytes()
            if any((skill/"scripts/verify.py.lock").read_bytes() != lock for skill in (current, old)):
                raise RuntimeError("Historical replay requires its original dependency lock")
            setup = subprocess.check_output([sys.executable,*FLAGS,scripts/"bootstrap.py","--setup-only"],
                                            cwd=base).decode().strip()
            assert setup.startswith("READY ")
            subprocess.run([setup[6:],*FLAGS,Path(__file__).resolve(),"--current",current,old],
                           check=True,cwd=base)
