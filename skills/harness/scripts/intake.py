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


_APPROVAL = r"(?:確認|核准|批准|同意|審核|核可|授權|許可|簽核|認可|允許|准許)"
_REFERENCE = r"(?:計[畫劃]書?|規格|建議|需求|問題|指示|清單|方案|設計|文件|決議|內容|附件|步驟|共識)"
_ACTION = r"(?:實作|實現|修正|修好|修復|重構|開工|修改程式)"
_PLAN_END = r"(?:(?:一份)?(?:開發|實作)?計[畫劃]書?|規劃|第(?:0?6|六)階段)"
_PLAN_LIMIT = re.compile(
    r"(?:僅|只)(?:限|要|需要?|能|想要?)?(?:做|進行|執行)?(?:到|至)?"
    rf"(?:產出|產生|輸出|寫出|出|提交|交付|提供|撰寫|完成)?{_PLAN_END}"
    rf"|{_PLAN_END}(?:為止|就好|即可|(?:之?後)?(?:就|即)?(?:停止|停下來|結束))")
_PROHIBITION = (r"(?:禁止|停止|嚴禁|拒絕|不予|不准|不允許|不得|不能|不同意|不可(?:以)?|不許|無權(?:限)?|沒有?權限|勿|"
                r"(?<![性個特類差分識辨區級])別)")
_PLANNING = (r"(?:評估|討論|規[劃畫]|分析|計[畫劃]|審查|檢視|檢查|參考|說明|清單|列表|"
             r"(?i:(?:code)?review)|建議|報告|方案|草稿|提案)")
_PRODUCT_ACTOR = (r"(?:用戶|使用者|會員|管理員|訪客|顧客|客戶|帳號|帳戶|角色|群組|人員|"
                  r"登入者|授權者|擁有者|檢視者|操作員|職員|管理者|編輯者|讀者|系統)"
                  r"(?:也|仍|均|都|一律|暫時|目前|應該?|則|就){0,3}")
_ACCESS_SCOPE = re.compile(r"(?:權限|存取控制|訪問控制|角色設定|讀寫規則|存取規則|權責|授權管理|帳號管理)"
                           r"(?:設定|規則|需求|清單|機制|功能|管理|如下){0,2}(?=[，,；;：:\n、]|$)")
_AUTHORITY = re.compile(r"(?:主管|(?:專案|項目|本案|開發團隊|程式庫)(?:的)?(?:管理員|管理者|(?:管理)?人員|擁有者|負責人))"
                        r"[^，,；;：:\n、]{0,12}$")
_APPROVER = re.compile(r"(?:主管|經理|管理員|委託人|負責人|審核人|我們?|客戶|上級|(?i:PM))"
                       r"(?:尚|還|仍|也|均|一直|目前|並|都|已經|至今|暫時){0,4}$")
_CONNECTOR = r"(?:並且?|也|又|同時|還|亦|且|或|而且)"
_CHANGE_SUBJECT = re.compile(r"你|我|本次|這次|這回|本輪|請|開工|動手|負責人|主管|專案管理員|未經|尚未|未獲|未取得")
_EDIT = r"(?:修改|更動|變更|改動|更改|改寫|編修|編輯|寫入|撰寫|新增|加入|刪除|建立|操作|提交|改|動|碰)"


def _product_actor(text, end, *, active=False):
    """Recognize a role immediately before a predicate or in a permission list."""
    context = re.split(r"[。！!]", text[max(0, end - 192):end])[-1]
    # A permission list cannot override a new instruction or a ban in a
    # later sentence. A project authority is not a listed application role.
    permission = _ACCESS_SCOPE.search(context)
    authority = _AUTHORITY.search(context)
    if (active and authority) or (not permission and (active or authority)):
        return False
    clause = context if permission else re.split(r"[；;：:\n]", context)[-1]
    condition = rf"(?:若|在|如|如果)?(?:尚|還)?(?:未|沒有?)[\w-]{{0,20}}?{_APPROVAL}(?:時|[之以]?前)?[，,]?"
    predicate = rf"(?:可以?|能夠?|有權|允許|只|僅|{_PROHIBITION})"
    # A later role word can be an object in the same list, e.g. 查看帳號.
    actors = rf"(?:{_PRODUCT_ACTOR}|主管)" if permission else _PRODUCT_ACTOR
    for role in re.finditer(actors, clause):
        rest = re.sub(rf"^{condition}(?:就|則|應該?|一律|也|均|都){{0,3}}", "", clause[role.end():])
        if not rest:
            return True
        if _CHANGE_SUBJECT.search(rest) or not re.match(predicate, rest):
            continue
        # 「會員只能檢視，不能修改」 shares the actor. Without a stated
        # permission scope, a bare comma starts a new instruction.
        if re.search(rf"{_CONNECTOR}{{1,3}}$", rest):
            return True
        # Omitted subject or an adjacent second predicate in the same list.
        if permission and (not re.search(r"[，,、；;：:\n]", rest) or re.search(r"(?:[，,、；;：:\n]|但是?|可是|不過)$", rest)):
            return True
    return False


# Read through the noun head (檢視報告的權限問題), allowing another
# action immediately afterwards (並補測). Each later restriction is still
# checked independently against the original, unabridged instruction.
_OBJECT_END = r"(?=$|[，,。！!；;：:\n、]|但是?|不過|可是|然而|並|且|然後|接著|最後|順便|同時|也請|以及|[之以]?後|再|及|與|和|還要|一併|請)"
_DEFECT = (r"(?:[的之][\w-]{0,24}?(?:問題|錯誤|異常|狀況|情況|故障|缺陷|現象)|"
           r"(?:設定|顯示|查詢|行為)(?:問題|錯誤|異常))")


def _describes_object(text, *, feature=False):
    head = rf"(?:{_DEFECT}|[的之](?:權限|功能))" if feature else _DEFECT
    # Paths, file extensions and quotation marks are part of the object.
    return re.match(rf"[^，,。！!；;：:\n、]+{head}{_OBJECT_END}", text)


def _denies_work(text):
    """Constrain the work, while keeping product defects and permissions intact."""
    target = (r"(?:\.[a-zA-Z0-9]{1,16}|程式庫|程式碼?|原始碼|代碼|檔案?|文件|資料夾|目錄|專案|測試|"
              r"東西|任何一?行|功能|模組|問題|(?i:code|repo|readme|makefile|license)|[/\\][\w*-])")
    modifiers = (r"(?:你們?|直接|立即|再|先|自行|擅自|繼續|開始|進行|實際|做出?|執行|作出?|"
                 r"任何(?:一個|一項)?|所有|這個|本次|現有|既有|原有|全部|一切|指定|這些|本|此|的)")
    verb = re.compile(
        rf"{modifiers}{{0,6}}(?:(?P<work>實作|實現|修正|修好|修復|重構|開工|動手|動工|著手|寫程式|開發|動作|提交(?:修改|變更))|"
        rf"(?:對|替|在)?[\w-]{{0,32}}?(?:{target}|內容)(?:上|進行|做出?|任何|的){{0,4}}{_EDIT}|"
        rf"{_EDIT}{modifiers}{{0,5}}內容|"
        rf"{_EDIT}[^，,。！!；;：:\n]{{0,96}}?{target}|(?:{_EDIT}|開始)(?=$|[，,。！!；;：:\n]|並|或|與|和|及|再))")
    for ban in re.finditer(_PROHIBITION, text):
        task = text[ban.end():ban.end() + 256].lstrip("，,：:\n「『")
        action = verb.match(task)
        if not action:
            # The subject may deny a specific change, without mentioning a file.
            head = text[max(0, ban.start() - 48):ban.start()]
            if (_APPROVER.search(head) and not _product_actor(text, ban.start(), active=True)
                    and re.search(rf"^[\w-]{{0,32}}?(?:{_ACTION}|{_EDIT}|開發|調整|更新)", task)):
                return True
            continue
        # Match the entire noun phrase in 「請修正不能修改檔案名稱的問題」,
        # independently of how much of the file name the verb test consumed.
        if (_describes_object(task) or
                re.match(r"[^，,。！!；;：:\n]{1,128}?的(?:問題|錯誤|功能|原因|狀況|情況|異常|提示)", task)):
            head = text[max(0, ban.start() - 128):ban.start()]
            if (ban[0] in ("不能", "無權", "無權限", "不可以") and not head.strip("，,：:\n")
                    or re.search(r"[時後][，,]$", head)
                    or not re.search(r"[，,。！!；;：:\n]|但是?|不過|然而", head)
                    or re.search(r"請(?:幫我)?(?:修正|修復|處理|解決)[^，,。；;\n]*$", head)
                    or re.search(r"的(?:問題|錯誤)(?:也請|請一併)|的提示", task)):
                continue
        active = ban[0] in ("禁止", "嚴禁", "不准", "不允許", "拒絕", "不同意", "停止")
        if action["work"] or task.startswith("你") or not _product_actor(text, ban.start(), active=active):
            return True
    return False


def _pending_approval(text, *, reference=False):
    # Find *each* missing or required decision. Adverbs and the approving
    # party may intervene. Stop at a clause or another predicate.
    pending = (r"(?:尚無|未(?!登入者)|沒(?:有)?|拒絕|等(?!級)|待(?!辦|處理)|須|需(?!求)|得先|要先|要經|"
               r"先(?:讓|經|給|由|徵求|徵得|取得|獲得|得到)|不(?=同意|核准|批准|許可))")
    decision = rf"{pending}(?:(?!{_PROHIBITION}|無法|時|顯示|隱藏)[\w\n-]){{0,24}}?{_APPROVAL}"
    condition = re.compile(r"(?:時|[之以]?前|的話|的時候|的情況下)?[，,：:\n]?"
                           rf"(?:{_PRODUCT_ACTOR})?(?:就|也|都|則|應該?|必須|一律|均|直接|自動|立即|會){{0,3}}{_PROHIBITION}")
    for match in re.finditer(decision, text):
        end = match.end()
        before = text[max(0, match.start() - 18):match.start()]
        after = text[end:end + 64]
        # Restrict exceptions to the grammatical object. Merely mentioning a
        # feature inside an unapproved change is not a feature request.
        obj = re.split(r"[，,。！!；;：:\n]", after, maxsplit=1)[0]
        approver = _APPROVER.search(before)
        # 「待核准的郵件」 still requires a decision. A leading query
        # verb in 「查詢待核准的訂單」 makes the status its object instead.
        if (re.search(r"(?:查詢|顯示|列出|搜尋|檢視|篩選|統計|查找|匯出)(?:尚|仍|還)?$", before)
                and re.match(r"[\w-]+", after)):
            continue
        # In a reference, the status of a business object can qualify the
        # requirement. The document being unapproved is a different condition.
        if (reference and not approver and re.fullmatch(
                r"[的之]?(?:訂單|交易|發票|帳號|使用者|申請|付款|退款|商品|會員|帳戶|客戶)"
                r"[的之]?(?:清單|查詢|顯示|篩選|管理|處理|流程|資料|狀態|功能)?", after)):
            continue
        # A pending plan is not permission to implement that plan.
        if reference and re.match(rf"的|之|{_REFERENCE}", after):
            return True
        if (match[0].startswith(("等", "待")) or "等待" in match[0]
                or re.match(r"的(?:期間|時候|時點|前提|情況|回覆|答覆|回信|郵件|通知|信件|消息)", after)
                or re.match(r"的[\w-]{1,16}?[，,]?(?:請)?(?:再|才|方)", after)):
            return True
        if condition.match(text, end):
            # The previous pass already checked the prohibited action.
            continue
        if re.match(rf"(?:你們?|我們?|本次|這次|這項|此|就|開始|進行){{0,3}}(?:{_ACTION}|{_EDIT}|動手)", after):
            return True
        if re.match(r"(?:對|針對|關於|要對|為|你|我們?|本次|這次|此(?:次|項)|目前|執行|進行)", obj):
            return True
        if re.match(r"的(?!話|情況|時候|時點|前提)", after):
            continue
        # A time condition followed by a system response is a product rule.
        if re.match(rf"(?:時|的情況下)?[，,]?(?:{_PRODUCT_ACTOR})?"
                    r"(?:應該?|請|會|必須|要|則|一律|直接|自動|立即|需){0,3}"
                    r"(?:顯示|隱藏|提示|提醒|回傳|保留|發送|阻止|封鎖|限制|停用|關閉|退回|拒收|阻擋|禁止|不(?:進行)?(?:扣款|退款|出貨|顯示|放行|開放|予以|寄送))", after):
            continue
        # Only a complete product description can contain a nested edit
        # such as 「未核准訂單的修改功能」. An explicit approver holds work.
        separate = re.search(r"[，,。！!；;：:\n]|但是?|然而|不過|這次|本次|目前只", before)
        if approver and re.match(rf"{_ACTION}|{_EDIT}|調整|更新|編修|開發", obj):
            return True
        if not separate and _describes_object(obj):
            continue
        if approver:
            return True
        if not separate and re.match(rf"[\w-]+(?:功能|流程|提示|查詢|頁面|按鈕){_OBJECT_END}", obj):
            continue
        if re.search(rf"{_ACTION}|{_EDIT}|調整|開發|更新|動手|重寫|補丁", obj):
            return True
        if re.search(r"(?:問題|錯誤|功能|流程|提示|顯示|查詢|頁面|按鈕|異常|狀態|畫面|通知|清單)", obj):
            continue
        return True
    return False


def _planning_only(text, combined):
    reporting = r"(?:整理|列出|列舉|列印|回報|回答|回覆|指出|點出|告知|說出|彙整|說明|提出|提供|交付|產生|產出|告訴|簡述|羅列|找出|標出|列示|歸納|描述|標註)"
    limit = (r"(?:只|僅)(?:限於?|供|[需須](?:要)?|准許?|允許|許可|要求|容許|讓|要|能|可|想|希望|先|再|有|做|進行|給|出|是|看|幫我|"
             rf"(?=請|{_PLANNING}|{reporting}))|限於")
    for match in re.finditer(limit, text):
        # A line break or colon inside a limited task is layout. An actor
        # before the limit still belongs to the original, unjoined clause.
        tail = text[match.end():match.end() + 128]
        task = re.sub(r"[，,：:\n]+", "", re.split(r"[。！!；;]|但是?|不過|可是|然而", tail, maxsplit=1)[0])
        addressed = re.match(r"(?:請|由|先|再|讓|暫時|希望|要求|協助|現在|通知|同意|指示){0,6}[你我]", task)
        instruction = match[0].endswith(("要求", "要", "需", "希望", "准", "准許", "允許", "讓", "想", "許可", "容許"))
        if (not addressed and _product_actor(text, match.start(), active=instruction)) or re.match(
                r"[\w-]{1,16}?(?:可以?|能夠?|有權)(?:檢視|閱覽|查看|存取)", task):
            continue
        if match[0].endswith(("允許", "准", "准許", "容許", "許可", "讓")) and re.match(
                rf"(?:主管|{_PRODUCT_ACTOR})(?:查詢|使用|檢視|查看|閱覽|存取|讀取|下載)", task):
            continue
        if re.fullmatch(rf"提供給?(?:主管|{_PRODUCT_ACTOR})(?:查詢|使用|檢視|閱覽|存取)?", task):
            continue
        # A feature name can be the direct object of the request. It does
        # not qualify a separate instruction like 「只要列出有問題的功能」.
        context = text[max(0, match.start() - 96):match.start()]
        direct_object = (not re.search(r"[，,。！!；;：:\n]|但是?|不過|然而|本次|這次|這一回|此次", context)
                         or re.search(r"[時後][，,]$", context)
                         or re.search(r"請(?:幫我)?(?:修正|修復|處理|解決)[^，,。；;\n]*$", context))
        new_predicate = re.search(r"(?:問題|錯誤|缺陷|並且?|且|然後|接著|最後|也請|再|主管|負責人)$", context)
        if direct_object and not (combined or addressed or new_predicate):
            if _describes_object(tail, feature=True):
                continue
        if re.search(r"[^，,。！!；;：:\n]+[，,]?並且?$", text[max(0, match.start() - 48):match.start()]):
            if match[0] in ("只", "僅") and re.match(r"(?:提供|回報|回覆)", task):
                continue
        if re.search(r"[」』](?:按鈕|欄位|標籤)", task):
            continue
        # In 「只要修正問題再提交報告」 a repair is explicitly requested.
        repair = re.match(rf"(?:求|由|請|你們?|幫我|協助|先|直接|繼續|開始|立即|再|進行){{0,8}}(?:{_ACTION}|{_EDIT}|處理|解決|改正|修補)", task)
        if repair:
            first = re.split(r"並|然後|再|接著|最後", task[repair.end():], maxsplit=1)[0]
            if not re.search(rf"{_PLANNING}|{reporting}", first) or re.search(r"的(?:問題|錯誤|異常)$", first):
                continue
        if (re.search(r"查詢|搜尋|篩選|報表|檢索|匯出", context) and re.match(r"列出|顯示|提供", task)
                and not re.search(rf"{_PLANNING}|{_ACTION}|問題|錯誤|缺陷|檔案|程式|變更", task)):
            continue
        if (re.search(_PLANNING, task) or re.search(r"(?:結果|問題|缺陷|行號|原因|有哪些|哪些地方|何處|什麼地方)", task)
                or re.search(reporting, task)):
            return True
    return re.search(rf"{_PLANNING}(?:結果)?(?:就好|即可|而已|再說)|先等一下|先停下來", text)


def _restricted(tail, *, combined=False, reference=False):
    text = re.sub(r"[^\S\n]+", "", tail)
    if re.search(r"(?:^|[，,。！!；;：:\n])"
                 r"(?:你們?|請|先|繼續|務必|現在|這次|目前|本次|此次|暫時|請求|仍|就|要|必須){0,5}"
                 r"(?:保持現狀|維持原樣|保持原狀)(?:[，,。！!；;：:\n]|$)", text):
        return True
    return _denies_work(text) or _pending_approval(text, reference=reference) or _planning_only(text, combined)


def plan_only(message):
    """Apply the same explicit stopping point to guidance and authorization."""
    return bool(_PLAN_LIMIT.search(re.sub(r"\s+", "", message)))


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
    # Only literal, whole-message activation can grant a short command.
    if quote == "$harness apply" or (work is not None and quote == "$harness apply " + work.name):
        return original
    require(not re.match(r"^\$harness\s+(?:apply|plan|continue|explore|status|verify)\b", quote),
            "缺少明確實作指示，請核對工作代號與範圍")
    require(not plan_only(quote), "缺少明確實作指示。本次只交付計畫，請等待新回覆")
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
    skill = r"@(?:harness|skills[\\/]harness[\\/]?)"
    # A review and a repair can share one polite imperative. Only consume a
    # complete review clause; never search arbitrary prose for a later verb.
    review = (r"(?P<review>[ \t]*(?:\$review-agent|審查|檢視)[ \t]*(?:這個|這份|本|此)?"
              r"(?:專案|專案程式碼|程式碼|變更)[ \t]*[，,][ \t]*(?:並|再|然後)[ \t]*)?")
    via = rf"(?:{review}透過[ \t]*{skill}(?:[ \t]*來[ \t]*|[ \t]*(?=[將把])))?"
    action = _ACTION
    # A reference can qualify a command, but cannot swallow the actual request verb.
    topic = (r"(?:(?P<topic>(?:依|按|照|根據|針對)(?:(?!估算|預估|評估|分析|討論|規劃|說明|研究|檢視|審查)"
             rf"[\w \t-]){{0,76}}?)(?:的|之)?{_REFERENCE}\s*"
             r"(?:(?:直接|幫我|立即|繼續|接著|現在)\s*)?"
             r"(?:(?:逐項|逐一|完整)\s*)?(?:(?:進行|開始|完成)\s*)?)?")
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
        direct = re.match(rf"{prefix}{polite}{review}透過[ \t]*{skill}[ \t]+(?:修正|修好|修復)"
                          r"(?P<issue>[\w \t-]{0,76}問題)[。！!]?\Z", prose, re.I)
    # Match a complete skill token before the command. Keep the original
    # quote for the veto below and for the authorization journal.
    if not direct:
        path = r"@skills[\\/]harness[\\/]?(?:[ \t]*[，,][ \t]*|[ \t]+)"
        direct = re.match(
            rf"(?:{polite}使用[ \t]*{path}(?:{polite}|來[ \t]*)?|{path}{polite}){command}",
            prose, re.I)
    if not direct:
        # Keep 「請把這個 bug 修好」 and direct follow-up actions. The verb
        # must belong to the request, not to quoted text or a longer noun.
        prose = re.sub(r"修好[ \t]+", "修好", prose)
        direct = re.match(prefix + r"請把(?P<issue>[\w \t./\\-]{1,80}?)修好(?=[，,。！!]|並|再|然後|之?後|\Z)",
                          prose, re.I)
    if direct:
        issue = direct["issue"]
        approval = _APPROVAL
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

        # Preserve the whole-quote checks for references and inline quotations.
        clause = r"(?:^|[，,。！!；;：:\s]|但是?|不過|可是|只是|並且?) ?(?:請)?"
        combined = bool(direct.groupdict().get("review"))
        # The matched reference may itself carry an approval condition or
        # a work restriction. Check it separately so the following verb and
        # object cannot change which instruction the condition qualifies.
        topic_text = direct.groupdict().get("topic")
        topic_ban = topic_text and _restricted(topic_text, reference=True)
        quoted_ban = (prose != quote or issue) and _restricted(quote, combined=combined)
        approval_hold = topic_ban or _restricted(tail, combined=combined) or quoted_ban or re.search(
            rf"等待?(?:先)?{approval}|(?:須|需)(?:先)?{approval}(?!的)|"
            rf"{clause}(?:仍|還)?(?:必須|必|要)?(?:先)?"
            rf"(?:等待?|待(?!辦|處理)|須|需(?!求)|得先|經由?|取得|獲得)[\w -]{{1,24}}?{approval}|"
            rf"{approval}(?:之?後)?(?:再|才|方)", re.sub(r"[ \t]+", " ", quote))
        hold = re.search(r"請問|是否|能否|可否|[嗎呢][。！]?$|暫緩|暫不|先不|先別|不要|不必|"
                         r"(?:先|僅|只)(?:做|進行|要|需)?(?:評估|討論|規劃|分析|計[畫劃])|"
                         r"(?<!先)前[，, \t]*(?:請)?(?:先|再?(?:評估|分析|檢查|確認|規劃|討論))|"
                         rf"(?:勿|別|不|不用|無須|未)(?:進行)?{action}", quote)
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
                         r"(?:修正|修好|修復|修改|重構|please\s+fix)\s*(?:(?:本版|這份)\s*)?(?:(?:開發)?計[畫劃]|(?:需求)?規格|草稿|PLAN\.md\b)|"
                         r"先不要|不要實作|請勿|暫停|暫時不|延後開工|do not|plan only", quote, re.I)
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
