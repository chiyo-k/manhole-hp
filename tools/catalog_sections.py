"""HH総合カタログの目次の項目ごとに、型式・製品名・参考重量・説明の文を取り出す。
使い方：python tools/catalog_sections.py カタログのPDF → data/catalog_sections.json
"""
import json, re, sys
from pathlib import Path
import pymupdf

ROOT = Path(__file__).resolve().parent.parent
CODE = re.compile(r"(?<![A-Za-z0-9])([A-Z]{2,}[A-Z0-9]*\d[A-Z0-9]*(?:-[A-Z0-9/]+)+)")

def clean(t):
    t = re.sub(r"\n(.)\n", r"\1", t)  # 縦書き（1文字ずつ）をつなぐ
    return t

def main(pdf):
    d = pymupdf.open(pdf)
    toc = d.get_toc()
    secs = []
    for k, (lv, title, pg) in enumerate(toc):
        end = toc[k + 1][2] - 1 if k + 1 < len(toc) else d.page_count
        if end < pg: end = pg
        m = re.match(r"P\s?(\d+)\s*(.*)", title)
        secs.append({"title": (m.group(2) if m else title).strip(), "cat_page": int(m.group(1)) if m else None,
                     "pdf_from": pg, "pdf_to": end})
    for s in secs:
        text = "\n".join(clean(d[p - 1].get_text()) for p in range(s["pdf_from"], s["pdf_to"] + 1))
        pairs = []
        for m in re.finditer(r"\[\s*型\s*式\s*\]\s*([^\n]+)\n\s*\[\s*参考重量\s*\]\s*\n?([^\n]*)", text):
            c, w = m.group(1).strip(), m.group(2).strip()
            if CODE.fullmatch(c.split(",")[0].strip()):
                pairs.append({"code": c, "kg": w if re.search(r"kg", w) else ""})
        codes = []
        for c in CODE.findall(text):
            if c not in codes: codes.append(c)
        flat = " ".join(text.split())
        sents = [x.strip() + "。" for x in re.split(r"。", flat) if 20 <= len(x.strip()) <= 160 and re.search(r"[ぁ-ん]", x)]
        s.update({"pairs": pairs, "codes": codes, "sentences": sents[:6]})
    out = ROOT / "data" / "catalog_sections.json"
    out.write_text(json.dumps(secs, ensure_ascii=False, indent=1), encoding="utf-8")
    print("項目", len(secs), "→", out)

if __name__ == "__main__":
    main(sys.argv[1])
