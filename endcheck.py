"""Structure checks for delivered files. Standard library only. No model call. No grader file is read.

A finding says that a delivered file cannot be opened as its format, or that it lost a name that a
given template or the task text states. The checks are general: they know file formats, not tasks.

    audit(delivered, inputs, instruction) -> list of (kind, path, detail)

delivered, inputs: dict of path -> bytes. instruction: the task text.
Kinds: "unreadable" (the file does not open), "template" (a top-level name of the template with the
same file name is missing), "stated" (a column that the task text states for this file is missing),
"placeholder" (cells of a table hold words such as "per clause" or "TBD" in place of a value).
"""
import csv
import io
import json
import re
import zipfile
from pathlib import PurePosixPath
from xml.etree import ElementTree

MAX_MEMBER = 20 << 20  # a larger zip member is not opened
ZIP_PART = {".docx": "word/document.xml", ".xlsx": "xl/workbook.xml", ".pptx": "ppt/presentation.xml",
            ".odt": "content.xml", ".ods": "content.xml", ".odp": "content.xml", ".odg": "content.xml",
            ".fcstd": "Document.xml"}
PLACEHOLDER_MIN = 3  # fewer such cells in one file are not a finding
# A cell that points at a source or a later time in place of a value. A lone "-" or "N/A" is not in
# the list: it is a usual entry for "no unit" or "does not apply".
PLACEHOLDER = re.compile(
    r"(?:(?:as\s+)?per|see|refer\s+to)\s+(?:the\s+)?(?:clause|section|table|code|standard|spec\w*|drawing|"
    r"document|above|below)s?\.?|tbd|tba|todo|to\s+be\s+(?:determined|confirmed|completed|added)|placeholder|"
    r"xxx+|\?{2,}|lorem\s+ipsum.*", re.IGNORECASE)
MAGIC = {".png": (b"\x89PNG",), ".jpg": (b"\xff\xd8\xff",), ".jpeg": (b"\xff\xd8\xff",), ".gif": (b"GIF8",)}


def norm(name):
    """A column or key name without case and punctuation (the form that task texts call 'insensitive')."""
    return re.sub(r"[^a-z0-9]", "", str(name).lower())


def text_of(data, strict=True):
    """The text of a file. strict: UTF-8 only (JSON). Not strict: a file from an office tool may hold
    single bytes of Windows-1252 (a degree sign, a dash); that is not a fault of a .csv, .md or .txt file."""
    try:
        return data.decode("utf-8-sig")
    except UnicodeDecodeError:
        if strict:
            raise
        return data.decode("cp1252", "replace")


def csv_header(data):
    rows = list(csv.reader(io.StringIO(text_of(data, False))))
    return (rows[0] if rows else []), max(len(rows) - 1, 0)


def sheet_names(data):
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        root = ElementTree.fromstring(z.read("xl/workbook.xml"))
    return [e.get("name") for e in root.iter() if e.tag.endswith("}sheet")]


def cells(name, data):
    """The text cells of a .csv or .xlsx file (without the header row of a .csv)."""
    ext = PurePosixPath(name).suffix.lower()
    if ext == ".csv":
        return [c for row in list(csv.reader(io.StringIO(text_of(data, False))))[1:] for c in row]
    if ext != ".xlsx":
        return []
    out = []
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        names, shared = z.namelist(), []
        if "xl/sharedStrings.xml" in names:
            for si in ElementTree.fromstring(z.read("xl/sharedStrings.xml")):
                shared.append("".join(t.text or "" for t in si.iter() if t.tag.endswith("}t")))
        for n in names:
            if not (n.startswith("xl/worksheets/") and n.endswith(".xml")) or z.getinfo(n).file_size > MAX_MEMBER:
                continue
            for c in ElementTree.fromstring(z.read(n)).iter():
                if not c.tag.endswith("}c"):
                    continue
                if c.get("t") == "s":
                    v = c.find("{*}v")
                    i = int(v.text) if v is not None and (v.text or "").isdigit() else -1
                    out.append(shared[i] if 0 <= i < len(shared) else "")
                elif c.get("t") in ("inlineStr", "str"):
                    out.append("".join(t.text or "" for t in c.iter() if t.tag.endswith("}t") or t.tag.endswith("}v")))
    return out


def members(data):
    """Path -> bytes of the files in a zip. Raises if the zip is broken."""
    out = {}
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        bad = z.testzip()
        if bad:
            raise ValueError(f"member {bad} has a wrong checksum")
        for info in z.infolist():
            if not info.is_dir() and info.file_size <= MAX_MEMBER:
                out[info.filename] = z.read(info)
    return out


def opens(path, data):
    """None if the file opens as its format, or a short reason."""
    ext = PurePosixPath(path).suffix.lower()
    if not data:  # an empty file whose name starts with a dot (.keep, .gitkeep) is a folder marker, not a deliverable
        return None if PurePosixPath(path).name.startswith(".") else "the file is empty"
    try:
        if ext == ".json":
            json.loads(text_of(data))
        elif ext == ".csv":
            if not csv_header(data)[0]:
                return "no header row"
        elif ext == ".zip":
            if not members(data):
                return "the zip has no file"
        elif ext in ZIP_PART:
            with zipfile.ZipFile(io.BytesIO(data)) as z:
                ElementTree.fromstring(z.read(ZIP_PART[ext]))
        elif ext == ".pdf":
            if b"%PDF-" not in data[:1024]:
                return "no PDF header"
            if b"%%EOF" not in data[-2048:]:
                return "no PDF end mark"
        elif ext == ".dxf":
            if not data.startswith(b"AutoCAD Binary DXF"):
                lines = [l.strip() for l in data.decode("utf-8", "replace").splitlines() if l.strip()]
                if "SECTION" not in lines or lines[-1] != "EOF":
                    return "no SECTION group or no EOF group"
        elif ext in (".xml", ".svg"):
            ElementTree.fromstring(data)
        elif ext in MAGIC:
            if not data.startswith(MAGIC[ext]):
                return "wrong file signature"
        elif ext in (".md", ".txt"):
            if not text_of(data, False).strip():
                return "only white space"
    except Exception as e:  # any parser error is the finding
        return f"{type(e).__name__}: {str(e)[:120]}"
    return None


def stated_columns(instruction):
    """File name -> column names, from lines of the task text that name a .csv file and then columns.

    Only a line of a table whose text has the word 'column' in its header line is used, or a line
    that itself has the word 'column'. The names are the back-quoted words after the file name. A name
    is one word without a space (letters, digits, "_", "-"). Outside a table the text in brackets is not
    read: it holds sources, not columns."""
    out, table_has_columns = {}, False
    for line in instruction.splitlines():
        if not line.lstrip().startswith("|"):
            table_has_columns = False
        elif "column" in line.lower() and "`" not in line:
            table_has_columns = True
        m = re.search(r"`([^`\s]+\.csv)`", line)
        if not m or not (table_has_columns or "column" in line.lower()):
            continue
        rest = line[m.end():]
        if not line.lstrip().startswith("|"):
            rest = re.sub(r"\([^()]*\)", " ", rest)
        names = [n for n in re.findall(r"`([^`]+)`", rest) if re.fullmatch(r"[A-Za-z_][\w\-]*", n)]
        if names:
            out.setdefault(PurePosixPath(m.group(1)).name, names)
    return out


def missing(wanted, have):
    have = {norm(h) for h in have}
    return [w for w in wanted if norm(w) and norm(w) not in have]


def audit(delivered, inputs, instruction=""):
    findings = []
    flat = {}  # every delivered file, with the members of delivered zips
    for path, data in delivered.items():
        reason = opens(path, data)
        if reason:
            findings.append(("unreadable", path, reason))
            continue
        flat[path] = data
        if path.lower().endswith(".zip"):
            for name, part in members(data).items():
                inner = f"{path}!{name}"
                reason = opens(name, part)
                if reason:
                    findings.append(("unreadable", inner, reason))
                else:
                    flat[inner] = part
    templates = {}
    for path, data in inputs.items():
        templates.setdefault(PurePosixPath(path).name, []).append((path, data))
    stated = stated_columns(instruction)
    for path, data in flat.items():
        name = PurePosixPath(path.split("!")[-1]).name
        ext = PurePosixPath(name).suffix.lower()
        same = [t for t in templates.get(name, []) if "template" in t[0].lower()]
        try:
            for tpath, tdata in same[:1]:
                if ext == ".json":
                    t, d = json.loads(text_of(tdata)), json.loads(text_of(data))
                    if isinstance(t, dict):
                        lost = missing(t.keys(), d.keys() if isinstance(d, dict) else [])
                        if lost:
                            findings.append(("template", path, f"keys of {tpath} missing: {lost[:12]}"))
                elif ext == ".csv":
                    lost = missing(csv_header(tdata)[0], csv_header(data)[0])
                    if lost:
                        findings.append(("template", path, f"columns of {tpath} missing: {lost[:12]}"))
                elif ext == ".xlsx":
                    lost = missing(sheet_names(tdata), sheet_names(data))
                    if lost:
                        findings.append(("template", path, f"sheets of {tpath} missing: {lost[:12]}"))
            held = [c.strip() for c in cells(name, data) if PLACEHOLDER.fullmatch(c.strip())]
            if len(held) >= PLACEHOLDER_MIN:
                findings.append(("placeholder", path, f"{len(held)} cells hold words in place of a value, "
                                 f"for example {sorted(set(held))[:3]}"))
            if ext == ".csv" and name in stated:
                lost = missing(stated[name], csv_header(data)[0])
                if lost:
                    findings.append(("stated", path, f"columns stated in the task text missing: {lost[:12]}"))
        except Exception as e:
            findings.append(("unreadable", path, f"{type(e).__name__}: {str(e)[:120]}"))
    return findings
