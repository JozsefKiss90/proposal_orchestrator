# RED R1: copy the draft, accept its tracked changes in Word on the copy, export Word's own PDF.
#
# usage: powershell -NoProfile -ExecutionPolicy Bypass -File red_word.ps1 -Source <the draft .docx> -Out <new folder>
#
# The draft is read once, byte for byte, and never opened in Word (decision msca-dn-red-reduction-lane_2026-11-20,
# D5). Into -Out, which must not exist and must lie outside every git work tree, it writes:
#   base.docx       the dated copy that later steps mark; its sha256 and time go to copy.json
#   accepted.docx   a second copy with every tracked change accepted in Word (D7); comments are kept
#   accepted.pdf    the PDF Word exports from accepted.docx: the document's content, no markup, heading bookmarks
#   copy.json       copied_at_utc, sha256 and bytes of base.docx
# Word must not be running: the script starts its own Word and quits it at the end.
#
# Prints key=value lines of counts and hashes only, never a path or a word of the draft. The last line is
# RESULT=expected or RESULT=unexpected; the exit code is 0 or 1. It stops at its first failed command.
#
# -NoPdf stops after accepted.docx is saved and closed: the operator then exports accepted.pdf by hand in Word
# (STEPS.md, R1 manual route). Scripted export stalled without end on this workstation on 2026-11-20, cause not known.
param(
    [Parameter(Mandatory = $true)][string]$Source,
    [Parameter(Mandatory = $true)][string]$Out,
    [switch]$NoPdf
)
$ErrorActionPreference = "Stop"

function Say([string]$k, $v) { Write-Output "$k=$v" }
function Refuse([string]$why) { Say "refused" $why; Say "RESULT" "unexpected"; exit 1 }
function Sha([string]$p) { (Get-FileHash -Algorithm SHA256 -LiteralPath $p).Hash.ToLowerInvariant() }
# tracked changes in every story: main text, footnotes, endnotes, text boxes, headers and footers
function AllRevisions($d) {
    $n = 0
    foreach ($story in $d.StoryRanges) {
        $r = $story
        while ($r -ne $null) { $n += $r.Revisions.Count; $r = $r.NextStoryRange }
    }
    $n
}

if (-not (Test-Path -LiteralPath $Source -PathType Leaf)) { Refuse "source_missing" }
if ([IO.Path]::GetExtension($Source) -ne ".docx") { Refuse "source_not_docx" }
if (Test-Path -LiteralPath $Out) { Refuse "out_exists" }
$probe = Split-Path -Parent ([IO.Path]::GetFullPath($Out))
while ($probe -and -not (Test-Path -LiteralPath $probe)) { $probe = Split-Path -Parent $probe }
if (-not $probe) { Refuse "out_parent_missing" }
if (Get-Command git -ErrorAction SilentlyContinue) {
    # PowerShell 5.1 turns a native command's stderr into an error under Stop; "not a git repository" is the
    # answer we hope for, so this one call runs under Continue
    $ErrorActionPreference = "Continue"
    $inside = & git -C $probe rev-parse --is-inside-work-tree 2>$null
    $ErrorActionPreference = "Stop"
    if ($inside -eq "true") { Refuse "out_inside_git_work_tree" }
}
if (Get-Process WINWORD -ErrorAction SilentlyContinue) { Refuse "word_is_running" }

$word = $null
$doc = $null
try {
    $h1 = Sha $Source
    New-Item -ItemType Directory -Path $Out | Out-Null
    $base = Join-Path $Out "base.docx"
    $acc = Join-Path $Out "accepted.docx"
    $pdf = Join-Path $Out "accepted.pdf"
    Copy-Item -LiteralPath $Source -Destination $base
    $h2 = Sha $base
    $h3 = Sha $Source
    Say "source_sha256" $h1
    Say "base_sha256" $h2
    if ($h1 -ne $h2 -or $h1 -ne $h3) { Say "finding" "source_changed_during_copy"; Say "RESULT" "unexpected"; exit 1 }
    $bytes = (Get-Item -LiteralPath $base).Length
    Say "base_bytes" $bytes
    $record = [ordered]@{ copied_at_utc = (Get-Date).ToUniversalTime().ToString("yyyy-MM-ddTHH:mm:ssZ"); sha256 = $h2; bytes = $bytes }
    ConvertTo-Json -InputObject $record | Out-File -Encoding utf8 (Join-Path $Out "copy.json")
    Copy-Item -LiteralPath $base -Destination $acc
    Unblock-File -LiteralPath $acc

    $word = New-Object -ComObject Word.Application
    $word.Visible = $false
    $word.DisplayAlerts = 0                   # wdAlertsNone
    $word.AutomationSecurity = 3              # msoAutomationSecurityForceDisable: no macro runs
    $doc = $word.Documents.Open($acc, $false, $false, $false)
    $doc.TrackRevisions = $false
    Say "revisions_before" (AllRevisions $doc)
    Say "comments" $doc.Comments.Count
    $doc.AcceptAllRevisions()
    Say "revisions_after" (AllRevisions $doc)
    $doc.Save()
    $doc.Repaginate()
    Say "word_pages" $doc.ComputeStatistics(2)          # wdStatisticPages
    if ($NoPdf) {
        $doc.Close(0)
        $doc = $null
        Say "pdf" "manual"
        Say "accepted_sha256" (Sha $acc)
        if ((Sha $Source) -ne $h1) { Say "note" "source_changed_after_copy" }
        Say "RESULT" "expected"
        $code = 0
    }
    else {
        # wdExportFormatPDF, no open, print quality, whole document, content without markup, properties, IRM,
        # heading bookmarks. The PDF goes straight into -Out, so that no private file lands outside it.
        $doc.ExportAsFixedFormat($pdf, 17, $false, 0, 0, 1, 1, 0, $true, $true, 1)
        $doc.Close(0)
        $doc = $null
        Say "pdf_written" ([bool](Test-Path -LiteralPath $pdf))
        Say "accepted_sha256" (Sha $acc)
        Say "pdf_sha256" (Sha $pdf)
        if ((Sha $Source) -ne $h1) { Say "note" "source_changed_after_copy" }
        if (Test-Path -LiteralPath $pdf) { Say "RESULT" "expected"; $code = 0 } else { Say "RESULT" "unexpected"; $code = 1 }
    }
}
catch {
    Say "error" ("{0}@{1}" -f $_.Exception.GetType().Name, $_.InvocationInfo.ScriptLineNumber)
    Say "RESULT" "unexpected"
    $code = 1
}
finally {
    if ($doc -ne $null) { try { $doc.Close(0) } catch {} }
    if ($word -ne $null) {
        try { $word.Quit() } catch {}
        [void][Runtime.InteropServices.Marshal]::ReleaseComObject($word)
    }
}
exit $code
