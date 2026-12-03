"""HH総合カタログのPDFを、デジタルカタログ用のページ画像にする。
使い方：python tools/make_catalog_images.py カタログのPDF
作るもの：site/digital/pages/p001.jpg …（拡大用・横1400px）、site/digital/thumbs/p001.jpg …（小さい画像・横300px）、
          site/digital/book.js（目次と、ページごとの文字＝ことばでさがす用）
カタログが新しくなったら、これを動かし直す。
"""
import json, re, sys
from pathlib import Path
import pymupdf

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "site" / "digital"

def main(pdf):
    d = pymupdf.open(pdf)
    (OUT / "pages").mkdir(parents=True, exist_ok=True)
    (OUT / "thumbs").mkdir(parents=True, exist_ok=True)
    texts = []
    for i, page in enumerate(d):
        n = i + 1
        w = page.rect.width
        page.get_pixmap(matrix=pymupdf.Matrix(1400 / w, 1400 / w)).save(OUT / "pages" / f"p{n:03d}.jpg", jpg_quality=72)
        page.get_pixmap(matrix=pymupdf.Matrix(300 / w, 300 / w)).save(OUT / "thumbs" / f"p{n:03d}.jpg", jpg_quality=70)
        t = re.sub(r"\n(.)\n", r"\1", page.get_text())
        texts.append(" ".join(t.split()))
    toc = []
    for lv, title, pg in d.get_toc():
        m = re.match(r"P\s?(\d+)\s*(.*)", title)
        toc.append({"t": (m.group(2) if m else title).strip(), "p": pg, "chapter": bool(re.match(r"【\d】", (m.group(2) if m else title).strip()))})
    r = d[0].rect
    book = {"title": "HH総合カタログ2026", "pages": d.page_count, "ratio": round(r.height / r.width, 4),
            "pdf": "https://manholes.co.jp/shared/pdf/HH%E7%B7%8F%E5%90%88%E3%82%AB%E3%82%BF%E3%83%AD%E3%82%AF%E3%82%99_V2026.pdf",
            "toc": toc, "text": texts}
    (OUT / "book.js").write_text("// tools/make_catalog_images.py が作るファイル。手で書きかえない。\nwindow.BOOK = "
                                 + json.dumps(book, ensure_ascii=False) + ";\n", encoding="utf-8")
    print("ページ", d.page_count, "→", OUT)

if __name__ == "__main__":
    main(sys.argv[1])
