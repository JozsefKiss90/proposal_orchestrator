# Handoff: reducing the semi-final 2026 Part B to the page limit

Written 2026-11-20 by the session that ran the Stage B drafting lane (SB). For a new session. It holds no
partner name, no person, no number and no passage from the private folders, and the new lane keeps it so.

Read this, then check it against the repository before you build anything. Where this file and the
repository differ, the repository governs (CLAUDE.md section 9.3).

## 1. The task, in the operator's words (2026-11-20)

- A semi-final Part B exists, written and edited by humans: `Tpl_Application Form_Part B_HE_MSCA DN_draft_v0.docx`.
  It is about 15 pages over. Sections 1 to 3 must fit 30 pages.
- Start a workflow that helps reduce it. Suggestions may concern formatting and content.
- The supervisor is editing the draft now and owns the final 30-page version. The consortium is reviewing it
  too; their feedback comes in about two days (around 2026-11-22) and may have to go in.
- So nothing is removed directly. The output marks the draft: highlight what should be shortened or removed,
  say what should be replaced by what, say which sections need editing or removal.
- No rewriting. No new narrative. Nothing is developed further. The only new words allowed are a shorter
  alternative for a passage that is marked.
- The ESR of the previous proposal must be taken into account.
- Every editing decision carries a comment in the document.
- Formatting changes (spacing, fonts, diagrams) are applied, and the size reduction each one gives is stated.
- Work in `C:\Private\sb` and in `docs/infrastructure_security/evidence_v2/SB` stops. A new folder is made.
  Steps and code of SB may be reused.
- The fundamental mistake of SB must not happen again: departed partners written as if they took part, and
  the rules and consortium of the old proposal applied to the new one. The 2026 proposal has new rules and a
  new consortium.

## 2. Where things are

| What | Where | Note |
|---|---|---|
| The draft to reduce | `C:\Private\v14\R\private\msca_dn_2026\` (one .docx, about 0.8 MB) | Changes while you work: the supervisor edits it. Never write to it. |
| 2026 inputs | same folder: two partner sheets (.xlsx), clinical datasets, `DC_WP\` (2 files), `Deliverables\` (5 files) | As in SB. |
| New partner material | `...\msca_dn_2026\OneDrive_2026-11-19\` and its inner folder of the same name (about 20 .docx) | Supervision and partner details, one file per organisation. Several are 1.7 to 3.9 MB (pictures inside). Holds personal data. One file is duplicated at both levels. |
| 2025 originals | `C:\Private\v14\R\private\msca_dn_original\` (ESR .pdf, Part B .pdf, a fidelity register .json) | Historical. See section 4 for what may be used. |
| ESR points, public record | `docs/tier4_orchestration_state/msca_dn/esr/msca-dn-2025-original-esr.json` | Already in the repository: id, kind, criterion, text of each point. The ESR PDF itself never travels. |
| Form rules | `docs/tier2a_instrument_schemas/application_forms/msca/Tpl_Application Form (Part B) (HE MSCA DN).pdf`, V6.0 | `SB/master_template.json`, key `form`, holds the values the SB session read from it: B1 34 pages, sections 1 to 3 at most 30, minimum font 11 pt including tables, footnotes 8 pt and counted. Read the form again for margins, line spacing and anything not listed there; do not take them from memory (CLAUDE.md 10.6). |
| Call binding | decision `msca-dn-stage-b-profile-applicability_2026-11-17` | Call HORIZON-MSCA-2026-DN-01, deadline 2026-11-24, standard DN, profile `harness/profiles/msca_dn_2026_default.json`. |
| Departed partners | `C:\Private\sb\departed.txt` (workstation), `/root/sb/lane/departed.txt` (host) | Private. Copy the workstation file into the new private folder; do not retype names into the repository. |
| SB step sheet and run log | `docs/infrastructure_security/evidence_v2/SB/STEPS.md`, `RUNLOG.md` | Closed. Read-only from now on. |

The operator's hook blocks an agent from `C:\Private`. Every private file is read or written by a script the
operator runs. Scripts print counts, sizes, hashes and page numbers only.

## 3. State at handoff

- Branch `harness_overhaul`, HEAD `78154bd2`. About 127 files changed or new, nothing committed since B04. The
  operator commits; an agent session here cannot (git lock files).
- Tests of the SB lane: 131 passed on Linux, Python 3.10, PyMuPDF 1.28.2, on 2026-11-17
  (`tests/test_stageb_*.py`).
- **AWS is blocked, as far as the repository shows.** On 2026-11-17 `ec2:StartInstances` was refused by the
  AWS-managed policy for a project near its spend limit (statement `DenyCompute`; the same policy set denies
  Bedrock inference). The remedy is the operator's: AWS Settings, Billing, spend limit. No start has been
  recorded since (`SB_T4_start4` does not exist). Ask the operator before planning any step on the host.
- The host was last stopped on 2026-11-15 (`SB_T4_stop3`). It still holds the SB inputs, drafts and lane under
  `/root/sb`. A stopped host and its endpoints cost about 1.50 USD a day. Teardown has not been decided.
- Only `eu.anthropic.claude-opus-4-6-v1` answered on this account on 2026-11-15. Newer models were refused.
- SB-F (correcting departed partners in the compiled SB draft) stopped after SB-F1. The request was made; no
  model call was made; nothing was applied. The human semi-final draft supersedes the SB draft, so SB-F is
  not to be finished. Its tools are still useful (section 6).
- V15 is signed (`msca-dn-v15-milestone-acceptance_2026-11-17`). V16, the pre-evaluation of the final 2026
  Part B, waits for the operator to hand that text over.

## 4. What went wrong in SB, and the rules that follow

Finding (decision `msca-dn-stage-b-departed-partners_2026-11-17`): the drafting packs gave the model the 2025
text of each sub-section and never said which partners had left or what the 2026 consortium is. The model
kept what it was shown. A search row had counted the mentions and the agent passed the count on instead of
stopping.

Binding rules for the new lane:

1. **The only text that is reduced is the 2026 draft.** The 2025 Part B, the 2025 page map, the V14
   configuration and the fidelity register are not inputs. No pack, no prompt and no check reads them.
2. **The ESR is the one thing of 2025 that enters, and only as evidence of what evaluators praised or
   criticised.** An ESR point about something that is no longer in the 2026 consortium or plan is no reason
   to keep text.
3. **A consortium register comes first.** Before any model call, a private file lists the organisations of
   the 2026 consortium (beneficiaries and associated partners, from the 2026 partner sheets) and the departed
   ones. A human confirms it. Every pack carries it.
4. **A deterministic gate, not a count.** Any shorter alternative the workflow proposes is scanned: it may
   not name a departed partner, and it may not hold an organisation, a number or an identifier that is not
   in the passage it replaces. A hit refuses that suggestion. A departed partner still named in the draft
   itself is reported to the operator at once as a finding, and is a first candidate for a cut.
5. **Rules come from the 2026 form and call**, read from Tier 2A and Tier 2B, with the profile named above.
6. **Stop on a finding.** If a check shows the draft or a suggestion contradicts the register or the form,
   the step fails and says so. It is not carried along as a number for later.

## 5. What the operator must decide before the first step

Ask these at the start, briefly. Record the answers in the decision log.

1. **Override.** CLAUDE.md 8.4 and 13.4 block Phase 8 work before the budget gate. The SB override (O2 of
   `msca-dn-stage-b-drafting-lane_2026-11-14`) was for that lane only. Does the operator give a named
   override for this lane (AI-assisted reduction suggestions on a human draft, outside the DAG)?
2. **Processing authority.** The SB authority (I5 of `msca-dn-stage-b-inbound-and-authority_2026-11-15`)
   named the 2026 input files and the 2025 text, for drafting. The semi-final draft and the new partner
   files, which hold personal data, are new material and a new purpose. Does the operator authorise their
   processing by the model on the private endpoint, and did the partners agree?
3. **AWS.** Is the spend limit lifted? If not, is the content step done without a model (section 7, R5b)?
4. **Scope.** Sections 1 to 3 (30 pages) only, or also the rest of B1 and B2?
5. **The base copy and the way back.** Which copy of the draft is marked, and how do the marks reach the
   supervisor while the supervisor keeps editing (a marked copy beside the working file, or comments merged
   into it by a human)?
6. **Marks.** Proposed legend: one highlight colour each for remove, shorten, replace with the shorter text
   given in the comment, and move to a table or figure. Confirm or change.

## 6. What to reuse from SB

Code is in `docs/infrastructure_security/evidence_v2/SB/`. Copy what you reuse into the new folder; do not
edit SB.

| SB step or file | Use in the new lane | How |
|---|---|---|
| `STEPS.md` "How the steps run", filled PowerShell blocks, `key=value` output, `RESULT=expected` last line | As is | The operator works by these. Give blocks with real values, no placeholders. A block must stop at its first failed command (SB-F2 did not, once). |
| SB-T4 start and stop (`host-lifecycle.ps1`) | As is, if AWS is unblocked | Next prefixes: `start4`, `stop4`. |
| SB-G1 `workstation/sb_stage.py` (Word and Excel to text forms) | As is | Run it on the draft and the new partner files. It drops comments and tracked deletions and counts them: the supervisor's tracked changes need a decision (below). |
| SB-I0 to SB-I5 inbound (`sb_pack.py`, `host/sb_inbound.sh`) | As is | New archive, new evidence names. Send text forms only: the large partner files hold pictures and `sb_pack.py` has a size cap. PDFs never travel. |
| SB-R1 `host/sb_ready.sh` | As is | Inputs equal their manifests, one test call. |
| `deploy/aws/scripts/host-run.ps1` | As is | A script above about 33 KB has not been tried through Run Command. Keep host scripts small; `sb_build_departed.py` shows how a command carries its own Python file. |
| SB-T2 fetch (`workstation/sb_fetch.ps1`, `host/sb_outbound_serve.sh`) | As is | The host's outbound folder still holds the SB files; use a new sub-folder or have the operator clear it. |
| `workstation/sb_departed.py`: `Document`, `Paragraph`, `Run`, `replace_span`, the units with `text_sha256`, the proof that only chosen paragraphs differ | Adapt: this is the core of the new marker | It reads a Word-saved file paragraph by paragraph with table context, edits runs without touching anything else, refuses a unit whose text changed, and proves the rest is byte-equal. The new tool sets highlights and comments instead of replacing words. |
| `sb_departed.py find` | As is, as the gate of rule 4 | Run it on the draft at the start and on every proposed alternative. |
| `host/lane/sb_departed_fix.py` and `host/sb_departed_fix.sh` | Adapt: the shape of the content step | Request of units in, one call per batch, JSON answers keyed by unit id, replay of answered batches, checks, counts only. |
| `host/lane/sb_draft.py`: `call_model`, `documents`, `resolve`, `role_text`, `inputs_unchanged`, the `NUMBER` and `IDENT` checks, `HEADING_HINT` and `heading_lines` | Reuse the functions | The heading rule finds sub-sections 1.1 to 3.2 in a text form. The checks give "no number or identifier that is not in the source". |
| `esr_points.json` in the lane install, built by `sb_build_lane.py` | As is | ESR points with ids, already on the host. |
| `workstation/sb_compile.py`: `Docx`, `md_blocks` | Reuse for the ledger document | A small Word writer, standard library only. |
| Decision records, `RUNLOG.md` rows, tests with invented names | Same pattern | No private content in the repository. |

Do not reuse: `master_template.json` rows and `sb_template.py` (they map the 2025 text), the packs of
`sb_draft.py` (`build_pack`, `current_text`, `from_config`: they feed the 2025 sub-section text),
`sb_compile.py` as a compiler (its base is the 2025 PDF), `sb_bundle.py`, and every file under `C:\Private\sb`
except `departed.txt`.

## 7. Proposed workflow

New folders: `docs/infrastructure_security/evidence_v2/RED/` (made, with a README) and, on the workstation,
`C:\Private\red` (the operator makes it). One step sheet, one run log, one step at a time, as in SB.

- **R0. Decisions** of section 5, recorded.
- **R1. Measure** (workstation, no model). A copy of the draft; pages per sub-section as Word lays it out;
  characters and lines per paragraph, table and figure; fonts, sizes, spacing, margins and picture sizes in
  use, set against the form's rules. Output: a budget table of pages now and pages allowed per sub-section.
  Page counts must come from Word itself, since only Word's layout is the one that counts: check whether
  Word can be driven on the workstation (COM `ComputeStatistics`, or a PDF export counted with PyMuPDF). This
  is new work; SB has no page counting.
- **R2. Formatting** (workstation, no model). On a copy, apply each formatting change the form allows, one at
  a time, and measure pages after each: paragraph spacing, line spacing, table font down to the minimum and
  cell margins, heading spacing, empty paragraphs, picture and diagram scaling, leftover template
  instructions. Output: a formatted copy and a table "change, pages saved". No text changes.
- **R3. Consortium register and gate** (rule 3 and 4). Private register, human-confirmed. `find` on the
  draft for departed partners.
- **R4. Units and cheap findings** (workstation, no model). Units of the draft with ids and hashes.
  Deterministic candidates: sentences repeated across sub-sections, text that repeats a table, long lists,
  template instructions left in.
- **R5a. Content suggestions by the model** (private host). One pack per sub-section: the text of that
  sub-section of the 2026 draft, the ESR points for its criterion (weaknesses the text answers, strengths to
  protect), the form's wording for the sub-section, its page budget from R1 and R2, the register. The model
  answers per unit: keep, remove, shorten, or replace with a given shorter text; a reason; the ESR ids that
  bear on it; the saving in characters. It adds nothing. Checks: the alternative is shorter; rule 4; a unit
  that answers an ESR weakness is not marked remove without saying so.
- **R5b. Without AWS.** R1, R2 and R4 need no model and already give the formatting gain and the mechanical
  candidates. Judging content then stays with the humans, with the ESR points laid beside each sub-section.
  Say this plainly to the operator; do not move private text to another model or service.
- **R6. Mark the copy** (workstation). Highlights by the legend and one Word comment per decision: what to
  do, why, which ESR point, how much it saves, and the shorter text where one is proposed. No word of the
  draft changes; the tool proves that the text is equal. Word comments are new work: `word/comments.xml`,
  its relationship and content type, and comment range marks in the paragraph. Test on a Word-saved file,
  and have the operator open the result in Word before it goes anywhere. Beside it, a ledger: decision,
  sub-section, saving, running total against the 30 pages.
- **R7. Follow the draft.** When the supervisor's edits or the consortium's feedback arrive, run R1, R4 and
  R6 on the new file. A decision is carried over where the unit's text hash is unchanged and looked at again
  where it changed.

Open design points: how the supervisor's tracked changes and comments in the draft are read (accept-all
view, or as written); whether marks are added as comments only, so a human can merge them into the working
file; who is the comment author shown in Word.

## 8. Risks

- Four days to the deadline, two to the consortium's feedback. R1 and R2 give the fastest gain; do them first.
- The draft moves under the tool. Never mark the working file; always a dated copy with its sha256 recorded.
- A cut can remove the very text that answers an ESR weakness. The ESR ids in every comment are the guard.
- Page effects are estimates until Word re-lays the document. State savings as measured (R2) or estimated (R5).
- A marked copy with highlights and comments must never be the file that is submitted.
- SB estimates of effort were too low twice. Give no hour figures; show what is tested and what is not.

## 9. Left open from SB

- The uncommitted work tree. The host, its stored private files and its daily cost; teardown.
- The onward channel to the supervisor was never recorded (gap G7 of the export-route record).
- The SB package and the compiled SB draft under `C:\Private\sb` still name departed partners. They are
  superseded and must not be compiled or passed on.
