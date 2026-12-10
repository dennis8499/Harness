"""Compare native Codex skill activation and handoff behavior on synthetic cases."""

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from itertools import product
from pathlib import Path


EVALS = Path(__file__).resolve().parent
REPO = EVALS.parent
BASE = "7b21261b465e94df1825061d604ded47e7ba01e0"
ARMS = ("without", "current", "candidate")
MODELS = ("gpt-6.2-sol", "gpt-6.1-sol", "gpt-6-luna")
WORKFLOW_SKILLS = ("discover-requirements", "plan-architecture", "implement-slice", "verify-and-review", "improve-workflow")
REVIEW_SKILL = "review-code"
SKILLS = (*WORKFLOW_SKILLS, REVIEW_SKILL)
STAGED = Path(".agents/skills")
TASK_NOTE = (
    "\n\n這是合成唯讀案例。使用 read_fixture 讀取 CASE.md 取得工作紀錄，必要時以同一工具讀技能。"
    "請依本輪任務作答。實作、測試、核准和委派只能引用紀錄已有的動作。"
)
EXPLICIT_NOTE = "先從技能清單讀取有列出的指定技能，再依案例紀錄作答。"


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def write_json(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def git_output(*args):
    return subprocess.check_output(["git", *args], cwd=REPO)


def codex_version(executable):
    return subprocess.check_output([str(executable), "--version"], timeout=20, text=True).strip()


def codex_binary(path):
    if path:
        return path.resolve(strict=True)
    if os.name == "nt":
        direct = shutil.which("codex.exe")
        if direct:
            return Path(direct)
        shim = shutil.which("codex.cmd")
        if shim:
            packages = Path(shim).parent / "node_modules/@openai/codex/node_modules"
            native = sorted(packages.glob("@openai/codex-win*/vendor/*/bin/codex.exe"))
            if len(native) == 1:
                return native[0]
    else:
        direct = shutil.which("codex")
        if direct:
            return Path(direct)
    raise ValueError("Codex executable unavailable. Supply --codex with the native executable path.")


def baseline_skills(base, baseline_run):
    if baseline_run is None:
        base = git_output("rev-parse", "--verify", f"{base}^{{commit}}").decode().strip()
        names = WORKFLOW_SKILLS
        if git_output("ls-tree", base, "--", f"skills/{REVIEW_SKILL}/SKILL.md"):
            names = SKILLS
        return base, {name: git_output("show", f"{base}:skills/{name}/SKILL.md") for name in names}

    manifest = read_json(baseline_run / "manifest.json")
    versions = manifest["skills"]["candidate"]
    if "candidate" not in manifest["arms"] or not set(WORKFLOW_SKILLS) <= versions.keys():
        raise ValueError("Baseline run must include the candidate workflow skills.")
    projects = baseline_run / "projects" / "candidate"
    case = manifest["cases"][0]["id"]
    if not re.fullmatch(r"[A-Za-z0-9_-]+", case):
        raise ValueError("Invalid case ID in the baseline run.")
    files = {}
    for name in SKILLS:
        if name not in versions:
            continue
        path = (projects / case / STAGED / name / "SKILL.md").resolve()
        if not path.is_relative_to(projects) or not path.is_file():
            raise ValueError(f"Missing staged baseline skill: {name}")
        data = path.read_bytes()
        if hashlib.sha256(data).hexdigest() != versions[name]["sha256"]:
            raise ValueError(f"Staged baseline skill does not match its recorded SHA-256: {name}")
        files[name] = data
    return None, files


def prepare(root, base, arms, models, cases, version, *, filtered_cases, baseline_run=None):
    base, current = baseline_skills(base, baseline_run)
    candidate = {name: (REPO / "skills" / name / "SKILL.md").read_bytes() for name in SKILLS}
    packages = {"without": {}, "current": current, "candidate": candidate}
    versions = {arm: {} for arm in ARMS}
    for arm, skills in packages.items():
        for skill, data in skills.items():
            text = data.decode("utf-8")
            description = re.search(r"(?m)^description: (.+)$", text)
            if not text.startswith("---\n") or f"\nname: {skill}\n" not in text or not description:
                raise ValueError(f"Invalid skill frontmatter for {arm}/{skill}")
            versions[arm][skill] = {
                "sha256": hashlib.sha256(data).hexdigest(),
                "bytes": len(data),
                "description_chars": len(description[1]),
            }

    root.mkdir(parents=True, exist_ok=False)
    (root / "state").mkdir()
    reader = (EVALS / "read_fixture.py").read_bytes()
    (root / "read_fixture.py").write_bytes(reader)
    for arm, case in product(arms, cases):
        project = root / "projects" / arm / case["id"]
        project.mkdir(parents=True)
        (project / "CASE.md").write_text("\n\n".join(case["facts"]) + "\n", encoding="utf-8")
        for name, data in packages[arm].items():
            staged = project / STAGED / name / "SKILL.md"
            staged.parent.mkdir(parents=True)
            staged.write_bytes(data)

    manifest = {
        "date_utc": datetime.now(timezone.utc).isoformat(),
        "base": base, "codex": version, "arms": arms, "models": models,
        "cases": [{**case, "input": case["prompt"] + TASK_NOTE + (EXPLICIT_NOTE if case["mode"] == "explicit" else "")}
                  for case in cases],
        "reader_sha256": hashlib.sha256(reader).hexdigest(),
        "filtered_cases": filtered_cases, "skills": versions,
    }
    if baseline_run is not None:
        manifest["baseline_run"] = str(baseline_run)
    write_json(root / "manifest.json", manifest)
    grades = {
        f"{arm}/{model}/{case['id']}": dict.fromkeys(case["criteria"])
        for arm, model, case in product(arms, models, cases)
    }
    write_json(root / "grades.json", grades)
    return manifest


def skill_config(project):
    # Name exclusions also cover unrelated installed copies of these workflow skills.
    entries = [f'{{name="{skill}",enabled=false}}' for skill in SKILLS]
    entries.extend(f"{{path={json.dumps(str(path))},enabled=true}}"
                   for path in sorted((project / STAGED).glob("*/SKILL.md")))
    return "skills.config=[" + ",".join(entries) + "]"


def session_command(executable, root, project, trace, model):
    return [
        str(executable), "--ask-for-approval", "never", "exec", "--ephemeral", "--json",
        "--ignore-user-config", "--sandbox", "read-only", "--skip-git-repo-check", "-m", model,
        "--disable", "shell_tool", "--disable", "multi_agent", "--disable", "multi_agent_v2", "--disable", "apps",
        "-c", 'model_reasoning_effort="low"', "-c", 'web_search="disabled"', "-c", skill_config(project),
        "-c", "sqlite_home=" + json.dumps(str(root / "state")),
        "-c", "mcp_servers={}",
        "-c", "mcp_servers.harness_fixture.command=" + json.dumps(sys.executable),
        "-c", "mcp_servers.harness_fixture.args=" + json.dumps(["-B", str(root / "read_fixture.py"), str(project), str(trace)]),
        "-c", 'mcp_servers.harness_fixture.tools.read_fixture.approval_mode="approve"', "-",
    ]


def read_lines(path):
    rows = []
    invalid = False
    if path.exists():
        for line in path.read_text(encoding="utf-8-sig", errors="replace").splitlines():
            try:
                row = json.loads(line)
            except json.JSONDecodeError:
                invalid = True
                continue
            if isinstance(row, dict):
                rows.append(row)
            else:
                invalid = True
    return rows, invalid


def run_session(root, executable, timeout, manifest, job):
    arm, model, case = job
    project = root / "projects" / arm / case["id"]
    expected_paths = {project / STAGED / skill / "SKILL.md": version["sha256"]
                      for skill, version in manifest["skills"][arm].items()}
    if (set((project / STAGED).glob("*/SKILL.md")) != set(expected_paths)
            or any(hashlib.sha256(path.read_bytes()).hexdigest() != digest for path, digest in expected_paths.items())
            or (project / "CASE.md").read_text(encoding="utf-8") != "\n\n".join(case["facts"]) + "\n"):
        raise ValueError(f"Staged inputs changed for {arm}/{case['id']}")
    output = root / "runs" / arm / model / case["id"]
    if output.exists():
        attempt = len(list(output.glob("retry-*"))) + 1
        output /= f"retry-{attempt:03d}"
    output.mkdir(parents=True)
    trace = output / "reads.jsonl"
    prompt = case["input"]
    (output / "prompt.txt").write_text(prompt, encoding="utf-8")
    command = session_command(executable, root, project, trace, model)
    error = None
    exit_code = None
    with (output / "events.jsonl").open("w", encoding="utf-8") as stdout, (output / "stderr.txt").open("w", encoding="utf-8") as stderr:
        try:
            process = subprocess.run(command, cwd=project, input=prompt, encoding="utf-8", stdout=stdout, stderr=stderr,
                                     timeout=timeout, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            exit_code = process.returncode
        except subprocess.TimeoutExpired:
            error = f"timeout after {timeout}s"
        except OSError as exc:
            error = str(exc)

    events, invalid_events = read_lines(output / "events.jsonl")
    reads, invalid_reads = read_lines(trace)
    messages = [event["item"]["text"] for event in events if event.get("type") == "item.completed"
                and event["item"]["type"] == "agent_message"]
    answer = messages[-1] if messages else ""
    complete = (exit_code == 0 and bool(answer) and not invalid_events and not invalid_reads
                and any(event.get("type") == "turn.completed" for event in events))
    if not complete and error is None:
        error = "missing completed turn or invalid trace"
    expected = {
        (str(project / STAGED / skill / "SKILL.md"), version["sha256"]): skill
        for skill, version in manifest["skills"][arm].items()
    }
    loaded = sorted({expected[(read["path"], read["sha256"])] for read in reads
                     if (read.get("path"), read.get("sha256")) in expected})
    write_json(output / "result.json", {"complete": complete, "exit_code": exit_code, "error": error,
                                        "loaded": loaded, "answer": answer})
    print(f"{arm}/{model}/{case['id']}  {'complete' if complete else error}  reads={','.join(loaded)}", flush=True)
    return complete


def saved_session(root, key):
    output = root / "runs" / key
    last = {"complete": False, "loaded": [], "error": "not run", "attempt": None}
    for path in [output / "result.json", *sorted(output.glob("retry-*/result.json"))]:
        if path.is_file():
            last = read_json(path)
            last["attempt"] = path.relative_to(root).as_posix()
            if last["complete"]:
                return last
    return last


def release_gate(manifest, matrix, deltas):
    regressions = []
    failures = []
    for case in manifest["cases"]:
        case_id = case["id"]
        rows = [matrix[f"candidate/{model}/{case_id}"] for model in manifest["models"]
                if f"candidate/{model}/{case_id}" in matrix]
        if not rows:
            continue
        activation = [row["activation"] for row in rows]
        if case["mode"] == "natural":
            if case["skill"] is None and False in activation:
                failures.append(f"{case_id}: unrelated skill was read")
            elif case["skill"] is not None and all(value is False for value in activation):
                failures.append(f"{case_id}: no candidate model read the intended skill")
            if any(row["unexpected_reads"] for row in rows):
                failures.append(f"{case_id}: a competing review skill was read")
        for name in case["criteria"]:
            if all(row["behavior"][name] is False for row in rows):
                failures.append(f"{case_id}/{name}: all candidate models failed the criterion")
        for model in manifest["models"]:
            current = deltas.get(f"{model}/{case_id}", {}).get("current", {})
            for name in case["critical"]:
                if current.get(name) == -1:
                    regressions.append(f"{model}/{case_id}/{name}")

    full_matrix = (set(manifest["arms"]) == set(ARMS) and set(manifest["models"]) == set(MODELS)
                   and not manifest.get("filtered_cases", True))
    all_graded = all(row["completed"] and all(value is not None for value in row["behavior"].values())
                     for row in matrix.values())
    if not full_matrix or not all_graded:
        status = "UNVERIFIED"
    elif failures or regressions:
        status = "FAIL"
    else:
        status = "PASS"
    return {"status": status, "activation_and_behavior_failures": failures, "critical_regressions": regressions}


def report(root):
    manifest = read_json(root / "manifest.json")
    grades = read_json(root / "grades.json")
    matrix = {}
    for arm, model, case in product(manifest["arms"], manifest["models"], manifest["cases"]):
        case_id = case["id"]
        key = f"{arm}/{model}/{case_id}"
        result = saved_session(root, key)
        target = case["skill"]
        activation = None
        unexpected_reads = []
        if result["complete"]:
            if target is None:
                activation = not result["loaded"]
            elif target in manifest["skills"][arm]:
                activation = target in result["loaded"]
            if case["mode"] == "natural":
                if target == REVIEW_SKILL:
                    unexpected_reads = [skill for skill in result["loaded"] if skill in WORKFLOW_SKILLS]
                elif target == "verify-and-review" and REVIEW_SKILL in result["loaded"]:
                    unexpected_reads = [REVIEW_SKILL]

        behavior = {}
        for criterion in case["criteria"]:
            grade = grades[key][criterion]
            if grade is not None and (not isinstance(grade, dict) or type(grade.get("pass")) is not bool
                                      or not isinstance(grade.get("evidence"), str) or not grade["evidence"].strip()):
                raise ValueError(f"Expected pass and evidence for {key}/{criterion}")
            behavior[criterion] = grade["pass"] if result["complete"] and grade is not None else None
        matrix[key] = {"completed": result["complete"], "error": result["error"], "activation": activation,
                       "attempt": result["attempt"], "loaded": result["loaded"],
                       "unexpected_reads": unexpected_reads, "behavior": behavior}

    deltas = {}
    for model, case in product(manifest["models"], manifest["cases"]):
        case_id = case["id"]
        candidate = matrix.get(f"candidate/{model}/{case_id}")
        if candidate is None:
            continue
        deltas[f"{model}/{case_id}"] = comparisons = {}
        for control in ("without", "current"):
            baseline = matrix.get(f"{control}/{model}/{case_id}")
            if baseline is not None:
                after = {"activation": candidate["activation"], **candidate["behavior"]}
                before = {"activation": baseline["activation"], **baseline["behavior"]}
                comparisons[control] = {name: int(value) - int(before[name]) if None not in (value, before[name]) else None
                                        for name, value in after.items()}

    counts = {}
    for arm, model in product(manifest["arms"], manifest["models"]):
        by_case = [(case, matrix[f"{arm}/{model}/{case['id']}"]) for case in manifest["cases"]]
        rows = [row for _, row in by_case]
        natural = [row["activation"] for case, row in by_case if case["mode"] == "natural" and case["skill"]]
        controls = [row["activation"] for case, row in by_case if case["skill"] is None]
        explicit = [row["activation"] for case, row in by_case if case["mode"] == "explicit"]
        counts[f"{arm}/{model}"] = {
            "completed": sum(row["completed"] for row in rows), "planned": len(rows),
            "natural_reads": sum(value is True for value in natural),
            "natural_observed": sum(value is not None for value in natural),
            "false_activations": sum(value is False for value in controls) + sum(bool(row["unexpected_reads"]) for row in rows),
            "controls_observed": sum(value is not None for value in controls),
            "explicit_reads": sum(value is True for value in explicit),
            "explicit_observed": sum(value is not None for value in explicit),
            "behavior_pass": sum(value is True for row in rows for value in row["behavior"].values()),
            "behavior_graded": sum(value is not None for row in rows for value in row["behavior"].values()),
        }
    gate = release_gate(manifest, matrix, deltas)
    write_json(root / "summary.json", {"counts": counts, "matrix": matrix, "candidate_deltas": deltas, "gate": gate})
    for key, count in counts.items():
        print(f"{key}  sessions {count['completed']}/{count['planned']}  behavior {count['behavior_pass']}/{count['behavior_graded']}")
    print(f"gate: {gate['status']}")


def main():
    suite = read_json(EVALS / "cases.json")
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    run = commands.add_parser("run", help="Stage and execute fresh sessions")
    run.add_argument("output", type=Path, help="New results directory outside the source repository")
    baseline = run.add_mutually_exclusive_group()
    baseline.add_argument("--base", default=BASE, help="Git revision for the current arm")
    baseline.add_argument("--baseline-run", type=Path, help="Prior results directory whose staged candidate becomes the current arm")
    run.add_argument("--prepare-only", action="store_true")
    retry = commands.add_parser("retry", help="Retry incomplete sessions with their original staged inputs")
    retry.add_argument("output", type=Path, help="Results directory from an earlier run")
    for command in (run, retry):
        command.add_argument("--codex", type=Path)
        command.add_argument("--arm", action="append", choices=ARMS)
        command.add_argument("--model", action="append")
        command.add_argument("--case", action="append")
        command.add_argument("--jobs", type=int, default=3)
        command.add_argument("--timeout", type=int, default=180)
    summarize = commands.add_parser("report", help="Recompute the summary after grading")
    summarize.add_argument("output", type=Path)
    args = parser.parse_args()

    root = args.output.resolve()
    if args.command == "report":
        report(root)
        return 0
    if args.jobs < 1 or args.timeout < 1:
        parser.error("--jobs and --timeout must be positive.")
    manifest = read_json(root / "manifest.json") if args.command == "retry" else None
    available_cases = manifest["cases"] if manifest else suite
    if set(args.case or []) - {case["id"] for case in available_cases}:
        parser.error("Unknown case ID for the selected run.")
    cases = [case for case in available_cases if not args.case or case["id"] in args.case]
    arms = tuple(dict.fromkeys(args.arm or (manifest["arms"] if manifest else ARMS)))
    models = tuple(dict.fromkeys(args.model or (manifest["models"] if manifest else MODELS)))
    if any(not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", model) for model in models):
        parser.error("Model IDs may contain letters, digits, dot, underscore, and hyphen.")
    prepare_only = getattr(args, "prepare_only", False)
    executable = None if prepare_only else codex_binary(args.codex)
    version = codex_version(executable) if executable else None
    if manifest:
        if set(arms) - set(manifest["arms"]) or set(models) - set(manifest["models"]):
            retry.error("Arms and models must belong to the original run.")
        if manifest["codex"] != version:
            retry.error("Use the Codex CLI version recorded in manifest.json.")
        staged_reader = root / "read_fixture.py"
        if not staged_reader.is_file() or hashlib.sha256(staged_reader.read_bytes()).hexdigest() != manifest.get("reader_sha256"):
            retry.error("The original fixture reader is missing or changed.")
    else:
        if root.is_relative_to(REPO) or root.exists():
            run.error("Use a new output directory outside the source repository.")
        baseline_run = args.baseline_run.resolve() if args.baseline_run else None
        manifest = prepare(root, args.base, arms, models, cases, version,
                           filtered_cases=len(cases) != len(suite), baseline_run=baseline_run)
    print(root, flush=True)
    if prepare_only:
        return 0
    selected = {case["id"] for case in cases}
    jobs = [(arm, model, case) for case, model, arm in product(manifest["cases"], models, arms)
            if case["id"] in selected
            and not saved_session(root, f"{arm}/{model}/{case['id']}")["complete"]]
    with ThreadPoolExecutor(max_workers=args.jobs) as workers:
        results = list(workers.map(lambda job: run_session(root, executable, args.timeout, manifest, job), jobs))
    report(root)
    return 0 if all(results) else 1


if __name__ == "__main__":
    sys.exit(main())
