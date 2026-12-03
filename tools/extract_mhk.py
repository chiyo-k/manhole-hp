"""HH総合カタログ2026 から MHK型・MHH型ハンドホールの部材を取り出し、
概算単価を入れる Excel のひな形と、ためし版で使うデータ（trial/data.js）を作る。

使い方：
  python tools/extract_mhk.py カタログのPDFの場所

カタログ（57.6MB）は https://manholes.co.jp/catalog/ からだれでも取れる。
大きいので git には入れない（.gitignore で catalog/ を除いている）。
"""
import json
import re
import sys
from pathlib import Path

import pymupdf
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.worksheet.datavalidation import DataValidation

ROOT = Path(__file__).resolve().parent.parent

# カタログの目次のうち、取り出す章（MHK型 450〜1500、600(M)・900(M)、MHH型 900）
SECTION_RE = re.compile(r"P0(4[6-9]|5\d|6[0-7])")

# カタログ P112「弊社保有コアビット一覧」の穴の大きさ（コアビット径 mm）と、合う管材の例
CORE_BITS = [
    (20, ""), (30, ""), (40, "FEPφ30"), (45, ""), (50, ""), (55, "FEPφ40"), (60, ""),
    (65, "FEPφ50"), (70, ""), (75, ""), (80, ""), (85, "FEPφ65"), (90, ""), (100, ""),
    (105, "FEPφ80"), (110, ""), (115, ""), (120, ""), (125, "PE104"), (130, "FEPφ100"),
    (135, ""), (140, ""), (150, ""), (160, ""), (170, "FEPφ125"), (180, ""), (200, "FEPφ150"),
    (210, ""), (230, ""), (260, "FEPφ200"), (300, ""),
]

# 本体の上に積むもの（穴加工図ソフト anakakou/app/upper.js と同じ名前・高さ・重さ）
UPPER = [
    ("MHF600R-H100F-G", "縁塊600×100R/本体 [落下防止鋼付]", 75, "縁塊・調整"),
    ("", "角型調整ブロック 600 H50M [落下防止鋼付]", 34, "縁塊・調整"),
    ("", "角型調整ブロック 600 H50", 34, "縁塊・調整"),
    ("", "角型調整ブロック 600 H100", 68, "縁塊・調整"),
    ("", "調整リング 600 H50", 37, "縁塊・調整"),
    ("", "調整リング 600 H100", 74, "縁塊・調整"),
    ("", "調整リング 600 H150", 111, "縁塊・調整"),
    ("", "調整リング 600 H200", 148, "縁塊・調整"),
    ("", "縁塊450×100S(角型)", 50, "縁塊・調整"),
]


def part_info(code):
    """型式から、部材の種類（上部・中間・下部・底板）と高さを読む。"""
    m = re.match(r"(MHK|MHH)(\d+)S-([UWL])(\d+)([BFT])(?:-(\w+))?$", code)
    if m:
        series, size, kind, h, pos, suffix = m.groups()
        if kind == "U" and pos == "B":
            role = "下部"
        elif kind == "U" and pos == "F":
            role = "上部"
        else:
            role = "中間"
        name = f"{series}{size}□×{h} {role}"
        if suffix == "M":
            name += "（M）"
        if suffix == "S":
            name += "（直壁）"
        return {"series": series, "size": int(size), "role": role, "h": int(h), "name": name}
    m = re.match(r"MDK(\d+)S-S(\d+)B$", code)
    if m:
        size, t = m.groups()
        return {"series": "MHK", "size": int(size), "role": "底板", "h": 0,
                "name": f"{size}□用ベース T{t}（底板・分離型用）"}
    return None


def extract(pdf_path):
    doc = pymupdf.open(pdf_path)
    toc = doc.get_toc()

    def section(page):
        s = ""
        for _lv, title, pg in toc:
            if pg <= page:
                s = title
        return s

    parts = {}
    for i in range(doc.page_count):
        sec = section(i + 1)
        if not SECTION_RE.match(sec):
            continue
        text = doc[i].get_text()
        found = []
        for m in re.finditer(r"\[\s*型\s*式\s*\]\s*([^\n]+)\n\s*\[\s*参考重量\s*\]\s*\n?([^\n]*)", text):
            if part_info(m.group(1).strip()):  # 縁塊など、本体の部材でないものは数えない
                found.append((m.group(1).strip(), m.group(2).strip()))
        # MHK1500 のページは、重さが図の下にまとめて書いてある（型式と同じ順番）
        weights = [w for _c, w in found]
        if found and not any(re.match(r"[\d,]+ ?kg", w) for w in weights):
            ws = [w for w in re.findall(r"([\d,]+) ?kg", text) if w.replace(",", "").isdigit()]
            ws = [w for w in ws if 300 <= int(w.replace(",", "")) <= 2000]
            if len(ws) >= len(found):
                found = [(c, ws[k] + " kg") for k, (c, _w) in enumerate(found)]
        for code, w in found:
            info = part_info(code)
            if not info or code in parts:
                continue
            mw = re.match(r"([\d,]+) ?kg", w)
            kg = int(mw.group(1).replace(",", "")) if mw else None
            title = re.sub(r"^P\d+\s*", "", sec)
            parts[code] = {"code": code, **info, "kg": kg, "section": title, "page": i + 1}

    order = {"上部": 0, "中間": 1, "下部": 2, "底板": 3}
    return sorted(parts.values(), key=lambda p: (p["series"], p["size"], order[p["role"]], p["h"], p["code"]))


def make_excel(parts, out):
    wb = Workbook()
    thin = Side(style="thin", color="999999")
    border = Border(left=thin, right=thin, top=thin, bottom=thin)
    head_fill = PatternFill("solid", fgColor="DDEBF7")
    input_fill = PatternFill("solid", fgColor="FFF2CC")
    bold = Font(bold=True)

    ws = wb.active
    ws.title = "説明"
    lines = [
        "概算単価の入力表（ひな形・第1版）",
        "",
        "・黄色の欄に、税抜きの概算単価（円）を入れてください。数字だけで大丈夫です（カンマ・円は不要）。",
        "・わからない製品は空欄のままで大丈夫です。空欄の製品は、ホームページで「お問い合わせください」と出します。",
        "・単価の入れかえは、1年に1回を予定しています。",
        "・今回のせたのは、カタログ（HH総合カタログ2026）の MHK型・MHH型ハンドホールと、縁塊・調整、穴加工です。",
        "  ほかの製品は、あとから少しずつ足します。",
        "・型式・製品名・重さはカタログから自動で取り出したものです。まちがいに気づいたら「メモ」の欄に書いてください。",
        "・この表はお客様には見せません（ホームページには概算単価だけがのります）。",
    ]
    for r, t in enumerate(lines, 1):
        ws.cell(r, 1, t).font = Font(bold=(r == 1), size=14 if r == 1 else 11)
    ws.column_dimensions["A"].width = 110

    def sheet(title, headers, widths, rows, price_col):
        s = wb.create_sheet(title)
        for c, (h, w) in enumerate(zip(headers, widths), 1):
            cell = s.cell(1, c, h)
            cell.font = bold
            cell.fill = head_fill
            cell.border = border
            cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
            s.column_dimensions[cell.column_letter].width = w
        for r, row in enumerate(rows, 2):
            for c, v in enumerate(row, 1):
                cell = s.cell(r, c, v)
                cell.border = border
            pc = s.cell(r, price_col)
            pc.fill = input_fill
            pc.number_format = "#,##0"
        s.freeze_panes = "A2"
        dv = DataValidation(type="whole", operator="greaterThanOrEqual", formula1="0",
                            error="0以上の数字（円）を入れてください", showErrorMessage=True)
        s.add_data_validation(dv)
        col = s.cell(1, price_col).column_letter
        dv.add(f"{col}2:{col}{len(rows) + 1}")
        s.row_dimensions[1].height = 30
        return s

    rows = [[p["section"], p["code"], p["name"], p["kg"], p["page"], None, ""] for p in parts]
    rows += [[sec, code, name, kg, "", None, ""] for code, name, kg, sec in UPPER]
    sheet("製品の概算単価",
          ["区分", "型式", "製品名", "参考重量\n(kg)", "カタログの\nページ", "概算単価\n(円・税抜)", "メモ"],
          [24, 24, 40, 10, 10, 14, 30], rows, 6)

    rows = [[f"φ{d}", ref, None, ""] for d, ref in CORE_BITS]
    sheet("穴加工の概算単価",
          ["穴の大きさ\n(コアビット径)", "合う管材の例", "1個あたりの\n概算単価(円・税抜)", "メモ"],
          [16, 16, 20, 40], rows, 3)

    out.parent.mkdir(parents=True, exist_ok=True)
    wb.save(out)


def make_trial_data(parts, out):
    """ためし版用のデータ。値段は仮（重さ × 120円、穴は 大きさ × 25円 + 1,000円）。本物の値段ではない。"""
    products = []
    for p in parts:
        products.append({**p, "price": round((p["kg"] or 100) * 120, -2)})
    upper = [{"code": c, "name": n, "kg": kg, "price": round(kg * 150, -2)} for c, n, kg, _s in UPPER]
    holes = [{"d": d, "ref": ref, "price": d * 25 + 1000} for d, ref in CORE_BITS]
    data = {"note": "ためし版の仮の値段です。本物の値段ではありません。", "products": products,
            "upper": upper, "holes": holes}
    out.write_text("// tools/extract_mhk.py が作るファイル。手で書きかえない。\n"
                   "// 値段はすべて仮（ためし版）。\n"
                   "window.CATALOG = " + json.dumps(data, ensure_ascii=False, indent=1) + ";\n",
                   encoding="utf-8")


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)
    parts = extract(sys.argv[1])
    print(f"部材 {len(parts)} 種類")
    for p in parts:
        print(" ", p["code"], p["name"], p["kg"], "kg", "p.", p["page"])
    (ROOT / "data").mkdir(exist_ok=True)
    (ROOT / "data" / "catalog_mhk.json").write_text(
        json.dumps(parts, ensure_ascii=False, indent=1), encoding="utf-8")
    make_excel(parts, ROOT / "data" / "概算単価_入力表_ひな形.xlsx")
    make_trial_data(parts, ROOT / "trial" / "data.js")
    print("作ったもの：data/catalog_mhk.json、data/概算単価_入力表_ひな形.xlsx、trial/data.js")


if __name__ == "__main__":
    main()
