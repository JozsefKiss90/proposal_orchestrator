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
