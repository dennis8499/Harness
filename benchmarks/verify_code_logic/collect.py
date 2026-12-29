"""Capture CLI output and primary observations only. No expected classifications here."""

from copy import deepcopy
import json
from pathlib import Path
import tempfile
import time
import uuid

from common import SKILL, PY, cli, process, install, tree, get, stamp, public, sha, now
from fixtures import put, price, evidence, fee_source, fee_test
from registry import CLAIMS

GROUPS = sorted({c["group"] for c in CLAIMS.values()} - {"audit", "live"})


class Lab:
    def __init__(self, base, group, fetch=False):
        self.base = base
        self.root = base / "project"
        self.root.mkdir()
        self.work = base / "work"
        self.ev = base / "evidence.json"
        self.checks = base / "checks"
        self.fetch = fetch
        self.data = dict(group=group, id=uuid.uuid4().hex, started=now(), events={}, inputs={})
        self.target = None

    def snapshot(self):
        return {
            p.relative_to(self.base).as_posix(): p.read_text("utf8")
            for p in self.base.rglob("*")
            if p.is_file()
            and p.relative_to(self.base).parts[0] not in ("work", "cold", "crash", "nested", "deny", "more")
            and ".agents" not in p.parts
            and "__pycache__" not in p.parts
        }

    def execute(self, label, *args, save=(), custom=None, **kw):
        inputs = self.snapshot()
        tag = stamp(inputs)
        self.data["inputs"][tag] = inputs
        prior = tree(self.root)
        record = custom() if custom else cli(self.base, *args, **kw)
        record.update(input=tag, before=stamp(prior), after=stamp(tree(self.root)))
        self.data["events"][label] = record
        out = record["stdout"]
        if not isinstance(out, dict):
            return {}
        path = out.get("report") or out.get("coverage")
        if path:
            target = Path(path.replace("$TMP", str(self.base))).parent.resolve()
            if not target.is_relative_to(self.base):
                raise ValueError("receipt outside scratch directory")
            self.target = target
            files = {}
            for name in save:
                file = target / (name + ".json")
                if file.exists():
                    files[name] = public(get(file), self.base)
            record["files"] = files
        return out

    def full(self, label, *args, **kw):
        kw.setdefault(
            "save", ("results", "coverage", "functions", "questions", "counterexamples", "proofs")
        )
        return self.execute(label, "full", "--executor", "local", "--examples", "12", *args, **kw)

    def single(self, label, *args):
        return self.execute(
            label, "run", "--checks", self.checks, "--examples", "20", *args, save=("results",)
        )

    def cycle(self, label, *args):
        return self.execute(
            label,
            "cycle",
            "--executor",
            "local",
            "--examples",
            "12",
            "--evidence",
            self.ev,
            *args,
            save=("coverage", "results", "counterexamples"),
        )

    def install(self):
        where = self.root / ".agents/skills/verify-code-logic"
        self.execute(
            "preview",
            custom=lambda: process(
                [*PY, SKILL / "scripts/install.py", "--target", self.root, "--check"], self.base
            ),
        )
        self.data["preview_created"] = where.exists()
        self.execute("first", custom=lambda: install(self.base))
        self.data["installed"] = tree(where)
        self.execute("again", custom=lambda: install(self.base))
        put(where / "SKILL.md", "personal notes")
        self.execute("custom", custom=lambda: install(self.base))
        self.data["custom"] = (where / "SKILL.md").read_text("utf8")

    def inventory(self):
        price(self.base)
        put(self.root / "node_modules/example/skip.js", "throw Error();")
        self.execute("scan", "scan")
        self.data["inventory"] = public(get(self.work / "inventory.json"), self.base)
        self.execute("ready", "prepare")
        put(self.root / "requirements.txt", "absent-synthetic-vcl-679==0.0.0\n")
        put(
            self.root / "demo.csproj",
            '<Project><PropertyGroup><UseWPF>true</UseWPF></PropertyGroup><ItemGroup><PackageReference Include="Demo" Version="1.2.3" /></ItemGroup></Project>',
        )
        self.execute("missing", "prepare")
        self.execute("tk_guard", "prepare", "--with-tk")
        self.execute("bad_bundle", "prepare", "--dotnet-bundle", self.base / "missing.json")
        if self.fetch:
            (self.root / "requirements.txt").unlink()
            (self.root / "demo.csproj").unlink()
            self.execute("fetch", "prepare", "--fetch", offline=False)

    def terms(self):
        price(self.base)
        evidence(self.base)
        spec = get(self.ev)
        items = [
            dict(
                id="TERM-price",
                context="shop",
                name="Price",
                definition="after discount",
                source="README.md",
                quote="Spend at least",
            ),
            dict(id="ALIAS-fee", name="Fee", term="TERM-price", source="price.py", quote="def fee("),
        ]
        spec["language"] = dict(reviewed=True, items=items)
        put(self.ev, spec)
        args = ["glossary", "--evidence", self.ev]
        initial = self.execute("terms", *args)
        reply = self.base / "reply.json"
        put(
            reply,
            dict(
                language=dict(
                    revision=initial["revision"],
                    answers={
                        q["id"]: dict(choice="A", quote="approved for shop") for q in initial["questions"]
                    },
                )
            ),
        )
        resolve = ["resolve", "--file", reply, "--evidence", self.ev]
        self.execute("preview", *resolve, "--preview")
        self.data["preview_written"] = (self.work / "language-answers.json").exists()
        self.execute("approve", *resolve)
        self.execute("accepted", *args)
        items[0]["definition"] = "before discount"
        put(self.ev, spec)
        self.execute("changed", *args)
        self.execute("stale", *resolve)
        items[1]["term"] = "TERM-absent"
        put(self.ev, spec)
        self.execute("orphan", *args)

    def engines(self):
        price(self.base)
        evidence(self.base, ("fee", "broken", "empty", "shrunk"))
        path = self.checks / "ledger.json"
        valid = get(path)
        for name, ref in (
            ("misquote", dict(path="price.py", quote="wrong method")),
            ("wrong_role", dict(path="README.md", quote="Spend")),
        ):
            ledger = deepcopy(valid)
            ledger["checks"][0]["sources"] = [ref]
            put(path, ledger)
            self.single(name, "--preflight")
        put(path, valid)
        self.single("preflight", "--preflight")
        self.single("engine")
        self.execute("replay", "replay", "--checks", self.checks, "--check", "shrunk")
        for key, p in [
            ("product", self.root / "price.py"),
            ("model", self.checks / "model.py"),
            ("check", path),
            ("adapter", self.checks / "support/bridge.py"),
        ]:
            old = p.read_bytes()
            p.write_bytes(old + b"\n")
            self.execute(key, "status", "--checks", self.checks)
            if key == "product":
                self.execute("stale_replay", "replay", "--checks", self.checks, "--check", "fee")
            p.write_bytes(old)
            self.execute(key + "_restored", "status", "--checks", self.checks)

    def discount(self):
        for label, amount, op in [("clean", 10, ">="), ("one", 9, ">="), ("edge", 10, ">")]:
            price(self.base, amount, op)
            self.full(label)
        price(self.base)
        (self.root / "verify-logic.json").unlink()
        self.full("unknown")
        for style in ("weak", "empty", "skip", "unrelated"):
            price(self.base, tests=style)
            self.full(style)
        put(self.root / "price.py", "def fee(n:int):return n+0\n")
        put(
            self.root / "test_price.py",
            "import unittest,price\nclass T(unittest.TestCase):\n def test_identity(self):self.assertEqual(price.fee(4),4)\n",
        )
        put(
            self.root / "verify-logic.json",
            dict(rules=[dict(text="identity", target="price.py::fee", expect="n")]),
        )
        self.full("equivalent")
        price(self.base)
        self.full("restored")

    def rates(self):
        put(
            self.root / "app.py",
            "import sys\nsys.path.insert(0,'lib')\nfrom rates import RATE\ndef fee(n:int):return n*RATE\n",
        )
        put(self.root / "lib/rates.py", "RATE = 3\n")
        put(self.root / "other.py", "def independent(n:int):return n+2\n")
        put(
            self.root / "verify-logic.json",
            dict(
                rules=[
                    dict(text="triple", target="app.py::fee", expect="n*3"),
                    dict(text="add two", target="other.py::independent", expect="n+2"),
                ]
            ),
        )
        self.full("initial")
        put(self.root / "lib/rates.py", "RATE = 5\n")
        self.full("incremental", "--incremental")
        self.full("fresh", work="cold")
        put(self.root / "lib/rates.py", "RATE = 3\n")
        self.full("restored", "--incremental")

    def proof(self):
        put(
            self.root / "calc.py",
            "def sign(x:int):\n if x>=0:return 1\n return 0\ndef pair(x:int):\n return sign(x)+sign(x)\n",
        )
        put(
            self.root / "test_calc.py",
            "import unittest\nfrom calc import pair\nclass T(unittest.TestCase):\n def test_both(self):\n  self.assertEqual(pair(0),2)\n  self.assertEqual(pair(-1),0)\n",
        )
        rules = [
            dict(target="calc.py::" + name, text=name, expect=f"{i} if x>=0 else 0")
            for i, name in enumerate(["sign", "pair"], 1)
        ]
        put(self.root / "verify-logic.json", dict(rules=rules))
        self.full("proof")
        self.execute("paths", "paths", "--check", "pair", "--group", "flow")
        self.execute("replay", "replay", "--full", "--proofs", "--executor", "local")
        p = self.target / "proofs.json"
        old = p.read_bytes()
        put(p, dict(forged=True))
        self.execute("corrupt", "replay", "--full", "--proofs", "--executor", "local")
        p.write_bytes(old)
        put(self.root / "verify-logic.json", dict(rules=rules[1:]))
        self.full("unknown", "--incremental")

    def paths(self):
        put(
            self.root / "choices.py",
            """def choose(a:bool,b:bool):
 x=0
 if a:x+=1
 if b:x+=2
 return x
def impossible(a:int):
 if a>0:
  if a<0:return 9
 return 0
def opaque(a):
 if a>0:
  if a<0:return 9
 return 0
def steps(n:int):
 while n>0:n-=1
 return n
def descend(n:int):
 if n<=0:return 0
 return descend(n-1)
""",
        )
        for bound in ("1", "2"):
            self.full("bound" + bound, "--loop-bound", bound, "--recursion-bound", bound,
                      "--flow-state-limit", "0" if bound == "1" else "4096")
            for key in ("choose", "impossible", "opaque", "steps", "descend"):
                self.execute(
                    key + bound, "paths", "--check", key, "--group", "flow" if key == "descend" else "path"
                )

    def decisions(self):
        put(self.root / "add.py", "def first(n:int):return n+1\ndef second(qty:int):return qty+1\n")
        self.full("missing")
        questions = get(self.target / "questions.json")
        group = dict(
            unit="TWD",
            source="approved fee",
            rules=[dict(text="fee", when="True", expect="x+1")],
            targets=[dict(id=q["id"], unit="TWD", map={"x": q["inputs"][0]}) for q in questions],
        )
        policy = self.base / "policy.json"
        cmd = ["resolve", "--file", policy, "--executor", "local"]
        before = tree(self.work)
        put(policy, dict(groups=[group]))
        self.execute("preview", *cmd, "--preview")
        group["targets"][0]["unit"] = "USD"
        put(policy, dict(groups=[group]))
        self.execute("unit", *cmd, "--preview")
        group["targets"][0]["unit"] = "TWD"
        group["rules"].append(dict(text="tax", when="True", expect="x+2"))
        put(policy, dict(groups=[group]))
        self.execute("conflicts", *cmd, "--preview")
        self.execute("reject", *cmd)
        self.data["readonly"] = tree(self.work) == before
        group["rules"].pop()
        put(policy, dict(groups=[group]))
        self.execute("accept", *cmd, save=("coverage",))
        item = get(self.target / "coverage.json")["functions"][0]
        source = item["rule_evidence"][0]
        put(
            policy,
            dict(
                changes=[
                    dict(
                        id=source["decision"],
                        operation="replace",
                        previous=item["decision_stamp"],
                        rules=[dict(text="remove fee", expect=source["mapping"]["x"])],
                    )
                ]
            ),
        )
        self.execute("replace", *cmd)
        self.execute("stale", *cmd, "--preview")

    def cycle_flow(self):
        price(self.base, 9)
        evidence(self.base)
        old = self.cycle("waiting")
        reply = self.base / "reply.json"
        for choice in ("defer", "approve"):
            put(
                reply,
                dict(
                    id=old["next"]["group"]["id"],
                    revision=old["revision"],
                    action=choice,
                    quote="defer" if choice == "defer" else "fix price and regression",
                    scope=["price.py", "test_price.py"],
                ),
            )
            self.cycle(choice, "--file", reply)
        cmd = [
            *PY,
            "-c",
            "import sys,unittest;sys.path.insert(0,'.');unittest.main(module=None,argv=['','test_price'])",
        ]
        put(self.root / "test_price.py", fee_test("regression"))
        self.execute("red", custom=lambda: process(cmd, self.base, cwd=self.root))
        put(self.root / "price.py", fee_source())
        self.execute("green", custom=lambda: process(cmd, self.base, cwd=self.root))
        self.cycle("targeted", "--targeted")
        self.cycle("done", "--resume")
        self.execute("gates", "coverage", "--evidence", self.ev, "--blockers", "--delta")

    def scale(self):
        put(
            self.root / "a.py",
            "def heavy(n:int):\n if n>0:return heavy(n-1)+heavy(n-1)\n if n<0:return -1\n return 0\n",
        )
        for start in range(0, 1224, 32):
            put(
                self.root / f"m{start}.py",
                "".join(f"def f{i}():return {i}\n" for i in range(start, min(1224, start + 32))),
            )
        self.full("early", "--batch-size", "1", "--max-batches", "2", "--slice-seconds", "0.25", save=())
        self.execute("progress", "coverage", "--hotspots")
        self.full("done", "--resume", save=(), timeout=1200)
        args = ["paths", "--check", "heavy", "--limit", "2", "--group", "flow"]
        p = self.execute("page1", *args)
        if p.get("next_cursor"):
            self.execute("page2", *args, "--cursor", p["next_cursor"])
            self.execute("wrong", "paths", "--check", "f0", "--cursor", p["next_cursor"])

    def languages(self):
        sources = {
            "price.py": ("fee", "def fee(n:int):\n if n>=1:return V\n return 0\n"),
            "Meter.cs": ("Read", "class Meter {public static int Read(int n){if(n>=1)return V;return 0;}}"),
            "Rate.java": (
                "due",
                "public class Rate {public static int due(int n){if(n>=1)return V;return 0;}}",
            ),
            "levy.ts": ("levy", "export function levy(n:number){if(n>=1)return V;return 0;}"),
            "tax.mjs": ("tax", "export function tax(n){if(n>=1)return V;return 0;}"),
        }
        put(
            self.root / "verify-logic.json",
            dict(
                rules=[
                    dict(text="tier", target=k + "::" + name, expect="2 if n>=1 else 0")
                    for k, (name, _) in sources.items()
                ]
            ),
        )
        for name, v in [("valid", "2"), ("seed", "3")]:
            for path, (_, s) in sources.items():
                put(self.root / path, s.replace("V", v))
            self.execute(
                name,
                "full",
                "--timeout",
                "120",
                "--examples",
                "12",
                save=("results", "functions", "coverage"),
                timeout=720,
            )

    def isolation(self):
        put(
            self.root / "probe.py",
            """def probe(n:int):
 import os
 import socket
 return [os.environ.get("VCL_HOST_MARKER","absent"),sorted(name for _,name in socket.if_nameindex()),n+1]
""",
        )
        options = dict(save=("results", "coverage"), extra={"VCL_HOST_MARKER": "host"})
        self.execute("docker", "full", "--case-timeout", "5", "--examples", "5", **options)
        options["extra"]["DOCKER_HOST"] = "tcp://127.0.0.1:1"
        self.execute("absent", "full", "--examples", "5", work="deny", **options)

    def scope(self):
        price(self.base)
        put(self.root / "subset/extra.py", "def extra(n:int):return n+1\n")
        self.full("whole")
        self.full("part", root="project/subset", work="nested")
        evidence(self.base)
        self.single("flow")

    def native(self):
        price(self.base)
        revision = self.execute("scan", "scan")["revision"]
        reports = {
            "tests.trx": '<TestRun><Results><UnitTestResult testId="x" outcome="Passed"/><UnitTestResult testId="x" outcome="Passed"/><UnitTestResult testId="y" outcome="Failed"/></Results></TestRun>'
        }
        for i in (2, 3):
            reports[f"branch{i}.xml"] = (
                f'<coverage><class filename="price.py"><lines><line number="2" branch="true" condition-coverage="({i}/4)" /></lines></class></coverage>'
            )
        for p, s in reports.items():
            put(self.base / p, s)
        item = dict(
            name="record", revision=revision, files={p: sha((self.base / p).read_bytes()) for p in reports}
        )
        put(
            self.ev,
            dict(
                version=1,
                language=dict(reviewed=True, items=[], none="arithmetic"),
                suites=[],
                native=[item],
            ),
        )
        self.full("native", "--evidence", self.ev, save=("coverage", "supplements"))
        self.data["artifacts"] = [p.name for p in self.target.glob("*.json")]
        put(self.root / "price.py", fee_source(9))
        self.full("stale", "--evidence", self.ev, work="cold")

    def status(self):
        price(self.base)
        put(
            self.root / "price.py",
            "import os\nif os.environ.get('VCL_QUERY_GUARD'):raise RuntimeError('must not run')\n"
            + fee_source(),
        )
        full = self.full("original")
        before = tree(self.work)
        for label, args in [
            ("status", ["status", "--full"]),
            ("coverage", ["coverage", "--blockers"]),
            (
                "history",
                [
                    "coverage",
                    "--legacy",
                    "--legacy-version",
                    "2.2",
                    "--candidates",
                    "--run-id",
                    full["run"],
                ],
            ),
        ]:
            self.execute(label, *args, extra={"VCL_QUERY_GUARD": "reject"})
        self.data["readonly"] = before == tree(self.work)
        p = self.target / "proofs.json"
        old = p.read_bytes()
        put(p, dict(fake=True))
        self.execute("forged", "status", "--full")
        p.write_bytes(old)
        self.execute("restored", "status", "--full")

    def resume(self):
        price(self.base)
        self.full("cold", work="cold")
        fn = next(iter(get(self.target / "functions.json")))
        rev = get(self.target / "inventory.json")["revision"]
        fixed = self.base / "inputs.json"
        key = sha((json.dumps([100], indent=2) + "\n").encode())[:20]
        put(fixed, dict(revision=rev, cases=[[fn + "/" + key, fn, "price.py", [100], "return"]]))
        self.full("paused", "--max-batches", "1", "--inputs", fixed)
        self.execute("query", "coverage", "--hotspots")
        self.full("continued", "--resume")
        self.execute("idle", "pause")

        def request_pause(p):
            end = time.monotonic() + 40
            while p.poll() is None and time.monotonic() < end:
                if (self.base / "more/in-progress.json").is_file():
                    self.execute("signal", "pause", work="more")
                    break
                time.sleep(0.015)

        self.full("signaled", "--batch-size", "1", work="more", interrupt=request_pause)
        self.full("signaled_resume", "--resume", work="more")

        def stop(p):
            end = time.monotonic() + 40
            while p.poll() is None and time.monotonic() < end:
                if (self.base / "crash/in-progress.json").is_file():
                    time.sleep(0.05)
                    if p.poll() is None:
                        p.kill()
                    break
                time.sleep(0.015)

        self.full("kill", work="crash", interrupt=stop)
        self.execute("interrupted", "coverage", "--hotspots", work="crash")
        self.full("recovered", "--resume", work="crash")

    def business(self):
        from scenarios import transactions

        for phase in ("seed", "control"):
            transactions(self.base, phase)
            self.single(phase)
        (self.checks / "support/bridge.py").unlink()
        self.single("missing", "--preflight")

    def layers(self):
        from scenarios import contracts

        contracts(self.base, False)
        self.single("conflict")
        contracts(self.base, True)
        self.single("aligned")


def capture(group, fetch=False):
    with tempfile.TemporaryDirectory(prefix="vcl-b-") as tmp:
        lab = Lab(Path(tmp).resolve(), group, fetch)
        try:
            getattr(lab, "cycle_flow" if group == "cycle" else group)()
        except Exception as exc:
            lab.data["incomplete"] = public(f"{type(exc).__name__}: {exc}", lab.base)
        lab.data["finished"] = now()
        return lab.data
