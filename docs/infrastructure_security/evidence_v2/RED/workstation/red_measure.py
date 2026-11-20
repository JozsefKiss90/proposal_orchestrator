"""RED R1: measure the semi-final Part B against the 2026 MSCA-DN form, pages per sub-section.

usage:
  py -3.10 red_measure.py measure --docx <accepted.docx> --pdf <accepted.pdf> --out <new or empty folder>

Both inputs come from red_word.ps1: a copy of the draft with every tracked change accepted in Word
(decision msca-dn-red-reduction-lane_2026-11-20, D7), and the PDF Word exported from it. The PDF is Word's own
layout, so its pages are the pages that count. The script reads both (read-only) and writes into --out:
  measure.json   every measurement, no text of the draft (paragraphs appear as counts and positions only)
  budget.md      pages now and pages at 30 per sub-section, for a person to read

The form's rules (Tpl_Application Form (Part B) (HE MSCA DN).pdf, V6.0 of 04.04.2026, in Tier 2A) are in FORM
with the page each comes from. A contradiction of the form is a finding: the step prints it and ends
RESULT=unexpected (handoff rule 6). Being over 30 pages is the measurement, not a finding.

Prints key=value lines of counts, sizes, page numbers and hashes only, never a word of the draft; the last line
is RESULT=expected or RESULT=unexpected. Standard library and PyMuPDF only.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
import sys
import traceback
import zipfile
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Tuple

FORM: Dict[str, Any] = {
    "source": "docs/tier2a_instrument_schemas/application_forms/msca/Tpl_Application Form (Part B) (HE MSCA DN).pdf",
    "version": "6.0 of 04.04.2026",
    "page_mm": [210, 297],                      # form p.5: "The page size is A4"
    "margin_min_mm": 15,                        # form p.5: all margins at least 15 mm, headers and footers apart
    "font_min_pt": 11,                          # form p.5: throughout the proposal, tables included
    "footnote_pt": 8,                           # form p.5: literature references in footnotes, font size 8
    "line_spacing_min": "single",               # form p.5: a minimum of single line spacing
    "character_spacing": "standard",            # form p.5: standard character spacing
    "chars_per_page": [5000, 6000],             # form p.5: an indication for a font other than the reference font
    "sections_1_to_3_pages": 30,                # form p.4: of the maximum 30 pages applied to sections 1, 2 and 3
    "section_1_page": 5,                        # form p.4: section 1 must start on page 5
    "b1_pages": 34,                             # form p.4: the maximum total length of document 1 is 34 pages
    "reference_font": "Times New Roman",        # form p.5
}

ORDER = ["1", "1.1", "1.2", "1.3", "1.4", "2", "2.1", "2.2", "2.3", "2.4", "3", "3.1", "3.2"]
HINT = {
    "1": r"excellence", "2": r"impact", "3": r"quality and efficiency|implementation",
    "1.1": r"quality and pertinence|objectives", "1.2": r"soundness|methodolog",
    "1.3": r"quality and credibility|training", "1.4": r"supervision",
    "2.1": r"contribution to structuring|structuring doctoral", "2.2": r"credibility of the measures|career perspectives",
    "2.3": r"suitability and quality|dissemination|exploitation", "2.4": r"magnitude",
    "3.1": r"quality and effectiveness|work plan", "3.2": r"quality, capacity|capacity and role|participant",
}   # from SB host/lane/sb_draft.py HEADING_HINT, with the three section titles of the form added
END = re.compile(r"^\s*4\.?\s+.*recruitment strategy|STOP PAGE COUNT|^\s*DOCUMENT 2\b", re.I)
HEAD = re.compile(r"^\s*(\d)(?:\.(\d))?\.?\s+(\S.*)$")
NUMBER_ONLY = re.compile(r"^\s*(\d(?:\.\d)?)\.?\s*$")
TOC_LINE = re.compile(r"(\.{3,}|\s)\d{1,3}\s*$")
INSTRUCTION = re.compile(r"please remove|\[insert|START PAGE COUNT|STOP PAGE COUNT|Instructions?\b.*remove", re.I)

W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
WP = "{http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing}"
TWIP_MM = 25.4 / 1440
EMU_CM = 360000


def say(key: str, value: object) -> None:
    print(f"{key}={value}")


# --- locating the sub-sections in an ordered list of lines or paragraphs ------------------------------------------------


def candidate(text: str, style: str) -> Optional[Tuple[str, int]]:
    """(marker, 2 for certain or 1 for likely) when the line opens a section or sub-section."""
    if style.upper().startswith("TOC") or TOC_LINE.search(text):
        return None
    m = HEAD.match(text)
    if not m:
        return None
    marker = m.group(1) + ("." + m.group(2) if m.group(2) else "")
    if marker not in ORDER:
        return None
    rest = m.group(3).strip()
    if re.search(HINT[marker], rest, re.I):
        return marker, 2
    if rest[:1].isupper() and len(rest) <= 150 and not rest.endswith((".", ",", ";", ":")):
        return marker, 1
    return None


def locate(items: Iterable[Tuple[float, str, str]]) -> Tuple[Dict[str, float], Optional[float]]:
    """Where each section and sub-section starts, in the order of the form, and where section 3 ends.

    items are (position, text, style) in any order; a line holding only a number is read with the next line."""
    rows = sorted(items, key=lambda it: it[0])
    joined: List[Tuple[float, str, str]] = []
    i = 0
    while i < len(rows):
        pos, text, style = rows[i]
        if (NUMBER_ONLY.match(text) and i + 1 < len(rows) and rows[i + 1][0] - pos < 0.03
                and not HEAD.match(rows[i + 1][1]) and not NUMBER_ONLY.match(rows[i + 1][1])):
            joined.append((pos, text.strip() + " " + rows[i + 1][1].strip(), style))
            i += 2
            continue
        joined.append((pos, text, style))
        i += 1
    cands = [(pos, *c) for pos, text, style in joined if (c := candidate(text, style))]
    found: Dict[str, float] = {}
    prev = -math.inf
    for marker in ORDER:
        mine = [(pos, score) for pos, mk, score in cands if mk == marker and pos > prev]
        pick = next((pos for pos, score in mine if score == 2), None)
        if pick is None:
            pick = next((pos for pos, _ in mine), None)
        if pick is not None:
            found[marker] = pick
            prev = pick
    end = next((pos for pos, text, style in joined if pos > prev and END.search(text)
                and not style.upper().startswith("TOC") and not TOC_LINE.search(text)), None)
    return found, end


def spans(found: Dict[str, float], end: float) -> List[dict]:
    """One row per section found: the page it starts on (1-based) and its length in pages."""
    keys = [k for k in ORDER if k in found]
    rows = []
    for n, k in enumerate(keys):
        stop = found[keys[n + 1]] if n + 1 < len(keys) else end
        rows.append({"sub": k, "start": round(found[k], 4), "start_page": int(found[k]) + 1,
                     "pages": round(stop - found[k], 4)})
    return rows


def budget(rows: List[dict], limit: int) -> List[dict]:
    """Pages at *limit* if every sub-section gave up the same share. A proposal for people, not a rule: the form
    lets applicants share the 30 pages freely (form p.4)."""
    total = sum(r["pages"] for r in rows)
    out = []
    for r in rows:
        prop = r["pages"] * limit / total if total else 0.0
        out.append({"sub": r["sub"], "pages": r["pages"], "share": r["pages"] / total if total else 0.0,
                    "proportional": prop, "cut": r["pages"] - prop})
    return out


def last_page(end: float, top_frac: float) -> int:
    """The 1-based page on which section 3 ends, given where section 4 (or the stop marker) starts."""
    whole = math.floor(end)
    return whole if end - whole <= top_frac + 0.03 else whole + 1


# --- the Word copy ------------------------------------------------------------------------------------------------------


def _attrs(el: Optional[ET.Element]) -> Dict[str, str]:
    return {k.replace(W, ""): v for k, v in el.attrib.items()} if el is not None else {}


class Styles:
    """Effective paragraph spacing and run size from styles.xml: document defaults, then the table style, then the
    paragraph style chain, then the run style chain (the order Word applies them). Direct formatting is the
    caller's."""

    def __init__(self, xml: Optional[bytes]) -> None:
        self.by_id: Dict[str, ET.Element] = {}
        self.default_para = ""
        self.doc_spacing: Dict[str, str] = {}
        self.doc_rpr: Optional[ET.Element] = None
        if not xml:
            return
        root = ET.fromstring(xml)
        dd = root.find(f"{W}docDefaults")
        if dd is not None:
            self.doc_spacing = _attrs(dd.find(f"{W}pPrDefault/{W}pPr/{W}spacing"))
            self.doc_rpr = dd.find(f"{W}rPrDefault/{W}rPr")
        for st in root.findall(f"{W}style"):
            sid = st.get(f"{W}styleId", "")
            self.by_id[sid] = st
            if st.get(f"{W}type") == "paragraph" and st.get(f"{W}default") in ("1", "true"):
                self.default_para = sid

    def chain(self, sid: Optional[str]) -> List[ET.Element]:
        out: List[ET.Element] = []
        seen = set()
        while sid and sid in self.by_id and sid not in seen:
            seen.add(sid)
            out.append(self.by_id[sid])
            based = self.by_id[sid].find(f"{W}basedOn")
            sid = based.get(f"{W}val") if based is not None else None
        return list(reversed(out))

    def _para_chain(self, pstyle: str, tblstyle: Optional[str]) -> List[ET.Element]:
        return self.chain(tblstyle) + self.chain(pstyle or self.default_para)

    def spacing(self, pstyle: str, tblstyle: Optional[str]) -> Dict[str, object]:
        out: Dict[str, object] = dict(self.doc_spacing)
        for st in self._para_chain(pstyle, tblstyle):
            out.update(_attrs(st.find(f"{W}pPr/{W}spacing")))
        return _spacing_numbers(out)

    def rpr_chain(self, pstyle: str, rstyle: Optional[str], tblstyle: Optional[str]) -> List[ET.Element]:
        out = [self.doc_rpr] if self.doc_rpr is not None else []
        for st in self._para_chain(pstyle, tblstyle) + self.chain(rstyle):
            r = st.find(f"{W}rPr")
            if r is not None:
                out.append(r)
        return out

    def size(self, pstyle: str, rstyle: Optional[str], tblstyle: Optional[str]) -> int:
        """Half-points; 20 (10 pt) is Word's built-in default when nothing sets it."""
        val = 20
        for r in self.rpr_chain(pstyle, rstyle, tblstyle):
            sz = r.find(f"{W}sz")
            if sz is not None and sz.get(f"{W}val", "").isdigit():
                val = int(sz.get(f"{W}val"))
        return val


def _spacing_numbers(raw: Dict[str, Any]) -> Dict[str, object]:
    out: Dict[str, object] = {}
    for k, v in raw.items():
        if k in ("before", "after", "line") and str(v).lstrip("-").isdigit():
            out[k] = int(v)
        elif k in ("lineRule", "beforeAutospacing", "afterAutospacing"):
            out[k] = v
    return out


def _condensed(rprs: List[ET.Element]) -> bool:
    spacing, scale = 0, 100
    for r in rprs:
        sp, w = r.find(f"{W}spacing"), r.find(f"{W}w")
        if sp is not None and sp.get(f"{W}val", "").lstrip("-").isdigit():
            spacing = int(sp.get(f"{W}val"))
        if w is not None and w.get(f"{W}val", "").isdigit():
            scale = int(w.get(f"{W}val"))
    return spacing < 0 or scale < 100


class _Para:
    def __init__(self, n: int, el: ET.Element, parents: Dict[ET.Element, ET.Element]) -> None:
        self.n, self.el = n, el
        ppr = el.find(f"{W}pPr")
        ps = ppr.find(f"{W}pStyle") if ppr is not None else None
        self.style = ps.get(f"{W}val", "") if ps is not None else ""
        self.ppr = ppr
        self.table: Optional[ET.Element] = None
        self.textbox = False
        up = parents.get(el)
        while up is not None:
            if up.tag == f"{W}tbl" and self.table is None:
                self.table = up
            if up.tag == f"{W}txbxContent":
                self.textbox = True
            up = parents.get(up)
        self.runs = [r for r in el.iter(f"{W}r") if _owner(r, parents) is el]
        self.text = "".join(_run_text(r) for r in self.runs)
        self.drawings = [d for d in el.iter(f"{W}drawing") if _owner(d, parents) is el] + \
                        [d for d in el.iter(f"{W}pict") if _owner(d, parents) is el]

    @property
    def tblstyle(self) -> Optional[str]:
        if self.table is None:
            return None
        ts = self.table.find(f"{W}tblPr/{W}tblStyle")
        return ts.get(f"{W}val") if ts is not None else None


def _owner(el: ET.Element, parents: Dict[ET.Element, ET.Element]) -> Optional[ET.Element]:
    up = parents.get(el)
    while up is not None and up.tag != f"{W}p":
        up = parents.get(up)
    return up


def _run_text(r: ET.Element) -> str:
    out = []
    for child in r:
        if child.tag == f"{W}t":
            out.append(child.text or "")
        elif child.tag == f"{W}tab":
            out.append("\t")
        elif child.tag == f"{W}noBreakHyphen":
            out.append("-")
    return "".join(out)


def _direct_size(rpr: Optional[ET.Element], size: int) -> int:
    """The run's own w:sz in half-points, else *size*."""
    sz = rpr.find(f"{W}sz") if rpr is not None else None
    val = sz.get(f"{W}val", "") if sz is not None else ""
    return int(val) if val.isdigit() else size


def _hist_add(hist: Counter, key: str, n: int) -> None:
    if n:
        hist[key] += n


def docx_measure(path: Path) -> dict:
    with zipfile.ZipFile(path) as z:
        names = set(z.namelist())
        doc = ET.fromstring(z.read("word/document.xml"))
        styles = Styles(z.read("word/styles.xml") if "word/styles.xml" in names else None)
        foot = ET.fromstring(z.read("word/footnotes.xml")) if "word/footnotes.xml" in names else None
    body = doc.find(f"{W}body")
    if body is None:
        raise ValueError("no w:body")
    parents = {c: p for p in doc.iter() for c in p}
    paras = [_Para(n, el, parents) for n, el in enumerate(body.iter(f"{W}p"))]

    found, end = locate((float(p.n), p.text, p.style) for p in paras if not p.textbox)
    start = found[ORDER[0]] if ORDER[0] in found else (min(found.values()) if found else 0.0)
    stop = end if end is not None else float(len(paras))
    keys = [k for k in ORDER if k in found]

    def sub_of(n: int) -> str:
        cur = ""
        for k in keys:
            if found[k] <= n:
                cur = k
        return cur

    region = [p for p in paras if start <= p.n < stop]

    sects = list(body.iter(f"{W}sectPr"))
    margins: Dict[str, float] = {}
    page: Dict[str, Any] = {"w_mm": None, "h_mm": None, "a4": None}
    for s in sects:
        pg_mar = _attrs(s.find(f"{W}pgMar"))
        for k in ("top", "bottom", "left", "right", "header", "footer"):
            if pg_mar.get(k, "").lstrip("-").isdigit():
                v = abs(int(pg_mar[k])) * TWIP_MM
                margins[k] = round(min(margins.get(k, v), v), 1)
        sz = _attrs(s.find(f"{W}pgSz"))
        if sz.get("w", "").isdigit() and sz.get("h", "").isdigit():
            w_mm, h_mm = int(sz["w"]) * TWIP_MM, int(sz["h"]) * TWIP_MM
            a4 = abs(min(w_mm, h_mm) - 210) < 1 and abs(max(w_mm, h_mm) - 297) < 1
            page = {"w_mm": round(w_mm, 1), "h_mm": round(h_mm, 1), "a4": bool(a4 and page["a4"] is not False)}

    before_total = after_total = 0
    with_before = with_after = below_single = autospacing = contextual = 0
    pairs: Counter = Counter()
    lines: Counter = Counter()
    empty = longest = run = 0
    breaks = section_breaks = 0
    instructions: Counter = Counter()
    pictures: List[Dict[str, Any]] = []
    run_sizes: Counter = Counter()
    table_sizes: Counter = Counter()
    condensed = 0
    foot_refs = 0
    for p in region:
        sp = dict(styles.spacing(p.style, p.tblstyle))
        direct = p.ppr.find(f"{W}spacing") if p.ppr is not None else None
        sp.update(_spacing_numbers(dict(_attrs(direct))))
        b, a = int(str(sp.get("before", 0))), int(str(sp.get("after", 0)))
        if p.table is None:
            before_total += b
            after_total += a
            with_before += b > 0
            with_after += a > 0
            _hist_add(pairs, f"{b / 20:g}/{a / 20:g}", 1)
        rule = str(sp.get("lineRule", "auto"))
        line = int(str(sp.get("line", 240)))
        lines[f"{rule} {line / 240:.2f}" if rule == "auto" else f"{rule} {line / 20:g}pt"] += 1
        if rule == "auto" and line < 240:
            below_single += 1
        if str(sp.get("beforeAutospacing", "0")) in ("1", "true") or str(sp.get("afterAutospacing", "0")) in ("1", "true"):
            autospacing += 1
        if p.ppr is not None and p.ppr.find(f"{W}contextualSpacing") is not None:
            contextual += 1
        if p.ppr is not None and p.ppr.find(f"{W}pageBreakBefore") is not None:
            breaks += 1
        if p.ppr is not None and p.ppr.find(f"{W}sectPr") is not None:
            section_breaks += 1
        breaks += sum(1 for br in p.el.iter(f"{W}br") if br.get(f"{W}type") == "page" and _owner(br, parents) is p.el)
        foot_refs += sum(1 for _ in p.el.iter(f"{W}footnoteReference"))
        if p.table is None and not p.text.strip() and not p.drawings:
            empty += 1
            run += 1
            longest = max(longest, run)
        else:
            run = 0
        if INSTRUCTION.search(p.text):
            instructions[sub_of(p.n)] += 1
        for d in p.drawings:
            ext = d.find(f".//{WP}extent")
            if ext is not None:
                pictures.append({"sub": sub_of(p.n), "w_cm": round(int(ext.get("cx", "0")) / EMU_CM, 2),
                                 "h_cm": round(int(ext.get("cy", "0")) / EMU_CM, 2)})
            else:
                pictures.append({"sub": sub_of(p.n), "w_cm": None, "h_cm": None})
        for r in p.runs:
            rpr = r.find(f"{W}rPr")
            rs = rpr.find(f"{W}rStyle") if rpr is not None else None
            rstyle = rs.get(f"{W}val") if rs is not None else None
            chain = styles.rpr_chain(p.style, rstyle, p.tblstyle) + ([rpr] if rpr is not None else [])
            size = _direct_size(rpr, styles.size(p.style, rstyle, p.tblstyle))
            n = len(_run_text(r))
            _hist_add(table_sizes if p.table is not None else run_sizes, f"{size / 2:.1f}", n)
            if n and _condensed(chain):
                condensed += 1

    tables = [t for t in body.iter(f"{W}tbl")
              if any(start <= p.n < stop for p in paras if p.table is t)]
    margins_lr: Counter = Counter()
    for t in tables:
        cell_mar = t.find(f"{W}tblPr/{W}tblCellMar")
        if cell_mar is None:
            ts = t.find(f"{W}tblPr/{W}tblStyle")
            st = styles.by_id.get(ts.get(f"{W}val", "")) if ts is not None else None
            cell_mar = st.find(f"{W}tblPr/{W}tblCellMar") if st is not None else None
        if cell_mar is None:
            margins_lr["default"] += 1
            continue
        side: Dict[str, float] = {}
        for k in ("left", "right", "start", "end"):
            edge = cell_mar.find(f"{W}{k}")
            width = edge.get(f"{W}w", "") if edge is not None else ""
            if width.isdigit():
                side[{"start": "left", "end": "right"}.get(k, k)] = int(width) * TWIP_MM
        margins_lr[f"{side.get('left', 0):.1f}/{side.get('right', 0):.1f}"] += 1

    foot_sizes: Counter = Counter()
    defined = 0
    if foot is not None:
        for fn in foot.findall(f"{W}footnote"):
            if fn.get(f"{W}type") in ("separator", "continuationSeparator", "continuationNotice"):
                continue
            defined += 1
            for fp in fn.iter(f"{W}p"):
                fppr = fp.find(f"{W}pPr")
                ps = fppr.find(f"{W}pStyle") if fppr is not None else None
                pst = ps.get(f"{W}val", "") if ps is not None else ""
                for r in fp.iter(f"{W}r"):
                    rpr = r.find(f"{W}rPr")
                    rs = rpr.find(f"{W}rStyle") if rpr is not None else None
                    size = _direct_size(rpr, styles.size(pst, rs.get(f"{W}val") if rs is not None else None, None))
                    _hist_add(foot_sizes, f"{size / 2:.1f}", len(_run_text(r)))

    return {
        "page": page, "margins_mm": margins, "sections": len(sects),
        "region": {"found": keys, "end_found": end is not None, "paragraphs": len(region)},
        "spacing": {"before_pt_total": before_total / 20, "after_pt_total": after_total / 20,
                    "paragraphs_with_before": with_before, "paragraphs_with_after": with_after,
                    "before_after_pt": dict(pairs), "autospacing": autospacing, "contextual": contextual},
        "line_spacing": dict(lines), "below_single_line": below_single,
        "empty_paragraphs": empty, "empty_longest_run": longest,
        "page_breaks": breaks, "section_breaks": section_breaks,
        "instructions": {"total": sum(instructions.values()), "by_sub": dict(instructions)},
        "pictures": pictures,
        "tables": {"count": len(tables), "rows": sum(len(t.findall(f"{W}tr")) for t in tables),
                   "cell_margin_mm_lr": dict(margins_lr), "text_sizes_pt": dict(table_sizes)},
        "run_sizes_pt": dict(run_sizes), "condensed_runs": condensed,
        "footnotes": {"references_in_region": foot_refs, "defined": defined, "sizes_pt": dict(foot_sizes)},
    }


# --- the PDF ------------------------------------------------------------------------------------------------------------


def _is_mark(span: dict) -> bool:
    """A footnote reference or a similar mark: raised, or a short run of digits and signs."""
    t = span["text"].strip()
    return bool(span["flags"] & 1) or (0 < len(t) <= 3 and not re.search(r"[A-Za-z]", t))


def pdf_measure(path: Path, top_pt: float, bottom_pt: float) -> dict:
    import pymupdf

    doc = pymupdf.open(path)
    items: List[Tuple[float, str, str]] = []
    spans_at: List[Tuple[float, int, dict]] = []
    top_frac = 0.0
    lefts: List[float] = []
    for idx, page in enumerate(doc):
        h = page.rect.height
        top_frac = top_pt / h
        blocks = [b for b in page.get_text("dict")["blocks"] if b.get("type") == 0]
        if blocks:
            lefts.append(min(b["bbox"][0] for b in blocks))
        for block in blocks:
            for line in block["lines"]:
                y0, y1 = line["bbox"][1], line["bbox"][3]
                if y0 < top_pt - 1 or y1 > h - bottom_pt + 1:
                    continue                             # header or footer
                pos = idx + y0 / h
                items.append((pos, "".join(s["text"] for s in line["spans"]), ""))
                for s in line["spans"]:
                    spans_at.append((pos, idx, s))
    found, end = locate(items)
    last_text = max((p for p, _, _ in items), default=float(doc.page_count))
    end_pos = end if end is not None else last_text + 0.01
    rows = spans(found, end_pos)
    start = found.get(ORDER[0], min(found.values()) if found else 0.0)
    s1_page = int(start) + 1
    last = last_page(end_pos, top_frac) if end is not None else int(last_text) + 1

    sizes: Counter = Counter()
    fonts: Counter = Counter()
    below11: Counter = Counter()
    foot: Counter = Counter()
    below8: Counter = Counter()
    for pos, idx, s in spans_at:
        if not (start <= pos < end_pos):
            continue
        n = len(s["text"].strip())
        if not n:
            continue
        size = round(s["size"] * 2) / 2
        sizes[f"{size:.1f}"] += n
        fonts[s["font"]] += n
        if _is_mark(s) or s["size"] >= FORM["font_min_pt"] - 0.05:
            continue
        if s["size"] < FORM["footnote_pt"] - 0.5:
            below8[idx + 1] += n
        elif s["size"] <= FORM["footnote_pt"] + 0.5:
            foot[idx + 1] += n
        else:
            below11[idx + 1] += n
    body_chars = sum(sizes.values())
    times = sum(n for f, n in fonts.items() if re.search(r"times|tiro|nimbus ?rom", f, re.I))
    measured = round(end_pos - start, 4)
    return {
        "pages": doc.page_count, "found": [r["sub"] for r in rows], "end_found": end is not None,
        "section1_start_page": s1_page, "last_page": last, "s13_whole_pages": last - s1_page + 1,
        "s13_measured_pages": measured, "rows": rows,
        "chars_body": body_chars, "chars_per_page": round(body_chars / measured) if measured > 0 else 0,
        "size_hist_pt": dict(sizes), "fonts": dict(fonts),
        "times_share": round(times / body_chars, 4) if body_chars else 0.0,
        "below11_chars": sum(below11.values()), "below11_pages": sorted(below11),
        "footnote_size_chars": sum(foot.values()), "footnote_size_pages": sorted(foot),
        "below8_chars": sum(below8.values()), "below8_pages": sorted(below8),
        "text_left_pt": round(sorted(lefts)[len(lefts) // 2], 1) if lefts else 0.0,
    }


# --- findings -----------------------------------------------------------------------------------------------------------


PT_PER_MM = 72 / 25.4
SCALE_TOLERANCE_PT = 6.0                         # about 2 mm: indents and table overhangs stay inside it


def pdf_sizes_trusted(d: dict, p: dict) -> bool:
    """True when the PDF's median left text edge meets the docx left margin. PyMuPDF read one Word PDF (R1-2,
    2026-11-20) in coordinates shrunk by about 0.727, so every size it reported was 0.727 times too small, while
    the operator saw 11 pt in Word and in the PDF. Then the size checks come from the docx alone."""
    left = d["margins_mm"].get("left")
    if left is None or not p.get("text_left_pt"):
        return False
    return abs(p["text_left_pt"] - left * PT_PER_MM) <= SCALE_TOLERANCE_PT


def findings_of(d: dict, p: Optional[dict]) -> List[str]:
    out = []
    if d["page"]["a4"] is False:
        out.append("page_not_a4")
    for k in ("top", "bottom", "left", "right"):
        if k in d["margins_mm"] and d["margins_mm"][k] < FORM["margin_min_mm"] - 0.05:
            out.append(f"margin_{k}_below_15mm")
    if d["below_single_line"]:
        out.append("line_spacing_below_single")
    if d["condensed_runs"]:
        out.append("condensed_character_spacing")
    if any(float(k) < FORM["font_min_pt"] - 0.05 for k in d["tables"]["text_sizes_pt"]):
        out.append("docx_table_text_below_11pt")
    # body text outside tables; footnotes live in their own part and keep their 8 pt (form p.5)
    if any(float(k) < FORM["font_min_pt"] - 0.05 for k in d["run_sizes_pt"]):
        out.append("docx_body_text_below_11pt")
    if p is not None:
        if p["section1_start_page"] != FORM["section_1_page"]:
            out.append("section1_not_on_page_5")
        if pdf_sizes_trusted(d, p):
            if p["below11_chars"]:
                out.append("pdf_text_below_11pt")
            if p["below8_chars"]:
                out.append("pdf_text_below_8pt")
        if len(p["found"]) != len(ORDER):
            out.append("pdf_sub_sections_missing")
        if not p["end_found"]:
            out.append("pdf_end_of_section_3_not_found")
    return out


# --- the command --------------------------------------------------------------------------------------------------------


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _budget_md(p: dict, d: dict) -> str:
    rows = budget(p["rows"], FORM["sections_1_to_3_pages"])
    lines = ["# R1 budget: pages per sub-section", "",
             f"Sections 1 to 3 run from page {p['section1_start_page']} to page {p['last_page']}: "
             f"{p['s13_whole_pages']} pages counted against the limit of {FORM['sections_1_to_3_pages']} "
             f"(form p.4). Measured length {p['s13_measured_pages']:.1f} pages.", "",
             "The proportional column shares 30 pages in the draft's own proportions. The form lets applicants "
             "share the pages freely, so this column is a starting point for people, not a rule.", "",
             "| Sub-section | Starts on page | Pages now | Share | Pages at 30 | To cut |", "|---|---|---|---|---|---|"]
    for r, row in zip(rows, p["rows"]):
        lines.append(f"| {r['sub']} | {row['start_page']} | {r['pages']:.2f} | {r['share']:.1%} | "
                     f"{r['proportional']:.2f} | {r['cut']:.2f} |")
    lines += ["", f"Pictures in sections 1 to 3: {len(d['pictures'])}. Empty paragraphs: {d['empty_paragraphs']}. "
                  f"Page breaks: {d['page_breaks']}. Template instructions left: {d['instructions']['total']}.", ""]
    return "\n".join(lines)


def measure(args) -> int:
    docx, pdf, out = Path(args.docx).resolve(), Path(args.pdf).resolve(), Path(args.out).resolve()
    for name, f in (("docx", docx), ("pdf", pdf)):
        if not f.is_file():
            say("refused", f"{name}_missing")
            say("RESULT", "unexpected")
            return 1
    if out.exists() and any(out.iterdir()):
        say("refused", "out_not_empty")
        say("RESULT", "unexpected")
        return 1
    say("docx_sha256", _sha(docx))
    say("pdf_sha256", _sha(pdf))
    d = docx_measure(docx)
    top = d["margins_mm"].get("top", 25.4) / 25.4 * 72
    bottom = d["margins_mm"].get("bottom", 25.4) / 25.4 * 72
    p = pdf_measure(pdf, top_pt=top, bottom_pt=bottom)
    findings = findings_of(d, p)

    out.mkdir(parents=True, exist_ok=True)
    (out / "measure.json").write_text(json.dumps({"form": FORM, "docx": d, "pdf": p, "findings": findings,
                                                  "inputs": {"docx_sha256": _sha(docx), "pdf_sha256": _sha(pdf)}},
                                                 indent=1), encoding="utf-8")
    (out / "budget.md").write_text(_budget_md(p, d), encoding="utf-8")

    say("pdf_pages", p["pages"])
    say("markers_found", len(p["found"]))
    say("markers_missing", ",".join(k for k in ORDER if k not in p["found"]) or "none")
    say("end_found", "yes" if p["end_found"] else "no")
    say("section1_start_page", p["section1_start_page"])
    say("s13_last_page", p["last_page"])
    say("s13_whole_pages", p["s13_whole_pages"])
    say("s13_measured_pages", f"{p['s13_measured_pages']:.2f}")
    say("over_by_pages", max(0, p["s13_whole_pages"] - FORM["sections_1_to_3_pages"]))
    for r in p["rows"]:
        say(f"sub_{r['sub']}_start_page", r["start_page"])
        say(f"sub_{r['sub']}_pages", f"{r['pages']:.2f}")
    say("chars_per_page", p["chars_per_page"])
    say("times_share", p["times_share"])
    say("size_hist_pt", ";".join(f"{k}:{v}" for k, v in sorted(p["size_hist_pt"].items(), key=lambda kv: float(kv[0]))))
    say("pdf_text_left_pt", p["text_left_pt"])
    say("pdf_sizes_trusted", "yes" if pdf_sizes_trusted(d, p) else "no")
    say("below11_chars", p["below11_chars"])
    say("below11_pages", ",".join(map(str, p["below11_pages"])) or "none")
    say("footnote_size_chars", p["footnote_size_chars"])
    say("below8_chars", p["below8_chars"])
    say("page_a4", d["page"]["a4"])
    say("margins_mm", ";".join(f"{k}:{v}" for k, v in sorted(d["margins_mm"].items())))
    say("spacing_before_pt_total", d["spacing"]["before_pt_total"])
    say("spacing_after_pt_total", d["spacing"]["after_pt_total"])
    say("line_spacing", ";".join(f"{k}:{v}" for k, v in sorted(d["line_spacing"].items())))
    say("below_single_line", d["below_single_line"])
    say("empty_paragraphs", d["empty_paragraphs"])
    say("empty_longest_run", d["empty_longest_run"])
    say("page_breaks", d["page_breaks"])
    say("section_breaks", d["section_breaks"])
    say("instructions_left", d["instructions"]["total"])
    say("pictures", len(d["pictures"]))
    say("picture_cm2_total", round(sum((x["w_cm"] or 0) * (x["h_cm"] or 0) for x in d["pictures"]), 1))
    say("tables", d["tables"]["count"])
    say("table_rows", d["tables"]["rows"])
    say("table_text_sizes_pt", ";".join(f"{k}:{v}" for k, v in sorted(d["tables"]["text_sizes_pt"].items())))
    say("condensed_runs", d["condensed_runs"])
    say("footnotes_in_region", d["footnotes"]["references_in_region"])
    say("findings", ",".join(findings) or "none")
    say("RESULT", "unexpected" if findings else "expected")
    return 1 if findings else 0


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)
    m = sub.add_parser("measure")
    m.add_argument("--docx", required=True)
    m.add_argument("--pdf", required=True)
    m.add_argument("--out", required=True)
    args = parser.parse_args(argv)
    try:
        return measure(args)
    except Exception as exc:                          # the type and line only: a message could quote the draft
        tb = traceback.extract_tb(exc.__traceback__)[-1]
        say("error", f"{type(exc).__name__}@{tb.lineno}")
        say("RESULT", "unexpected")
        return 1


if __name__ == "__main__":
    sys.exit(main())
