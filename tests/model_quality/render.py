"""Render the offline side-by-side explorer from the recorded evidence."""
import argparse
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from evaluate import report
from fixtures import HERE, read, encode


def render(folder):
    results = report(folder)
    if results != read(folder/"results.json"):
        raise ValueError("重算與封存結果不符")
    data = dict(**results, manifest=read(folder/"manifest.json"), inputs=read(folder/"inputs.json"),
                review=read(folder/"review.json"),
                replay={k: read(folder/"replay"/(k+".json")) for k in results["titles"]},
                runs=[read(folder/"runs"/(r["id"]+".json")) for r in results["rows"]])
    text = (HERE/"explorer.html").read_text("utf8")
    # User-visible JSON can contain HTML, e.g. the input form in the profile fixture.
    embedded = encode(data).replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")
    return text.replace("<!--DATA-->", embedded).encode()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    path = args.out/"index.html"
    rendered = render(args.out)
    if args.check:
        if path.read_bytes() != rendered:
            raise ValueError("互動報告與逐筆證據不符")
    else:
        path.write_bytes(rendered)
