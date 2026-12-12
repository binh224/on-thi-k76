#!/usr/bin/python3
# -*- coding: utf-8 -*-
"""
Xây dựng ứng dụng web ôn thi Triết học Mác – Lênin đóng gói trọn vẹn trong 1 tệp HTML duy nhất:
  /home/antigravity/On_Thi_Triet_Hoc_Mac_Lenin.html

Phiên bản nâng cấp toàn diện (tham khảo Notion, Quizlet, Anki, Azota):
  - Thống nhất hoàn toàn 01 hệ thống font (Be Vietnam Pro + Sans-serif hệ thống) cho cả
    Giao diện, Lý thuyết, Flashcard, Ngân hàng câu hỏi và Thi thử.
  - 100% biểu tượng SVG inline chuẩn Lucide/Feather (render_svg_icon), 0 emoji.
  - Bổ sung: Theo dõi đã đọc từng mục lý thuyết + chỉnh cỡ chữ (A-/A+); Thanh tiến độ
    Flashcard phân màu kiểu Quizlet/Anki; Lọc câu chưa làm ở Ngân hàng; Phím tắt thi thử
    (A/B/C/D, ←/→, F cắm cờ) + Phân tích kết quả theo cả Chương & Cấp độ (NB/TH/VD).
"""

import argparse
import html
import json
import re
import shutil
import subprocess
import sys
import time
import urllib.request
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

BASE_DIR = Path(__file__).resolve().parent
ROOT = BASE_DIR.parent
CACHE = ROOT / "_cache"
FALLBACK_TRIET_HTML = BASE_DIR / "On_Thi_Triet_Hoc_Mac_Lenin.html"
KATEX_DIR = BASE_DIR / "_katex"
OUT_HTML = ROOT / "On_Thi_K76_Triet_MaTran.html"
SCRATCH = BASE_DIR / "_scratch"

# =============================================================================
# 0. HỆ THỐNG ICON SVG INLINE CHUẨN LUCIDE / FEATHER (KHÔNG DÙNG EMOJI)
# =============================================================================
SVG_ICONS = {
    "book-open": '<path d="M2 3h6a4 4 0 0 1 4 4v14a3 3 0 0 0-3-3H2z"/><path d="M22 3h-6a4 4 0 0 0-4 4v14a3 3 0 0 1 3-3h7z"/>',
    "layout-dashboard": '<rect x="3" y="3" width="7" height="9" rx="1"/><rect x="14" y="3" width="7" height="5" rx="1"/><rect x="14" y="12" width="7" height="9" rx="1"/><rect x="3" y="16" width="7" height="5" rx="1"/>',
    "layers": '<polygon points="12 2 2 7 12 12 22 7 12 2"/><polyline points="2 17 12 22 22 17"/><polyline points="2 12 12 17 22 12"/>',
    "check-square": '<polyline points="9 11 12 14 22 4"/><path d="M21 12v7a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h11"/>',
    "clipboard-list": '<rect x="8" y="2" width="8" height="4" rx="1" ry="1"/><path d="M16 4h2a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2h2"/><path d="M12 11h4"/><path d="M12 16h4"/><path d="M8 11h.01"/><path d="M8 16h.01"/>',
    "sun": '<circle cx="12" cy="12" r="4"/><path d="M12 2v2"/><path d="M12 20v2"/><path d="m4.93 4.93 1.41 1.41"/><path d="m17.66 17.66 1.41 1.41"/><path d="M2 12h2"/><path d="M20 12h2"/><path d="m6.34 17.66-1.41 1.41"/><path d="m19.07 4.93-1.41 1.41"/>',
    "moon": '<path d="M12 3a6 6 0 0 0 9 9 9 9 0 1 1-9-9Z"/>',
    "search": '<circle cx="11" cy="11" r="8"/><path d="m21 21-4.3-4.3"/>',
    "chevron-right": '<path d="m9 18 6-6-6-6"/>',
    "chevron-left": '<path d="m15 18-6-6 6-6"/>',
    "shuffle": '<polyline points="16 3 21 3 21 8"/><line x1="4" y1="20" x2="21" y2="3"/><polyline points="21 16 21 21 16 21"/><line x1="15" y1="15" x2="21" y2="21"/><line x1="4" y1="4" x2="9" y2="9"/>',
    "rotate-ccw": '<path d="M3 12a9 9 0 1 0 9-9 9.75 9.75 0 0 0-6.74 2.74L3 8"/><path d="M3 3v5h5"/>',
    "clock": '<circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 16 14"/>',
    "check-circle": '<path d="M22 11.08V12a10 10 0 1 1-5.93-9.14"/><polyline points="22 4 12 14.01 9 11.01"/>',
    "x-circle": '<circle cx="12" cy="12" r="10"/><path d="m15 9-6 6"/><path d="m9 9 6 6"/>',
    "flag": '<path d="M4 15s1-1 4-1 5 2 8 2 4-1 4-1V3s-1 1-4 1-5-2-8-2-4 1-4 1z"/><line x1="4" y1="22" x2="4" y2="15"/>',
    "alert-circle": '<circle cx="12" cy="12" r="10"/><line x1="12" y1="8" x2="12" y2="12"/><line x1="12" y1="16" x2="12.01" y2="16"/>',
    "trash-2": '<path d="M3 6h18"/><path d="M19 6v14c0 1-1 2-2 2H7c-1 0-2-1-2-2V6"/><path d="M8 6V4c0-1 1-2 2-2h4c1 0 2 1 2 2v2"/><line x1="10" y1="11" x2="10" y2="17"/><line x1="14" y1="11" x2="14" y2="17"/>',
    "refresh-cw": '<path d="M3 12a9 9 0 0 1 9-9 9.75 9.75 0 0 1 6.74 2.74L21 8"/><path d="M21 3v5h-5"/><path d="M21 12a9 9 0 0 1-9 9 9.75 9.75 0 0 1-6.74-2.74L3 16"/><path d="M8 16H3v5"/>',
    "menu": '<line x1="4" y1="12" x2="20" y2="12"/><line x1="4" y1="6" x2="20" y2="6"/><line x1="4" y1="18" x2="20" y2="18"/>',
    "eye": '<path d="M2 12s3-7 10-7 10 7 10 7-3 7-10 7-10-7-10-7Z"/><circle cx="12" cy="12" r="3"/>',
    "award": '<circle cx="12" cy="8" r="6"/><path d="M15.477 12.89 17 22l-5-3-5 3 1.523-9.11"/>',
    "sparkles": '<path d="m12 3-1.912 5.813a2 2 0 0 1-1.275 1.275L3 12l5.813 1.912a2 2 0 0 1 1.275 1.275L12 21l1.912-5.813a2 2 0 0 1 1.275-1.275L21 12l-5.813-1.912a2 2 0 0 1-1.275-1.275L12 3Z"/>',
    "filter": '<polygon points="22 3 2 3 10 12.46 10 19 14 21 14 12.46 22 3"/>',
    "check": '<polyline points="20 6 9 17 4 12"/>',
    "play": '<polygon points="6 3 20 12 6 21 6 3"/>',
    "type": '<polyline points="4 7 4 4 20 4 20 7"/><line x1="9" y1="20" x2="15" y2="20"/><line x1="12" y1="4" x2="12" y2="20"/>',
    "bar-chart": '<line x1="12" y1="20" x2="12" y2="10"/><line x1="18" y1="20" x2="18" y2="4"/><line x1="6" y1="20" x2="6" y2="16"/>',
    "download": '<path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="7 10 12 15 17 10"/><line x1="12" y1="15" x2="12" y2="3"/>',
    "upload": '<path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="17 8 12 3 7 8"/><line x1="12" y1="3" x2="12" y2="15"/>',
    "headphones": '<path d="M3 14h3a2 2 0 0 1 2 2v3a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-7a9 9 0 0 1 18 0v7a2 2 0 0 1-2 2h-1a2 2 0 0 1-2-2v-3a2 2 0 0 1 2-2h3"/>',
    "pause": '<rect x="6" y="4" width="4" height="16"/><rect x="14" y="4" width="4" height="16"/>',
    "skip-back": '<polygon points="19 20 9 12 19 4 19 20"/><line x1="5" y1="19" x2="5" y2="5"/>',
    "skip-forward": '<polygon points="5 4 15 12 5 20 5 4"/><line x1="19" y1="5" x2="19" y2="19"/>',
    "square": '<rect x="5" y="5" width="14" height="14" rx="2"/>',
    "volume-2": '<polygon points="11 5 6 9 2 9 2 15 6 15 11 19 11 5"/><path d="M15.54 8.46a5 5 0 0 1 0 7.07"/><path d="M19.07 4.93a10 10 0 0 1 0 14.14"/>',
    "grid": '<rect x="3" y="3" width="7" height="7" rx="1"/><rect x="14" y="3" width="7" height="7" rx="1"/><rect x="14" y="14" width="7" height="7" rx="1"/><rect x="3" y="14" width="7" height="7" rx="1"/>',
    "hash": '<line x1="4" y1="9" x2="20" y2="9"/><line x1="4" y1="15" x2="20" y2="15"/><line x1="10" y1="3" x2="8" y2="21"/><line x1="16" y1="3" x2="14" y2="21"/>',
    "flame": '<path d="M8.5 14.5A2.5 2.5 0 0 0 11 12c0-1.38-.5-2-1-3-1.072-2.143-.224-4.054 2-6 .5 2.5 2 4.9 4 6.5 2 1.6 3 3.5 3 5.5a7 7 0 1 1-14 0c0-1.153.433-2.294 1-3a2.5 2.5 0 0 0 2.5 2.5z"/>',
    "arrow-up": '<path d="m18 15-6-6-6 6"/>',
    "maximize-2": '<polyline points="15 3 21 3 21 9"/><polyline points="9 21 3 21 3 15"/><line x1="21" y1="3" x2="14" y2="10"/><line x1="3" y1="21" x2="10" y2="14"/>',
    "minimize-2": '<polyline points="4 14 10 14 10 20"/><polyline points="20 10 14 10 14 4"/><line x1="14" y1="10" x2="21" y2="3"/><line x1="3" y1="21" x2="10" y2="14"/>',
    "command": '<path d="M18 3a3 3 0 0 0-3 3v12a3 3 0 0 0 3 3 3 3 0 0 0 3-3 3 3 0 0 0-3-3H6a3 3 0 0 0-3 3 3 3 0 0 0 3 3 3 3 0 0 0 3-3V6a3 3 0 0 0-3-3 3 3 0 0 0-3 3 3 3 0 0 0 3 3h12a3 3 0 0 0 3-3 3 3 0 0 0-3-3z"/>',
    "chevron-down": '<path d="m6 9 6 6 6-6"/>',
    "calendar": '<rect x="3" y="4" width="18" height="18" rx="2" ry="2"/><line x1="16" y1="2" x2="16" y2="6"/><line x1="8" y1="2" x2="8" y2="6"/><line x1="3" y1="10" x2="21" y2="10"/>',
    "grid-3x3": '<circle cx="6" cy="6" r="1.7" fill="currentColor" stroke="none"/><circle cx="12" cy="6" r="1.7" fill="currentColor" stroke="none"/><circle cx="18" cy="6" r="1.7" fill="currentColor" stroke="none"/><circle cx="6" cy="12" r="1.7" fill="currentColor" stroke="none"/><circle cx="12" cy="12" r="1.7" fill="currentColor" stroke="none"/><circle cx="18" cy="12" r="1.7" fill="currentColor" stroke="none"/><circle cx="6" cy="18" r="1.7" fill="currentColor" stroke="none"/><circle cx="12" cy="18" r="1.7" fill="currentColor" stroke="none"/><circle cx="18" cy="18" r="1.7" fill="currentColor" stroke="none"/>',
    "globe": '<circle cx="12" cy="12" r="10"/><line x1="2" y1="12" x2="22" y2="12"/><path d="M12 2a15.3 15.3 0 0 1 4 10 15.3 15.3 0 0 1-4 10 15.3 15.3 0 0 1-4-10 15.3 15.3 0 0 1 4-10z"/>',
    "server": '<rect x="2" y="2" width="20" height="8" rx="2" ry="2"/><rect x="2" y="14" width="20" height="8" rx="2" ry="2"/><line x1="6" y1="6" x2="6.01" y2="6"/><line x1="6" y1="18" x2="6.01" y2="18"/>',
    "qr-code": '<rect x="3" y="3" width="5" height="5" rx="1"/><rect x="16" y="3" width="5" height="5" rx="1"/><rect x="3" y="16" width="5" height="5" rx="1"/><path d="M21 16h-3a2 2 0 0 0-2 2v3"/><path d="M21 21v.01"/><path d="M12 7v3a2 2 0 0 1-2 2H7"/><path d="M3 12h.01"/><path d="M12 3h.01"/><path d="M12 16v.01"/><path d="M16 12h1"/><path d="M21 12v.01"/><path d="M12 21v-1"/>',
    "copy": '<rect x="9" y="9" width="13" height="13" rx="2" ry="2"/><path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"/>',
    "user": '<path d="M19 21v-2a4 4 0 0 0-4-4H9a4 4 0 0 0-4 4v2"/><circle cx="12" cy="7" r="4"/>',
    "shield": '<path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/>',
    "lock": '<rect x="3" y="11" width="18" height="11" rx="2" ry="2"/><path d="M7 11V7a5 5 0 0 1 10 0v4"/>',
    "log-out": '<path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4"/><polyline points="16 17 21 12 16 7"/><line x1="21" y1="12" x2="9" y2="12"/>',
}


def render_svg_icon(name: str, size: int = 18, extra_class: str = "") -> str:
    inner = SVG_ICONS.get(name)
    if not inner:
        raise ValueError(f"Unknown SVG icon name: {name}")
    cls_attr = f' class="ico {extra_class}"' if extra_class else ' class="ico"'
    return (
        f'<svg{cls_attr} width="{size}" height="{size}" viewBox="0 0 24 24" '
        f'fill="none" stroke="currentColor" stroke-width="1.75" '
        f'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{inner}</svg>'
    )


# =============================================================================
# 1. TRÌNH CHUYỂN ĐỔI MARKDOWN -> HTML SẠCH
# =============================================================================
INLINE_RE = re.compile(r"(\*\*\*[^*]+?\*\*\*|\*\*[^*]+?\*\*|\*[^*]+?\*|`[^`]+?`)")


def md_inline_to_html(text: str) -> str:
    text = text.replace("<->", "↔").replace("=>", "⇒").replace("->", "→")
    out = []
    pos = 0
    for m in INLINE_RE.finditer(text):
        if m.start() > pos:
            out.append(html.escape(text[pos : m.start()]))
        tok = m.group(0)
        if tok.startswith("***") and tok.endswith("***"):
            out.append(f"<strong><em>{html.escape(tok[3:-3])}</em></strong>")
        elif tok.startswith("**") and tok.endswith("**"):
            out.append(f'<strong class="kw">{html.escape(tok[2:-2])}</strong>')
        elif tok.startswith("*") and tok.endswith("*"):
            out.append(f"<em>{html.escape(tok[1:-1])}</em>")
        elif tok.startswith("`") and tok.endswith("`"):
            out.append(f"<code>{html.escape(tok[1:-1])}</code>")
        pos = m.end()
    if pos < len(text):
        out.append(html.escape(text[pos:]))
    return "".join(out)


def strip_md(text: str) -> str:
    t = re.sub(r"\*{1,3}([^*]+?)\*{1,3}", r"\1", text)
    t = t.replace("`", "")
    return t.strip()


def is_table_sep(line: str) -> bool:
    s = line.strip()
    if "|" not in s:
        return False
    cells = [c.strip() for c in s.strip("|").split("|")]
    return bool(cells) and all(re.match(r"^:?-{2,}:?$", c.replace(" ", "")) for c in cells if c != "")


def parse_table_row(line: str) -> list:
    s = line.strip()
    if s.startswith("|"):
        s = s[1:]
    if s.endswith("|"):
        s = s[:-1]
    return [c.strip() for c in s.split("|")]


def md_block_to_html(lines: list) -> str:
    out = []
    i = 0
    n = len(lines)
    while i < n:
        s = lines[i].strip()
        if not s or s == "---":
            i += 1
            continue

        hm = re.match(r"^(#{3,4})\s+(.*)", s)
        if hm:
            lvl = len(hm.group(1))
            tag = "h4" if lvl == 3 else "h5"
            out.append(f"<{tag}>{md_inline_to_html(hm.group(2))}</{tag}>")
            i += 1
            continue

        if "|" in s and i + 1 < n and is_table_sep(lines[i + 1]):
            tlines = []
            while i < n and "|" in lines[i].strip() and lines[i].strip():
                tlines.append(lines[i])
                i += 1
            rows = [parse_table_row(x) for x in tlines]
            hdr = rows[0]
            body = [r for idx, r in enumerate(rows[1:], 1) if not is_table_sep(tlines[idx])]
            ncols = len(hdr)
            thtml = ['<div class="tbl-wrap"><table class="theory-table"><thead><tr>']
            for c in hdr:
                thtml.append(f"<th>{md_inline_to_html(c)}</th>")
            thtml.append("</tr></thead><tbody>")
            for r in body:
                r = r + [""] * max(0, ncols - len(r))
                thtml.append("<tr>")
                for c in r[:ncols]:
                    thtml.append(f"<td>{md_inline_to_html(c)}</td>")
                thtml.append("</tr>")
            thtml.append("</tbody></table></div>")
            out.append("".join(thtml))
            continue

        if s.startswith(">"):
            bqs = []
            while i < n and lines[i].strip().startswith(">"):
                bqs.append(re.sub(r"^>\s*", "", lines[i].strip()))
                i += 1
            inner = "<br>".join(md_inline_to_html(x) for x in bqs)
            out.append(f'<blockquote class="callout">{inner}</blockquote>')
            continue

        if re.match(r"^\s*(?:[-•*]|\d+\.)\s+", lines[i]):
            items = []
            while i < n and re.match(r"^\s*(?:[-•*]|\d+\.)\s+", lines[i]):
                raw = lines[i]
                indent = len(raw) - len(raw.lstrip(" "))
                cleaned = re.sub(r"^\s*(?:[-•*]|\d+\.)\s+", "", raw).strip()
                items.append((indent, cleaned))
                i += 1
            out.append('<ul class="theory-list">')
            for ind, it in items:
                cls = ' class="sub-item"' if ind >= 2 else ""
                out.append(f"<li{cls}>{md_inline_to_html(it)}</li>")
            out.append("</ul>")
            continue

        p_lines = [s]
        i += 1
        while (
            i < n
            and lines[i].strip()
            and not lines[i].strip().startswith(("#", ">", "|", "---"))
            and not re.match(r"^\s*(?:[-•*]|\d+\.)\s+", lines[i])
        ):
            p_lines.append(lines[i].strip())
            i += 1
        out.append(f"<p>{md_inline_to_html(' '.join(p_lines))}</p>")

    return "\n".join(out)


# =============================================================================
# 2. PARSE LÝ THUYẾT, FLASHCARD PHÂN TẦNG & NGÂN HÀNG CÂU HỎI TỪ 3 FILE CHƯƠNG
# =============================================================================
CH_META = {
    1: "Chương 1: Khái luận về Triết học và Triết học Mác – Lênin",
    2: "Chương 2: Chủ nghĩa duy vật biện chứng",
    3: "Chương 3: Chủ nghĩa duy vật lịch sử",
}


def parse_chapter_file(ch: int) -> tuple:
    fp = CACHE / f"Phan1_2_Chuong{ch}.md"
    lines = fp.read_text(encoding="utf-8").splitlines()

    p1_start = next(i for i, l in enumerate(lines) if l.strip().startswith("# PHẦN I "))
    p2_start = next(i for i, l in enumerate(lines) if l.strip().startswith("# PHẦN II "))
    ans_start = next(i for i, l in enumerate(lines) if l.strip().startswith("## ĐÁP ÁN VÀ GIẢI THÍCH"))

    p1_lines = lines[p1_start + 1 : p2_start]
    sections = []
    cur_sec = None
    cur_buf = []

    def flush_sec():
        if cur_sec is not None:
            cur_sec["html"] = md_block_to_html(cur_buf)
            cur_sec["plain"] = strip_md("\n".join(cur_buf)).lower()
            sections.append(cur_sec)

    for ln in p1_lines:
        m2 = re.match(r"^##\s+(.*)", ln.strip())
        if m2:
            flush_sec()
            title = m2.group(1).strip()
            cur_sec = {
                "id": f"c{ch}_s{len(sections)+1}",
                "ch": ch,
                "title": title,
                "subtopics": [],
                "html": "",
                "plain": "",
            }
            cur_buf = []
        else:
            m3 = re.match(r"^###\s+(.*)", ln.strip())
            if m3 and cur_sec is not None:
                cur_sec["subtopics"].append(strip_md(m3.group(1)))
            cur_buf.append(ln)
    flush_sec()

    flashcards = extract_flashcards_from_part1(ch, p1_lines)

    q_lines = lines[p2_start + 1 : ans_start]
    a_lines = lines[ans_start + 1 :]

    cur_lvl = "NB"
    q_items = {}
    i = 0
    while i < len(q_lines):
        s = q_lines[i].strip()
        if "NHẬN BIẾT" in s and s.startswith("##"):
            cur_lvl = "NB"
        elif "THÔNG HIỂU" in s and s.startswith("##"):
            cur_lvl = "TH"
        elif "VẬN DỤNG" in s and s.startswith("##"):
            cur_lvl = "VD"
        qm = re.match(r"^\*\*Câu (\d+)[\.:]\*\*\s*(.*)", s)
        if qm:
            qno = int(qm.group(1))
            q_text = qm.group(2).strip()
            opts = {}
            j = i + 1
            while j < len(q_lines) and len(opts) < 4:
                os = q_lines[j].strip()
                om = re.match(r"^([ABCD])\.\s+(.*)", os)
                if om:
                    opts[om.group(1)] = om.group(2).strip()
                j += 1
            q_items[qno] = {
                "id": f"c{ch}_q{qno}",
                "ch": ch,
                "num": qno,
                "lvl": cur_lvl,
                "q": md_inline_to_html(q_text),
                "q_plain": strip_md(q_text),
                "opts": {k: md_inline_to_html(v) for k, v in opts.items()},
                "ans": "",
                "exp": "",
            }
            i = j
            continue
        i += 1

    for ln in a_lines:
        am = re.match(r"^- \*\*Câu (\d+)\s*\(([ABCD])\)\*\*:\s*(.*)", ln.strip())
        if am:
            qno = int(am.group(1))
            ans_letter = am.group(2)
            exp_text = am.group(3).strip()
            if qno in q_items:
                q_items[qno]["ans"] = ans_letter
                q_items[qno]["exp"] = md_inline_to_html(exp_text)

    bank_qs = [q_items[k] for k in sorted(q_items.keys())]
    return sections, flashcards, bank_qs


def build_structured_card_back(raw_md: str, ctype: str) -> str:
    lines = raw_md.splitlines()
    core_lines = []
    note_lines = []
    example_lines = []

    for ln in lines:
        plain_ln = strip_md(ln)
        low = plain_ln.lower()
        if any(k in low for k in ("ví dụ", "minh họa", "tục ngữ", "chẳng hạn")):
            example_lines.append(ln)
        elif any(k in low for k in ("lưu ý", "nhầm", "phân biệt", "tránh bẫy", "cần nhớ", "không phải")):
            note_lines.append(ln)
        else:
            core_lines.append(ln)

    if not core_lines:
        core_lines = lines

    kws = []
    for m in re.finditer(r"\*\*([^*]{2,48})\*\*", raw_md):
        kw = strip_md(m.group(1)).strip(" :.,;")
        if kw and kw not in kws and len(kws) < 6:
            kws.append(kw)

    parts = [
        '<div class="fc-sec">'
        '<div class="fc-sec-lbl">Định nghĩa / Nội dung cốt lõi</div>'
        f'<div class="fc-sec-body">{md_block_to_html(core_lines)}</div>'
        '</div>'
    ]
    if kws:
        chips = "".join(f'<span class="kw-chip">{html.escape(k)}</span>' for k in kws)
        parts.append(
            '<div class="fc-sec">'
            '<div class="fc-sec-lbl">Từ khóa ghi nhớ</div>'
            f'<div class="fc-kw-row">{chips}</div>'
            '</div>'
        )
    if note_lines:
        parts.append(
            '<div class="fc-sec fc-sec-warn">'
            '<div class="fc-sec-lbl">Lưu ý dễ nhầm lẫn</div>'
            f'<div class="fc-sec-body">{md_block_to_html(note_lines)}</div>'
            '</div>'
        )
    if example_lines:
        parts.append(
            '<div class="fc-sec fc-sec-ex">'
            '<div class="fc-sec-lbl">Ví dụ minh họa</div>'
            f'<div class="fc-sec-body">{md_block_to_html(example_lines)}</div>'
            '</div>'
        )
    return "".join(parts)


def extract_flashcards_from_part1(ch: int, p1_lines: list) -> list:
    cards = []
    seen_fronts = set()
    cur_topic = CH_META[ch]
    cur_sub = ""
    i = 0
    n = len(p1_lines)

    def add_card(ctype: str, front: str, back_md: str):
        f_clean = strip_md(front).strip()
        if not f_clean or f_clean.lower() in seen_fronts:
            return
        if len(strip_md(back_md)) < 25:
            return
        seen_fronts.add(f_clean.lower())
        cards.append({
            "id": f"fc_c{ch}_{len(cards)+1}",
            "ch": ch,
            "topic": cur_topic,
            "type": ctype,
            "front": md_inline_to_html(front),
            "back": build_structured_card_back(back_md, ctype),
        })

    while i < n:
        ln = p1_lines[i]
        s = ln.strip()

        m2 = re.match(r"^##\s+(.*)", s)
        if m2:
            cur_topic = strip_md(m2.group(1))
            cur_sub = ""
            i += 1
            continue

        m3 = re.match(r"^###\s+(.*)", s)
        if m3:
            cur_sub = strip_md(m3.group(1))
            i += 1
            continue

        if "|" in s and i + 1 < n and is_table_sep(p1_lines[i + 1]):
            tlines = []
            while i < n and "|" in p1_lines[i].strip() and p1_lines[i].strip():
                tlines.append(p1_lines[i])
                i += 1
            rows = [parse_table_row(x) for x in tlines]
            hdr = [strip_md(c) for c in rows[0]]
            body = [r for idx, r in enumerate(rows[1:], 1) if not is_table_sep(tlines[idx])]

            if any("dễ nhầm" in h.lower() or "cặp" in h.lower() for h in hdr):
                for r in body:
                    if len(r) >= 3:
                        pair_name = r[1] if re.match(r"^\*?\*?\d+", strip_md(r[0])) else r[0]
                        diff_txt = r[2] if len(r) >= 3 and re.match(r"^\*?\*?\d+", strip_md(r[0])) else r[1]
                        add_card(
                            "Cặp dễ nhầm lẫn",
                            f"Phân biệt cặp khái niệm dễ nhầm lẫn: **{strip_md(pair_name)}**",
                            diff_txt,
                        )
            elif any("tác phẩm" in h.lower() for h in hdr):
                for r in body:
                    if len(r) >= 3:
                        add_card(
                            "Tác phẩm kinh điển",
                            f"Ý nghĩa / luận điểm cốt lõi của tác phẩm **{strip_md(r[1])}** ({strip_md(r[0])}) là gì?",
                            r[2],
                        )
            elif len(hdr) >= 3:
                for col_idx in range(1, len(hdr)):
                    col_name = hdr[col_idx]
                    bullets = [f"- **{hdr[0]} – {strip_md(r[0])}**: {r[col_idx]}" for r in body if col_idx < len(r)]
                    if bullets:
                        add_card(
                            "Bảng so sánh",
                            f"Đặc trưng cơ bản của **{col_name}** ({cur_sub or cur_topic})?",
                            "\n".join(bullets),
                        )
            continue

        if s.startswith(">"):
            bqs = []
            while i < n and p1_lines[i].strip().startswith(">"):
                bqs.append(re.sub(r"^>\s*", "", p1_lines[i].strip()))
                i += 1
            ctx = ""
            if i - len(bqs) - 1 >= 0:
                prev = strip_md(p1_lines[i - len(bqs) - 1]).rstrip(":")
                if prev and len(prev) < 110 and not prev.startswith("#"):
                    ctx = prev
            front_q = f"Phát biểu nội dung: **{ctx}**" if ctx else f"Luận điểm trọng tâm ({cur_sub or cur_topic})"
            add_card("Định nghĩa & Luận điểm", front_q, "\n".join(bqs))
            continue

        bm = re.match(r"^(?:- |\d+\.\s+)\*\*([^*]{4,85})\*\*\s*(?:\([^)]+\))?\s*:\s*(.+)", s)
        if bm:
            term = bm.group(1).strip()
            body_first = bm.group(2).strip()
            skip_terms = ("Lưu ý", "Bản chất thực tiễn", "Bản chất xã hội", "Giá trị tích cực", "Hạn chế", "Điểm tích cực", "Ví dụ")
            if not any(term.startswith(sk) for sk in skip_terms) and len(body_first) >= 35:
                sub_lines = [body_first]
                j = i + 1
                while j < n and (p1_lines[j].startswith("  ") or p1_lines[j].startswith("\t")) and p1_lines[j].strip():
                    sub_lines.append(p1_lines[j].strip())
                    j += 1
                ctype = (
                    "Nguyên lý – Quy luật"
                    if any(k in cur_sub.lower() or k in term.lower() for k in ("nguyên lý", "quy luật", "nguyên tắc"))
                    else "Khái niệm trọng tâm"
                )
                add_card(ctype, f"**{term}** *(thuộc {cur_sub or cur_topic})* được hiểu như thế nào?", "\n".join(sub_lines))
                i = j
                continue

        i += 1

    return cards


# =============================================================================
# 3. PARSE 10 ĐỀ THI THỬ & 10 PHẦN ĐÁP ÁN CHI TIẾT
# =============================================================================
def parse_all_exams() -> list:
    exams = []
    for e1, e2 in (("01", "02"), ("03", "04"), ("05", "06"), ("07", "08"), ("09", "10")):
        de_txt = (CACHE / f"De_{e1}_{e2}.md").read_text(encoding="utf-8")
        da_txt = (CACHE / f"DapAn_{e1}_{e2}.md").read_text(encoding="utf-8")

        de_secs = re.split(r"(?m)^# ĐỀ THI THỬ SỐ (\d+)\s*$", de_txt)
        da_secs = re.split(r"(?m)^# ĐÁP ÁN VÀ GIẢI THÍCH CHI TIẾT – ĐỀ SỐ (\d+)\s*$", da_txt)

        for idx_p, eno in enumerate((e1, e2)):
            de_body = de_secs[2 * idx_p + 2]
            da_body = da_secs[2 * idx_p + 2]
            de_lines = de_body.splitlines()

            cur_ch = 1
            qs_map = {}
            i = 0
            while i < len(de_lines):
                s = de_lines[i].strip()
                cm = re.match(r"^## PHẦN [I]+:\s*CHƯƠNG (\d+)", s)
                if cm:
                    cur_ch = int(cm.group(1))
                qm = re.match(r"^\*\*Câu (\d+)\.\*\*\s*(.*)", s)
                if qm:
                    qno = int(qm.group(1))
                    qtext = qm.group(2).strip()
                    opts = {}
                    j = i + 1
                    while j < len(de_lines) and len(opts) < 4:
                        os = de_lines[j].strip()
                        om = re.match(r"^([ABCD])\.\s+(.*)", os)
                        if om:
                            opts[om.group(1)] = om.group(2).strip()
                        j += 1
                    qs_map[qno] = {
                        "id": f"e{eno}_q{qno}",
                        "exam": int(eno),
                        "num": qno,
                        "ch": cur_ch,
                        "cd": 1,
                        "lvl": "NB",
                        "q": md_inline_to_html(qtext),
                        "q_plain": strip_md(qtext),
                        "opts": {k: md_inline_to_html(v) for k, v in opts.items()},
                        "ans": "",
                        "why_right": "",
                        "why_wrong": "",
                        "logic": "",
                    }
                    i = j
                    continue
                i += 1

            blocks = re.split(r"(?m)(?=^\*\*Câu \d+ – Đáp án [ABCD]\*\*)", da_body)[1:]
            for blk in blocks:
                hm = re.match(r"\*\*Câu (\d+) – Đáp án ([ABCD])\*\*\s*\*(.+?)\*", blk)
                if not hm:
                    continue
                qno = int(hm.group(1))
                ans = hm.group(2)
                meta = hm.group(3)
                cd_m = re.search(r"Chủ đề (\d+)", meta)
                lvl_str = "NB" if "Nhận biết" in meta else ("TH" if "Thông hiểu" in meta else "VD")

                wr_m = re.search(r"- \*\*Vì sao đúng & Kiến thức liên quan\*\*:\s*(.*)", blk)
                ww_m = re.search(r"- \*\*Vì sao các phương án nhiễu sai\*\*:\s*(.*)", blk)
                lg_m = re.search(r"- \*\*Logic suy luận\*\*:\s*(.*)", blk)

                if qno in qs_map:
                    qs_map[qno]["ans"] = ans
                    qs_map[qno]["cd"] = int(cd_m.group(1)) if cd_m else 1
                    qs_map[qno]["lvl"] = lvl_str
                    qs_map[qno]["why_right"] = md_inline_to_html(wr_m.group(1).strip()) if wr_m else ""
                    qs_map[qno]["why_wrong"] = md_inline_to_html(ww_m.group(1).strip()) if ww_m else ""
                    qs_map[qno]["logic"] = md_inline_to_html(lg_m.group(1).strip()) if lg_m else ""

            exams.append({
                "exam": int(eno),
                "title": f"Đề thi thử số {eno}",
                "questions": [qs_map[k] for k in sorted(qs_map.keys())],
            })

    return exams


# =============================================================================
# 3B. PARSE MÔN NHẬP MÔN LÝ THUYẾT MA TRẬN TỪ DOCX
# =============================================================================
NS = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}

# Inline token regex: protect $$...$$ and $...$ BEFORE markdown/tag formatting!
INLINE_MATH_MD_RE = re.compile(
    r"(\$\$[\s\S]+?\$\$|\$[^$]+?\$|\x01B\x02[\s\S]+?\x01/B\x02|\x01I\x02[\s\S]+?\x01/I\x02|\x01BI\x02[\s\S]+?\x01/BI\x02|\*\*\*[^*]+?\*\*\*|\*\*[^*]+?\*\*|\*[^*]+?\*|`[^`]+?`)"
)


def md_inline_to_html_math(text: str) -> str:
    """Convert inline markdown/run tags to HTML while leaving LaTeX math ($...$, $$...$$) untouched."""
    out = []
    pos = 0
    for m in INLINE_MATH_MD_RE.finditer(text):
        if m.start() > pos:
            plain_seg = text[pos : m.start()].replace("<->", "↔").replace("=>", "⇒").replace("->", "→")
            out.append(html.escape(plain_seg))
        tok = m.group(0)
        if tok.startswith("$$") or tok.startswith("$"):
            clean_math = tok.replace("${}", "$").replace("$$ {}", "$$")
            out.append(html.escape(clean_math))
        elif tok.startswith("\x01BI\x02") and tok.endswith("\x01/BI\x02"):
            out.append(f"<strong><em>{md_inline_to_html_math(tok[4:-5])}</em></strong>")
        elif tok.startswith("\x01B\x02") and tok.endswith("\x01/B\x02"):
            out.append(f'<strong class="kw">{md_inline_to_html_math(tok[3:-4])}</strong>')
        elif tok.startswith("\x01I\x02") and tok.endswith("\x01/I\x02"):
            out.append(f"<em>{md_inline_to_html_math(tok[3:-4])}</em>")
        elif tok.startswith("***") and tok.endswith("***"):
            out.append(f"<strong><em>{md_inline_to_html_math(tok[3:-3])}</em></strong>")
        elif tok.startswith("**") and tok.endswith("**"):
            out.append(f'<strong class="kw">{md_inline_to_html_math(tok[2:-2])}</strong>')
        elif tok.startswith("*") and tok.endswith("*"):
            out.append(f"<em>{md_inline_to_html_math(tok[1:-1])}</em>")
        elif tok.startswith("`") and tok.endswith("`"):
            out.append(f"<code>{html.escape(tok[1:-1])}</code>")
        pos = m.end()
    if pos < len(text):
        plain_seg = text[pos:].replace("<->", "↔").replace("=>", "⇒").replace("->", "→")
        out.append(html.escape(plain_seg))
    return "".join(out)


def strip_md_keep_math(text: str) -> str:
    spans = []

    def _keep(m):
        spans.append(m.group(0))
        return f"@@M{len(spans)-1}@@"

    t = re.sub(r"\$\$[\s\S]+?\$\$|\$[^$]+?\$", _keep, text)
    t = re.sub(r"\x01/?(?:BI|B|I)\x02", "", t)
    t = re.sub(r"\*{1,3}([^*]+?)\*{1,3}", r"\1", t)
    t = t.replace("`", "")
    t = re.sub(r"@@M(\d+)@@", lambda m: spans[int(m.group(1))], t)
    return t.strip()


def extract_runs_as_md(p_el) -> str:
    """Extract paragraph runs with unambiguous bold/italic markers outside math spans."""
    raw_runs = []
    for r in p_el.findall("./w:r", NS):
        chunks = []
        for child in r:
            tag = child.tag.split("}")[-1]
            if tag == "t" and child.text:
                chunks.append(child.text)
            elif tag == "br":
                chunks.append("\n")
        t = "".join(chunks)
        if not t:
            continue
        rPr = r.find("w:rPr", NS)
        is_b = (
            rPr is not None
            and rPr.find("w:b", NS) is not None
            and rPr.find("w:b", NS).attrib.get(f"{{{NS['w']}}}val", "1") != "0"
        )
        is_i = (
            rPr is not None
            and rPr.find("w:i", NS) is not None
            and rPr.find("w:i", NS).attrib.get(f"{{{NS['w']}}}val", "1") != "0"
        )
        if raw_runs and raw_runs[-1][0] == is_b and raw_runs[-1][1] == is_i:
            raw_runs[-1][2] += t
        else:
            raw_runs.append([is_b, is_i, t])

    parts = []
    for is_b, is_i, t in raw_runs:
        if (is_b or is_i) and t.strip() and "$" not in t:
            lead = t[: len(t) - len(t.lstrip())]
            trail = t[len(t.rstrip()) :]
            core = t.strip()
            if is_b and is_i:
                parts.append(f"{lead}\x01BI\x02{core}\x01/BI\x02{trail}")
            elif is_b:
                parts.append(f"{lead}\x01B\x02{core}\x01/B\x02{trail}")
            else:
                parts.append(f"{lead}\x01I\x02{core}\x01/I\x02{trail}")
        else:
            parts.append(t)
    return "".join(parts).strip()


def split_flattened_bullets(text: str) -> list:
    """Split Pandoc-flattened inline bullets (`: - ...` or `$$ - ...`) outside math."""
    spans = []

    def _keep(m):
        spans.append(m.group(0))
        return f"@@MATH{len(spans)-1}@@"

    prot = re.sub(r"\$\$[\s\S]+?\$\$|\$[^$]+?\$", _keep, text)
    lines = []
    for raw_ln in prot.split("\n"):
        raw_ln = raw_ln.strip()
        if not raw_ln:
            continue
        if " - " in raw_ln and (
            re.search(r"[:.!?]\s+-\s+", raw_ln)
            or re.search(r"@@MATH\d+@@\s+-\s+", raw_ln)
            or re.search(r"\s+-\s+(?:\x01B|\*\*)", raw_ln)
        ):
            tmp = re.sub(r"([:.!?]|@@MATH\d+@@)\s+-\s+", r"\1\n- ", raw_ln)
            tmp = re.sub(r"\s+-\s+(?=\x01B|\*\*)", "\n- ", tmp)
            for sg in tmp.split("\n"):
                sg = sg.strip()
                if sg:
                    lines.append(sg)
        else:
            lines.append(raw_ln)

    # Also split inline numbered steps `1. **...** ... 2. **...**` if multiple in one line
    final_lines = []
    for ln in lines:
        if re.search(r":\s+1\.\s+", ln) and re.search(r"\s+2\.\s+", ln):
            tmp = re.sub(r"([:.!?;]|@@MATH\d+@@)\s+(?=\d+\.\s+)", r"\1\n", ln)
            for sg in tmp.split("\n"):
                sg = sg.strip()
                if sg:
                    final_lines.append(sg)
        else:
            final_lines.append(ln)

    restored = []
    for ln in final_lines:
        restored.append(re.sub(r"@@MATH(\d+)@@", lambda m: spans[int(m.group(1))], ln))
    return restored


def parse_docx_elements(docx_path: Path) -> list:
    """Return list of ('p', style, is_list, ilvl, md_text) and ('tbl', rows_md)."""
    with zipfile.ZipFile(docx_path) as z:
        tree = ET.fromstring(z.read("word/document.xml"))
    body = tree.find("w:body", NS)
    out = []
    for el in body:
        tag = el.tag.split("}")[-1]
        if tag == "p":
            pStyle_el = el.find(".//w:pPr/w:pStyle", NS)
            style = pStyle_el.attrib.get(f"{{{NS['w']}}}val", "") if pStyle_el is not None else ""
            numPr = el.find(".//w:pPr/w:numPr", NS)
            ilvl_el = el.find(".//w:pPr/w:numPr/w:ilvl", NS)
            ilvl = int(ilvl_el.attrib.get(f"{{{NS['w']}}}val", "0")) if ilvl_el is not None else 0
            md = extract_runs_as_md(el)
            if md:
                out.append(("p", style, numPr is not None, ilvl, md))
        elif tag == "tbl":
            rows = []
            for tr in el.findall(".//w:tr", NS):
                row = []
                for tc in tr.findall(".//w:tc", NS):
                    cell_mds = []
                    for p in tc.findall(".//w:p", NS):
                        pmd = extract_runs_as_md(p)
                        if pmd:
                            cell_mds.append(pmd)
                    row.append(" ".join(cell_mds))
                rows.append(row)
            out.append(("tbl", rows))
    return out


def render_matran_blocks_to_html(blocks: list) -> tuple[str, str]:
    """Render parsed docx blocks (sub-elements of a section) to (html, plain_lower)."""
    html_parts = []
    plain_parts = []
    i = 0
    n = len(blocks)

    def _is_callout(txt: str) -> bool:
        clean = strip_md_keep_math(txt).lstrip("> ").strip()
        return clean.startswith(
            (
                "CẢNH BÁO",
                "Chú ý",
                "Bẫy ",
                "Quy tắc ghi nhớ",
                "Quy tắc nhớ nhanh",
                "Lưu ý:",
                "Mẹo làm trắc nghiệm",
            )
        )

    while i < n:
        blk = blocks[i]
        if blk[0] == "tbl":
            rows = blk[1]
            if rows:
                hdr = rows[0]
                body = rows[1:]
                thtml = ['<div class="tbl-wrap"><table class="theory-table"><thead><tr>']
                for c in hdr:
                    thtml.append(f"<th>{md_inline_to_html_math(c)}</th>")
                    plain_parts.append(strip_md_keep_math(c))
                thtml.append("</tr></thead><tbody>")
                for r in body:
                    thtml.append("<tr>")
                    for ci in range(len(hdr)):
                        val = r[ci] if ci < len(r) else ""
                        thtml.append(f"<td>{md_inline_to_html_math(val)}</td>")
                        plain_parts.append(strip_md_keep_math(val))
                    thtml.append("</tr>")
                thtml.append("</tbody></table></div>")
                html_parts.append("".join(thtml))
            i += 1
            continue

        _, style, is_list, ilvl, md = blk
        plain_parts.append(strip_md_keep_math(md))

        if style == "Heading3":
            html_parts.append(f"<h4>{md_inline_to_html_math(md)}</h4>")
            i += 1
            continue
        if style == "Heading4":
            html_parts.append(f"<h5>{md_inline_to_html_math(md)}</h5>")
            i += 1
            continue

        # Collect consecutive native Word list items
        if is_list:
            items = []
            while i < n and blocks[i][0] == "p" and blocks[i][2]:
                _, _, _, lv, item_md = blocks[i]
                plain_parts.append(strip_md_keep_math(item_md))
                for sub_ln in split_flattened_bullets(item_md):
                    is_sub = lv > 0 or sub_ln.startswith("- ")
                    cleaned = re.sub(r"^-\s+", "", sub_ln).strip()
                    items.append((is_sub and lv > 0 or (sub_ln.startswith("- ") and len(split_flattened_bullets(item_md)) > 1), cleaned))
                i += 1
            html_parts.append('<ul class="theory-list">')
            for sub_flag, it in items:
                cls = ' class="sub-item"' if sub_flag else ""
                html_parts.append(f"<li{cls}>{md_inline_to_html_math(it)}</li>")
            html_parts.append("</ul>")
            continue

        # Regular paragraph (may contain flattened `- ` bullets or callout)
        split_lines = split_flattened_bullets(md)
        if len(split_lines) > 1 and any(x.startswith("- ") or re.match(r"^\d+\.\s+", x) for x in split_lines):
            list_buf = []

            def flush_list():
                if list_buf:
                    html_parts.append('<ul class="theory-list">')
                    for sub_f, txt in list_buf:
                        cls = ' class="sub-item"' if sub_f else ""
                        html_parts.append(f"<li{cls}>{md_inline_to_html_math(txt)}</li>")
                    html_parts.append("</ul>")
                    list_buf.clear()

            for sl in split_lines:
                if sl.startswith("- "):
                    list_buf.append((False, sl[2:].strip()))
                elif re.match(r"^\d+\.\s+", sl):
                    list_buf.append((False, sl))
                else:
                    flush_list()
                    if _is_callout(sl):
                        html_parts.append(f'<blockquote class="callout">{md_inline_to_html_math(sl)}</blockquote>')
                    else:
                        html_parts.append(f"<p>{md_inline_to_html_math(sl)}</p>")
            flush_list()
        elif _is_callout(md) or md.lstrip().startswith(">"):
            clean_q = re.sub(r"^>\s*", "", md.strip())
            html_parts.append(f'<blockquote class="callout">{md_inline_to_html_math(clean_q)}</blockquote>')
        else:
            html_parts.append(f"<p>{md_inline_to_html_math(md)}</p>")
        i += 1

    return "\n".join(html_parts), " ".join(plain_parts).lower()


def parse_matran_theory_and_flashcards(docx_path: Path) -> tuple[dict, list]:
    """Parse Tai_Lieu_On_Thi_NMLTMT.docx into (theory_by_ch, flashcards)."""
    elems = parse_docx_elements(docx_path)

    # Identify top-level Heading1 chapters:
    # 0 = Phần mở đầu, 1..7 = Chương 1..7, 8 = Phụ lục (12 Bẫy)
    ch_map = {}
    cur_ch = None
    cur_sec_title = None
    cur_sec_blocks = []
    raw_sections = []  # (ch, title, blocks)

    def flush_sec():
        if cur_ch is not None and cur_sec_title is not None and cur_sec_blocks:
            raw_sections.append((cur_ch, cur_sec_title, list(cur_sec_blocks)))
            cur_sec_blocks.clear()

    for el in elems:
        if el[0] == "p" and el[1] == "Heading1":
            txt = strip_md_keep_math(el[4])
            if txt.startswith("TÀI LIỆU ÔN THI"):
                continue
            flush_sec()
            if txt.startswith("PHẦN MỞ ĐẦU"):
                cur_ch = 0
                cur_sec_title = "Tổng quan & Quy ước ký hiệu"
            elif txt.startswith("PHỤ LỤC"):
                cur_ch = 8
                cur_sec_title = "Bảng tổng kết 12 “Bẫy mất điểm” cần rà soát"
            else:
                cm = re.match(r"^CHƯƠNG\s+(\d+)\.", txt)
                if cm:
                    cur_ch = int(cm.group(1))
                    cur_sec_title = txt
            continue

        if el[0] == "p" and el[1] == "Heading2":
            txt = strip_md_keep_math(el[4])
            if txt.startswith("Hệ Thống Lý Thuyết Cốt Lõi"):
                continue
            if cur_ch is not None:
                flush_sec()
                cur_sec_title = txt
            continue

        if cur_ch is not None:
            cur_sec_blocks.append(el)

    flush_sec()

    theory = {str(c): [] for c in range(0, 9)}
    for ch, title, blks in raw_sections:
        sec_html, sec_plain = render_matran_blocks_to_html(blks)
        subtopics = [
            strip_md_keep_math(b[4])
            for b in blks
            if b[0] == "p" and b[1] in ("Heading3", "Heading4")
        ]
        sec_id = f"mt_c{ch}_s{len(theory[str(ch)]) + 1}"
        theory[str(ch)].append(
            {
                "id": sec_id,
                "ch": ch,
                "title": title,
                "subtopics": subtopics,
                "html": sec_html,
                "plain": sec_plain,
            }
        )

    # Extract rich flashcards from raw_sections
    flashcards = extract_matran_flashcards(raw_sections)
    return theory, flashcards


def build_mt_card_back(core_md_list: list, kw_list: list = None, warn_list: list = None, ex_list: list = None) -> str:
    core_html = "".join(f"<p>{md_inline_to_html_math(x)}</p>" for x in core_md_list if x.strip())
    parts = [
        '<div class="fc-sec">'
        '<div class="fc-sec-lbl">Nội dung &amp; Công thức chuẩn</div>'
        f'<div class="fc-sec-body">{core_html}</div>'
        "</div>"
    ]
    if kw_list:
        chips = "".join(f'<span class="kw-chip">{md_inline_to_html_math(k)}</span>' for k in kw_list[:5])
        parts.append(
            '<div class="fc-sec">'
            '<div class="fc-sec-lbl">Từ khóa / Ký hiệu trọng tâm</div>'
            f'<div class="fc-kw-row">{chips}</div>'
            "</div>"
        )
    if warn_list:
        w_html = "".join(f"<p>{md_inline_to_html_math(x)}</p>" for x in warn_list if x.strip())
        parts.append(
            '<div class="fc-sec fc-sec-warn">'
            '<div class="fc-sec-lbl">Lưu ý / Bẫy dễ sai</div>'
            f'<div class="fc-sec-body">{w_html}</div>'
            "</div>"
        )
    if ex_list:
        e_html = "".join(f"<p>{md_inline_to_html_math(x)}</p>" for x in ex_list if x.strip())
        parts.append(
            '<div class="fc-sec fc-sec-ex">'
            '<div class="fc-sec-lbl">Ví dụ / Áp dụng nhanh</div>'
            f'<div class="fc-sec-body">{e_html}</div>'
            "</div>"
        )
    return "".join(parts)


def extract_matran_flashcards(raw_sections: list) -> list:
    CH_NAMES = {
        0: "Mở đầu: Quy ước & Ma trận đề",
        1: "Chương 1: Tập hợp và Ánh xạ",
        2: "Chương 2: Số phức",
        3: "Chương 3: Nhóm phép thế S_n",
        4: "Chương 4: Ma trận & Lũy thừa",
        5: "Chương 5: Định thức & Nghịch đảo",
        6: "Chương 6: Hệ phương trình tuyến tính",
        7: "Chương 7: GVR, Chéo hóa & Truy hồi",
        8: "12 Bẫy mất điểm cần rà soát",
    }
    cards = []
    seen = set()

    def add_card(ch: int, ctype: str, front_md: str, core: list, kws=None, warns=None, exs=None):
        f_clean = strip_md_keep_math(front_md).strip().lower()
        if not f_clean or f_clean in seen:
            return
        seen.add(f_clean)
        cards.append(
            {
                "id": f"mt_fc_c{ch}_{len(cards) + 1}",
                "ch": ch,
                "topic": CH_NAMES[ch],
                "type": ctype,
                "front": md_inline_to_html_math(front_md),
                "back": build_mt_card_back(core, kws, warns, exs),
            }
        )

    for ch, sec_title, blks in raw_sections:
        cur_h3 = ""
        i = 0
        while i < len(blks):
            blk = blks[i]
            if blk[0] == "tbl":
                rows = blk[1]
                if len(rows) > 1 and ch in (1, 2):
                    hdr = [strip_md_keep_math(c) for c in rows[0]]
                    if ch == 1 and "Loại ánh xạ" in hdr[0]:
                        for r in rows[1:]:
                            if len(r) >= 4:
                                add_card(
                                    1,
                                    "Công thức đếm ánh xạ",
                                    f"Công thức đếm số **{strip_md_keep_math(r[0])}** ($|X|=n,\\; |Y|=m$)?",
                                    [f"**Điều kiện tồn tại:** {r[1]}", f"**Số lượng:** {r[2]}"],
                                    kws=[strip_md_keep_math(r[0])],
                                    exs=[r[3]],
                                )
                    elif ch == 2 and "Cụm số phức" in hdr[0]:
                        for r in rows[1:]:
                            if len(r) >= 3:
                                add_card(
                                    2,
                                    "Tính nhẩm số phức",
                                    f"Lũy thừa & tính chất đặc biệt của cụm số phức {r[0]}?",
                                    [f"**Lũy thừa gọn:** {r[1]}", f"**Thương / Tính chất:** {r[2]}"],
                                    kws=[strip_md_keep_math(r[0])],
                                )
                i += 1
                continue

            _, style, is_list, ilvl, md = blk
            if style == "Heading3":
                cur_h3 = strip_md_keep_math(md)
                # If Heading3 is a Dạng X.Y or numbered subtopic with body following, gather its concise summary
                body_lines = []
                warns = []
                exs = []
                j = i + 1
                while j < len(blks) and blks[j][0] == "p" and blks[j][1] not in ("Heading3", "Heading4"):
                    txt = blks[j][4]
                    low = strip_md_keep_math(txt).lower()
                    if any(k in low for k in ("cảnh báo", "bẫy", "tuyệt đối không", "lưu ý")):
                        warns.append(txt)
                    elif any(k in low for k in ("ví dụ", "thay số:")):
                        exs.append(txt)
                    else:
                        body_lines.append(txt)
                    j += 1
                if cur_h3.startswith("Dạng ") and body_lines:
                    add_card(
                        ch,
                        "Phương pháp giải nhanh",
                        f"Phương pháp giải **{cur_h3}**?",
                        body_lines[:4],
                        warns=warns[:2],
                        exs=exs[:2],
                    )
                elif re.match(r"^\d+\.\s+", cur_h3) and body_lines and ch in (2, 3, 4, 5, 6, 7):
                    h3_clean = re.sub(r"^\d+\.\s+", "", cur_h3)
                    add_card(
                        ch,
                        "Lý thuyết cốt lõi",
                        f"Tóm tắt trọng tâm: **{h3_clean}**?",
                        body_lines[:4],
                        warns=warns[:2],
                        exs=exs[:2],
                    )
                i += 1
                continue

            if style == "Heading4":
                h4 = strip_md_keep_math(md)
                body_lines = []
                warns = []
                j = i + 1
                while j < len(blks) and blks[j][0] == "p" and blks[j][1] not in ("Heading3", "Heading4"):
                    txt = blks[j][4]
                    if "cảnh báo" in txt.lower() or "lưu ý" in txt.lower():
                        warns.append(txt)
                    else:
                        body_lines.append(txt)
                    j += 1
                if body_lines:
                    add_card(
                        ch,
                        "Kỹ thuật giải nhanh",
                        f"Nội dung **{h4}**?",
                        body_lines[:4],
                        warns=warns[:2],
                    )
                i += 1
                continue

            # Bold-headed list items or definitions (including terms containing inline $...$ like $I_n$ or $S_n$)
            plain_md = strip_md_keep_math(md.strip())
            if (md.strip().startswith(("\x01B\x02", "\x01BI\x02", "**")) or ch == 8) and ":" in plain_md[:100]:
                spans = []
                def _k(m):
                    spans.append(m.group(0))
                    return f"@@M{len(spans)-1}@@"
                prot_md = re.sub(r"\$\$[\s\S]+?\$\$|\$[^$]+?\$", _k, md.strip())
                if ":" in prot_md[:130]:
                    raw_head, raw_rest = prot_md.split(":", 1)
                    raw_head = re.sub(r"@@M(\d+)@@", lambda m: spans[int(m.group(1))], raw_head)
                    raw_rest = re.sub(r"@@M(\d+)@@", lambda m: spans[int(m.group(1))], raw_rest).strip()
                    # Clean orphaned closing tags left when the bold/italic span wrapped the colon
                    raw_rest = re.sub(r"^(?:\x01/(?:BI|B|I)\x02|\*{1,3})+\s*", "", raw_rest).strip()
                    term = strip_md_keep_math(raw_head).strip(" *:")
                    skip_prefixes = ("Ví dụ", "Bước ", "Trường hợp", "Nếu ", "Với cấp", "Tổng cộng", "Cách giải", "Dấu hiệu", "Mẹo ", "Lưu ý")
                    if (
                        (is_list or ch in (0, 8))
                        and 4 <= len(term) <= 95
                        and not any(term.startswith(sk) for sk in skip_prefixes)
                        and len(strip_md_keep_math(raw_rest)) >= 18
                    ):
                        if ch == 8:
                            add_card(
                                8,
                                "Bẫy mất điểm",
                                f"Tránh bẫy khi gặp **{term}**?",
                                [raw_rest],
                                kws=[term],
                            )
                        elif ch == 0:
                            add_card(
                                0,
                                "Quy ước ký hiệu HNUE",
                                f"Quy ước chuẩn HNUE cho **{term}**?",
                                [raw_rest],
                                kws=[term],
                            )
                        else:
                            ctype = "Công thức & Định lý" if "$" in raw_rest else "Khái niệm cốt lõi"
                            ctx = f" *({cur_h3})*" if cur_h3 else ""
                            add_card(
                                ch,
                                ctype,
                                f"Nêu nội dung / công thức: **{term}**{ctx}?",
                                [raw_rest],
                                kws=[term],
                            )
            i += 1

    return cards


def normalize_short_ans(raw: str) -> str:
    """Clean short-answer key from LaTeX wrapper like `$- 12$` -> `-12`."""
    s = raw.strip()
    if s.startswith("$") and s.endswith("$"):
        s = s[1:-1].strip()
    s = s.replace("−", "-").replace("–", "-")
    s = re.sub(r"-\s+", "-", s)
    s = re.sub(r"\s+", "", s)
    return s


def classify_matran_question(stem: str, opts_txt: str) -> int:
    st = stem.lower()
    full = (stem + " " + opts_txt).lower()
    if any(k in st for k in ("phép thế", "nghịch thế", "nhóm đối xứng", "chuyển trí", "s_{")):
        return 3
    if any(k in st for k in ("hệ phương trình", "hệ cramer", "thuần nhất", "nghiệm tổng quát", "vô số nghiệm", "vô nghiệm", "tầm thường")):
        return 6
    if any(k in st for k in ("giá trị riêng", "véctơ riêng", "chéo hóa", "đa thức đặc trưng", "truy hồi", "dãy số thực", "p_{a}", "diag", r"giới hạn \lim")) or (
        r"\det" in st and ("2025" in st or "2026" in st or "a^{3}" in st or "a^{2" in st)
    ):
        return 7
    if any(k in st for k in ("số phức", "nghiệm phức", "phần ảo", "phần thực", "acgumen", "môđun", "liên hợp", "de moivre", "mặt phẳng tọa độ oxy", "tọa vị", r"\overline{z}", r"i \right)^{")):
        return 2
    if any(k in st for k in ("ánh xạ", "tạo ảnh", "song ánh", "đơn ánh", "toàn ánh", "descartes", "hiệu đối xứng", "tập con", "hai tập hợp", "ba tập hợp")) or (
        "tập hợp" in st and "tham số" not in st and "ma trận" not in st
    ):
        return 1
    if any(k in st for k in ("lũy thừa", "a^{n}", "hạng của", r"\mathrm{rank}", "vết", r"\mathrm{tr}", "cỡ của", "có cỡ", "(a + b)", "b = a - a^{t}", "a^{t}a", "c_{11}")):
        return 4
    if any(k in full for k in ("định thức", "nghịch đảo", "a^{- 1}", "a^{-1}", "x^{- 1}", "phụ đại số", "phương trình ma trận", "vmatrix", "khả nghịch", r"\det(", "gauss–jordan", "gauss-jordan", "biến đổi sơ cấp")):
        return 5
    if "ma trận" in full:
        return 4
    return 4


def _balance_tags(s: str) -> str:
    for tag in ("BI", "B", "I"):
        open_t = f"\x01{tag}\x02"
        close_t = f"\x01/{tag}\x02"
        while s.count(close_t) > s.count(open_t):
            s = open_t + s
        while s.count(open_t) > s.count(close_t):
            s = s + close_t
    return s


def _strip_prefix_keep_balanced(ln: str) -> str:
    """Split at first colon and fix unbalanced closing \x01/I\x02 / \x01/BI\x02 if whole line was wrapped."""
    if ":" not in ln:
        return ""
    _, rest = ln.split(":", 1)
    rest = re.sub(r"^(?:\x01/(?:BI|B|I)\x02)+\s*", "", rest).strip()
    return _balance_tags(rest)


def parse_matran_exams(docx_path: Path) -> tuple[list, list]:
    """Parse Bo_05_De_Thi_Thu_Ma_Tran.docx into (exams, bank_questions)."""
    elems = parse_docx_elements(docx_path)

    exam_starts = [
        i for i, b in enumerate(elems)
        if b[0] == "tbl" and len(b[1]) == 1 and "ĐỀ THI THỬ SỐ" in " ".join(b[1][0])
    ]
    ans_table_start = next(
        i for i, b in enumerate(elems)
        if b[0] == "p" and "BẢNG ĐÁP ÁN" in strip_md_keep_math(b[4])
    )
    sol_start = next(
        i for i, b in enumerate(elems)
        if b[0] == "p" and "ĐÁP ÁN CHI TIẾT VÀ MẸO" in strip_md_keep_math(b[4])
    )

    # 1. Answer tables
    ans_tables = {}
    cur_ex = None
    for b in elems[ans_table_start:sol_start]:
        if b[0] == "p":
            m = re.search(r"Đáp án\s*[—–-]\s*Đề thi thử số\s*(\d+)", strip_md_keep_math(b[4]))
            if m:
                cur_ex = int(m.group(1))
        elif b[0] == "tbl" and cur_ex is not None and len(b[1]) > 2:
            d = {}
            for r in b[1][1:]:
                for ci in range(0, len(r), 2):
                    q_s = strip_md_keep_math(r[ci])
                    if q_s.isdigit():
                        d[int(q_s)] = strip_md_keep_math(r[ci + 1])
            ans_tables[cur_ex] = d
            cur_ex = None

    # 2. Detailed solutions per exam
    sol_heads = [
        i for i in range(sol_start, len(elems))
        if elems[i][0] == "p" and "ĐÁP ÁN CHI TIẾT — ĐỀ THI THỬ SỐ" in strip_md_keep_math(elems[i][4])
    ]
    solutions_by_exam = {}
    for ex_idx, sh in enumerate(sol_heads, 1):
        send = sol_heads[ex_idx] if ex_idx < len(sol_heads) else len(elems)
        sub = [b[4] for b in elems[sh + 1 : send] if b[0] == "p"]
        c_starts = [j for j, t in enumerate(sub) if re.match(r"^Câu\s+\d+\s*[—–-]", strip_md_keep_math(t))]
        smap = {}
        for ci, cs in enumerate(c_starts):
            ce = c_starts[ci + 1] if ci + 1 < len(c_starts) else len(sub)
            qno = int(re.match(r"^Câu\s+(\d+)", strip_md_keep_math(sub[cs])).group(1))
            sol_lines = []
            tip_lines = []
            in_tip = False
            for ln in sub[cs + 1 : ce]:
                plain_ln = strip_md_keep_math(ln)
                if re.match(r"^[-•]?\s*Mẹo tính tay nhanh", plain_ln):
                    in_tip = True
                    cleaned = _strip_prefix_keep_balanced(ln)
                    if cleaned:
                        tip_lines.append(cleaned)
                elif re.match(r"^[-•]?\s*Lời giải", plain_ln):
                    in_tip = False
                    cleaned = _strip_prefix_keep_balanced(ln)
                    if cleaned:
                        sol_lines.append(cleaned)
                else:
                    if in_tip:
                        tip_lines.append(ln)
                    else:
                        sol_lines.append(ln)
            smap[qno] = {
                "why_right": "<br>".join(md_inline_to_html_math(x) for x in sol_lines),
                "tip": "<br>".join(md_inline_to_html_math(x) for x in tip_lines),
            }
        solutions_by_exam[ex_idx] = smap

    # 3. Parse all 5 exams
    exams = []
    bank = []
    for ex_idx, st in enumerate(exam_starts, 1):
        end = exam_starts[ex_idx] if ex_idx < len(exam_starts) else ans_table_start
        sub = [b[4] for b in elems[st + 1 : end] if b[0] == "p" and strip_md_keep_math(b[4]) != "-HẾT-"]
        q_starts = [j for j, t in enumerate(sub) if re.match(r"^Câu\s+\d+\.", strip_md_keep_math(t))]
        qs = []
        for qi, qs_idx in enumerate(q_starts):
            qe_idx = q_starts[qi + 1] if qi + 1 < len(q_starts) else len(sub)
            qlines = sub[qs_idx:qe_idx]
            head_plain = strip_md_keep_math(qlines[0])
            qm = re.match(r"^Câu\s+(\d+)\.\s*(.*)", head_plain)
            qno = int(qm.group(1))
            # Keep formatting of stem after "Câu N."
            first_rest = re.sub(r"^(?:\x01/?(?:BI|B|I)\x02|\s)*Câu\s+\d+\.(?:\x01/?(?:BI|B|I)\x02|\s)*", "", qlines[0]).strip()
            first_rest = _balance_tags(re.sub(r"^(?:\x01/(?:BI|B|I)\x02)+\s*", "", first_rest))
            stem_parts = [first_rest] if first_rest else []
            opts = {}
            for ln in qlines[1:]:
                ln_plain = strip_md_keep_math(ln)
                om = re.match(r"^([ABCD])\.\s+(.*)", ln_plain)
                if om:
                    opt_val = re.sub(r"^(?:\x01/?(?:BI|B|I)\x02|\s)*[ABCD]\.(?:\x01/?(?:BI|B|I)\x02|\s)*", "", ln).strip()
                    opt_val = _balance_tags(re.sub(r"^(?:\x01/(?:BI|B|I)\x02)+\s*", "", opt_val))
                    opts[om.group(1)] = opt_val
                else:
                    stem_parts.append(ln.strip())

            stem_md = "\n".join(stem_parts)
            is_mcq = len(opts) == 4
            q_type = "mcq" if is_mcq else "short"
            ans_raw = ans_tables[ex_idx][qno]
            ans_val = ans_raw.strip() if is_mcq else normalize_short_ans(ans_raw)
            ch = classify_matran_question(stem_md, " ".join(opts.values()))
            sol_info = solutions_by_exam[ex_idx].get(qno, {"why_right": "", "tip": ""})

            q_html = "<br>".join(md_inline_to_html_math(p) for p in stem_parts)
            q_obj = {
                "id": f"mt_e{ex_idx}_q{qno}",
                "exam": ex_idx,
                "num": qno,
                "ch": ch,
                "type": q_type,
                "pts": 0.25 if is_mcq else 0.5,
                "lvl": "TN" if is_mcq else "TLN",
                "q": q_html,
                "q_plain": strip_md_keep_math(" ".join(stem_parts)),
                "opts": {k: md_inline_to_html_math(v) for k, v in opts.items()} if is_mcq else {},
                "ans": ans_val,
                "ans_display": ans_raw,
                "why_right": sol_info["why_right"],
                "why_wrong": sol_info["tip"],
                "logic": "",
            }
            qs.append(q_obj)
            bank.append(dict(q_obj))

        exams.append(
            {
                "exam": ex_idx,
                "title": f"Đề thi thử số {ex_idx:02d}",
                "questions": qs,
            }
        )

    return exams, bank




# =============================================================================
# 4. TEMPLATE HTML/CSS/JS THỐNG NHẤT FONT HỆ THỐNG (100% SVG – 0 EMOJI)
# =============================================================================
HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="vi" data-theme="light" data-subject="triet">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0, viewport-fit=cover">
<title>Ôn Thi K76 HNUE | Triết học Mác – Lênin &amp; Nhập môn Lý thuyết Ma trận</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Be+Vietnam+Pro:ital,wght@0,400;0,500;0,600;0,700;0,800;1,400&family=JetBrains+Mono:wght@500;700&display=swap" rel="stylesheet">
<style>
__KATEX_CSS__
</style>
<style>
:root {
  --bg: #F6F7F9;
  --surface: #FFFFFF;
  --surface-glass: rgba(255, 255, 255, 0.88);
  --surface-2: #F1F5F9;
  --text: #111827;
  --text-muted: #4B5563;
  --border: #E5E7EB;
  --border-strong: #CBD5E1;
  --primary: #1D4ED8;
  --primary-hover: #1E40AF;
  --primary-soft: #EFF6FF;
  --primary-glow: rgba(29, 78, 216, 0.22);
  --accent: #0F766E;
  --accent-soft: #F0FDFA;
  --success: #15803D;
  --success-bg: #DCFCE7;
  --danger: #B91C1C;
  --danger-bg: #FEE2E2;
  --warn: #B45309;
  --warn-bg: #FEF3C7;
  --flag: #D97706;
  --flag-bg: #FFFBEB;
  --kw-color: #1E3A8A;
  --shadow-sm: 0 1px 3px rgba(17, 24, 39, 0.06), 0 1px 2px rgba(17, 24, 39, 0.04);
  --shadow-md: 0 6px 20px rgba(17, 24, 39, 0.08);
  --shadow-lg: 0 14px 34px rgba(17, 24, 39, 0.12);
  --radius: 13px;
  --ease: cubic-bezier(.22, 1, .36, 1);
  --font-sans: 'Be Vietnam Pro', system-ui, -apple-system, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif;
  --theory-size: 0.97rem;
}
[data-theme="dark"] {
  --bg: #0B1120;
  --surface: #111827;
  --surface-glass: rgba(17, 24, 39, 0.88);
  --surface-2: #1E293B;
  --text: #F1F5F9;
  --text-muted: #94A3B8;
  --border: #1F2937;
  --border-strong: #334155;
  --primary: #3B82F6;
  --primary-hover: #60A5FA;
  --primary-soft: rgba(59, 130, 246, 0.15);
  --primary-glow: rgba(59, 130, 246, 0.30);
  --accent: #2DD4BF;
  --accent-soft: rgba(45, 212, 191, 0.12);
  --success: #4ADE80;
  --success-bg: rgba(34, 197, 94, 0.14);
  --danger: #F87171;
  --danger-bg: rgba(239, 68, 68, 0.15);
  --warn: #FBBF24;
  --warn-bg: rgba(245, 158, 11, 0.15);
  --flag: #F59E0B;
  --flag-bg: rgba(245, 158, 11, 0.14);
  --kw-color: #93C5FD;
  --shadow-sm: 0 1px 3px rgba(0, 0, 0, 0.35);
  --shadow-md: 0 8px 24px rgba(0, 0, 0, 0.45);
  --shadow-lg: 0 16px 40px rgba(0, 0, 0, 0.55);
}

* { box-sizing: border-box; }
html { scroll-behavior: smooth; }
body {
  margin: 0;
  font-family: var(--font-sans);
  background: var(--bg);
  color: var(--text);
  line-height: 1.62;
  -webkit-font-smoothing: antialiased;
  transition: background-color .25s var(--ease), color .25s var(--ease);
}
button, select, input { font-family: var(--font-sans); }
.ico { display: inline-block; vertical-align: middle; flex-shrink: 0; transition: transform .2s var(--ease); }

/* Button Ripple Animation */
.ripple-wave {
  position: absolute; border-radius: 50%; transform: scale(0);
  background: rgba(255, 255, 255, 0.35); pointer-events: none;
  animation: rippleAnim .55s ease-out forwards;
}
.btn:not(.btn-primary):not(.btn-success):not(.btn-danger):not(.btn-warn) .ripple-wave,
.pill:not(.active) .ripple-wave,
.nav-btn:not(.active) .ripple-wave,
.opt-btn .ripple-wave {
  background: rgba(29, 78, 216, 0.14);
}
@keyframes rippleAnim {
  to { transform: scale(3.2); opacity: 0; }
}

/* Top Reading Scroll Progress Bar */
.scroll-prog {
  position: fixed; top: 0; left: 0; height: 3px; width: 0%; z-index: 200;
  background: linear-gradient(90deg, var(--primary), var(--accent));
  transition: width .1s linear;
}

/* Sticky Top Navbar */
.navbar {
  position: sticky; top: 0; z-index: 100;
  background: var(--surface-glass);
  backdrop-filter: blur(12px); -webkit-backdrop-filter: blur(12px);
  border-bottom: 1px solid var(--border);
  box-shadow: var(--shadow-sm);
}
.nav-inner {
  max-width: 1280px; margin: 0 auto; padding: 10px 18px;
  display: flex; align-items: center; justify-content: space-between; gap: 12px; flex-wrap: wrap;
}
.brand {
  display: flex; align-items: center; gap: 10px;
  font-weight: 800; font-size: 1.02rem; color: var(--text); letter-spacing: -0.015em;
}
.brand-icon {
  width: 35px; height: 35px; border-radius: 10px;
  background: linear-gradient(135deg, var(--primary), var(--accent)); color: #FFFFFF;
  display: inline-flex; align-items: center; justify-content: center;
  box-shadow: 0 3px 10px var(--primary-glow);
}
.nav-tabs {
  display: flex; gap: 4px; flex-wrap: wrap;
  background: var(--surface-2); padding: 4px; border-radius: 11px; border: 1px solid var(--border-strong);
}
.nav-btn {
  position: relative; overflow: hidden;
  display: inline-flex; align-items: center; gap: 7px;
  border: 1.5px solid transparent; background: transparent; color: var(--text-muted);
  padding: 7px 13px; border-radius: 8px; font-weight: 600; font-size: 0.86rem;
  cursor: pointer; transition: all .18s var(--ease);
}
.nav-btn:hover { color: var(--text); background: rgba(128, 128, 128, 0.08); border-color: var(--border); }
.nav-btn.active {
  background: var(--surface); color: var(--primary); border-color: var(--border-strong);
  box-shadow: var(--shadow-sm);
}
.nav-btn:active { transform: scale(0.96); }
.nav-btn:focus-visible { outline: 2px solid var(--primary); outline-offset: 2px; }
.theme-btn {
  position: relative; overflow: hidden;
  display: inline-flex; align-items: center; gap: 7px;
  border: 1.5px solid var(--border-strong); background: var(--surface); color: var(--text);
  padding: 7px 13px; border-radius: 9px; cursor: pointer; font-weight: 600; font-size: 0.84rem;
  box-shadow: var(--shadow-sm); transition: all .18s var(--ease);
}
.theme-btn:hover { background: var(--surface-2); border-color: var(--primary); color: var(--primary); transform: translateY(-1px); box-shadow: var(--shadow-md); }
.theme-btn:active { transform: translateY(1px) scale(0.96); }
.theme-btn:focus-visible { outline: 2px solid var(--primary); outline-offset: 2px; }

/* Container & Modules */
.container { max-width: 1280px; margin: 0 auto; padding: 22px 18px 60px; }
.module { display: none; }
.module.active { display: block; animation: slideFadeIn .26s var(--ease); }
@keyframes slideFadeIn {
  from { opacity: 0; transform: translateY(8px); }
  to { opacity: 1; transform: translateY(0); }
}

/* Cards & Grids */
.card {
  background: var(--surface); border: 1px solid var(--border);
  border-radius: var(--radius); padding: 18px 20px; box-shadow: var(--shadow-sm);
  margin-bottom: 16px; transition: border-color .2s var(--ease), box-shadow .2s var(--ease), transform .2s var(--ease);
}
.stat-card:hover { transform: translateY(-2px); box-shadow: var(--shadow-md); border-color: var(--border-strong); }

.hero-banner {
  position: relative; overflow: hidden;
  background: linear-gradient(135deg, var(--primary-soft) 0%, var(--accent-soft) 100%);
  border: 1px solid var(--border-strong); border-radius: 16px;
  padding: 22px 26px; margin-bottom: 18px; box-shadow: var(--shadow-sm);
  display: flex; justify-content: space-between; align-items: center; gap: 20px; flex-wrap: wrap;
}
.hero-left { display: flex; align-items: center; gap: 18px; flex-wrap: wrap; }
.ring-wrap { position: relative; width: 72px; height: 72px; flex-shrink: 0; }
.ring-svg { transform: rotate(-90deg); width: 72px; height: 72px; }
.ring-bg { fill: none; stroke: var(--border-strong); stroke-width: 6; opacity: 0.45; }
.ring-fg { fill: none; stroke: var(--primary); stroke-width: 6; stroke-linecap: round; transition: stroke-dashoffset .6s var(--ease); }
.ring-txt {
  position: absolute; inset: 0; display: flex; align-items: center; justify-content: center;
  font-weight: 800; font-size: 0.92rem; color: var(--primary);
}
.hero-title { font-size: 1.28rem; font-weight: 800; color: var(--text); margin: 0 0 4px; letter-spacing: -0.01em; }
.hero-sub { font-size: 0.89rem; color: var(--text-muted); margin: 0; }
.hero-actions { display: flex; gap: 9px; flex-wrap: wrap; }

.grid-4 { display: grid; grid-template-columns: repeat(4, 1fr); gap: 14px; }
.grid-2 { display: grid; grid-template-columns: repeat(2, 1fr); gap: 16px; }
@media (max-width: 960px) {
  .grid-4 { grid-template-columns: repeat(2, 1fr); }
  .grid-2 { grid-template-columns: 1fr; }
}
@media (max-width: 580px) {
  .grid-4 { grid-template-columns: 1fr; }
}

.stat-top { display: flex; justify-content: space-between; align-items: center; margin-bottom: 6px; }
.stat-label { font-size: 0.75rem; font-weight: 700; color: var(--text-muted); text-transform: uppercase; letter-spacing: .04em; }
.stat-ico {
  width: 34px; height: 34px; border-radius: 9px; display: inline-flex; align-items: center; justify-content: center;
  background: var(--primary-soft); color: var(--primary);
}
.stat-ico.teal { background: var(--accent-soft); color: var(--accent); }
.stat-ico.red { background: var(--danger-bg); color: var(--danger); }
.stat-val { font-size: 1.7rem; font-weight: 800; color: var(--text); margin: 2px 0; }
.stat-sub { font-size: 0.83rem; color: var(--text-muted); }

/* Progress Bars */
.prog-bar {
  width: 100%; height: 8px; background: var(--surface-2);
  border-radius: 99px; overflow: hidden; margin: 6px 0;
}
.prog-fill { height: 100%; background: var(--primary); border-radius: 99px; transition: width .4s var(--ease); }
.prog-fill.teal { background: var(--accent); }

.seg-bar {
  display: flex; width: 100%; height: 9px; background: var(--surface-2);
  border-radius: 99px; overflow: hidden; margin: 12px 0 5px;
}
.seg-easy { background: var(--success); transition: width .4s var(--ease); }
.seg-good { background: var(--warn); transition: width .4s var(--ease); }
.seg-again { background: var(--danger); transition: width .4s var(--ease); }

/* Tactile Buttons & Pills (Crisp 1.5px Borders & Effects) */
.btn {
  position: relative; overflow: hidden;
  display: inline-flex; align-items: center; justify-content: center; gap: 6px;
  border: 1.5px solid var(--border-strong); background: var(--surface); color: var(--text);
  padding: 8px 15px; border-radius: 9px; font-weight: 600; font-size: 0.87rem;
  cursor: pointer; box-shadow: var(--shadow-sm);
  transition: transform .16s var(--ease), box-shadow .16s var(--ease), background-color .16s var(--ease), border-color .16s var(--ease), color .16s var(--ease);
}
.btn:hover:not(:disabled) {
  background: var(--surface-2); border-color: var(--primary); color: var(--primary);
  transform: translateY(-1.5px); box-shadow: var(--shadow-md);
}
.btn:active:not(:disabled) {
  transform: translateY(1px) scale(0.97);
  box-shadow: inset 0 2px 4px rgba(0, 0, 0, 0.10);
}
.btn:focus-visible { outline: 2px solid var(--primary); outline-offset: 2px; }
.btn:disabled { opacity: 0.48; cursor: not-allowed; }
.btn-primary {
  background: var(--primary); color: #FFFFFF; border-color: #1E40AF;
  box-shadow: 0 2px 6px var(--primary-glow);
}
.btn-primary:hover:not(:disabled), .btn-primary:active:not(:disabled) {
  background: var(--primary-hover); border-color: #1E3A8A; color: #FFFFFF;
  box-shadow: 0 6px 16px var(--primary-glow);
}
.btn-success { background: var(--success); color: #FFFFFF; border-color: #166534; }
.btn-success:hover:not(:disabled), .btn-success:active:not(:disabled) {
  background: var(--success); filter: brightness(1.06); border-color: #14532D; color: #FFFFFF;
  box-shadow: 0 6px 16px rgba(21, 128, 61, 0.28);
}
.btn-danger { background: var(--danger); color: #FFFFFF; border-color: #991B1B; }
.btn-danger:hover:not(:disabled), .btn-danger:active:not(:disabled) {
  background: var(--danger); filter: brightness(1.06); border-color: #7F1D1D; color: #FFFFFF;
  box-shadow: 0 6px 16px rgba(185, 28, 28, 0.28);
}
.btn-warn { background: var(--warn); color: #FFFFFF; border-color: #92400E; }
.btn-warn:hover:not(:disabled), .btn-warn:active:not(:disabled) {
  background: var(--warn); filter: brightness(1.06); border-color: #78350F; color: #FFFFFF;
  box-shadow: 0 6px 16px rgba(180, 83, 9, 0.28);
}
.btn-sm { padding: 5px 11px; font-size: 0.81rem; border-radius: 8px; }
.btn:hover:not(:disabled) .ico-slide-r { transform: translateX(2.5px); }

.pill-row { display: flex; gap: 8px; flex-wrap: wrap; align-items: center; }
.pill {
  position: relative; overflow: hidden;
  display: inline-flex; align-items: center; gap: 6px;
  padding: 6px 13px; border-radius: 99px; border: 1.5px solid var(--border-strong);
  background: var(--surface); color: var(--text-muted); font-weight: 600; font-size: 0.83rem;
  cursor: pointer; box-shadow: var(--shadow-sm);
  transition: all .18s var(--ease);
}
.pill:hover { color: var(--primary); border-color: var(--primary); background: var(--primary-soft); transform: translateY(-1px); }
.pill:active { transform: translateY(1px) scale(0.96); }
.pill:focus-visible { outline: 2px solid var(--primary); outline-offset: 2px; }
.pill.active, .pill.active:hover {
  background: var(--primary); color: #FFFFFF; border-color: #1E40AF;
  box-shadow: 0 3px 10px var(--primary-glow);
}

/* Theory Layout & Collapsible Sidebar */
.theory-layout { display: grid; grid-template-columns: 300px 1fr; gap: 18px; align-items: start; }
.sidebar-toggle-bar { display: none; margin-bottom: 12px; gap: 8px; }
@media (max-width: 920px) {
  .theory-layout { grid-template-columns: 1fr; }
  .sidebar-toggle-bar { display: flex; }
  .theory-sidebar.collapsed { display: none; }
  .theory-sidebar { position: static; max-height: none; }
}
@media (min-width: 921px) {
  .theory-sidebar { position: sticky; top: 76px; max-height: calc(100vh - 96px); overflow-y: auto; }
}
.search-wrap { position: relative; }
.search-ico {
  position: absolute; left: 11px; top: 50%; transform: translateY(-50%);
  color: var(--text-muted); pointer-events: none; display: inline-flex;
}
.search-box {
  width: 100%; padding: 9px 12px 9px 36px; border: 1.5px solid var(--border-strong);
  border-radius: 9px; background: var(--surface-2); color: var(--text); font-size: 0.88rem;
  outline: none; transition: border-color .16s, background .16s, box-shadow .16s;
}
.search-box:focus { border-color: var(--primary); background: var(--surface); box-shadow: 0 0 0 3px var(--primary-soft); }

.outline-item {
  display: flex; align-items: flex-start; justify-content: space-between; gap: 6px; width: 100%; text-align: left;
  border: 1px solid transparent; border-left: 3px solid transparent; background: transparent;
  padding: 7px 9px; border-radius: 8px; color: var(--text-muted); font-size: 0.83rem;
  font-weight: 600; cursor: pointer; margin-bottom: 3px; line-height: 1.38;
  transition: all .15s var(--ease);
}
.outline-item-left { display: flex; align-items: flex-start; gap: 6px; min-width: 0; }
.outline-item-left span {
  display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden;
}
.outline-item:hover { background: var(--surface-2); color: var(--text); transform: translateX(2px); }
.outline-item.active {
  background: var(--primary-soft); color: var(--primary);
  border-color: rgba(29, 78, 216, 0.16); border-left-color: var(--primary);
}
.outline-done-ico { color: var(--success); margin-top: 2px; }

/* Unified System Font Typography for Theory */
.theory-toolbar {
  display: flex; justify-content: space-between; align-items: center; gap: 10px;
  flex-wrap: wrap; margin-bottom: 12px; padding: 10px 15px;
  background: var(--surface); border: 1px solid var(--border); border-radius: var(--radius);
  box-shadow: var(--shadow-sm);
}
.theory-sec {
  font-family: var(--font-sans); font-size: var(--theory-size); line-height: 1.68;
}
.theory-sec-hdr {
  display: flex; justify-content: space-between; align-items: flex-start; gap: 12px;
  border-bottom: 1px solid var(--border); padding-bottom: 10px; margin-bottom: 14px; flex-wrap: wrap;
}
.theory-sec h3 { color: var(--primary); font-size: 1.14rem; font-weight: 800; margin: 0; }
.theory-sec h4 { color: var(--text); font-size: 1.02rem; font-weight: 700; margin: 18px 0 6px; }
.theory-sec h5 { color: var(--accent); font-size: 0.94rem; font-weight: 700; margin: 14px 0 4px; }
.theory-sec p { max-width: 78ch; margin: 6px 0 10px; }
.kw { color: var(--kw-color); font-weight: 700; }
.callout {
  margin: 12px 0; padding: 12px 16px; border-left: 3px solid var(--accent);
  background: var(--accent-soft); border-radius: 0 9px 9px 0; font-size: 0.94rem; max-width: 78ch;
}
.theory-list { padding-left: 20px; margin: 8px 0; max-width: 78ch; }
.theory-list li { margin-bottom: 6px; }
.theory-list li.sub-item { margin-left: 18px; list-style-type: circle; color: var(--text-muted); }
.tbl-wrap { overflow-x: auto; margin: 14px 0; }
.theory-table { width: 100%; border-collapse: collapse; font-size: 0.87rem; line-height: 1.5; }
.theory-table th, .theory-table td { border: 1px solid var(--border-strong); padding: 9px 11px; vertical-align: top; }
.theory-table th { background: var(--primary); color: #FFFFFF; text-align: left; font-weight: 700; }
.theory-table tr:nth-child(even) td { background: var(--surface-2); }
.theory-table tbody tr:hover td { background: var(--primary-soft); transition: background .12s; }
mark.hl { background: #FDE047; color: #111827; padding: 0 3px; border-radius: 3px; }
.btn-read.done, .btn-read.done:hover:not(:disabled), .btn-read.done:active:not(:disabled) { background: var(--success-bg); color: var(--success); border-color: var(--success); }

/* Flashcard (Anki / Quizlet style) */
.fc-stage { max-width: 820px; margin: 0 auto; perspective: 1400px; }
.fc-card {
  position: relative; width: 100%; min-height: 405px; cursor: pointer;
  transform-style: preserve-3d; transition: transform 0.52s cubic-bezier(.22, 1, .36, 1);
}
.fc-card.flipped { transform: rotateY(180deg); }
.fc-face {
  position: absolute; inset: 0; backface-visibility: hidden;
  background: var(--surface); border: 1.5px solid var(--border-strong); border-radius: 16px;
  padding: 24px 28px; box-shadow: var(--shadow-md);
  display: flex; flex-direction: column; justify-content: space-between;
  overflow-y: auto; transition: border-color .2s, box-shadow .2s;
}
.fc-card:hover .fc-face { box-shadow: var(--shadow-lg); border-color: var(--primary); }
.fc-face.back { transform: rotateY(180deg); border-color: var(--primary); }
.fc-meta { display: flex; justify-content: space-between; align-items: center; gap: 8px; flex-wrap: wrap; }
.badge {
  display: inline-flex; align-items: center; gap: 4px;
  padding: 3px 10px; border-radius: 99px; font-size: 0.76rem; font-weight: 700;
  background: var(--primary-soft); color: var(--primary);
}
.badge.teal { background: var(--accent-soft); color: var(--accent); }
.badge.nb { background: #DBEAFE; color: #1E40AF; }
.badge.th { background: #FEF3C7; color: #92400E; }
.badge.vd { background: #EDE9FE; color: #5B21B6; }
[data-theme="dark"] .badge.nb { background: rgba(59,130,246,0.2); color: #93C5FD; }
[data-theme="dark"] .badge.th { background: rgba(245,158,11,0.2); color: #FCD34D; }
[data-theme="dark"] .badge.vd { background: rgba(139,92,246,0.22); color: #DDD6FE; }
.fc-front-text {
  font-family: var(--font-sans); font-size: 1.18rem; font-weight: 600;
  text-align: center; margin: auto 0; padding: 14px 8px; line-height: 1.55;
}
.fc-back-text { font-family: var(--font-sans); font-size: 0.92rem; margin: 12px 0; display: flex; flex-direction: column; gap: 10px; }
.fc-sec { padding: 10px 13px; border-radius: 9px; background: var(--surface-2); border: 1px solid var(--border); }
.fc-sec-warn { background: var(--warn-bg); border-color: rgba(180, 83, 9, 0.25); }
.fc-sec-ex { background: var(--accent-soft); border-color: rgba(15, 118, 110, 0.25); }
.fc-sec-lbl {
  font-size: 0.74rem; font-weight: 800; text-transform: uppercase;
  letter-spacing: 0.04em; color: var(--text-muted); margin-bottom: 4px;
}
.fc-sec-warn .fc-sec-lbl { color: var(--warn); }
.fc-sec-ex .fc-sec-lbl { color: var(--accent); }
.fc-sec-body { font-family: var(--font-sans); font-size: 0.92rem; line-height: 1.58; }
.fc-sec-body p { margin: 0 0 4px; }
.fc-sec-body p:last-child { margin-bottom: 0; }
.fc-kw-row { display: flex; flex-wrap: wrap; gap: 6px; }
.kw-chip {
  font-size: 0.79rem; font-weight: 600; padding: 2px 9px; border-radius: 6px;
  background: var(--surface); border: 1px solid var(--border-strong); color: var(--primary);
}
.fc-controls { display: flex; justify-content: center; gap: 9px; flex-wrap: wrap; margin-top: 16px; }

/* MCQ Cards & Tactile Options */
.q-card {
  border: 1px solid var(--border); border-radius: var(--radius);
  padding: 18px 20px; margin-bottom: 14px; background: var(--surface); box-shadow: var(--shadow-sm);
  animation: slideFadeIn .2s var(--ease);
}
.q-head { display: flex; justify-content: space-between; align-items: center; gap: 8px; margin-bottom: 10px; flex-wrap: wrap; }
.q-stem { font-weight: 600; font-size: 0.99rem; margin-bottom: 13px; line-height: 1.58; }
.opt-list { display: flex; flex-direction: column; gap: 8px; }
.opt-btn {
  position: relative; overflow: hidden;
  display: flex; align-items: flex-start; gap: 11px; text-align: left; width: 100%;
  padding: 11px 14px; border: 1.5px solid var(--border-strong); border-radius: 10px;
  background: var(--surface); color: var(--text); cursor: pointer; font-size: 0.93rem;
  box-shadow: var(--shadow-sm);
  transition: transform .14s var(--ease), border-color .14s var(--ease), background-color .14s var(--ease), box-shadow .14s var(--ease);
}
.opt-btn:hover:not(:disabled) {
  border-color: var(--primary); background: var(--primary-soft);
  transform: translateX(3px); box-shadow: var(--shadow-md);
}
.opt-btn:active:not(:disabled) { transform: scale(0.985); }
.opt-btn.selected {
  border-color: var(--primary); background: var(--primary-soft); font-weight: 600;
  box-shadow: 0 0 0 2px var(--primary-glow);
}
.opt-btn.correct { border-color: var(--success); background: var(--success-bg); color: var(--success); font-weight: 700; animation: popOk .25s var(--ease); }
.opt-btn.wrong { border-color: var(--danger); background: var(--danger-bg); color: var(--danger); animation: shakeWrong .32s var(--ease); }
@keyframes popOk { 0% { transform: scale(0.98); } 50% { transform: scale(1.01); } 100% { transform: scale(1); } }
@keyframes shakeWrong { 0%,100% { transform: translateX(0); } 25% { transform: translateX(-4px); } 75% { transform: translateX(4px); } }
.opt-key {
  font-weight: 800; min-width: 25px; height: 25px; border-radius: 7px;
  background: var(--surface-2); border: 1px solid var(--border-strong);
  display: inline-flex; align-items: center; justify-content: center;
  font-size: 0.83rem; transition: background-color .15s, color .15s;
}
.opt-btn.selected .opt-key { background: var(--primary); color: #FFFFFF; border-color: transparent; }
.opt-btn.correct .opt-key { background: var(--success); color: #FFFFFF; border-color: transparent; }
.opt-btn.wrong .opt-key { background: var(--danger); color: #FFFFFF; border-color: transparent; }

.exp-box {
  margin-top: 13px; padding: 13px 15px; border-radius: 9px;
  background: var(--surface-2); border: 1px solid var(--border); border-left: 4px solid var(--accent);
  font-size: 0.91rem; animation: slideFadeIn .2s var(--ease);
}
.exp-status { display: inline-flex; align-items: center; gap: 6px; font-weight: 700; margin-bottom: 8px; }
.exp-tier { margin-top: 6px; line-height: 1.55; }

/* Mock Exam Layout (Azota style) */
.exam-shell { display: grid; grid-template-columns: 1fr 315px; gap: 18px; align-items: start; }
@media (max-width: 980px) { .exam-shell { grid-template-columns: 1fr; } }
.exam-sidebar { position: sticky; top: 76px; }
.timer-box {
  display: flex; align-items: center; justify-content: center; gap: 9px;
  padding: 12px; border-radius: 10px;
  background: var(--primary-soft); color: var(--primary); font-weight: 800; font-size: 1.55rem;
  letter-spacing: 0.04em; margin-bottom: 12px; border: 1px solid rgba(29, 78, 216, 0.2);
}
.timer-box.warn { background: var(--danger-bg); color: var(--danger); border-color: rgba(185, 28, 28, 0.3); animation: pulse 1s infinite; }
@keyframes pulse { 0%,100% { opacity: 1; } 50% { opacity: .68; } }
.palette-grid { display: grid; grid-template-columns: repeat(8, 1fr); gap: 5px; margin: 10px 0; }
.pal-btn {
  padding: 6px 0; border: 1.5px solid var(--border-strong); border-radius: 6px;
  background: var(--surface); color: var(--text); font-size: 0.77rem; font-weight: 700; cursor: pointer;
  transition: transform .12s var(--ease), background-color .12s, color .12s, border-color .12s;
}
.pal-btn:hover { transform: scale(1.08); border-color: var(--primary); }
.pal-btn:active { transform: scale(0.92); }
.pal-btn.done { background: var(--primary); color: #FFFFFF; border-color: var(--primary); }
.pal-btn.flagged { background: var(--flag); color: #FFFFFF; border-color: var(--flag); }
.pal-btn.current { outline: 2px solid var(--text); outline-offset: 1px; }
.pal-btn.res-ok { background: var(--success); color: #FFFFFF; border-color: var(--success); }
.pal-btn.res-bad { background: var(--danger); color: #FFFFFF; border-color: var(--danger); }

.pal-legend { display: flex; flex-wrap: wrap; gap: 10px; font-size: 0.78rem; color: var(--text-muted); margin: 8px 0 12px; }
.leg-item { display: inline-flex; align-items: center; gap: 5px; }
.leg-dot { width: 11px; height: 11px; border-radius: 3px; display: inline-block; border: 1px solid var(--border-strong); }
.leg-dot.done { background: var(--primary); border-color: var(--primary); }
.leg-dot.flag { background: var(--flag); border-color: var(--flag); }
.leg-dot.todo { background: var(--surface); }

.exam-lobby-card { transition: transform .2s var(--ease), box-shadow .2s var(--ease), border-color .2s var(--ease); }
.exam-lobby-card:hover { transform: translateY(-3px); box-shadow: var(--shadow-md); border-color: var(--primary); }

.history-table { width: 100%; border-collapse: collapse; font-size: 0.87rem; }
.history-table th, .history-table td { border: 1px solid var(--border); padding: 8px 10px; text-align: left; }
.history-table th { background: var(--surface-2); font-weight: 700; }
.muted { color: var(--text-muted); font-size: 0.87rem; }

/* Custom Modal & Toast Notifications */
.modal-backdrop {
  position: fixed; inset: 0; z-index: 300; background: rgba(15, 23, 42, 0.55);
  backdrop-filter: blur(4px); display: none; align-items: center; justify-content: center; padding: 16px;
}
.modal-backdrop.open { display: flex; animation: slideFadeIn .18s var(--ease); }
.modal-card {
  width: 100%; max-width: 440px; background: var(--surface); border: 1px solid var(--border-strong);
  border-radius: 16px; padding: 22px 24px; box-shadow: var(--shadow-lg);
}
.toast-container {
  position: fixed; bottom: 20px; right: 20px; z-index: 400;
  display: flex; flex-direction: column; gap: 8px; pointer-events: none;
}
.toast {
  display: inline-flex; align-items: center; gap: 8px; padding: 10px 15px; border-radius: 10px;
  background: var(--text); color: var(--bg); font-size: 0.85rem; font-weight: 600;
  box-shadow: var(--shadow-lg); animation: slideUp .22s var(--ease);
}
@keyframes slideUp { from { opacity: 0; transform: translateY(10px); } to { opacity: 1; transform: translateY(0); } }

/* Full-Screen Exam Completion Celebration */
.celebrate-canvas {
  position: fixed; inset: 0; width: 100%; height: 100%;
  pointer-events: none; z-index: 520; display: none;
}
.celebrate-overlay {
  position: fixed; inset: 0; z-index: 480;
  background: rgba(15, 23, 42, 0.72);
  backdrop-filter: blur(10px); -webkit-backdrop-filter: blur(10px);
  display: none; align-items: center; justify-content: center; padding: 20px;
}
.celebrate-overlay.open { display: flex; animation: fadeInOv .26s var(--ease); }
@keyframes fadeInOv { from { opacity: 0; } to { opacity: 1; } }
.celebrate-card {
  width: 100%; max-width: 560px; background: var(--surface);
  border: 1.5px solid var(--border-strong); border-radius: 22px;
  padding: 32px 28px; text-align: center; box-shadow: var(--shadow-lg);
  animation: celebPop .42s cubic-bezier(.22, 1.28, .36, 1);
}
@keyframes celebPop {
  from { opacity: 0; transform: scale(0.86) translateY(20px); }
  to { opacity: 1; transform: scale(1) translateY(0); }
}
.celebrate-badge {
  width: 78px; height: 78px; border-radius: 50%; margin: 0 auto 14px;
  display: flex; align-items: center; justify-content: center;
  background: linear-gradient(135deg, var(--primary), var(--accent)); color: #FFFFFF;
  box-shadow: 0 10px 28px var(--primary-glow);
  animation: badgeFloat 2.2s ease-in-out infinite;
}
.celebrate-badge.gold { background: linear-gradient(135deg, #F59E0B, #10B981); box-shadow: 0 10px 28px rgba(245, 158, 11, 0.35); }
@keyframes badgeFloat { 0%,100% { transform: translateY(0); } 50% { transform: translateY(-5px); } }
.celebrate-title { font-size: 1.45rem; font-weight: 800; margin: 0 0 6px; color: var(--text); }
.celebrate-score { font-size: 2.75rem; font-weight: 800; color: var(--primary); margin: 10px 0 4px; line-height: 1.1; }
.celebrate-meta { font-size: 0.94rem; color: var(--text-muted); margin-bottom: 16px; }
.celebrate-pills { display: flex; justify-content: center; gap: 8px; flex-wrap: wrap; margin-bottom: 22px; }
.celebrate-actions { display: flex; justify-content: center; gap: 10px; flex-wrap: wrap; }

/* Podcast Audio Study Mode */
.pod-layout { display: grid; grid-template-columns: 330px 1fr; gap: 18px; align-items: start; }
@media (max-width: 920px) { .pod-layout { grid-template-columns: 1fr; } }
.pod-ep-list { display: flex; flex-direction: column; gap: 6px; max-height: 520px; overflow-y: auto; }
.pod-ep-btn {
  display: flex; align-items: flex-start; gap: 9px; width: 100%; text-align: left;
  padding: 10px 12px; border-radius: 10px; border: 1.5px solid var(--border);
  background: var(--surface-2); color: var(--text); cursor: pointer;
  transition: all .16s var(--ease);
}
.pod-ep-btn:hover { border-color: var(--primary); background: var(--primary-soft); }
.pod-ep-btn.active { border-color: var(--primary); background: var(--primary-soft); color: var(--primary); }
.pod-ep-num {
  min-width: 24px; height: 24px; border-radius: 7px; font-size: 0.76rem; font-weight: 800;
  background: var(--surface); border: 1px solid var(--border-strong);
  display: inline-flex; align-items: center; justify-content: center; flex-shrink: 0;
}
.pod-ep-btn.active .pod-ep-num { background: var(--primary); color: #FFFFFF; border-color: transparent; }
.pod-ep-title { font-size: 0.85rem; font-weight: 600; line-height: 1.38; }
.pod-ep-sub { font-size: 0.75rem; color: var(--text-muted); margin-top: 2px; }
.pod-hero {
  background: linear-gradient(135deg, var(--primary-soft) 0%, var(--accent-soft) 100%);
  border: 1px solid var(--border-strong); border-radius: 14px; padding: 18px 20px; margin-bottom: 14px;
}
.pod-ctrl-bar { display: flex; align-items: center; justify-content: space-between; gap: 10px; flex-wrap: wrap; margin-top: 12px; }
.pod-transcript {
  max-height: 410px; overflow-y: auto; padding: 10px 12px; border-radius: 11px;
  background: var(--surface-2); border: 1px solid var(--border); line-height: 1.72;
}
.pod-line {
  padding: 6px 10px; border-radius: 8px; margin-bottom: 4px; cursor: pointer;
  font-size: 0.93rem; color: var(--text-muted); transition: all .15s var(--ease);
}
.pod-line:hover { background: var(--surface); color: var(--text); }
.pod-line.active {
  background: var(--primary-soft); color: var(--text); font-weight: 600;
  border-left: 3px solid var(--primary);
}
.pod-mini-bar {
  position: fixed; bottom: 16px; left: 50%; transform: translateX(-50%);
  z-index: 240; width: min(560px, calc(100vw - 24px));
  background: var(--surface); border: 1.5px solid var(--primary);
  border-radius: 99px; padding: 8px 14px; box-shadow: var(--shadow-lg);
  display: none; align-items: center; justify-content: space-between; gap: 10px;
}
.pod-mini-bar.show { display: flex; animation: slideUp .2s var(--ease); }
.pod-mini-info { min-width: 0; flex: 1; cursor: pointer; }
.pod-mini-title { font-size: 0.83rem; font-weight: 700; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; color: var(--primary); }
.pod-mini-sub { font-size: 0.74rem; color: var(--text-muted); }

/* Mobile & Touch Optimization (iPhone / Android) */
* { -webkit-tap-highlight-color: transparent; }
button, .pill, .nav-btn, .opt-btn, .pal-btn, .outline-item { touch-action: manipulation; }
body { overflow-x: hidden; padding-bottom: env(safe-area-inset-bottom); }
.tbl-wrap { -webkit-overflow-scrolling: touch; }

.mob-menu-btn { display: none; }
.mob-drawer {
  position: fixed; inset: 0; z-index: 250;
  background: rgba(15, 23, 42, 0.45); backdrop-filter: blur(4px);
  display: none; justify-content: flex-end;
}
.mob-drawer.open { display: flex; animation: fadeInOv .2s var(--ease); }
.mob-drawer-panel {
  width: min(300px, 84vw); height: 100%; background: var(--surface);
  border-left: 1px solid var(--border-strong); box-shadow: var(--shadow-lg);
  padding: 18px 16px; display: flex; flex-direction: column; gap: 8px;
  animation: slideLeft .22s var(--ease);
}
@keyframes slideLeft { from { transform: translateX(100%); } to { transform: translateX(0); } }
.mob-drawer-hdr {
  display: flex; align-items: center; justify-content: space-between;
  padding-bottom: 12px; margin-bottom: 6px; border-bottom: 1px solid var(--border);
  font-weight: 800; font-size: 0.98rem;
}
.mob-nav-btn {
  display: flex; align-items: center; gap: 10px; width: 100%; text-align: left;
  padding: 12px 14px; border-radius: 10px; border: 1.5px solid transparent;
  background: transparent; color: var(--text); font-weight: 600; font-size: 0.92rem;
  cursor: pointer; transition: all .16s var(--ease);
}
.mob-nav-btn:hover { background: var(--surface-2); }
.mob-nav-btn.active {
  background: var(--primary-soft); color: var(--primary);
  border-color: rgba(29, 78, 216, 0.25);
}

@media (max-width: 768px) {
  .nav-inner { padding: 8px 12px; gap: 8px; flex-wrap: nowrap; }
  .brand { font-size: 0.92rem; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .brand-icon { width: 30px; height: 30px; border-radius: 8px; flex-shrink: 0; }
  .nav-tabs { display: none; }
  .mob-menu-btn { display: inline-flex; }
  .theme-btn { padding: 6px 10px; font-size: 0.8rem; flex-shrink: 0; }
  .theme-btn span { display: none; }

  .container { padding: 14px 12px 56px; }
  .card { padding: 14px 15px; border-radius: 12px; margin-bottom: 12px; }
  .hero-banner { padding: 16px 16px; gap: 14px; border-radius: 14px; }
  .ring-wrap, .ring-svg { width: 60px; height: 60px; }
  .ring-txt { font-size: 0.82rem; }
  .hero-title { font-size: 1.12rem; }
  .hero-sub { font-size: 0.83rem; }
  .hero-actions { width: 100%; }
  .hero-actions .btn { flex: 1 1 auto; min-height: 40px; }

  .search-box, select, input[type="text"], input[type="search"] { font-size: 16px !important; }
  .theory-toolbar { padding: 10px 12px; }
  .theory-sec h3 { font-size: 1.06rem; }

  .fc-card { min-height: 350px; }
  .fc-face { padding: 18px 16px; }
  .fc-front-text { font-size: 1.04rem; padding: 10px 4px; }
  .fc-controls .btn { min-height: 42px; flex: 1 1 auto; }

  .q-card { padding: 15px 14px; }
  .q-stem { font-size: 0.96rem; }
  .opt-btn { padding: 12px 12px; min-height: 46px; font-size: 0.91rem; }
  .opt-btn:hover:not(:disabled) { transform: none; }

  .exam-sidebar { position: static; }
  .timer-box { font-size: 1.38rem; padding: 10px; }
  .palette-grid { gap: 6px; }
  .pal-btn { padding: 8px 0; font-size: 0.8rem; }

  .celebrate-card { padding: 24px 18px; border-radius: 18px; }
  .celebrate-title { font-size: 1.24rem; }
  .celebrate-score { font-size: 2.2rem; }
  .celebrate-actions .btn { width: 100%; min-height: 44px; }

  .toast-container { left: 12px; right: 12px; bottom: 14px; align-items: center; }
  .toast { max-width: 100%; justify-content: center; }
}

/* Subject Switcher Bar */
.sub-bar {
  background: var(--surface); border-bottom: 1px solid var(--border);
  box-shadow: 0 1px 2px rgba(17, 24, 39, 0.03);
}
.sub-bar-inner {
  max-width: 1280px; margin: 0 auto; padding: 8px 18px;
  display: flex; align-items: center; justify-content: space-between; gap: 10px; flex-wrap: wrap;
}
.sub-switch { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
.sub-lbl { font-size: 0.78rem; font-weight: 700; text-transform: uppercase; letter-spacing: .04em; color: var(--text-muted); margin-right: 2px; }
.sub-btn {
  position: relative; overflow: hidden;
  display: inline-flex; align-items: center; gap: 7px;
  padding: 6px 13px; border-radius: 99px; border: 1.5px solid var(--border-strong);
  background: var(--surface-2); color: var(--text-muted); font-weight: 700; font-size: 0.84rem;
  cursor: pointer; transition: all .18s var(--ease);
}
.sub-btn:hover { color: var(--primary); border-color: var(--primary); background: var(--primary-soft); }
.sub-btn.active {
  background: linear-gradient(135deg, var(--primary), var(--accent)); color: #FFFFFF;
  border-color: transparent; box-shadow: 0 3px 10px var(--primary-glow);
}
.sub-chip {
  font-size: 0.72rem; font-weight: 700; padding: 1px 7px; border-radius: 99px;
  background: rgba(128,128,128,0.14); color: inherit;
}
.sub-btn.active .sub-chip { background: rgba(255,255,255,0.22); color: #FFFFFF; }
.mob-sub-box { display: flex; flex-direction: column; gap: 6px; padding-bottom: 10px; margin-bottom: 6px; border-bottom: 1px solid var(--border); }

/* Short-answer (Trả lời ngắn) & KaTeX Math Polish */
.opt-text { min-width: 0; flex: 1; overflow-x: auto; overflow-y: hidden; padding: 2px 0; }
.nav-inner { max-width: 1360px; padding: 9px 14px; gap: 8px; }
.nav-btn { padding: 6px 8px; font-size: 0.80rem; gap: 5px; white-space: nowrap; }
.theme-btn { padding: 6px 9px; font-size: 0.80rem; gap: 5px; white-space: nowrap; }
.brand { font-size: 0.92rem; gap: 8px; white-space: nowrap; }
#podVoiceSelect { max-width: 280px !important; }
.short-box {
  display: flex; align-items: center; gap: 10px; flex-wrap: wrap;
  padding: 12px 14px; border-radius: 10px; border: 1.5px dashed var(--border-strong);
  background: var(--surface-2); margin-top: 4px;
}
.short-inp {
  flex: 1 1 210px; padding: 9px 13px; border-radius: 8px;
  border: 1.5px solid var(--border-strong); background: var(--surface); color: var(--text);
  font-size: 0.95rem; font-weight: 600; outline: none; transition: border-color .16s, box-shadow .16s;
}
.short-inp:focus { border-color: var(--primary); box-shadow: 0 0 0 3px var(--primary-soft); }
.short-inp.correct { border-color: var(--success); background: var(--success-bg); color: var(--success); }
.short-inp.wrong { border-color: var(--danger); background: var(--danger-bg); color: var(--danger); }
.short-ans-reveal {
  font-size: 0.88rem; font-weight: 700; color: var(--success);
  padding: 5px 10px; border-radius: 7px; background: var(--success-bg);
}
.katex-display { overflow-x: auto; overflow-y: hidden; padding: 4px 0; margin: 9px 0; max-width: 100%; }
.katex { font-size: 1.03em; }
.theory-table .katex-display { margin: 4px 0; }
@media (max-width: 768px) {
  .sub-bar-inner { padding: 7px 12px; }
  .sub-lbl { display: none; }
  .sub-btn { padding: 5px 11px; font-size: 0.8rem; }
  .sub-chip { display: none; }
}

/* =========================================================================
   MODERN STUDY APP DESIGN REFINEMENTS (Notion / Quizlet / Linear / Khan)
   ========================================================================= */
:root {
  --bg: #F8FAFC;
  --surface: #FFFFFF;
  --surface-glass: rgba(255, 255, 255, 0.84);
  --surface-2: #F1F5F9;
  --border: rgba(15, 23, 42, 0.08);
  --border-strong: rgba(15, 23, 42, 0.14);
  --shadow-sm: 0 1px 2px rgba(15, 23, 42, 0.04), 0 1px 3px rgba(15, 23, 42, 0.03);
  --shadow-md: 0 8px 24px -4px rgba(15, 23, 42, 0.08), 0 2px 6px -1px rgba(15, 23, 42, 0.04);
  --shadow-lg: 0 20px 44px -8px rgba(15, 23, 42, 0.14), 0 4px 12px -2px rgba(15, 23, 42, 0.05);
}
[data-theme="dark"] {
  --bg: #080D16;
  --surface: #0F172A;
  --surface-glass: rgba(15, 23, 42, 0.84);
  --surface-2: #172236;
  --border: rgba(148, 163, 184, 0.13);
  --border-strong: rgba(148, 163, 184, 0.23);
  --shadow-sm: 0 1px 3px rgba(0, 0, 0, 0.40), inset 0 1px 0 rgba(255, 255, 255, 0.03);
  --shadow-md: 0 10px 28px rgba(0, 0, 0, 0.48), inset 0 1px 0 rgba(255, 255, 255, 0.04);
  --shadow-lg: 0 20px 48px rgba(0, 0, 0, 0.62), inset 0 1px 0 rgba(255, 255, 255, 0.05);
}

/* Subject-Adaptive Accent Themes */
[data-subject="triet"] {
  --primary: #2563EB;
  --primary-hover: #1D4ED8;
  --primary-soft: rgba(37, 99, 235, 0.09);
  --primary-glow: rgba(37, 99, 235, 0.22);
  --accent: #0D9488;
  --accent-soft: rgba(13, 148, 136, 0.09);
}
[data-subject="matran"] {
  --primary: #0284C7;
  --primary-hover: #0369A1;
  --primary-soft: rgba(2, 132, 199, 0.10);
  --primary-glow: rgba(2, 132, 199, 0.24);
  --accent: #059669;
  --accent-soft: rgba(5, 150, 105, 0.09);
}
[data-theme="dark"][data-subject="matran"] {
  --primary: #38BDF8;
  --primary-hover: #7DD3FC;
  --primary-soft: rgba(56, 189, 248, 0.14);
  --primary-glow: rgba(56, 189, 248, 0.28);
  --accent: #34D399;
  --accent-soft: rgba(52, 211, 153, 0.12);
}

/* Custom sleek scrollbars */
::-webkit-scrollbar { width: 8px; height: 8px; }
::-webkit-scrollbar-track { background: transparent; }
::-webkit-scrollbar-thumb { background: var(--border-strong); border-radius: 99px; }
::-webkit-scrollbar-thumb:hover { background: var(--text-muted); }

/* Sliding Tab Glider inside Navbar */
.nav-tabs { position: relative; isolation: isolate; }
.nav-glider {
  position: absolute; top: 4px; left: 0; height: calc(100% - 8px);
  border-radius: 8px; background: var(--surface); border: 1px solid var(--border-strong);
  box-shadow: var(--shadow-sm); z-index: 0; pointer-events: none;
  transition: transform .32s cubic-bezier(.22, 1, .36, 1), width .32s cubic-bezier(.22, 1, .36, 1), opacity .2s;
  opacity: 0;
}
.nav-btn { z-index: 1; border-color: transparent !important; }
.nav-btn.active { background: transparent !important; box-shadow: none !important; }

/* Quick Search Trigger in Navbar */
.cmd-trigger {
  display: inline-flex; align-items: center; gap: 6px;
  padding: 5px 10px; border-radius: 9px; border: 1.5px solid var(--border-strong);
  background: var(--surface-2); color: var(--text-muted); font-size: 0.80rem; font-weight: 600;
  cursor: pointer; transition: all .18s var(--ease); white-space: nowrap;
}
.cmd-trigger:hover { border-color: var(--primary); color: var(--primary); background: var(--surface); box-shadow: var(--shadow-sm); }
.kbd {
  display: inline-flex; align-items: center; padding: 1px 5px; border-radius: 5px;
  font-size: 0.70rem; font-weight: 700; letter-spacing: .02em;
  background: var(--surface); border: 1px solid var(--border-strong); color: var(--text-muted);
}
@media (max-width: 1120px) { .cmd-trigger .cmd-txt, .cmd-trigger .kbd { display: none; } }

/* Command Palette Modal */
.cmd-backdrop {
  position: fixed; inset: 0; z-index: 450;
  background: rgba(8, 13, 22, 0.56); backdrop-filter: blur(8px); -webkit-backdrop-filter: blur(8px);
  display: none; align-items: flex-start; justify-content: center; padding: min(11vh, 88px) 16px 20px;
}
.cmd-backdrop.open { display: flex; animation: fadeInOv .16s var(--ease); }
.cmd-box {
  width: 100%; max-width: 640px; background: var(--surface); border: 1.5px solid var(--border-strong);
  border-radius: 16px; box-shadow: var(--shadow-lg); overflow: hidden;
  animation: celebPop .22s var(--ease);
}
.cmd-input-row {
  display: flex; align-items: center; gap: 10px; padding: 13px 16px;
  border-bottom: 1px solid var(--border);
}
.cmd-input {
  flex: 1; border: none; background: transparent; color: var(--text);
  font-size: 0.98rem; font-weight: 500; outline: none;
}
.cmd-results { max-height: min(56vh, 420px); overflow-y: auto; padding: 8px; }
.cmd-group-lbl {
  font-size: 0.72rem; font-weight: 800; text-transform: uppercase; letter-spacing: .05em;
  color: var(--text-muted); padding: 8px 10px 4px;
}
.cmd-item {
  display: flex; align-items: center; justify-content: space-between; gap: 10px; width: 100%;
  text-align: left; padding: 9px 11px; border-radius: 10px; border: 1px solid transparent;
  background: transparent; color: var(--text); cursor: pointer; transition: all .12s var(--ease);
}
.cmd-item:hover, .cmd-item.active {
  background: var(--primary-soft); border-color: rgba(37, 99, 235, 0.18); color: var(--primary);
}
.cmd-item-title { font-size: 0.88rem; font-weight: 600; line-height: 1.38; }
.cmd-item-sub { font-size: 0.76rem; color: var(--text-muted); margin-top: 2px; }
.cmd-foot {
  display: flex; justify-content: space-between; align-items: center; padding: 8px 14px;
  border-top: 1px solid var(--border); background: var(--surface-2); font-size: 0.75rem; color: var(--text-muted);
}

/* Cards, Hero & Staggered Reveal */
.card {
  border-radius: 14px;
  transition: border-color .2s var(--ease), box-shadow .2s var(--ease), transform .2s var(--ease), background-color .25s var(--ease);
}
.hero-banner {
  background: linear-gradient(135deg, var(--primary-soft) 0%, var(--accent-soft) 100%);
  border: 1px solid var(--border-strong); border-radius: 18px;
  box-shadow: var(--shadow-md);
}
.hero-banner::after {
  content: ""; position: absolute; right: -60px; top: -60px; width: 220px; height: 220px;
  border-radius: 50%; background: radial-gradient(circle, var(--primary-glow) 0%, transparent 70%);
  pointer-events: none; opacity: 0.7;
}
.ring-fg { stroke: url(#heroRingGrad); }
.streak-pill {
  display: inline-flex; align-items: center; gap: 6px; padding: 4px 10px; border-radius: 99px;
  background: var(--surface); border: 1px solid var(--border-strong);
  font-size: 0.77rem; font-weight: 700; color: var(--text); box-shadow: var(--shadow-sm);
}
.streak-pill .ico { color: var(--warn); }

@keyframes cardReveal {
  from { opacity: 0; transform: translateY(10px) scale(0.985); }
  to { opacity: 1; transform: translateY(0) scale(1); }
}
.stagger-in { animation: cardReveal .36s var(--ease) both; }
.stagger-1 { animation-delay: 0.03s; }
.stagger-2 { animation-delay: 0.07s; }
.stagger-3 { animation-delay: 0.11s; }
.stagger-4 { animation-delay: 0.15s; }

/* Interactive Chapter Rows on Dashboard */
.ch-prog-row {
  padding: 7px 10px; margin: 0 -10px 6px; border-radius: 10px; cursor: pointer;
  border: 1px solid transparent; transition: all .16s var(--ease);
}
.ch-prog-row:hover { background: var(--surface-2); border-color: var(--border-strong); transform: translateX(2px); }

/* Theory Studio: Focus Mode, Meta Chips, Subtopic Jump & Back-to-Top */
.theory-layout.focus-mode { grid-template-columns: 1fr; }
.theory-layout.focus-mode .theory-sidebar { display: none; }
.theory-layout.focus-mode .theory-sec { max-width: 880px; margin-left: auto; margin-right: auto; }
.sec-meta-bar { display: flex; flex-wrap: wrap; gap: 6px; margin-bottom: 12px; }
.subtopic-chip {
  display: inline-flex; align-items: center; gap: 4px;
  padding: 3px 9px; border-radius: 7px; font-size: 0.76rem; font-weight: 600;
  background: var(--surface-2); border: 1px solid var(--border); color: var(--text-muted);
  cursor: pointer; transition: all .15s var(--ease);
}
.subtopic-chip:hover { border-color: var(--primary); color: var(--primary); background: var(--primary-soft); }

.back-top-btn {
  position: fixed; right: 20px; bottom: 24px; z-index: 230;
  width: 42px; height: 42px; border-radius: 50%;
  border: 1.5px solid var(--border-strong); background: var(--surface); color: var(--text);
  display: inline-flex; align-items: center; justify-content: center;
  box-shadow: var(--shadow-md); cursor: pointer;
  opacity: 0; pointer-events: none; transform: translateY(12px) scale(0.9);
  transition: all .22s var(--ease);
}
.back-top-btn.show { opacity: 1; pointer-events: auto; transform: translateY(0) scale(1); }
.back-top-btn:hover { border-color: var(--primary); color: var(--primary); transform: translateY(-2px); box-shadow: var(--shadow-lg); }

/* 3D Flashcard Studio Sheen & Slide Transitions */
.fc-card {
  transition: transform 0.56s cubic-bezier(.22, 1.15, .36, 1);
  will-change: transform;
}
.fc-face::before {
  content: ""; position: absolute; inset: 0; border-radius: 15px; pointer-events: none;
  background: radial-gradient(circle at var(--mx, 50%) var(--my, 50%), rgba(59, 130, 246, 0.10), transparent 55%);
  opacity: 0; transition: opacity .25s ease;
}
.fc-card:hover .fc-face::before { opacity: 1; }
@keyframes fcSlideNext { from { opacity: 0; transform: translateX(26px); } to { opacity: 1; transform: translateX(0); } }
@keyframes fcSlidePrev { from { opacity: 0; transform: translateX(-26px); } to { opacity: 1; transform: translateX(0); } }
.fc-stage.anim-next { animation: fcSlideNext .24s var(--ease); }
.fc-stage.anim-prev { animation: fcSlidePrev .24s var(--ease); }

/* Sticky Practice Session Progress Bar */
.prac-session-bar {
  position: sticky; top: 58px; z-index: 80; margin-bottom: 14px;
  background: var(--surface-glass); backdrop-filter: blur(10px); -webkit-backdrop-filter: blur(10px);
  border: 1px solid var(--border-strong); border-radius: 12px; padding: 9px 14px;
  box-shadow: var(--shadow-sm); display: flex; align-items: center; justify-content: space-between; gap: 14px; flex-wrap: wrap;
}
.prac-prog-track {
  flex: 1 1 200px; height: 7px; border-radius: 99px; background: var(--surface-2); overflow: hidden; display: flex;
}
.prac-prog-ok { background: var(--success); transition: width .35s var(--ease); }
.prac-prog-bad { background: var(--danger); transition: width .35s var(--ease); }

/* Exam Lobby Score Badge */
.exam-score-pill {
  display: inline-flex; align-items: center; gap: 4px; padding: 2px 8px; border-radius: 99px;
  font-size: 0.74rem; font-weight: 700; background: var(--success-bg); color: var(--success);
}
.exam-score-pill.todo { background: var(--surface-2); color: var(--text-muted); }

/* Podcast Equalizer Animation & Range Polish */
.pod-eq { display: inline-flex; align-items: flex-end; gap: 2px; height: 14px; width: 16px; flex-shrink: 0; }
.pod-eq i {
  display: block; width: 3px; border-radius: 2px; background: var(--primary); height: 4px;
  transition: height .2s;
}
.pod-eq.playing i:nth-child(1) { animation: eqBounce .7s ease-in-out infinite alternate; }
.pod-eq.playing i:nth-child(2) { animation: eqBounce .55s ease-in-out .15s infinite alternate; }
.pod-eq.playing i:nth-child(3) { animation: eqBounce .8s ease-in-out .3s infinite alternate; }
.pod-eq.playing i:nth-child(4) { animation: eqBounce .6s ease-in-out .1s infinite alternate; }
@keyframes eqBounce { from { height: 4px; } to { height: 14px; } }

.pod-mini-bar {
  background: var(--surface-glass); backdrop-filter: blur(14px); -webkit-backdrop-filter: blur(14px);
}

/* =========================================================================
   MAPSTUDY.EDU.VN INSPIRED DESIGN SYSTEM & INTERACTIVE POLISH
   ========================================================================= */
:root {
  --bg: #f3f4f5;
  --surface: #ffffff;
  --surface-glass: rgba(255, 255, 255, 0.84);
  --surface-2: #f1f3f5;
  --text: #1b1b1b;
  --heading-navy: #295779;
  --text-muted: #525d6b;
  --primary: #155e94;
  --primary-hover: #2470aa;
  --primary-soft: rgba(21, 94, 148, 0.10);
  --primary-glow: rgba(21, 94, 148, 0.24);
  --border: rgba(15, 23, 42, 0.08);
  --border-strong: rgba(15, 23, 42, 0.14);
  --shadow-sm: 0 1px 2px rgba(15, 23, 42, 0.05);
  --shadow-md: 0 6px 18px -2px rgba(15, 23, 42, 0.09);
  --shadow-lg: 0 14px 32px -4px rgba(15, 23, 42, 0.14);
}
[data-theme="dark"] {
  --bg: #0a101d;
  --surface: #111a2d;
  --surface-glass: rgba(17, 26, 45, 0.86);
  --surface-2: #18243c;
  --text: #eef2f7;
  --heading-navy: #93c5fd;
  --text-muted: #94a3b8;
  --primary: #38bdf8;
  --primary-hover: #7dd3fc;
  --primary-soft: rgba(56, 189, 248, 0.14);
  --primary-glow: rgba(56, 189, 248, 0.28);
  --border: rgba(148, 163, 184, 0.12);
  --border-strong: rgba(148, 163, 184, 0.22);
}
[data-subject="triet"] {
  --primary: #155e94;
  --primary-hover: #2470aa;
  --primary-soft: rgba(21, 94, 148, 0.10);
  --primary-glow: rgba(21, 94, 148, 0.24);
  --accent: #0d9488;
  --accent-soft: rgba(13, 148, 136, 0.09);
}
[data-theme="dark"][data-subject="triet"] {
  --primary: #3b9ae1;
  --primary-hover: #60b0ec;
  --primary-soft: rgba(59, 154, 225, 0.15);
  --primary-glow: rgba(59, 154, 225, 0.28);
}
[data-subject="matran"] {
  --primary: #0f6e8c;
  --primary-hover: #0d85ab;
  --primary-soft: rgba(15, 110, 140, 0.10);
  --primary-glow: rgba(15, 110, 140, 0.24);
  --accent: #059669;
  --accent-soft: rgba(5, 150, 105, 0.09);
}
[data-theme="dark"][data-subject="matran"] {
  --primary: #38bdf8;
  --primary-hover: #7dd3fc;
  --primary-soft: rgba(56, 189, 248, 0.14);
  --primary-glow: rgba(56, 189, 248, 0.28);
}

/* Soft MapStudy Pastel Atmospheric Mist */
body { position: relative; }
body::before {
  content: ""; position: fixed; top: 0; left: 0; right: 0; height: 380px; pointer-events: none; z-index: -1;
  background:
    radial-gradient(58% 95% at 10% 0%, rgba(21, 94, 148, 0.11), transparent 72%),
    radial-gradient(48% 85% at 90% 0%, rgba(229, 84, 95, 0.06), transparent 68%);
}
[data-theme="dark"] body::before {
  background:
    radial-gradient(58% 95% at 10% 0%, rgba(56, 189, 248, 0.10), transparent 72%),
    radial-gradient(48% 85% at 90% 0%, rgba(21, 94, 148, 0.12), transparent 68%);
}

/* Frosted 56px Header + MapStudy Rounded-Square Brand Badge + Solid Cobalt CTA */
.navbar {
  background: var(--surface-glass);
  backdrop-filter: blur(14px); -webkit-backdrop-filter: blur(14px);
  border-bottom: 1px solid var(--border);
}
.nav-inner { max-width: 1360px; min-height: 56px; padding: 8px 16px; gap: 10px; flex-wrap: nowrap; }
.brand { min-width: 0; gap: 8px; }
.brand-icon {
  width: 34px; height: 34px; border-radius: 10px; flex-shrink: 0;
  background: #155e94; color: #ffffff;
  font-weight: 900; font-size: 0.82rem; letter-spacing: -0.03em;
  box-shadow: 0 3px 10px rgba(21, 94, 148, 0.28);
}
#brandTitle { white-space: nowrap; overflow: hidden; text-overflow: ellipsis; max-width: 210px; font-size: 0.92rem; }
.brand-sub-tag {
  font-size: 0.70rem; font-weight: 700; color: var(--heading-navy);
  padding: 2px 7px; border-radius: 6px; background: var(--primary-soft); flex-shrink: 0;
}
.nav-tabs { flex-wrap: nowrap; gap: 2px; padding: 3px; }
.nav-btn { padding: 6px 8px; font-size: 0.78rem; gap: 5px; white-space: nowrap; }
.cmd-trigger {
  border-radius: 9999px; height: 34px; padding: 0 11px;
  background: var(--surface); border: 1px solid var(--border-strong);
  color: var(--heading-navy);
}
.theme-btn {
  background: #155e94; color: #ffffff; border-color: #155e94;
  border-radius: 10px; padding: 6px 12px; font-size: 0.79rem; font-weight: 700;
  box-shadow: 0 2px 8px rgba(21, 94, 148, 0.25);
}
.theme-btn:hover { background: #2470aa; border-color: #2470aa; color: #ffffff; transform: translateY(-1px); }
[data-theme="dark"] .theme-btn { background: #2470aa; border-color: #3b9ae1; color: #ffffff; }
[data-theme="dark"] .theme-btn:hover { background: #3b9ae1; color: #08101d; }
[data-theme="dark"] .btn-primary {
  background: #155e94; border-color: #2480c4; color: #ffffff;
}
[data-theme="dark"] .btn-primary:hover:not(:disabled),
[data-theme="dark"] .btn-primary:active:not(:disabled) {
  background: #2470aa; border-color: #38bdf8; color: #ffffff;
}
@media (max-width: 1400px) {
  .brand-sub-tag { display: none; }
  .cmd-trigger .cmd-txt, .cmd-trigger .kbd { display: none; }
  .cmd-trigger { width: 34px; padding: 0; justify-content: center; }
}
@media (max-width: 1060px) {
  #brandTitle { max-width: 140px; }
  .nav-btn { padding: 5px 7px; font-size: 0.75rem; }
}

/* MapStudy Full-Width Segmented Switcher Bar (Trang chủ / Cộng đồng style) */
.sub-bar { background: transparent; border-bottom: none; box-shadow: none; padding: 14px 18px 0; }
.sub-bar-inner {
  max-width: 1244px; margin: 0 auto; padding: 0; display: block;
}
.sub-switch-shell {
  background: var(--surface); border: 1px solid var(--border); border-radius: 12px;
  padding: 5px; box-shadow: var(--shadow-sm);
  display: grid; grid-template-columns: 1fr 1fr; gap: 6px;
}
.sub-btn {
  width: 100%; justify-content: center; border-radius: 9px; padding: 9px 14px;
  border: 1px solid transparent; background: transparent; color: var(--text-muted);
  font-size: 0.90rem; font-weight: 700;
}
.sub-btn:hover { background: var(--primary-soft); color: var(--primary); border-color: transparent; }
.sub-btn.active {
  background: linear-gradient(135deg, #155e94, #2470aa); color: #ffffff;
  box-shadow: 0 3px 10px rgba(21, 94, 148, 0.26);
}
[data-subject="matran"] .sub-btn.active {
  background: linear-gradient(135deg, #0f6e8c, #0284c7);
  box-shadow: 0 3px 10px rgba(2, 132, 199, 0.26);
}
.sub-meta-row {
  display: flex; justify-content: space-between; align-items: center; gap: 8px;
  margin-top: 7px; padding: 0 4px; font-size: 0.78rem; color: var(--text-muted);
}
@media (max-width: 768px) {
  .sub-bar { padding: 10px 12px 0; }
  .sub-btn { padding: 8px 8px; font-size: 0.80rem; }
  .sub-btn .sub-chip { display: none; }
  .sub-meta-row { display: none; }
  .brand-sub-tag { display: none; }
  .theme-btn { padding: 7px 10px; }
}

/* MapStudy Section Heading with Left Colored Pill Accent Bar */
.map-heading {
  display: flex; align-items: center; justify-content: space-between; gap: 10px; flex-wrap: wrap;
  margin: 0 0 12px;
}
.map-heading-left {
  display: inline-flex; align-items: center; gap: 9px;
  font-size: 1.02rem; font-weight: 800; text-transform: uppercase; letter-spacing: 0.02em;
  color: var(--heading-navy); margin: 0;
}
.map-heading-bar {
  width: 4px; height: 19px; border-radius: 99px; background: var(--primary); flex-shrink: 0;
}
.map-heading-bar.amber { background: #ea580c; }
.map-heading-bar.teal { background: var(--accent); }
.map-more-link {
  font-size: 0.82rem; font-weight: 600; font-style: italic; color: var(--heading-navy);
  background: none; border: none; cursor: pointer; padding: 3px 6px; border-radius: 6px;
  transition: all .15s var(--ease);
}
.map-more-link:hover { background: var(--primary-soft); color: var(--primary); }

/* MapStudy "Đếm ngược kỳ thi" Gradient Cards with White Rounded Digit Tiles */
.countdown-section { margin-bottom: 18px; }
.countdown-grid { display: grid; grid-template-columns: repeat(2, 1fr); gap: 14px; }
@media (max-width: 860px) { .countdown-grid { grid-template-columns: 1fr; } }
.cd-card {
  position: relative; overflow: hidden; border-radius: 16px; padding: 15px 18px;
  color: #ffffff; display: flex; align-items: center; justify-content: space-between; gap: 12px;
  box-shadow: var(--shadow-md); transition: transform .2s var(--ease), box-shadow .2s var(--ease);
}
.cd-card:hover { transform: translateY(-2px); box-shadow: var(--shadow-lg); }
.cd-card.cd-azure {
  background: radial-gradient(60% 95% at 10% 18%, rgba(255,255,255,0.16) 0%, transparent 70%),
              linear-gradient(261.76deg, #3b82f6 12%, #155e94 92%);
  border: 2px solid #2480c4;
}
.cd-card.cd-coral {
  background: radial-gradient(60% 95% at 10% 18%, rgba(255,255,255,0.16) 0%, transparent 70%),
              linear-gradient(262.42deg, #fb644d 10%, #ce133f 92%);
  border: 2px solid #e5545f;
}
.cd-wm {
  position: absolute; left: 10px; bottom: -8px; opacity: 0.14; pointer-events: none;
}
.cd-info { position: relative; z-index: 1; min-width: 0; }
.cd-eyebrow {
  font-size: 0.70rem; font-weight: 800; text-transform: uppercase; letter-spacing: 0.06em;
  opacity: 0.88; margin-bottom: 2px; display: flex; align-items: center; gap: 5px;
}
.cd-title { font-size: 1.04rem; font-weight: 800; line-height: 1.25; margin: 0 0 6px; }
.cd-edit-btn {
  display: inline-flex; align-items: center; gap: 4px; padding: 3px 9px; border-radius: 99px;
  border: 1px solid rgba(255,255,255,0.38); background: rgba(255,255,255,0.15);
  color: #ffffff; font-size: 0.73rem; font-weight: 700; cursor: pointer; transition: background .15s;
}
.cd-edit-btn:hover { background: rgba(255,255,255,0.28); }
.cd-tiles { position: relative; z-index: 1; display: flex; gap: 7px; flex-shrink: 0; }
.cd-tile { display: flex; flex-direction: column; align-items: center; gap: 3px; }
.cd-num {
  min-width: 42px; height: 42px; padding: 0 6px; border-radius: 10px;
  background: #ffffff; color: #155e94; font-size: 1.18rem; font-weight: 900;
  display: inline-flex; align-items: center; justify-content: center;
  box-shadow: 0 3px 10px rgba(0, 0, 0, 0.16); font-variant-numeric: tabular-nums;
}
.cd-card.cd-coral .cd-num { color: #ce133f; }
.cd-unit { font-size: 0.68rem; font-weight: 700; opacity: 0.92; }
@media (max-width: 480px) {
  .cd-card { flex-direction: column; align-items: flex-start; padding: 14px 15px; }
  .cd-num { min-width: 38px; height: 38px; font-size: 1.05rem; }
}

/* MapStudy Course-Style Exam Cards */
.exam-lobby-card { padding: 12px !important; border-radius: 14px !important; overflow: hidden; }
.exam-cover {
  position: relative; height: 92px; border-radius: 10px; padding: 11px 13px; margin-bottom: 11px;
  color: #ffffff; display: flex; flex-direction: column; justify-content: space-between; overflow: hidden;
  background: linear-gradient(135deg, #155e94 0%, #2470aa 60%, #0ea5e9 100%);
}
.exam-cover.matran-cover {
  background: linear-gradient(135deg, #0f6e8c 0%, #0284c7 62%, #10b981 100%);
}
.exam-cover::after {
  content: attr(data-num); position: absolute; right: 10px; bottom: -10px;
  font-size: 3.1rem; font-weight: 900; line-height: 1; opacity: 0.16; pointer-events: none;
}
.exam-cover-top { display: flex; justify-content: space-between; align-items: center; gap: 6px; position: relative; z-index: 1; }
.exam-cover-tag {
  font-size: 0.69rem; font-weight: 800; letter-spacing: 0.04em; text-transform: uppercase;
  padding: 2px 7px; border-radius: 6px; background: rgba(255,255,255,0.20);
}
.exam-cover-time { font-size: 0.72rem; font-weight: 700; opacity: 0.92; }
.exam-cover-label {
  position: relative; z-index: 1; font-size: 1.05rem; font-weight: 900; letter-spacing: -0.01em;
}

/* MapStudy Filled Inputs & Clean Card Borders */
.search-box, .short-inp, select.btn {
  background: var(--surface-2); border-color: var(--border);
}
.card { border-radius: 12px; }
.hero-banner {
  background: linear-gradient(135deg, var(--surface) 0%, var(--primary-soft) 100%);
  border: 1px solid var(--border-strong); border-radius: 16px;
}
[data-theme="dark"] .hero-banner {
  background: linear-gradient(135deg, var(--surface) 0%, rgba(21, 94, 148, 0.22) 100%);
}

/* MapStudy Floating Action Button (Công cụ học tập 3x3 grid) */
.prac-session-bar { top: 64px; }
.mob-drawer { z-index: 360; }
.toast-container { bottom: 80px; right: 20px; z-index: 410; }
body.has-mini-pod .toast-container { bottom: 136px; }
.map-fab-wrap {
  position: fixed; right: 20px; bottom: 20px; z-index: 250;
  display: flex; flex-direction: column; align-items: flex-end; gap: 10px;
  transition: bottom .22s var(--ease);
}
body.has-mini-pod .map-fab-wrap { bottom: 78px; }
body.has-mini-pod .back-top-btn { bottom: 81px; }
.back-top-btn { right: 76px; bottom: 23px; }
.map-fab {
  width: 48px; height: 48px; border-radius: 9999px; border: none; cursor: pointer;
  background: linear-gradient(135deg, #1d8cf8, #155e94); color: #ffffff;
  display: inline-flex; align-items: center; justify-content: center;
  box-shadow: 0 8px 22px rgba(21, 94, 148, 0.36);
  transition: transform .2s var(--ease), box-shadow .2s var(--ease);
}
.map-fab:hover { transform: scale(1.07); box-shadow: 0 12px 26px rgba(21, 94, 148, 0.45); }
.map-fab:active { transform: scale(0.95); }
.map-fab-menu {
  width: 245px; background: var(--surface); border: 1px solid var(--border-strong);
  border-radius: 14px; padding: 8px; box-shadow: var(--shadow-lg);
  display: none; flex-direction: column; gap: 3px;
  animation: celebPop .2s var(--ease);
}
.map-fab-menu.open { display: flex; }
.map-fab-hdr {
  font-size: 0.73rem; font-weight: 800; text-transform: uppercase; letter-spacing: 0.04em;
  color: var(--heading-navy); padding: 5px 8px 6px; border-bottom: 1px solid var(--border); margin-bottom: 3px;
}
.map-fab-item {
  display: flex; align-items: center; gap: 9px; width: 100%; text-align: left;
  padding: 8px 10px; border-radius: 9px; border: none; background: transparent;
  color: var(--text); font-size: 0.84rem; font-weight: 600; cursor: pointer; transition: all .14s;
}
.map-fab-item:hover { background: var(--primary-soft); color: var(--primary); }

/* Online CDN Charts & Server IP / Network Hub */
.net-pill-btn {
  display: inline-flex; align-items: center; gap: 5px;
  padding: 3px 10px; border-radius: 99px; border: 1px solid var(--border-strong);
  background: var(--surface); color: var(--heading-navy); font-size: 0.76rem; font-weight: 700;
  cursor: pointer; transition: all .15s var(--ease);
}
.net-pill-btn:hover { border-color: var(--primary); color: var(--primary); background: var(--primary-soft); }
.net-dot { width: 7px; height: 7px; border-radius: 50%; background: var(--text-muted); display: inline-block; }
.net-dot.live { background: #16a34a; box-shadow: 0 0 0 3px rgba(22, 163, 74, 0.22); }

.chart-grid { display: grid; grid-template-columns: repeat(2, 1fr); gap: 16px; margin-top: 8px; }
@media (max-width: 860px) { .chart-grid { grid-template-columns: 1fr; } }
.chart-panel {
  background: var(--surface-2); border: 1px solid var(--border); border-radius: 11px;
  padding: 12px 14px; position: relative; min-height: 220px; display: flex; flex-direction: column;
}
.chart-panel-title { font-size: 0.80rem; font-weight: 800; color: var(--heading-navy); margin-bottom: 8px; text-transform: uppercase; letter-spacing: 0.03em; }
.chart-canvas-wrap { position: relative; flex: 1; min-height: 180px; }

.net-modal-card { max-width: 700px !important; max-height: 88vh; overflow-y: auto; }
.net-section {
  background: var(--surface-2); border: 1px solid var(--border); border-radius: 12px;
  padding: 14px 16px; margin-bottom: 12px;
}
.net-qr-grid { display: flex; gap: 16px; align-items: center; flex-wrap: wrap; }
.net-qr-box {
  width: 132px; height: 132px; border-radius: 12px; background: #ffffff; padding: 8px;
  border: 1px solid var(--border-strong); display: flex; align-items: center; justify-content: center; flex-shrink: 0;
}
.net-code-cmd {
  font-family: 'JetBrains Mono', ui-monospace, monospace; font-size: 0.78rem;
  background: var(--surface); border: 1px solid var(--border-strong); border-radius: 8px;
  padding: 8px 10px; color: var(--text); word-break: break-all; margin: 6px 0;
}
.cdn-status-grid { display: grid; grid-template-columns: repeat(2, 1fr); gap: 8px; margin-top: 8px; }
@media (max-width: 560px) { .cdn-status-grid { grid-template-columns: 1fr; } }
.cdn-row {
  display: flex; align-items: center; justify-content: space-between; gap: 8px;
  padding: 7px 10px; border-radius: 8px; background: var(--surface); border: 1px solid var(--border);
  font-size: 0.80rem; font-weight: 600;
}
.res-link-grid { display: grid; grid-template-columns: repeat(2, 1fr); gap: 8px; margin-top: 8px; }
@media (max-width: 560px) { .res-link-grid { grid-template-columns: 1fr; } }
.res-link-btn {
  display: flex; align-items: center; justify-content: space-between; gap: 8px;
  padding: 9px 11px; border-radius: 9px; border: 1px solid var(--border-strong);
  background: var(--surface); color: var(--text); text-decoration: none;
  font-size: 0.81rem; font-weight: 700; transition: all .15s var(--ease);
}
.res-link-btn:hover { border-color: var(--primary); color: var(--primary); background: var(--primary-soft); }

/* Auth Wall & Admin Console */
body.auth-locked > header,
body.auth-locked > .sub-bar,
body.auth-locked > main,
body.auth-locked > .map-fab-wrap {
  filter: blur(7px); pointer-events: none; user-select: none;
}
.auth-overlay {
  position: fixed; inset: 0; z-index: 600;
  background: rgba(10, 16, 29, 0.56); backdrop-filter: blur(10px); -webkit-backdrop-filter: blur(10px);
  display: none; align-items: center; justify-content: center; padding: 18px;
}
.auth-overlay.open { display: flex; animation: fadeInOv .2s var(--ease); }
.auth-card {
  width: 100%; max-width: 440px; background: var(--surface); border: 1.5px solid var(--border-strong);
  border-radius: 18px; padding: 24px 26px; box-shadow: var(--shadow-lg);
  animation: celebPop .26s var(--ease);
}
.auth-hdr { display: flex; align-items: center; gap: 11px; margin-bottom: 14px; }
.auth-tabs {
  display: grid; grid-template-columns: 1fr 1fr; gap: 5px; padding: 4px;
  background: var(--surface-2); border-radius: 10px; border: 1px solid var(--border); margin-bottom: 14px;
}
.auth-tab {
  border: none; background: transparent; color: var(--text-muted); font-weight: 700; font-size: 0.85rem;
  padding: 7px 10px; border-radius: 7px; cursor: pointer; transition: all .15s;
}
.auth-tab.active { background: var(--primary); color: #ffffff; box-shadow: var(--shadow-sm); }
.auth-field { display: flex; flex-direction: column; gap: 4px; margin-bottom: 11px; font-size: 0.82rem; font-weight: 700; }
.auth-err {
  display: none; padding: 8px 11px; border-radius: 8px; margin-bottom: 11px;
  background: var(--danger-bg); color: var(--danger); font-size: 0.82rem; font-weight: 600;
}
.user-pill {
  display: inline-flex; align-items: center; gap: 5px; height: 34px; padding: 0 10px;
  border-radius: 9999px; border: 1px solid var(--border-strong); background: var(--surface);
  color: var(--heading-navy); font-size: 0.77rem; font-weight: 700; cursor: pointer;
  white-space: nowrap; transition: all .15s;
}
.user-pill:hover { border-color: var(--primary); color: var(--primary); background: var(--primary-soft); }
.user-pill.is-admin { background: var(--primary-soft); border-color: var(--primary); color: var(--primary); }
@media (max-width: 1380px) { .user-pill .up-txt { display: none; } .user-pill { width: 34px; padding: 0; justify-content: center; } }

.admin-modal-card { max-width: 820px !important; max-height: 90vh; overflow-y: auto; }
.admin-stat-row { display: grid; grid-template-columns: repeat(3, 1fr); gap: 10px; margin-bottom: 12px; }
@media (max-width: 600px) { .admin-stat-row { grid-template-columns: 1fr; } }
.admin-stat-box {
  background: var(--surface-2); border: 1px solid var(--border); border-radius: 10px; padding: 10px 12px;
}
.switch-row {
  display: flex; align-items: center; justify-content: space-between; gap: 10px; flex-wrap: wrap;
  padding: 8px 10px; border-radius: 9px; background: var(--surface); border: 1px solid var(--border);
  font-size: 0.83rem; font-weight: 600; margin-bottom: 6px;
}
.admin-table { width: 100%; border-collapse: collapse; font-size: 0.81rem; }
.admin-table th, .admin-table td { border: 1px solid var(--border); padding: 7px 9px; text-align: left; vertical-align: middle; }
.admin-table th { background: var(--surface-2); font-weight: 800; color: var(--heading-navy); }
.admin-acts { display: flex; gap: 5px; flex-wrap: wrap; }

</style>
</head>
<body>
<canvas class="celebrate-canvas" id="celebrationCanvas"></canvas>
<div class="scroll-prog" id="scrollProg"></div>
<div class="toast-container" id="toastBox"></div>

<!-- Full-Screen Exam Completion Celebration Overlay -->
<div class="celebrate-overlay" id="examCompleteOverlay" role="dialog" aria-modal="true" aria-label="Hoàn thành bài thi">
  <div class="celebrate-card">
    <div class="celebrate-badge" id="celebBadge">""" + render_svg_icon("award", 38) + """</div>
    <h2 class="celebrate-title" id="celebTitle">Chúc mừng bạn đã hoàn thành bài thi!</h2>
    <div class="celebrate-score" id="celebScore">0.00 / 10</div>
    <div class="celebrate-meta" id="celebMeta"></div>
    <div class="celebrate-pills" id="celebPills"></div>
    <div class="celebrate-actions">
      <button class="btn btn-primary" id="btnCloseCelebration">""" + render_svg_icon("eye", 16) + """<span id="celebCloseLbl">Xem chi tiết &amp; Giải thích</span></button>
      <button class="btn" id="btnCelebrationLobby">""" + render_svg_icon("rotate-ccw", 16) + """Chọn đề khác</button>
    </div>
  </div>
</div>

<!-- Custom Submit Confirmation Modal -->
<div class="modal-backdrop" id="submitModal">
  <div class="modal-card">
    <div style="display:flex;align-items:center;gap:10px;margin-bottom:8px;">
      <span class="stat-ico">""" + render_svg_icon("check-circle", 18) + """</span>
      <h3 style="margin:0;font-size:1.1rem;">Xác nhận nộp bài thi thử</h3>
    </div>
    <p id="submitModalBody" class="muted" style="margin:8px 0 16px;font-size:0.92rem;"></p>
    <div style="display:flex;justify-content:flex-end;gap:9px;">
      <button class="btn" id="btnCancelSubmit">Làm tiếp</button>
      <button class="btn btn-success" id="btnConfirmSubmit">Nộp bài ngay</button>
    </div>
  </div>
</div>

<header class="navbar">
  <div class="nav-inner">
    <div class="brand">
      <span class="brand-icon" id="brandIcon">K76</span>
      <span id="brandTitle">Triết học Mác – Lênin</span>
      <span class="brand-sub-tag" id="brandSubTag">HNUE</span>
    </div>
    <nav class="nav-tabs" id="navTabs">
      <span class="nav-glider" id="navGlider"></span>
      <button class="nav-btn active" data-tab="dash">""" + render_svg_icon("layout-dashboard", 16) + """Dashboard</button>
      <button class="nav-btn" data-tab="theory">""" + render_svg_icon("layers", 16) + """Lý thuyết &amp; Flashcard</button>
      <button class="nav-btn" data-tab="podcast" id="navPodcastBtn">""" + render_svg_icon("headphones", 16) + """Podcast</button>
      <button class="nav-btn" data-tab="practice" id="navPracticeBtn">""" + render_svg_icon("check-square", 16) + """<span>Ngân hàng câu hỏi (220)</span></button>
      <button class="nav-btn" data-tab="exam" id="navExamBtn">""" + render_svg_icon("clipboard-list", 16) + """<span>Thi thử 90 phút (10 Đề)</span></button>
    </nav>
    <div style="display:flex;align-items:center;gap:7px;flex-shrink:0;">
      <button class="user-pill" id="btnNavUser" style="display:none;" title="Tài khoản &amp; Quản trị Server">
        """ + render_svg_icon("user", 15) + """<span class="up-txt" id="navUserTxt">Tài khoản</span>
      </button>
      <button class="cmd-trigger" id="btnQuickSearch" title="Tìm nhanh Lý thuyết, Flashcard &amp; Câu hỏi (Ctrl+K)">
        """ + render_svg_icon("search", 15) + """<span class="cmd-txt">Tìm nhanh</span><span class="kbd">Ctrl K</span>
      </button>
      <button class="theme-btn" id="themeToggle" title="Chuyển chế độ Sáng / Tối">
        """ + render_svg_icon("moon", 15) + """<span>Giao diện Tối</span>
      </button>
      <button class="btn btn-sm mob-menu-btn" id="btnMobileMenu" aria-label="Mở menu điều hướng" style="padding:7px 10px;">
        """ + render_svg_icon("menu", 18) + """
      </button>
    </div>
  </div>
</header>

<div class="sub-bar">
  <div class="sub-bar-inner">
    <div class="sub-switch-shell" id="subjectSwitch">
      <button class="sub-btn active" data-sub="triet">""" + render_svg_icon("book-open", 16) + """<span>Triết học Mác – Lênin</span><span class="sub-chip">3 Ch • 10 Đề</span></button>
      <button class="sub-btn" data-sub="matran">""" + render_svg_icon("grid", 16) + """<span>Nhập môn Lý thuyết Ma trận</span><span class="sub-chip">7 Ch • 5 Đề</span></button>
    </div>
    <div class="sub-meta-row">
      <span id="subQuickHint"></span>
      <div style="display:flex;align-items:center;gap:8px;flex-wrap:wrap;">
        <span id="subUserBar" style="display:none;align-items:center;gap:6px;flex-wrap:wrap;">
          <button class="net-pill-btn" id="btnOpenAdmin" style="display:none;">""" + render_svg_icon("shield", 12) + """<span>Quản lý Server &amp; Thành viên</span></button>
          <button class="net-pill-btn" id="btnSubLogin" style="display:none;">""" + render_svg_icon("lock", 12) + """<span>Đăng nhập / Đăng ký</span></button>
          <button class="net-pill-btn" id="btnUserLogout" style="display:none;">""" + render_svg_icon("log-out", 12) + """<span id="subLogoutTxt">Đăng xuất</span></button>
        </span>
        <button class="net-pill-btn" id="btnOpenNetHub" title="Xem Server IP LAN, mã QR truy cập điện thoại và tài nguyên trực tuyến">
          <span class="net-dot" id="netBarDot"></span>
          """ + render_svg_icon("server", 12) + """
          <span id="netBarTxt">Server IP &amp; Tài nguyên mạng</span>
        </button>
        <span>Nhấn <strong>Ctrl + K</strong> để tìm nhanh</span>
      </div>
    </div>
  </div>
</div>

<!-- Mobile Navigation Drawer -->
<div class="mob-drawer" id="mobileNavDrawer" role="dialog" aria-modal="true" aria-label="Menu điều hướng">
  <div class="mob-drawer-panel">
    <div class="mob-drawer-hdr">
      <span>Menu học tập</span>
      <button class="btn btn-sm" id="btnCloseMobileMenu" aria-label="Đóng menu">Đóng</button>
    </div>
    <div class="mob-sub-box" id="mobSubjectSwitch">
      <div class="sub-lbl">Chọn môn học</div>
      <button class="mob-nav-btn active" data-sub="triet">""" + render_svg_icon("book-open", 16) + """Triết học Mác – Lênin</button>
      <button class="mob-nav-btn" data-sub="matran">""" + render_svg_icon("grid", 16) + """Nhập môn Lý thuyết Ma trận</button>
    </div>
    <button class="mob-nav-btn active" data-tab="dash">""" + render_svg_icon("layout-dashboard", 17) + """Dashboard</button>
    <button class="mob-nav-btn" data-tab="theory">""" + render_svg_icon("layers", 17) + """Lý thuyết &amp; Flashcard</button>
    <button class="mob-nav-btn" data-tab="podcast" id="mobPodcastBtn">""" + render_svg_icon("headphones", 17) + """Podcast ôn tập</button>
    <button class="mob-nav-btn" data-tab="practice" id="mobPracticeBtn">""" + render_svg_icon("check-square", 17) + """<span>Ngân hàng câu hỏi (220)</span></button>
    <button class="mob-nav-btn" data-tab="exam" id="mobExamBtn">""" + render_svg_icon("clipboard-list", 17) + """<span>Thi thử 90 phút (10 Đề)</span></button>
  </div>
</div>

<main class="container">
  <!-- MODULE 1: DASHBOARD -->
  <section id="mod-dash" class="module active">
    <div class="hero-banner">
      <div class="hero-left">
        <div class="ring-wrap" title="Tổng tiến độ hoàn thành">
          <svg class="ring-svg" viewBox="0 0 72 72">
            <defs>
              <linearGradient id="heroRingGrad" x1="0%" y1="0%" x2="100%" y2="100%">
                <stop offset="0%" stop-color="var(--primary)"/>
                <stop offset="100%" stop-color="var(--accent)"/>
              </linearGradient>
            </defs>
            <circle class="ring-bg" cx="36" cy="36" r="30"></circle>
            <circle class="ring-fg" id="heroRingFg" cx="36" cy="36" r="30" stroke-dasharray="188.5" stroke-dashoffset="188.5"></circle>
          </svg>
          <div class="ring-txt" id="heroRingPct">0%</div>
        </div>
        <div>
          <div style="display:flex;align-items:center;gap:10px;flex-wrap:wrap;margin-bottom:4px;">
            <h1 class="hero-title" id="heroTitle" style="margin:0;">Không gian ôn thi Triết học Mác – Lênin</h1>
            <span class="streak-pill" id="heroStreakBadge" title="Số ngày học liên tiếp và hoạt động hôm nay">""" + render_svg_icon("flame", 14) + """<span>0 ngày</span></span>
          </div>
          <p class="hero-sub" id="heroSub"></p>
        </div>
      </div>
      <div class="hero-actions">
        <button class="btn btn-primary btn-sm" id="heroGoTheory">""" + render_svg_icon("book-open", 15) + """Học Lý thuyết</button>
        <button class="btn btn-sm" id="heroGoFc">""" + render_svg_icon("layers", 15) + """Ôn Flashcard</button>
        <button class="btn btn-sm" id="heroGoExam">""" + render_svg_icon("play", 15) + """<span id="heroExamLbl">Thi thử 90 phút</span></button>
      </div>
    </div>

    <div class="countdown-section">
      <div class="map-heading">
        <h2 class="map-heading-left"><span class="map-heading-bar amber"></span>Đếm ngược kỳ thi Cuối kỳ I – K76</h2>
        <button class="map-more-link" id="btnOpenCountdownModal">Tuỳ chỉnh ngày thi</button>
      </div>
      <div class="countdown-grid" id="dashCountdownGrid"></div>
    </div>

    <div class="grid-4" id="dashStats"></div>

    <div class="grid-2" style="margin-top:4px;">
      <div class="card">
        <div class="map-heading">
          <h3 class="map-heading-left"><span class="map-heading-bar teal"></span>Tiến độ theo Chương</h3>
          <button class="map-more-link" id="btnDashViewTheory">Học ngay</button>
        </div>
        <div id="dashChapterProg"></div>
      </div>
      <div class="card">
        <div class="map-heading">
          <h3 class="map-heading-left"><span class="map-heading-bar amber"></span>Ôn tập câu hay sai (<span id="wrongCountBadge">0</span>)</h3>
          <div style="display:flex;gap:8px;">
            <button class="btn btn-primary btn-sm" id="btnDrillWrong">""" + render_svg_icon("refresh-cw", 14) + """Luyện lại câu sai</button>
            <button class="btn btn-sm" id="btnClearWrong">""" + render_svg_icon("trash-2", 14) + """Xóa</button>
          </div>
        </div>
        <p class="muted" style="margin:6px 0 0;">Tự động tổng hợp toàn bộ các câu làm sai ở Ngân hàng và Thi thử để bạn ôn lại tập trung.</p>
        <div id="wrongPreview" style="margin-top:10px;max-height:220px;overflow-y:auto;"></div>
      </div>
    </div>

    <div class="card" id="dashChartCard">
      <div class="map-heading">
        <h3 class="map-heading-left"><span class="map-heading-bar"></span>Biểu đồ Phân tích Kết quả (Chart.js CDN)</h3>
        <span class="badge teal" id="chartCdnStatus">Đang kiểm tra mạng...</span>
      </div>
      <div class="chart-grid">
        <div class="chart-panel">
          <div class="chart-panel-title">Tỉ lệ chính xác theo Chương (%)</div>
          <div class="chart-canvas-wrap"><canvas id="chartChapter"></canvas></div>
        </div>
        <div class="chart-panel">
          <div class="chart-panel-title">Xu hướng điểm Thi thử (thang 10)</div>
          <div class="chart-canvas-wrap"><canvas id="chartExam"></canvas></div>
        </div>
      </div>
    </div>

    <div class="card">
      <div class="map-heading">
        <h3 class="map-heading-left"><span class="map-heading-bar"></span><span id="dashHistoryTitle">Lịch sử điểm số các bài Thi thử</span></h3>
        <div style="display:flex;gap:8px;flex-wrap:wrap;">
          <input type="file" id="importProgressFile" accept=".json,application/json" style="display:none;">
          <button class="btn btn-sm" id="btnDashNetHub" title="Đồng bộ tiến độ qua Server IP hoặc mở tài nguyên trực tuyến">""" + render_svg_icon("globe", 14) + """Server IP &amp; Mạng</button>
          <button class="btn btn-sm" id="btnExportProgress" title="Tải file sao lưu tiến độ (.json) để giữ trên iPhone/máy khác">""" + render_svg_icon("download", 14) + """Sao lưu tiến độ</button>
          <button class="btn btn-sm" id="btnImportProgress" title="Khôi phục tiến độ từ file .json đã lưu">""" + render_svg_icon("upload", 14) + """Khôi phục</button>
          <button class="btn btn-sm" id="btnResetAll">""" + render_svg_icon("rotate-ccw", 14) + """Đặt lại tiến độ</button>
        </div>
      </div>
      <div class="tbl-wrap" id="dashHistory"></div>
    </div>
  </section>

  <!-- MODULE 2: LÝ THUYẾT & FLASHCARD -->
  <section id="mod-theory" class="module">
    <div class="card" style="display:flex;justify-content:space-between;align-items:center;gap:12px;flex-wrap:wrap;">
      <div class="pill-row" id="theoryModePills">
        <button class="pill active" data-tmode="summary">""" + render_svg_icon("book-open", 15) + """Tóm tắt hệ thống &amp; Bảng so sánh</button>
        <button class="pill" data-tmode="flashcard">""" + render_svg_icon("layers", 15) + """<span>Flashcard thông minh (<span id="fcTotalCount">0</span> thẻ)</span></button>
      </div>
      <div class="pill-row" id="theoryChPills">
        <button class="pill active" data-ch="1">Chương 1</button>
        <button class="pill" data-ch="2">Chương 2</button>
        <button class="pill" data-ch="3">Chương 3</button>
      </div>
    </div>

    <!-- Submode A: Tóm tắt hệ thống -->
    <div id="view-summary">
      <div class="sidebar-toggle-bar">
        <button class="btn btn-sm" id="btnToggleSidebar">""" + render_svg_icon("menu", 15) + """Hiện / Ẩn Mục lục &amp; Tìm kiếm</button>
      </div>
      <div class="theory-layout">
        <aside class="card theory-sidebar" id="theorySidebar">
          <div class="search-wrap">
            <span class="search-ico">""" + render_svg_icon("search", 16) + """</span>
            <input type="search" id="theorySearch" class="search-box" placeholder="Tìm khái niệm, từ khóa...">
          </div>
          <div id="theoryReadStats" class="muted" style="font-size:0.8rem;margin:10px 0 6px;"></div>
          <div id="theoryOutline"></div>
        </aside>
        <div>
          <div class="theory-toolbar">
            <span class="muted" id="theoryChLabel" style="font-weight:600;color:var(--text);"></span>
            <div style="display:flex;align-items:center;gap:6px;">
              <span class="muted" style="font-size:0.82rem;display:inline-flex;align-items:center;gap:4px;">""" + render_svg_icon("type", 14) + """Cỡ chữ:</span>
              <button class="btn btn-sm" id="btnFontDec" title="Thu nhỏ cỡ chữ">A-</button>
              <button class="btn btn-sm" id="btnFontReset" title="Mặc định">A</button>
              <button class="btn btn-sm" id="btnFontInc" title="Phóng to cỡ chữ">A+</button>
              <button class="btn btn-sm" id="btnFocusTheory" title="Chế độ đọc tập trung (Ẩn/hiện mục lục)">""" + render_svg_icon("maximize-2", 14) + """<span>Tập trung</span></button>
            </div>
          </div>
          <div id="theoryContent"></div>
        </div>
      </div>
    </div>

    <!-- Submode B: Flashcard thông minh -->
    <div id="view-flashcard" style="display:none;">
      <div class="card">
        <div style="display:flex;justify-content:space-between;align-items:center;gap:10px;flex-wrap:wrap;">
          <div class="pill-row" id="fcStatusFilter">
            <button class="pill active" data-fstat="all">Tất cả</button>
            <button class="pill" data-fstat="unmastered">Chưa thuộc</button>
            <button class="pill" data-fstat="again">Cần học lại</button>
            <button class="pill" data-fstat="good">Đang nhớ</button>
            <button class="pill" data-fstat="easy">Đã thuộc</button>
          </div>
          <div style="display:flex;gap:8px;align-items:center;flex-wrap:wrap;">
            <span class="muted" id="fcCounter">0 / 0</span>
            <button class="btn btn-sm" id="btnFcShuffle">""" + render_svg_icon("shuffle", 15) + """Trộn thẻ</button>
            <button class="btn btn-sm" id="btnFcResetCh">""" + render_svg_icon("rotate-ccw", 14) + """Học lại chương</button>
          </div>
        </div>
        <div class="seg-bar" id="fcSegBar">
          <div class="seg-easy" style="width:0%"></div>
          <div class="seg-good" style="width:0%"></div>
          <div class="seg-again" style="width:0%"></div>
        </div>
        <div class="muted" id="fcSegLegend" style="font-size:0.78rem;"></div>
      </div>

      <div class="fc-stage">
        <div class="fc-card" id="fcCard" title="Nhấn hoặc bấm phím Space để lật thẻ">
          <div class="fc-face front">
            <div class="fc-meta">
              <span class="badge" id="fcTopicBadge">Chủ đề</span>
              <span class="badge teal" id="fcStatusBadge">Chưa học</span>
            </div>
            <div class="fc-front-text" id="fcFront">Chọn chương để bắt đầu học Flashcard</div>
            <div class="muted" style="text-align:center;">Nhấn thẻ hoặc bấm <strong>Space</strong> để lật • Phím <strong>← / →</strong> để chuyển thẻ</div>
          </div>
          <div class="fc-face back">
            <div class="fc-meta">
              <span class="badge" id="fcTypeBadge">Khái niệm</span>
              <span class="muted">Mặt sau – Kiến thức chuẩn</span>
            </div>
            <div class="fc-back-text" id="fcBack"></div>
            <div class="muted" style="text-align:center;">Phím tắt đánh giá: <strong>1</strong> Chưa thuộc • <strong>2</strong> Đang nhớ • <strong>3</strong> Đã thuộc</div>
          </div>
        </div>

        <div class="fc-controls">
          <button class="btn" id="btnFcPrev">""" + render_svg_icon("chevron-left", 16) + """Thẻ trước</button>
          <button class="btn btn-danger" data-rate="again">""" + render_svg_icon("rotate-ccw", 15) + """1. Chưa thuộc</button>
          <button class="btn btn-warn" data-rate="good">""" + render_svg_icon("clock", 15) + """2. Đang nhớ</button>
          <button class="btn btn-success" data-rate="easy">""" + render_svg_icon("check-circle", 15) + """3. Đã thuộc</button>
          <button class="btn" id="btnFcNext">Thẻ sau""" + render_svg_icon("chevron-right", 16) + """</button>
          <button class="btn" id="btnFcSpeak" title="Đọc to mặt thẻ đang hiển thị">""" + render_svg_icon("volume-2", 15) + """Đọc thẻ</button>
        </div>
      </div>
    </div>
  </section>

  <!-- MODULE 3: NGÂN HÀNG CÂU HỎI -->
  <section id="mod-practice" class="module">
    <div class="card">
      <div style="display:flex;justify-content:space-between;align-items:center;gap:12px;flex-wrap:wrap;">
        <div class="pill-row">
          <label><strong>Phạm vi:</strong>
            <select id="pracCh" class="btn btn-sm">
              <option value="all">Tổng hợp 3 Chương (220 câu)</option>
              <option value="1">Chương 1 (60 câu)</option>
              <option value="2">Chương 2 (80 câu)</option>
              <option value="3">Chương 3 (80 câu)</option>
              <option value="wrong">Chỉ ôn các câu hay sai</option>
            </select>
          </label>
          <label><strong>Cấp độ:</strong>
            <select id="pracLvl" class="btn btn-sm">
              <option value="all">Tất cả cấp độ</option>
              <option value="NB">Nhận biết</option>
              <option value="TH">Thông hiểu</option>
              <option value="VD">Vận dụng</option>
            </select>
          </label>
          <label style="display:inline-flex;align-items:center;gap:5px;font-size:0.85rem;cursor:pointer;">
            <input type="checkbox" id="pracUnansweredOnly"> Chỉ câu chưa làm
          </label>
          <label style="display:inline-flex;align-items:center;gap:5px;font-size:0.85rem;cursor:pointer;">
            <input type="checkbox" id="pracShuffleQ"> Trộn câu hỏi
          </label>
          <label id="pracShuffleOptWrap" style="display:inline-flex;align-items:center;gap:5px;font-size:0.85rem;cursor:pointer;">
            <input type="checkbox" id="pracShuffleOpt"> Đảo A/B/C/D
          </label>
        </div>
        <div style="display:flex;gap:8px;align-items:center;">
          <span class="badge" id="pracScoreBadge">Đúng: 0 / 0</span>
          <button class="btn btn-primary btn-sm" id="btnPracStart">""" + render_svg_icon("refresh-cw", 14) + """Làm mới</button>
        </div>
      </div>
    </div>
    <div class="prac-session-bar" id="pracSessionBar" style="display:none;">
      <span class="muted" id="pracSessText" style="font-size:0.82rem;font-weight:600;color:var(--text);">Tiến độ phiên luyện: 0 / 0</span>
      <div class="prac-prog-track"><div class="prac-prog-ok" id="pracProgOk" style="width:0%"></div><div class="prac-prog-bad" id="pracProgBad" style="width:0%"></div></div>
      <span class="badge teal" id="pracSessAcc">0% chính xác</span>
    </div>
    <div id="pracList"></div>
    <div id="pracMoreWrap" style="display:none;justify-content:center;gap:10px;margin-top:14px;">
      <button class="btn btn-primary" id="btnPracMore">""" + render_svg_icon("chevron-down", 15) + """<span>Xem thêm 20 câu</span></button>
      <button class="btn" id="btnPracAll">Hiện tất cả</button>
    </div>
  </section>

  <!-- MODULE 4: THI THỬ 10 ĐỀ x 80 CÂU -->
  <section id="mod-exam" class="module">
    <div id="examLobby" class="card">
      <div class="map-heading">
        <h2 class="map-heading-left"><span class="map-heading-bar"></span><span id="examLobbyTitle">Phòng Thi Thử Trực Tuyến</span></h2>
        <button class="btn btn-primary btn-sm" id="btnRandomExam">""" + render_svg_icon("sparkles", 15) + """<span id="randomExamLbl">Tạo đề ngẫu nhiên theo chuẩn Ma trận</span></button>
      </div>
      <p class="muted" id="examLobbySub" style="margin:0 0 14px;"></p>
      <div class="grid-4" id="examGrid"></div>
    </div>

    <div id="examRoom" style="display:none;">
      <div id="examResultBanner" class="card" style="display:none;"></div>
      <div class="exam-shell">
        <div>
          <div class="card" style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px;">
            <div>
              <strong id="examTitleLbl" style="font-size:1.05rem;color:var(--primary);">Đề thi thử</strong>
              <span class="muted" id="examSubLbl" style="margin-left:8px;"></span>
            </div>
            <div style="display:flex;gap:8px;flex-wrap:wrap;" id="examTopActions">
              <label style="display:inline-flex;align-items:center;gap:5px;font-size:0.83rem;cursor:pointer;" title="Tự chuyển sang câu kế tiếp sau khi chọn đáp án">
                <input type="checkbox" id="chkAutoNext"> Tự chuyển câu
              </label>
              <button class="btn btn-sm" id="btnToggleViewMode">""" + render_svg_icon("eye", 15) + """Chế độ: Từng câu</button>
              <button class="btn btn-sm" id="btnExitExam">""" + render_svg_icon("chevron-left", 15) + """Chọn đề khác</button>
            </div>
          </div>
          <div id="examReviewFilter" class="card" style="display:none;">
            <div class="pill-row">
              <button class="pill active" data-rfilt="all" id="rfiltAllBtn">""" + render_svg_icon("filter", 14) + """<span>Tất cả</span></button>
              <button class="pill" data-rfilt="wrong">""" + render_svg_icon("x-circle", 14) + """Chỉ xem câu làm sai</button>
              <button class="pill" data-rfilt="flagged">""" + render_svg_icon("flag", 14) + """Chỉ xem câu đã cắm cờ</button>
            </div>
          </div>
          <div id="examQuestionsContainer"></div>
          <div id="examPager" class="card" style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px;">
            <button class="btn" id="btnExamPrev">""" + render_svg_icon("chevron-left", 16) + """Câu trước</button>
            <button class="btn btn-warn" id="btnExamFlag">""" + render_svg_icon("flag", 15) + """Cắm cờ xem lại</button>
            <button class="btn btn-primary" id="btnExamNext">Câu tiếp""" + render_svg_icon("chevron-right", 16) + """</button>
          </div>
          <div class="muted" id="examShortcutHint" style="font-size:0.8rem;text-align:center;margin-top:6px;">
            Phím tắt khi thi: <strong>A / B / C / D</strong> chọn đáp án • <strong>← / →</strong> chuyển câu • <strong>F</strong> cắm cờ
          </div>
        </div>

        <aside class="card exam-sidebar">
          <div class="prog-bar" style="margin:0 0 10px;height:6px;" title="Tiến độ hoàn thành bài thi">
            <div class="prog-fill" id="examSideProgFill" style="width:0%"></div>
          </div>
          <div class="timer-box" id="examTimerBox">
            """ + render_svg_icon("clock", 22) + """<span id="examTimer">90:00</span>
          </div>
          <div style="display:flex;justify-content:space-between;font-size:0.84rem;margin-bottom:6px;">
            <span>Đã làm: <strong id="palDoneCnt">0</strong>/<span id="palTotCnt">80</span></span>
            <span>Cắm cờ: <strong id="palFlagCnt">0</strong></span>
          </div>
          <div class="palette-grid" id="examPalette"></div>
          <div class="pal-legend">
            <span class="leg-item"><span class="leg-dot done"></span>Đã làm</span>
            <span class="leg-item"><span class="leg-dot flag"></span>Cắm cờ</span>
            <span class="leg-item"><span class="leg-dot todo"></span>Chưa làm</span>
          </div>
          <button class="btn btn-success" style="width:100%;" id="btnSubmitExam">""" + render_svg_icon("check-circle", 16) + """Nộp bài &amp; Chấm điểm</button>
        </aside>
      </div>
    </div>
  </section>

  <!-- MODULE 5: PODCAST ÔN TẬP -->
  <section id="mod-podcast" class="module">
    <div class="card" style="display:flex;justify-content:space-between;align-items:center;gap:12px;flex-wrap:wrap;">
      <div class="pill-row" id="podFilterPills">
        <button class="pill active" data-pch="all">Tất cả (13 tập)</button>
        <button class="pill" data-pch="1">Chương 1</button>
        <button class="pill" data-pch="2">Chương 2</button>
        <button class="pill" data-pch="3">Chương 3</button>
      </div>
      <div style="display:flex;align-items:center;gap:8px;flex-wrap:wrap;">
        <select id="podVoiceSelect" class="btn btn-sm" style="max-width:240px;" title="Chọn giọng đọc Tiếng Việt"></select>
        <select id="podStyleSelect" class="btn btn-sm" style="max-width:190px;" title="Chọn chất giọng">
          <option value="natural">Chất giọng: Tự nhiên</option>
          <option value="warm">Chất giọng: Trầm ấm</option>
          <option value="bright">Chất giọng: Trong trẻo</option>
          <option value="news">Chất giọng: Phát thanh viên</option>
          <option value="story">Chất giọng: Kể chuyện chậm rãi</option>
        </select>
        <button class="btn btn-sm" id="btnPodPreview" title="Nghe thử giọng đã chọn">""" + render_svg_icon("volume-2", 14) + """<span>Nghe thử</span></button>
        <select id="podSleepSelect" class="btn btn-sm" title="Hẹn giờ tắt">
          <option value="0">Hẹn giờ: Tắt</option>
          <option value="15">Tắt sau 15 phút</option>
          <option value="30">Tắt sau 30 phút</option>
          <option value="45">Tắt sau 45 phút</option>
        </select>
      </div>
    </div>

    <div class="pod-layout">
      <aside class="card">
        <div class="map-heading" style="margin-bottom:10px;">
          <h3 class="map-heading-left" style="font-size:0.94rem;"><span class="map-heading-bar teal"></span>Danh sách tập Podcast</h3>
        </div>
        <div class="pod-ep-list" id="podEpList"></div>
      </aside>

      <div>
        <div class="pod-hero">
          <div style="display:flex;justify-content:space-between;align-items:flex-start;gap:12px;flex-wrap:wrap;">
            <div>
              <span class="badge" id="podEpBadge">Chương 1</span>
              <h2 style="margin:6px 0 4px;font-size:1.18rem;font-weight:800;" id="podCurTitle">Chọn tập Podcast để nghe</h2>
              <div class="muted" id="podStatusLbl">Sử dụng giọng đọc tích hợp của trình duyệt (hoạt động 100% offline)</div>
            </div>
            <span class="badge teal" id="podProgLbl">0 / 0 câu</span>
          </div>
          <div style="display:flex;align-items:center;gap:10px;margin:12px 0 6px;">
            <span class="muted" style="font-size:0.76rem;min-width:44px;" id="podSeekCur">Câu 1</span>
            <input type="range" id="podSeek" min="0" max="1" value="0" style="flex:1;accent-color:var(--primary);cursor:pointer;height:6px;" title="Kéo để tua đến đoạn bất kỳ">
            <span class="muted" style="font-size:0.76rem;min-width:44px;text-align:right;" id="podSeekMax">0</span>
          </div>
          <div class="pod-ctrl-bar">
            <div style="display:flex;gap:7px;flex-wrap:wrap;align-items:center;">
              <button class="btn btn-sm" id="btnPodPrev" title="Tập trước">""" + render_svg_icon("skip-back", 15) + """</button>
              <button class="btn btn-primary btn-sm" id="btnPodPlayPause">""" + render_svg_icon("play", 15) + """<span>Nghe ngay</span></button>
              <button class="btn btn-sm" id="btnPodStop" title="Dừng hẳn">""" + render_svg_icon("square", 14) + """</button>
              <button class="btn btn-sm" id="btnPodNext" title="Tập tiếp theo">""" + render_svg_icon("skip-forward", 15) + """</button>
              <div style="display:inline-flex;align-items:center;gap:6px;margin-left:4px;color:var(--text-muted);" title="Âm lượng giọng đọc">
                """ + render_svg_icon("volume-2", 15) + """
                <input type="range" id="podVolume" min="0" max="1" step="0.05" value="1" style="width:82px;accent-color:var(--primary);cursor:pointer;height:5px;">
              </div>
            </div>
            <div class="pill-row" id="podSpeedPills">
              <button class="pill" data-rate="0.85">0.85x</button>
              <button class="pill active" data-rate="1">1.0x</button>
              <button class="pill" data-rate="1.2">1.2x</button>
              <button class="pill" data-rate="1.5">1.5x</button>
            </div>
          </div>
        </div>

        <div class="card">
          <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:10px;flex-wrap:wrap;gap:8px;">
            <strong style="font-size:0.94rem;">Nội dung bài nói (Bấm vào câu bất kỳ để nghe từ đoạn đó)</strong>
            <label style="display:inline-flex;align-items:center;gap:5px;font-size:0.82rem;cursor:pointer;">
              <input type="checkbox" id="chkPodAutoNext" checked> Tự chuyển tập kế tiếp
            </label>
          </div>
          <div class="pod-transcript" id="podTranscript"></div>
        </div>
      </div>
    </div>
  </section>
</main>

<!-- Command Palette Quick Search Modal (Ctrl+K) -->
<div class="cmd-backdrop" id="cmdModal" role="dialog" aria-modal="true" aria-label="Tìm kiếm nhanh">
  <div class="cmd-box">
    <div class="cmd-input-row">
      <span style="color:var(--text-muted);display:inline-flex;">""" + render_svg_icon("search", 18) + """</span>
      <input type="search" id="cmdInput" class="cmd-input" placeholder="Tìm nhanh khái niệm lý thuyết, flashcard, câu hỏi...">
      <span class="kbd">ESC</span>
    </div>
    <div class="cmd-results" id="cmdResults"></div>
    <div class="cmd-foot">
      <span><strong>↑↓</strong> chọn • <strong>Enter</strong> mở mục</span>
      <span id="cmdHintCount">Gõ từ khóa để tìm kiếm tức thì</span>
    </div>
  </div>
</div>

<!-- Back To Top Floating Button -->
<button class="back-top-btn" id="btnBackTop" title="Lên đầu trang" aria-label="Lên đầu trang">""" + render_svg_icon("arrow-up", 18) + """</button>

<!-- MapStudy Floating Study Tools Action Button (3x3 Grid FAB) -->
<div class="map-fab-wrap" id="mapFabWrap">
  <div class="map-fab-menu" id="mapFabMenu" role="menu" aria-label="Công cụ học tập">
    <div class="map-fab-hdr">Công cụ học tập nhanh</div>
    <button class="map-fab-item" id="fabQuickSearch">""" + render_svg_icon("search", 15) + """Tìm nhanh toàn bộ (Ctrl+K)</button>
    <button class="map-fab-item" id="fabCountdown">""" + render_svg_icon("calendar", 15) + """Đặt ngày thi đếm ngược</button>
    <button class="map-fab-item" id="fabDrillWrong">""" + render_svg_icon("refresh-cw", 15) + """Luyện lại câu hay sai</button>
    <button class="map-fab-item" id="fabRandomExam">""" + render_svg_icon("sparkles", 15) + """Tạo đề thi ngẫu nhiên</button>
    <button class="map-fab-item" id="fabToggleFocus">""" + render_svg_icon("maximize-2", 15) + """Chế độ đọc tập trung</button>
    <button class="map-fab-item" id="fabNetHub">""" + render_svg_icon("server", 15) + """Server IP &amp; Tài nguyên mạng</button>
  </div>
  <button class="map-fab" id="btnMapFab" title="Công cụ học tập" aria-label="Mở công cụ học tập">
    """ + render_svg_icon("grid-3x3", 22) + """
  </button>
</div>

<!-- Exam Countdown Date Customizer Modal -->
<div class="modal-backdrop" id="countdownModal">
  <div class="modal-card">
    <div style="display:flex;align-items:center;gap:10px;margin-bottom:8px;">
      <span class="stat-ico">""" + render_svg_icon("calendar", 18) + """</span>
      <h3 style="margin:0;font-size:1.08rem;">Tuỳ chỉnh ngày thi đếm ngược</h3>
    </div>
    <p class="muted" style="margin:4px 0 14px;font-size:0.86rem;">Chọn ngày thi dự kiến của bạn để đồng hồ đếm ngược hiển thị chính xác theo lịch cá nhân.</p>
    <div style="display:flex;flex-direction:column;gap:11px;margin-bottom:16px;">
      <label style="font-size:0.85rem;font-weight:700;display:flex;flex-direction:column;gap:5px;">
        <span>Triết học Mác – Lênin</span>
        <input type="datetime-local" id="cdInputTriet" class="short-inp" style="flex:none;">
      </label>
      <label style="font-size:0.85rem;font-weight:700;display:flex;flex-direction:column;gap:5px;">
        <span>Nhập môn Lý thuyết Ma trận</span>
        <input type="datetime-local" id="cdInputMatran" class="short-inp" style="flex:none;">
      </label>
    </div>
    <div style="display:flex;justify-content:flex-end;gap:8px;">
      <button class="btn btn-sm" id="btnCdReset">Mặc định</button>
      <button class="btn btn-sm" id="btnCdCancel">Đóng</button>
      <button class="btn btn-primary btn-sm" id="btnCdSave">Lưu ngày thi</button>
    </div>
  </div>
</div>

<!-- Server IP & Online CDN Resource Upgrade Modal -->
<div class="modal-backdrop" id="netHubModal" role="dialog" aria-modal="true" aria-label="Server IP và Tài nguyên mạng">
  <div class="modal-card net-modal-card">
    <div style="display:flex;align-items:center;justify-content:space-between;gap:10px;margin-bottom:12px;">
      <div style="display:flex;align-items:center;gap:10px;">
        <span class="stat-ico">""" + render_svg_icon("server", 18) + """</span>
        <div>
          <h3 style="margin:0;font-size:1.08rem;">Server IP Nội bộ &amp; Tài nguyên Trực tuyến</h3>
          <div class="muted" style="font-size:0.80rem;">Tự mở server qua IP để học trên điện thoại/iPad &amp; nâng cấp thư viện CDN từ mạng</div>
        </div>
      </div>
      <button class="btn btn-sm" id="btnCloseNetHub">Đóng</button>
    </div>

    <div class="net-section">
      <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap;margin-bottom:10px;">
        <strong style="font-size:0.92rem;color:var(--heading-navy);">1. Liên kết Truy cập &amp; Mã QR Chia sẻ (Chế độ Khách)</strong>
        <span class="badge" id="netServerBadge">Đang kiểm tra kết nối...</span>
      </div>
      <div class="net-qr-grid">
        <div class="net-qr-box" title="Quét mã QR bằng camera điện thoại để mở trang học tập">
          <canvas id="netQrCanvas" width="116" height="116"></canvas>
        </div>
        <div style="flex:1;min-width:230px;">
          <div style="display:flex;gap:8px;flex-wrap:wrap;margin-bottom:8px;" id="netIpInputsRow">
            <label style="flex:2 1 130px;font-size:0.78rem;font-weight:700;">
              <span>Địa chỉ IP LAN / Tên miền</span>
              <input type="text" id="netCustomIp" class="short-inp" style="width:100%;margin-top:3px;padding:6px 10px;font-size:0.85rem;" value="192.168.1.10" placeholder="Ví dụ: 192.168.1.10">
            </label>
            <label style="flex:1 1 80px;font-size:0.78rem;font-weight:700;">
              <span>Cổng (Port)</span>
              <input type="text" id="netCustomPort" class="short-inp" style="width:100%;margin-top:3px;padding:6px 10px;font-size:0.85rem;" value="8080" placeholder="8080">
            </label>
          </div>
          <div style="display:flex;gap:6px;flex-wrap:wrap;align-items:center;">
            <input type="text" id="netShareUrl" class="short-inp" readonly style="flex:1;padding:6px 10px;font-size:0.82rem;font-family:'JetBrains Mono',monospace;" value="http://192.168.1.10:8080/">
            <button class="btn btn-primary btn-sm" id="btnCopyServerUrl">""" + render_svg_icon("copy", 14) + """Sao chép Link</button>
          </div>
          <div id="netVisitorNote" class="muted" style="font-size:0.79rem;margin-top:7px;">
            Người dùng cần đăng nhập/đăng ký để học (chỉ tài khoản Admin mới có quyền quản lý Server &amp; Thành viên).
          </div>
          <div id="netServerActions" style="display:none;gap:7px;flex-wrap:wrap;margin-top:9px;">
            <button class="btn btn-sm" id="btnSyncPush">""" + render_svg_icon("upload", 13) + """Lưu tiến độ lên Tài khoản</button>
            <button class="btn btn-sm" id="btnSyncPull">""" + render_svg_icon("download", 13) + """Tải tiến độ Tài khoản</button>
            <button class="btn btn-primary btn-sm" id="btnHubAdmin" style="display:none;">""" + render_svg_icon("shield", 13) + """Bảng Quản trị Admin</button>
            <button class="btn btn-success btn-sm" id="btnServerRebuild" style="display:none;">""" + render_svg_icon("refresh-cw", 13) + """Nâng cấp &amp; Build lại Web từ mạng</button>
          </div>
        </div>
      </div>
      <div id="netCliWrap" style="margin-top:10px;display:none;">
        <div class="muted" style="font-size:0.78rem;font-weight:700;">Lệnh mở Server IP &amp; Link công cộng (có Đăng nhập / Quản lý Admin):</div>
        <div class="net-code-cmd" id="netCliCmd">python3 workspace/server.py --ip 0.0.0.0 --port 8080 --build --update-online --public</div>
      </div>
    </div>

    <div class="net-section">
      <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap;margin-bottom:6px;">
        <strong style="font-size:0.92rem;color:var(--heading-navy);">2. Thư viện &amp; Tài nguyên nâng cấp trên mạng (CDN)</strong>
        <button class="btn btn-sm" id="btnReloadCdn">""" + render_svg_icon("refresh-cw", 13) + """Nạp lại tài nguyên mạng</button>
      </div>
      <div class="cdn-status-grid" id="cdnStatusGrid"></div>
    </div>

    <div class="net-section" style="margin-bottom:0;">
      <strong style="font-size:0.92rem;color:var(--heading-navy);">3. Kho tài liệu &amp; Công cụ học tập trực tuyến</strong>
      <div class="res-link-grid">
        <a class="res-link-btn" href="https://drive.google.com/drive/folders/1t3BTfJB9shTqvhkLqmRq3ajSccWvLWdB" target="_blank" rel="noopener noreferrer">
          <span>Kho tài liệu Google Drive K76</span>""" + render_svg_icon("globe", 14) + """
        </a>
        <a class="res-link-btn" href="https://matrixcalc.org/vi/" target="_blank" rel="noopener noreferrer">
          <span>Máy tính Ma trận Online (MatrixCalc)</span>""" + render_svg_icon("grid", 14) + """
        </a>
        <a class="res-link-btn" href="https://www.symbolab.com/solver/matrix-calculator" target="_blank" rel="noopener noreferrer">
          <span>Giải chi tiết Ma trận (Symbolab)</span>""" + render_svg_icon("sparkles", 14) + """
        </a>
        <a class="res-link-btn" href="https://www.geogebra.org/scientific" target="_blank" rel="noopener noreferrer">
          <span>Công cụ tính toán GeoGebra Online</span>""" + render_svg_icon("bar-chart", 14) + """
        </a>
      </div>
    </div>
  </div>
</div>

<!-- Authentication Wall (Setup First Admin / Login / Register) -->
<div class="auth-overlay" id="authOverlay" role="dialog" aria-modal="true" aria-label="Đăng nhập hoặc Đăng ký">
  <div class="auth-card">
    <div class="auth-hdr">
      <span class="brand-icon" style="flex-shrink:0;">K76</span>
      <div style="flex:1;min-width:0;">
        <h3 style="margin:0;font-size:1.08rem;" id="authTitle">Đăng nhập Ôn Thi K76 HNUE</h3>
        <div class="muted" style="font-size:0.80rem;" id="authSubtitle">Đăng nhập tài khoản để truy cập hệ thống ôn tập</div>
      </div>
      <button class="btn btn-sm" id="btnAuthClose" style="display:none;">Đóng</button>
    </div>

    <div class="auth-tabs" id="authTabs">
      <button class="auth-tab active" type="button" data-amode="login">Đăng nhập</button>
      <button class="auth-tab" type="button" data-amode="register" id="tabAuthReg">Đăng ký mới</button>
    </div>

    <div class="auth-err" id="authErrBox"></div>

    <form id="authForm">
      <label class="auth-field" id="authFullNameWrap" style="display:none;">
        <span>Họ và tên hiển thị</span>
        <input type="text" id="authFullName" class="short-inp" style="flex:none;" placeholder="Ví dụ: Nguyễn Văn A">
      </label>
      <label class="auth-field">
        <span>Tên đăng nhập (chữ thường, số, gạch dưới)</span>
        <input type="text" id="authUsername" class="short-inp" style="flex:none;" required autocomplete="username" placeholder="Ví dụ: k76_sinhvien">
      </label>
      <label class="auth-field">
        <span>Mật khẩu (tối thiểu 6 ký tự)</span>
        <input type="password" id="authPassword" class="short-inp" style="flex:none;" required autocomplete="current-password" placeholder="Nhập mật khẩu...">
      </label>
      <label class="auth-field" id="authConfirmWrap" style="display:none;">
        <span>Nhập lại mật khẩu</span>
        <input type="password" id="authPassword2" class="short-inp" style="flex:none;" placeholder="Xác nhận mật khẩu...">
      </label>
      <button type="submit" class="btn btn-primary" style="width:100%;margin-top:6px;padding:10px 14px;" id="btnAuthSubmit">
        """ + render_svg_icon("lock", 15) + """<span id="authSubmitTxt">Đăng nhập</span>
      </button>
    </form>
  </div>
</div>

<!-- Admin Server & User Management Console Modal -->
<div class="modal-backdrop" id="adminModal" role="dialog" aria-modal="true" aria-label="Bảng Quản trị Admin">
  <div class="modal-card admin-modal-card">
    <div style="display:flex;align-items:center;justify-content:space-between;gap:10px;margin-bottom:12px;">
      <div style="display:flex;align-items:center;gap:10px;">
        <span class="stat-ico">""" + render_svg_icon("shield", 18) + """</span>
        <div>
          <h3 style="margin:0;font-size:1.1rem;">Bảng Quản trị Server &amp; Thành viên (Admin)</h3>
          <div class="muted" style="font-size:0.80rem;" id="adminServerUrlLbl">Quản lý tài khoản đăng ký, phân quyền và cấu hình bảo mật</div>
        </div>
      </div>
      <div style="display:flex;gap:7px;">
        <button class="btn btn-sm" id="btnAdminRefresh">""" + render_svg_icon("refresh-cw", 14) + """Làm mới</button>
        <button class="btn btn-sm" id="btnCloseAdmin">Đóng</button>
      </div>
    </div>

    <div class="admin-stat-row" id="adminStatRow"></div>

    <div class="net-section">
      <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap;margin-bottom:8px;">
        <strong style="font-size:0.9rem;color:var(--heading-navy);">Cấu hình Truy cập Server</strong>
        <button class="btn btn-success btn-sm" id="btnAdminRebuild">""" + render_svg_icon("refresh-cw", 13) + """Nâng cấp CDN &amp; Build lại Web</button>
      </div>
      <label class="switch-row" style="cursor:pointer;">
        <span>Bắt buộc người dùng phải Đăng nhập mới vào học được</span>
        <input type="checkbox" id="chkAdminReqLogin">
      </label>
      <label class="switch-row" style="cursor:pointer;margin-bottom:0;">
        <span>Cho phép người mới tự Đăng ký tài khoản (mặc định vai trò Học viên)</span>
        <input type="checkbox" id="chkAdminAllowReg">
      </label>
    </div>

    <div class="net-section" style="margin-bottom:0;">
      <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap;margin-bottom:8px;">
        <strong style="font-size:0.9rem;color:var(--heading-navy);">Danh sách Tài khoản đã Đăng ký</strong>
        <span class="muted" style="font-size:0.78rem;">Mật khẩu băm PBKDF2-SHA256 • Dữ liệu lưu trong _auth.db</span>
      </div>
      <div class="tbl-wrap" id="adminUsersWrap"></div>
    </div>
  </div>
</div>

<!-- Mini Floating Podcast Bar when browsing other tabs -->
<div class="pod-mini-bar" id="podMiniBar">
  <div class="pod-eq" id="podMiniEq" aria-hidden="true"><i></i><i></i><i></i><i></i></div>
  <div class="pod-mini-info" id="podMiniInfo" title="Quay lại tab Podcast">
    <div class="pod-mini-title" id="podMiniTitle">Podcast Triết học</div>
    <div class="pod-mini-sub" id="podMiniSub">Đang phát...</div>
  </div>
  <div style="display:flex;gap:6px;flex-shrink:0;">
    <button class="btn btn-primary btn-sm" id="btnPodMiniPP">""" + render_svg_icon("pause", 14) + """</button>
    <button class="btn btn-sm" id="btnPodMiniNext">""" + render_svg_icon("skip-forward", 14) + """</button>
    <button class="btn btn-sm" id="btnPodMiniStop">""" + render_svg_icon("square", 13) + """</button>
  </div>
</div>

<script>
__KATEX_JS__
</script>
<script>
__KATEX_AUTORENDER_JS__
</script>
<script>
const APP_DATA = __APP_DATA_JSON__;
const SVG_ICONS = __SVG_ICONS_JSON__;
</script>
<script>
(function() {
  const icon = (name, size = 16, cls = "") => {
    const inner = SVG_ICONS[name] || "";
    const c = cls ? `ico ${cls}` : "ico";
    return `<svg class="${c}" width="${size}" height="${size}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${inner}</svg>`;
  };

  function renderMath(el) {
    if (!el || typeof renderMathInElement !== "function") return;
    try {
      renderMathInElement(el, {
        delimiters: [
          { left: "$$", right: "$$", display: true },
          { left: "$", right: "$", display: false }
        ],
        throwOnError: false,
        strict: false
      });
    } catch (e) {}
  }

  function highlightTextNodesOutsideMath(rootEl, query) {
    if (!rootEl || !query) return;
    const esc = query.replace(/[.*+?^${}()|[\\]\\\\]/g, "\\\\$&");
    const re = new RegExp(`(${esc})`, "gi");
    const walker = document.createTreeWalker(rootEl, NodeFilter.SHOW_TEXT, {
      acceptNode(node) {
        if (!node.nodeValue || !node.nodeValue.trim()) return NodeFilter.FILTER_REJECT;
        const p = node.parentElement;
        if (!p || p.closest(".katex, script, style, mark")) return NodeFilter.FILTER_REJECT;
        return re.test(node.nodeValue) ? NodeFilter.FILTER_ACCEPT : NodeFilter.FILTER_REJECT;
      }
    });
    const nodes = [];
    let cur;
    while ((cur = walker.nextNode())) nodes.push(cur);
    nodes.forEach(node => {
      const text = node.nodeValue;
      re.lastIndex = 0;
      const frag = document.createDocumentFragment();
      let lastIdx = 0;
      let m;
      while ((m = re.exec(text)) !== null) {
        if (m.index > lastIdx) frag.appendChild(document.createTextNode(text.slice(lastIdx, m.index)));
        const mk = document.createElement("mark");
        mk.className = "hl";
        mk.textContent = m[0];
        frag.appendChild(mk);
        lastIdx = m.index + m[0].length;
      }
      if (lastIdx < text.length) frag.appendChild(document.createTextNode(text.slice(lastIdx)));
      node.parentNode.replaceChild(frag, node);
    });
  }

  const LS_KEY = "on_thi_k76_multi_v1";
  const LEGACY_TRIET_KEY = "triet_mac_lenin_progress_v1";

  const defaultSubProgress = () => ({
    readSections: {},
    fcRatings: {},
    bankStats: {},
    wrongBank: {},
    examHistory: [],
  });

  const defaultExamDates = () => {
    const dMatran = new Date(Date.now() + 19 * 86400000);
    dMatran.setHours(13, 30, 0, 0);
    return { triet: "2026-12-28T07:30", matran: dMatran.toISOString().slice(0, 16) };
  };

  const defaultState = () => ({
    theme: "light",
    theoryFontRem: 0.97,
    activeSubject: APP_DATA.defaultSubject || "triet",
    streak: { count: 0, lastDate: "", todayActs: 0 },
    examDates: defaultExamDates(),
    examDateCustom: false,
    subjects: {
      triet: defaultSubProgress(),
      matran: defaultSubProgress(),
    },
  });

  let state = defaultState();
  try {
    const saved = JSON.parse(localStorage.getItem(LS_KEY) || "null");
    if (saved && typeof saved === "object" && saved.subjects) {
      state = Object.assign(defaultState(), saved);
      state.subjects.triet = Object.assign(defaultSubProgress(), saved.subjects.triet || {});
      state.subjects.matran = Object.assign(defaultSubProgress(), saved.subjects.matran || {});
    } else {
      const legacy = JSON.parse(localStorage.getItem(LEGACY_TRIET_KEY) || "null");
      if (legacy && typeof legacy === "object") {
        if (legacy.theme) state.theme = legacy.theme;
        if (legacy.theoryFontRem) state.theoryFontRem = legacy.theoryFontRem;
        state.subjects.triet = Object.assign(defaultSubProgress(), {
          readSections: legacy.readSections || {},
          fcRatings: legacy.fcRatings || {},
          bankStats: legacy.bankStats || {},
          wrongBank: legacy.wrongBank || {},
          examHistory: legacy.examHistory || [],
        });
      }
    }
  } catch (e) {}

  if (!APP_DATA.subjects[state.activeSubject]) {
    state.activeSubject = APP_DATA.defaultSubject || "triet";
  }

  const curSub = () => APP_DATA.subjects[state.activeSubject];
  const curProg = () => {
    if (!state.subjects[state.activeSubject]) state.subjects[state.activeSubject] = defaultSubProgress();
    return state.subjects[state.activeSubject];
  };

  const saveState = () => {
    try { localStorage.setItem(LS_KEY, JSON.stringify(state)); } catch (e) {}
  };

  const todayIso = () => new Date().toISOString().slice(0, 10);
  const bumpStreak = () => {
    if (!state.streak) state.streak = { count: 0, lastDate: "", todayActs: 0 };
    const t = todayIso();
    if (state.streak.lastDate === t) {
      state.streak.todayActs = (state.streak.todayActs || 0) + 1;
    } else {
      const yest = new Date(Date.now() - 86400000).toISOString().slice(0, 10);
      state.streak.count = state.streak.lastDate === yest ? (state.streak.count || 0) + 1 : 1;
      state.streak.lastDate = t;
      state.streak.todayActs = 1;
    }
    saveState();
  };

  const showToast = (msg, iconName = "check-circle") => {
    const box = document.getElementById("toastBox");
    const el = document.createElement("div");
    el.className = "toast";
    el.innerHTML = `${icon(iconName, 15)}<span>${msg}</span>`;
    box.appendChild(el);
    setTimeout(() => { el.style.opacity = "0"; el.style.transform = "translateY(8px)"; el.style.transition = "all .2s"; }, 2200);
    setTimeout(() => el.remove(), 2450);
  };

  const btnBackTop = document.getElementById("btnBackTop");
  window.addEventListener("scroll", () => {
    const h = document.documentElement.scrollHeight - window.innerHeight;
    const pct = h > 0 ? Math.min(100, Math.round((window.scrollY / h) * 100)) : 0;
    document.getElementById("scrollProg").style.width = `${pct}%`;
    if (btnBackTop) btnBackTop.classList.toggle("show", window.scrollY > 420);
  }, { passive: true });
  if (btnBackTop) btnBackTop.addEventListener("click", () => window.scrollTo({ top: 0, behavior: "smooth" }));

  function updateNavGlider() {
    const glider = document.getElementById("navGlider");
    const tabs = document.getElementById("navTabs");
    const active = tabs ? tabs.querySelector(".nav-btn.active") : null;
    if (!glider || !tabs || !active || active.offsetWidth === 0) {
      if (glider) glider.style.opacity = "0";
      return;
    }
    glider.style.width = `${active.offsetWidth}px`;
    glider.style.transform = `translate3d(${active.offsetLeft}px, 0, 0)`;
    glider.style.opacity = "1";
  }
  window.addEventListener("resize", updateNavGlider);

  document.addEventListener("click", (e) => {
    const target = e.target.closest(".btn, .pill, .nav-btn, .theme-btn, .opt-btn, .sub-btn");
    if (!target || target.disabled) return;
    const rect = target.getBoundingClientRect();
    const size = Math.max(rect.width, rect.height);
    const wave = document.createElement("span");
    wave.className = "ripple-wave";
    wave.style.width = wave.style.height = `${size}px`;
    wave.style.left = `${e.clientX - rect.left - size / 2}px`;
    wave.style.top = `${e.clientY - rect.top - size / 2}px`;
    target.appendChild(wave);
    setTimeout(() => wave.remove(), 580);
  });

  // Theme & Font size
  const applyTheme = () => {
    document.documentElement.setAttribute("data-theme", state.theme);
    const btn = document.getElementById("themeToggle");
    btn.innerHTML = state.theme === "dark"
      ? `${icon("sun", 16)}<span>Giao diện Sáng</span>`
      : `${icon("moon", 16)}<span>Giao diện Tối</span>`;
  };
  document.getElementById("themeToggle").addEventListener("click", () => {
    state.theme = state.theme === "dark" ? "light" : "dark";
    applyTheme();
    saveState();
    showToast(state.theme === "dark" ? "Đã bật Giao diện Tối" : "Đã bật Giao diện Sáng", state.theme === "dark" ? "moon" : "sun");
  });
  applyTheme();

  const applyTheoryFont = () => {
    document.documentElement.style.setProperty("--theory-size", `${state.theoryFontRem}rem`);
  };
  applyTheoryFont();

  // Tab Navigation
  const mobDrawer = document.getElementById("mobileNavDrawer");
  const switchTab = (tab) => {
    document.querySelectorAll(".nav-btn, .mob-nav-btn[data-tab]").forEach(b => b.classList.toggle("active", b.dataset.tab === tab));
    document.querySelectorAll(".module").forEach(m => m.classList.toggle("active", m.id === "mod-" + tab));
    mobDrawer.classList.remove("open");
    requestAnimationFrame(updateNavGlider);
    if (tab === "dash") renderDashboard();
    if (typeof window.__updatePodMini === "function") window.__updatePodMini();
  };
  document.getElementById("navTabs").addEventListener("click", (e) => {
    const btn = e.target.closest(".nav-btn");
    if (btn) switchTab(btn.dataset.tab);
  });
  document.getElementById("btnMobileMenu").addEventListener("click", () => {
    mobDrawer.classList.add("open");
  });
  document.getElementById("btnCloseMobileMenu").addEventListener("click", () => {
    mobDrawer.classList.remove("open");
  });
  mobDrawer.addEventListener("click", (e) => {
    if (e.target === mobDrawer) { mobDrawer.classList.remove("open"); return; }
    const subBtn = e.target.closest("[data-sub]");
    if (subBtn) { switchSubject(subBtn.dataset.sub); mobDrawer.classList.remove("open"); return; }
    const btn = e.target.closest(".mob-nav-btn[data-tab]");
    if (btn) switchTab(btn.dataset.tab);
  });

  // Hero quick actions
  document.getElementById("heroGoTheory").addEventListener("click", () => {
    switchTab("theory");
    document.querySelector('[data-tmode="summary"]').click();
  });
  document.getElementById("heroGoFc").addEventListener("click", () => {
    switchTab("theory");
    document.querySelector('[data-tmode="flashcard"]').click();
  });
  document.getElementById("heroGoExam").addEventListener("click", () => switchTab("exam"));

  // =========================================================================
  // SHORT-ANSWER NORMALIZATION & QUESTION INDEXING
  // =========================================================================
  let allExamQsById = {};
  let allBankQsById = {};

  function rebuildQuestionIndexes() {
    const sub = curSub();
    allExamQsById = {};
    sub.exams.forEach(ex => ex.questions.forEach(q => { allExamQsById[q.id] = q; }));
    allBankQsById = {};
    sub.bank.forEach(q => { allBankQsById[q.id] = q; });
  }

  function parseMathNumber(raw) {
    let s = String(raw || "").trim();
    if (!s) return NaN;
    if (s.startsWith("$") && s.endsWith("$")) s = s.slice(1, -1).trim();
    s = s.replace(/[−–]/g, "-").replace(/,/g, ".").replace(/\\s+/g, "");
    if (/^-?\\d+(\\.\\d+)?\\/-?\\d+(\\.\\d+)?$/.test(s)) {
      const [a, b] = s.split("/").map(Number);
      if (b !== 0 && Number.isFinite(a) && Number.isFinite(b)) return a / b;
    }
    if (/^-?\\d+(\\.\\d+)?$/.test(s)) return Number(s);
    return NaN;
  }

  function isShortMatch(userInput, expectedRaw) {
    const norm = (str) => String(str || "")
      .replace(/\\$/g, "")
      .replace(/[−–]/g, "-")
      .replace(/,/g, ".")
      .replace(/\\s+/g, "")
      .toLowerCase();
    const u = norm(userInput);
    const e = norm(expectedRaw);
    if (!u) return false;
    if (u === e) return true;
    const un = parseMathNumber(u);
    const en = parseMathNumber(e);
    if (Number.isFinite(un) && Number.isFinite(en)) {
      return Math.abs(un - en) < 1e-6;
    }
    return false;
  }

  function isQCorrect(q, userVal) {
    if (q.type === "short") return isShortMatch(userVal, q.ans);
    return userVal === q.ans;
  }

  // =========================================================================
  // MODULE 1: DASHBOARD
  // =========================================================================
  function renderDashboard() {
    const sub = curSub();
    const prog = curProg();
    const cfg = sub.examConfig;

    document.getElementById("heroTitle").textContent = `Không gian ôn thi ${sub.name}`;
    document.getElementById("heroSub").textContent = sub.subtitle;
    document.getElementById("heroExamLbl").textContent = `Thi thử ${cfg.durationMin} phút`;

    const totalFc = sub.flashcards.length;
    const masteredFc = sub.flashcards.filter(c => prog.fcRatings[c.id] === "easy").length;
    const bankAnswered = Object.keys(prog.bankStats).length;
    const bankCorrect = Object.values(prog.bankStats).filter(x => x.correct).length;
    const bankAcc = bankAnswered ? Math.round((bankCorrect / bankAnswered) * 100) : 0;
    const examCount = prog.examHistory.length;
    const bestScore = examCount ? Math.max(...prog.examHistory.map(x => x.score10)).toFixed(2) : "—";
    const wrongCount = Object.keys(prog.wrongBank).length;

    const totalSecs = sub.chapters.reduce((acc, ch) => acc + (sub.theory[String(ch.id)] || []).length, 0);
    const readSecs = Object.keys(prog.readSections).filter(id => prog.readSections[id]).length;
    const fcRatio = totalFc ? (masteredFc / totalFc) : 0;
    const bankRatio = sub.bank.length ? (bankCorrect / sub.bank.length) : 0;
    const secRatio = totalSecs ? (readSecs / totalSecs) : 0;
    const overallPct = Math.round(((fcRatio + bankRatio + secRatio) / 3) * 100);
    const ringFg = document.getElementById("heroRingFg");
    const ringPct = document.getElementById("heroRingPct");
    if (ringFg) ringFg.style.strokeDashoffset = (188.5 * (1 - overallPct / 100)).toFixed(2);
    if (ringPct) ringPct.textContent = `${overallPct}%`;

    const stObj = state.streak || { count: 0, lastDate: "", todayActs: 0 };
    const isToday = stObj.lastDate === todayIso();
    const sDays = stObj.count || 0;
    const sActs = isToday ? (stObj.todayActs || 0) : 0;
    const streakEl = document.getElementById("heroStreakBadge");
    if (streakEl) {
      streakEl.innerHTML = `${icon("flame", 14)}<span>Chuỗi ${sDays} ngày • Hôm nay: ${sActs} lượt</span>`;
    }

    document.getElementById("dashStats").innerHTML = `
      <div class="card stat-card stagger-in stagger-1">
        <div class="stat-top"><span class="stat-label">Flashcard đã thuộc</span><span class="stat-ico">${icon("layers", 17)}</span></div>
        <div class="stat-val">${masteredFc} / ${totalFc}</div>
        <div class="stat-sub">${Math.round((masteredFc / Math.max(1, totalFc)) * 100)}% thẻ kiến thức</div>
      </div>
      <div class="card stat-card stagger-in stagger-2">
        <div class="stat-top"><span class="stat-label">Ngân hàng câu hỏi</span><span class="stat-ico teal">${icon("check-square", 17)}</span></div>
        <div class="stat-val">${bankAcc}%</div>
        <div class="stat-sub">Đúng ${bankCorrect}/${bankAnswered} câu đã luyện (Tổng ${sub.bank.length})</div>
      </div>
      <div class="card stat-card stagger-in stagger-3">
        <div class="stat-top"><span class="stat-label">Đề thi thử đã làm</span><span class="stat-ico">${icon("award", 17)}</span></div>
        <div class="stat-val">${examCount}</div>
        <div class="stat-sub">Điểm cao nhất: <strong>${bestScore} / 10</strong></div>
      </div>
      <div class="card stat-card stagger-in stagger-4">
        <div class="stat-top"><span class="stat-label">Câu hay sai cần ôn</span><span class="stat-ico red">${icon("alert-circle", 17)}</span></div>
        <div class="stat-val" style="color:var(--danger);">${wrongCount}</div>
        <div class="stat-sub">Tự động gom từ Ngân hàng &amp; Thi thử</div>
      </div>
    `;

    let chHtml = "";
    sub.chapters.forEach(chObj => {
      const ch = chObj.id;
      const chQs = sub.bank.filter(q => q.ch === ch);
      const ans = chQs.filter(q => prog.bankStats[q.id]);
      const ok = ans.filter(q => prog.bankStats[q.id].correct);
      const secs = sub.theory[String(ch)] || [];
      const readDone = secs.filter(s => prog.readSections[s.id]).length;
      const pct = chQs.length
        ? (ans.length ? Math.round((ok.length / ans.length) * 100) : 0)
        : (secs.length ? Math.round((readDone / secs.length) * 100) : 0);
      const rightStat = chQs.length
        ? `Đúng ${ok.length}/${ans.length} câu (${pct}%)`
        : `Lý thuyết ${readDone}/${secs.length} mục`;
      chHtml += `
        <div class="ch-prog-row" onclick="window.__openChapter(${ch})" title="Nhấn để mở lý thuyết ${chObj.short}">
          <div style="display:flex;justify-content:space-between;font-size:0.86rem;font-weight:600;gap:8px;">
            <span>${chObj.short} <span class="muted">(Đã đọc ${readDone}/${secs.length} mục)</span></span>
            <span>${rightStat}</span>
          </div>
          <div class="prog-bar"><div class="prog-fill teal" style="width:${pct}%"></div></div>
        </div>
      `;
    });
    document.getElementById("dashChapterProg").innerHTML = chHtml;

    function formatWrongPreview(txt) {
      let s = String(txt || "")
        .replace(/\\$\\$[\\s\\S]*?\\$\\$/g, " [công thức] ")
        .replace(/\\$[^$]*\\\\begin\\{(?:pmatrix|bmatrix)\\}[^$]*\\$/g, " [ma trận] ")
        .replace(/\\$[^$]*\\\\begin\\{vmatrix\\}[^$]*\\$/g, " [định thức] ")
        .replace(/\\$[^$]*\\\\begin\\{(?:cases|array)\\}[^$]*\\$/g, " [hệ phương trình] ")
        .replace(/\\s+/g, " ")
        .trim();
      if (s.length <= 105) return s;
      let cut = s.slice(0, 105);
      // Avoid cutting inside an unclosed $...$ math span
      const dollars = (cut.match(/\\$/g) || []).length;
      if (dollars % 2 === 1) {
        const lastDollar = cut.lastIndexOf("$");
        if (lastDollar > 20) cut = cut.slice(0, lastDollar).trim();
        else {
          const closeIdx = s.indexOf("$", 105);
          if (closeIdx !== -1 && closeIdx < 160) cut = s.slice(0, closeIdx + 1);
        }
      }
      return cut + "...";
    }

    document.getElementById("wrongCountBadge").textContent = wrongCount;
    const wKeys = Object.keys(prog.wrongBank);
    const wp = document.getElementById("wrongPreview");
    if (!wKeys.length) {
      wp.innerHTML = '<div class="muted">Chưa có câu làm sai nào. Hãy bắt đầu luyện tập hoặc thi thử!</div>';
    } else {
      wp.innerHTML = wKeys.slice(0, 12).map((id, i) => {
        const q = allBankQsById[id] || allExamQsById[id];
        return q ? `<div style="padding:6px 0;border-bottom:1px solid var(--border);font-size:0.84rem;">
          <strong>#${i + 1} (Ch.${q.ch}):</strong> ${formatWrongPreview(q.q_plain)}
        </div>` : "";
      }).join("");
      renderMath(wp);
    }

    document.getElementById("dashHistoryTitle").textContent =
      `Lịch sử điểm số các bài Thi thử (${cfg.totalQuestions} câu / ${cfg.durationMin} phút)`;
    const dh = document.getElementById("dashHistory");
    if (!prog.examHistory.length) {
      dh.innerHTML = `<div class="muted">Chưa có lịch sử làm bài thi thử. Vào mục <strong>Thi thử ${cfg.durationMin} phút</strong> để bắt đầu.</div>`;
    } else if (sub.id === "triet") {
      dh.innerHTML = `<table class="history-table"><thead><tr>
        <th>Thời gian</th><th>Đề thi</th><th>Số câu đúng</th><th>Điểm (thang 10)</th><th>Phân tích Chương 1 / 2 / 3</th>
      </tr></thead><tbody>` +
      prog.examHistory.slice().reverse().map(h => `<tr>
        <td>${h.date}</td>
        <td><strong>${h.title}</strong></td>
        <td>${h.correct} / ${h.total}</td>
        <td><strong style="color:var(--primary);">${h.score10.toFixed(2)}</strong></td>
        <td>C1: ${h.byCh[1] || 0}/16 | C2: ${h.byCh[2] || 0}/32 | C3: ${h.byCh[3] || 0}/32</td>
      </tr>`).join("") + "</tbody></table>";
    } else {
      dh.innerHTML = `<table class="history-table"><thead><tr>
        <th>Thời gian</th><th>Đề thi</th><th>Số câu đúng</th><th>Điểm (thang 10)</th><th>Chi tiết TN &amp; TLN</th>
      </tr></thead><tbody>` +
      prog.examHistory.slice().reverse().map(h => {
        const bt = h.byType || { mcq: [0, 24], short: [0, 8] };
        return `<tr>
          <td>${h.date}</td>
          <td><strong>${h.title}</strong></td>
          <td>${h.correct} / ${h.total}</td>
          <td><strong style="color:var(--primary);">${h.score10.toFixed(2)}</strong></td>
          <td>TN: ${bt.mcq[0]}/${bt.mcq[1]} | TLN: ${bt.short[0]}/${bt.short[1]}</td>
        </tr>`;
      }).join("") + "</tbody></table>";
    }
    if (typeof renderDashboardCharts === "function") renderDashboardCharts();
  }

  document.getElementById("btnDrillWrong").addEventListener("click", () => {
    if (!Object.keys(curProg().wrongBank).length) return alert("Bạn chưa có câu sai nào để ôn tập!");
    document.getElementById("pracCh").value = "wrong";
    switchTab("practice");
    startPractice();
  });
  document.getElementById("btnClearWrong").addEventListener("click", () => {
    if (confirm(`Xóa toàn bộ danh sách câu hay sai của môn ${curSub().shortName}?`)) {
      curProg().wrongBank = {};
      saveState();
      renderDashboard();
    }
  });
  document.getElementById("btnResetAll").addEventListener("click", () => {
    if (confirm(`Đặt lại toàn bộ tiến độ môn ${curSub().name}?`)) {
      state.subjects[state.activeSubject] = defaultSubProgress();
      saveState();
      renderDashboard();
      renderTheory();
      renderFlashcardDeck();
      startPractice();
      showToast(`Đã đặt lại tiến độ môn ${curSub().shortName}`, "rotate-ccw");
    }
  });
  document.getElementById("btnExportProgress").addEventListener("click", () => {
    const payload = JSON.stringify(state, null, 2);
    const blob = new Blob([payload], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    const today = new Date().toISOString().slice(0, 10);
    a.href = url;
    a.download = `TienDo_OnThiK76_${today}.json`;
    document.body.appendChild(a);
    a.click();
    a.remove();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
    showToast("Đã tải file sao lưu tiến độ!", "download");
  });
  document.getElementById("btnImportProgress").addEventListener("click", () => {
    document.getElementById("importProgressFile").click();
  });
  document.getElementById("importProgressFile").addEventListener("change", (e) => {
    const file = e.target.files && e.target.files[0];
    if (!file) return;
    const reader = new FileReader();
    reader.onload = () => {
      try {
        const parsed = JSON.parse(String(reader.result || "{}"));
        if (!parsed || typeof parsed !== "object") {
          showToast("Tệp JSON không đúng định dạng tiến độ!", "alert-circle");
          return;
        }
        if (parsed.subjects) {
          state = Object.assign(defaultState(), parsed);
          state.subjects.triet = Object.assign(defaultSubProgress(), parsed.subjects.triet || {});
          state.subjects.matran = Object.assign(defaultSubProgress(), parsed.subjects.matran || {});
        } else if ("fcRatings" in parsed || "examHistory" in parsed || "readSections" in parsed) {
          state.subjects.triet = Object.assign(defaultSubProgress(), parsed);
        } else {
          showToast("Tệp JSON không đúng định dạng tiến độ!", "alert-circle");
          return;
        }
        saveState();
        applyTheme();
        applyTheoryFont();
        syncSubjectUI();
        showToast("Đã khôi phục toàn bộ tiến độ!", "check-circle");
      } catch (err) {
        showToast("Không đọc được tệp sao lưu!", "alert-circle");
      }
    };
    reader.readAsText(file);
    e.target.value = "";
  });

  // =========================================================================
  // MODULE 2: LÝ THUYẾT & FLASHCARD
  // =========================================================================
  let theoryMode = "summary";
  let theoryCh = 1;
  let searchQuery = "";
  let activeOutlineId = "";

  function renderTheoryChPills() {
    const sub = curSub();
    const pillsEl = document.getElementById("theoryChPills");
    const validIds = sub.chapters.map(c => c.id);
    if (!validIds.includes(theoryCh)) theoryCh = validIds[0];
    pillsEl.innerHTML = sub.chapters.map(c =>
      `<button class="pill ${c.id === theoryCh ? "active" : ""}" data-ch="${c.id}">${c.short}</button>`
    ).join("");
  }

  document.getElementById("btnToggleSidebar").addEventListener("click", () => {
    document.getElementById("theorySidebar").classList.toggle("collapsed");
  });
  document.getElementById("btnFontInc").addEventListener("click", () => {
    state.theoryFontRem = Math.min(1.22, Number((state.theoryFontRem + 0.06).toFixed(2)));
    applyTheoryFont(); saveState();
  });
  document.getElementById("btnFontDec").addEventListener("click", () => {
    state.theoryFontRem = Math.max(0.84, Number((state.theoryFontRem - 0.06).toFixed(2)));
    applyTheoryFont(); saveState();
  });
  document.getElementById("btnFontReset").addEventListener("click", () => {
    state.theoryFontRem = 0.97;
    applyTheoryFont(); saveState();
  });

  window.__openChapter = (chId) => {
    theoryCh = Number(chId);
    activeOutlineId = "";
    switchTab("theory");
    document.querySelector('[data-tmode="summary"]').click();
    renderTheoryChPills();
    renderTheory();
  };

  let theoryFocus = false;
  const focusBtn = document.getElementById("btnFocusTheory");
  if (focusBtn) {
    focusBtn.addEventListener("click", () => {
      theoryFocus = !theoryFocus;
      document.querySelector(".theory-layout").classList.toggle("focus-mode", theoryFocus);
      focusBtn.innerHTML = theoryFocus
        ? `${icon("minimize-2", 14)}<span>Hiện mục lục</span>`
        : `${icon("maximize-2", 14)}<span>Tập trung</span>`;
    });
  }

  let theoryObserver = null;
  function attachTheoryScrollSpy() {
    if (theoryObserver) { theoryObserver.disconnect(); theoryObserver = null; }
    if (typeof IntersectionObserver !== "function") return;
    const outlineEl = document.getElementById("theoryOutline");
    const cards = document.querySelectorAll("#theoryContent .theory-sec");
    if (!cards.length) return;
    theoryObserver = new IntersectionObserver((entries) => {
      const vis = entries.filter(en => en.isIntersecting).sort((a, b) => a.boundingClientRect.top - b.boundingClientRect.top);
      if (vis.length) {
        const id = vis[0].target.id;
        activeOutlineId = id;
        outlineEl.querySelectorAll(".outline-item").forEach(x => x.classList.toggle("active", x.dataset.oid === id));
      }
    }, { rootMargin: "-18% 0px -65% 0px", threshold: 0.01 });
    cards.forEach(c => theoryObserver.observe(c));
  }

  window.__jumpSubtopic = (secId, subIdx) => {
    const sec = document.getElementById(secId);
    if (!sec) return;
    const hs = sec.querySelectorAll("h4");
    const target = hs[subIdx] || sec;
    target.scrollIntoView({ behavior: "smooth", block: "start" });
  };

  window.__toggleReadSec = (secId) => {
    const prog = curProg();
    const marked = !prog.readSections[secId];
    if (marked) { prog.readSections[secId] = true; bumpStreak(); }
    else delete prog.readSections[secId];
    saveState();
    renderTheory();
    showToast(marked ? "Đã đánh dấu học xong mục này" : "Đã bỏ đánh dấu học xong", marked ? "check-circle" : "rotate-ccw");
  };

  function renderTheory() {
    const sub = curSub();
    const prog = curProg();
    const secs = sub.theory[String(theoryCh)] || [];
    const outlineEl = document.getElementById("theoryOutline");
    const contentEl = document.getElementById("theoryContent");
    const q = searchQuery.trim().toLowerCase();

    const chObj = sub.chapters.find(c => c.id === theoryCh);
    document.getElementById("theoryChLabel").textContent = chObj ? chObj.label : "";
    const readCnt = secs.filter(s => prog.readSections[s.id]).length;
    document.getElementById("theoryReadStats").textContent = `Đã hoàn thành ${readCnt} / ${secs.length} mục lý thuyết`;

    const filtered = q ? secs.filter(s => s.plain.includes(q) || s.title.toLowerCase().includes(q)) : secs;
    if (!activeOutlineId && secs.length) activeOutlineId = secs[0].id;

    outlineEl.innerHTML = secs.map(s => {
      const isDone = !!prog.readSections[s.id];
      return `
        <button class="outline-item ${activeOutlineId === s.id ? "active" : ""}" data-oid="${s.id}">
          <span class="outline-item-left">${icon("chevron-right", 14)}<span>${s.title}</span></span>
          ${isDone ? `<span class="outline-done-ico" title="Đã học xong">${icon("check", 14)}</span>` : ""}
        </button>
      `;
    }).join("");
    renderMath(outlineEl);

    outlineEl.querySelectorAll(".outline-item").forEach(btn => {
      btn.addEventListener("click", () => {
        activeOutlineId = btn.dataset.oid;
        outlineEl.querySelectorAll(".outline-item").forEach(x => x.classList.toggle("active", x === btn));
        document.getElementById(activeOutlineId)?.scrollIntoView({ behavior: "smooth", block: "start" });
      });
    });

    if (!filtered.length) {
      contentEl.innerHTML = '<div class="card muted">Không tìm thấy từ khóa phù hợp trong mục này.</div>';
      return;
    }

    contentEl.innerHTML = filtered.map(s => {
      const isDone = !!prog.readSections[s.id];
      const wordCnt = (s.plain || "").split(/\\s+/).filter(Boolean).length;
      const mins = Math.max(1, Math.round(wordCnt / 180));
      const subs = (s.subtopics || []).slice(0, 6);
      const subBar = subs.length
        ? `<div class="sec-meta-bar">
             <span class="badge teal">${icon("clock", 12)}~${mins} phút đọc</span>
             ${subs.map((st, si) => `<button class="subtopic-chip" onclick="window.__jumpSubtopic('${s.id}', ${si})">${st}</button>`).join("")}
           </div>`
        : `<div class="sec-meta-bar"><span class="badge teal">${icon("clock", 12)}~${mins} phút đọc</span></div>`;
      return `<div class="card theory-sec" id="${s.id}">
        <div class="theory-sec-hdr">
          <h3>${s.title}</h3>
          <button class="btn btn-sm btn-read ${isDone ? "done" : ""}" onclick="window.__toggleReadSec('${s.id}')">
            ${icon(isDone ? "check-circle" : "check", 14)}${isDone ? "Đã học xong" : "Đánh dấu đã học"}
          </button>
        </div>
        ${subBar}
        ${s.html}
      </div>`;
    }).join("");
    renderMath(contentEl);
    if (q) highlightTextNodesOutsideMath(contentEl, q);
    attachTheoryScrollSpy();
  }

  document.getElementById("theorySearch").addEventListener("input", (e) => {
    searchQuery = e.target.value;
    renderTheory();
  });

  document.getElementById("theoryModePills").addEventListener("click", (e) => {
    const p = e.target.closest(".pill");
    if (!p) return;
    theoryMode = p.dataset.tmode;
    document.querySelectorAll("#theoryModePills .pill").forEach(x => x.classList.toggle("active", x === p));
    document.getElementById("view-summary").style.display = theoryMode === "summary" ? "block" : "none";
    document.getElementById("view-flashcard").style.display = theoryMode === "flashcard" ? "block" : "none";
    if (theoryMode === "flashcard") renderFlashcardDeck();
  });

  document.getElementById("theoryChPills").addEventListener("click", (e) => {
    const p = e.target.closest(".pill");
    if (!p) return;
    theoryCh = Number(p.dataset.ch);
    activeOutlineId = "";
    document.querySelectorAll("#theoryChPills .pill").forEach(x => x.classList.toggle("active", x === p));
    renderTheory();
    if (theoryMode === "flashcard") renderFlashcardDeck();
  });

  // Flashcards
  let fcFilter = "all";
  let fcDeck = [];
  let fcIdx = 0;

  function updateFlashcardSegBar() {
    const prog = curProg();
    const chCards = curSub().flashcards.filter(c => c.ch === theoryCh);
    const tot = Math.max(1, chCards.length);
    const nEasy = chCards.filter(c => prog.fcRatings[c.id] === "easy").length;
    const nGood = chCards.filter(c => prog.fcRatings[c.id] === "good").length;
    const nAgain = chCards.filter(c => prog.fcRatings[c.id] === "again").length;
    const nNew = chCards.length - nEasy - nGood - nAgain;

    const bar = document.getElementById("fcSegBar");
    bar.children[0].style.width = `${(nEasy / tot) * 100}%`;
    bar.children[1].style.width = `${(nGood / tot) * 100}%`;
    bar.children[2].style.width = `${(nAgain / tot) * 100}%`;
    const chObj = curSub().chapters.find(c => c.id === theoryCh);
    const chLabel = chObj ? chObj.short : `Mục ${theoryCh}`;
    document.getElementById("fcSegLegend").textContent =
      `${chLabel} (${chCards.length} thẻ): Đã thuộc ${nEasy} • Đang nhớ ${nGood} • Chưa thuộc ${nAgain} • Chưa học ${nNew}`;
  }

  function renderFlashcardDeck(shuffle = false) {
    const sub = curSub();
    const prog = curProg();
    let cards = sub.flashcards.filter(c => c.ch === theoryCh);
    document.getElementById("fcTotalCount").textContent = sub.flashcards.length;
    updateFlashcardSegBar();

    if (fcFilter === "unmastered") cards = cards.filter(c => prog.fcRatings[c.id] !== "easy");
    else if (fcFilter !== "all") cards = cards.filter(c => prog.fcRatings[c.id] === fcFilter);

    if (shuffle) cards = cards.slice().sort(() => Math.random() - 0.5);
    fcDeck = cards;
    fcIdx = 0;
    showFlashcard();
  }

  function showFlashcard() {
    const prog = curProg();
    const cardEl = document.getElementById("fcCard");
    cardEl.classList.remove("flipped");
    const frontEl = document.getElementById("fcFront");
    const backEl = document.getElementById("fcBack");
    if (!fcDeck.length) {
      document.getElementById("fcCounter").textContent = "0 / 0";
      frontEl.innerHTML = "Không có thẻ nào trong bộ lọc hiện tại!";
      backEl.innerHTML = "";
      const chObj = curSub().chapters.find(c => c.id === theoryCh);
      document.getElementById("fcTopicBadge").textContent = chObj ? chObj.short : `Chương ${theoryCh}`;
      document.getElementById("fcStatusBadge").textContent = "Trống";
      return;
    }
    const c = fcDeck[fcIdx];
    const st = prog.fcRatings[c.id] || "new";
    const stLabel = { new: "Chưa học", again: "Chưa thuộc", good: "Đang nhớ", easy: "Đã thuộc" }[st];
    document.getElementById("fcCounter").textContent = `${fcIdx + 1} / ${fcDeck.length}`;
    document.getElementById("fcTopicBadge").textContent = c.topic;
    document.getElementById("fcTypeBadge").textContent = c.type;
    document.getElementById("fcStatusBadge").textContent = stLabel;
    frontEl.innerHTML = c.front;
    backEl.innerHTML = c.back;
    renderMath(frontEl);
    renderMath(backEl);
  }

  const fcCardEl = document.getElementById("fcCard");
  const fcStageEl = fcCardEl.closest(".fc-stage");
  function animFcStage(dir) {
    if (!fcStageEl) return;
    fcStageEl.classList.remove("anim-next", "anim-prev");
    void fcStageEl.offsetWidth;
    fcStageEl.classList.add(dir === "prev" ? "anim-prev" : "anim-next");
  }
  fcCardEl.addEventListener("mousemove", (e) => {
    const r = fcCardEl.getBoundingClientRect();
    const xPct = ((e.clientX - r.left) / Math.max(1, r.width)) * 100;
    const yPct = ((e.clientY - r.top) / Math.max(1, r.height)) * 100;
    fcCardEl.style.setProperty("--mx", `${xPct.toFixed(1)}%`);
    fcCardEl.style.setProperty("--my", `${yPct.toFixed(1)}%`);
  });
  fcCardEl.addEventListener("click", () => {
    fcCardEl.classList.toggle("flipped");
  });
  document.getElementById("btnFcPrev").addEventListener("click", () => {
    if (!fcDeck.length) return;
    fcIdx = (fcIdx - 1 + fcDeck.length) % fcDeck.length;
    animFcStage("prev");
    showFlashcard();
  });
  document.getElementById("btnFcNext").addEventListener("click", () => {
    if (!fcDeck.length) return;
    fcIdx = (fcIdx + 1) % fcDeck.length;
    animFcStage("next");
    showFlashcard();
  });
  document.getElementById("btnFcSpeak").addEventListener("click", () => {
    if (!fcDeck.length) return;
    const c = fcDeck[fcIdx];
    const isBack = fcCardEl.classList.contains("flipped");
    const tmp = document.createElement("div");
    tmp.innerHTML = isBack ? c.back : c.front;
    const spoken = normalizeVietnameseProsody(tmp.textContent || "");
    if (!spoken) return;
    if (synth) synth.cancel();
    if (isPodOnline() || !synth) {
      const a = new Audio(buildOnlineTtsUrl(spoken.slice(0, 200)));
      a.referrerPolicy = "no-referrer";
      a.play().catch(() => {});
    } else {
      const u = new SpeechSynthesisUtterance(spoken);
      u.lang = "vi-VN";
      const v = podVoices[0];
      if (v) u.voice = v;
      synth.speak(u);
    }
  });
  document.getElementById("btnFcShuffle").addEventListener("click", () => renderFlashcardDeck(true));
  document.getElementById("btnFcResetCh").addEventListener("click", () => {
    const chObj = curSub().chapters.find(c => c.id === theoryCh);
    if (confirm(`Đặt lại trạng thái đánh giá toàn bộ thẻ ${chObj ? chObj.short : ""}?`)) {
      const prog = curProg();
      curSub().flashcards.filter(c => c.ch === theoryCh).forEach(c => delete prog.fcRatings[c.id]);
      saveState();
      renderFlashcardDeck();
    }
  });
  document.getElementById("fcStatusFilter").addEventListener("click", (e) => {
    const p = e.target.closest(".pill");
    if (!p) return;
    fcFilter = p.dataset.fstat;
    document.querySelectorAll("#fcStatusFilter .pill").forEach(x => x.classList.toggle("active", x === p));
    renderFlashcardDeck();
  });
  document.querySelectorAll("[data-rate]").forEach(btn => {
    btn.addEventListener("click", () => {
      if (!fcDeck.length) return;
      const c = fcDeck[fcIdx];
      curProg().fcRatings[c.id] = btn.dataset.rate;
      bumpStreak();
      updateFlashcardSegBar();
      if (fcIdx < fcDeck.length - 1) fcIdx++;
      animFcStage("next");
      showFlashcard();
    });
  });

  document.addEventListener("keydown", (e) => {
    const inFc = document.getElementById("mod-theory").classList.contains("active") && theoryMode === "flashcard";
    if (!inFc || ["INPUT", "TEXTAREA", "SELECT"].includes(document.activeElement.tagName)) return;
    if (e.code === "Space") { e.preventDefault(); document.getElementById("fcCard").classList.toggle("flipped"); }
    else if (e.code === "ArrowRight") document.getElementById("btnFcNext").click();
    else if (e.code === "ArrowLeft") document.getElementById("btnFcPrev").click();
    else if (e.key === "1") document.querySelector('[data-rate="again"]').click();
    else if (e.key === "2") document.querySelector('[data-rate="good"]').click();
    else if (e.key === "3") document.querySelector('[data-rate="easy"]').click();
  });

  // =========================================================================
  // MODULE 3: NGÂN HÀNG CÂU HỎI (HỖ TRỢ TRẮC NGHIỆM + TRẢ LỜI NGẮN)
  // =========================================================================
  let pracItems = [];
  let pracLimit = 20;
  let pracCorrect = 0;
  let pracAnswered = 0;

  function renderPracticeFilters() {
    const sub = curSub();
    const chSel = document.getElementById("pracCh");
    const lvlSel = document.getElementById("pracLvl");

    let chOpts = `<option value="all">Tổng hợp (${sub.bank.length} câu)</option>`;
    sub.chapters.forEach(c => {
      const cnt = sub.bank.filter(q => q.ch === c.id).length;
      if (cnt > 0) chOpts += `<option value="${c.id}">${c.short} (${cnt} câu)</option>`;
    });
    chOpts += `<option value="wrong">Chỉ ôn các câu hay sai</option>`;
    chSel.innerHTML = chOpts;

    if (sub.examConfig.hasLevels) {
      lvlSel.innerHTML = `
        <option value="all">Tất cả cấp độ</option>
        <option value="NB">Nhận biết</option>
        <option value="TH">Thông hiểu</option>
        <option value="VD">Vận dụng</option>
      `;
    } else {
      lvlSel.innerHTML = `
        <option value="all">Tất cả dạng câu</option>
        <option value="TN">Trắc nghiệm (A/B/C/D)</option>
        <option value="TLN">Trả lời ngắn</option>
      `;
    }
  }

  function shuffleOptionsForRender(qObj, doShuffle) {
    if (qObj.type === "short" || !qObj.opts || !qObj.opts.A) {
      return { opts: {}, ans: qObj.ans };
    }
    const keys = ["A", "B", "C", "D"];
    const pairs = keys.map(k => ({ orig: k, html: qObj.opts[k] }));
    if (doShuffle) pairs.sort(() => Math.random() - 0.5);
    const mappedOpts = {};
    let newAns = qObj.ans;
    pairs.forEach((p, idx) => {
      const nk = keys[idx];
      mappedOpts[nk] = p.html;
      if (p.orig === qObj.ans) newAns = nk;
    });
    return { opts: mappedOpts, ans: newAns };
  }

  function startPractice() {
    const sub = curSub();
    const prog = curProg();
    const chVal = document.getElementById("pracCh").value;
    const lvlVal = document.getElementById("pracLvl").value;
    const unansOnly = document.getElementById("pracUnansweredOnly").checked;
    const shufQ = document.getElementById("pracShuffleQ").checked;
    const shufO = document.getElementById("pracShuffleOpt").checked;

    let pool = [];
    if (chVal === "wrong") {
      pool = Object.keys(prog.wrongBank).map(id => allBankQsById[id] || allExamQsById[id]).filter(Boolean);
    } else {
      pool = sub.bank.slice();
      if (chVal !== "all") pool = pool.filter(q => q.ch === Number(chVal));
    }
    if (lvlVal !== "all") pool = pool.filter(q => q.lvl === lvlVal);
    if (unansOnly && chVal !== "wrong") pool = pool.filter(q => !prog.bankStats[q.id]);
    if (shufQ) pool = pool.slice().sort(() => Math.random() - 0.5);

    pracItems = pool.map(q => {
      const m = shuffleOptionsForRender(q, shufO);
      return Object.assign({}, q, { dispOpts: m.opts, dispAns: m.ans });
    });
    pracLimit = 20;
    pracCorrect = 0;
    pracAnswered = 0;
    updatePracBadge();
    renderPracticeList();
  }

  function updatePracBadge() {
    document.getElementById("pracScoreBadge").textContent = `Đúng: ${pracCorrect} / ${pracAnswered} (Tổng ${pracItems.length})`;
    const sBar = document.getElementById("pracSessionBar");
    if (!sBar) return;
    if (!pracItems.length) { sBar.style.display = "none"; return; }
    sBar.style.display = "flex";
    const tot = Math.max(1, pracItems.length);
    const wrong = pracAnswered - pracCorrect;
    const acc = pracAnswered ? Math.round((pracCorrect / pracAnswered) * 100) : 0;
    document.getElementById("pracSessText").textContent = `Tiến độ phiên luyện: ${pracAnswered} / ${pracItems.length} câu`;
    document.getElementById("pracProgOk").style.width = `${(pracCorrect / tot) * 100}%`;
    document.getElementById("pracProgBad").style.width = `${(wrong / tot) * 100}%`;
    document.getElementById("pracSessAcc").textContent = `${acc}% chính xác`;
  }

  function renderExplanationHTML(it, isOk, chosenDisp) {
    const statusTxt = isOk
      ? icon("check-circle", 16) + " Chính xác!"
      : icon("x-circle", 16) + ` Chưa đúng — Đáp án đúng là ${it.type === "short" ? (it.ans_display || it.dispAns) : it.dispAns}.`;
    let detailHtml = "";
    if (it.exp) {
      detailHtml = `<div class="exp-tier">${it.exp}</div>`;
    } else if (curSub().id === "matran") {
      detailHtml = `<div class="exp-tier"><strong>Lời giải chi tiết:</strong> ${it.why_right}</div>` +
        (it.why_wrong ? `<div class="exp-tier"><strong>Mẹo tính tay nhanh:</strong> ${it.why_wrong}</div>` : "");
    } else {
      detailHtml = `<div class="exp-tier"><strong>Vì sao đúng &amp; Kiến thức liên quan:</strong> ${it.why_right}</div>
        <div class="exp-tier"><strong>Vì sao các phương án nhiễu sai:</strong> ${it.why_wrong}</div>
        ${it.logic ? `<div class="exp-tier"><strong>Logic suy luận:</strong> ${it.logic}</div>` : ""}`;
    }
    return `<div class="exp-status" style="color:${isOk ? "var(--success)" : "var(--danger)"};">${statusTxt}</div>${detailHtml}`;
  }

  function renderPracCardHTML(it, idx) {
    const lvlNames = { NB: "Nhận biết", TH: "Thông hiểu", VD: "Vận dụng", TN: "Trắc nghiệm", TLN: "Trả lời ngắn" };
    const lvlCls = it.lvl === "TLN" ? "vd" : (it.lvl === "TN" ? "nb" : it.lvl.toLowerCase());
    const bodyHtml = it.type === "short"
      ? `<div class="short-box">
           <input type="text" class="short-inp" id="pshort_${idx}" placeholder="Nhập đáp số (ví dụ: -12 hoặc 0.5)..." onkeydown="if(event.key==='Enter')window.__answerPracShort(${idx})">
           <button class="btn btn-primary btn-sm" id="pshortbtn_${idx}" onclick="window.__answerPracShort(${idx})">${icon("check", 14)}Kiểm tra</button>
         </div>`
      : `<div class="opt-list">
          ${["A", "B", "C", "D"].map(k => `
            <button class="opt-btn" onclick="window.__answerPrac(${idx}, '${k}', this)">
              <span class="opt-key">${k}</span><span class="opt-text">${it.dispOpts[k]}</span>
            </button>
          `).join("")}
        </div>`;
    return `
      <div class="q-card" id="pq_${idx}">
        <div class="q-head">
          <span class="badge">Chương ${it.ch}${it.exam ? ` • Đề ${String(it.exam).padStart(2, "0")}` : ""}</span>
          <span class="badge ${lvlCls}">${lvlNames[it.lvl] || it.lvl}</span>
        </div>
        <div class="q-stem">Câu ${idx + 1}. ${it.q}</div>
        ${bodyHtml}
        <div class="exp-box" id="pexp_${idx}" style="display:none;"></div>
      </div>
    `;
  }

  function updatePracMoreWrap() {
    const wrap = document.getElementById("pracMoreWrap");
    if (!wrap) return;
    const rem = Math.max(0, pracItems.length - pracLimit);
    wrap.style.display = rem > 0 ? "flex" : "none";
    if (rem > 0) {
      document.querySelector("#btnPracMore span").textContent = `Xem thêm ${Math.min(20, rem)} câu (còn ${rem} câu)`;
    }
  }

  function renderPracticeList() {
    const el = document.getElementById("pracList");
    if (!pracItems.length) {
      el.innerHTML = '<div class="card muted">Không có câu hỏi nào phù hợp bộ lọc hiện tại.</div>';
      updatePracMoreWrap();
      return;
    }
    el.innerHTML = pracItems.slice(0, pracLimit).map((it, idx) => renderPracCardHTML(it, idx)).join("");
    renderMath(el);
    updatePracMoreWrap();
  }

  function appendPracticeChunk(nextLimit) {
    const el = document.getElementById("pracList");
    const prev = pracLimit;
    pracLimit = Math.min(pracItems.length, nextLimit);
    if (pracLimit <= prev) return;
    const frag = document.createElement("div");
    frag.innerHTML = pracItems.slice(prev, pracLimit).map((it, i) => renderPracCardHTML(it, prev + i)).join("");
    renderMath(frag);
    while (frag.firstChild) el.appendChild(frag.firstChild);
    updatePracMoreWrap();
  }

  document.getElementById("btnPracMore").addEventListener("click", () => appendPracticeChunk(pracLimit + 20));
  document.getElementById("btnPracAll").addEventListener("click", () => appendPracticeChunk(pracItems.length));

  function recordPracResult(idx, it, isOk, chosen) {
    const prog = curProg();
    pracAnswered++;
    if (isOk) pracCorrect++;
    updatePracBadge();

    if (allBankQsById[it.id]) {
      prog.bankStats[it.id] = { correct: isOk, chosen };
    }
    if (!isOk) {
      prog.wrongBank[it.id] = true;
    } else if (document.getElementById("pracCh").value === "wrong") {
      delete prog.wrongBank[it.id];
    }
    bumpStreak();

    const expEl = document.getElementById(`pexp_${idx}`);
    expEl.innerHTML = renderExplanationHTML(it, isOk, chosen);
    expEl.style.display = "block";
    renderMath(expEl);
  }

  window.__answerPrac = (idx, chosen) => {
    const card = document.getElementById(`pq_${idx}`);
    if (!card || card.dataset.done === "1") return;
    card.dataset.done = "1";
    const it = pracItems[idx];
    const isOk = chosen === it.dispAns;
    card.querySelectorAll(".opt-btn").forEach((b, bi) => {
      b.disabled = true;
      const k = ["A", "B", "C", "D"][bi];
      if (k === it.dispAns) b.classList.add("correct");
      else if (k === chosen && !isOk) b.classList.add("wrong");
    });
    recordPracResult(idx, it, isOk, chosen);
  };

  window.__answerPracShort = (idx) => {
    const card = document.getElementById(`pq_${idx}`);
    if (!card || card.dataset.done === "1") return;
    const inp = document.getElementById(`pshort_${idx}`);
    const btn = document.getElementById(`pshortbtn_${idx}`);
    const val = (inp ? inp.value : "").trim();
    if (!val) { showToast("Hãy nhập đáp số trước khi kiểm tra!", "alert-circle"); return; }
    card.dataset.done = "1";
    const it = pracItems[idx];
    const isOk = isShortMatch(val, it.dispAns);
    if (inp) {
      inp.disabled = true;
      inp.classList.add(isOk ? "correct" : "wrong");
    }
    if (btn) btn.disabled = true;
    recordPracResult(idx, it, isOk, val);
  };

  document.getElementById("btnPracStart").addEventListener("click", startPractice);
  document.getElementById("pracCh").addEventListener("change", startPractice);
  document.getElementById("pracLvl").addEventListener("change", startPractice);
  document.getElementById("pracUnansweredOnly").addEventListener("change", startPractice);

  // =========================================================================
  // MODULE 4: THI THỬ (HỖ TRỢ ĐỀ 80 CÂU / 90P VÀ ĐỀ 32 CÂU HNUE / 60P)
  // =========================================================================
  let curExam = null;
  let userAns = {};
  let flagged = new Set();
  let curIdx = 0;
  let viewAllMode = false;
  let examSubmitted = false;
  let reviewFilter = "all";
  let timerSec = 5400;
  let totalExamSec = 5400;
  let timerInt = null;

  function renderExamLobby() {
    const sub = curSub();
    const cfg = sub.examConfig;
    document.getElementById("examLobbyTitle").textContent = `Phòng Thi Thử Trực Tuyến (${cfg.totalQuestions} Câu / ${cfg.durationMin} Phút)`;
    document.getElementById("examLobbySub").innerHTML = cfg.matrixSummary;
    document.getElementById("randomExamLbl").textContent = cfg.randomBtnLabel;

    const prog = curProg();
    document.getElementById("examGrid").innerHTML = sub.exams.map((ex, i) => {
      const desc = sub.id === "triet"
        ? "80 câu trắc nghiệm • 90 phút<br>C1: 16 | C2: 32 | C3: 32"
        : "32 câu (24 TN + 8 TLN) • 60 phút<br>Thang điểm: 6,0đ TN + 4,0đ TLN";
      const attempts = (prog.examHistory || []).filter(h => h.title === ex.title);
      const best = attempts.length ? Math.max(...attempts.map(h => h.score10)).toFixed(2) : null;
      const badgeHtml = best !== null
        ? `<span class="exam-score-pill">${icon("award", 12)}Cao nhất: ${best}/10 (${attempts.length} lần)</span>`
        : `<span class="exam-score-pill todo">Chưa làm</span>`;
      const numPad = String(ex.exam).padStart(2, "0");
      const coverCls = sub.id === "matran" ? "exam-cover matran-cover" : "exam-cover";
      return `
        <div class="card exam-lobby-card stagger-in" style="animation-delay:${Math.min(0.24, i * 0.03)}s;margin:0;display:flex;flex-direction:column;justify-content:space-between;">
          <div>
            <div class="${coverCls}" data-num="${numPad}">
              <div class="exam-cover-top">
                <span class="exam-cover-tag">${sub.shortName}</span>
                <span class="exam-cover-time">${cfg.durationMin} PHÚT</span>
              </div>
              <div class="exam-cover-label">ĐỀ LUYỆN THI SỐ ${numPad}</div>
            </div>
            <div style="display:flex;justify-content:space-between;align-items:flex-start;gap:6px;flex-wrap:wrap;margin-bottom:6px;">
              <div style="font-weight:800;font-size:0.96rem;color:var(--heading-navy);text-transform:uppercase;">${ex.title}</div>
              ${badgeHtml}
            </div>
            <div class="muted" style="margin:4px 0 14px;font-size:0.83rem;">${desc}</div>
          </div>
          <button class="btn btn-primary btn-sm" style="width:100%;" onclick="window.__startExam(${ex.exam})">${best !== null ? "Làm lại đề" : "Vào phòng thi"} ${icon("chevron-right", 14)}</button>
        </div>
      `;
    }).join("");
  }

  function buildRandomExam() {
    const sub = curSub();
    const allPool = sub.exams.flatMap(e => e.questions);
    const chosen = [];
    if (sub.id === "triet") {
      const targets = [
        [1, "NB", 7], [1, "TH", 6], [1, "VD", 3],
        [2, "NB", 12], [2, "TH", 13], [2, "VD", 7],
        [3, "NB", 13], [3, "TH", 13], [3, "VD", 6],
      ];
      targets.forEach(([ch, lvl, cnt]) => {
        const subPool = allPool.filter(q => q.ch === ch && q.lvl === lvl).sort(() => Math.random() - 0.5);
        chosen.push(...subPool.slice(0, cnt));
      });
      return { title: "Đề ngẫu nhiên 80 câu (Chuẩn Ma trận)", questions: chosen };
    } else {
      const targets = [
        [1, "mcq", 4], [1, "short", 1],
        [2, "mcq", 3], [2, "short", 1],
        [3, "mcq", 3], [3, "short", 1],
        [4, "mcq", 4], [4, "short", 1],
        [5, "mcq", 4], [5, "short", 1],
        [6, "mcq", 3], [6, "short", 1],
        [7, "mcq", 3], [7, "short", 2],
      ];
      targets.forEach(([ch, typ, cnt]) => {
        const subPool = allPool.filter(q => q.ch === ch && q.type === typ).sort(() => Math.random() - 0.5);
        chosen.push(...subPool.slice(0, cnt));
      });
      chosen.sort(() => Math.random() - 0.5);
      return { title: "Đề ngẫu nhiên 32 câu (Chuẩn Ma trận HNUE)", questions: chosen };
    }
  }

  window.__startExam = (examNo) => {
    const sub = curSub();
    const cfg = sub.examConfig;
    if (examNo === "random") curExam = buildRandomExam();
    else {
      const found = sub.exams.find(e => e.exam === examNo);
      curExam = { title: found.title, questions: found.questions.slice() };
    }
    userAns = {};
    flagged = new Set();
    curIdx = 0;
    viewAllMode = false;
    examSubmitted = false;
    reviewFilter = "all";
    totalExamSec = cfg.durationMin * 60;
    timerSec = totalExamSec;

    const totalQ = curExam.questions.length;
    document.getElementById("examLobby").style.display = "none";
    document.getElementById("examRoom").style.display = "block";
    document.getElementById("examResultBanner").style.display = "none";
    document.getElementById("examReviewFilter").style.display = "none";
    document.getElementById("btnSubmitExam").style.display = "inline-flex";
    document.getElementById("examShortcutHint").style.display = "block";
    document.getElementById("examTitleLbl").textContent = curExam.title;
    document.getElementById("examSubLbl").textContent = `${totalQ} câu | ${cfg.durationMin} phút`;
    document.getElementById("palTotCnt").textContent = totalQ;
    document.getElementById("rfiltAllBtn").innerHTML = `${icon("filter", 14)}<span>Tất cả (${totalQ} câu)</span>`;
    document.getElementById("celebCloseLbl").textContent = `Xem chi tiết & Giải thích ${totalQ} câu`;
    document.getElementById("btnToggleViewMode").innerHTML = `${icon("eye", 15)}Chế độ: Từng câu`;

    startTimer();
    renderExamRoom();
  };

  document.getElementById("btnRandomExam").addEventListener("click", () => window.__startExam("random"));

  function startTimer() {
    clearInterval(timerInt);
    updateTimerDisplay();
    timerInt = setInterval(() => {
      timerSec--;
      updateTimerDisplay();
      if (timerSec <= 0) {
        clearInterval(timerInt);
        submitExam(true);
      }
    }, 1000);
  }

  function updateTimerDisplay() {
    const mm = String(Math.floor(Math.max(0, timerSec) / 60)).padStart(2, "0");
    const ss = String(Math.max(0, timerSec) % 60).padStart(2, "0");
    document.getElementById("examTimer").textContent = `${mm}:${ss}`;
    document.getElementById("examTimerBox").classList.toggle("warn", !examSubmitted && timerSec <= 300);
  }

  function hasAnsVal(v) {
    return v !== undefined && v !== null && String(v).trim() !== "";
  }

  function renderPalette() {
    const pal = document.getElementById("examPalette");
    let done = 0;
    pal.innerHTML = curExam.questions.map((q, idx) => {
      const ans = userAns[idx];
      const isDone = hasAnsVal(ans);
      if (isDone) done++;
      let cls = "pal-btn";
      if (examSubmitted) {
        cls += isQCorrect(q, ans) ? " res-ok" : " res-bad";
      } else {
        if (flagged.has(idx)) cls += " flagged";
        else if (isDone) cls += " done";
      }
      if (!viewAllMode && idx === curIdx) cls += " current";
      return `<button class="${cls}" onclick="window.__jumpExam(${idx})">${idx + 1}</button>`;
    }).join("");
    document.getElementById("palDoneCnt").textContent = done;
    document.getElementById("palFlagCnt").textContent = flagged.size;
    const spFill = document.getElementById("examSideProgFill");
    if (spFill && curExam.questions.length) spFill.style.width = `${Math.round((done / curExam.questions.length) * 100)}%`;
  }

  function renderExamQuestionHTML(q, idx) {
    const lvlNames = { NB: "Nhận biết", TH: "Thông hiểu", VD: "Vận dụng", TN: "Trắc nghiệm (0,25đ)", TLN: "Trả lời ngắn (0,5đ)" };
    const chosen = userAns[idx];
    const isFlag = flagged.has(idx);
    const isShort = q.type === "short";
    let expHtml = "";
    if (examSubmitted) {
      const ok = isQCorrect(q, chosen);
      const ansShown = isShort ? (q.ans_display || q.ans) : q.ans;
      const statusHtml = ok
        ? `${icon("check-circle", 16)} Đúng`
        : (hasAnsVal(chosen)
            ? `${icon("x-circle", 16)} Sai (Bạn ${isShort ? "nhập" : "chọn"} ${chosen} — Đáp án đúng: ${ansShown})`
            : `${icon("alert-circle", 16)} Bỏ trống — Đáp án đúng: ${ansShown}`);
      const bodyExp = curSub().id === "matran"
        ? `<div class="exp-tier"><strong>Lời giải chi tiết:</strong> ${q.why_right}</div>` +
          (q.why_wrong ? `<div class="exp-tier"><strong>Mẹo tính tay nhanh:</strong> ${q.why_wrong}</div>` : "")
        : `<div class="exp-tier"><strong>Vì sao đúng &amp; Kiến thức liên quan:</strong> ${q.why_right}</div>
           <div class="exp-tier"><strong>Vì sao các phương án nhiễu sai:</strong> ${q.why_wrong}</div>
           ${q.logic ? `<div class="exp-tier"><strong>Logic suy luận:</strong> ${q.logic}</div>` : ""}`;
      expHtml = `<div class="exp-box"><div class="exp-status" style="color:${ok ? "var(--success)" : "var(--danger)"};">${statusHtml}</div>${bodyExp}</div>`;
    }

    const chBadge = q.cd ? `Chương ${q.ch} – CĐ ${q.cd}` : `Chương ${q.ch}`;
    const lvlCls = q.lvl === "TLN" ? "vd" : (q.lvl === "TN" ? "nb" : q.lvl.toLowerCase());

    let answerArea = "";
    if (isShort) {
      const ok = examSubmitted && isQCorrect(q, chosen);
      const inpCls = examSubmitted ? (ok ? "short-inp correct" : "short-inp wrong") : "short-inp";
      const safeVal = String(chosen || "").replace(/"/g, "&quot;");
      answerArea = `
        <div class="short-box">
          <input type="text" class="${inpCls}" placeholder="Nhập kết quả (số nguyên hoặc thập phân gọn)..."
            value="${safeVal}" ${examSubmitted ? "disabled" : ""}
            oninput="window.__pickExamShort(${idx}, this.value)">
          ${examSubmitted ? `<span class="short-ans-reveal">Đáp số: ${q.ans_display || q.ans}</span>` : ""}
        </div>
      `;
    } else {
      answerArea = `
        <div class="opt-list">
          ${["A", "B", "C", "D"].map(k => {
            let cls = "opt-btn";
            if (!examSubmitted && chosen === k) cls += " selected";
            if (examSubmitted) {
              if (k === q.ans) cls += " correct";
              else if (k === chosen && chosen !== q.ans) cls += " wrong";
            }
            return `<button class="${cls}" ${examSubmitted ? "disabled" : ""} onclick="window.__pickExam(${idx}, '${k}')">
              <span class="opt-key">${k}</span><span class="opt-text">${q.opts[k]}</span>
            </button>`;
          }).join("")}
        </div>
      `;
    }

    return `
      <div class="q-card" id="eq_${idx}">
        <div class="q-head">
          <div style="display:flex;gap:6px;flex-wrap:wrap;">
            <span class="badge">${chBadge}</span>
            <span class="badge ${lvlCls}">${lvlNames[q.lvl] || q.lvl}</span>
            ${isFlag ? `<span class="badge" style="background:var(--flag-bg);color:var(--flag);">${icon("flag", 12)} Đã cắm cờ</span>` : ""}
          </div>
          ${!examSubmitted ? `<button class="btn btn-sm" onclick="window.__toggleFlag(${idx})">${icon("flag", 14)}${isFlag ? "Bỏ cờ" : "Cắm cờ"}</button>` : ""}
        </div>
        <div class="q-stem">Câu ${idx + 1}. ${q.q}</div>
        ${answerArea}
        ${expHtml}
      </div>
    `;
  }

  function renderExamRoom() {
    renderPalette();
    const cont = document.getElementById("examQuestionsContainer");
    const pager = document.getElementById("examPager");

    if (examSubmitted || viewAllMode) {
      pager.style.display = "none";
      let indices = curExam.questions.map((_, i) => i);
      if (examSubmitted) {
        if (reviewFilter === "wrong") indices = indices.filter(i => !isQCorrect(curExam.questions[i], userAns[i]));
        else if (reviewFilter === "flagged") indices = indices.filter(i => flagged.has(i));
      }
      cont.innerHTML = indices.length
        ? indices.map(i => renderExamQuestionHTML(curExam.questions[i], i)).join("")
        : '<div class="card muted">Không có câu hỏi nào thuộc bộ lọc này.</div>';
    } else {
      pager.style.display = "flex";
      cont.innerHTML = renderExamQuestionHTML(curExam.questions[curIdx], curIdx);
      document.getElementById("btnExamPrev").disabled = curIdx === 0;
      document.getElementById("btnExamNext").disabled = curIdx === curExam.questions.length - 1;
      document.getElementById("btnExamFlag").innerHTML = `${icon("flag", 15)}${flagged.has(curIdx) ? "Bỏ cắm cờ" : "Cắm cờ xem lại"}`;
    }
    renderMath(cont);
  }

  window.__pickExam = (idx, k) => {
    if (examSubmitted) return;
    userAns[idx] = k;
    const autoNext = document.getElementById("chkAutoNext").checked;
    if (!viewAllMode && autoNext && curIdx < curExam.questions.length - 1) {
      renderExamRoom();
      setTimeout(() => { curIdx++; renderExamRoom(); }, 180);
    } else {
      renderExamRoom();
    }
  };
  window.__pickExamShort = (idx, val) => {
    if (examSubmitted) return;
    if (String(val).trim() === "") delete userAns[idx];
    else userAns[idx] = val;
    renderPalette();
  };
  window.__toggleFlag = (idx) => {
    if (flagged.has(idx)) flagged.delete(idx); else flagged.add(idx);
    renderExamRoom();
  };
  window.__jumpExam = (idx) => {
    if (examSubmitted || viewAllMode) {
      document.getElementById(`eq_${idx}`)?.scrollIntoView({ behavior: "smooth", block: "start" });
    } else {
      curIdx = idx;
      renderExamRoom();
    }
  };

  document.getElementById("btnExamPrev").addEventListener("click", () => { if (curIdx > 0) { curIdx--; renderExamRoom(); } });
  document.getElementById("btnExamNext").addEventListener("click", () => {
    if (curExam && curIdx < curExam.questions.length - 1) { curIdx++; renderExamRoom(); }
  });
  document.getElementById("btnExamFlag").addEventListener("click", () => window.__toggleFlag(curIdx));
  document.getElementById("btnToggleViewMode").addEventListener("click", () => {
    if (!curExam) return;
    viewAllMode = !viewAllMode;
    document.getElementById("btnToggleViewMode").innerHTML = viewAllMode
      ? `${icon("eye", 15)}Chế độ: Toàn bộ ${curExam.questions.length} câu`
      : `${icon("eye", 15)}Chế độ: Từng câu`;
    renderExamRoom();
  });

  // Keyboard shortcuts during Mock Exam
  document.addEventListener("keydown", (e) => {
    const inExam = document.getElementById("mod-exam").classList.contains("active")
      && document.getElementById("examRoom").style.display !== "none"
      && !examSubmitted && !viewAllMode && curExam;
    if (!inExam || ["INPUT", "TEXTAREA", "SELECT"].includes(document.activeElement.tagName)) return;
    const curQ = curExam.questions[curIdx];
    const keyU = e.key.toUpperCase();
    if (curQ && curQ.type !== "short" && ["A", "B", "C", "D"].includes(keyU)) window.__pickExam(curIdx, keyU);
    else if (keyU === "F") window.__toggleFlag(curIdx);
    else if (e.code === "ArrowRight" && curIdx < curExam.questions.length - 1) { curIdx++; renderExamRoom(); }
    else if (e.code === "ArrowLeft" && curIdx > 0) { curIdx--; renderExamRoom(); }
  });

  function finalizeSubmit(auto = false) {
    if (examSubmitted) return;
    clearInterval(timerInt);
    examSubmitted = true;

    const sub = curSub();
    const prog = curProg();
    const totalQ = curExam.questions.length;
    let okTotal = 0;
    let ptsTotal = 0;
    const byCh = {};
    const byChTot = {};
    const byLvl = { NB: [0, 0], TH: [0, 0], VD: [0, 0] };
    const byType = { mcq: [0, 0], short: [0, 0] };

    curExam.questions.forEach((q, idx) => {
      byChTot[q.ch] = (byChTot[q.ch] || 0) + 1;
      if (byLvl[q.lvl]) byLvl[q.lvl][1]++;
      const tKey = q.type === "short" ? "short" : "mcq";
      byType[tKey][1]++;
      if (isQCorrect(q, userAns[idx])) {
        okTotal++;
        ptsTotal += (q.pts || (10 / totalQ));
        byCh[q.ch] = (byCh[q.ch] || 0) + 1;
        if (byLvl[q.lvl]) byLvl[q.lvl][0]++;
        byType[tKey][0]++;
      } else {
        prog.wrongBank[q.id] = true;
      }
    });

    const score10 = sub.examConfig.scoringMode === "weighted" ? ptsTotal : (okTotal / totalQ) * 10;
    const usedSec = Math.max(0, totalExamSec - timerSec);
    const usedStr = `${String(Math.floor(usedSec / 60)).padStart(2, "0")}:${String(usedSec % 60).padStart(2, "0")}`;
    const rank = score10 >= 9 ? "Xuất sắc" : (score10 >= 8 ? "Giỏi" : (score10 >= 6.5 ? "Khá" : (score10 >= 5 ? "Trung bình" : "Cần ôn tập thêm")));

    const nowStr = new Date().toLocaleString("vi-VN");
    prog.examHistory.push({
      date: nowStr,
      title: curExam.title,
      score10,
      correct: okTotal,
      total: totalQ,
      byCh,
      byType,
    });
    bumpStreak();
    renderExamLobby();

    document.getElementById("btnSubmitExam").style.display = "none";
    document.getElementById("examShortcutHint").style.display = "none";
    document.getElementById("examReviewFilter").style.display = "block";
    const resEl = document.getElementById("examResultBanner");
    resEl.style.display = "block";

    const pillsHtml = sub.id === "triet"
      ? `<span class="badge nb">Nhận biết: ${byLvl.NB[0]}/${byLvl.NB[1]}</span>
         <span class="badge th">Thông hiểu: ${byLvl.TH[0]}/${byLvl.TH[1]}</span>
         <span class="badge vd">Vận dụng: ${byLvl.VD[0]}/${byLvl.VD[1]}</span>`
      : `<span class="badge nb">Trắc nghiệm: ${byType.mcq[0]}/${byType.mcq[1]} (${(byType.mcq[0]*0.25).toFixed(2)}đ)</span>
         <span class="badge vd">Trả lời ngắn: ${byType.short[0]}/${byType.short[1]} (${(byType.short[0]*0.5).toFixed(2)}đ)</span>`;

    const chBarsHtml = Object.keys(byChTot).sort((a, b) => Number(a) - Number(b)).map(ch => {
      const okc = byCh[ch] || 0;
      const totc = byChTot[ch] || 1;
      const pctc = Math.round((okc / totc) * 100);
      return `<div style="font-size:0.84rem;font-weight:600;">Chương ${ch}: ${okc}/${totc} (${pctc}%)</div>
              <div class="prog-bar"><div class="prog-fill" style="width:${pctc}%"></div></div>`;
    }).join("");

    resEl.innerHTML = `
      <div style="display:flex;justify-content:space-between;align-items:flex-start;flex-wrap:wrap;gap:18px;">
        <div>
          <div class="stat-label">${auto ? "Hết giờ – Đã tự động nộp bài" : "Kết quả bài thi"} • Xếp loại: ${rank}</div>
          <div style="font-size:2rem;font-weight:800;color:var(--primary);margin:4px 0;">${score10.toFixed(2)} / 10 điểm
            <span style="font-size:1.05rem;color:var(--text-muted);font-weight:600;">(${okTotal}/${totalQ} câu đúng)</span>
          </div>
          <div class="muted" style="margin-bottom:8px;">Thời gian hoàn thành: <strong>${usedStr}</strong></div>
          <div style="display:flex;gap:8px;flex-wrap:wrap;">${pillsHtml}</div>
        </div>
        <div style="min-width:280px;flex:1;max-width:440px;">${chBarsHtml}</div>
      </div>
    `;
    renderExamRoom();
    window.scrollTo({ top: 0, behavior: "smooth" });
    showToast("Đã nộp bài & chấm điểm!", "award");
    launchCelebrationEffect(score10, okTotal, totalQ, rank, usedStr, byCh, byChTot, byType, auto);
  }

  function submitExam(auto = false) {
    if (examSubmitted) return;
    if (auto) {
      finalizeSubmit(true);
      return;
    }
    const totalQ = curExam.questions.length;
    const doneCnt = curExam.questions.filter((_, i) => hasAnsVal(userAns[i])).length;
    const leftCnt = totalQ - doneCnt;
    const flagCnt = flagged.size;
    document.getElementById("submitModalBody").innerHTML = `
      <p style="margin-bottom:10px;">Bạn có chắc chắn muốn nộp bài thi ngay bây giờ?</p>
      <div style="display:flex;gap:8px;flex-wrap:wrap;">
        <span class="badge nb">Đã làm: ${doneCnt}/${totalQ} câu</span>
        <span class="badge ${leftCnt > 0 ? "vd" : "th"}">Chưa làm: ${leftCnt} câu</span>
        <span class="badge" style="background:var(--flag-bg);color:var(--flag);">Đang cắm cờ: ${flagCnt} câu</span>
      </div>
    `;
    document.getElementById("submitModal").classList.add("open");
  }

  document.getElementById("btnCancelSubmit").addEventListener("click", () => {
    document.getElementById("submitModal").classList.remove("open");
  });
  document.getElementById("btnConfirmSubmit").addEventListener("click", () => {
    document.getElementById("submitModal").classList.remove("open");
    finalizeSubmit(false);
  });
  document.getElementById("submitModal").addEventListener("click", (e) => {
    if (e.target.id === "submitModal") document.getElementById("submitModal").classList.remove("open");
  });

  document.getElementById("btnSubmitExam").addEventListener("click", () => submitExam(false));
  document.getElementById("examReviewFilter").addEventListener("click", (e) => {
    const p = e.target.closest(".pill");
    if (!p) return;
    reviewFilter = p.dataset.rfilt;
    document.querySelectorAll("#examReviewFilter .pill").forEach(x => x.classList.toggle("active", x === p));
    renderExamRoom();
  });
  document.getElementById("btnExitExam").addEventListener("click", () => {
    if (!examSubmitted && Object.keys(userAns).length > 0) {
      if (!confirm("Bài thi đang làm chưa nộp. Thoát ra sẽ mất bài đang làm?")) return;
    }
    clearInterval(timerInt);
    document.getElementById("examRoom").style.display = "none";
    document.getElementById("examLobby").style.display = "block";
  });

  // =========================================================================
  // HIỆU ỨNG TOÀN MÀN HÌNH KHI HOÀN THÀNH BÀI THI
  // =========================================================================
  let celebRaf = null;

  function startConfettiBurst() {
    if (typeof window.confetti === "function") {
      try {
        window.confetti({ particleCount: 75, spread: 70, origin: { y: 0.62 } });
      } catch (e) {}
    }
    const canvas = document.getElementById("celebrationCanvas");
    const ctx = canvas.getContext("2d");
    canvas.width = window.innerWidth;
    canvas.height = window.innerHeight;
    canvas.style.display = "block";

    const colors = ["#1D4ED8", "#0F766E", "#16A34A", "#F59E0B", "#3B82F6", "#EC4899"];
    const pieces = Array.from({ length: 130 }, () => ({
      x: Math.random() * canvas.width,
      y: -20 - Math.random() * canvas.height * 0.45,
      w: 6 + Math.random() * 6,
      h: 8 + Math.random() * 7,
      vx: (Math.random() - 0.5) * 4.5,
      vy: 2.6 + Math.random() * 4.2,
      rot: Math.random() * Math.PI * 2,
      vrot: (Math.random() - 0.5) * 0.18,
      color: colors[Math.floor(Math.random() * colors.length)],
      alpha: 1,
    }));

    const startTime = performance.now();
    if (celebRaf) cancelAnimationFrame(celebRaf);

    function step(now) {
      const elapsed = now - startTime;
      ctx.clearRect(0, 0, canvas.width, canvas.height);
      let alive = 0;
      pieces.forEach(p => {
        p.x += p.vx;
        p.y += p.vy;
        p.vy += 0.045;
        p.rot += p.vrot;
        if (elapsed > 2400) p.alpha = Math.max(0, p.alpha - 0.025);
        if (p.alpha > 0 && p.y < canvas.height + 40) {
          alive++;
          ctx.save();
          ctx.globalAlpha = p.alpha;
          ctx.translate(p.x, p.y);
          ctx.rotate(p.rot);
          ctx.fillStyle = p.color;
          ctx.fillRect(-p.w / 2, -p.h / 2, p.w, p.h);
          ctx.restore();
        }
      });
      if (alive > 0 && elapsed < 4200) {
        celebRaf = requestAnimationFrame(step);
      } else {
        ctx.clearRect(0, 0, canvas.width, canvas.height);
        canvas.style.display = "none";
      }
    }
    celebRaf = requestAnimationFrame(step);
  }

  function launchCelebrationEffect(score10, okTotal, totalQ, rank, usedStr, byCh, byChTot, byType, auto) {
    const ov = document.getElementById("examCompleteOverlay");
    const badge = document.getElementById("celebBadge");
    const titleEl = document.getElementById("celebTitle");
    const scoreEl = document.getElementById("celebScore");
    const metaEl = document.getElementById("celebMeta");
    const pillsEl = document.getElementById("celebPills");

    badge.classList.toggle("gold", score10 >= 8);
    titleEl.textContent = auto
      ? "Hết giờ – Đã tự động nộp bài!"
      : (score10 >= 8 ? "Xuất sắc! Hoàn thành bài thi ấn tượng!" : "Chúc mừng bạn đã hoàn thành bài thi!");

    metaEl.innerHTML = `Đúng <strong>${okTotal}/${totalQ}</strong> câu • Xếp loại: <strong>${rank}</strong> • Thời gian: <strong>${usedStr}</strong>`;
    if (curSub().id === "triet") {
      pillsEl.innerHTML = `
        <span class="badge nb">Chương 1: ${byCh[1] || 0}/${byChTot[1] || 16}</span>
        <span class="badge th">Chương 2: ${byCh[2] || 0}/${byChTot[2] || 32}</span>
        <span class="badge vd">Chương 3: ${byCh[3] || 0}/${byChTot[3] || 32}</span>
      `;
    } else {
      pillsEl.innerHTML = `
        <span class="badge nb">Trắc nghiệm: ${byType.mcq[0]}/${byType.mcq[1]}</span>
        <span class="badge vd">Trả lời ngắn: ${byType.short[0]}/${byType.short[1]}</span>
      `;
    }

    scoreEl.textContent = "0.00 / 10";
    ov.classList.add("open");
    startConfettiBurst();

    const t0 = performance.now();
    const dur = 750;
    function animScore(now) {
      const p = Math.min(1, (now - t0) / dur);
      const eased = 1 - Math.pow(1 - p, 3);
      scoreEl.textContent = `${(score10 * eased).toFixed(2)} / 10`;
      if (p < 1) requestAnimationFrame(animScore);
    }
    requestAnimationFrame(animScore);
  }

  function closeCelebration() {
    document.getElementById("examCompleteOverlay").classList.remove("open");
  }

  document.getElementById("btnCloseCelebration").addEventListener("click", closeCelebration);
  document.getElementById("btnCelebrationLobby").addEventListener("click", () => {
    closeCelebration();
    document.getElementById("examRoom").style.display = "none";
    document.getElementById("examLobby").style.display = "block";
  });
  document.getElementById("examCompleteOverlay").addEventListener("click", (e) => {
    if (e.target.id === "examCompleteOverlay") closeCelebration();
  });
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape") closeCelebration();
  });

  // =========================================================================
  // MODULE 5: PODCAST ÔN TẬP THÔNG MINH (TRIẾT HỌC & MA TRẬN)
  // =========================================================================
  const synth = window.speechSynthesis || null;
  let podAudio = new Audio();
  podAudio.preload = "auto";
  podAudio.referrerPolicy = "no-referrer";
  const podPreloadMap = new Map();

  let podEpisodes = [];
  let podFiltered = [];
  let podChFilter = "all";
  let podEpIdx = 0;
  let podLineIdx = 0;
  let podLines = [];
  let podState = "stopped";
  let podRate = 1.0;
  let podVolume = 1.0;
  let podIsSeeking = false;
  let podVoices = [];
  let podSelectedVoiceURI = "";
  let podSleepTimer = null;
  let podRunToken = 0;

  function romanToArabic(rom) {
    const map = { I: 1, V: 5, X: 10, L: 50 };
    let total = 0;
    const s = String(rom || "").toUpperCase();
    for (let i = 0; i < s.length; i++) {
      const cur = map[s[i]] || 0;
      const nxt = map[s[i + 1]] || 0;
      total += cur < nxt ? -cur : cur;
    }
    return total > 0 ? String(total) : rom;
  }

  const POD_ABBR_LIST = [
    ["Đảng CSVN", "Đảng Cộng sản Việt Nam"],
    ["ĐCSVN", "Đảng Cộng sản Việt Nam"],
    ["CSVN", "Cộng sản Việt Nam"],
    ["CM DCTS", "cách mạng dân chủ tư sản"],
    ["CM XHCN", "cách mạng xã hội chủ nghĩa"],
    ["CMVS", "cách mạng vô sản"],
    ["CMXH", "cách mạng xã hội"],
    ["DCTS", "dân chủ tư sản"],
    ["CNDVBC", "chủ nghĩa duy vật biện chứng"],
    ["CNDVLS", "chủ nghĩa duy vật lịch sử"],
    ["CNDVSH", "chủ nghĩa duy vật siêu hình"],
    ["CNDV", "chủ nghĩa duy vật"],
    ["CNDTKQ", "chủ nghĩa duy tâm khách quan"],
    ["CNDTCQ", "chủ nghĩa duy tâm chủ quan"],
    ["CNDT", "chủ nghĩa duy tâm"],
    ["PBCDV", "phép biện chứng duy vật"],
    ["PBC", "phép biện chứng"],
    ["DVBC", "duy vật biện chứng"],
    ["DVLS", "duy vật lịch sử"],
    ["DV/DT", "duy vật hoặc duy tâm"],
    ["HTKT–XH", "hình thái kinh tế xã hội"],
    ["HTKT-XH", "hình thái kinh tế xã hội"],
    ["HTKTXH", "hình thái kinh tế xã hội"],
    ["KT–XH", "kinh tế xã hội"],
    ["KT-XH", "kinh tế xã hội"],
    ["KTXH", "kinh tế xã hội"],
    ["CT–XH", "chính trị xã hội"],
    ["CT-XH", "chính trị xã hội"],
    ["CTXH", "chính trị xã hội"],
    ["VH–XH", "văn hóa xã hội"],
    ["VH-XH", "văn hóa xã hội"],
    ["KH–CN", "khoa học công nghệ"],
    ["KH-CN", "khoa học công nghệ"],
    ["KHCN", "khoa học công nghệ"],
    ["KH–KT", "khoa học kỹ thuật"],
    ["KH-KT", "khoa học kỹ thuật"],
    ["KHKT", "khoa học kỹ thuật"],
    ["VC–YT", "vật chất và ý thức"],
    ["VC-YT", "vật chất và ý thức"],
    ["KTCT", "kinh tế chính trị"],
    ["KHTN", "khoa học tự nhiên"],
    ["KHXH", "khoa học xã hội"],
    ["PTSX", "phương thức sản xuất"],
    ["LLSX", "lực lượng sản xuất"],
    ["QHSX", "quan hệ sản xuất"],
    ["TLSX", "tư liệu sản xuất"],
    ["TLLĐ", "tư liệu lao động"],
    ["CCLĐ", "công cụ lao động"],
    ["ĐTLĐ", "đối tượng lao động"],
    ["SXVC", "sản xuất vật chất"],
    ["CSHT", "cơ sở hạ tầng"],
    ["KTTT", "kiến trúc thượng tầng"],
    ["TTXH", "tồn tại xã hội"],
    ["YTXH", "ý thức xã hội"],
    ["QCND", "quần chúng nhân dân"],
    ["GCCN", "giai cấp công nhân"],
    ["GCTS", "giai cấp tư sản"],
    ["XHCN", "xã hội chủ nghĩa"],
    ["CNXH", "chủ nghĩa xã hội"],
    ["TBCN", "tư bản chủ nghĩa"],
    ["CNTB", "chủ nghĩa tư bản"],
    ["CNCS", "chủ nghĩa cộng sản"],
    ["PPL", "phương pháp luận"],
    ["TGQ", "thế giới quan"],
    ["HNUE", "Đại học Sư phạm Hà Nội"],
    ["LMS", "hệ thống thi trực tuyến"],
    ["NEP", "chính sách kinh tế mới"],
    ["FDI", "đầu tư trực tiếp nước ngoài"],
    ["GDP", "tổng sản phẩm quốc nội"],
    ["STT", "số thứ tự"],
    ["AI", "trí tuệ nhân tạo"],
    ["VN", "Việt Nam"],
    ["LĐ", "lao động"],
    ["KH", "khoa học"],
    ["CM", "cách mạng"],
    ["DT", "duy tâm"],
    ["DV", "duy vật"],
    ["VD", "ví dụ"],
    ["TK", "thế kỷ"],
    ["BĐSC", "biến đổi sơ cấp"],
    ["BCNN", "bội chung nhỏ nhất"],
    ["TN", "trắc nghiệm"],
    ["TLN", "trả lời ngắn"],
  ].map(([k, v]) => {
    const esc = k.replace(/[.*+?^${}()|[\\]\\\\]/g, "\\\\$&");
    return [new RegExp(`(?<![A-Za-zÀ-ỹĐđ0-9])${esc}(?![A-Za-zÀ-ỹĐđ0-9])`, "g"), v];
  });

  function latexToSpokenVietnamese(raw) {
    let s = String(raw || "");
    if (!s.includes("$") && !s.includes("\\\\")) return s;
    s = s
      .replace(/\\\\begin\\{(?:pmatrix|bmatrix)\\}[\\s\\S]*?\\\\end\\{(?:pmatrix|bmatrix)\\}/g, " ma trận ")
      .replace(/\\\\begin\\{vmatrix\\}[\\s\\S]*?\\\\end\\{vmatrix\\}/g, " định thức ")
      .replace(/\\\\begin\\{cases\\}([\\s\\S]*?)\\\\end\\{cases\\}/g, " hệ $1 ")
      .replace(/\\\\begin\\{array\\}[\\s\\S]*?\\\\end\\{array\\}/g, " biểu thức ")
      .replace(/\\\\frac\\{([^{}]+)\\}\\{([^{}]+)\\}/g, "$1 phần $2")
      .replace(/\\\\sqrt\\[([^\\]]+)\\]\\{([^{}]+)\\}/g, "căn bậc $1 của $2")
      .replace(/\\\\sqrt\\{([^{}]+)\\}/g, "căn bậc hai của $1")
      .replace(/\\\\mathbb\\{R\\}/g, "tập số thực R")
      .replace(/\\\\mathbb\\{N\\}\\^\\*/g, "tập số tự nhiên khác không")
      .replace(/\\\\mathbb\\{N\\}/g, "tập số tự nhiên N")
      .replace(/\\\\mathbb\\{Z\\}_?\\+/g, "tập số nguyên dương")
      .replace(/\\\\mathbb\\{Z\\}/g, "tập số nguyên Z")
      .replace(/\\\\mathbb\\{C\\}/g, "tập số phức C")
      .replace(/\\\\mathcal\\{P\\}/g, "tập lũy thừa")
      .replace(/\\\\mathrm\\{rank\\}/g, "hạng của")
      .replace(/\\\\mathrm\\{tr\\}/g, "vết của")
      .replace(/\\\\mathrm\\{id\\}(?:_([A-Za-z0-9]+))?/g, "ánh xạ đồng nhất $1")
      .replace(/\\\\mathrm\\{Re\\}\\s*/g, "phần thực ")
      .replace(/\\\\mathrm\\{Im\\}\\s*f\\b/g, "tập ảnh của f")
      .replace(/\\\\mathrm\\{Im\\}\\s*/g, "phần ảo ")
      .replace(/\\\\mathrm\\{sgn\\}/g, "dấu của")
      .replace(/\\\\mathrm\\{ord\\}/g, "cấp của")
      .replace(/\\\\mathrm\\{BCNN\\}|\\\\mathrm\\{lcm\\}/g, "bội chung nhỏ nhất")
      .replace(/\\\\mathrm\\{diag\\}/g, "ma trận chéo")
      .replace(/C_([A-Za-z0-9]+)\\s*([A-Za-z0-9]+)/g, "phần bù của $2 trong $1")
      .replace(/\\\\det\\b/g, "định thức")
      .replace(/\\\\dim\\b/g, "số chiều")
      .replace(/\\\\lim_\\{[^}]*\\}/g, "giới hạn")
      .replace(/\\\\lim\\b/g, "giới hạn")
      .replace(/\\\\sum_\\{[^}]*\\}\\^\\{[^}]*\\}/g, "tổng")
      .replace(/\\\\prod_\\{[^}]*\\}\\^\\{[^}]*\\}/g, "tích")
      .replace(/\\\\overline\\{([^}]+)\\}/g, "$1 liên hợp")
      .replace(/\\\\overrightarrow\\{([^}]+)\\}/g, "véctơ $1")
      .replace(/\\^\\{-1\\}|\\^-1/g, " nghịch đảo")
      .replace(/\\^\\{t\\}|\\^t\\b/g, " chuyển vị")
      .replace(/\\\\implies/g, " suy ra ")
      .replace(/\\\\iff/g, " khi và chỉ khi ")
      .replace(/\\\\rightarrow|\\\\to\\b/g, " đến ")
      .replace(/\\\\mapsto/g, " biến thành ")
      .replace(/\\\\subsetneq/g, " là tập con thực sự của ")
      .replace(/\\\\subset/g, " là tập con của ")
      .replace(/\\\\setminus/g, " hiệu ")
      .replace(/\\\\cup/g, " hợp ")
      .replace(/\\\\cap/g, " giao ")
      .replace(/\\\\Delta/g, " đenta ")
      .replace(/\\\\times|\\\\cdot/g, " nhân ")
      .replace(/\\\\notin/g, " không thuộc ")
      .replace(/\\\\in\\b/g, " thuộc ")
      .replace(/\\\\forall/g, " với mọi ")
      .replace(/\\\\exists!/g, " tồn tại duy nhất ")
      .replace(/\\\\exists/g, " tồn tại ")
      .replace(/\\\\neq|\\\\ne\\b/g, " khác ")
      .replace(/\\\\leq|\\\\le\\b/g, " nhỏ hơn hoặc bằng ")
      .replace(/\\\\geq|\\\\ge\\b/g, " lớn hơn hoặc bằng ")
      .replace(/\\\\approx/g, " xấp xỉ ")
      .replace(/\\\\circ/g, " hợp ")
      .replace(/\\\\infty/g, " vô cùng ")
      .replace(/\\\\lambda/g, " lam-đa ")
      .replace(/\\\\sigma/g, " xích-ma ")
      .replace(/\\\\tau/g, " tô ")
      .replace(/\\\\varphi/g, " phi ")
      .replace(/\\\\alpha/g, " an-pha ")
      .replace(/\\\\beta/g, " bê-ta ")
      .replace(/\\\\gamma/g, " gam-ma ")
      .replace(/\\\\pi\\b/g, " pi ")
      .replace(/\\\\cos/g, " cốt ")
      .replace(/\\\\sin/g, " sin ")
      .replace(/\\\\text\\{([^{}]*)\\}/g, " $1 ")
      .replace(/\\\\(?:left|right|big|Big|quad|qquad|;|,|!|vdots|ddots|cdots|dots|ldots)\\b/g, " ")
      .replace(/\\\\[a-zA-Z]+/g, " ")
      .replace(/_\\{([^{}]+)\\}/g, " $1 ")
      .replace(/\\^\\{([^{}]+)\\}/g, " mũ $1 ")
      .replace(/_([A-Za-z0-9]+)/g, " $1 ")
      .replace(/\\^([A-Za-z0-9]+)/g, " mũ $1 ")
      .replace(/[\\$\\{\\}\\\\_^]/g, " ")
      .replace(/\\s+/g, " ")
      .trim();
    return s;
  }

  function normalizeVietnameseProsody(raw) {
    let s = latexToSpokenVietnamese(String(raw || "").replace(/\\s+/g, " ").trim());
    if (!s) return "";

    s = s.replace(/^(?:[IVX]+\\.|\\d+(?:\\.\\d+)*[.)]?|[a-zA-Z][.)]|[-•*+])\\s+/, "");

    const POD_ORD = ["", "thứ nhất", "thứ hai", "thứ ba", "thứ tư", "thứ năm", "thứ sáu", "thứ bảy", "thứ tám", "thứ chín"];
    const POD_NUMW = ["không", "một", "hai", "ba", "bốn", "năm", "sáu", "bảy", "tám", "chín"];
    s = s
      .replace(/(^|[:;]\\s*)([1-9])[.)]\\s+(?=[A-ZÀ-Ỹa-zà-ỹ])/g, (m, pre, n) => `${pre}${POD_ORD[Number(n)]}, `)
      .replace(/\\(([1-9])\\)\\s*/g, (m, n) => `${POD_ORD[Number(n)]}, `)
      .replace(/\\s*(?:\\.{3}|…)\\s*(?=[)\\]\\.,;:]|$)/g, " vân vân")
      .replace(/\\s*(?:\\.{3}|…)\\s*/g, ", ")
      .replace(/\\bv\\.v\\.?/gi, "vân vân")
      .replace(/(?<![\\d/.,])0([1-9])(?![\\d/.,])/g, (m, n) => POD_NUMW[Number(n)])
      .replace(/(kinh tế|chính trị|văn hóa|tâm lý|khoa học)\\s*[–-]\\s*(xã hội|công nghệ|kỹ thuật|tư tưởng)/gi, "$1 $2")
      .replace(/(quốc phòng)\\s*[–-]\\s*(an ninh)/gi, "$1 và $2")
      .replace(/(vật chất)\\s*[–-]\\s*(kỹ thuật)/gi, "$1 và $2")
      .replace(/(Pháp)\\s*[–-]\\s*(Đức)/g, "$1 và $2");

    s = s
      .replace(/Mác\\s*[–-]\\s*Lênin/gi, "Mác Lê-nin")
      .replace(/G\\.W\\.F\\.\\s*Hêghen/g, "Hê-ghen")
      .replace(/T\\.H\\.\\s*Huxley/g, "Hắc-xli")
      .replace(/V\\.I\\.\\s*Lênin/g, "Lê-nin")
      .replace(/Ph\\.\\s*Ăngghen/g, "Phri-đrích Ăng-ghen")
      .replace(/C\\.\\s*Mác/g, "Các Mác")
      .replace(/L\\.\\s*Phoiơbắc/g, "Phoi-ơ-bắc")
      .replace(/I\\.\\s*Cantơ/g, "Can-tơ")
      .replace(/A\\.\\s*Anhxtanh/g, "Anh-xtanh")
      .replace(/R\\.\\s*Descartes/g, "Đề-các")
      .replace(/D\\.\\s*Hume/g, "Đê-vít Hium")
      .replace(/G\\.\\s*Berkeley/g, "Béc-cơ-li");

    const convRomanSeq = seq => seq
      .replace(/\\s*[–-]\\s*/g, " đến ")
      .replace(/[IVX]{1,6}/g, m => romanToArabic(m));

    s = s
      .replace(/(?:tr\\.\\s*CN|(?<![A-Za-zÀ-ỹĐđ])TCN)(?![A-Za-zÀ-ỹĐđ])/gi, "trước Công nguyên")
      .replace(/(?<![A-Za-zÀ-ỹĐđ])tr\\.\\s*(\\d+)(?:\\s*[–-]\\s*(\\d+))?/gi, (_, p1, p2) => p2 ? `trang ${p1} đến ${p2}` : `trang ${p1}`)
      .replace(/\\bK(\\d{2})\\b/g, "khóa $1")
      .replace(/(?:(?<![A-Za-zÀ-ỹĐđ])TK|thế kỷ|Thế kỷ)\\s*([IVX]{1,6}(?:\\s*(?:,|[–-])\\s*[IVX]{1,6})*)(?![A-Za-zÀ-ỹĐđ])/g,
        (_, seq) => `thế kỷ ${convRomanSeq(seq)}`)
      .replace(/(điển hình)\\s+([IVX]{2,6})\\s*[–-]\\s*([IVX]{2,6})(?![A-Za-zÀ-ỹĐđ])/gi,
        (_, w, r1, r2) => `${w} thế kỷ ${romanToArabic(r1)} đến ${romanToArabic(r2)}`)
      .replace(/(Đại hội|Quốc tế)\\s+([IVX]{1,6}(?:\\s*(?:,|[–-])\\s*[IVX]{1,6})*)(?![A-Za-zÀ-ỹĐđ])/gi,
        (_, w, seq) => `${w} ${convRomanSeq(seq)}`)
      .replace(/\\b(\\d{1,2})\\/(\\d{1,2})\\/(\\d{4})\\b/g, "ngày $1 tháng $2 năm $3")
      .replace(/(?<!\\d\\/)\\b(\\d{1,2})\\/(\\d{4})\\b/g, "tháng $1 năm $2")
      .replace(/\\b(1[5-9]\\d{2}|20\\d{2})\\s*[–-]\\s*(1[5-9]\\d{2}|20\\d{2})\\b/g, "từ năm $1 đến năm $2");

    s = s
      .replace(/(?<![A-Za-zÀ-ỹĐđ])vs\\.?(?![A-Za-zÀ-ỹĐđ])/gi, "so với")
      .replace(/\\s*&\\s*/g, " và ")
      .replace(/\\s*\\|\\s*/g, ". ");

    for (let i = 0; i < POD_ABBR_LIST.length; i++) {
      s = s.replace(POD_ABBR_LIST[i][0], POD_ABBR_LIST[i][1]);
    }

    const lettersOnly = s.replace(/[^A-Za-zÀ-ỹĐđ]/g, "");
    const upperOnly = s.replace(/[^A-ZÀÁẢÃẠĂẮẰẲẴẶÂẤẦẨẪẬĐÈÉẺẼẸÊẾỀỂỄỆÌÍỈĨỊÒÓỎÕỌÔỐỒỔỖỘƠỚỜỞỠỢÙÚỦŨỤƯỨỪỬỮỰỲÝỶỸỴ]/g, "");
    if (lettersOnly.length > 6 && (upperOnly.length / lettersOnly.length) > 0.72) {
      s = s.toLowerCase()
        .replace(/\\bmác\\b/g, "Mác")
        .replace(/\\blê-nin\\b/g, "Lê-nin")
        .replace(/\\blênin\\b/g, "Lê-nin")
        .replace(/\\bviệt nam\\b/g, "Việt Nam")
        .replace(/\\bhồ chí minh\\b/g, "Hồ Chí Minh");
    }

    s = s.replace(/([A-Za-zÀ-ỹĐđ]+(?:(?:\\s+|\\s*[–-]\\s*)[A-Za-zÀ-ỹĐđ]+){1,5})[“”"']*\\s*\\(\\s*([^()]{3,80})\\s*\\)/g, (full, before, inside) => {
      const normCmp = str => str.toLowerCase().replace(/[–-]/g, " ").replace(/\\s+/g, " ").trim();
      if (normCmp(before).endsWith(normCmp(inside))) return before;
      return full;
    });

    s = s
      .replace(/\\s*↔\\s*/g, ", tác động qua lại với ")
      .replace(/\\s*[→⇒]\\s*/g, ", dẫn đến ")
      .replace(/\\s*\\+\\s*/g, " cộng ")
      .replace(/\\s*=\\s*/g, " bằng ")
      .replace(/([a-zA-ZÀ-ỹĐđ])\\s*\\/\\s*([a-zA-ZÀ-ỹĐđ])/g, "$1 hoặc $2");

    s = s
      .replace(/\\(\\s*(?:ví dụ|vd)\\s*[:,-]?\\s*([^)]+)\\)/gi, ", chẳng hạn như $1, ")
      .replace(/\\(\\s*(?:hay|tức là)\\s+([^)]+)\\)/gi, ", hay $1, ")
      .replace(/\\(([^)]{1,140})\\)/g, ", $1, ");

    s = s
      .replace(/^([^:.]{3,90}):\\s+(Là|Gồm|Bao gồm|Có)\\s+/, (m, head, w) => `${head} ${w.toLowerCase()} `)
      .replace(/[()]/g, ", ");

    s = s
      .replace(/[“”"*]/g, "")
      .replace(/\\s*[—–]\\s*/g, ", ")
      .replace(/\\s*:\\s*/g, ": ")
      .replace(/(,\\s*){2,}/g, ", ")
      .replace(/(\\.\\s*){2,}/g, ". ")
      .replace(/\\s+([,.!?:;])/g, "$1")
      .replace(/,\\s*([.!?:;])/g, "$1")
      .replace(/\\s{2,}/g, " ")
      .replace(/^,\\s*/, "")
      .trim();

    s = s
      .replace(/([.!?])\\s*[;,:]+/g, "$1")
      .replace(/[;,]+\\s*([.!?])/g, "$1")
      .replace(/:\\s*,/g, ":")
      .replace(/,\\s*:/g, ":")
      .replace(/(\\.\\s*){2,}/g, ". ")
      .replace(/\\s{2,}/g, " ")
      .trim();

    if (s) {
      s = s.charAt(0).toUpperCase() + s.slice(1);
      s = s.replace(/;$/, ".");
      if (!/[.!?:]$/.test(s)) s += ".";
    }
    return s;
  }

  function mergeIntoBreathGroups(sentences, maxLen = 185) {
    const groups = [];
    let buf = "";

    const pushSplitLong = (sentence) => {
      if (sentence.length <= maxLen) { groups.push(sentence); return; }
      const clauses = sentence.split(/(?<=;|,)\\s+/).filter(Boolean);
      let sub = "";
      clauses.forEach(cl => {
        if (sub && (sub.length + 1 + cl.length) > maxLen) {
          groups.push(sub.trim());
          sub = cl;
        } else {
          sub = sub ? `${sub} ${cl}` : cl;
        }
      });
      if (sub) {
        if (sub.length <= maxLen) {
          groups.push(sub.trim());
        } else {
          const words = sub.split(" ");
          let wbuf = "";
          words.forEach(w => {
            if (wbuf && (wbuf.length + 1 + w.length) > maxLen) {
              groups.push(wbuf.trim());
              wbuf = w;
            } else {
              wbuf = wbuf ? `${wbuf} ${w}` : w;
            }
          });
          if (wbuf) groups.push(wbuf.trim());
        }
      }
    };

    sentences.forEach(sent => {
      const clean = sent.trim();
      if (!clean) return;
      if (clean.length > maxLen) {
        if (buf) { groups.push(buf.trim()); buf = ""; }
        pushSplitLong(clean);
      } else if (buf && (buf.length + 1 + clean.length) <= maxLen) {
        buf = `${buf} ${clean}`;
      } else {
        if (buf) groups.push(buf.trim());
        buf = clean;
      }
    });
    if (buf) groups.push(buf.trim());
    return groups;
  }

  function htmlToSpokenLines(ch, chShort, rawTitle, htmlStr) {
    const tmp = document.createElement("div");
    tmp.innerHTML = htmlStr;

    tmp.querySelectorAll("table").forEach(tbl => {
      const trs = Array.from(tbl.querySelectorAll("tr"));
      if (!trs.length) { tbl.remove(); return; }
      const headers = Array.from(trs[0].querySelectorAll("th,td")).map(c => c.textContent.replace(/\\s+/g, " ").trim());
      const isSttCol = /^stt$/i.test(headers[0] || "");
      const spokenRows = ["Sau đây là phần đối chiếu các nội dung quan trọng."];
      trs.slice(1).forEach(tr => {
        const cells = Array.from(tr.querySelectorAll("th,td")).map(c => c.textContent.replace(/\\s+/g, " ").trim());
        if (isSttCol && cells.length === 3) {
          spokenRows.push(`Điểm số ${cells[0]}, về ${cells[1]}: ${cells[2]}.`);
        } else if (isSttCol && cells.length > 3) {
          const parts = [];
          for (let k = 1; k < cells.length; k++) {
            const hName = headers[k] || `nội dung ${k}`;
            parts.push(`${hName} là ${cells[k]}`);
          }
          spokenRows.push(`Mục số ${cells[0]}: ${parts.join("; ")}.`);
        } else if (cells.length >= 3 && headers.length >= 3) {
          let rowSpeech = `Xét ${cells[0]}: ${headers[1]} là ${cells[1]}`;
          for (let k = 2; k < cells.length; k++) {
            const hName = headers[k] || `khía cạnh ${k}`;
            rowSpeech += `; ${hName} là ${cells[k]}`;
          }
          spokenRows.push(rowSpeech + ".");
        } else if (cells.length === 2) {
          spokenRows.push(`Về ${cells[0]}, nội dung cốt lõi là: ${cells[1]}.`);
        } else if (cells.length) {
          spokenRows.push(cells.join(", ") + ".");
        }
      });
      const holder = document.createElement("div");
      holder.className = "pod-table-narr";
      spokenRows.forEach(sr => {
        const p = document.createElement("p");
        p.textContent = sr;
        holder.appendChild(p);
      });
      tbl.replaceWith(holder);
    });

    let titleNum = "";
    let titleRest = rawTitle;
    const tm = String(rawTitle).match(/^\\s*(?:[A-ZĐ]\\.\\s*)?chủ đề\\s*(\\d+)\\s*[:.\\-–]\\s*(.+)$/i);
    if (tm) { titleNum = tm[1]; titleRest = tm[2]; }
    const cleanTitle = normalizeVietnameseProsody(titleRest).replace(/[.:]$/, "").replace(/^./, c => c.toLowerCase());
    const finalChunks = [
      `Xin chào các bạn, chào mừng bạn đến với Podcast ôn tập ${chShort}. ${titleNum ? `Hôm nay chúng ta sẽ cùng tìm hiểu chủ đề số ${titleNum}, ` : "Hôm nay chúng ta sẽ cùng tìm hiểu "}${cleanTitle}. Mình sẽ đi qua những ý chính và các điểm dễ nhầm lẫn, bạn cứ thong thả lắng nghe nhé.`
    ];

    const h4Transitions = [
      "Trước hết, chúng ta cùng tìm hiểu về",
      "Tiếp theo, mình sẽ cùng bạn phân tích",
      "Bây giờ, chúng ta chuyển sang một nội dung rất quan trọng, đó là",
      "Điểm trọng tâm tiếp theo mà bạn cần nắm vững là",
      "Và bây giờ, chúng ta hãy cùng xem",
    ];
    let h4Count = 0;

    const ownText = (el) => {
      const c = el.cloneNode(true);
      c.querySelectorAll("ul, ol").forEach(n => n.remove());
      return (c.textContent || "").replace(/\\s+/g, " ").trim();
    };
    const ORD = ["", "Thứ nhất", "Thứ hai", "Thứ ba", "Thứ tư", "Thứ năm", "Thứ sáu", "Thứ bảy", "Thứ tám", "Thứ chín"];

    tmp.querySelectorAll("h4, h5, p, li, .callout").forEach(el => {
      if (el.closest(".callout") && el !== el.closest(".callout")) return;
      const tag = el.tagName.toLowerCase();
      if (tag === "p" && el.closest("li")) return;
      let rawTxt = tag === "li" ? ownText(el) : (el.textContent || "").replace(/\\s+/g, " ").trim();
      if (!rawTxt) return;

      if (tag === "h4") {
        const tClean = normalizeVietnameseProsody(rawTxt).replace(/[.:]$/, "");
        const lead = h4Transitions[h4Count % h4Transitions.length];
        h4Count++;
        finalChunks.push(`${lead} ${tClean.replace(/^./, c => c.toLowerCase())}.`);
        return;
      }
      if (tag === "h5") {
        const tClean = normalizeVietnameseProsody(rawTxt).replace(/[.:]$/, "");
        finalChunks.push(`Cụ thể hơn, chúng ta nói về ${tClean.replace(/^./, c => c.toLowerCase())}.`);
        return;
      }
      if (tag === "li" && el.parentElement && el.parentElement.tagName === "OL") {
        const idx = Array.prototype.indexOf.call(el.parentElement.children, el) + 1;
        if (idx >= 1 && idx <= 9) rawTxt = `${ORD[idx]}, ${rawTxt}`;
      }
      if (el.classList.contains("callout")) {
        let cTxt = normalizeVietnameseProsody(rawTxt);
        if (/^(lưu ý|chú ý|cần phân biệt|điểm dễ nhầm)/i.test(cTxt)) {
          cTxt = "Một lưu ý rất dễ nhầm lẫn khi làm bài thi là: " + cTxt.replace(/^(lưu ý|chú ý|cần phân biệt|điểm dễ nhầm)\\s*[:,-]?\\s*/i, "").replace(/^./, c => c.toLowerCase());
        } else if (/^từ khóa/i.test(cTxt)) {
          cTxt = "Các từ khóa cốt lõi bạn cần ghi nhớ gồm: " + cTxt.replace(/^từ khóa[^:]*:\\s*/i, "").replace(/^./, c => c.toLowerCase());
        }
        const sents = cTxt.split(/(?<=[.!?])\\s+/).filter(Boolean);
        finalChunks.push(...mergeIntoBreathGroups(sents));
        return;
      }

      const norm = normalizeVietnameseProsody(rawTxt);
      const sents = norm.split(/(?<=[.!?])\\s+/).filter(Boolean);
      finalChunks.push(...mergeIntoBreathGroups(sents));
    });

    finalChunks.push("Vậy là chúng ta đã đi qua toàn bộ nội dung cốt lõi của tập Podcast này. Chúc bạn ghi nhớ thật sâu và đạt kết quả cao trong bài thi sắp tới nhé.");

    const SOFT_START = /^(Là|Gồm|Bao gồm|Có|Do|Được|Khi|Nếu|Để|Cách|Sự|Tổng|Toàn bộ|Quá trình|Mối|Mặt|Chính|Tức|Nhằm|Nhưng|Và|Còn|Vì|Nên|Tuy)\\b/;
    const merged = [];
    const LIM = 190;
    for (let i = 0; i < finalChunks.length; i++) {
      let cur = finalChunks[i];
      while (i + 1 < finalChunks.length) {
        const nxt = finalChunks[i + 1];
        const endsColon = /:$/.test(cur);
        const tooShort = cur.length < 48 && !/^(Xin chào|Vậy là)/.test(cur);
        if (!(endsColon || tooShort)) break;
        let tail = nxt;
        if (endsColon && SOFT_START.test(tail)) tail = tail.replace(/^./, c => c.toLowerCase());
        const joined = endsColon ? `${cur} ${tail}` : `${cur.replace(/[.;]$/, ",")} ${tail.replace(/^./, c => /^(Là|Gồm|Có|Do|Được|Khi|Nếu|Để|Cách|Sự)$/.test(tail.split(" ")[0]) ? c.toLowerCase() : c)}`;
        if (joined.length > LIM) break;
        cur = joined;
        i++;
      }
      cur = cur.replace(/:$/, ".").replace(/^./, c => c.toUpperCase());
      merged.push(cur);
    }
    return merged;
  }

  function buildPodcastEpisodes() {
    const sub = curSub();
    podEpisodes = [];
    sub.chapters.forEach(cObj => {
      (sub.theory[String(cObj.id)] || []).forEach(sec => {
        podEpisodes.push({
          id: sec.id,
          ch: cObj.id,
          chShort: cObj.short,
          title: sec.title,
          lines: htmlToSpokenLines(cObj.id, cObj.short, sec.title, sec.html),
        });
      });
    });

    const pPills = document.getElementById("podFilterPills");
    let h = `<button class="pill active" data-pch="all">Tất cả (${podEpisodes.length} tập)</button>`;
    sub.chapters.forEach(cObj => {
      const cnt = (sub.theory[String(cObj.id)] || []).length;
      if (cnt > 0) h += `<button class="pill" data-pch="${cObj.id}">${cObj.short}</button>`;
    });
    pPills.innerHTML = h;
    podChFilter = "all";
  }

  const POD_PREF_KEY = "triet_pod_voice_v1";
  const POD_STYLES = {
    natural: { label: "Tự nhiên", pitch: 1.02, rate: 1.00, onRate: 1.00, onShift: false },
    warm:    { label: "Trầm ấm", pitch: 0.80, rate: 0.95, onRate: 0.89, onShift: true },
    bright:  { label: "Trong trẻo", pitch: 1.25, rate: 1.04, onRate: 1.09, onShift: true },
    news:    { label: "Phát thanh viên", pitch: 0.96, rate: 1.08, onRate: 1.08, onShift: false },
    story:   { label: "Kể chuyện chậm rãi", pitch: 0.92, rate: 0.86, onRate: 0.86, onShift: false },
  };
  let podStyleKey = "natural";
  let podPrefVoice = "";
  try {
    const pref = JSON.parse(localStorage.getItem(POD_PREF_KEY) || "{}");
    if (pref.voice) { podPrefVoice = pref.voice; podSelectedVoiceURI = pref.voice; }
    if (pref.style && POD_STYLES[pref.style]) podStyleKey = pref.style;
  } catch (e) {}

  function savePodVoicePref() {
    try { localStorage.setItem(POD_PREF_KEY, JSON.stringify({ voice: podSelectedVoiceURI, style: podStyleKey })); } catch (e) {}
  }
  function isPodOnline() {
    return String(podSelectedVoiceURI || "").startsWith("__online_vi");
  }
  function curPodStyle() {
    return POD_STYLES[podStyleKey] || POD_STYLES.natural;
  }
  function applyUttStyle(utt) {
    const st = curPodStyle();
    utt.rate = Math.min(2, Math.max(0.5, podRate * st.rate));
    utt.pitch = st.pitch;
  }
  function applyOnlineStyle(a) {
    const st = curPodStyle();
    try {
      a.preservesPitch = !st.onShift;
      a.mozPreservesPitch = !st.onShift;
      a.webkitPreservesPitch = !st.onShift;
    } catch (e) {}
    a.playbackRate = Math.min(2.5, Math.max(0.5, podRate * st.onRate));
  }

  function friendlyVoiceName(v) {
    const n = v.name || "";
    let base;
    if (/hoaimy/i.test(n)) base = "Hoài My · Nữ miền Bắc";
    else if (/namminh/i.test(n)) base = "Nam Minh · Nam miền Bắc";
    else if (/\\blinh\\b/i.test(n)) base = "Linh · Nữ (Apple)";
    else if (/microsoft\\s+an\\b/i.test(n)) base = "An · Nam (Microsoft)";
    else if (/google/i.test(n)) base = "Google · Nữ";
    else base = n.replace(/\\s*\\(.*?\\)\\s*/g, " ").trim() || "Giọng Tiếng Việt";
    const tags = [];
    if (/natural|neural/i.test(n)) tags.push("Tự nhiên");
    else if (/enhanced|premium|nâng cao/i.test(n)) tags.push("Nâng cao");
    tags.push(v.localService === false ? "cần mạng" : "offline");
    return `${base} (${tags.join(", ")})`;
  }
  function escAttr(str) {
    return String(str).replace(/&/g, "&amp;").replace(/"/g, "&quot;").replace(/</g, "&lt;");
  }

  function loadPodcastVoices() {
    const sel = document.getElementById("podVoiceSelect");
    const all = synth ? (synth.getVoices() || []) : [];
    const vi = all.filter(v => /^vi([-_]|$)|viet/i.test(v.lang) || /viet|tiếng việt|hoaimy|namminh|\\blinh\\b/i.test(v.name));
    vi.sort((a, b) => {
      const rank = (v) => {
        if (/hoaimy|namminh/i.test(v.name) && /natural|online/i.test(v.name)) return 0;
        if (/natural|neural|enhanced|premium/i.test(v.name)) return 1;
        if (/google|hoaimy|namminh|linh/i.test(v.name)) return 2;
        return 3;
      };
      return rank(a) - rank(b);
    });
    const seen = new Set();
    podVoices = vi.filter(v => { if (seen.has(v.voiceURI)) return false; seen.add(v.voiceURI); return true; });

    let html = "";
    if (podVoices.length) {
      html += `<optgroup label="Giọng trên thiết bị (${podVoices.length})">` +
        podVoices.map(v => `<option value="${escAttr(v.voiceURI)}">${escAttr(friendlyVoiceName(v))}</option>`).join("") +
        `</optgroup>`;
    }
    html += `<optgroup label="Giọng trực tuyến">` +
      `<option value="__online_vi__">Google Tiếng Việt · Nữ (Online)</option>` +
      `</optgroup>`;
    sel.innerHTML = html;

    if (podPrefVoice && (podPrefVoice.startsWith("__online_vi") || podVoices.some(v => v.voiceURI === podPrefVoice))) {
      podSelectedVoiceURI = podPrefVoice;
    }
    if (podSelectedVoiceURI && (isPodOnline() || podVoices.some(v => v.voiceURI === podSelectedVoiceURI))) {
      if (isPodOnline()) podSelectedVoiceURI = "__online_vi__";
      sel.value = podSelectedVoiceURI;
    } else if (podVoices.length > 0) {
      podSelectedVoiceURI = podVoices[0].voiceURI;
      sel.value = podSelectedVoiceURI;
    } else {
      podSelectedVoiceURI = "__online_vi__";
      sel.value = "__online_vi__";
    }
    const styleSel = document.getElementById("podStyleSelect");
    if (styleSel) styleSel.value = podStyleKey;
  }

  let podPreviewAudio = null;
  function playPodPreview() {
    const st = curPodStyle();
    const voiceLbl = (document.getElementById("podVoiceSelect").selectedOptions[0] || {}).textContent || "Tiếng Việt";
    const sample = `Xin chào, đây là giọng ${voiceLbl.replace(/\\(.*?\\)/g, "").replace(/·/g, ",").trim()}, chất giọng ${st.label.toLowerCase()}. Chúc bạn ôn tập ${curSub().shortName} thật hiệu quả.`;
    if (podState === "playing") togglePodPlayPause();
    if (synth) synth.cancel();
    if (podPreviewAudio) { try { podPreviewAudio.pause(); } catch (e) {} }

    if (isPodOnline() || !synth) {
      podPreviewAudio = new Audio();
      podPreviewAudio.referrerPolicy = "no-referrer";
      podPreviewAudio.src = buildOnlineTtsUrl(sample);
      applyOnlineStyle(podPreviewAudio);
      podPreviewAudio.volume = podVolume;
      podPreviewAudio.play().catch(() => showToast("Cần kết nối mạng để nghe thử giọng Online", "alert-circle"));
      return;
    }
    const utt = new SpeechSynthesisUtterance(sample);
    utt.lang = "vi-VN";
    applyUttStyle(utt);
    utt.volume = podVolume;
    const v = podVoices.find(x => x.voiceURI === podSelectedVoiceURI);
    if (v) utt.voice = v;
    synth.speak(utt);
  }

  function updatePodUI() {
    const ep = podFiltered[podEpIdx];
    const ppBtn = document.getElementById("btnPodPlayPause");
    const miniBar = document.getElementById("podMiniBar");
    const miniPP = document.getElementById("btnPodMiniPP");
    const inPodTab = document.getElementById("mod-podcast").classList.contains("active");

    ppBtn.innerHTML = podState === "playing"
      ? `${icon("pause", 15)}<span>Tạm dừng</span>`
      : `${icon("play", 15)}<span>${podState === "paused" ? "Tiếp tục" : "Nghe ngay"}</span>`;

    miniPP.innerHTML = podState === "playing" ? icon("pause", 14) : icon("play", 14);

    if (ep) {
      document.getElementById("podEpBadge").textContent = ep.chShort || `Chương ${ep.ch}`;
      const titleEl = document.getElementById("podCurTitle");
      titleEl.textContent = ep.title;
      const total = podLines.length || 1;
      const cur = Math.min(total, podLineIdx + (podState === "stopped" ? 0 : 1));
      document.getElementById("podProgLbl").textContent = `${cur} / ${total} đoạn`;
      const seekEl = document.getElementById("podSeek");
      seekEl.max = Math.max(0, total - 1);
      if (!podIsSeeking) {
        seekEl.value = podLineIdx;
        document.getElementById("podSeekCur").textContent = `Đoạn ${Math.min(total, podLineIdx + 1)}`;
      }
      document.getElementById("podSeekMax").textContent = `${total} đoạn`;
      document.getElementById("podStatusLbl").textContent = podState === "playing"
        ? `Đang đọc tự nhiên (${podRate}x) • Đệm âm thanh trước giúp chuyển câu không ngắt quãng`
        : (podState === "paused" ? "Đã tạm dừng Podcast • Nhấn Tiếp tục để nghe nối tiếp" : "Kịch bản dẫn chuyện tự nhiên • Chuyển đoạn mượt không ngắt quãng");

      document.getElementById("podMiniTitle").textContent = ep.title;
      document.getElementById("podMiniSub").textContent = `${cur}/${total} đoạn • ${podState === "playing" ? "Đang phát" : "Tạm dừng"}`;
    }

    const showMini = podState !== "stopped" && !inPodTab;
    miniBar.classList.toggle("show", showMini);
    document.body.classList.toggle("has-mini-pod", showMini);
    const mEq = document.getElementById("podMiniEq");
    if (mEq) mEq.classList.toggle("playing", podState === "playing");
    document.querySelectorAll("#podEpList .pod-eq").forEach(eq => eq.classList.toggle("playing", podState === "playing"));
  }
  window.__updatePodMini = updatePodUI;

  function renderPodEpisodes() {
    podFiltered = podChFilter === "all"
      ? podEpisodes
      : podEpisodes.filter(e => String(e.ch) === podChFilter);

    const listEl = document.getElementById("podEpList");
    listEl.innerHTML = podFiltered.map((ep, i) => {
      const isAct = i === podEpIdx;
      const eqCls = isAct && podState === "playing" ? "pod-eq playing" : "pod-eq";
      return `
        <button class="pod-ep-btn ${isAct ? "active" : ""}" onclick="window.__podSelectEp(${i})">
          <span class="pod-ep-num">${i + 1}</span>
          <div style="flex:1;min-width:0;">
            <div class="pod-ep-title">${ep.title}</div>
            <div class="pod-ep-sub">${ep.chShort || ("Chương " + ep.ch)} • ${ep.lines.length} nhịp dẫn chuyện</div>
          </div>
          ${isAct ? `<span class="${eqCls}" aria-hidden="true"><i></i><i></i><i></i><i></i></span>` : ""}
        </button>
      `;
    }).join("");
    renderMath(listEl);
  }

  function renderPodTranscript() {
    const ep = podFiltered[podEpIdx];
    const box = document.getElementById("podTranscript");
    if (!ep) {
      box.innerHTML = '<div class="muted">Không có tập Podcast nào.</div>';
      return;
    }
    podLines = ep.lines;
    box.innerHTML = podLines.map((ln, idx) => `
      <div class="pod-line ${idx === podLineIdx && podState !== "stopped" ? "active" : ""}" data-pidx="${idx}" onclick="window.__podJumpLine(${idx})">
        ${ln}
      </div>
    `).join("");
    updatePodUI();
  }

  function highlightPodLine() {
    const box = document.getElementById("podTranscript");
    box.querySelectorAll(".pod-line").forEach((el, i) => {
      const isCur = i === podLineIdx && podState !== "stopped";
      el.classList.toggle("active", isCur);
      if (isCur) el.scrollIntoView({ behavior: "smooth", block: "nearest" });
    });
    updatePodUI();
  }

  function clearPodPreload() {
    podPreloadMap.forEach(a => {
      try { a.pause(); a.removeAttribute("src"); } catch (e) {}
    });
    podPreloadMap.clear();
  }

  function buildOnlineTtsUrl(text) {
    return `https://translate.google.com/translate_tts?ie=UTF-8&tl=vi&client=tw-ob&q=${encodeURIComponent(text)}`;
  }

  function preloadOnlineLines(fromIdx) {
    [fromIdx + 1, fromIdx + 2, fromIdx + 3].forEach(idx => {
      if (idx >= 0 && idx < podLines.length && !podPreloadMap.has(idx)) {
        const a = new Audio();
        a.preload = "auto";
        a.referrerPolicy = "no-referrer";
        a.src = buildOnlineTtsUrl(podLines[idx]);
        a.addEventListener("error", () => { a.__failed = true; });
        applyOnlineStyle(a);
        a.load();
        podPreloadMap.set(idx, a);
      }
    });
    podPreloadMap.forEach((_, k) => {
      if (k < fromIdx || k > fromIdx + 4) podPreloadMap.delete(k);
    });
  }

  let podNetWaitTimer = null;
  let podWatchdog = null;
  function setPodNetStatus(msg) {
    const el = document.getElementById("podStatusLbl");
    if (el && msg) el.textContent = msg;
  }
  function clearPodNetTimers() {
    clearTimeout(podNetWaitTimer);
    clearTimeout(podWatchdog);
    podNetWaitTimer = null;
    podWatchdog = null;
  }

  function playOnlineLineResilient(token, text, lineIdx, preAudio, attempt) {
    const alive = () => token === podRunToken && podState === "playing" && podLineIdx === lineIdx;
    if (!alive()) return;
    clearPodNetTimers();

    const retry = () => {
      if (!alive()) return;
      clearPodNetTimers();
      try { podAudio.onended = podAudio.onerror = podAudio.onwaiting = podAudio.onstalled = podAudio.onplaying = podAudio.ontimeupdate = null; podAudio.pause(); } catch (e) {}
      const next = attempt + 1;

      if (typeof navigator !== "undefined" && navigator.onLine === false) {
        setPodNetStatus("Mất kết nối mạng — Podcast tạm chờ và sẽ tự phát tiếp khi có mạng lại");
        const onBack = () => {
          window.removeEventListener("online", onBack);
          if (alive()) playOnlineLineResilient(token, text, lineIdx, null, 0);
        };
        window.addEventListener("online", onBack);
        podNetWaitTimer = setTimeout(() => { window.removeEventListener("online", onBack); if (alive()) playOnlineLineResilient(token, text, lineIdx, null, 0); }, 5000);
        return;
      }

      if (next <= 4) {
        const wait = Math.min(4000, 800 * Math.pow(2, attempt));
        setPodNetStatus(`Mạng chập chờn — đang thử lại đoạn này (lần ${next}/4)…`);
        podNetWaitTimer = setTimeout(() => { if (alive()) playOnlineLineResilient(token, text, lineIdx, null, next); }, wait);
        return;
      }

      if (synth && podVoices.length > 0) {
        setPodNetStatus("Mạng yếu — đọc tạm đoạn này bằng giọng trên thiết bị");
        const utt = new SpeechSynthesisUtterance(text);
        utt.lang = "vi-VN";
        applyUttStyle(utt);
        utt.volume = podVolume;
        utt.voice = podVoices[0];
        const done = () => { if (alive()) { podLineIdx++; speakNextLine(token); } };
        utt.onend = done;
        utt.onerror = done;
        synth.speak(utt);
        return;
      }

      setPodNetStatus("Mạng quá yếu — Podcast vẫn giữ nguyên vị trí và tự thử lại…");
      podNetWaitTimer = setTimeout(() => { if (alive()) playOnlineLineResilient(token, text, lineIdx, null, 2); }, 4000);
    };

    let a = preAudio;
    if (!a || a.__failed || a.error) {
      a = new Audio();
      a.referrerPolicy = "no-referrer";
      a.src = buildOnlineTtsUrl(text);
    }
    podAudio = a;
    preloadOnlineLines(lineIdx);

    a.onended = () => {
      if (!alive()) return;
      clearPodNetTimers();
      podLineIdx++;
      speakNextLine(token);
    };
    a.onerror = () => retry();
    a.onplaying = () => {
      clearTimeout(podWatchdog);
      if (alive()) updatePodUI();
    };
    const armWatchdog = () => {
      clearTimeout(podWatchdog);
      podWatchdog = setTimeout(() => retry(), 7000);
    };
    a.onwaiting = armWatchdog;
    a.onstalled = armWatchdog;
    a.ontimeupdate = () => { clearTimeout(podWatchdog); };
    clearTimeout(podWatchdog);
    podWatchdog = setTimeout(() => retry(), 10000);

    applyOnlineStyle(a);
    a.volume = podVolume;
    const pr = a.play();
    if (pr && pr.catch) pr.catch((err) => {
      if (err && err.name === "NotAllowedError") {
        clearPodNetTimers();
        if (alive()) { podState = "paused"; updatePodUI(); showToast("Nhấn Tiếp tục để phát lại", "alert-circle"); }
        return;
      }
      retry();
    });
  }

  function stopPodcast() {
    podRunToken++;
    clearPodNetTimers();
    if (synth) synth.cancel();
    podAudio.pause();
    podAudio.removeAttribute("src");
    clearPodPreload();
    podState = "stopped";
    podLineIdx = 0;
    highlightPodLine();
  }

  function speakNextLine(token) {
    if (token !== podRunToken || podState !== "playing") return;
    if (podLineIdx >= podLines.length) {
      clearPodPreload();
      const autoNext = document.getElementById("chkPodAutoNext").checked;
      if (autoNext && podEpIdx < podFiltered.length - 1) {
        podEpIdx++;
        podLineIdx = 0;
        renderPodEpisodes();
        renderPodTranscript();
        speakNextLine(token);
      } else {
        stopPodcast();
        showToast("Đã phát xong tập Podcast!", "headphones");
      }
      return;
    }

    highlightPodLine();
    const text = podLines[podLineIdx];

    if (isPodOnline() || !synth) {
      if (synth) synth.cancel();
      const preloaded = podPreloadMap.get(podLineIdx);
      podPreloadMap.delete(podLineIdx);
      podAudio.pause();
      playOnlineLineResilient(token, text, podLineIdx, preloaded && !preloaded.__failed ? preloaded : null, 0);
      return;
    }

    const utt = new SpeechSynthesisUtterance(text);
    utt.lang = "vi-VN";
    applyUttStyle(utt);
    utt.volume = podVolume;
    const chosenVoice = podVoices.find(v => v.voiceURI === podSelectedVoiceURI);
    if (chosenVoice) utt.voice = chosenVoice;

    utt.onend = () => {
      if (token !== podRunToken || podState !== "playing") return;
      podLineIdx++;
      speakNextLine(token);
    };
    utt.onerror = () => {
      if (token !== podRunToken || podState !== "playing") return;
      podLineIdx++;
      speakNextLine(token);
    };
    synth.speak(utt);
  }

  function startPodcastFrom(lineIndex = podLineIdx) {
    if (!podFiltered.length) return;
    podRunToken++;
    clearPodNetTimers();
    if (synth) synth.cancel();
    podAudio.pause();
    podLineIdx = Math.max(0, Math.min(lineIndex, podLines.length - 1));
    podState = "playing";
    const tok = podRunToken;
    setTimeout(() => speakNextLine(tok), 30);
  }

  window.__podSelectEp = (idx) => {
    clearPodPreload();
    podEpIdx = idx;
    podLineIdx = 0;
    renderPodEpisodes();
    renderPodTranscript();
    startPodcastFrom(0);
  };
  window.__podJumpLine = (idx) => {
    startPodcastFrom(idx);
  };

  function togglePodPlayPause() {
    if (podState === "playing") {
      if (isPodOnline() || !synth) podAudio.pause();
      else { podRunToken++; synth.cancel(); }
      podState = "paused";
      updatePodUI();
    } else if (podState === "paused") {
      if ((isPodOnline() || !synth) && podAudio.src && podAudio.currentTime > 0 && !podAudio.ended) {
        podState = "playing";
        applyOnlineStyle(podAudio);
        podAudio.volume = podVolume;
        podAudio.play().catch(() => startPodcastFrom(podLineIdx));
        updatePodUI();
      } else {
        startPodcastFrom(podLineIdx);
      }
    } else {
      startPodcastFrom(0);
    }
  }

  document.getElementById("btnPodPlayPause").addEventListener("click", togglePodPlayPause);
  document.getElementById("btnPodMiniPP").addEventListener("click", togglePodPlayPause);
  document.getElementById("btnPodStop").addEventListener("click", stopPodcast);
  document.getElementById("btnPodMiniStop").addEventListener("click", stopPodcast);
  document.getElementById("btnPodPrev").addEventListener("click", () => {
    if (podEpIdx > 0) window.__podSelectEp(podEpIdx - 1);
  });
  document.getElementById("btnPodNext").addEventListener("click", () => {
    if (podEpIdx < podFiltered.length - 1) window.__podSelectEp(podEpIdx + 1);
  });
  document.getElementById("btnPodMiniNext").addEventListener("click", () => {
    if (podEpIdx < podFiltered.length - 1) window.__podSelectEp(podEpIdx + 1);
  });
  document.getElementById("podMiniInfo").addEventListener("click", () => switchTab("podcast"));

  document.getElementById("podFilterPills").addEventListener("click", (e) => {
    const p = e.target.closest(".pill");
    if (!p) return;
    podChFilter = p.dataset.pch;
    document.querySelectorAll("#podFilterPills .pill").forEach(x => x.classList.toggle("active", x === p));
    stopPodcast();
    podEpIdx = 0;
    renderPodEpisodes();
    renderPodTranscript();
  });

  document.getElementById("podSpeedPills").addEventListener("click", (e) => {
    const p = e.target.closest(".pill");
    if (!p) return;
    podRate = Number(p.dataset.rate) || 1.0;
    document.querySelectorAll("#podSpeedPills .pill").forEach(x => x.classList.toggle("active", x === p));
    if (podState === "playing") {
      if (isPodOnline() || !synth) { applyOnlineStyle(podAudio); updatePodUI(); }
      else startPodcastFrom(podLineIdx);
    } else updatePodUI();
  });

  document.getElementById("podVoiceSelect").addEventListener("change", (e) => {
    if (podState === "playing" && synth) synth.cancel();
    podAudio.pause();
    podSelectedVoiceURI = e.target.value;
    podPrefVoice = podSelectedVoiceURI;
    savePodVoicePref();
    clearPodPreload();
    if (podState === "playing") startPodcastFrom(podLineIdx);
    else showToast("Đã đổi giọng: " + (e.target.selectedOptions[0] || {}).textContent, "headphones");
  });

  document.getElementById("podStyleSelect").addEventListener("change", (e) => {
    podStyleKey = POD_STYLES[e.target.value] ? e.target.value : "natural";
    savePodVoicePref();
    clearPodPreload();
    if (podState === "playing") {
      if (isPodOnline() || !synth) { applyOnlineStyle(podAudio); updatePodUI(); }
      else startPodcastFrom(podLineIdx);
    } else {
      showToast("Chất giọng: " + curPodStyle().label, "headphones");
    }
  });

  document.getElementById("btnPodPreview").addEventListener("click", playPodPreview);

  document.getElementById("podSleepSelect").addEventListener("change", (e) => {
    clearTimeout(podSleepTimer);
    const mins = Number(e.target.value);
    if (mins > 0) {
      podSleepTimer = setTimeout(() => {
        stopPodcast();
        document.getElementById("podSleepSelect").value = "0";
        showToast("Đã hết giờ hẹn — Podcast đã tự dừng", "clock");
      }, mins * 60 * 1000);
      showToast(`Podcast sẽ tự dừng sau ${mins} phút`, "clock");
    }
  });

  const podSeekEl = document.getElementById("podSeek");
  podSeekEl.addEventListener("input", () => {
    podIsSeeking = true;
    const idx = Number(podSeekEl.value) || 0;
    document.getElementById("podSeekCur").textContent = `Đoạn ${idx + 1}`;
  });
  podSeekEl.addEventListener("change", () => {
    podIsSeeking = false;
    const idx = Number(podSeekEl.value) || 0;
    if (podState === "playing") startPodcastFrom(idx);
    else { podLineIdx = idx; highlightPodLine(); }
  });

  document.getElementById("podVolume").addEventListener("input", (e) => {
    podVolume = Number(e.target.value);
    if (isPodOnline() || !synth) podAudio.volume = podVolume;
    else if (podState === "playing") startPodcastFrom(podLineIdx);
  });

  function initPodcast() {
    buildPodcastEpisodes();
    renderPodEpisodes();
    renderPodTranscript();
    loadPodcastVoices();
    if (synth && typeof synth.onvoiceschanged !== "undefined") {
      synth.onvoiceschanged = loadPodcastVoices;
    }
  }

  // =========================================================================
  // SUBJECT SWITCHER & BOOTSTRAP
  // =========================================================================
  function syncSubjectUI() {
    const sub = curSub();
    const cfg = sub.examConfig;

    document.documentElement.setAttribute("data-subject", sub.id);
    document.title = `Ôn Thi K76 HNUE | ${sub.name}`;
    document.getElementById("brandTitle").textContent = sub.name;
    document.getElementById("brandIcon").textContent = "K76";
    const subTagEl = document.getElementById("brandSubTag");
    if (subTagEl) subTagEl.textContent = sub.id === "matran" ? "MA TRẬN" : "TRIẾT HỌC";
    document.getElementById("subQuickHint").textContent =
      sub.id === "matran" ? "Không máy tính • Hỗ trợ công thức toán LaTeX & Trả lời ngắn" : "Ôn tập toàn diện 3 Chương Triết học Mác – Lênin";

    document.querySelectorAll("[data-sub]").forEach(b => b.classList.toggle("active", b.dataset.sub === sub.id));

    const hasPodcast = sub.id === "triet";
    const navPod = document.getElementById("navPodcastBtn");
    const mobPod = document.getElementById("mobPodcastBtn");
    if (navPod) navPod.style.display = hasPodcast ? "inline-flex" : "none";
    if (mobPod) mobPod.style.display = hasPodcast ? "flex" : "none";
    if (!hasPodcast && document.getElementById("mod-podcast").classList.contains("active")) {
      switchTab("dash");
    }

    document.querySelector("#navPracticeBtn span").textContent = `Ngân hàng câu hỏi (${sub.bank.length})`;
    document.querySelector("#mobPracticeBtn span").textContent = `Ngân hàng câu hỏi (${sub.bank.length})`;
    document.querySelector("#navExamBtn span").textContent = `Thi thử ${cfg.durationMin} phút (${sub.exams.length} Đề)`;
    document.querySelector("#mobExamBtn span").textContent = `Thi thử ${cfg.durationMin} phút (${sub.exams.length} Đề)`;

    rebuildQuestionIndexes();
    renderTheoryChPills();
    renderPracticeFilters();

    document.getElementById("fcTotalCount").textContent = sub.flashcards.length;
    renderDashboard();
    renderTheory();
    renderFlashcardDeck();
    startPractice();
    renderExamLobby();
    if (hasPodcast) initPodcast();
    else {
      stopPodcast();
      podEpisodes = [];
    }
    requestAnimationFrame(updateNavGlider);
  }

  function switchSubject(subId) {
    if (!APP_DATA.subjects[subId] || subId === state.activeSubject) return;
    if (
      document.getElementById("examRoom").style.display !== "none" &&
      !examSubmitted &&
      Object.keys(userAns).length > 0
    ) {
      if (!confirm("Bài thi đang làm chưa nộp. Đổi môn học sẽ thoát bài thi hiện tại?")) return;
    }
    clearInterval(timerInt);
    document.getElementById("examRoom").style.display = "none";
    document.getElementById("examLobby").style.display = "block";
    stopPodcast();

    state.activeSubject = subId;
    saveState();

    theoryCh = curSub().chapters[0].id;
    activeOutlineId = "";
    searchQuery = "";
    document.getElementById("theorySearch").value = "";
    podEpIdx = 0;
    podLineIdx = 0;

    syncSubjectUI();
    showToast(`Đã chuyển sang môn ${curSub().shortName}`, subId === "matran" ? "grid" : "book-open");
  }

  document.getElementById("subjectSwitch").addEventListener("click", (e) => {
    const btn = e.target.closest("[data-sub]");
    if (btn) switchSubject(btn.dataset.sub);
  });

  // =========================================================================
  // COMMAND PALETTE QUICK SEARCH (Ctrl+K)
  // =========================================================================
  const cmdModal = document.getElementById("cmdModal");
  const cmdInput = document.getElementById("cmdInput");
  const cmdResultsEl = document.getElementById("cmdResults");
  let cmdMatches = [];
  let cmdCursor = 0;

  function openCmdModal() {
    cmdModal.classList.add("open");
    cmdInput.value = "";
    renderCmdResults("");
    setTimeout(() => cmdInput.focus(), 40);
  }
  function closeCmdModal() {
    cmdModal.classList.remove("open");
  }

  function renderCmdResults(rawQ) {
    const sub = curSub();
    const q = String(rawQ || "").trim().toLowerCase();
    const results = [];

    // 1. Theory sections
    sub.chapters.forEach(cObj => {
      (sub.theory[String(cObj.id)] || []).forEach(sec => {
        if (!q || sec.title.toLowerCase().includes(q) || sec.plain.includes(q)) {
          results.push({
            kind: "Lý thuyết",
            title: sec.title,
            sub: cObj.short,
            action: () => {
              switchTab("theory");
              document.querySelector('[data-tmode="summary"]').click();
              theoryCh = cObj.id;
              renderTheoryChPills();
              renderTheory();
              setTimeout(() => document.getElementById(sec.id)?.scrollIntoView({ behavior: "smooth", block: "start" }), 60);
            }
          });
        }
      });
    });

    // 2. Flashcards
    if (q.length >= 2) {
      let fcCnt = 0;
      for (const fc of sub.flashcards) {
        const txt = (fc.front + " " + fc.topic).replace(/<[^>]+>/g, " ").toLowerCase();
        if (txt.includes(q)) {
          results.push({
            kind: "Flashcard",
            title: fc.front,
            sub: fc.topic,
            action: () => {
              switchTab("theory");
              theoryCh = fc.ch;
              renderTheoryChPills();
              document.querySelector('[data-tmode="flashcard"]').click();
              fcFilter = "all";
              document.querySelectorAll("#fcStatusFilter .pill").forEach(x => x.classList.toggle("active", x.dataset.fstat === "all"));
              renderFlashcardDeck();
              const idx = fcDeck.findIndex(x => x.id === fc.id);
              if (idx >= 0) { fcIdx = idx; showFlashcard(); }
            }
          });
          fcCnt++;
          if (fcCnt >= 5) break;
        }
      }
      // 3. Bank questions
      let qCnt = 0;
      for (const bq of sub.bank) {
        if ((bq.q_plain || "").toLowerCase().includes(q)) {
          results.push({
            kind: "Câu hỏi",
            title: bq.q_plain.slice(0, 110) + (bq.q_plain.length > 110 ? "..." : ""),
            sub: `Chương ${bq.ch} • ${bq.type === "short" ? "Trả lời ngắn" : "Trắc nghiệm"}`,
            action: () => {
              switchTab("practice");
              document.getElementById("pracCh").value = String(bq.ch);
              document.getElementById("pracLvl").value = "all";
              document.getElementById("pracUnansweredOnly").checked = false;
              startPractice();
              const idx = pracItems.findIndex(x => x.id === bq.id);
              if (idx >= 0) {
                if (idx >= pracLimit) appendPracticeChunk(idx + 5);
                setTimeout(() => document.getElementById(`pq_${idx}`)?.scrollIntoView({ behavior: "smooth", block: "center" }), 70);
              }
            }
          });
          qCnt++;
          if (qCnt >= 5) break;
        }
      }
    }

    cmdMatches = results.slice(0, 14);
    cmdCursor = 0;
    document.getElementById("cmdHintCount").textContent = q
      ? `Tìm thấy ${cmdMatches.length} kết quả (${sub.shortName})`
      : `Gợi ý mục lý thuyết (${sub.shortName})`;

    if (!cmdMatches.length) {
      cmdResultsEl.innerHTML = '<div class="muted" style="padding:18px;text-align:center;">Không tìm thấy nội dung khớp từ khóa.</div>';
      return;
    }

    let lastKind = "";
    cmdResultsEl.innerHTML = cmdMatches.map((r, i) => {
      const grp = r.kind !== lastKind ? `<div class="cmd-group-lbl">${r.kind}</div>` : "";
      lastKind = r.kind;
      return `${grp}<button class="cmd-item ${i === 0 ? "active" : ""}" data-cmdidx="${i}">
        <div style="min-width:0;flex:1;">
          <div class="cmd-item-title">${r.title}</div>
          <div class="cmd-item-sub">${r.sub}</div>
        </div>
        <span class="kbd">Mở</span>
      </button>`;
    }).join("");
    renderMath(cmdResultsEl);
  }

  document.getElementById("btnQuickSearch").addEventListener("click", openCmdModal);
  cmdModal.addEventListener("click", (e) => { if (e.target === cmdModal) closeCmdModal(); });
  cmdInput.addEventListener("input", (e) => renderCmdResults(e.target.value));
  cmdResultsEl.addEventListener("click", (e) => {
    const it = e.target.closest(".cmd-item");
    if (!it) return;
    const idx = Number(it.dataset.cmdidx);
    if (cmdMatches[idx]) { closeCmdModal(); cmdMatches[idx].action(); }
  });
  document.addEventListener("keydown", (e) => {
    if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") {
      e.preventDefault();
      if (cmdModal.classList.contains("open")) closeCmdModal(); else openCmdModal();
      return;
    }
    if (!cmdModal.classList.contains("open")) return;
    if (e.key === "Escape") { closeCmdModal(); return; }
    if (e.key === "ArrowDown" && cmdMatches.length) {
      e.preventDefault();
      cmdCursor = (cmdCursor + 1) % cmdMatches.length;
      cmdResultsEl.querySelectorAll(".cmd-item").forEach((x, i) => x.classList.toggle("active", i === cmdCursor));
      cmdResultsEl.querySelector(".cmd-item.active")?.scrollIntoView({ block: "nearest" });
    } else if (e.key === "ArrowUp" && cmdMatches.length) {
      e.preventDefault();
      cmdCursor = (cmdCursor - 1 + cmdMatches.length) % cmdMatches.length;
      cmdResultsEl.querySelectorAll(".cmd-item").forEach((x, i) => x.classList.toggle("active", i === cmdCursor));
      cmdResultsEl.querySelector(".cmd-item.active")?.scrollIntoView({ block: "nearest" });
    } else if (e.key === "Enter" && cmdMatches[cmdCursor]) {
      e.preventDefault();
      closeCmdModal();
      cmdMatches[cmdCursor].action();
    }
  });

  // =========================================================================
  // MAPSTUDY LIVE EXAM COUNTDOWN & FLOATING STUDY TOOLS FAB
  // =========================================================================
  if (!state.examDateCustom || !state.examDates || !state.examDates.triet || !state.examDates.matran) {
    state.examDates = defaultExamDates();
  }

  function renderCountdownSection() {
    const grid = document.getElementById("dashCountdownGrid");
    if (!grid) return;
    const cards = [
      { id: "triet", title: "Triết học Mác – Lênin", eyebrow: "CUỐI KỲ I • 90 PHÚT", cls: "cd-azure" },
      { id: "matran", title: "Nhập môn Lý thuyết Ma trận", eyebrow: "CUỐI KỲ I • 60 PHÚT", cls: "cd-coral" },
    ];
    grid.innerHTML = cards.map(c => `
      <div class="cd-card ${c.cls}" id="cdCard_${c.id}">
        <span class="cd-wm">${icon(c.id === "matran" ? "grid" : "book-open", 86)}</span>
        <div class="cd-info">
          <div class="cd-eyebrow">${icon("calendar", 12)}<span>${c.eyebrow}</span></div>
          <h3 class="cd-title">${c.title}</h3>
          <button class="cd-edit-btn" onclick="window.__openCountdownEdit('${c.id}')">${icon("clock", 11)}<span id="cdDateLbl_${c.id}">Đặt ngày thi</span></button>
        </div>
        <div class="cd-tiles">
          <div class="cd-tile"><span class="cd-num" id="cdD_${c.id}">00</span><span class="cd-unit">Ngày</span></div>
          <div class="cd-tile"><span class="cd-num" id="cdH_${c.id}">00</span><span class="cd-unit">Giờ</span></div>
          <div class="cd-tile"><span class="cd-num" id="cdM_${c.id}">00</span><span class="cd-unit">Phút</span></div>
          <div class="cd-tile"><span class="cd-num" id="cdS_${c.id}">00</span><span class="cd-unit">Giây</span></div>
        </div>
      </div>
    `).join("");
    tickCountdowns();
  }

  function tickCountdowns() {
    const dates = state.examDates || defaultExamDates();
    ["triet", "matran"].forEach(id => {
      const targetMs = new Date(dates[id]).getTime();
      const diff = Number.isFinite(targetMs) ? Math.max(0, targetMs - Date.now()) : 0;
      const d = Math.floor(diff / 86400000);
      const h = Math.floor((diff % 86400000) / 3600000);
      const m = Math.floor((diff % 3600000) / 60000);
      const s = Math.floor((diff % 60000) / 1000);
      const elD = document.getElementById(`cdD_${id}`);
      if (!elD) return;
      elD.textContent = String(d).padStart(2, "0");
      document.getElementById(`cdH_${id}`).textContent = String(h).padStart(2, "0");
      document.getElementById(`cdM_${id}`).textContent = String(m).padStart(2, "0");
      document.getElementById(`cdS_${id}`).textContent = String(s).padStart(2, "0");
      const lbl = document.getElementById(`cdDateLbl_${id}`);
      if (lbl && Number.isFinite(targetMs)) {
        const dt = new Date(targetMs);
        const dd = String(dt.getDate()).padStart(2, "0");
        const mm = String(dt.getMonth() + 1).padStart(2, "0");
        lbl.textContent = `Ngày ${dd}/${mm}/${dt.getFullYear()}`;
      }
    });
  }

  const cdModal = document.getElementById("countdownModal");
  function openCountdownModal() {
    const dates = state.examDates || defaultExamDates();
    document.getElementById("cdInputTriet").value = (dates.triet || "").slice(0, 16);
    document.getElementById("cdInputMatran").value = (dates.matran || "").slice(0, 16);
    cdModal.classList.add("open");
  }
  window.__openCountdownEdit = () => openCountdownModal();
  document.getElementById("btnOpenCountdownModal").addEventListener("click", openCountdownModal);
  document.getElementById("btnCdCancel").addEventListener("click", () => cdModal.classList.remove("open"));
  cdModal.addEventListener("click", (e) => { if (e.target === cdModal) cdModal.classList.remove("open"); });
  document.getElementById("btnCdSave").addEventListener("click", () => {
    const tVal = document.getElementById("cdInputTriet").value;
    const mVal = document.getElementById("cdInputMatran").value;
    if (tVal) state.examDates.triet = tVal;
    if (mVal) state.examDates.matran = mVal;
    state.examDateCustom = true;
    saveState();
    tickCountdowns();
    cdModal.classList.remove("open");
    showToast("Đã cập nhật lịch thi đếm ngược!", "calendar");
  });
  document.getElementById("btnCdReset").addEventListener("click", () => {
    state.examDates = defaultExamDates();
    state.examDateCustom = false;
    saveState();
    document.getElementById("cdInputTriet").value = state.examDates.triet;
    document.getElementById("cdInputMatran").value = state.examDates.matran;
    tickCountdowns();
    showToast("Đã khôi phục ngày thi mặc định", "rotate-ccw");
  });

  const btnDashViewTheory = document.getElementById("btnDashViewTheory");
  if (btnDashViewTheory) {
    btnDashViewTheory.addEventListener("click", () => {
      switchTab("theory");
      document.querySelector('[data-tmode="summary"]').click();
    });
  }

  const fabWrap = document.getElementById("mapFabWrap");
  const fabBtn = document.getElementById("btnMapFab");
  const fabMenu = document.getElementById("mapFabMenu");
  if (fabBtn && fabMenu) {
    fabBtn.addEventListener("click", (e) => {
      e.stopPropagation();
      fabMenu.classList.toggle("open");
    });
    document.addEventListener("click", (e) => {
      if (fabWrap && !fabWrap.contains(e.target)) fabMenu.classList.remove("open");
    });
    document.getElementById("fabQuickSearch").addEventListener("click", () => {
      fabMenu.classList.remove("open");
      openCmdModal();
    });
    document.getElementById("fabCountdown").addEventListener("click", () => {
      fabMenu.classList.remove("open");
      openCountdownModal();
    });
    document.getElementById("fabDrillWrong").addEventListener("click", () => {
      fabMenu.classList.remove("open");
      if (!Object.keys(curProg().wrongBank).length) {
        showToast("Bạn chưa có câu sai nào cần ôn!", "check-circle");
        return;
      }
      document.getElementById("pracCh").value = "wrong";
      switchTab("practice");
      startPractice();
    });
    document.getElementById("fabRandomExam").addEventListener("click", () => {
      fabMenu.classList.remove("open");
      switchTab("exam");
      window.__startExam("random");
    });
    document.getElementById("fabToggleFocus").addEventListener("click", () => {
      fabMenu.classList.remove("open");
      switchTab("theory");
      document.querySelector('[data-tmode="summary"]').click();
      document.getElementById("btnFocusTheory")?.click();
    });
  }

  // =========================================================================
  // ONLINE CDN RESOURCES (Chart.js, QRCode, Confetti) & LAN SERVER IP HUB
  // =========================================================================
  const cdnState = { chartjs: false, qrcode: false, confetti: false };
  let chChartInst = null;
  let exChartInst = null;
  let serverOnlineMode = false;

  function loadScriptOnce(url, checkFn) {
    return new Promise((resolve) => {
      try {
        if (checkFn()) { resolve(true); return; }
        const exist = document.querySelector(`script[data-cdn-src="${url}"]`);
        if (exist) {
          exist.addEventListener("load", () => resolve(checkFn()), { once: true });
          exist.addEventListener("error", () => resolve(false), { once: true });
          return;
        }
        const sc = document.createElement("script");
        sc.src = url;
        sc.async = true;
        sc.setAttribute("data-cdn-src", url);
        sc.onload = () => resolve(checkFn());
        sc.onerror = () => resolve(false);
        document.head.appendChild(sc);
      } catch (e) {
        resolve(false);
      }
    });
  }

  function updateCdnStatusUI() {
    const badge = document.getElementById("chartCdnStatus");
    if (badge) {
      if (cdnState.chartjs) {
        badge.textContent = "Chart.js Online";
        badge.className = "badge teal";
      } else {
        badge.textContent = navigator.onLine ? "Đang nạp biểu đồ CDN..." : "Chế độ Offline";
        badge.className = "badge";
      }
    }
    const grid = document.getElementById("cdnStatusGrid");
    if (!grid) return;
    const fontsOk = document.fonts && document.fonts.size > 0;
    const rows = [
      ["Google Fonts (Be Vietnam Pro)", fontsOk ? "Đã kết nối" : (navigator.onLine ? "Khả dụng" : "Fallback hệ thống"), fontsOk || navigator.onLine],
      ["KaTeX 0.16.11 Math Engine", typeof renderMathInElement === "function" ? "Sẵn sàng (Inline + Fonts)" : "Lỗi", typeof renderMathInElement === "function"],
      ["Chart.js 4.4.7 Analytics", cdnState.chartjs ? "Đã nạp Online" : "Chưa nạp / Offline", cdnState.chartjs],
      ["QRious 4.0.2 (Quét IP)", cdnState.qrcode ? "Đã nạp Online" : "Chưa nạp / Offline", cdnState.qrcode],
      ["Canvas-Confetti 1.9.3", cdnState.confetti ? "Đã nạp Online" : "Dùng Canvas nội bộ", cdnState.confetti],
    ];
    grid.innerHTML = rows.map(([name, st, ok]) => `
      <div class="cdn-row">
        <span>${name}</span>
        <span class="badge ${ok ? "teal" : ""}">${st}</span>
      </div>
    `).join("");
  }

  function renderDashboardCharts() {
    const chCanvas = document.getElementById("chartChapter");
    const exCanvas = document.getElementById("chartExam");
    if (!chCanvas || !exCanvas || typeof window.Chart !== "function") {
      updateCdnStatusUI();
      return;
    }

    const sub = curSub();
    const prog = curProg();
    const isDark = document.documentElement.getAttribute("data-theme") === "dark";
    const textCol = isDark ? "#cbd5e1" : "#334155";
    const gridCol = isDark ? "rgba(148,163,184,0.14)" : "rgba(15,23,42,0.08)";
    const primCol = isDark ? "#38bdf8" : "#155e94";
    const accCol = isDark ? "#34d399" : "#0d9488";

    const labels = sub.chapters.map(c => c.short);
    const chData = sub.chapters.map(c => {
      const chQs = sub.bank.filter(q => q.ch === c.id);
      const ans = chQs.filter(q => prog.bankStats[q.id]);
      const ok = ans.filter(q => prog.bankStats[q.id].correct);
      if (ans.length) return Math.round((ok.length / ans.length) * 100);
      const secs = sub.theory[String(c.id)] || [];
      const readDone = secs.filter(s => prog.readSections[s.id]).length;
      return secs.length ? Math.round((readDone / secs.length) * 100) : 0;
    });

    if (chChartInst) { try { chChartInst.destroy(); } catch (e) {} }
    chChartInst = new window.Chart(chCanvas.getContext("2d"), {
      type: "bar",
      data: {
        labels,
        datasets: [{
          label: "Hoàn thành / Chính xác (%)",
          data: chData,
          backgroundColor: primCol,
          borderRadius: 6,
          maxBarThickness: 28,
        }]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: { legend: { display: false } },
        scales: {
          x: { ticks: { color: textCol, font: { size: 11 } }, grid: { display: false } },
          y: { min: 0, max: 100, ticks: { color: textCol, stepSize: 25 }, grid: { color: gridCol } }
        }
      }
    });

    const hist = (prog.examHistory || []).slice(-8);
    const exLabels = hist.length ? hist.map((_, i) => `Lần ${i + 1}`) : ["Chưa thi"];
    const exScores = hist.length ? hist.map(h => Number(h.score10 || 0)) : [0];

    if (exChartInst) { try { exChartInst.destroy(); } catch (e) {} }
    exChartInst = new window.Chart(exCanvas.getContext("2d"), {
      type: "line",
      data: {
        labels: exLabels,
        datasets: [{
          label: "Điểm (thang 10)",
          data: exScores,
          borderColor: accCol,
          backgroundColor: isDark ? "rgba(52,211,153,0.16)" : "rgba(13,148,136,0.14)",
          tension: 0.32,
          fill: true,
          pointRadius: 4,
          pointBackgroundColor: accCol,
        }]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: { legend: { display: false } },
        scales: {
          x: { ticks: { color: textCol, font: { size: 11 } }, grid: { display: false } },
          y: { min: 0, max: 10, ticks: { color: textCol, stepSize: 2 }, grid: { color: gridCol } }
        }
      }
    });
    updateCdnStatusUI();
  }

  async function loadOnlineCdnLibs() {
    const [okChart, okQr, okConf] = await Promise.all([
      loadScriptOnce("https://cdn.jsdelivr.net/npm/chart.js@4.4.7/dist/chart.umd.min.js", () => typeof window.Chart === "function"),
      loadScriptOnce("https://cdn.jsdelivr.net/npm/qrious@4.0.2/dist/qrious.min.js", () => typeof window.QRious === "function"),
      loadScriptOnce("https://cdn.jsdelivr.net/npm/canvas-confetti@1.9.3/dist/confetti.browser.min.js", () => typeof window.confetti === "function"),
    ]);
    cdnState.chartjs = okChart;
    cdnState.qrcode = okQr;
    cdnState.confetti = okConf;
    updateCdnStatusUI();
    if (okChart) renderDashboardCharts();
    if (okQr) updateShareUrlAndQr();
  }

  let serverPublicUrl = "";
  let currentUser = null;
  let serverAuthState = { authEnabled: false, hasAdmin: true, requireLogin: false, allowRegister: true };
  let authMode = "login";
  let sessionToken = localStorage.getItem("k76_sess_tok") || "";

  const escHtml = (s) => String(s || "").replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

  function authHeaders(extra = {}) {
    const h = Object.assign({}, extra);
    if (sessionToken) h["Authorization"] = `Bearer ${sessionToken}`;
    return h;
  }

  function updateShareUrlAndQr() {
    const ipEl = document.getElementById("netCustomIp");
    const portEl = document.getElementById("netCustomPort");
    const urlEl = document.getElementById("netShareUrl");
    const cmdEl = document.getElementById("netCliCmd");
    const canvas = document.getElementById("netQrCanvas");
    if (!ipEl || !portEl || !urlEl) return;
    let shareUrl = "";
    if (serverPublicUrl) {
      shareUrl = serverPublicUrl;
    } else if (window.location.protocol === "https:" || (window.location.protocol === "http:" && !/^(127\\.0\\.0\\.1|localhost)$/i.test(window.location.hostname))) {
      shareUrl = window.location.origin + "/";
    } else {
      const ip = (ipEl.value || "192.168.1.10").trim();
      const port = (portEl.value || "8080").trim();
      shareUrl = `http://${ip}:${port}/`;
      if (cmdEl) {
        cmdEl.textContent = `python3 workspace/server.py --ip 0.0.0.0 --port ${port} --build --update-online --public`;
      }
    }
    urlEl.value = shareUrl;
    if (canvas && typeof window.QRious === "function") {
      try {
        new window.QRious({
          element: canvas,
          value: shareUrl,
          size: 116,
          level: "M",
          foreground: "#155e94",
          background: "#ffffff",
        });
      } catch (e) {}
    } else if (canvas) {
      const ctx = canvas.getContext("2d");
      ctx.fillStyle = "#f1f5f9";
      ctx.fillRect(0, 0, canvas.width, canvas.height);
      ctx.fillStyle = "#155e94";
      ctx.font = "bold 11px sans-serif";
      ctx.textAlign = "center";
      ctx.fillText("QR (Cần mạng)", canvas.width / 2, canvas.height / 2 - 4);
      ctx.fillText(shareUrl.replace(/^https?:\\/\\//, "").slice(0, 20), canvas.width / 2, canvas.height / 2 + 12);
    }
  }

  function setAuthModeUI(mode) {
    authMode = mode;
    const isSetup = !serverAuthState.hasAdmin;
    const isReg = isSetup || mode === "register";
    const tabsEl = document.getElementById("authTabs");
    const titleEl = document.getElementById("authTitle");
    const subEl = document.getElementById("authSubtitle");
    const fnWrap = document.getElementById("authFullNameWrap");
    const c2Wrap = document.getElementById("authConfirmWrap");
    const submitTxt = document.getElementById("authSubmitTxt");
    const closeBtn = document.getElementById("btnAuthClose");
    const errBox = document.getElementById("authErrBox");
    if (errBox) errBox.style.display = "none";

    if (isSetup) {
      tabsEl.style.display = "none";
      titleEl.textContent = "Khởi tạo Tài khoản Admin đầu tiên";
      subEl.textContent = "Tài khoản này sẽ có toàn quyền quản lý Server & thành viên";
      fnWrap.style.display = "flex";
      c2Wrap.style.display = "flex";
      submitTxt.textContent = "Tạo tài khoản Admin & Bắt đầu";
      closeBtn.style.display = "none";
    } else {
      tabsEl.style.display = "grid";
      document.getElementById("tabAuthReg").style.display = serverAuthState.allowRegister ? "block" : "none";
      document.querySelectorAll(".auth-tab").forEach(t => t.classList.toggle("active", t.dataset.amode === mode));
      titleEl.textContent = isReg ? "Đăng ký Tài khoản Học viên" : "Đăng nhập Ôn Thi K76 HNUE";
      subEl.textContent = isReg
        ? "Đăng ký miễn phí để vào học & đồng bộ tiến độ riêng (mặc định vai trò Học viên)"
        : "Đăng nhập tài khoản để truy cập hệ thống ôn tập";
      fnWrap.style.display = isReg ? "flex" : "none";
      c2Wrap.style.display = isReg ? "flex" : "none";
      submitTxt.textContent = isReg ? "Đăng ký & Vào học" : "Đăng nhập";
      closeBtn.style.display = serverAuthState.requireLogin ? "none" : "inline-flex";
    }
  }

  function openAuthOverlay(preferredMode = "login") {
    const ov = document.getElementById("authOverlay");
    if (!ov) return;
    setAuthModeUI(preferredMode);
    ov.classList.add("open");
    if (serverAuthState.requireLogin && !currentUser) {
      document.body.classList.add("auth-locked");
    }
    setTimeout(() => document.getElementById("authUsername")?.focus(), 40);
  }

  function closeAuthOverlay() {
    document.getElementById("authOverlay")?.classList.remove("open");
    document.body.classList.remove("auth-locked");
  }

  function syncUserUI() {
    const navBtn = document.getElementById("btnNavUser");
    const navTxt = document.getElementById("navUserTxt");
    const subBar = document.getElementById("subUserBar");
    const btnAdm = document.getElementById("btnOpenAdmin");
    const btnLogin = document.getElementById("btnSubLogin");
    const btnLogout = document.getElementById("btnUserLogout");
    const logoutTxt = document.getElementById("subLogoutTxt");
    const actionsEl = document.getElementById("netServerActions");
    const btnHubAdm = document.getElementById("btnHubAdmin");
    const btnReb = document.getElementById("btnServerRebuild");

    if (!serverAuthState.authEnabled) {
      if (navBtn) navBtn.style.display = "none";
      if (subBar) subBar.style.display = "none";
      if (actionsEl) actionsEl.style.display = "none";
      return;
    }

    if (subBar) subBar.style.display = "inline-flex";
    if (currentUser) {
      const isAdm = currentUser.role === "admin";
      if (navBtn) {
        navBtn.style.display = "inline-flex";
        navBtn.classList.toggle("is-admin", isAdm);
        navBtn.innerHTML = `${icon(isAdm ? "shield" : "user", 15)}<span class="up-txt">${escHtml(currentUser.fullName)}</span>`;
      }
      if (btnAdm) btnAdm.style.display = isAdm ? "inline-flex" : "none";
      if (btnLogin) btnLogin.style.display = "none";
      if (btnLogout) btnLogout.style.display = "inline-flex";
      if (logoutTxt) logoutTxt.textContent = `Đăng xuất (${currentUser.username})`;
      if (actionsEl) actionsEl.style.display = "flex";
      if (btnHubAdm) btnHubAdm.style.display = isAdm ? "inline-flex" : "none";
      if (btnReb) btnReb.style.display = isAdm ? "inline-flex" : "none";
      closeAuthOverlay();
    } else {
      if (navBtn) {
        navBtn.style.display = "inline-flex";
        navBtn.classList.remove("is-admin");
        navBtn.innerHTML = `${icon("lock", 15)}<span class="up-txt">Đăng nhập</span>`;
      }
      if (btnAdm) btnAdm.style.display = "none";
      if (btnLogin) btnLogin.style.display = "inline-flex";
      if (btnLogout) btnLogout.style.display = "none";
      if (actionsEl) actionsEl.style.display = "none";
      if (btnHubAdm) btnHubAdm.style.display = "none";
      if (btnReb) btnReb.style.display = "none";
      if (serverAuthState.requireLogin) openAuthOverlay(!serverAuthState.hasAdmin ? "register" : "login");
      else closeAuthOverlay();
    }
    requestAnimationFrame(updateNavGlider);
  }

  async function detectServerInfo() {
    const badge = document.getElementById("netServerBadge");
    const barDot = document.getElementById("netBarDot");
    const barTxt = document.getElementById("netBarTxt");
    const cliWrap = document.getElementById("netCliWrap");
    if (!window.location.protocol.startsWith("http")) {
      if (badge) badge.textContent = "Chế độ Tệp tĩnh (file://)";
      if (cliWrap) cliWrap.style.display = "block";
      updateShareUrlAndQr();
      return;
    }
    try {
      const resp = await fetch("/api/server-info", { cache: "no-store", headers: authHeaders() });
      if (!resp.ok) throw new Error("not api");
      const info = await resp.json();
      if (info && info.status === "online") {
        serverOnlineMode = true;
        serverPublicUrl = info.publicUrl || "";
        serverAuthState = {
          authEnabled: !!info.authEnabled,
          hasAdmin: !!info.hasAdmin,
          requireLogin: !!info.requireLogin,
          allowRegister: !!info.allowRegister,
        };
        currentUser = info.user || null;
        if (barDot) barDot.classList.add("live");
        if (info.readOnly) {
          if (badge) { badge.textContent = "Công cộng • Chỉ đọc (0 quyền Admin)"; badge.className = "badge teal"; }
          if (barTxt) barTxt.textContent = info.publicUrl ? "Link Công cộng (Chỉ đọc)" : `Chia sẻ an toàn (${info.lanIp}:${info.port})`;
        } else if (currentUser && currentUser.role === "admin") {
          if (badge) { badge.textContent = `Admin: ${currentUser.fullName} (${info.lanIp}:${info.port})`; badge.className = "badge teal"; }
          if (barTxt) barTxt.textContent = `Server IP: ${info.lanIp}:${info.port}`;
          if (cliWrap) cliWrap.style.display = "block";
        } else if (currentUser) {
          if (badge) { badge.textContent = `Học viên: ${currentUser.fullName} (Không có quyền Admin)`; badge.className = "badge teal"; }
          if (barTxt) barTxt.textContent = info.publicUrl ? "Link Chia sẻ (Đã đăng nhập)" : `Học online (${info.lanIp}:${info.port})`;
        } else {
          if (badge) { badge.textContent = "Server Yêu cầu Đăng nhập"; badge.className = "badge"; }
          if (barTxt) barTxt.textContent = info.publicUrl ? "Link Chia sẻ Công cộng" : `Server IP (${info.lanIp}:${info.port})`;
        }
        document.getElementById("netCustomIp").value = info.lanIp || window.location.hostname || "127.0.0.1";
        document.getElementById("netCustomPort").value = String(info.port || 8080);
        syncUserUI();
        updateShareUrlAndQr();
        return;
      }
    } catch (e) {}
    if (badge) {
      badge.textContent = "Trang Tĩnh Công cộng (0 quyền Admin)";
      badge.className = "badge teal";
    }
    if (barDot) barDot.classList.add("live");
    if (barTxt) barTxt.textContent = "Link học tập & Tài nguyên mạng";
    document.getElementById("netIpInputsRow").style.display = "none";
    syncUserUI();
    updateShareUrlAndQr();
  }

  // Auth Overlay Interactions
  document.getElementById("authTabs").addEventListener("click", (e) => {
    const t = e.target.closest(".auth-tab");
    if (t && t.dataset.amode) setAuthModeUI(t.dataset.amode);
  });
  document.getElementById("btnAuthClose").addEventListener("click", closeAuthOverlay);
  document.getElementById("btnSubLogin").addEventListener("click", () => openAuthOverlay("login"));
  document.getElementById("btnNavUser").addEventListener("click", () => {
    if (!currentUser) openAuthOverlay("login");
    else if (currentUser.role === "admin") openAdminModal();
    else openNetHubModal();
  });
  document.getElementById("btnUserLogout").addEventListener("click", async () => {
    try { await fetch("/api/auth/logout", { method: "POST", headers: authHeaders() }); } catch (e) {}
    sessionToken = "";
    localStorage.removeItem("k76_sess_tok");
    currentUser = null;
    showToast("Đã đăng xuất khỏi tài khoản", "log-out");
    await detectServerInfo();
  });

  document.getElementById("authForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    const errBox = document.getElementById("authErrBox");
    const showAuthErr = (msg) => { errBox.textContent = msg; errBox.style.display = "block"; };
    errBox.style.display = "none";

    const username = document.getElementById("authUsername").value.trim();
    const password = document.getElementById("authPassword").value;
    const fullName = document.getElementById("authFullName").value.trim();
    const password2 = document.getElementById("authPassword2").value;

    const isSetup = !serverAuthState.hasAdmin;
    const isReg = isSetup || authMode === "register";
    if (isReg && password !== password2) {
      showAuthErr("Hai lần nhập mật khẩu chưa khớp!");
      return;
    }

    const endpoint = isSetup ? "/api/auth/setup-admin" : (isReg ? "/api/auth/register" : "/api/auth/login");
    try {
      const r = await fetch(endpoint, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ username, fullName, password }),
      });
      const res = await r.json();
      if (!r.ok || !res.ok) {
        showAuthErr(res.error || `Lỗi xác thực (${r.status})`);
        return;
      }
      if (res.token) {
        sessionToken = res.token;
        localStorage.setItem("k76_sess_tok", res.token);
      }
      currentUser = res.user;
      document.getElementById("authPassword").value = "";
      document.getElementById("authPassword2").value = "";
      showToast(
        isSetup ? `Đã khởi tạo Admin ${res.user.fullName}!` : `Xin chào, ${res.user.fullName}!`,
        res.user.role === "admin" ? "shield" : "check-circle"
      );
      await detectServerInfo();
      // Auto-load user's cloud progress if logged in via login
      if (!isSetup && !isReg) {
        try {
          const pr = await fetch("/api/user/progress", { cache: "no-store", headers: authHeaders() });
          const pd = await pr.json();
          if (pd.ok && pd.state && pd.state.subjects) {
            state = Object.assign(defaultState(), pd.state);
            saveState();
            applyTheme();
            applyTheoryFont();
            syncSubjectUI();
            renderCountdownSection();
          }
        } catch (err) {}
      }
    } catch (err) {
      showAuthErr("Không kết nối được tới máy chủ xác thực");
    }
  });

  // Admin Console Logic
  const adminModal = document.getElementById("adminModal");
  async function loadAdminOverview() {
    try {
      const r = await fetch("/api/admin/overview", { cache: "no-store", headers: authHeaders() });
      if (!r.ok) throw new Error(`HTTP ${r.status}`);
      const data = await r.json();
      if (!data.ok) throw new Error(data.error || "Forbidden");

      const users = data.users || [];
      const activeCnt = users.filter(u => u.isActive).length;
      const admCnt = users.filter(u => u.role === "admin").length;
      document.getElementById("adminServerUrlLbl").textContent =
        `LAN: http://${data.server.lanIp}:${data.server.port}/` + (data.server.publicUrl ? ` • Công cộng: ${data.server.publicUrl}` : "");

      document.getElementById("adminStatRow").innerHTML = `
        <div class="admin-stat-box"><div class="stat-label">Tổng tài khoản</div><div style="font-size:1.35rem;font-weight:800;">${users.length}</div></div>
        <div class="admin-stat-box"><div class="stat-label">Đang hoạt động</div><div style="font-size:1.35rem;font-weight:800;color:var(--success);">${activeCnt}</div></div>
        <div class="admin-stat-box"><div class="stat-label">Quản trị viên (Admin)</div><div style="font-size:1.35rem;font-weight:800;color:var(--primary);">${admCnt}</div></div>
      `;

      document.getElementById("chkAdminReqLogin").checked = !!data.settings.requireLogin;
      document.getElementById("chkAdminAllowReg").checked = !!data.settings.allowRegister;

      document.getElementById("adminUsersWrap").innerHTML = `<table class="admin-table"><thead><tr>
        <th>Tài khoản</th><th>Họ tên</th><th>Vai trò</th><th>Tiến độ đồng bộ</th><th>Đăng nhập cuối</th><th>Thao tác quản lý</th>
      </tr></thead><tbody>` + users.map(u => {
        const isSelf = currentUser && u.id === currentUser.id;
        const isAdm = u.role === "admin";
        return `<tr>
          <td><strong>${escHtml(u.username)}</strong>${u.isActive ? "" : ' <span class="badge" style="background:var(--danger-bg);color:var(--danger);">Đã khóa</span>'}</td>
          <td>${escHtml(u.fullName)}</td>
          <td><span class="badge ${isAdm ? "teal" : ""}">${isAdm ? "Admin" : "Học viên"}</span></td>
          <td>${escHtml(u.progressSummary)}</td>
          <td>${escHtml(u.lastLogin)}</td>
          <td><div class="admin-acts">
            ${isSelf ? '<span class="muted" style="font-size:0.76rem;">Đang dùng</span>' : `
              <button class="btn btn-sm" onclick="window.__adminAct(${u.id}, 'toggle_active')">${u.isActive ? "Khóa" : "Mở"}</button>
              <button class="btn btn-sm" onclick="window.__adminAct(${u.id}, 'set_role', '${isAdm ? "user" : "admin"}')">${isAdm ? "Về Học viên" : "Lên Admin"}</button>
              <button class="btn btn-sm" onclick="window.__adminResetPw(${u.id}, '${escHtml(u.username)}')">Đổi MK</button>
              <button class="btn btn-danger btn-sm" onclick="window.__adminDel(${u.id}, '${escHtml(u.username)}')">Xóa</button>
            `}
          </div></td>
        </tr>`;
      }).join("") + "</tbody></table>";
    } catch (e) {
      showToast("Không tải được dữ liệu Quản trị Admin", "alert-circle");
    }
  }

  function openAdminModal() {
    adminModal.classList.add("open");
    loadAdminOverview();
  }
  window.__adminAct = async (userId, action, value = "") => {
    try {
      const r = await fetch("/api/admin/user-action", {
        method: "POST",
        headers: authHeaders({ "Content-Type": "application/json" }),
        body: JSON.stringify({ userId, action, value }),
      });
      const res = await r.json();
      if (!r.ok || !res.ok) return showToast(res.error || "Thao tác thất bại", "alert-circle");
      showToast("Đã cập nhật tài khoản!", "check-circle");
      loadAdminOverview();
    } catch (e) { showToast("Lỗi kết nối Server", "alert-circle"); }
  };
  window.__adminResetPw = (uid, uname) => {
    const pw = prompt(`Nhập mật khẩu mới cho '${uname}' (tối thiểu 6 ký tự):`);
    if (pw && pw.length >= 6) window.__adminAct(uid, "reset_password", pw);
    else if (pw !== null) showToast("Mật khẩu phải từ 6 ký tự!", "alert-circle");
  };
  window.__adminDel = (uid, uname) => {
    if (confirm(`Xóa vĩnh viễn tài khoản '${uname}'?`)) window.__adminAct(uid, "delete");
  };

  ["btnOpenAdmin", "btnHubAdmin"].forEach(id => {
    const el = document.getElementById(id);
    if (el) el.addEventListener("click", () => { netModal.classList.remove("open"); openAdminModal(); });
  });
  document.getElementById("btnCloseAdmin").addEventListener("click", () => adminModal.classList.remove("open"));
  adminModal.addEventListener("click", (e) => { if (e.target === adminModal) adminModal.classList.remove("open"); });
  document.getElementById("btnAdminRefresh").addEventListener("click", loadAdminOverview);
  ["chkAdminReqLogin", "chkAdminAllowReg"].forEach(id => {
    document.getElementById(id).addEventListener("change", async () => {
      try {
        const r = await fetch("/api/admin/settings", {
          method: "POST",
          headers: authHeaders({ "Content-Type": "application/json" }),
          body: JSON.stringify({
            requireLogin: document.getElementById("chkAdminReqLogin").checked,
            allowRegister: document.getElementById("chkAdminAllowReg").checked,
          }),
        });
        const res = await r.json();
        if (r.ok && res.ok) {
          showToast("Đã lưu cấu hình Server!", "check-circle");
          await detectServerInfo();
        }
      } catch (e) { showToast("Lỗi lưu cấu hình", "alert-circle"); }
    });
  });

  const netModal = document.getElementById("netHubModal");
  function openNetHubModal() {
    updateCdnStatusUI();
    updateShareUrlAndQr();
    netModal.classList.add("open");
  }
  ["btnOpenNetHub", "btnDashNetHub"].forEach(id => {
    const el = document.getElementById(id);
    if (el) el.addEventListener("click", openNetHubModal);
  });
  const fabNetHubBtn = document.getElementById("fabNetHub");
  if (fabNetHubBtn) {
    fabNetHubBtn.addEventListener("click", () => {
      document.getElementById("mapFabMenu")?.classList.remove("open");
      openNetHubModal();
    });
  }
  document.getElementById("btnCloseNetHub").addEventListener("click", () => netModal.classList.remove("open"));
  netModal.addEventListener("click", (e) => { if (e.target === netModal) netModal.classList.remove("open"); });
  document.getElementById("netCustomIp").addEventListener("input", () => { serverPublicUrl = ""; updateShareUrlAndQr(); });
  document.getElementById("netCustomPort").addEventListener("input", () => { serverPublicUrl = ""; updateShareUrlAndQr(); });
  document.getElementById("btnCopyServerUrl").addEventListener("click", async () => {
    const url = document.getElementById("netShareUrl").value;
    try {
      await navigator.clipboard.writeText(url);
      showToast(`Đã sao chép: ${url}`, "copy");
    } catch (e) {
      document.getElementById("netShareUrl").select();
      showToast("Hãy nhấn Ctrl+C để sao chép URL", "copy");
    }
  });
  document.getElementById("btnReloadCdn").addEventListener("click", async () => {
    showToast("Đang tải lại tài nguyên mạng...", "refresh-cw");
    await loadOnlineCdnLibs();
    showToast("Đã cập nhật trạng thái tài nguyên mạng!", "check-circle");
  });
  document.getElementById("btnSyncPush").addEventListener("click", async () => {
    try {
      const r = await fetch("/api/user/progress", {
        method: "POST",
        headers: authHeaders({ "Content-Type": "application/json" }),
        body: JSON.stringify({ state }),
      });
      if (!r.ok) throw new Error(`HTTP ${r.status}`);
      const res = await r.json();
      if (res.ok) showToast(`Đã lưu tiến độ lên tài khoản (${res.savedAt})`, "check-circle");
    } catch (e) {
      showToast("Vui lòng đăng nhập để đồng bộ tiến độ", "alert-circle");
    }
  });
  document.getElementById("btnSyncPull").addEventListener("click", async () => {
    try {
      const r = await fetch("/api/user/progress", { cache: "no-store", headers: authHeaders() });
      if (!r.ok) throw new Error(`HTTP ${r.status}`);
      const res = await r.json();
      if (res.ok && res.state && res.state.subjects) {
        state = Object.assign(defaultState(), res.state);
        saveState();
        applyTheme();
        applyTheoryFont();
        syncSubjectUI();
        renderCountdownSection();
        showToast("Đã tải tiến độ tài khoản từ Server!", "download");
      } else {
        showToast("Tài khoản chưa có dữ liệu đồng bộ trên Server", "alert-circle");
      }
    } catch (e) {
      showToast("Vui lòng đăng nhập để tải tiến độ", "alert-circle");
    }
  });
  async function triggerServerRebuild(btn) {
    if (btn) btn.disabled = true;
    showToast("Đang tải tài nguyên mạng & build lại web...", "refresh-cw");
    try {
      const r = await fetch("/api/rebuild", {
        method: "POST",
        headers: authHeaders({ "Content-Type": "application/json" }),
        body: JSON.stringify({ updateOnline: true }),
      });
      if (!r.ok) throw new Error(`HTTP ${r.status}`);
      const res = await r.json();
      if (res.ok) {
        showToast("Build nâng cấp thành công! Đang tải lại trang...", "check-circle");
        setTimeout(() => window.location.reload(), 900);
      } else {
        showToast("Lỗi build: " + (res.error || "Unknown"), "alert-circle");
      }
    } catch (e) {
      showToast("Chỉ tài khoản Admin mới có quyền build web", "alert-circle");
    } finally {
      if (btn) btn.disabled = false;
    }
  }
  document.getElementById("btnServerRebuild").addEventListener("click", () => triggerServerRebuild(document.getElementById("btnServerRebuild")));
  document.getElementById("btnAdminRebuild").addEventListener("click", () => triggerServerRebuild(document.getElementById("btnAdminRebuild")));

  const origThemeToggle = document.getElementById("themeToggle");
  if (origThemeToggle) {
    origThemeToggle.addEventListener("click", () => setTimeout(renderDashboardCharts, 60));
  }

  // Boot
  renderCountdownSection();
  setInterval(tickCountdowns, 1000);
  syncSubjectUI();
  requestAnimationFrame(updateNavGlider);
  detectServerInfo();
  loadOnlineCdnLibs();
})();
</script>
</body>
</html>
"""


def load_triet_data() -> dict:
    if (CACHE / "Phan1_2_Chuong1.md").exists():
        print("[1A] Đang trích xuất Triết học Mác – Lênin từ thư mục _cache...")
        theory = {}
        flashcards = []
        bank = []
        for ch in (1, 2, 3):
            secs, fcs, qs = parse_chapter_file(ch)
            theory[str(ch)] = secs
            flashcards.extend(fcs)
            bank.extend(qs)
            print(f"  - Chương {ch}: {len(secs)} mục lý thuyết | {len(fcs)} flashcard | {len(qs)} câu ngân hàng")
        exams = parse_all_exams()
        for ex in exams:
            missing = sum(1 for q in ex["questions"] if not q["ans"] or not q["why_right"])
            assert len(ex["questions"]) == 80 and missing == 0, f"Lỗi ở Đề {ex['exam']}"
        return {"theory": theory, "flashcards": flashcards, "bank": bank, "exams": exams}

    assert FALLBACK_TRIET_HTML.exists(), f"Không tìm thấy {CACHE} hoặc {FALLBACK_TRIET_HTML}"
    print(f"[1A] Đang nạp dữ liệu Triết học Mác – Lênin từ {FALLBACK_TRIET_HTML.name}...")
    raw_html = FALLBACK_TRIET_HTML.read_text(encoding="utf-8")
    m = re.search(r"const APP_DATA = (.*?);\nconst SVG_ICONS", raw_html, flags=re.DOTALL)
    assert m, "Không trích xuất được APP_DATA từ file HTML Triết học!"
    data = json.loads(m.group(1))
    print(
        f"  - Triết học: {sum(len(v) for v in data['theory'].values())} mục lý thuyết | "
        f"{len(data['flashcards'])} flashcard | {len(data['bank'])} câu NH | {len(data['exams'])} đề thi"
    )
    return data


def update_online_resources() -> None:
    KATEX_DIR.mkdir(parents=True, exist_ok=True)
    cdn_base = "https://cdn.jsdelivr.net/npm/katex@0.16.11/dist"
    targets = {
        "katex.min.css": f"{cdn_base}/katex.min.css",
        "katex.min.js": f"{cdn_base}/katex.min.js",
        "auto-render.min.js": f"{cdn_base}/contrib/auto-render.min.js",
    }
    print("[NET] Đang kiểm tra & tải tài nguyên nâng cấp mới nhất từ CDN jsDelivr...")
    for fname, url in targets.items():
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "OnThiK76-Builder/1.0"})
            with urllib.request.urlopen(req, timeout=8) as resp:
                data = resp.read().decode("utf-8")
            (KATEX_DIR / fname).write_text(data, encoding="utf-8")
            print(f"  - [OK] Cập nhật {fname} ({len(data):,} bytes)")
        except Exception as exc:
            print(f"  - [WARN] Giữ bản cục bộ {fname} (không tải được {url}: {exc})")


def build_html(update_online: bool = False) -> Path:
    if update_online:
        update_online_resources()

    triet_raw = load_triet_data()

    print("[1B] Đang trích xuất môn Nhập môn Lý thuyết Ma trận từ 2 tệp DOCX...")
    mt_theory, mt_flashcards = parse_matran_theory_and_flashcards(BASE_DIR / "Tai_Lieu_On_Thi_NMLTMT.docx")
    mt_exams, mt_bank = parse_matran_exams(BASE_DIR / "Bo_05_De_Thi_Thu_Ma_Tran.docx")
    for ex in mt_exams:
        missing = sum(1 for q in ex["questions"] if not q["ans"] or not q["why_right"])
        assert len(ex["questions"]) == 32 and missing == 0, f"Lỗi ở Đề Ma trận {ex['exam']}: n={len(ex['questions'])}, missing={missing}"
    print(
        f"  - Ma trận: {sum(len(v) for v in mt_theory.values())} mục lý thuyết | "
        f"{len(mt_flashcards)} flashcard | {len(mt_bank)} câu NH | {len(mt_exams)} đề × 32 câu = {sum(len(e['questions']) for e in mt_exams)} câu"
    )

    payload = {
        "defaultSubject": "triet",
        "subjects": {
            "triet": {
                "id": "triet",
                "name": "Triết học Mác – Lênin",
                "shortName": "Triết học Mác – Lênin",
                "subtitle": "03 Chương (13 Mục) • 186 Flashcard • 220 Câu Ngân hàng • 10 Đề thi thử 80 câu (90 phút)",
                "hasMath": False,
                "chapters": [
                    {"id": 1, "short": "Chương 1", "label": "Chương 1: Khái luận về Triết học và Triết học Mác – Lênin"},
                    {"id": 2, "short": "Chương 2", "label": "Chương 2: Chủ nghĩa duy vật biện chứng"},
                    {"id": 3, "short": "Chương 3", "label": "Chương 3: Chủ nghĩa duy vật lịch sử"},
                ],
                "examConfig": {
                    "totalQuestions": 80,
                    "durationMin": 90,
                    "scoringMode": "uniform",
                    "matrixSummary": "Phân bổ chuẩn Ma trận đề xuất: <strong>Chương 1: 16 câu (20%)</strong> • <strong>Chương 2: 32 câu (40%)</strong> • <strong>Chương 3: 32 câu (40%)</strong> | <strong>32 Nhận biết – 32 Thông hiểu – 16 Vận dụng</strong>.",
                    "hasLevels": True,
                    "randomBtnLabel": "Tạo đề ngẫu nhiên 80 câu theo chuẩn Ma trận",
                },
                "theory": triet_raw["theory"],
                "flashcards": triet_raw["flashcards"],
                "bank": triet_raw["bank"],
                "exams": triet_raw["exams"],
            },
            "matran": {
                "id": "matran",
                "name": "Nhập môn Lý thuyết Ma trận",
                "shortName": "Lý thuyết Ma trận",
                "subtitle": f"07 Chương (+ Mở đầu & 12 Bẫy) • {len(mt_flashcards)} Flashcard • {len(mt_bank)} Câu Ngân hàng • 05 Đề thi thử 32 câu (60 phút)",
                "hasMath": True,
                "chapters": [
                    {"id": 0, "short": "Mở đầu", "label": "Phần mở đầu: Quy ước ký hiệu HNUE & Ma trận đề thi"},
                    {"id": 1, "short": "Chương 1", "label": "Chương 1: Tập hợp và Ánh xạ"},
                    {"id": 2, "short": "Chương 2", "label": "Chương 2: Số phức"},
                    {"id": 3, "short": "Chương 3", "label": "Chương 3: Nhóm phép thế S_n"},
                    {"id": 4, "short": "Chương 4", "label": "Chương 4: Ma trận, Phép toán, Hạng & Lũy thừa"},
                    {"id": 5, "short": "Chương 5", "label": "Chương 5: Định thức, Nghịch đảo & PT Ma trận"},
                    {"id": 6, "short": "Chương 6", "label": "Chương 6: Hệ phương trình tuyến tính"},
                    {"id": 7, "short": "Chương 7", "label": "Chương 7: Giá trị riêng, Véctơ riêng, Chéo hóa & Truy hồi"},
                    {"id": 8, "short": "12 Bẫy", "label": "Phụ lục: Bảng tổng kết 12 Bẫy mất điểm cần rà soát"},
                ],
                "examConfig": {
                    "totalQuestions": 32,
                    "durationMin": 60,
                    "scoringMode": "weighted",
                    "matrixSummary": "Cấu trúc chuẩn HNUE (Không máy tính): <strong>24 Trắc nghiệm × 0,25đ (6,0đ)</strong> + <strong>08 Trả lời ngắn × 0,5đ (4,0đ)</strong> • Trộn lẫn 32 câu / 60 phút.",
                    "hasLevels": False,
                    "randomBtnLabel": "Tạo đề ngẫu nhiên 32 câu theo chuẩn Ma trận HNUE",
                },
                "theory": mt_theory,
                "flashcards": mt_flashcards,
                "bank": mt_bank,
                "exams": mt_exams,
            },
        },
    }

    json_str = json.dumps(payload, ensure_ascii=False).replace("</", "<\\/")
    icons_json = json.dumps(SVG_ICONS, ensure_ascii=False).replace("</", "<\\/")

    emoji_re = re.compile(r"[\U0001F300-\U0001FAFF\u2600-\u26FF\u2700-\u27BF]")
    emojis_found = emoji_re.findall(json_str) + emoji_re.findall(HTML_TEMPLATE)
    assert len(emojis_found) == 0, f"Phát hiện emoji còn sót: {set(emojis_found)}"

    katex_css = (KATEX_DIR / "katex.min.css").read_text(encoding="utf-8")
    katex_css = katex_css.replace("url(fonts/", "url(https://cdn.jsdelivr.net/npm/katex@0.16.11/dist/fonts/")
    katex_js = (KATEX_DIR / "katex.min.js").read_text(encoding="utf-8").replace("</", "<\\/")
    katex_auto = (KATEX_DIR / "auto-render.min.js").read_text(encoding="utf-8").replace("</", "<\\/")

    final_html = (
        HTML_TEMPLATE.replace("__KATEX_CSS__", katex_css)
        .replace("__KATEX_JS__", katex_js)
        .replace("__KATEX_AUTORENDER_JS__", katex_auto)
        .replace("__APP_DATA_JSON__", json_str)
        .replace("__SVG_ICONS_JSON__", icons_json)
    )

    OUT_HTML.write_text(final_html, encoding="utf-8")
    deploy_dir = BASE_DIR / "deploy"
    deploy_dir.mkdir(parents=True, exist_ok=True)
    (deploy_dir / "index.html").write_text(final_html, encoding="utf-8")
    print(f"\n[SAVED] Đã xuất ứng dụng web đa môn: {OUT_HTML} ({OUT_HTML.stat().st_size:,} bytes)")
    print(f"[SAVED] Bản static deploy công cộng: {deploy_dir / 'index.html'}")
    print("[PASS] Kiểm tra quét Emoji toàn tệp (HTML + DATA): 0 emoji!")

    SCRATCH.mkdir(parents=True, exist_ok=True)
    scripts = re.findall(r"<script>\n(.*?)\n</script>", final_html, flags=re.DOTALL)
    assert len(scripts) >= 4, f"Expected >= 4 inline scripts, got {len(scripts)}"
    js_check = SCRATCH / "check_web.js"
    js_check.write_text("\n".join(scripts[-2:]), encoding="utf-8")
    if shutil.which("node"):
        subprocess.run(["node", "--check", str(js_check)], check=True)
        print("[PASS] Kiểm tra cú pháp JSON & JavaScript (node --check): 0 lỗi!")
    else:
        print("[INFO] Bỏ qua node --check (máy chưa cài Node.js).")
    return OUT_HTML


def main():
    parser = argparse.ArgumentParser(description="Build & tu chay Server an toan cho nguoi khac truy cap")
    parser.add_argument("--update-online", action="store_true", help="Tai va nang cap tai nguyen CDN moi nhat tu mang")
    parser.add_argument("--serve", action="store_true", help="Tu khoi dong Web Server sau khi build")
    parser.add_argument("--ip", "--host", dest="host", default="0.0.0.0", help="IP bind cho server (mac dinh 0.0.0.0)")
    parser.add_argument("--port", type=int, default=8080, help="Cong HTTP server (mac dinh 8080)")
    parser.add_argument("--strict-port", action="store_true", help="Khong tu doi cong neu cong ban")
    parser.add_argument("--public-ip", action="store_true", help="Hien thi them IP cong cong (WAN)")
    parser.add_argument("--read-only", action="store_true", help="Khoa toan bo quyen Admin khi chia se cho nguoi khac")
    parser.add_argument("--admin-token", default="", help="Dat ma Admin Token rieng tu")
    parser.add_argument("--public", action="store_true", help="Mo them link HTTPS cong cong cho nguoi ngoai Wi-Fi")
    args = parser.parse_args()

    build_html(update_online=args.update_online)

    if args.serve:
        import server
        server.run_server(
            bind_host=args.host,
            port=args.port,
            strict_port=args.strict_port,
            do_build=False,
            update_online=False,
            check_public_ip=args.public_ip,
            read_only=args.read_only or (args.public and not args.admin_token),
            admin_token=args.admin_token,
            public_tunnel=args.public,
        )


if __name__ == "__main__":
    main()
