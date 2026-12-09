#!/usr/bin/env python3
"""Generator Diagram Microsoft Visio (.vsdx) & Pratinjau SVG End-to-End untuk Audit UAS AI KarirAI.

Menghasilkan:
1. docs/Analisa-dan-Audit-E2E-KarirAI.vsdx (OpenXML Visio 2013-2024+, 4 halaman lengkap):
   - Halaman 1: 01_Swimlane_Alur_E2E (Cross-Functional Flowchart 5 Swimlane End-to-End)
   - Halaman 2: 02_DFD_Konteks_dan_Level_1 (DFD Level 0 Konteks & DFD Level 1 Pipeline AI)
   - Halaman 3: 03_ERD_dan_Skema_Firestore (ERD Konseptual, Koleksi Firestore & RecommenderIndex)
   - Halaman 4: 04_Audit_Algoritma_dan_Ablasi (Peta Audit E2E, White-Box AI, Cold-Start & Ablasi)
2. docs/visio-preview/*.svg (4 diagram vektor resolusi tinggi siap tampil di GitHub/Browser).

Pemakaian:
    python scripts/generate_visio.py
"""

from __future__ import annotations

import math
from pathlib import Path
from xml.sax.saxutils import escape
import zipfile
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parent.parent
OUT_VSDX = ROOT / "docs" / "Analisa-dan-Audit-E2E-KarirAI.vsdx"
PREVIEW_DIR = ROOT / "docs" / "visio-preview"

NS_MAIN = "http://schemas.microsoft.com/office/visio/2012/main"
NS_REL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"

PAGE_W = 16.0
PAGE_H = 10.0
PX = 100.0


class DiagramPage:
    def __init__(self, page_id: int, name: str, slug: str, title: str, subtitle: str):
        self.page_id = page_id
        self.name = name
        self.slug = slug
        self.title = title
        self.subtitle = subtitle
        self._next_id = 1
        self.boxes: list[dict] = []
        self.lines: list[dict] = []

    def add_box(
        self,
        x: float,
        y: float,
        w: float,
        h: float,
        title: str,
        lines: list[str] | None = None,
        fill: str = "#111827",
        stroke: str = "#6366F1",
        title_color: str = "#F8FAFC",
        body_color: str = "#CBD5E1",
        header_tag: str | None = None,
        tag_color: str = "#A5B4FC",
        dashed: bool = False,
        align: str = "left",
    ) -> int:
        sid = self._next_id
        self._next_id += 1
        self.boxes.append(
            {
                "id": sid,
                "x": x,
                "y": y,
                "w": w,
                "h": h,
                "title": title,
                "lines": lines or [],
                "fill": fill,
                "stroke": stroke,
                "title_color": title_color,
                "body_color": body_color,
                "header_tag": header_tag,
                "tag_color": tag_color,
                "dashed": dashed,
                "align": align,
            }
        )
        return sid

    def add_arrow(
        self,
        x1: float,
        y1: float,
        x2: float,
        y2: float,
        label: str = "",
        color: str = "#818CF8",
        from_id: int | None = None,
        to_id: int | None = None,
        dashed: bool = False,
    ) -> int:
        sid = self._next_id
        self._next_id += 1
        self.lines.append(
            {
                "id": sid,
                "x1": x1,
                "y1": y1,
                "x2": x2,
                "y2": y2,
                "label": label,
                "color": color,
                "from_id": from_id,
                "to_id": to_id,
                "dashed": dashed,
            }
        )
        return sid

    def to_visio_page_xml(self) -> str:
        shapes_xml = []
        connects_xml = []

        header_id = self._next_id + 500
        shapes_xml.append(
            _visio_rect_shape(
                sid=header_id,
                x=0.35,
                y_top=0.25,
                w=PAGE_W - 0.70,
                h=0.82,
                text=f"{self.title}\n{self.subtitle}",
                fill="#0F172A",
                stroke="#4F46E5",
                text_color="#F8FAFC",
                font_pt=13,
                bold=True,
                dashed=False,
            )
        )

        for b in self.boxes:
            parts = []
            if b["header_tag"]:
                parts.append(f"[{b['header_tag']}]")
            if b["title"]:
                parts.append(b["title"])
            parts.extend(b["lines"])
            full_text = "\n".join(parts)
            shapes_xml.append(
                _visio_rect_shape(
                    sid=b["id"],
                    x=b["x"],
                    y_top=b["y"],
                    w=b["w"],
                    h=b["h"],
                    text=full_text,
                    fill=b["fill"],
                    stroke=b["stroke"],
                    text_color=b["title_color"],
                    font_pt=9,
                    bold=False,
                    dashed=b["dashed"],
                )
            )

        for ln in self.lines:
            shapes_xml.append(
                _visio_line_shape(
                    sid=ln["id"],
                    x1=ln["x1"],
                    y1_top=ln["y1"],
                    x2=ln["x2"],
                    y2_top=ln["y2"],
                    label=ln["label"],
                    stroke=ln["color"],
                    dashed=ln["dashed"],
                )
            )
            if ln["from_id"] is not None:
                connects_xml.append(
                    f'<Connect FromSheet="{ln["id"]}" FromCell="BeginX" FromPart="9" ToSheet="{ln["from_id"]}" ToCell="PinX" ToPart="3"/>'
                )
            if ln["to_id"] is not None:
                connects_xml.append(
                    f'<Connect FromSheet="{ln["id"]}" FromCell="EndX" FromPart="12" ToSheet="{ln["to_id"]}" ToCell="PinX" ToPart="3"/>'
                )

        connects_block = f"<Connects>{''.join(connects_xml)}</Connects>" if connects_xml else ""
        return (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            f'<PageContents xmlns="{NS_MAIN}" xmlns:r="{NS_REL}" xml:space="preserve">'
            f"<Shapes>{''.join(shapes_xml)}</Shapes>"
            f"{connects_block}"
            "</PageContents>"
        )

    def to_svg(self) -> str:
        vw = int(PAGE_W * PX)
        vh = int(PAGE_H * PX)
        out = [
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {vw} {vh}" width="{vw}" height="{vh}">',
            "<defs>",
            '<linearGradient id="bg-grad" x1="0" y1="0" x2="1" y2="1">',
            '<stop offset="0%" stop-color="#070913"/>',
            '<stop offset="100%" stop-color="#0D1326"/>',
            "</linearGradient>",
            '<marker id="arrow-indigo" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="6.5" markerHeight="6.5" orient="auto-start-reverse">',
            '<path d="M 0 1 L 10 5 L 0 9 z" fill="#818CF8"/>',
            "</marker>",
            '<marker id="arrow-gold" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="6.5" markerHeight="6.5" orient="auto-start-reverse">',
            '<path d="M 0 1 L 10 5 L 0 9 z" fill="#F6C97A"/>',
            "</marker>",
            '<marker id="arrow-emerald" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="6.5" markerHeight="6.5" orient="auto-start-reverse">',
            '<path d="M 0 1 L 10 5 L 0 9 z" fill="#34D399"/>',
            "</marker>",
            "</defs>",
            f'<rect width="{vw}" height="{vh}" fill="url(#bg-grad)"/>',
            f'<rect x="35" y="24" width="{vw - 70}" height="78" rx="14" fill="#10172B" stroke="#4F46E5" stroke-width="1.6"/>',
            f'<text x="58" y="57" fill="#F8FAFC" font-family="Segoe UI, Plus Jakarta Sans, Arial, sans-serif" font-size="20.5" font-weight="700">{escape(self.title)}</text>',
            f'<text x="58" y="83" fill="#A6B4CF" font-family="Consolas, IBM Plex Mono, monospace" font-size="12.5">{escape(self.subtitle)}</text>',
            f'<text x="{vw - 58}" y="58" text-anchor="end" fill="#F6C97A" font-family="Consolas, monospace" font-size="13" font-weight="700">KARIRAI · AUDIT E2E VISIO</text>',
            f'<text x="{vw - 58}" y="82" text-anchor="end" fill="#818CF8" font-family="Consolas, monospace" font-size="12">Halaman {self.page_id + 1} / 4 · {escape(self.name)}</text>',
        ]

        for b in self.boxes:
            bx = b["x"] * PX
            by = b["y"] * PX
            bw = b["w"] * PX
            bh = b["h"] * PX
            dash = ' stroke-dasharray="6 4"' if b["dashed"] else ""
            cid = f'clip-b{b["id"]}'
            out.append(
                f'<clipPath id="{cid}"><rect x="{bx + 4:.1f}" y="{by + 4:.1f}" width="{max(bw - 8, 10):.1f}" height="{max(bh - 8, 10):.1f}" rx="10"/></clipPath>'
            )
            out.append(
                f'<rect x="{bx:.1f}" y="{by:.1f}" width="{bw:.1f}" height="{bh:.1f}" rx="12" '
                f'fill="{b["fill"]}" stroke="{b["stroke"]}" stroke-width="1.6"{dash}/>'
            )
            out.append(f'<g clip-path="url(#{cid})">')
            cur_y = by + 22
            tx = bx + (bw / 2 if b["align"] == "center" else 14)
            anchor = "middle" if b["align"] == "center" else "start"
            if b["header_tag"]:
                out.append(
                    f'<text x="{tx:.1f}" y="{cur_y:.1f}" text-anchor="{anchor}" fill="{b["tag_color"]}" '
                    f'font-family="Consolas, IBM Plex Mono, monospace" font-size="10.2" font-weight="700">{escape(b["header_tag"])}</text>'
                )
                cur_y += 18.5
            if b["title"]:
                out.append(
                    f'<text x="{tx:.1f}" y="{cur_y:.1f}" text-anchor="{anchor}" fill="{b["title_color"]}" '
                    f'font-family="Segoe UI, Plus Jakarta Sans, Arial, sans-serif" font-size="13" font-weight="700">{escape(b["title"])}</text>'
                )
                cur_y += 18.5
            for line in b["lines"]:
                out.append(
                    f'<text x="{tx:.1f}" y="{cur_y:.1f}" text-anchor="{anchor}" fill="{b["body_color"]}" '
                    f'font-family="Segoe UI, Arial, sans-serif" font-size="11.2">{escape(line)}</text>'
                )
                cur_y += 16.0
            out.append("</g>")

        for ln in self.lines:
            x1, y1 = ln["x1"] * PX, ln["y1"] * PX
            x2, y2 = ln["x2"] * PX, ln["y2"] * PX
            marker = "arrow-indigo"
            if ln["color"].upper() == "#F6C97A":
                marker = "arrow-gold"
            elif ln["color"].upper() == "#34D399":
                marker = "arrow-emerald"
            dash = ' stroke-dasharray="5 4"' if ln["dashed"] else ""
            out.append(
                f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" '
                f'stroke="{ln["color"]}" stroke-width="2"{dash} marker-end="url(#{marker})"/>'
            )
            if ln["label"]:
                mx = (x1 + x2) / 2
                my = (y1 + y2) / 2 - 6
                lw = max(len(ln["label"]) * 6.7 + 14, 48)
                out.append(
                    f'<rect x="{mx - lw / 2:.1f}" y="{my - 12:.1f}" width="{lw:.1f}" height="17" rx="5" fill="#0B1021" stroke="{ln["color"]}" stroke-width="0.9"/>'
                )
                out.append(
                    f'<text x="{mx:.1f}" y="{my:.1f}" text-anchor="middle" fill="#E2E8F0" '
                    f'font-family="Consolas, monospace" font-size="10.2">{escape(ln["label"])}</text>'
                )

        out.append("</svg>")
        return "\n".join(out)


def _visio_rect_shape(
    sid: int,
    x: float,
    y_top: float,
    w: float,
    h: float,
    text: str,
    fill: str,
    stroke: str,
    text_color: str,
    font_pt: int = 9,
    bold: bool = False,
    dashed: bool = False,
) -> str:
    pin_x = x + w / 2.0
    pin_y = PAGE_H - (y_top + h / 2.0)
    loc_x = w / 2.0
    loc_y = h / 2.0
    line_pattern = "2" if dashed else "1"
    style_val = "1" if bold else "0"
    size_in_pt = f"{font_pt / 72.0:.5f}"
    return (
        f'<Shape ID="{sid}" Type="Shape" LineStyle="0" FillStyle="0" TextStyle="0">'
        f'<Cell N="PinX" V="{pin_x:.4f}"/>'
        f'<Cell N="PinY" V="{pin_y:.4f}"/>'
        f'<Cell N="Width" V="{w:.4f}"/>'
        f'<Cell N="Height" V="{h:.4f}"/>'
        f'<Cell N="LocPinX" V="{loc_x:.4f}"/>'
        f'<Cell N="LocPinY" V="{loc_y:.4f}"/>'
        f'<Cell N="FillForegnd" V="{fill}"/>'
        f'<Cell N="FillPattern" V="1"/>'
        f'<Cell N="LineColor" V="{stroke}"/>'
        f'<Cell N="LineWeight" V="0.018"/>'
        f'<Cell N="LinePattern" V="{line_pattern}"/>'
        f'<Cell N="Rounding" V="0.10"/>'
        f'<Cell N="VerticalAlign" V="1"/>'
        '<Section N="Character"><Row IX="0">'
        f'<Cell N="Color" V="{text_color}"/>'
        f'<Cell N="Size" V="{size_in_pt}"/>'
        f'<Cell N="Style" V="{style_val}"/>'
        "</Row></Section>"
        '<Section N="Paragraph"><Row IX="0"><Cell N="HorzAlign" V="1"/></Row></Section>'
        '<Section N="Geometry" IX="0">'
        '<Cell N="NoFill" V="0"/><Cell N="NoLine" V="0"/>'
        '<Row T="MoveTo" IX="1"><Cell N="X" V="0"/><Cell N="Y" V="0"/></Row>'
        f'<Row T="LineTo" IX="2"><Cell N="X" V="{w:.4f}"/><Cell N="Y" V="0"/></Row>'
        f'<Row T="LineTo" IX="3"><Cell N="X" V="{w:.4f}"/><Cell N="Y" V="{h:.4f}"/></Row>'
        f'<Row T="LineTo" IX="4"><Cell N="X" V="0"/><Cell N="Y" V="{h:.4f}"/></Row>'
        '<Row T="LineTo" IX="5"><Cell N="X" V="0"/><Cell N="Y" V="0"/></Row>'
        "</Section>"
        f"<Text>{escape(text)}</Text>"
        "</Shape>"
    )


def _visio_line_shape(
    sid: int,
    x1: float,
    y1_top: float,
    x2: float,
    y2_top: float,
    label: str,
    stroke: str,
    dashed: bool = False,
) -> str:
    bx, by = x1, PAGE_H - y1_top
    ex, ey = x2, PAGE_H - y2_top
    dx, dy = ex - bx, ey - by
    length = max(math.hypot(dx, dy), 0.05)
    angle = math.atan2(dy, dx)
    pin_x = (bx + ex) / 2.0
    pin_y = (by + ey) / 2.0
    line_pattern = "2" if dashed else "1"
    text_tag = f"<Text>{escape(label)}</Text>" if label else ""
    return (
        f'<Shape ID="{sid}" Type="Shape" LineStyle="0" FillStyle="0" TextStyle="0">'
        '<Cell N="ObjType" V="2"/>'
        f'<Cell N="PinX" V="{pin_x:.4f}"/>'
        f'<Cell N="PinY" V="{pin_y:.4f}"/>'
        f'<Cell N="Width" V="{length:.4f}"/>'
        '<Cell N="Height" V="0"/>'
        f'<Cell N="LocPinX" V="{length / 2.0:.4f}"/>'
        '<Cell N="LocPinY" V="0"/>'
        f'<Cell N="Angle" V="{angle:.6f}"/>'
        f'<Cell N="BeginX" V="{bx:.4f}"/>'
        f'<Cell N="BeginY" V="{by:.4f}"/>'
        f'<Cell N="EndX" V="{ex:.4f}"/>'
        f'<Cell N="EndY" V="{ey:.4f}"/>'
        f'<Cell N="LineColor" V="{stroke}"/>'
        f'<Cell N="LineWeight" V="0.020"/>'
        f'<Cell N="LinePattern" V="{line_pattern}"/>'
        '<Cell N="EndArrow" V="4"/>'
        '<Section N="Character"><Row IX="0">'
        '<Cell N="Color" V="#E2E8F0"/><Cell N="Size" V="0.11111"/>'
        "</Row></Section>"
        '<Section N="Geometry" IX="0">'
        '<Cell N="NoFill" V="1"/><Cell N="NoLine" V="0"/>'
        '<Row T="MoveTo" IX="1"><Cell N="X" V="0"/><Cell N="Y" V="0"/></Row>'
        f'<Row T="LineTo" IX="2"><Cell N="X" V="{length:.4f}"/><Cell N="Y" V="0"/></Row>'
        "</Section>"
        f"{text_tag}"
        "</Shape>"
    )


def build_page_1_swimlane() -> DiagramPage:
    p = DiagramPage(
        0,
        "01_Swimlane_Alur_E2E",
        "01_swimlane_alur_e2e",
        "Diagram 1 · Cross-Functional Swimlane End-to-End (Alur KarirAI Hybrid Recommender)",
        "Alur pencari kerja, UI Master-Detail (:3000), REST API Axum, Pipeline HMC-CF Rust (~0,50 ms), & Dual-Engine Firebase",
    )

    lanes = [
        ("LANE 1 · PENGGUNA", "Pencari Kerja / Dosen", ["12 Persona (Dina, Bima,", "Citra, Arif, Raka, dst.)"], 1.22, 1.54, "#0D1528", "#3B82F6"),
        ("LANE 2 · WEB CLIENT", "Portal Master-Detail", ["static/index.html & app.js", "3 View + Inspector Rumus"], 2.88, 1.54, "#0F172A", "#6366F1"),
        ("LANE 3 · RUST SERVER", "Axum API + Index", ["src/api.rs & index.rs", "Zero-Clone Arc Snapshot"], 4.54, 1.54, "#111827", "#818CF8"),
        ("LANE 4 · ENGINE AI", "Pipeline HMC-CF", ["TF-IDF + Pearson + MCRS", "+ Hard Constraint Gate"], 6.20, 1.54, "#131B2E", "#F6C97A"),
        ("LANE 5 · BASIS DATA", "Dual-Engine Storage", ["Firestore (:8088) + Auth", "+ Mirror Lokal Atomik"], 7.86, 1.78, "#0E1A2B", "#34D399"),
    ]
    for tag, ttl, sub_lines, y, h, fill, stroke in lanes:
        p.add_box(0.35, y, 2.55, h, ttl, sub_lines, fill=fill, stroke=stroke, header_tag=tag, tag_color=stroke)
        p.add_box(2.98, y, 12.67, h, "", [], fill="#090D1C", stroke="#1E293B", dashed=True)

    # Kolom 1: Pilih Persona & Preferensi
    b1 = p.add_box(3.15, 1.32, 2.30, 1.32, "1. Pilih Persona & Bobot", ["Pilih Dina/Bima atau geser", "4 slider aspek & syarat"], "#162038", "#3B82F6", header_tag="INPUT USER")
    b2 = p.add_box(3.15, 2.98, 2.30, 1.32, "2. Request Rekomendasi", ["POST /api/recommend", "Kirim bobot & hard filter"], "#17213A", "#6366F1", header_tag="FETCH JSON")
    b3 = p.add_box(3.15, 4.64, 2.30, 1.32, "3. Baca Snapshot O(1)", ["store.snapshot() + index()", "Tanpa re-tokenisasi teks"], "#1A2440", "#818CF8", header_tag="AXUM HANDLER")
    b4 = p.add_box(3.15, 7.98, 2.30, 1.52, "4. Seed & Sync Awal", ["60 Loker + 12 User + 336", "Interaksi siap di memori"], "#10262B", "#34D399", header_tag="BOOT SEED", tag_color="#34D399")

    # Kolom 2: Komputasi 3 Skor Paralel
    b5 = p.add_box(5.75, 6.30, 2.35, 1.32, "5. Hitung CB, CF & MCRS", ["S_CB (TF-IDF) + S_CF (Pearson)", "+ S_MC (4 Aspek Berbobot)"], "#231F17", "#F6C97A", header_tag="MULTI-SCORING", tag_color="#F6C97A")
    b6 = p.add_box(8.38, 6.30, 2.35, 1.32, "6. Hybrid & Hard Filter", ["Redistribusi Cold-Start &", "Eliminasi pelanggar syarat"], "#231F17", "#F6C97A", header_tag="HMC-CF GATE", tag_color="#F6C97A")

    # Kolom 3: Respon White-Box & Audit
    b7 = p.add_box(8.38, 4.64, 2.35, 1.32, "7. Kemas White-Box Proof", ["Top-K Lolos + 5 Contoh Gugur", "Catat recommendation_logs"], "#1A2440", "#818CF8", header_tag="JSON PROOF")
    b8 = p.add_box(8.38, 2.98, 2.35, 1.32, "8. Render Master-Detail", ["Kartu loker, tab Hitungan AI,", "& laci lowongan gugur"], "#17213A", "#6366F1", header_tag="UI EXPLAINABLE")
    b9 = p.add_box(8.38, 1.32, 2.35, 1.32, "9. Inspeksi & Klik Lamar", ["Audit vektor TF-IDF/Pearson", "Klik Lamar (★5) / Simpan"], "#162038", "#3B82F6", header_tag="AKSI PELAMAR")

    # Kolom 4: Umpan Balik Interaksi & Evaluasi
    b10 = p.add_box(11.05, 4.64, 2.20, 1.32, "10. Mutasi & Re-Index", ["POST /api/interactions", "Rebuild index ~1,9 ms"], "#1A2440", "#818CF8", header_tag="ATOMIC STATE")
    b11 = p.add_box(11.05, 7.98, 4.38, 1.52, "11. Persistensi Dual-Engine", ["PATCH Firestore (:8088) konkuren", "+ Tulis atomik .tmp -> mirror JSON"], "#10262B", "#34D399", header_tag="SYNC FIRESTORE + MIRROR", tag_color="#34D399")
    b12 = p.add_box(13.42, 2.98, 2.02, 1.32, "12. Evaluasi Ablasi", ["GET /api/evaluate", "P@3 76,4% · NDCG 95%"], "#17213A", "#34D399", header_tag="AUDIT ILMIAH", tag_color="#34D399")

    p.add_arrow(4.30, 2.64, 4.30, 2.98, "geser/cari", "#818CF8", b1, b2)
    p.add_arrow(4.30, 4.30, 4.30, 4.64, "JSON", "#818CF8", b2, b3)
    p.add_arrow(4.30, 7.98, 4.30, 5.96, "Arc<State>", "#34D399", b4, b3)
    p.add_arrow(5.45, 5.30, 6.92, 6.30, "60 loker", "#F6C97A", b3, b5)
    p.add_arrow(8.10, 6.96, 8.38, 6.96, "skor", "#F6C97A", b5, b6)
    p.add_arrow(9.55, 6.30, 9.55, 5.96, "terfilter", "#F6C97A", b6, b7)
    p.add_arrow(9.55, 4.64, 9.55, 4.30, "~0,50 ms", "#34D399", b7, b8)
    p.add_arrow(9.55, 2.98, 9.55, 2.64, "tampil", "#818CF8", b8, b9)
    p.add_arrow(10.73, 1.98, 12.15, 4.64, "Lamar ★5", "#F6C97A", b9, b10)
    p.add_arrow(12.15, 5.96, 12.15, 7.98, "upsert", "#34D399", b10, b11)
    p.add_arrow(13.25, 5.30, 14.43, 4.30, "metrik", "#34D399", b10, b12)
    return p


def build_page_2_dfd() -> DiagramPage:
    p = DiagramPage(
        1,
        "02_DFD_Konteks_dan_Level_1",
        "02_dfd_konteks_dan_level_1",
        "Diagram 2 · Data Flow Diagram (DFD Level 0 Konteks & DFD Level 1 Pipeline Hybrid AI)",
        " Dekomposisi aliran data dari dataset LinkedIn/ATS hingga rekomendasi terjelaskan (White-Box) & metrik evaluasi ablasi",
    )

    # Panel Kiri: DFD Level 0 (Konteks)
    p.add_box(0.35, 1.24, 4.75, 8.36, "A. DFD LEVEL 0 (DIAGRAM KONTEKS)", [], "#0A1020", "#4F46E5", header_tag="KONTEKS SISTEM")
    e_user = p.add_box(0.62, 2.05, 4.20, 1.25, "Entitas: Pencari Kerja (12 Persona)", ["Input: Skill, bobot 4 aspek, syarat wajib, lamaran", "Output: Top-K loker, bukti rumus AI, alasan gugur"], "#162038", "#3B82F6", header_tag="EXTERNAL ENTITY 1")
    proc_0 = p.add_box(0.62, 4.35, 4.20, 1.95, "0.0 Sistem Rekomendasi KarirAI", ["Mesin Hybrid Multi-Criteria & Hard Constraint", "Rust Axum (:3000) + RecommenderIndex Sub-ms", "Dual-Engine: Firestore (:8088) & Mirror Lokal"], "#1E1B4B", "#F6C97A", header_tag="PROSES UTAMA 0.0", tag_color="#F6C97A")
    e_dosen = p.add_box(0.62, 7.35, 4.20, 1.85, "Entitas: Dosen Penguji / Auditor AI", ["Input: Parameter simulasi Slide 09-17 & uji ablasi", "Output: Precision@3 (76,39%), NDCG@5 (95,01%),", "log koleksi Cloud Firestore UI (:4040)"], "#10262B", "#34D399", header_tag="EXTERNAL ENTITY 2", tag_color="#34D399")

    p.add_arrow(2.20, 3.30, 2.20, 4.35, "preferensi", "#818CF8", e_user, proc_0)
    p.add_arrow(3.25, 4.35, 3.25, 3.30, "Top-K + bukti", "#34D399", proc_0, e_user)
    p.add_arrow(2.20, 7.35, 2.20, 6.30, "uji slide/eval", "#F6C97A", e_dosen, proc_0)
    p.add_arrow(3.25, 6.30, 3.25, 7.35, "hasil ablasi", "#34D399", proc_0, e_dosen)

    # Panel Kanan: DFD Level 1
    p.add_box(5.32, 1.24, 10.33, 8.36, "B. DFD LEVEL 1 (5 PROSES INTI & 3 DATA STORE)", [], "#0A1020", "#6366F1", header_tag="DEKOMPOSISI LEVEL 1")

    p1 = p.add_box(5.55, 2.00, 2.85, 1.55, "1.0 Indeksasi TF-IDF & CF", ["Bangun kamus Smoothed IDF,", "vektor L2 60 loker, & cache", "kemiripan Pearson simetris"], "#17213A", "#818CF8", header_tag="PROSES 1.0 (src/ai/index.rs)")
    p2 = p.add_box(9.00, 2.00, 2.90, 1.55, "2.0 Scoring CB, CF & MCRS", ["Hitung S_CB (TF-IDF+Rocchio),", "S_CF (Top-5 Pearson), dan", "S_MC (Utilitas 4 Kriteria)"], "#17213A", "#818CF8", header_tag="PROSES 2.0 (cb/cf/mcrs)")
    p3 = p.add_box(12.55, 2.00, 2.90, 1.55, "3.0 Hybrid & Hard Filter", ["Redistribusi bobot Cold-Start", "& saring 5 aturan mutlak", "(Gaji, Exp, Mode, C1, C2)"], "#231F17", "#F6C97A", header_tag="PROSES 3.0 (hybrid+constraints)", tag_color="#F6C97A")

    d1 = p.add_box(5.55, 4.45, 2.85, 1.30, "D1: Koleksi jobs (60 Loker)", ["Dataset LinkedIn & Multi-ATS", "4 skor aspek C1..C4 & gaji"], "#10262B", "#34D399", header_tag="DATA STORE D1", tag_color="#34D399")
    d2 = p.add_box(8.85, 4.45, 2.95, 1.30, "D2: Koleksi users (12 Profil)", ["Skill, kategori, bobot w1..w4,", "syarat wajib & akun Auth"], "#10262B", "#34D399", header_tag="DATA STORE D2", tag_color="#34D399")
    d3 = p.add_box(12.10, 4.45, 2.80, 1.30, "D3: interactions (336 Item)", ["252 train + 84 test hold-out", "+ interaksi live lamaran user"], "#10262B", "#34D399", header_tag="DATA STORE D3", tag_color="#34D399")

    p4 = p.add_box(5.55, 6.70, 4.65, 2.45, "4.0 Mutasi Interaksi & Sync Dual-Engine", ["Catat aksi viewed / bookmarked / applied", "Bangun ulang RecommenderIndex secara atomik", "Sinkronisasi konkuren Semaphore(24) ke Cloud", "Firestore (:8088) + file mirror lokal (.tmp -> json)"], "#162038", "#3B82F6", header_tag="PROSES 4.0 (src/firebase.rs)")
    p5 = p.add_box(10.65, 6.70, 4.80, 2.45, "5.0 Evaluasi Ablasi & Verifikasi Slide Dosen", ["Uji 5 variasi metode pada 84 data test hold-out", "Hitung Precision@3, Precision@5, Recall@5, F1@5,", "NDCG@5, CSR (%), dan rata-rata latensi mikrodetik", "Simulasi numerik Slide 09-17 (4.4 vs 3.6 & filter 4.0)"], "#1E1B4B", "#F6C97A", header_tag="PROSES 5.0 (src/ai/evaluation.rs)", tag_color="#F6C97A")

    p.add_arrow(8.40, 2.75, 9.00, 2.75, "indeks", "#818CF8", p1, p2)
    p.add_arrow(11.90, 2.75, 12.55, 2.75, "skor", "#F6C97A", p2, p3)
    p.add_arrow(6.98, 4.45, 6.98, 3.55, "dokumen", "#34D399", d1, p1)
    p.add_arrow(10.35, 4.45, 10.35, 3.55, "bobot+skill", "#34D399", d2, p2)
    p.add_arrow(13.20, 4.45, 11.30, 3.55, "train CF", "#34D399", d3, p2)
    p.add_arrow(7.90, 6.70, 10.35, 5.75, "update", "#818CF8", p4, d2)
    p.add_arrow(9.40, 6.70, 13.10, 5.75, "tulis live", "#34D399", p4, d3)
    p.add_arrow(13.50, 5.75, 13.50, 6.70, "84 test", "#F6C97A", d3, p5)
    p.add_arrow(15.25, 3.55, 15.25, 6.70, "Top-10", "#F6C97A", p3, p5)
    return p


def build_page_3_erd() -> DiagramPage:
    p = DiagramPage(
        2,
        "03_ERD_dan_Skema_Firestore",
        "03_erd_dan_skema_firestore",
        "Diagram 3 · ERD Konseptual, Skema Dokumen Cloud Firestore & Struktur Memori RecommenderIndex",
        "Pemetaan relasi koleksi NoSQL Google Firebase (users, jobs, interactions, recommendation_logs) & struktur indeks Rust",
    )

    c_users = p.add_box(
        0.45,
        1.35,
        4.65,
        3.75,
        "Koleksi: users/{user_id} (12 Dokumen)",
        [
            "PK  id: String (USR-01 .. USR-12)",
            "    name, email, role_headline, persona_tag",
            "    experience_years: u32",
            "    preferred_skills: Vec<String>",
            "    preferred_categories: Vec<String>",
            "EMB weights: { c1, c2, c3, c4 } (Sum = 1.0)",
            "EMB constraints: { min_salary_idr_millions,",
            "    max_required_experience_years, allowed_modes,",
            "    min_role_clarity, min_technical_challenge }",
            "AUTH Firebase Identity Toolkit (:9098)",
        ],
        "#131D36",
        "#6366F1",
        header_tag="FIRESTORE COLLECTION 1",
    )

    c_ints = p.add_box(
        5.65,
        1.35,
        4.65,
        3.75,
        "Koleksi: interactions/{int_id} (336 Dokumen)",
        [
            "PK  id: String (INT-0001 .. INT-0336 / LIVE)",
            "FK  user_id -> users/{id} (Relasi N : 1)",
            "FK  job_id  -> jobs/{id}  (Relasi N : 1)",
            "    rating: f64 (Skala bintang 1.0 .. 5.0)",
            "    action: 'viewed' | 'bookmarked' | 'applied'",
            "    split:  'train' (252) | 'test' (84) | 'live'",
            "EMB aspect_ratings: Option<JobCriteria>",
            "--- Peran di Mesin AI ---",
            "• Train/Live >= 3.8 -> Ekspansi vektor Rocchio",
            "• Train/Live -> Matriks Pearson CF | Test -> Evaluasi",
        ],
        "#10262B",
        "#34D399",
        header_tag="FIRESTORE COLLECTION 2 (BRIDGE M:N)",
        tag_color="#34D399",
    )

    c_jobs = p.add_box(
        10.85,
        1.35,
        4.70,
        3.75,
        "Koleksi: jobs/{job_id} (60 Dokumen Riil)",
        [
            "PK  id: String (JOB-001 .. JOB-060)",
            "    source_dataset & source_job_id (LinkedIn/ATS)",
            "    title, company, category, level",
            "    min_experience_years: u32",
            "    work_mode: 'Remote' | 'Hybrid' | 'Onsite'",
            "    location: String, salary_idr_millions: f64",
            "    skills: Vec<String>, description: String",
            "EMB criteria: {",
            "      c1_role_clarity, c2_technical_challenge,",
            "      c3_compensation, c4_flexibility } (1.0..5.0)",
        ],
        "#131D36",
        "#818CF8",
        header_tag="FIRESTORE COLLECTION 3",
    )

    c_logs = p.add_box(
        0.45,
        5.65,
        4.65,
        3.85,
        "Koleksi Audit & Mirror Dual-Engine",
        [
            "1) recommendation_logs/REC-{user_id}:",
            "   • mode, execution_time_micros, top_3_jobs",
            "2) system_meta/catalog_info:",
            "   • jobs_count=60, users=12, interactions=336",
            "3) Mirror Lokal Atomik & Seed Tersemat:",
            "   • data/runtime_firestore_mirror.json (.tmp rename)",
            "   • include_str! seed JSON di dalam binary Rust",
            "   • Menjamin aplikasi 100% jalan meski tanpa Java,",
            "     tanpa Node.js, maupun tanpa internet di kelas!",
        ],
        "#1B1A2E",
        "#F6C97A",
        header_tag="AUDIT LOGS & OFFLINE FAILOVER",
        tag_color="#F6C97A",
    )

    c_idx = p.add_box(
        5.65,
        5.65,
        9.90,
        3.85,
        "Arsitektur In-Memory Rust: Arc<RecommenderIndex> + Arc<EvaluationReport>",
        [
            "• OnceLock<HashSet<&'static str>> STOPWORD_SET : Filter kata sambung ID+EN alokasi nol (0 heap alloc/query)",
            "• TfidfCorpus { doc_count: 60, idf: HashMap<String, f64> } : Smoothed IDF ln((1+N)/(1+df))+1",
            "• job_vectors & job_norms : 60 sparse vector TF-IDF beserta norma L2 ||j|| yang sudah diprakomputasi saat startup",
            "• CollaborativeMatrix { ratings, user_means, sim_cache } : Cache O(1) kemiripan Pearson seluruh pasangan persona",
            "• RwLock<Arc<AppDatasetState>> : Pembacaan snapshot O(1) bebas kloning memori; rebuild atomik ~1,9 ms saat ada mutasi",
            "• Hasil Optimasi : Latensi inferensi rata-rata ~0,50 milidetik (~499 mikrodetik) per pengguna untuk seluruh katalog!",
        ],
        "#0F172A",
        "#3B82F6",
        header_tag="RUST SUB-MILLISECOND ENGINE (src/ai/index.rs & src/firebase.rs)",
        tag_color="#60A5FA",
    )

    p.add_arrow(5.10, 2.75, 5.65, 2.75, "1 : N", "#34D399", c_users, c_ints)
    p.add_arrow(10.85, 2.75, 10.30, 2.75, "1 : N", "#34D399", c_jobs, c_ints)
    p.add_arrow(2.75, 5.10, 2.75, 5.65, "log & sync", "#F6C97A", c_users, c_logs)
    p.add_arrow(7.95, 5.10, 7.95, 5.65, "prakomputasi", "#818CF8", c_ints, c_idx)
    p.add_arrow(13.20, 5.10, 13.20, 5.65, "vektor L2", "#818CF8", c_jobs, c_idx)
    return p


def build_page_4_audit() -> DiagramPage:
    p = DiagramPage(
        3,
        "04_Audit_Algoritma_dan_Ablasi",
        "04_audit_algoritma_dan_ablasi",
        "Diagram 4 · Peta Audit Kualitas End-to-End, Kepatuhan Materi AI & Pembuktian Ablasi Ilmiah",
        "Matriks verifikasi rumus White-Box, penanganan Cold-Start, bukti Excel dinamis 842 rumus, & pengujian E2E Playwright",
    )

    cards = [
        (
            0.40,
            1.35,
            4.90,
            3.90,
            "1. Audit Kesesuaian Materi Kuliah (Slide 01-18)",
            [
                "• Slide 02 & 12-13 (Kontras Dina vs Bima):",
                "  Rata-rata sama 4,0 -> Dina 4,4 vs 3,6 (Pilih A);",
                "  Bima 3,6 vs 4,4 (Pilih B) -> Lulus unit test Rust!",
                "• Slide 05 (Content-Based): TF-IDF + Cosine + Rocchio",
                "• Slide 06 (Collaborative): Mean-Centered Pearson",
                "• Slide 08 (Hybrid): 0.40*CB + 0.25*CF + 0.35*MC",
                "• Slide 14 & 16-17 (Hard Filter Sebelum Memilih):",
                "  Lowongan A (3,0 < 4,0) otomatis gugur -> Pilih B!",
                "• Slide 15 (Evaluasi): Precision@3, P@5, NDCG@5",
            ],
            "#131D36",
            "#6366F1",
            "AUDIT KURIKULUM AI",
        ),
        (
            5.55,
            1.35,
            4.90,
            3.90,
            "2. Audit Ketahanan Arsitektur & Anti-Bug",
            [
                "• Cold-Start Protection (src/ai/hybrid.rs):",
                "  Saat sinyal CF kosong, bobot Beta (0.25) otomatis",
                "  diredistribusi ke Alpha (0.5333) & Gamma (0.4667).",
                "• Self-Contained Binary (include_str!):",
                "  Dataset seed & aset UI tersemat langsung di binary;",
                "  anti-panic walau dijalankan dari direktori mana pun.",
                "• Dual-Engine Auto-Failover (run.ps1 + firebase.rs):",
                "  JVM hemat memori (-Xmx160m SerialGC) & fallback",
                "  otomatis ke mirror lokal jika Java/Node tidak ada.",
            ],
            "#10262B",
            "#34D399",
            "RELIABILITY & ZERO-BUG",
        ),
        (
            10.70,
            1.35,
            4.90,
            3.90,
            "3. Bukti Kuantitatif Pengujian Ablasi (5 Metode)",
            [
                "Dataset: 60 Loker, 12 Persona, 252 Train / 84 Test",
                "1) Content-Based   : P@3 47,22% | NDCG 64,53% | CSR 43%",
                "2) Collaborative   : P@3 33,33% | NDCG 38,87% | CSR 43%",
                "3) Hybrid Klasik   : P@3 63,89% | NDCG 70,65% | CSR 50%",
                "4) HMC Tanpa Filter: P@3 63,89% | NDCG 72,70% | CSR 53%",
                "5) USULAN HMC-CF   : P@3 76,39% | NDCG 95,01% | CSR 100%",
                "--------------------------------------------------",
                "• Peningkatan P@3  : +29,17 poin % di atas CB murni",
                "• Kepatuhan Syarat : 100,0% dalam ~0,50 ms/query!",
            ],
            "#231F17",
            "#F6C97A",
            "BUKTI EKSPERIMEN ILMIAH",
        ),
        (
            0.40,
            5.60,
            7.45,
            3.95,
            "4. Audit Transparansi White-Box & Workbook Excel Dinamis",
            [
                "• Tab 'Hitungan AI' pada setiap lowongan di Web UI menampilkan langsung:",
                "  1) Rumus Cosine(u,j) = dot / (||u||*||j||) & tabel kontribusi token TF-IDF",
                "  2) Daftar tetangga Pearson terdekat, jumlah item irisan, & prediksi rating",
                "  3) Jejak perkalian 4 bobot aspek multikriteria & rumus penggabungan S_Final",
                "  4) Laci transparan lowongan yang gugur syarat wajib beserta alasan pelanggaran",
                "• Workbook docs/Perhitungan-Algoritma-KarirAI.xlsx (8 Sheet, 842 Rumus Aktif):",
                "  Seluruh algoritma dapat diubah-ubah datanya secara live di Excel/WPS/Sheets",
                "  dan menghasilkan ranking serta metrik yang konsisten dengan engine Rust!",
            ],
            "#162038",
            "#3B82F6",
            "WHITE-BOX EXPLAINABILITY",
        ),
        (
            8.15,
            5.60,
            7.45,
            3.95,
            "5. Daftar Artefak Lengkap Siap Sidang & Rilis 1-Klik",
            [
                "• Aplikasi & Peluncur 1-Klik : run.bat, start-offline.bat, demo-*.bat, karir-ai.exe",
                "• Diagram Visio E2E (.vsdx)  : docs/Analisa-dan-Audit-E2E-KarirAI.vsdx (+ 4 SVG)",
                "• Excel Algoritma Dinamis    : docs/Perhitungan-Algoritma-KarirAI.xlsx (842 rumus)",
                "• Slide Presentasi (15 Hlm)  : docs/Presentasi-KarirAI-Monokrom.pptx & .pdf",
                "• Karya Ilmiah & 15 Jurnal   : paper/KARYA_ILMIAH_*.pdf/.docx + references/journals/",
                "• Verifikasi Otomatis        : Unit test Cargo + Audit E2E Chromium Playwright",
                "  (Desktop 1440px & Mobile 390px/375px, Dark & Light Mode, 0 Console/HTTP Error)",
                "• CI/CD Multi-Platform       : GitHub Actions Linux + Windows + Paket ZIP Release",
            ],
            "#1B1A2E",
            "#A5B4FC",
            "KELENGKAPAN PAKET UAS",
        ),
    ]

    ids = []
    for x, y, w, h, ttl, lns, fill, stroke, tag in cards:
        ids.append(p.add_box(x, y, w, h, ttl, lns, fill=fill, stroke=stroke, header_tag=tag, tag_color=stroke))

    p.add_arrow(5.30, 3.25, 5.55, 3.25, "", "#818CF8", ids[0], ids[1])
    p.add_arrow(10.45, 3.25, 10.70, 3.25, "", "#34D399", ids[1], ids[2])
    p.add_arrow(4.10, 5.25, 4.10, 5.60, "diverifikasi", "#818CF8", ids[0], ids[3])
    p.add_arrow(7.85, 7.55, 8.15, 7.55, "dikemas", "#F6C97A", ids[3], ids[4])
    return p


def write_vsdx(pages: list[DiagramPage], out_path: Path):
    out_path.parent.mkdir(parents=True, exist_ok=True)
    page_overrides = "".join(
        f'<Override PartName="/visio/pages/page{i + 1}.xml" ContentType="application/vnd.ms-visio.page+xml"/>'
        for i in range(len(pages))
    )
    content_types = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/>'
        '<Override PartName="/visio/document.xml" ContentType="application/vnd.ms-visio.drawing.main+xml"/>'
        '<Override PartName="/visio/pages/pages.xml" ContentType="application/vnd.ms-visio.pages+xml"/>'
        f"{page_overrides}"
        '<Override PartName="/visio/windows.xml" ContentType="application/vnd.ms-visio.windows+xml"/>'
        '<Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/>'
        '<Override PartName="/docProps/app.xml" ContentType="application/vnd.openxmlformats-officedocument.extended-properties+xml"/>'
        "</Types>"
    )

    root_rels = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.microsoft.com/visio/2010/relationships/document" Target="visio/document.xml"/>'
        '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties" Target="docProps/core.xml"/>'
        '<Relationship Id="rId3" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/extended-properties" Target="docProps/app.xml"/>'
        "</Relationships>"
    )

    core_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" '
        'xmlns:dc="http://purl.org/dc/elements/1.1/" xmlns:dcterms="http://purl.org/dc/terms/" '
        'xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">'
        "<dc:title>Analisa dan Audit End-to-End KarirAI - Sistem Rekomendasi Lowongan Kerja Hybrid AI</dc:title>"
        "<dc:subject>Proyek Akhir UAS Artificial Intelligence - Hybrid Multi-Criteria &amp; Hard Constraint Filtering</dc:subject>"
        "<dc:creator>Farrel Faiziaulhaq Azmi &amp; Tim KarirAI</dc:creator>"
        "<dc:description>Diagram Swimlane E2E, DFD Level 0 &amp; 1, ERD Cloud Firestore + RecommenderIndex, dan Audit Ablasi AI</dc:description>"
        '<dcterms:created xsi:type="dcterms:W3CDTF">2026-12-09T03:00:00Z</dcterms:created>'
        '<dcterms:modified xsi:type="dcterms:W3CDTF">2026-12-09T03:00:00Z</dcterms:modified>'
        "</cp:coreProperties>"
    )

    app_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Properties xmlns="http://schemas.openxmlformats.org/officeDocument/2006/extended-properties">'
        "<Application>Microsoft Visio</Application>"
        "<AppVersion>16.0000</AppVersion>"
        "</Properties>"
    )

    document_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        f'<VisioDocument xmlns="{NS_MAIN}" xmlns:r="{NS_REL}" xml:space="preserve">'
        '<DocumentSettings TopPage="0" DefaultTextStyle="0" DefaultLineStyle="0" DefaultFillStyle="0"/>'
        "<Colors>"
        '<ColorEntry IX="0" RGB="#000000"/>'
        '<ColorEntry IX="1" RGB="#FFFFFF"/>'
        '<ColorEntry IX="2" RGB="#4F46E5"/>'
        '<ColorEntry IX="3" RGB="#34D399"/>'
        '<ColorEntry IX="4" RGB="#F6C97A"/>'
        "</Colors>"
        "<FaceNames>"
        '<FaceName ID="1" Name="Segoe UI" UnicodeRanges="-536870145 1073786111 1 0" CharSets="536871423 -65536" Panos="2 11 5 2 4 2 4 2 2 3" Flags="325"/>'
        "</FaceNames>"
        "<StyleSheets>"
        '<StyleSheet ID="0" NameU="Normal" Name="Normal">'
        '<Cell N="LineWeight" V="0.01389"/>'
        '<Cell N="LineColor" V="#6366F1"/>'
        '<Cell N="LinePattern" V="1"/>'
        '<Cell N="FillForegnd" V="#111827"/>'
        '<Cell N="FillBkgnd" V="#070913"/>'
        '<Cell N="FillPattern" V="1"/>'
        '<Section N="Character"><Row IX="0"><Cell N="Font" V="1"/><Cell N="Color" V="#F8FAFC"/><Cell N="Size" V="0.125"/></Row></Section>'
        '<Section N="Paragraph"><Row IX="0"><Cell N="HorzAlign" V="1"/></Row></Section>'
        "</StyleSheet>"
        "</StyleSheets>"
        "</VisioDocument>"
    )

    document_rels = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.microsoft.com/visio/2010/relationships/pages" Target="pages/pages.xml"/>'
        '<Relationship Id="rId2" Type="http://schemas.microsoft.com/visio/2010/relationships/windows" Target="windows.xml"/>'
        "</Relationships>"
    )

    pages_entries = []
    pages_rels_entries = []
    for idx, pg in enumerate(pages):
        rid = f"rId{idx + 1}"
        pages_entries.append(
            f'<Page ID="{idx}" NameU="{escape(pg.name)}" Name="{escape(pg.name)}" ViewScale="-1" ViewCenterX="{PAGE_W / 2:.2f}" ViewCenterY="{PAGE_H / 2:.2f}">'
            "<PageSheet>"
            f'<Cell N="PageWidth" V="{PAGE_W:.4f}"/>'
            f'<Cell N="PageHeight" V="{PAGE_H:.4f}"/>'
            '<Cell N="PageScale" V="1" U="IN_F"/>'
            '<Cell N="DrawingScale" V="1" U="IN_F"/>'
            '<Cell N="DrawingSizeType" V="0"/>'
            '<Cell N="DrawingScaleType" V="0"/>'
            '<Cell N="InhibitSnap" V="0"/>'
            "</PageSheet>"
            f'<Rel r:id="{rid}"/>'
            "</Page>"
        )
        pages_rels_entries.append(
            f'<Relationship Id="{rid}" Type="http://schemas.microsoft.com/visio/2010/relationships/page" Target="page{idx + 1}.xml"/>'
        )

    pages_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        f'<Pages xmlns="{NS_MAIN}" xmlns:r="{NS_REL}" xml:space="preserve">'
        f"{''.join(pages_entries)}"
        "</Pages>"
    )
    pages_rels = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        f"{''.join(pages_rels_entries)}"
        "</Relationships>"
    )

    windows_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        f'<Windows xmlns="{NS_MAIN}" ClientWidth="1440" ClientHeight="900">'
        '<Window ID="0" WindowType="Drawing" WindowState="1073741824" WindowLeft="0" WindowTop="0" WindowWidth="1440" WindowHeight="900" ContainerType="Page" Page="0" ViewScale="-1" ViewCenterX="8.0" ViewCenterY="5.0"/>'
        "</Windows>"
    )

    files_to_pack = {
        "[Content_Types].xml": content_types,
        "_rels/.rels": root_rels,
        "docProps/core.xml": core_xml,
        "docProps/app.xml": app_xml,
        "visio/document.xml": document_xml,
        "visio/_rels/document.xml.rels": document_rels,
        "visio/pages/pages.xml": pages_xml,
        "visio/pages/_rels/pages.xml.rels": pages_rels,
        "visio/windows.xml": windows_xml,
    }
    for idx, pg in enumerate(pages):
        files_to_pack[f"visio/pages/page{idx + 1}.xml"] = pg.to_visio_page_xml()

    for name, xml_content in files_to_pack.items():
        ET.fromstring(xml_content.encode("utf-8"))

    with zipfile.ZipFile(out_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for name, xml_content in files_to_pack.items():
            zf.writestr(name, xml_content.encode("utf-8"))


def main():
    pages = [
        build_page_1_swimlane(),
        build_page_2_dfd(),
        build_page_3_erd(),
        build_page_4_audit(),
    ]
    write_vsdx(pages, OUT_VSDX)
    PREVIEW_DIR.mkdir(parents=True, exist_ok=True)
    for pg in pages:
        svg_path = PREVIEW_DIR / f"{pg.slug}.svg"
        svg_xml = pg.to_svg()
        ET.fromstring(svg_xml.encode("utf-8"))
        svg_path.write_text(svg_xml, encoding="utf-8")
        print(f"[OK] SVG dibuat  : {svg_path.relative_to(ROOT)}")
    print(f"[OK] VSDX dibuat : {OUT_VSDX.relative_to(ROOT)} ({OUT_VSDX.stat().st_size:,} bytes, {len(pages)} halaman)")


if __name__ == "__main__":
    main()
