mport os
from datetime import date
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.units import mm
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_RIGHT
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
    HRFlowable, PageBreak, KeepTogether,
)
from reportlab.platypus import ListFlowable, ListItem

# ─────────────────────────────────────────────────────────────
# COLOUR PALETTE
# ─────────────────────────────────────────────────────────────
C_DARK    = colors.HexColor("#1a1a2e")   # deep navy — headings
C_MID     = colors.HexColor("#16213e")   # section bars
C_ACCENT  = colors.HexColor("#0f3460")   # sub-bars, borders
C_LIGHT   = colors.HexColor("#e8eaf0")   # alternating rows, backgrounds
C_WHITE   = colors.white

DECISION_COLOURS = {
    "STRONG MATCH":                  colors.HexColor("#1b5e20"),
    "HIRE":                          colors.HexColor("#1565c0"),
    "MAYBE — Further Review Needed": colors.HexColor("#e65100"),
    "REJECT":                        colors.HexColor("#b71c1c"),
}
DECISION_BG = {
    "STRONG MATCH":                  colors.HexColor("#e8f5e9"),
    "HIRE":                          colors.HexColor("#e3f2fd"),
    "MAYBE — Further Review Needed": colors.HexColor("#fff3e0"),
    "REJECT":                        colors.HexColor("#ffebee"),
}


# ─────────────────────────────────────────────────────────────
# STYLE FACTORY
# ─────────────────────────────────────────────────────────────
def _styles():
    base = getSampleStyleSheet()
    def S(name, **kw):
        return ParagraphStyle(name, parent=base["Normal"], **kw)

    return {
        "title":      S("title",      fontSize=22, textColor=C_WHITE,
                         leading=28,  spaceAfter=4, alignment=TA_LEFT,
                         fontName="Helvetica-Bold"),
        "subtitle":   S("subtitle",   fontSize=11, textColor=colors.HexColor("#c8d8e8"),
                         leading=15,  spaceAfter=2, fontName="Helvetica"),
        "section":    S("section",    fontSize=11, textColor=C_WHITE,
                         leading=15,  fontName="Helvetica-Bold"),
        "h3":         S("h3",         fontSize=10, textColor=C_DARK,
                         leading=14,  spaceBefore=6, spaceAfter=3,
                         fontName="Helvetica-Bold"),
        "body":       S("body",       fontSize=9,  textColor=colors.HexColor("#333333"),
                         leading=14,  spaceAfter=3, fontName="Helvetica"),
        "bullet":     S("bullet",     fontSize=9,  textColor=colors.HexColor("#333333"),
                         leading=13,  leftIndent=10, fontName="Helvetica"),
        "decision":   S("decision",   fontSize=13, leading=18,
                         fontName="Helvetica-Bold", alignment=TA_CENTER),
        "score_big":  S("score_big",  fontSize=28, leading=34,
                         fontName="Helvetica-Bold", alignment=TA_CENTER),
        "label_sm":   S("label_sm",   fontSize=8,  textColor=colors.HexColor("#555555"),
                         leading=11,  fontName="Helvetica", alignment=TA_CENTER),
        "q_label":    S("q_label",    fontSize=8,  textColor=C_ACCENT,
                         leading=11,  fontName="Helvetica-Bold"),
        "q_text":     S("q_text",     fontSize=9,  textColor=colors.HexColor("#333333"),
                         leading=13,  leftIndent=8, fontName="Helvetica"),
        "footer":     S("footer",     fontSize=7,  textColor=colors.HexColor("#888888"),
                         leading=10,  alignment=TA_CENTER, fontName="Helvetica"),
        "tbl_hdr":    S("tbl_hdr",    fontSize=8,  textColor=C_WHITE,
                         leading=11,  fontName="Helvetica-Bold", alignment=TA_CENTER),
        "tbl_cell":   S("tbl_cell",   fontSize=8,  textColor=colors.HexColor("#333333"),
                         leading=12,  fontName="Helvetica"),
        "tbl_name":   S("tbl_name",   fontSize=9,  textColor=C_DARK,
                         leading=12,  fontName="Helvetica-Bold"),
    }


# ─────────────────────────────────────────────────────────────
# SMALL HELPERS
# ─────────────────────────────────────────────────────────────
W = A4[0] - 28*mm   # usable width (14mm margins each side)

def _str(v):
    """Safely coerce any item to a plain string."""
    if isinstance(v, str):
        return v
    if isinstance(v, dict):
        return (v.get("strength") or v.get("gap") or v.get("question")
                or v.get("q") or " | ".join(str(x) for x in v.values()))
    return str(v)

def _section_bar(label, st):
    """Dark bar with white label — used as section dividers."""
    tbl = Table([[Paragraph(label, st["section"])]], colWidths=[W])
    tbl.setStyle(TableStyle([
        ("BACKGROUND", (0,0), (-1,-1), C_MID),
        ("LEFTPADDING",  (0,0), (-1,-1), 8),
        ("RIGHTPADDING", (0,0), (-1,-1), 8),
        ("TOPPADDING",   (0,0), (-1,-1), 5),
        ("BOTTOMPADDING",(0,0), (-1,-1), 5),
        ("ROWBACKGROUNDS", (0,0), (-1,-1), [C_MID]),
    ]))
    return tbl

def _bullet_list(items, st):
    """Returns a list of Paragraph objects for bullet items."""
    out = []
    for item in items:
        text = _str(item)
        out.append(Paragraph(f"• &nbsp;{text}", st["bullet"]))
    return out

def _score_bar_row(label, val, max_val, st):
    """Single row: label | filled bar | n/max."""
    pct   = val / max_val if max_val else 0
    filled = int(pct * 120)   # bar max width in points
    empty  = 120 - filled

    bar_data = [[
        Paragraph(label, st["body"]),
        # bar cell built from nested table
        Table([[""]], colWidths=[filled or 1], rowHeights=[8],
              style=TableStyle([("BACKGROUND",(0,0),(-1,-1), C_ACCENT),
                                ("LEFTPADDING",(0,0),(-1,-1),0),
                                ("RIGHTPADDING",(0,0),(-1,-1),0),
                                ("TOPPADDING",(0,0),(-1,-1),0),
                                ("BOTTOMPADDING",(0,0),(-1,-1),0)])),
        Table([[""]], colWidths=[empty or 1], rowHeights=[8],
              style=TableStyle([("BACKGROUND",(0,0),(-1,-1), C_LIGHT),
                                ("LEFTPADDING",(0,0),(-1,-1),0),
                                ("RIGHTPADDING",(0,0),(-1,-1),0),
                                ("TOPPADDING",(0,0),(-1,-1),0),
                                ("BOTTOMPADDING",(0,0),(-1,-1),0)])),
        Paragraph(f"{val}/{max_val}", st["label_sm"]),
    ]]
    tbl = Table(bar_data, colWidths=[95, filled or 1, empty or 1, 30])
    tbl.setStyle(TableStyle([
        ("VALIGN",       (0,0), (-1,-1), "MIDDLE"),
        ("LEFTPADDING",  (0,0), (-1,-1), 2),
        ("RIGHTPADDING", (0,0), (-1,-1), 2),
        ("TOPPADDING",   (0,0), (-1,-1), 3),
        ("BOTTOMPADDING",(0,0), (-1,-1), 3),
    ]))
    return tbl

def _interview_section(questions, st):
    """Render interview questions grouped by category."""
    story = []
    if not questions:
        return story

    categories = {
        "validation_questions":  "Validation — confirm what's claimed",
        "gap_questions":         "Gap probing — surface what's missing",
        "depth_questions":       "Depth — test real understanding",
        "real_world_questions":  "Real-world — situational judgment",
    }

    if isinstance(questions, dict):
        for key, label in categories.items():
            items = questions.get(key, [])
            if not items:
                continue
            story.append(Paragraph(label, st["h3"]))
            for item in items:
                q = _str(item) if not isinstance(item, dict) else (
                    item.get("question") or item.get("q") or _str(item))
                story.append(Paragraph("Q:", st["q_label"]))
                story.append(Paragraph(q, st["q_text"]))
                story.append(Spacer(1, 4))
    elif isinstance(questions, list):
        for item in questions:
            q = _str(item) if not isinstance(item, dict) else (
                item.get("question") or _str(item))
            story.append(Paragraph("Q:", st["q_label"]))
            story.append(Paragraph(q, st["q_text"]))
            story.append(Spacer(1, 4))

    return story


# ─────────────────────────────────────────────────────────────
# HEADER BUILDER (reused on each page via doc template)
# ─────────────────────────────────────────────────────────────
def _make_header_footer(name, decision, score, role="AI Automation Engineer"):
    def on_page(canvas, doc):
        canvas.saveState()
        # Header bar
        canvas.setFillColor(C_DARK)
        canvas.rect(0, A4[1]-18*mm, A4[0], 18*mm, fill=1, stroke=0)
        canvas.setFillColor(C_WHITE)
        canvas.setFont("Helvetica-Bold", 11)
        canvas.drawString(14*mm, A4[1]-11*mm, f"Candidate Report  ·  {name}")
        canvas.setFont("Helvetica", 8)
        canvas.drawRightString(A4[0]-14*mm, A4[1]-11*mm, f"{role}  ·  {date.today().strftime('%d %b %Y')}")
        # Footer
        canvas.setFillColor(colors.HexColor("#888888"))
        canvas.setFont("Helvetica", 7)
        canvas.drawCentredString(A4[0]/2, 8*mm,
            f"CONFIDENTIAL — For HR use only  ·  Page {doc.page}")
        canvas.restoreState()
    return on_page


# ─────────────────────────────────────────────────────────────
# INDIVIDUAL CANDIDATE PDF
# ─────────────────────────────────────────────────────────────
def _build_candidate_pdf(r: dict, path: str):
    st       = _styles()
    name     = r.get("name", "Unknown")
    score    = r.get("match_score", 0)
    decision = r.get("decision", "—")
    bd       = r.get("score_breakdown", {})
    dec_col  = DECISION_COLOURS.get(decision, C_DARK)
    dec_bg   = DECISION_BG.get(decision, C_LIGHT)

    doc = SimpleDocTemplate(
        path, pagesize=A4,
        leftMargin=14*mm, rightMargin=14*mm,
        topMargin=22*mm, bottomMargin=16*mm,
    )
    doc.onFirstPage  = _make_header_footer(name, decision, score)
    doc.onLaterPages = _make_header_footer(name, decision, score)

    story = []

    # ── Cover block ──────────────────────────────────────────
    # Name + role banner
    banner = Table(
        [[Paragraph(name, st["title"]),
          Paragraph("AI Automation Engineer", st["subtitle"])]],
        colWidths=[W*0.65, W*0.35]
    )
    banner.setStyle(TableStyle([
        ("BACKGROUND",    (0,0),(-1,-1), C_DARK),
        ("VALIGN",        (0,0),(-1,-1), "MIDDLE"),
        ("LEFTPADDING",   (0,0),(-1,-1), 10),
        ("RIGHTPADDING",  (0,0),(-1,-1), 10),
        ("TOPPADDING",    (0,0),(-1,-1), 10),
        ("BOTTOMPADDING", (0,0),(-1,-1), 10),
        ("ALIGN",         (1,0),(1,0),   "RIGHT"),
    ]))
    story.append(banner)
    story.append(Spacer(1, 6))

    # Decision + score card
    adj_note = " *adjusted" if r.get("_score_adjusted") else ""
    score_card = Table([
        [
            Paragraph(f"{score}/100{adj_note}", st["score_big"]),
            Paragraph(decision, ParagraphStyle(
                "dec2", parent=st["decision"],
                textColor=dec_col, fontSize=14)),
        ]
    ], colWidths=[W*0.3, W*0.7])
    score_card.setStyle(TableStyle([
        ("BACKGROUND",    (0,0),(0,0), C_LIGHT),
        ("BACKGROUND",    (1,0),(1,0), dec_bg),
        ("VALIGN",        (0,0),(-1,-1), "MIDDLE"),
        ("TOPPADDING",    (0,0),(-1,-1), 12),
        ("BOTTOMPADDING", (0,0),(-1,-1), 12),
        ("LEFTPADDING",   (0,0),(-1,-1), 8),
        ("BOX",           (0,0),(-1,-1), 0.5, colors.HexColor("#cccccc")),
    ]))
    story.append(score_card)

    if r.get("_must_have_note"):
        story.append(Spacer(1, 4))
        note_tbl = Table(
            [[Paragraph(f"⚠  {r['_must_have_note']}", st["body"])]],
            colWidths=[W]
        )
        note_tbl.setStyle(TableStyle([
            ("BACKGROUND",    (0,0),(-1,-1), colors.HexColor("#fff8e1")),
            ("LEFTPADDING",   (0,0),(-1,-1), 8),
            ("TOPPADDING",    (0,0),(-1,-1), 6),
            ("BOTTOMPADDING", (0,0),(-1,-1), 6),
            ("BOX",           (0,0),(-1,-1), 0.5, colors.HexColor("#ffe082")),
        ]))
        story.append(note_tbl)

    story.append(Spacer(1, 10))

    # ── Score breakdown ──────────────────────────────────────
    story.append(_section_bar("SCORE BREAKDOWN", st))
    story.append(Spacer(1, 6))
    bd_labels = {
        "skill_match":        "Skill match",
        "project_quality":    "Project quality",
        "experience_quality": "Experience quality",
        "potential":          "Growth potential",
        "role_alignment":     "Role alignment",
    }
    for key, label in bd_labels.items():
        story.append(_score_bar_row(label, bd.get(key, 0), 25, st))
    story.append(Spacer(1, 10))

    # ── Strengths ────────────────────────────────────────────
    strengths = r.get("strengths", [])
    if strengths:
        story.append(_section_bar("WHAT WORKS IN THEIR FAVOUR", st))
        story.append(Spacer(1, 6))
        story.extend(_bullet_list(strengths, st))
        story.append(Spacer(1, 10))

    # ── Gaps ─────────────────────────────────────────────────
    gaps = r.get("gaps", [])
    if gaps:
        story.append(_section_bar("RISKS & GAPS TO PROBE", st))
        story.append(Spacer(1, 6))
        story.extend(_bullet_list(gaps, st))
        story.append(Spacer(1, 10))

    # ── Project assessment ───────────────────────────────────
    pa = r.get("project_assessment", "")
    if pa:
        story.append(_section_bar("PROJECT WORK ASSESSMENT", st))
        story.append(Spacer(1, 6))
        story.append(Paragraph(pa, st["body"]))
        story.append(Spacer(1, 10))

    # ── Hiring rationale ─────────────────────────────────────
    fr = r.get("final_reasoning", "")
    if fr:
        story.append(_section_bar("HIRING RATIONALE", st))
        story.append(Spacer(1, 6))
        story.append(Paragraph(fr, st["body"]))
        story.append(Spacer(1, 10))

    # ── Interview guide ──────────────────────────────────────
    iq = r.get("interview_questions")
    if iq:
        story.append(PageBreak())
        story.append(_section_bar("INTERVIEW GUIDE", st))
        story.append(Spacer(1, 8))
        story.extend(_interview_section(iq, st))
        story.append(Spacer(1, 10))

    # ── Screening task ───────────────────────────────────────
    task = r.get("task")
    if task:
        story.append(_section_bar("SCREENING TASK  (send before interview)", st))
        story.append(Spacer(1, 6))
        task_text = task if isinstance(task, str) else str(task)
        for line in task_text.splitlines():
            if line.strip():
                story.append(Paragraph(line, st["body"]))
        story.append(Spacer(1, 10))

    # ── Bias audit ───────────────────────────────────────────
    bias_flags = r.get("bias_flags", [])
    if bias_flags:
        story.append(_section_bar("BIAS AUDIT LOG", st))
        story.append(Spacer(1, 6))
        for flag in bias_flags:
            story.append(Paragraph(f"✓  {_str(flag)}", st["body"]))
        story.append(Spacer(1, 6))

    doc.build(story, onFirstPage=doc.onFirstPage, onLaterPages=doc.onLaterPages)


# ─────────────────────────────────────────────────────────────
# SUMMARY / COVER PDF
# ─────────────────────────────────────────────────────────────
def _build_summary_pdf(results: list, path: str, role="AI Automation Engineer",
                       must_haves=None):
    st  = _styles()
    today = date.today().strftime("%d %B %Y")

    def on_page(canvas, doc):
        canvas.saveState()
        canvas.setFillColor(C_DARK)
        canvas.rect(0, A4[1]-18*mm, A4[0], 18*mm, fill=1, stroke=0)
        canvas.setFillColor(C_WHITE)
        canvas.setFont("Helvetica-Bold", 11)
        canvas.drawString(14*mm, A4[1]-11*mm, "Hiring Summary Report")
        canvas.setFont("Helvetica", 8)
        canvas.drawRightString(A4[0]-14*mm, A4[1]-11*mm, f"{role}  ·  {today}")
        canvas.setFillColor(colors.HexColor("#888888"))
        canvas.setFont("Helvetica", 7)
        canvas.drawCentredString(A4[0]/2, 8*mm,
            f"CONFIDENTIAL — For HR use only  ·  Page {doc.page}")
        canvas.restoreState()

    doc = SimpleDocTemplate(
        path, pagesize=A4,
        leftMargin=14*mm, rightMargin=14*mm,
        topMargin=22*mm, bottomMargin=16*mm,
    )

    story = []

    # Title
    story.append(Spacer(1, 6))
    story.append(Paragraph("Hiring Decision Report", ParagraphStyle(
        "big_title", parent=st["title"],
        fontSize=20, textColor=C_DARK, fontName="Helvetica-Bold")))
    story.append(Paragraph(
        f"{role}  ·  {today}  ·  {len(results)} candidate(s) reviewed",
        st["subtitle"]))
    if must_haves:
        story.append(Paragraph(
            f"Must-haves evaluated:  {', '.join(must_haves)}", st["body"]))
    story.append(Spacer(1, 12))
    story.append(HRFlowable(width=W, thickness=1, color=C_MID))
    story.append(Spacer(1, 12))

    # ── Ranked summary table ─────────────────────────────────
    story.append(_section_bar("CANDIDATE RANKINGS", st))
    story.append(Spacer(1, 8))

    hdr = ["#", "Candidate", "Score", "Decision", "Must-haves", "Key strength"]
    rows = [hdr]
    for i, r in enumerate(results, 1):
        dec   = r.get("decision", "—")
        mh    = r.get("_must_have_note", "All met") 
        mh    = mh.split(".")[0] if mh else "All 4/4 met"
        top_s = _str(r.get("strengths", ["—"])[0])[:80]
        rows.append([
            str(i),
            r.get("name", "Unknown"),
            f"{r.get('match_score','—')}{'*' if r.get('_score_adjusted') else ''}",
            dec,
            mh,
            top_s,
        ])

    col_w = [8*mm, 38*mm, 14*mm, 42*mm, 38*mm, W - 8*mm - 38*mm - 14*mm - 42*mm - 38*mm]
    tbl = Table(rows, colWidths=col_w, repeatRows=1)

    ts = [
        ("BACKGROUND",    (0,0), (-1,0),  C_MID),
        ("TEXTCOLOR",     (0,0), (-1,0),  C_WHITE),
        ("FONTNAME",      (0,0), (-1,0),  "Helvetica-Bold"),
        ("FONTSIZE",      (0,0), (-1,0),  8),
        ("ALIGN",         (0,0), (-1,0),  "CENTER"),
        ("TOPPADDING",    (0,0), (-1,0),  5),
        ("BOTTOMPADDING", (0,0), (-1,0),  5),
        ("FONTSIZE",      (0,1), (-1,-1), 8),
        ("FONTNAME",      (0,1), (-1,-1), "Helvetica"),
        ("VALIGN",        (0,0), (-1,-1), "TOP"),
        ("LEFTPADDING",   (0,0), (-1,-1), 5),
        ("RIGHTPADDING",  (0,0), (-1,-1), 5),
        ("TOPPADDING",    (0,1), (-1,-1), 5),
        ("BOTTOMPADDING", (0,1), (-1,-1), 5),
        ("ROWBACKGROUNDS",(0,1), (-1,-1), [C_WHITE, C_LIGHT]),
        ("BOX",           (0,0), (-1,-1), 0.5, colors.HexColor("#cccccc")),
        ("INNERGRID",     (0,0), (-1,-1), 0.3, colors.HexColor("#dddddd")),
    ]
    # Colour the decision cell per candidate
    for i, r in enumerate(results, 1):
        dec = r.get("decision", "")
        bg  = DECISION_BG.get(dec, C_WHITE)
        tc  = DECISION_COLOURS.get(dec, C_DARK)
        tbl_row = i
        ts.append(("BACKGROUND", (3, tbl_row), (3, tbl_row), bg))
        ts.append(("TEXTCOLOR",  (3, tbl_row), (3, tbl_row), tc))
        ts.append(("FONTNAME",   (3, tbl_row), (3, tbl_row), "Helvetica-Bold"))

    tbl.setStyle(TableStyle(ts))
    story.append(tbl)
    story.append(Spacer(1, 6))
    story.append(Paragraph("* Score adjusted based on must-have coverage", st["footer"]))
    story.append(Spacer(1, 16))

    # ── Per-candidate mini-summary cards ────────────────────
    story.append(_section_bar("INDIVIDUAL SUMMARIES", st))
    story.append(Spacer(1, 10))

    for rank, r in enumerate(results, 1):
        name     = r.get("name", "Unknown")
        score    = r.get("match_score", 0)
        decision = r.get("decision", "—")
        dec_col  = DECISION_COLOURS.get(decision, C_DARK)
        dec_bg   = DECISION_BG.get(decision, C_LIGHT)
        fr       = r.get("final_reasoning", "")
        pa       = r.get("project_assessment", "")
        gaps     = r.get("gaps", [])[:3]
        strengths= r.get("strengths", [])[:3]

        # Card header
        card_hdr = Table(
            [[Paragraph(f"#{rank}  {name}", ParagraphStyle(
                "ch", parent=st["body"], fontSize=11,
                fontName="Helvetica-Bold", textColor=C_WHITE)),
              Paragraph(f"{score}  |  {decision}", ParagraphStyle(
                "cd", parent=st["body"], fontSize=10,
                fontName="Helvetica-Bold", textColor=dec_bg,
                alignment=TA_RIGHT))]],
            colWidths=[W*0.6, W*0.4]
        )
        card_hdr.setStyle(TableStyle([
            ("BACKGROUND",    (0,0),(-1,-1), dec_col),
            ("LEFTPADDING",   (0,0),(-1,-1), 8),
            ("RIGHTPADDING",  (0,0),(-1,-1), 8),
            ("TOPPADDING",    (0,0),(-1,-1), 6),
            ("BOTTOMPADDING", (0,0),(-1,-1), 6),
        ]))

        # Card body: strengths | gaps  (two-column)
        s_text = "\n".join(f"+ {_str(s)[:90]}" for s in strengths) or "—"
        g_text = "\n".join(f"- {_str(g)[:90]}" for g in gaps) or "—"

        card_body = Table(
            [[Paragraph("<b>Top strengths</b><br/>" +
                        "<br/>".join(f"• {_str(s)[:90]}" for s in strengths),
                        st["body"]),
              Paragraph("<b>Key risks</b><br/>" +
                        "<br/>".join(f"• {_str(g)[:90]}" for g in gaps),
                        st["body"])]],
            colWidths=[W*0.5, W*0.5]
        )
        card_body.setStyle(TableStyle([
            ("BACKGROUND",    (0,0),(-1,-1), C_LIGHT),
            ("VALIGN",        (0,0),(-1,-1), "TOP"),
            ("LEFTPADDING",   (0,0),(-1,-1), 8),
            ("RIGHTPADDING",  (0,0),(-1,-1), 8),
            ("TOPPADDING",    (0,0),(-1,-1), 6),
            ("BOTTOMPADDING", (0,0),(-1,-1), 6),
            ("LINEAFTER",     (0,0),(0,-1),  0.5, colors.HexColor("#cccccc")),
        ]))

        # Rationale snippet
        rationale_text = fr[:400] + ("…" if len(fr) > 400 else "")
        card_rationale = Table(
            [[Paragraph(rationale_text, st["body"])]],
            colWidths=[W]
        )
        card_rationale.setStyle(TableStyle([
            ("BACKGROUND",    (0,0),(-1,-1), C_WHITE),
            ("LEFTPADDING",   (0,0),(-1,-1), 8),
            ("RIGHTPADDING",  (0,0),(-1,-1), 8),
            ("TOPPADDING",    (0,0),(-1,-1), 5),
            ("BOTTOMPADDING", (0,0),(-1,-1), 5),
            ("BOX",           (0,0),(-1,-1), 0.5, colors.HexColor("#cccccc")),
        ]))

        story.append(KeepTogether([card_hdr, card_body, card_rationale]))
        story.append(Spacer(1, 12))

    doc.build(story, onFirstPage=on_page, onLaterPages=on_page)


# ─────────────────────────────────────────────────────────────
# PUBLIC ENTRY POINT
# ─────────────────────────────────────────────────────────────
def generate_hr_reports(results: list, output_dir="outputs/reports",
                        role="AI Automation Engineer", must_haves=None):
    """
    Call this at the end of your pipeline:

        from report_generator import generate_hr_reports
        generate_hr_reports(all_results, must_haves=MUST_HAVES)

    Produces:
        outputs/reports/candidate_<name>.pdf   — one per candidate
        outputs/reports/hiring_summary.pdf     — combined cover sheet
    """
    os.makedirs(output_dir, exist_ok=True)

    generated = []
    for r in results:
        safe_name = r.get("name", "unknown").replace(" ", "_").lower()
        path = os.path.join(output_dir, f"candidate_{safe_name}.pdf")
        try:
            _build_candidate_pdf(r, path)
            print(f"  ✅  {path}")
            generated.append(path)
        except Exception as e:
            print(f"  ❌  Failed for {r.get('name')}: {e}")

    summary_path = os.path.join(output_dir, "hiring_summary.pdf")
    try:
        _build_summary_pdf(results, summary_path, role=role, must_haves=must_haves)
        print(f"  ✅  {summary_path}")
        generated.append(summary_path)
    except Exception as e:
        print(f"  ❌  Summary failed: {e}")

    print(f"\n📁 Reports saved to: {os.path.abspath(output_dir)}/")
    return generated

i