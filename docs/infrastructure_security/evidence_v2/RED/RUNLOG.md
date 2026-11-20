# RED — run log

| Field | Value |
|---|---|
| Lane | Reducing the semi-final 2026 Part B, sections 1 to 3, to 30 pages |
| Decisions | `msca-dn-red-reduction-lane_2026-11-20` (D1 to D9), in `docs/tier4_orchestration_state/decision_log/` |
| Kept by | agent (Claude), from the operator's decisions in session. The agent sees no draft text |
| Step sheet | `STEPS.md`: R1 |
| Scripts | `workstation/red_word.ps1`, `workstation/red_measure.py` (R1); tests `tests/test_red_measure.py` |

## Settling

| When | Who | What |
|---|---|---|
| 2026-11-20 | operator | R0: the six questions of handoff section 5 and two design points answered in session (D1 to D8). Sections 1 to 3 only; marked copy beside the working file; legend red, yellow, green, turquoise; tracked changes read accepted; author "RED lane"; AWS spend limit raised, R5a with the model |
| 2026-11-20 | operator | D9: no repository file names the private path; scripts take it from a variable the operator sets. The operator's hook stays as it is |
| 2026-11-20 | agent | R1 built: `red_word.ps1` (copy, accept tracked changes on the copy in Word, export Word's PDF) and `red_measure.py` (pages per sub-section from Word's PDF, layout and form checks from the accepted copy). Form rules re-read from the Tier 2A form, V6.0, pages 4 and 5. No model call, no private file read |
| 2026-11-20 | agent | R1 Word test on synthetic files: copy, accept-all, save and page count work; Word's scripted PDF export stalled without end, then repeatedly, even in a minimal script that had passed six times earlier. Cause not known; no dialog was showing. Two script bugs fixed on the way: git's stderr under PowerShell 5.1, and `Quit(0)` that failed silently and left Word running |
| 2026-11-20 | operator | Chose both routes: R1a as written, and a manual route (`red_word.ps1 -NoPdf`, then *Save As PDF* by hand, then `red_measure.py`) in `STEPS.md` for when R1a stalls. The scripted-export test runs only with `RED_WORD_EXPORT=1`; rerun it after a Windows restart |
| 2026-11-20 | agent | Code review, two axes. Fixed: tracked changes now accepted in every part of the document, footnotes included (D7); new finding `docx_body_text_below_11pt`; the scripted PDF goes straight into the private run folder, no longer through the temp folder (L5); no private path printed to the console. Two limits written into `STEPS.md` |
| 2026-11-20 | operator | `RED/README.md` and the handoff copy under `docs/infrastructure_security/` name private paths, so they stay local and untracked (D9). L5 and `STEPS.md` now say the private folder is named in session only |

## R1 — measure

| When | Who | Run | Result |
|---|---|---|---|
| 2026-11-20 | operator | R1a, `RED_R1_word-1.txt` | Copy equal to the draft (sha256 `519b325d…`, 841,883 bytes); 0 tracked changes; 12 comments; Word counts 72 pages. Scripted PDF export stalled; the operator stopped the run and its Word. No PDF, nothing measured |
| 2026-11-20 | operator | Manual route, `RED_R1_word-2.txt`, `RED_R1_measure-2.txt` | `-NoPdf` run, then *Save As PDF* by hand. `docx_sha256` equals `accepted_sha256`: the copy was not saved during the export. 13 of 13 markers, end found. Findings included `pdf_text_below_8pt` |
| 2026-11-20 | agent | `RED_R1_probe-2.txt`, `RED_R1_pitch-2.txt`, `RED_R1_extent-2.txt` | Probe of the PDF, numbers only: true A4, no UserUnit, yet every size, the line pitch (9.3 pt) and the left text edge (30.9 pt against a 42.5 pt margin) come out about 0.727 times too small. The operator saw 11 pt body text in Word and the same size in the PDF. Cause: PyMuPDF reads this Word PDF in shrunk coordinates. `pdf_text_below_8pt` withdrawn |
| 2026-11-20 | agent | `red_measure.py` | New check `pdf_sizes_trusted`: the PDF size findings count only where the PDF's left text edge meets the docx margin within about 2 mm. Size checks otherwise come from the docx |
| 2026-11-20 | operator | `RED_R1_remeasure-2.txt` | Sections 1 to 3 run from page 13 to page 57: **45 pages, 15 over the limit of 30**. Longest: 3.1 (14.3 pages), 1.1 (12.4), 1.4 (4.7), 1.3 (3.7). `pdf_sizes_trusted=no`. Findings: `docx_table_text_below_11pt` (table text at 9, 8.5 and 10 pt; form p.5 sets 11 pt, tables included) and `section1_not_on_page_5` (form p.4). `RESULT=unexpected`: the lane stops for the operator (handoff section 4, rule 6) |
| 2026-11-20 | operator | D10 | Finding `docx_table_text_below_11pt` accepted as R2 work: raising all table text to 11 pt is an R2 cost, measured in Word on a copy. Still open: what the 12 pages before section 1 hold (`section1_not_on_page_5`), and Word's own page numbers for the section 1 and section 4 headings |
