#!/bin/bash
# Build the Stage 2 report: tables, figures, .docx and .pdf (twice, so the contents list has page numbers).
#   docs/report/build.sh [python]      from the repository root; needs matplotlib, numpy, PyYAML, Pillow, python-docx,
#   pymupdf, opencv-python-headless and LibreOffice. Output: ../report_out/Hackatoons_Stage2_Report.{docx,pdf}
set -e
PY=${1:-python3}; OUT=../report_out; N=Hackatoons_Stage2_Report; T=../organiser_docs/stage2_report_template.docx
mkdir -p $OUT; PG=$(mktemp); echo "{}" > $PG
$PY docs/report/flight_metrics.py && $PY docs/report/make_assets.py >/dev/null && $PY docs/report/report_figures.py
for pass in 1 2; do
  $PY docs/report/fill_template.py $T $OUT/$N.docx $PG
  soffice --headless --convert-to pdf --outdir $OUT $OUT/$N.docx >/dev/null 2>&1
  $PY - $OUT/$N.pdf $PG <<'P'
import json, re, sys, pymupdf
d, o = pymupdf.open(sys.argv[1]), {}
for i, p in enumerate(d, 1):
    if i < 2: continue
    for b in p.get_text("dict")["blocks"]:
        for l in b.get("lines", []):
            t = "".join(s["text"] for s in l["spans"]).strip()
            if l["spans"] and l["spans"][0]["size"] >= 12 and re.match(r"^(\d+\. |Appendix A)", t): o.setdefault(t, i)
json.dump(o, open(sys.argv[2], "w")); print("pages:", len(d), o)
P
done
grep -c "TO FILL" docs/report/STAGE2_REPORT.md || true
