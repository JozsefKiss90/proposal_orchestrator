# RED — step sheet

| Field | Value |
|---|---|
| Lane | Reducing the semi-final 2026 Part B, sections 1 to 3, to 30 pages (MSCA-DN 2026 resubmission) |
| Handoff | `.scratch/overhaul-2026-11/handoff-partB-reduction-2026-11-20.md` and its copy at `docs/infrastructure_security/`. Both stay local and untracked: they name private paths (D9) |
| Decisions | `docs/tier4_orchestration_state/decision_log/msca-dn-red-reduction-lane_2026-11-20.json` (D1 to D9) |
| Run log | `RUNLOG.md` |
| Who | The operator runs every step. The agent sees only the lines each step writes to this folder |
| Scope so far | R1 (measure). Later steps add their own sections |

## Names used below

The operator sets `$RedDir` and `$Draft` in the terminal before a step; `$n` is set inside each block. No file of this repository holds their
values (D9). The agent gives the filled lines in session.

| Name | What it is |
|---|---|
| `$RedDir` | The private workstation folder of this lane. Its name is given in session only, never in a file here. Outside every git work tree and every cloud-synced folder |
| `$Draft` | The semi-final draft, the `.docx` the supervisor edits. Read once, byte for byte, never opened in Word and never written (D5) |
| `$n` | The run number of a step: 1, 2, 3 and so on. Never reused. Set inside each block |

## How the steps run

- Run every block from the repository root in a PowerShell terminal. Paste each block whole: each one is a single
  `& { ... }`, so a failed check ends the whole block (the lesson of SB-F2).
- Every script prints `key=value` lines of counts, sizes, page numbers and hashes only, and ends `RESULT=expected`
  or `RESULT=unexpected`. Its output goes to an evidence file here, named `RED_<step>_<name>-<n>.txt`.
- **Never save** a path of the private folder, a partner or person name, or a passage of the draft in this folder.
- **If a step ends `RESULT=unexpected`,** stop and report it in session. A finding about the form is a result,
  not an error to work around (handoff section 4, rule 6).

## R1 — measure the draft (workstation, no model)

**Before you start.** Close Word: `red_word.ps1` starts its own Word and refuses while Word runs, so that it can
never close a window of yours. Python 3.10 with PyMuPDF (`py -3.10 -c "import pymupdf"`).

**R1a. Copy, accept the tracked changes on the copy, export Word's PDF, measure.**

```powershell
& {
  $n = 1
  if (-not $RedDir -or -not $Draft -or "$RedDir$Draft" -match '[<>]') { throw "R1 refused: set `$RedDir and `$Draft first" }
  $E = "docs\infrastructure_security\evidence_v2\RED"
  $O = Join-Path $RedDir "R1-$n"
  powershell -NoProfile -ExecutionPolicy Bypass -File "$E\workstation\red_word.ps1" -Source $Draft -Out $O | Out-File -Encoding utf8 "$E\RED_R1_word-$n.txt"
  Get-Content "$E\RED_R1_word-$n.txt"
  if ((Get-Content "$E\RED_R1_word-$n.txt" -Tail 1) -ne "RESULT=expected") { throw "R1 stopped after red_word.ps1. Nothing was measured." }
  py -3.10 "$E\workstation\red_measure.py" measure --docx "$O\accepted.docx" --pdf "$O\accepted.pdf" --out "$O\R1" | Out-File -Encoding utf8 "$E\RED_R1_measure-$n.txt"
  Get-Content "$E\RED_R1_measure-$n.txt"
}
```

| Evidence file | PASS criterion |
|---|---|
| `RED_R1_word-<n>.txt` | `source_sha256` equals `base_sha256`; `revisions_after=0`; `pdf_written=True`; `RESULT=expected`. `word_pages` is Word's own count |
| `RED_R1_measure-<n>.txt` | `markers_found=13`, `markers_missing=none`, `end_found=yes`; `pdf_pages` equals `word_pages`. Then either `findings=none` and `RESULT=expected`, or a list of findings and `RESULT=unexpected`, to report in session |

**R1 manual route, if R1a stalls.** On 2026-11-20, Word's scripted PDF export stalled on this workstation and
never finished. The cause is not known. The block shows nothing until the script ends, and a run on synthetic
files took under a minute. If R1a has not returned after five minutes, press Ctrl+C. Then close the hidden Word in
Task Manager: only the `WINWORD.EXE` that started with the run.
Then take a new `$n` and run these three parts in order.

*Part 1. Copy and accept the tracked changes, with no export.*

```powershell
& {
  $n = 2
  if (-not $RedDir -or -not $Draft -or "$RedDir$Draft" -match '[<>]') { throw "R1 refused: set `$RedDir and `$Draft first" }
  $E = "docs\infrastructure_security\evidence_v2\RED"
  $O = Join-Path $RedDir "R1-$n"
  powershell -NoProfile -ExecutionPolicy Bypass -File "$E\workstation\red_word.ps1" -Source $Draft -Out $O -NoPdf | Out-File -Encoding utf8 "$E\RED_R1_word-$n.txt"
  Get-Content "$E\RED_R1_word-$n.txt"
  if ((Get-Content "$E\RED_R1_word-$n.txt" -Tail 1) -ne "RESULT=expected") { throw "R1 stopped after red_word.ps1." }
  "Part 1 done. Now export accepted.docx to accepted.pdf by hand, in folder R1-$n"
}
```

*Part 2. Export the PDF by hand in Word.*

1. Open `accepted.docx` from `$RedDir\R1-<n>`. Do not open the draft itself.
2. Choose *File > Save As*, then the same folder, and set the type to *PDF*. Name the file `accepted.pdf`.
3. Under *Options*: *Publish what* is *Document*, not *Document showing markup*. Tick *Create bookmarks using
   Headings*. Leave *ISO 19005-1 compliant (PDF/A)* unticked.
4. Choose *Standard* for optimisation, then *Save*.
5. Close `accepted.docx`. If Word asks to save changes, choose *Don't Save*. Close Word.

*Part 3. Measure.*

```powershell
& {
  $n = 2
  if (-not $RedDir) { throw "R1 refused: set `$RedDir first" }
  $E = "docs\infrastructure_security\evidence_v2\RED"
  $O = Join-Path $RedDir "R1-$n"
  if (-not (Test-Path "$O\accepted.pdf")) { throw "R1 refused: accepted.pdf is not in R1-$n yet" }
  py -3.10 "$E\workstation\red_measure.py" measure --docx "$O\accepted.docx" --pdf "$O\accepted.pdf" --out "$O\R1" | Out-File -Encoding utf8 "$E\RED_R1_measure-$n.txt"
  Get-Content "$E\RED_R1_measure-$n.txt"
}
```

The PASS criteria are those of R1a, with two changes. `RED_R1_word-<n>.txt` shows `pdf=manual` instead of
`pdf_written=True`. In `RED_R1_measure-<n>.txt`, `docx_sha256` must equal `accepted_sha256` from the word
file: if they differ, `accepted.docx` was saved during Part 2. Set `$n` to the same new number in Part 1 and Part 3.

What the lines mean:

- `section1_start_page`, `s13_last_page`, `s13_whole_pages`, `over_by_pages`: the count that the form applies
  (form p.4: section 1 starts on page 5, sections 1 to 3 at most 30 pages).
- `sub_<x>_start_page` and `sub_<x>_pages`: where each section and sub-section starts and how long it runs, in
  pages, to two decimals. The positions come from Word's PDF; a length is exact to about a line.
- The layout lines (`margins_mm`, `line_spacing`, `spacing_*_pt_total`, `empty_paragraphs`, `page_breaks`,
  `pictures`, `picture_cm2_total`, `table_*`, `instructions_left`) are the inputs of R2.
- `findings`: each one is a contradiction of the form (p.5: A4, margins at least 15 mm, 11 pt including tables,
  footnotes 8 pt, single line spacing, standard character spacing). Being over 30 pages is not a finding.
  Two limits: line spacing set as *exactly* or *at least* is reported in `line_spacing` but not judged, and PDF
  text of about 8 pt counts as footnote size wherever it stands. The docx checks (`docx_body_text_below_11pt`,
  `docx_table_text_below_11pt`) catch small text in the body and in tables.

Private output in `$RedDir\R1-<n>`: `base.docx` (the dated copy later steps mark; its sha256 and time in
`copy.json`), `accepted.docx`, `accepted.pdf`, `R1\measure.json`, `R1\budget.md` (pages now and pages at 30 per
sub-section). Only `budget.md` is for people; it holds page numbers only.

**Known limit of the PDF reading.** PyMuPDF can read a Word PDF in shrunk coordinates (R1-2: by about 0.727). `pdf_sizes_trusted=no` then marks the PDF sizes as unreliable, the size findings come from the docx, and fractional page lengths are approximate. Page numbers stay exact, because each heading is found on its own page.
