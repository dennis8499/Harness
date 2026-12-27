"""Extract local requirements as data. Keep reproducible locations without embedding files."""
from __future__ import annotations

from html.parser import HTMLParser
from io import BytesIO
import json
import re
import subprocess
import sys
from xml.etree import ElementTree
from zipfile import BadZipFile, ZipFile

from reconcile import read_json, require, text
from report import digest, file_hash

LIMIT = 32 * 1024 * 1024
FORM = {"input", "select", "textarea", "option", "button", "form"}
ATTRS = ("id", "name", "type", "placeholder", "aria-label", "required", "maxlength",
         "minlength", "min", "max", "step", "pattern", "readonly", "disabled", "multiple",
         "checked", "selected", "for", "method", "action")
EMAIL_DOMAIN = re.compile(r"[\w.-]+\.[a-zA-Z]{2,}")


def mask_email(value):
    """Find email candidates in linear time, including Unicode word characters."""
    parts, cursor, search = [], 0, 0
    while (at := value.find("@", search)) != -1:
        start = at
        while start > cursor and (value[start - 1].isalnum() or value[start - 1] in "_.+-"):
            start -= 1
        domain = EMAIL_DOMAIN.match(value, at + 1)
        if start < at and domain:
            parts.extend((value[cursor:start], "〔電子郵件〕"))
            cursor = domain.end()
            search = cursor
        else:
            search = at + 1
    parts.append(value[cursor:])
    return "".join(parts)


def clean(value):
    """Conservative masking of common literal values. The agent must still check context."""
    value = mask_email(value)
    value = re.sub(r"(?<!\d)09\d{2}[- ]?\d{3}[- ]?\d{3}(?!\d)", "〔手機〕", value)
    return re.sub(r"(?i)\b(password|token|api[_-]?key|密碼)([=:：]\s*)[^\s,，]+",
                  r"\1\2〔已隱去〕", value)


class StaticHTML(HTMLParser):
    blocks = {"p", "li", "br", "div", "section", "article", "tr", "ul", "ol", "label",
              "h1", "h2", "h3", "h4", "h5", "h6", "table", "header", "footer", "title"} | FORM
    ignored = {"script", "style", "template", "noscript", "iframe", "object", "svg"}

    def __init__(self):
        super().__init__()
        self.lines, self.parts, self.skip = [], [], []
        self.line = 1
        self.table = self.row = 0
        self.cells = None
        self.heading = ""
        self.in_heading = False

    def flush(self):
        value = " ".join("".join(self.parts).split())
        if value:
            if self.cells is not None and self.cells:
                self.cells[-1].append(value)
            else:
                if self.in_heading:
                    self.heading = clean(value)[:80]
                self.lines.append((f"L{self.line}", value))
        self.parts.clear()

    def finish_row(self):
        if self.cells is None:
            return
        self.flush()
        values = [" ".join(cell) for cell in self.cells]
        if any(values):
            where = f"L{self.row_line} 表{self.table}列{self.row}欄1–{len(values)}"
            self.lines.append((where + (" " + self.heading if self.heading else ""), " | ".join(values)))
        self.cells = None

    def handle_starttag(self, tag, attrs):
        if tag in self.ignored:
            self.skip.append(tag)
        if self.skip:
            return
        if tag in self.blocks:
            self.flush()
        if tag in ("table", "tr"):
            self.finish_row()
            if tag == "table":
                self.table += 1
                self.row = 0
            else:
                self.row += 1
                self.row_line = self.getpos()[0]
                self.cells = []
        elif tag in ("td", "th") and self.cells is not None:
            self.flush()
            self.cells.append([])
        elif tag in ("h1", "h2", "h3", "h4", "h5", "h6"):
            self.in_heading = True
        if tag in FORM or tag == "label":
            a = dict(attrs)
            if tag == "input" and (a.get("type") or "").lower() == "hidden":
                return
            names = ATTRS + (("value",) if tag in ("option", "button") or
                             a.get("type") in ("submit", "radio", "checkbox") else ())
            props = [k if a[k] is None else f"{k}={a[k]}" for k in names if k in a]
            self.line = self.getpos()[0]
            self.parts.append("[" + " ".join([tag, *props]) + "] ")

    def handle_endtag(self, tag):
        if self.skip:
            if self.skip[-1] == tag:
                self.skip.pop()
        elif tag in self.blocks:
            self.flush()
            if tag in ("tr", "table"):
                self.finish_row()
            elif tag in ("h1", "h2", "h3", "h4", "h5", "h6"):
                self.in_heading = False

    def handle_data(self, value):
        if not self.skip:
            if not self.parts:
                self.line = self.getpos()[0]
            self.parts.append(value)


def word(raw):
    ns = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
    with ZipFile(BytesIO(raw)) as archive:
        info = archive.getinfo("word/document.xml")
        require(info.file_size <= LIMIT, "DOCX 本文過大")
        xml = archive.read(info)
    require(b"<!DOCTYPE" not in xml.upper(), "DOCX 不支援 DTD")
    body = ElementTree.fromstring(xml).find(ns + "body")
    require(body is not None, "DOCX 缺少本文")
    def paragraph(node):
        return "".join((t.text or "") if t.tag == ns+"t" else " " for t in node.iter()
                       if t.tag in (ns+"t", ns+"tab", ns+"br")).strip()
    for index, node in enumerate(body, 1):
        if node.tag == ns+"p":
            yield f"段{index}", paragraph(node)
        elif node.tag == ns+"tbl":
            for row, tr in enumerate(node.findall(ns+"tr"), 1):
                cells = [" ".join(paragraph(p) for p in cell.iter(ns+"p")) for cell in tr.findall(ns+"tc")]
                if any(cells):
                    yield f"表{index}列{row}", " | ".join(cells)


def pdf(raw, root):
    # Use the same locked interpreter for CLI imports, installed skills and the VSIX.
    from bootstrap import prepare, PY_FLAGS
    python = prepare(root)
    program = """
from io import BytesIO
import json, sys
from pypdf import PdfReader
doc = PdfReader(BytesIO(sys.stdin.buffer.read()))
if doc.is_encrypted:
    sys.exit(3)
json.dump([p.extract_text() for p in doc.pages], sys.stdout)
"""
    proc = subprocess.run([python, *PY_FLAGS, "-c", program], input=raw, capture_output=True, timeout=60)
    require(proc.returncode != 3, "請提供未加密 PDF")
    require(proc.returncode == 0, "PDF 無法解析")
    for n, content in enumerate(json.loads(proc.stdout), 1):
        require(text(content), f"PDF 第 {n} 頁無文字層，請提供可擷取的文字")
        for line, value in enumerate(content.splitlines(), 1):
            yield f"頁{n}行{line}", value


def extract(raw, kind, root):
    if kind == "docx":
        return list(word(raw))
    if kind == "pdf":
        return list(pdf(raw, root))
    require(kind in ("text", "txt", "md", "markdown", "html", "htm"), f"不支援的檔案格式 {kind}")
    value = raw.decode("utf-8-sig").replace("\r\n", "\n").replace("\r", "\n")
    require("\0" not in value, "請使用 UTF-8 文字")
    if kind in ("html", "htm"):
        parser = StaticHTML()
        parser.feed(value)
        parser.close()
        parser.flush()
        parser.finish_row()
        return parser.lines
    return [(f"L{n}", line) for n, line in enumerate(value.split("\n"), 1)]


def collect(root, message, paths, context_files=()):
    sources, chunks = [], []
    cursor = raw_cursor = 0
    def add(raw, kind, name, local=None):
        nonlocal cursor, raw_cursor
        try:
            parts = extract(raw, kind, root)
        except (ValueError, KeyError, BadZipFile, RuntimeError, ElementTree.ParseError, UnicodeError,
                NotImplementedError, subprocess.TimeoutExpired) as exc:
            raise ValueError(f"{name} 解析失敗，{exc}") from exc
        require(any(text(v) for _, v in parts), f"{name} 無可用的需求內容")
        spans = []
        for position, part in parts:
            raw_cursor += len(part) + bool(chunks)
            require(raw_cursor <= 500_000, "合併需求過長，請拆分工作")
            part = clean(part)
            if chunks:
                cursor += 1
            chunks.append(part)
            if part:
                spans.append(dict(at=position, start=cursor, end=cursor+len(part)))
            cursor += len(part)
            require(cursor <= 500_000, "合併需求過長，請拆分工作")
        source = dict(name=clean(name), kind=kind, sha256=digest(raw), spans=spans)
        if local:
            source["path"] = local
        sources.append(source)

    if text(message):
        add(message.encode(), "text", "輸入文字")
    references = []
    for filename, context in [(p, False) for p in paths] + [(p, True) for p in context_files]:
        path = (root / filename).resolve(strict=True)
        require(path.is_file() and path.stat().st_size <= LIMIT, f"{path.name} 須為 32 MiB 以內的檔案")
        relative = path.relative_to(root).as_posix() if path.is_relative_to(root) else None
        kind = path.suffix.lower()[1:]
        if context or kind in ("sql", "xlsx"):
            require(relative and kind in ("sql", "xlsx"), "參考資料須為工作區內的 SQL 或 XLSX")
            require(path.stat().st_size, f"{path.name} 參考資料不可空白")
            ref = dict(kind=kind, path=relative, name=clean(path.name), sha256=file_hash(path))
            if ref not in references:
                references.append(ref)
        else:
            add(path.read_bytes(), kind, path.name, relative)
    require(sources, "請輸入需求文字或選取檔案")
    result = dict(request="\n".join(chunks), sources=sources)
    if references:
        result["references"] = references
    return result


def supplement(work, extra):
    """Append original source spans. Preserve old evidence and force a new reconciliation."""
    from delivery import archive
    from report import encode, write
    from workspace import child, hash_object
    plan_path = child(work,"plan.json")
    source_path = child(work,"request.json")
    plan, original = read_json(plan_path), read_json(source_path)
    root = work.parents[2]
    validate(original, plan, root)
    require(not extra.get("references"), "請另用原始需求文字或文件補充行為")
    offset = len(original["request"]) + 1
    combined = original["request"] + "\n" + extra["request"]
    require(len(combined) <= 500_000, "合併需求過長，請拆分工作")
    sources = list(original["sources"])
    for source in extra["sources"]:
        spans = [dict(v,start=offset+v["start"],end=offset+v["end"]) for v in source["spans"]]
        sources.append(dict(source,spans=spans,supplement=True))
    request = dict(original,request=combined,sources=sources)
    updated = dict(plan,request=combined)
    validate(request, updated, root)
    backup = archive(work,"evidence",dict(request=original,plan=plan))
    require(read_json(plan_path)==plan and read_json(source_path)==original, "補件時輸入有變動")
    write(source_path, encode(request))
    try:
        require(read_json(plan_path)==plan, "補件時計畫有變動")
        write(plan_path, encode(updated))
    except (ValueError,OSError):
        if read_json(source_path)==request:
            write(source_path, encode(original))
        raise
    return dict(request_sha256=hash_object(request), previous=backup, start=offset)


def validate(request, plan, root):
    require(plan["request"] == request["request"], "需求與匯入快照不符")
    for ref in request.get("references", []):
        from workspace import child
        path = child(root, ref["path"])
        require(path.is_file() and file_hash(path) == ref["sha256"],
                f"參考資料 {ref['name']} 已變動，請重新匯入")
    previous = 0
    for source in request["sources"]:
        require(text(source["name"]) and re.fullmatch("[0-9a-f]{64}", source["sha256"])
                and source["spans"], "需求來源缺少位置或版本")
        if "path" in source:
            from workspace import child
            path = child(root, source["path"])
            require(path.is_file() and file_hash(path) == source["sha256"],
                    f"需求來源 {source['name']} 已變動，請重新匯入")
        for span in source["spans"]:
            start, end = span["start"], span["end"]
            require(text(span["at"]) and previous <= start < end <= len(plan["request"])
                    and not plan["request"][previous:start].strip(), "需求來源定位有缺漏")
            previous = end
    require(previous and not plan["request"][previous:].strip(), "需求來源不完整")


def implementation_instruction(work, source, quote):
    """Check a direct instruction, never the contents of an imported attachment."""
    if source == "request":
        require(quote is None, "原始指示由 request.json 讀取")
        request = read_json(work / "request.json")
        require(not any(s.get("supplement") for s in request["sources"]), "需求補充後請使用本版明確實作回覆")
        spans = [span for item in request["sources"] if item["kind"] == "text"
                 and item["name"] == "輸入文字" and "path" not in item
                 for span in item["spans"]]
        quote = "\n".join(request["request"][s["start"]:s["end"]] for s in spans)
    else:
        require(source == "reply" and text(quote), "請引用使用者明確的實作指示及來源")
    quote = clean(quote.strip())
    original = quote
    # Only complete code spans are data. Preserve the original text in the grant.
    quote = re.sub(r"(?ms)^[ \t]{0,3}(\x60{3,}|~{3,})[^\n]*\n.*?^[ \t]{0,3}\1[ \t]*$", "", quote)
    inline = r"(?<!\x60)\x60([^\x60\n]+)\x60(?!\x60)"
    # Code spans may identify the skill or a document, never supply a verb.
    def reference(match):
        value = match[1].strip()
        if re.fullmatch(r"@skills[\\/]harness[\\/]?", value, re.I):
            return value
        if re.fullmatch(r"[\w./\\-]+\.[a-zA-Z0-9]{1,10}", value):
            return "文件"
        return " "

    prose = re.sub(inline, reference, quote).strip()
    quote = re.sub(inline, lambda m:m[1].replace("?","").replace("？",""), quote).strip()
    # Conservative language guard. The CLI cannot authenticate the speaker.
    polite = r"請(?:先|直接|繼續|接著|立即|現在|幫我|協助|開始|進行)*"
    prefix = r"(?:\$harness\s+)?(?:已切換到執行模式[，,。]\s*)?"
    via = r"(?:透過[ \t]*@harness(?:[ \t]*來[ \t]*|[ \t]*(?=[將把])))?"
    action = r"(?:實作|實現|修正|修好|修復|重構|開工|修改程式)"
    # A reference can qualify a command, but cannot swallow the actual request verb.
    topic = (r"(?:(?:依|按|照|根據|針對)(?:(?!估算|預估|評估|分析|討論|規劃|說明|研究|檢視|審查)"
             r"[\w \t-]){0,76}?(?:計[畫劃]書?|規格|建議|需求|問題|指示|清單|方案|設計|文件|決議|內容|附件|步驟|共識)[ \t]*"
             r"(?:進行|開始|直接|幫我|立即|繼續|接著|現在|完成)?\s*)?")
    # In 「將登入問題也一起修正」 the verb ends the instruction. Do not
    # consume a trailing question, condition or description of the action.
    repair = (r"(?:將|把)(?P<issue>[\w \t-]{0,76}問題)[ \t]*(?:也[ \t]*)?"
              r"(?:(?:一起|一併)[ \t]*)?(?:修正|修好|修復)[。！!]?\Z")
    command = rf"(?:{topic}{action}|{repair})"
    direct = re.match(
        rf"{prefix}(?:{polite}{via}{command}|"
        r"please\s+(?:implement|fix|refactor)\b)", prose, re.I)
    if not direct:
        # Without 「來」 a leading repair verb must introduce a complete issue,
        # not a longer phrase such as 「修正登入問題的方法列成計畫」.
        direct = re.match(rf"{prefix}{polite}透過[ \t]*@harness[ \t]+(?:修正|修好|修復)"
                          r"(?P<issue>[\w \t-]{0,76}問題)[。！!]?\Z", prose, re.I)
    # Match a complete skill token before the command. Keep the original
    # quote for the veto below and for the authorization journal.
    if not direct:
        path = r"@skills[\\/]harness[\\/]?(?:[ \t]*[，,][ \t]*|[ \t]+)"
        direct = re.match(
            rf"(?:{polite}使用[ \t]*{path}(?:{polite})?|{path}{polite}){command}",
            prose, re.I)
    if not direct:
        # Keep 「請把這個 bug 修好」 and direct follow-up actions. The verb
        # must belong to the request, not to quoted text or a longer noun.
        prose = re.sub(r"修好[ \t]+", "修好", prose)
        direct = re.match(prefix + r"請把(?P<issue>[\w \t./\\-]{1,80}?)修好(?=[，,。！!]|並|再|然後|之?後|\Z)",
                          prose, re.I)
    if direct:
        issue = direct["issue"]
        approval = r"(?:確認|核准|批准|同意|審核|核可|授權)"
        planning_issue = issue and (
            not issue.strip()
            or re.search(r"估算|預估|評估|分析|討論|規劃|說明|建議|計[畫劃]|規格|草稿|未確認|範例|示例", issue)
            or re.search(rf"{approval}之?後", issue)
            or re.search(r"PLAN\.md(?![a-z0-9_])", quote, re.I))
        # Distinguish 「實作前的評估」 from objects such as 「前端」 and 「前四項」.
        tail = prose[direct.end():].lstrip()
        # A request to discuss how to implement, or estimate the work, is still planning.
        purpose = re.match(r"[^，,。！？\n]{0,80}?(?:進行|做個?|提出|給出|提供)(?:相關|具體)?"
                           r"(?:估算|預估|評估|分析|討論|規劃|說明|研究|檢視|審查|建議)(?:[，,。！\s]|並|後|再|$)|"
                           r"之?前(?:的|先|[，,]|準備|評估|分析|規劃)|"
                           r"的?(?:計[畫劃]|規劃|評估|可行性|分析)|"
                           r"[^，,。！？\n]{0,80}前(?:置|的)?(?:進行|做)?(?:風險|可行性)?(?:評估|分析|規劃)", tail)
        # A later clause can defer the whole request, e.g. 「，等主管同意後再開工」.
        approval_hold = re.search(
            rf"(?:等待?|待|需)(?:先)?{approval}|"
            r"(?:^|[，,。！!；;：:\s]|但是?|不過|可是|只是|並且?)[ \t]*(?:請)?(?:仍|還)?"
            rf"(?:必須|必|要)?(?:先)?(?:等待?|待|須|需(?!求)|得先|經由?|取得|獲得)[\w \t-]{{1,24}}?{approval}|"
            rf"{approval}(?:之?後)?(?:再|才|方)|(?:禁止|不准|不允許|不得)(?:立即|直接|進行)?{action}", quote)
        hold = re.search(r"請問|是否|能否|可否|[嗎呢][。！]?$|暫緩|暫不|先不|先別|不要|不必|"
                         r"(?:先|僅|只)(?:做|進行|要|需)?(?:評估|討論|規劃|分析|計[畫劃])|"
                         r"前[，, \t]*(?:請)?(?:先|再?(?:評估|分析|檢查|確認|規劃|討論))|"
                         rf"(?:勿|別|不|不用|無須|不得|未)(?:進行)?{action}", quote)
        # A nominalized action or a prerequisite is not itself an instruction.
        planning = re.match(
            r"(?:的?(?:方式|方法|做法|策略|方案|成本|工時|所需|可行性|時程|風險)"
            r"[^。！？\n]{0,80}?(?:提出|提供|給出|進行|做個?|列出|(?:分析|評估|建議|討論|說明)(?!功能|模組|工具))|"
            r"之?後的|之?前(?:先|請|列出|提出|提供|給出|進行|做|比較|討論|說明|檢視|審查))", tail)
        planning_request = re.match(
            r"[^，,。！？\n]{0,80}?(?:方式|方法|做法|策略|方案)[ \t，,]*"
            r"(?:寫|撰寫|列|整理|彙整|編寫|產出|產生|製作|擬定)(?:成|出)?(?:一?[份個])?(?:詳細|完整|具體|初步|簡短|可行的?)?"
            r"(?:計[畫劃]|文件|說明|報告|清單|草稿)", tail)
        direct = not (purpose or planning or planning_issue or hold or approval_hold or planning_request)
    deferred = re.search(r"[?？]|等我|待確認|先確認|是否實作|實作前先|實作計畫(?:書)?[。！]?$|"
                         r"(?:修正|修好|修復|修改|重構|please\s+fix)\s*(?:(?:本版|這份)\s*)?(?:計[畫劃]|(?:需求)?規格|草稿|PLAN\.md\b)|"
                         r"先不要|不要實作|請勿|暫停|暫時不|延後開工|(?:僅|只)(?:做|要|交付)?(?:規劃|計畫)|do not|plan only", quote, re.I)
    require(direct and not deferred, "缺少明確實作指示。需求、選項回覆和計畫通過均維持規劃終點")
    return original


def locate(request, mapping):
    """Match split or combined quotes to every intersecting paragraph in source order."""
    spans = iter((span, f"{n} · {s['name']} {span['at']}") for n, s in enumerate(request["sources"], 1)
                 for span in s["spans"])
    item = next(spans, None)
    offset = 0
    for entry in mapping:
        end = offset + len(entry["quote"])
        labels = []
        while item and item[0]["start"] < end:
            if item[0]["end"] > offset:
                labels.append(item[1])
            if item[0]["end"] > end:
                break
            item = next(spans, None)
        yield "、".join(dict.fromkeys(labels))
        offset = end
