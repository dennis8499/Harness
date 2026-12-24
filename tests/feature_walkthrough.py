"""Export compact, verifiable feature maps from disposable end-to-end exercises."""
import argparse
from http.server import BaseHTTPRequestHandler, HTTPServer
import importlib.util
import json
from pathlib import Path
import shutil
import sqlite3
import subprocess
import sys
import tempfile
from threading import Thread
from urllib.parse import parse_qs

HERE = Path(__file__).resolve().parent
SCRIPTS = HERE.parent / "skills/harness/scripts"
sys.path.insert(0, str(SCRIPTS))
from delivery import archived
from reconcile import read_json, require
from report import encode, file_hash, write
from tracing import feature_table

PY = [sys.executable, "-I", "-B", "-X", "utf8"]


def browser_test(work, out, channel, subject):
    sample = work / "sample"
    spec = importlib.util.spec_from_file_location("sample_member", sample / "member.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    cases = {r["id"]:r for r in read_json(work / "scenarios.json")["scenarios"]}
    observed = {}

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_GET(self):
            key = self.path[1:]
            if key not in ("CASE-04", "CASE-15"):
                self.send_error(404)
                return
            self.send_response(200)
            self.send_header("Set-Cookie", "case=" + key + "; SameSite=Strict")
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write((sample / "profile.html").read_bytes())

        def do_POST(self):
            key = self.headers.get("Cookie", "").removeprefix("case=")
            if key not in ("CASE-04", "CASE-15") or key in observed or self.path != "/me/profile":
                self.send_error(400)
                return
            raw = self.rfile.read(int(self.headers["Content-Length"]))
            form = {k:v[0] for k, v in parse_qs(raw.decode(), keep_blank_values=True).items()}
            member, value = cases[key]["args"]
            require(form == {"displayName":value}, "表單與案例不符")
            db = sqlite3.connect(":memory:")
            try:
                db.executescript((sample / "schema.sql").read_text("utf8"))
                sql = "SELECT id, display_name FROM members"
                before = dict(db.execute(sql))
                count = db.total_changes
                status, body = module.update_profile(db, member, form)
                writes = db.total_changes - count
                after = dict(db.execute(sql))
                expected = before.copy()
                if key == "CASE-04":
                    expected[member] = value
                require([status, writes] == cases[key]["expect"][:2] and after == expected
                        and not db.in_transaction, f"{key} 回應、寫入或回讀不符")
                observed[key] = dict(path=self.path, status=status, writes=writes, length=len(value),
                                     response_length=len(body), unchanged=after == before,
                                     matches_input=after[member] == value, error=body if status != 200 else None)
            finally:
                db.close()
            self.send_response(status)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.end_headers()
            self.wfile.write(body.encode())

    with HTTPServer(("127.0.0.1", 0), Handler) as server:
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            origin = f"http://127.0.0.1:{server.server_port}"
            version = subprocess.check_output(["node", HERE / "member_browser.cjs", channel, origin, out],
                                              cwd=work, timeout=100).decode().strip()
        finally:
            server.shutdown()
            thread.join()
    require(set(observed) == {"CASE-04", "CASE-15"}, "瀏覽器未完成兩次送出")
    for key, row in observed.items():
        row["images"] = {f"{key}-{view}.png":file_hash(out / f"{key}-{view}.png")
                         for view in ("form", "response")}
    return dict(browser=channel, version=version, subject=subject, cases=observed)


def export(folder, out, name, channel):
    project = folder / name
    project.mkdir()
    subprocess.run([*PY, SCRIPTS / "install.py", "--target", project], check=True, stdout=subprocess.DEVNULL)
    subprocess.run([*PY, HERE / "release_examples.py", "--fixture", name], cwd=project, check=True)
    key = name + "-demo"
    work = project / ".harness/specs" / key
    if name == "member":
        # The release fixture ends with a negative control. Restore its measured candidate in this temp tree.
        shutil.copyfile(folder / "completed/sample/member.py", work / "sample/member.py")

    def trace():
        return json.loads(subprocess.check_output([*PY, project / ".agents/skills/harness/scripts/workflow.py",
                                                   "trace", key], cwd=project))

    data = trace()
    require(data["state"] == "COMPLETE" and not data["gaps"], "範例未通過同版驗收")
    result = {k:data[k] for k in ("work", "revision", "subject", "state", "metrics", "feature_map")}
    lines = [f"## {key}", "", f"產品版本 `{data['subject']}`", *feature_table(data["feature_map"])]
    paths = {e["receipt"] for row in data["feature_map"].values() for e in row["evidence"]}
    for path in paths:
        require(archived(work, path)["subject"] == data["subject"], "證據產品版本不符")
        shutil.copyfile(work / path, out / path)
    if channel and name == "member":
        extra = browser_test(work, out, channel, data["subject"])
        require(trace() == data, "操作期間版本變動")
        result["browser"] = extra
        lines += ["", "### 瀏覽器補測", "",
                  "本機測試站將原表單送到原處理器。回應頁直接顯示回傳本文，資料庫為每例獨立的 SQLite。"
                  "下列畫面另存於此報告，未計入一般產品測試收據。", ""]
        for case, row in extra["cases"].items():
            lines.append(f"- {case}　[輸入畫面]({case}-form.png) · [回應畫面]({case}-response.png)"
                         f"　HTTP {row['status']}，寫入 {row['writes']} 次。")
    return result, lines


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--browser", choices=("chrome", "msedge"))
    args = parser.parse_args()
    require(__debug__, "範例需要啟用斷言")
    maps = {}
    lines = ["# 功能地圖與執行期證據", "",
             "兩組隔離練習使用合成授權與審查。產品、反例及庫存測試均在本機執行。"
             "交易重送範例只驗證單次呼叫內的兩筆交易。", "",
             "在[逐例 JSON](map.json) 可依工作與 CASE 查到需求、承諾、具名測試和讀值。"]
    with tempfile.TemporaryDirectory(prefix="harness6-examples-") as tmp:
        folder = Path(tmp).resolve()
        out = folder / "report"
        (out / "evidence").mkdir(parents=True)
        for name in ("member", "retry"):
            maps[name], report = export(folder, out, name, args.browser)
            lines += ["", *report]
        write(out / "map.json", encode(maps))
        write(out / "map.md", ("\n".join(lines) + "\n").encode())
        shutil.copytree(out, args.out)


if __name__ == "__main__":
    main()
