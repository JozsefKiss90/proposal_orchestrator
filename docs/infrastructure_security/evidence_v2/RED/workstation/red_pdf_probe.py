"""RED R1 probe: why do the font sizes of a Word PDF differ from the sizes in its docx?

usage: py -3.10 red_pdf_probe.py <accepted.pdf>

Prints key=value lines of numbers only: page boxes, any UserUnit, and the text sizes as PyMuPDF's text extraction
reports them next to the sizes and glyph-box heights of its text trace. No word of the PDF is printed.
"""
from __future__ import annotations

import sys
import traceback
from collections import Counter
from pathlib import Path


def _hist(c: Counter, top: int = 6) -> str:
    return ";".join(f"{k}:{v}" for k, v in c.most_common(top)) or "none"


def probe(path: Path) -> None:
    import pymupdf

    doc = pymupdf.open(path)
    page = doc[0]
    print(f"pages={doc.page_count}")
    print(f"page1_rect_pt={page.rect.width:.1f}x{page.rect.height:.1f}")
    print(f"page1_mediabox_pt={page.mediabox.width:.1f}x{page.mediabox.height:.1f}")
    print(f"page1_rotation={page.rotation}")
    unit = doc.xref_get_key(page.xref, "UserUnit")
    print(f"page1_userunit={unit[1] if unit[0] != 'null' else 'none'}")
    rects = Counter(f"{p.rect.width:.0f}x{p.rect.height:.0f}" for p in doc)
    print(f"page_rects_pt={_hist(rects)}")

    dict_sizes: Counter = Counter()
    height_ratio: dict = {}
    trace_sizes: Counter = Counter()
    trace_ratio: dict = {}
    for pg in doc:
        for b in pg.get_text("dict")["blocks"]:
            for ln in b.get("lines", []):
                for s in ln["spans"]:
                    n = len(s["text"].strip())
                    if not n:
                        continue
                    k = f"{round(s['size'] * 2) / 2:.1f}"
                    dict_sizes[k] += n
                    h = s["bbox"][3] - s["bbox"][1]
                    if s["size"] > 0:
                        height_ratio.setdefault(k, []).append(h / s["size"])
        for t in pg.get_texttrace():
            n = len(t.get("chars", ()))
            if not n:
                continue
            trace_sizes[f"{round(t['size'] * 2) / 2:.1f}"] += n
            k = f"{round(t['size'] * 2) / 2:.1f}"
            if t["size"] > 0:
                trace_ratio.setdefault(k, []).append((t["bbox"][3] - t["bbox"][1]) / t["size"])
    print(f"dict_size_hist_pt={_hist(dict_sizes)}")
    for k, _ in dict_sizes.most_common(3):
        r = sorted(height_ratio.get(k, [0.0]))
        print(f"dict_bbox_height_over_size_{k}={r[len(r) // 2]:.2f}")
    # Decisive check: baseline-to-baseline pitch and width of the lines set in the commonest size. Single-spaced
    # 11 pt Times runs about 12.6 pt apart; 8 pt about 9.2 pt. Full lines of 11 pt text across 180 mm hold
    # about 95 to 110 characters.
    top = dict_sizes.most_common(1)[0][0] if dict_sizes else None
    pitches, widths, full_chars = [], [], []
    for pg in doc:
        for b in pg.get_text("dict")["blocks"]:
            ys = []
            for ln in b.get("lines", []):
                spans = [s for s in ln["spans"] if s["text"].strip()]
                if not spans or f"{round(spans[0]['size'] * 2) / 2:.1f}" != top:
                    continue
                ys.append(spans[0]["origin"][1])
                w = ln["bbox"][2] - ln["bbox"][0]
                widths.append(w)
                if w > 0.9 * (pg.rect.width - 2 * 42.5):
                    full_chars.append(sum(len(s["text"]) for s in ln["spans"]))
            pitches += [y2 - y1 for y1, y2 in zip(ys, ys[1:]) if 4 < y2 - y1 < 30]

    def med(v: list) -> str:
        return f"{sorted(v)[len(v) // 2]:.1f}" if v else "none"

    # Where the text sits: with 15 mm margins on A4 it should run from x 42.5 to 552.8 pt and reach near y 799 pt.
    x0s, x1s, y1s = [], [], []
    for pg in doc:
        boxes = [b["bbox"] for b in pg.get_text("dict")["blocks"] if b.get("type") == 0]
        if boxes:
            x0s.append(min(b[0] for b in boxes))
            x1s.append(max(b[2] for b in boxes))
            y1s.append(max(b[3] for b in boxes))
    print(f"text_left_pt_median={med(x0s)}")
    print(f"text_right_pt_median={med(x1s)}")
    print(f"text_bottom_pt_median={med(y1s)}")
    print(f"text_right_pt_max={max(x1s):.1f}" if x1s else "text_right_pt_max=none")
    print(f"top_size_pt={top}")
    print(f"top_size_line_pitch_pt_median={med(pitches)}")
    print(f"top_size_line_width_pt_median={med(widths)}")
    print(f"top_size_full_line_chars_median={med(full_chars)}")
    print(f"top_size_full_lines={len(full_chars)}")
    print(f"trace_size_hist_pt={_hist(trace_sizes)}")
    for k, _ in trace_sizes.most_common(3):
        r = sorted(trace_ratio.get(k, [0.0]))
        print(f"trace_bbox_height_over_size_{k}={r[len(r) // 2]:.2f}")


def main(argv: list) -> int:
    if len(argv) != 1 or not Path(argv[0]).is_file():
        print("refused=give one existing PDF")
        print("RESULT=unexpected")
        return 1
    try:
        probe(Path(argv[0]))
    except Exception as e:  # numbers only, never a message that could quote the PDF
        print(f"error={type(e).__name__}@{traceback.extract_tb(e.__traceback__)[-1].lineno}")
        print("RESULT=unexpected")
        return 1
    print("RESULT=expected")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
