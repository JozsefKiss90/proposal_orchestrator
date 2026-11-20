"""RED R1: measuring the semi-final Part B against the 2026 form.

``RED/workstation/red_word.ps1`` copies the draft, accepts its tracked changes in Word on the copy and exports
a PDF; ``RED/workstation/red_measure.py`` reads that copy and PDF and prints pages per sub-section, the
layout in use and every contradiction of the form. The texts here are invented; no private file is read.
"""
from __future__ import annotations

import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
RED = REPO / "docs" / "infrastructure_security" / "evidence_v2" / "RED"
TOOL = RED / "workstation" / "red_measure.py"
WORD = RED / "workstation" / "red_word.ps1"
COMPILE = REPO / "docs" / "infrastructure_security" / "evidence_v2" / "SB" / "workstation" / "sb_compile.py"
LINE = re.compile(r"[A-Za-z_.0-9]+=.*")
NS = ('xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" '
      'xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing"')
SECRET = "Zanzibar"   # an invented word that stands for private text: it must never reach stdout


def _mod(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def m():
    return _mod(TOOL, "red_measure_under_test")


# --- locating the sub-sections ------------------------------------------------------------------------------------------


HEADINGS = [("1. Excellence", ""), ("1.1 Quality and pertinence of the project's research objectives", ""),
            ("1.2 Soundness of the proposed methodology", ""), ("1.3 Quality and credibility of the training", ""),
            ("1.4 Quality of the supervision", ""), ("2. Impact", ""),
            ("2.1 Contribution to structuring doctoral training", ""),
            ("2.2 Credibility of the measures to enhance career perspectives", ""),
            ("2.3 Suitability and quality of the measures to maximise expected outcomes", ""),
            ("2.4 The magnitude and importance of the project's contribution", ""),
            ("3. Quality and efficiency of the implementation", ""),
            ("3.1 Quality and effectiveness of the work plan", ""),
            ("3.2 Quality, capacity and role of each participant", ""),
            ("4. Recruitment strategy", "")]


def _items(headings, step=2.5, start=4.1):
    out, pos = [], start
    for text, style in headings:
        out.append((pos, text, style))
        out.append((pos + 0.3, f"Body text about {SECRET}. It runs on.", ""))
        pos += step
    return out


def test_locate_finds_every_sub_section_in_order(m):
    found, end = m.locate(_items(HEADINGS))
    assert list(found) == m.ORDER
    assert found["1"] == pytest.approx(4.1) and found["3.2"] == pytest.approx(4.1 + 12 * 2.5)
    assert end == pytest.approx(4.1 + 13 * 2.5)


def test_locate_skips_table_of_contents_and_body_mentions(m):
    toc = [(1.2, "1.1 Quality and pertinence of the project's research objectives\t7", "TOC2"),
           (1.3, "2.3 Suitability and quality of the measures ....... 21", "")]
    body = _items(HEADINGS)
    body.insert(3, (4.5, "2.3 below shows how results reach users.", ""))   # a sentence, not a heading
    found, _ = m.locate(toc + body)
    assert found["1.1"] == pytest.approx(6.6)
    assert found["2.3"] == pytest.approx(4.1 + 8 * 2.5)


def test_locate_joins_a_number_line_with_its_title(m):
    items = _items(HEADINGS)
    i = next(n for n, it in enumerate(items) if it[1].startswith("1.2 "))
    pos = items[i][0]
    items[i:i + 1] = [(pos, "1.2", ""), (pos + 0.01, "Soundness of the proposed methodology", "")]
    found, _ = m.locate(items)
    assert found["1.2"] == pytest.approx(pos)


def test_locate_end_marker_alternatives(m):
    items = _items(HEADINGS[:-1]) + [(40.0, "STOP PAGE COUNT - MAX 30 PAGES (SECTIONS 1-3)", "")]
    _, end = m.locate(items)
    assert end == pytest.approx(40.0)


def test_locate_reports_missing_sub_sections(m):
    found, _ = m.locate(_items([h for h in HEADINGS if not h[0].startswith("2.2")]))
    assert "2.2" not in found and "2.3" in found


def test_spans_pages_and_budget(m):
    found = {"1": 4.1, "1.1": 4.2, "3.2": 30.5}
    rows = m.spans(found, 49.0)
    assert [r["sub"] for r in rows] == ["1", "1.1", "3.2"]
    assert rows[0]["start_page"] == 5 and rows[1]["pages"] == pytest.approx(26.3)
    assert rows[2]["pages"] == pytest.approx(18.5)
    budget = m.budget(rows, 30)
    assert sum(b["proportional"] for b in budget) == pytest.approx(30)
    assert budget[1]["cut"] == pytest.approx(26.3 - 26.3 * 30 / 44.9)


def test_last_page_of_section_3(m):
    # the end marker opens its page (a page break before section 4): the previous page is the last one
    assert m.last_page(49.06, top_frac=0.06) == 49
    assert m.last_page(49.40, top_frac=0.06) == 50


# --- the Word copy ------------------------------------------------------------------------------------------------------


STYLES = (f'<w:styles {NS}><w:docDefaults><w:rPrDefault><w:rPr><w:sz w:val="22"/></w:rPr></w:rPrDefault>'
          '<w:pPrDefault><w:pPr><w:spacing w:after="160" w:line="259" w:lineRule="auto"/></w:pPr></w:pPrDefault>'
          '</w:docDefaults>'
          '<w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:pPr><w:spacing w:after="120"/></w:pPr></w:style>'
          '<w:style w:type="paragraph" w:styleId="Heading2"><w:basedOn w:val="Normal"/>'
          '<w:pPr><w:spacing w:before="240" w:after="60"/></w:pPr><w:rPr><w:sz w:val="26"/></w:rPr></w:style>'
          '<w:style w:type="paragraph" w:styleId="Tight"><w:basedOn w:val="Normal"/>'
          '<w:pPr><w:spacing w:line="220" w:lineRule="auto"/></w:pPr></w:style>'
          '<w:style w:type="table" w:styleId="Grid"><w:pPr><w:spacing w:after="0"/></w:pPr>'
          '<w:rPr><w:sz w:val="20"/></w:rPr><w:tblPr><w:tblCellMar><w:left w:w="108" w:type="dxa"/>'
          '<w:right w:w="108" w:type="dxa"/></w:tblCellMar></w:tblPr></w:style>'
          '<w:style w:type="character" w:styleId="Small"><w:rPr><w:sz w:val="18"/></w:rPr></w:style>'
          '</w:styles>')


def _p(text="", style="", extra="", rpr=""):
    ppr = f'<w:pPr><w:pStyle w:val="{style}"/>{extra}</w:pPr>' if style or extra else ""
    if style == "" and extra:
        ppr = f"<w:pPr>{extra}</w:pPr>"
    run = f'<w:r>{"<w:rPr>" + rpr + "</w:rPr>" if rpr else ""}<w:t xml:space="preserve">{text}</w:t></w:r>' if text else ""
    return f"<w:p>{ppr}{run}</w:p>"


def _docx(path: Path, body: str, margins=(1134, 1134, 1134, 1134), styles=STYLES, footnotes=None) -> Path:
    top, right, bottom, left = margins
    doc = (f'<?xml version="1.0" encoding="UTF-8"?><w:document {NS}><w:body>{body}'
           f'<w:sectPr><w:pgSz w:w="11906" w:h="16838"/><w:pgMar w:top="{top}" w:right="{right}" '
           f'w:bottom="{bottom}" w:left="{left}" w:header="567" w:footer="567"/></w:sectPr></w:body></w:document>')
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("word/document.xml", doc)
        z.writestr("word/styles.xml", styles)
        if footnotes:
            z.writestr("word/footnotes.xml", footnotes)
    return path


PICTURE = ('<w:p><w:r><w:drawing><wp:inline><wp:extent cx="3600000" cy="1800000"/></wp:inline></w:drawing>'
           '</w:r></w:p>')
TABLE = ('<w:tbl><w:tblPr><w:tblStyle w:val="Grid"/></w:tblPr><w:tr><w:tc>' + _p("cell one") +
         '</w:tc><w:tc>' + _p("cell two", rpr='<w:sz w:val="22"/>') + '</w:tc></w:tr></w:tbl>')


def _body():
    return "".join([
        _p("Contents"), _p("1.1 Quality and pertinence of the research objectives\t7", "TOC2"),
        _p("1. Excellence", "Heading2"),
        _p("1.1 Quality and pertinence of the research objectives", "Heading2"),
        _p(f"A paragraph on {SECRET}."), _p(), _p(), _p(),
        _p("Instructions, please remove"),
        PICTURE,
        _p("1.2 Soundness of the proposed methodology", "Heading2"),
        _p("Tight lines.", "Tight"),
        _p("Condensed.", rpr='<w:spacing w:val="-10"/>'),
        _p("Small run.", rpr='<w:rStyle w:val="Small"/>'),
        _p("Break", extra='<w:pageBreakBefore/>'),
        TABLE,
        _p("4. Recruitment strategy", "Heading2"),
        _p("After the region."), _p(),
    ])


def test_styles_resolve_spacing_and_size(m):
    st = m.Styles(STYLES.encode())
    assert st.spacing("Heading2", None) == {"before": 240, "after": 60, "line": 259, "lineRule": "auto"}
    assert st.spacing("", None)["after"] == 120                      # the default paragraph style
    assert st.spacing("", "Grid")["after"] == 120                    # paragraph style wins over the table style
    assert st.spacing("Tight", None)["line"] == 220
    assert st.size("", None, None) == 22 and st.size("Heading2", None, None) == 26
    assert st.size("", None, "Grid") == 20 and st.size("", "Small", None) == 18


def test_docx_measure(m, tmp_path):
    d = m.docx_measure(_docx(tmp_path / "a.docx", _body()))
    assert d["page"]["a4"] is True and d["margins_mm"]["top"] == pytest.approx(20.0)
    assert d["region"]["found"][:3] == ["1", "1.1", "1.2"] and d["region"]["end_found"] is True
    assert d["empty_paragraphs"] == 3 and d["empty_longest_run"] == 3        # the one after section 4 is outside
    assert d["instructions"] == {"total": 1, "by_sub": {"1.1": 1}}
    assert d["pictures"] == [{"sub": "1.1", "w_cm": 10.0, "h_cm": 5.0}]
    assert d["below_single_line"] == 1 and d["condensed_runs"] == 1
    assert d["page_breaks"] == 1
    assert d["tables"]["count"] == 1 and d["tables"]["cell_margin_mm_lr"] == {"1.9/1.9": 1}
    assert d["tables"]["text_sizes_pt"] == {"10.0": 8, "11.0": 8}
    assert d["run_sizes_pt"]["9.0"] == len("Small run.")


def test_docx_measure_margins_below_the_form(m, tmp_path):
    d = m.docx_measure(_docx(tmp_path / "b.docx", _body(), margins=(794, 1134, 1134, 1134)))
    assert d["margins_mm"]["top"] == pytest.approx(14.0)
    assert "margin_top_below_15mm" in m.findings_of(d, None)


# --- the PDF ------------------------------------------------------------------------------------------------------------


def _pdf(path: Path, pages, x: float = 60):
    """pages: list of lists of (y, text, size, superscript); every line starts at *x*."""
    pymupdf = pytest.importorskip("pymupdf")
    doc = pymupdf.open()
    for lines in pages:
        page = doc.new_page(width=595.3, height=841.9)
        for y, text, size, sup in lines:
            page.insert_text((x, y), text, fontsize=size, fontname="tiro")
            if sup:
                page.insert_text((300, y), "1", fontsize=6, fontname="tiro")
    doc.save(path)
    return path


def _pages():
    blank = [(400, "Start page and list of organisations.", 11, False)]
    body = [(100, f"Ordinary text about {SECRET}.", 11, False), (200, "More text.", 11, True)]
    pages = [blank, blank, blank, blank]
    pages.append([(80, "1. Excellence", 12, False), (120, "1.1 Quality and pertinence of the research objectives", 12, False)]
                 + body)
    pages.append([(80, "1.2 Soundness of the proposed methodology", 12, False), (300, "Too small.", 10, False)] + body)
    pages.append([(90, "1.3 Quality and credibility of the training", 12, False), (770, "8 A footnote reference.", 8, False)])
    pages.append([(90, "1.4 Quality of the supervision", 12, False)])
    pages.append([(90, "2. Impact", 12, False), (120, "2.1 Contribution to structuring doctoral training", 12, False),
                  (300, "2.2 Credibility of the measures to enhance career perspectives", 12, False),
                  (500, "2.3 Suitability and quality of the measures", 12, False),
                  (700, "2.4 The magnitude and importance", 12, False)])
    pages.append([(90, "3. Quality and efficiency of the implementation", 12, False),
                  (120, "3.1 Quality and effectiveness of the work plan", 12, False),
                  (500, "3.2 Quality, capacity and role of each participant", 12, False)])
    pages.append([(80, "4. Recruitment strategy", 12, False), (200, "Outside the region.", 9, False)])
    return pages


def test_pdf_measure(m, tmp_path):
    p = m.pdf_measure(_pdf(tmp_path / "a.pdf", _pages()), top_pt=56.7, bottom_pt=56.7)
    assert p["pages"] == 11 and p["section1_start_page"] == 5 and p["last_page"] == 10
    assert p["s13_whole_pages"] == 6
    assert [r["sub"] for r in p["rows"]] == m.ORDER
    assert p["below11_pages"] == [6] and p["below11_chars"] == len("Too small.")
    assert p["footnote_size_pages"] == [7]
    assert p["below8_chars"] == 0                                  # the 6 pt superscripts are not counted
    assert p["times_share"] == pytest.approx(1.0)
    assert 0 < p["chars_per_page"] < 6000


def test_findings(m, tmp_path):
    p = m.pdf_measure(_pdf(tmp_path / "a.pdf", _pages()), top_pt=56.7, bottom_pt=56.7)
    d = m.docx_measure(_docx(tmp_path / "a.docx", _body()))
    f = m.findings_of(d, p)
    assert "pdf_text_below_11pt" in f and "docx_table_text_below_11pt" in f
    assert "line_spacing_below_single" in f and "condensed_character_spacing" in f
    assert "section1_not_on_page_5" not in f


def test_pdf_sizes_are_trusted_only_where_the_text_meets_the_docx_margin(m, tmp_path):
    # A Word PDF that PyMuPDF read in coordinates shrunk by about 0.727 (R1-2, 2026-11-20): the left text edge sat
    # at 30.9 pt against a 15 mm (42.5 pt) margin, and every size came out 0.727 times too small.
    d = m.docx_measure(_docx(tmp_path / "a.docx", _body()))           # left margin 20 mm = 56.7 pt
    good = m.pdf_measure(_pdf(tmp_path / "good.pdf", _pages()), top_pt=56.7, bottom_pt=56.7)
    assert abs(good["text_left_pt"] - 60) < 1
    assert m.pdf_sizes_trusted(d, good) is True
    assert "pdf_text_below_11pt" in m.findings_of(d, good)
    shrunk = m.pdf_measure(_pdf(tmp_path / "shrunk.pdf", _pages(), x=41.2), top_pt=56.7, bottom_pt=56.7)
    assert m.pdf_sizes_trusted(d, shrunk) is False
    f = m.findings_of(d, shrunk)
    assert "pdf_text_below_11pt" not in f and "pdf_text_below_8pt" not in f
    assert "docx_table_text_below_11pt" in f                          # the docx checks still stand


def test_findings_body_text_below_11pt_only_when_present(m, tmp_path):
    d = m.docx_measure(_docx(tmp_path / "a.docx", _body()))
    assert d["run_sizes_pt"].get("9.0")                            # the Small character style
    assert "docx_body_text_below_11pt" in m.findings_of(d, None)
    d["run_sizes_pt"] = {"11.0": 500, "13.0": 40}
    assert "docx_body_text_below_11pt" not in m.findings_of(d, None)


# --- the command --------------------------------------------------------------------------------------------------------


def _run(capsys, m, *argv):
    capsys.readouterr()
    rc = m.main(list(argv))
    text = capsys.readouterr().out
    lines = [ln for ln in text.splitlines() if ln.strip()]
    assert all(LINE.fullmatch(ln) for ln in lines), text
    assert SECRET not in text and "Excellence" not in text, "no draft text on stdout"
    return rc, dict(ln.split("=", 1) for ln in lines)


def test_main_writes_private_files_and_prints_counts(m, tmp_path, capsys):
    docx = _docx(tmp_path / "accepted.docx", _body())
    pdf = _pdf(tmp_path / "accepted.pdf", _pages())
    out = tmp_path / "R1"
    rc, kv = _run(capsys, m, "measure", "--docx", str(docx), "--pdf", str(pdf), "--out", str(out))
    assert rc == 1 and kv["RESULT"] == "unexpected"                # the invented draft breaks the form
    assert kv["section1_start_page"] == "5" and kv["s13_whole_pages"] == "6" and kv["over_by_pages"] == "0"
    assert kv["sub_1.2_start_page"] == "6"
    assert "pdf_text_below_11pt" in kv["findings"]
    data = json.loads((out / "measure.json").read_text(encoding="utf-8"))
    assert data["pdf"]["rows"][0]["sub"] == "1" and SECRET not in json.dumps(data)
    assert (out / "budget.md").read_text(encoding="utf-8").startswith("# R1 budget")


def test_main_refuses_to_overwrite(m, tmp_path, capsys):
    docx = _docx(tmp_path / "accepted.docx", _body())
    pdf = _pdf(tmp_path / "accepted.pdf", _pages())
    (tmp_path / "R1").mkdir()
    (tmp_path / "R1" / "measure.json").write_text("{}", encoding="utf-8")
    rc, kv = _run(capsys, m, "measure", "--docx", str(docx), "--pdf", str(pdf), "--out", str(tmp_path / "R1"))
    assert rc == 1 and kv["refused"] == "out_not_empty"


# --- Word, end to end (Windows with Word only) --------------------------------------------------------------------------


def _word_available() -> bool:
    if os.name != "nt" or not shutil.which("powershell"):
        return False
    probe = subprocess.run(["powershell", "-NoProfile", "-Command",
                            "try { $null = [type]::GetTypeFromProgID('Word.Application', $true); 'yes' } catch { 'no' }"],
                           capture_output=True, text=True)
    running = subprocess.run(["powershell", "-NoProfile", "-Command", "[bool](Get-Process WINWORD -ErrorAction SilentlyContinue)"],
                             capture_output=True, text=True)
    return probe.stdout.strip() == "yes" and running.stdout.strip() == "False"


needs_word = pytest.mark.skipif(not _word_available(), reason="needs Windows with Word installed and not running")


def _source_with_tracked_changes(path: Path) -> Path:
    c = _mod(COMPILE, "sb_compile_for_red")
    doc = c.Docx("colour")
    blocks = [c.para([c.run(h)], "Heading2") for h, _ in HEADINGS]
    filler = [c.para([c.run(f"Body text about {SECRET}. " * 40)]) for _ in range(2)]
    out = []
    for b in blocks:
        out.append(b)
        out.extend(filler)
    doc.add(out)
    doc.save(path)
    with zipfile.ZipFile(path) as z:
        parts = {n: z.read(n) for n in z.namelist()}
    xml = parts["word/document.xml"].decode("utf-8")
    tracked = ('<w:p><w:ins w:id="901" w:author="A" w:date="2026-11-20T00:00:00Z"><w:r><w:t>Inserted words.</w:t></w:r>'
               '</w:ins><w:del w:id="902" w:author="A" w:date="2026-11-20T00:00:00Z"><w:r><w:delText>Deletedword'
               '</w:delText></w:r></w:del></w:p>')
    xml = xml.replace("<w:body>", "<w:body>" + tracked, 1)
    parts["word/document.xml"] = xml.encode("utf-8")
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        for n, b in parts.items():
            z.writestr(n, b)
    return path


def _ps(*args: str):
    r = subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(WORD), *args],
                       capture_output=True, text=True, timeout=300)
    lines = [ln for ln in r.stdout.splitlines() if ln.strip()]
    return r.returncode, dict(ln.split("=", 1) for ln in lines if "=" in ln), r


# Scripted PDF export stalled without end on the operator's workstation on 2026-11-20 (cause not known), so the
# export test runs only when asked for: set RED_WORD_EXPORT=1. The -NoPdf route below is the manual fallback.
needs_export = pytest.mark.skipif(os.environ.get("RED_WORD_EXPORT") != "1",
                                  reason="scripted Word export runs only with RED_WORD_EXPORT=1")


@needs_word
def test_word_no_pdf_copies_and_accepts_only(tmp_path):
    src = _source_with_tracked_changes(tmp_path / "draft.docx")
    before = src.read_bytes()
    out = tmp_path / "R1-1"
    rc, kv, r = _ps("-Source", str(src), "-Out", str(out), "-NoPdf")
    assert rc == 0 and kv["RESULT"] == "expected", r.stdout + r.stderr
    assert src.read_bytes() == before
    assert kv["revisions_before"] == "2" and kv["revisions_after"] == "0" and kv["pdf"] == "manual"
    assert kv["source_sha256"] == kv["base_sha256"]
    assert (out / "base.docx").read_bytes() == before
    assert not (out / "accepted.pdf").exists()
    with zipfile.ZipFile(out / "accepted.docx") as z:
        xml = z.read("word/document.xml").decode("utf-8")
    assert "Inserted words." in xml and "<w:ins " not in xml and "Deletedword" not in xml
    assert SECRET not in r.stdout


@needs_word
@needs_export
def test_word_copy_accept_export_and_measure(m, tmp_path, capsys):
    pymupdf = pytest.importorskip("pymupdf")
    src = _source_with_tracked_changes(tmp_path / "draft.docx")
    before = src.read_bytes()
    out = tmp_path / "R1-1"
    rc, kv, r = _ps("-Source", str(src), "-Out", str(out))
    assert rc == 0 and kv["RESULT"] == "expected", r.stdout + r.stderr
    assert src.read_bytes() == before                              # the working file is never written
    assert kv["revisions_before"] == "2" and kv["revisions_after"] == "0"
    assert kv["source_sha256"] == kv["base_sha256"]
    assert (out / "base.docx").read_bytes() == before
    assert SECRET not in r.stdout
    text = "".join(pg.get_text() for pg in pymupdf.open(out / "accepted.pdf"))
    assert "Inserted words." in text and "Deletedword" not in text
    rc2, kv2 = _run(capsys, m, "measure", "--docx", str(out / "accepted.docx"), "--pdf", str(out / "accepted.pdf"),
                    "--out", str(out / "R1"))
    assert kv2["markers_found"] == str(len(m.ORDER)) and kv2["end_found"] == "yes"
    assert int(kv2["pdf_pages"]) == int(kv["word_pages"])


@needs_word
def test_word_refuses_an_existing_out_folder(tmp_path):
    src = _source_with_tracked_changes(tmp_path / "draft.docx")
    (tmp_path / "R1-1").mkdir()
    rc, kv, _ = _ps("-Source", str(src), "-Out", str(tmp_path / "R1-1"))
    assert rc == 1 and kv["refused"] == "out_exists" and kv["RESULT"] == "unexpected"
