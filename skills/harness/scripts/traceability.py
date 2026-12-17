"""Read-only indexes for review assignments and draft revision impact."""
from __future__ import annotations

from collections import defaultdict

from reconcile import equal
from workspace import coverage_ids


def index(plan, ledger):
    """Keep source locations and relations separate from any reviewer's conclusions."""
    entries = {}

    def add(kind, path, row, *links):
        entries[row["id"]] = dict(kind=kind, source=path, value=row, links=sorted(set(links)))

    for i, source in enumerate(plan.get("source_map", [])):
        add("SRC", f"plan.json#/source_map/{i}", source, *source.get("req", []))
    for i, req in enumerate(ledger["requirements"]):
        add("REQ", f"verification/ledger.json#/requirements/{i}", req)
    for i, ac in enumerate(ledger["acceptance"]):
        path = f"verification/ledger.json#/acceptance/{i}"
        nested = {"examples", "mutations"} if ledger.get("version", 1) >= 2 else set()
        add("AC", path, {k: v for k, v in ac.items() if k not in nested},
            *ac.get("req", []))
        if ac.get("case_id"):
            add("CASE", path + "/case_id", dict(id=ac["case_id"]), ac["id"])
        for section, kind in (("examples", "CASE"), ("mutations", "MUT")):
            for j, row in enumerate(ac.get(section, [])):
                if "id" in row:
                    add(kind, f"{path}/{section}/{j}", row, ac["id"])
    for layer, kind in (("frontend", "FE"), ("backend", "BE"), ("database", "DB")):
        for i, row in enumerate(ledger.get("development", {}).get(layer, [])):
            add(kind, f"verification/ledger.json#/development/{layer}/{i}", row, *row.get("ac", []))
    for section, kind in (("tasks", "TASK"), ("checks", "TEST")):
        for i, row in enumerate(plan[section]):
            add(kind, f"plan.json#/{section}/{i}", row, *row.get("ac", []),
                *row.get("depends", []), *row.get("cases", []))
    return entries


def checklist(plan, ledger, implementation, proofs):
    entries = index(plan, ledger)
    required = coverage_ids(plan, ledger, implementation)
    result = {}
    for name, row in entries.items():
        if name in required:
            result[name] = dict(source=row["source"], links=row["links"])
            if name in proofs:
                result[name]["receipt"] = proofs[name]
    return result


def affected(entries, direct):
    """Follow requirements down to acceptance, then all dependent artifacts and tasks."""
    selected = set(direct) & entries.keys()
    for name in list(selected):
        if entries[name]["kind"] == "SRC":
            selected.update(entries[name]["links"])
    for name, row in entries.items():
        if row["kind"] == "AC" and selected.intersection(row["links"]):
            selected.add(name)
    for name in list(selected):
        selected.update(link for link in entries[name]["links"]
                        if link in entries and entries[link]["kind"] == "AC")
    # Never fan out again through shared requirements or multi-AC test suites.
    for name, row in entries.items():
        if name in selected and row["kind"] == "AC":
            selected.update(row["links"])
    while True:
        additions = {name for name, row in entries.items() if row["kind"] != "AC"
                     and selected.intersection(row["links"])} - selected
        if not additions:
            return selected
        selected.update(additions)


def difference(frozen, plan, ledger):
    old = index(frozen["plan"], frozen["ledger"])
    new = index(plan, ledger)
    added = new.keys() - old.keys()
    removed = old.keys() - new.keys()
    edited = {key for key in old.keys() & new.keys()
              if not equal(old[key]["value"], new[key]["value"]) or old[key]["links"] != new[key]["links"]}
    direct = added | removed | edited
    global_fields = []
    for name, before, after, sections in (
            ("plan.json", frozen["plan"], plan, {"source_map", "tasks", "checks"}),
            ("verification/ledger.json", frozen["ledger"], ledger, {"requirements", "acceptance", "development"})):
        for field in sorted((before.keys() | after.keys()) - sections):
            if not equal(before.get(field), after.get(field)):
                global_fields.append(f"{name}#/{field}")
    impacted = defaultdict(set)
    for entries in (old, new):
        for key in affected(entries, direct):
            if key in entries:
                impacted[entries[key]["kind"]].add(key)
    return dict(added=sorted(added), removed=sorted(removed), edited=sorted(edited),
                global_fields=global_fields, affected={k: sorted(v) for k, v in sorted(impacted.items())})
