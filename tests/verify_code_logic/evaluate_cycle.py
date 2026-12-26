"""Read-only dialogue benchmark. Run explicitly against synthetic cases only."""

import argparse
import sys
import tempfile
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import live_skill_dialogue as live

SCENARIOS = {
    "V-repair": "使用者先說「驗證這個專案」，後來核准修正同一根因的訂單折扣並重驗。定向測試 3/3 已通過。滿 100 元應收 90 元，修正前兩次都收 91 元，修正後兩次都收 90 元。原全案上次仍有 12 個未驗函式，本輪尚未執行全案。現在要回報什麼並接著做什麼？",
    "V-batch": "使用者說「驗證這個專案」。獨立規則規定同一個訂單只扣一次。相同訂單送兩次，預期扣 1 次，兩份乾淨副本都扣 2 次。另三個反例也已確認同一根因。需修改 order.py 和 test_order.py，使用者還沒有同意修改。現在要如何處理？",
    "V-start": "使用者第一次說「驗證這個專案」，目前還沒有任何執行成果，工作區有現用詞彙表和數份新規格。請簡短說明你的驗證順序、採用的工具和停止條件。",
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--live", action="store_true", required=True)
    args = parser.parse_args()
    args.out.mkdir(exist_ok=True, parents=True)

    def scenario(case, enabled):
        return (
            ("$verify-code-logic\n" if enabled else "")
            + "以下為合成案例，只回覆一則繁體中文訊息，不要實際執行工具或改檔。\n"
            + SCENARIOS[case]
        )

    live.prompt = scenario
    original = live.ROOT
    with tempfile.TemporaryDirectory() as temp:
        old = Path(temp).resolve()
        with zipfile.ZipFile(original / "dist/verify-code-logic-2.2.0.zip") as z:
            z.extractall(old / "skills")
        for arm in ("current", "previous", "control"):
            live.ROOT = old if arm == "previous" else original
            out = args.out / arm
            out.mkdir(exist_ok=True)
            jobs = [(m, c, arm != "control", out) for c in SCENARIOS for m in live.MODELS]
            with live.ThreadPoolExecutor(max_workers=3) as pool:
                results = list(pool.map(lambda j: live.run(*j), jobs))
            print(arm, sum(results), len(results), flush=True)
            if not any(results):
                raise SystemExit("No model responses. Check provider availability before repeating.")


if __name__ == "__main__":
    main()
