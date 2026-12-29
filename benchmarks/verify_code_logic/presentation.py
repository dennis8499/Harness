"""Static Markdown plus a self-contained offline evidence viewer (no third-party scripts)."""

import html
import json
from registry import AI, IDS, claims_for
from live import SLOTS
from common import stamp

LABELS = {
    "A": "安裝與盤點",
    "B": "推理引擎",
    "C": "商業行為",
    "D": "結構與語言",
    "E": "生命週期",
    "UX": "上手",
    "P": "基準驗收",
    "AI": "對話試次",
}
NAMES = {
    "PASS": "通過",
    "UNVERIFIED": "缺證",
    "FAIL": "未通過",
    "INVALID": "無效",
    "OFFLINE_PASS": "離線通過",
}
LANG = {
    "languages": "Python C# Java TypeScript JavaScript",
    "native": "TRX Cobertura",
    "audit": "基準",
    "live": "Codex",
    "install": "Python",
}
DESCRIPTIONS = [
    "竄改實測值",
    "刪除案例",
    "替換受測版本",
    "模型冒充產品",
    "預期冒充實測",
    "改寫摘要及雜湊",
    "移除要求",
    "純文字假通過",
    "部分完成冒充全案通過",
    "移除授權",
    "重用對話",
    "舊證據套新版本",
]


def compact(x):
    return json.dumps(x, ensure_ascii=False, sort_keys=True, separators=(", ", ": "))


def rows(card, version):
    claims = claims_for(version)
    for k in IDS + SLOTS:
        trial = k in SLOTS
        if trial:
            title = AI[int(k[2:4]) - 1]
            reg = dict(
                group="live",
                title=title,
                source="固定盲測計畫",
                requires="獨立工作階段、真實 CLI 與合成專案",
                expected=title,
                falsifier="工具操作、版本、觀測或決議順序不符",
                evidence="agent-trials/" + k + ".json",
                procedure="python benchmarks/verify_code_logic/bench.py release --live",
            )
            actual = card["trials"][k]
        else:
            reg = claims[k]
            actual = card["rows"][k]
        g = reg["group"]
        links = (
            [f"observations/{g}-{i}.json" for i in (1, 2)]
            if g not in ("audit", "live")
            else [reg["evidence"]]
            if g == "live"
            else ["MANIFEST.json", "challenges/results.json", "SCORECARD.json"]
        )
        yield dict(
            id=k,
            section=LABELS[k.rstrip("0123456789-")],
            lang=LANG.get(g, "Python"),
            links=links,
            **reg,
            **actual,
        )


def counts(card):
    for key, name in (("features", "功能"), ("ux", "上手"), ("plan", "基準要求"), ("trials", "對話")):
        c = card["metrics"][key]
        yield (
            name,
            c.get("PASS", 0),
            sum(c.values()),
            c.get("FAIL", 0),
            c.get("UNVERIFIED", 0),
            c.get("INVALID", 0),
        )


def markdown(card, lock, attacks):
    m = card["metrics"]
    lines = [
        f"# Verify Code Logic {lock['version']} 獨立驗證",
        "",
        f"**{card['status']} · {NAMES[card['status']]}**　{lock['created']}　{lock['platform']} · Python {lock['python']}",
        "",
        f"受測快照 \x60{stamp(lock['skill'])}\x60",
        "",
        "| 範圍 | 通過 | 未通過 | 缺證 | 無效 |",
        "|---|---:|---:|---:|---:|",
        *[f"| {n} | {p}/{t} | {f} | {u} | {i} |" for n, p, t, f, u, i in counts(card)],
        "",
        "離線通過只涵蓋固定合成案例。缺證仍列入總數。真人上手時間、外部產品與其他框架的易用性不在實測範圍。",
        "",
        "## 各項判定",
        "",
        "| 編號 | 要求 | 判定 | 判準 | 證據 |",
        "|---|---|---|---|",
    ]
    for r in rows(card, lock["version"]):
        files = "、".join(
            f"[{p.split('/')[-1] or '試次'}]({p})"
            for p in r["links"]
            if not p.startswith("agent") or card["mode"] == "release"
        )
        lines.append(
            f"| {r['id']} | {r['title']} | {r['status']} | {r['expected']} | {files or '未執行'} |"
        )
    lines += [
        "",
        "## 計分與反證",
        "",
        f"固定分類真值表 \x60{compact(m['classification'])}\x60",
        "",
        f"兩輪一致 {m['repeat'][0]}/{m['repeat'][1]}。每項反向測試 {m['controls'][0]}/{m['controls'][1]}。"
        f"篡改拒收 {m['challenges'][0]}/12。核准修正鏈 {m['repairs'][0]}/4（含 1 組命令列及 3 組對話）。",
        "",
        *[
            f"- {name}　{a['reason']}　{'拒收並復原' if a['rejected'] and a['restored'] else '未通過'}"
            for name, a in zip(DESCRIPTIONS, attacks)
        ],
        "",
        "請在受信任的基準目錄執行 \x60python benchmarks/verify_code_logic/bench.py verify --bundle evidence.zip\x60。"
        "使用獨立保存的封包 SHA-256 核對來源。重跑請看 [操作說明](reproduce/README.md)。",
        "",
    ]
    return "\n".join(lines)


PAGE = """<!doctype html><html lang="zh-Hant"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none';style-src 'unsafe-inline';script-src 'unsafe-inline';base-uri 'none'">
<title>Verify Code Logic · 獨立驗證</title>
<style>
*{box-sizing:border-box}body{margin:0;background:#f4f6f8;color:#152831;font:16px/1.65 system-ui,'Microsoft JhengHei',sans-serif}
main{max-width:1140px;margin:auto;padding:36px 24px}h1{font-size:clamp(24px,4vw,38px);margin:10px 0;line-height:1.25}
header{background:#14313b;color:#fff;border-radius:16px;padding:25px 28px}small{font:13px/1.6 monospace;word-break:break-all}
.grid{display:grid;grid-template-columns:repeat(4,1fr);gap:14px;margin:18px 0}.tile,details,aside{background:white;border:1px solid #d6e0e5;border-radius:12px;padding:14px 18px}
strong{font-size:27px;display:block}.muted{color:#415b65;font-size:14px}details{margin:7px 0}summary{display:grid;grid-template-columns:76px 1fr 160px 105px;gap:10px;align-items:center;cursor:pointer}
summary:before{display:none}summary span{font-size:14px}label{display:flex;flex-direction:column;font-size:13px;gap:3px}nav{display:flex;gap:12px;flex-wrap:wrap;margin:20px 0;align-items:end}
select,input,button{background:white;border:1px solid #adbfc6;color:inherit;padding:9px;border-radius:7px;font:inherit;font-size:15px}button{cursor:pointer}
b{font-size:13px;text-align:center;padding:3px 5px;border-radius:6px}.PASS,.OFFLINE_PASS{background:#d0f2e7;color:#00513b}.FAIL,.INVALID{background:#ffe2df;color:#90251f}.UNVERIFIED{background:#fff0c9;color:#714a00}
pre,code{font:14px/1.6 Consolas,monospace;white-space:pre-wrap;overflow-wrap:anywhere}pre{padding:13px;background:#edf2f5;border-radius:7px;max-height:420px;overflow:auto}section p{margin:10px 0}a{color:#005e80}h2{font-size:19px}
@media(max-width:730px){main{padding:16px 10px}.grid{grid-template-columns:1fr 1fr;gap:7px}summary{grid-template-columns:60px 1fr 98px}summary span{display:none}details{padding:12px 9px}}
</style><main>
<header><small>VERIFY CODE LOGIC / @@VERSION@@　·　@@TIME@@</small><h1>獨立驗證結果　<b class="@@STATUS@@">@@STATUS@@</b></h1>
<div>展開任一項目，比對驗收條件、反例與實際觀測。缺證項目保留在分母。</div></header>
<div class="grid">@@TILES@@</div>
<aside>@@METRICS@@<p class="muted">這些結果只涵蓋列出的版本與合成輸入。對話由 Codex CLI 執行，未量測真人操作時間。原始收據連結在解壓後可用。</p></aside>
<nav><label>範圍<select id="section"></select></label><label>判定<select id="status"></select></label><label>語言或平台<select id="lang"></select></label>
<label>尋找案例<input type="search" id="query" placeholder="例如 E03 或折扣"></label>
<button id="reset">清除</button><button id="sort">缺口優先</button></nav>
<div id="total" aria-live="polite"></div><section id="results"></section>
<aside><h2>篡改挑戰</h2>@@CHALLENGES@@<p>請先用獨立保存的 SHA-256 核對封包。離線重評不執行封包內的程式。</p><small>受測快照 @@DIGEST@@</small></aside>
</main><script type="application/json" id="data">@@ROWS@@</script><script>
const rows=JSON.parse(document.querySelector('#data').textContent), el=id=>document.getElementById(id);
let gaps=false;
for(const name of ['section','status','lang']){
 const values=new Set(rows.flatMap(r=>name==='lang'?r[name].split(' '):[r[name]]));
 el(name).add(new Option('全部',''));for(const v of values)el(name).add(new Option(v,v));
 el(name).onchange=draw;
}
function add(node,tag,text,cls=''){const e=document.createElement(tag);e.textContent=text;e.className=cls;node.append(e);return e;}
function draw(){
 const view=rows.filter(r=>['section','status','lang'].every(n=>!el(n).value||(n==='lang'?r[n].split(' ').includes(el(n).value):r[n]===el(n).value))
 &&JSON.stringify(r).toLowerCase().includes(el('query').value.toLowerCase()));
 if(gaps)view.sort((a,b)=>['INVALID','FAIL','UNVERIFIED','PASS'].indexOf(a.status)-['INVALID','FAIL','UNVERIFIED','PASS'].indexOf(b.status));
 el('total').textContent='顯示 '+view.length+' / '+rows.length+' 項';el('results').replaceChildren();
 for(const r of view){
  let d=add(el('results'),'details',''),s=add(d,'summary','');
  add(s,'code',r.id);add(s,'div',r.title);add(s,'span',r.section,'muted');add(s,'b',r.status,r.status);
  for (let [title,key] of [['條件','requires'],['預期','expected'],['反例','falsifier']])add(d,'p',title+'　'+r[key]);
  add(d,'h2',r.consistent===undefined?'觀測結果':r.consistent?'第一輪與第二輪的觀測一致':'兩輪觀測有差異');
  add(d,'pre',JSON.stringify(r.observed,null,2));add(d,'div','重跑方式');add(d,'pre',r.procedure);
  add(d,'div','證據位置　'+r.lang+' · '+r.source,'muted');
  for(let p of r.links){if(p.startsWith('agent') && '@@MODE@@'==='offline'){add(d,'span','未執行對話');continue;}
   let a=add(d,'a',p+'　');a.href=p;}
 }
}
el('reset').onclick=()=>{for(const x of ['section','status','lang','query'])el(x).value='';draw()};
el('sort').onclick=()=>{gaps=!gaps;el('sort').textContent=gaps?'依編號':'缺口優先';draw()};el('query').oninput=draw;draw();
</script></html>"""


def webpage(card, lock, attacks):
    m = card["metrics"]
    c = m["classification"]
    tiles = "".join(
        f'<div class="tile">{n}<strong>{p} / {t}</strong><div class="muted">未通過 {f} · 缺證 {u} · 無效 {i}</div></div>'
        for n, p, t, f, u, i in counts(card)
    )
    details = f"固定真值 {c['truths']} 組　誤報 {c['FP']}　漏報 {c['FN']}　未知 {c['unknown']}　兩輪一致 {m['repeat'][0]}/{m['repeat'][1]}　篡改拒收 {m['challenges'][0]}/12"
    attacks_text = "".join(
        f"<div>{'拒收並復原' if a['rejected'] and a['restored'] else '未通過'}　{label}</div>"
        for a, label in zip(attacks, DESCRIPTIONS)
    )
    out = PAGE
    for k, v in dict(
        VERSION=lock["version"],
        STATUS=card["status"],
        TILES=tiles,
        TIME=html.escape(lock["created"]),
        MODE=card["mode"],
        METRICS=details,
        CHALLENGES=attacks_text,
        DIGEST=stamp(lock["skill"]),
        ROWS=compact(list(rows(card, lock["version"]))).replace("<", "\\u003c").replace("&", "\\u0026"),
    ).items():
        out = out.replace("@@" + k + "@@", v)
    return out
