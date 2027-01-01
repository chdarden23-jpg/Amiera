"""
Authentic PDF Export Generator using ReportLab.
Applies ANEIRA Achievement Center burgundy (#570B27), ivory (#FFF9ED), and champagne-gold (#D8B16A/#B68A48) typography.
Escapes all dynamic text for ReportLab XML Paragraph safety.
"""
import io
import hashlib
from xml.sax.saxutils import escape
from typing import Dict, Any, Tuple
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, HRFlowable

BURGUNDY = colors.HexColor("#570B27")
GOLD = colors.HexColor("#B68A48")
BODY = colors.HexColor("#570B27")
MUTED = colors.HexColor("#620B20")


def _esc(val: Any) -> str:
    return escape(str(val if val is not None else ""))


def _styles():
    base = getSampleStyleSheet()
    return {
        "brand": ParagraphStyle("brand", parent=base["Normal"], fontName="Times-Bold", fontSize=11, textColor=GOLD, spaceAfter=4, letterSpacing=2),
        "title": ParagraphStyle("title", parent=base["Title"], fontName="Times-BoldItalic", fontSize=20, textColor=BURGUNDY, alignment=0, spaceAfter=8),
        "h2": ParagraphStyle("h2", parent=base["Heading2"], fontName="Times-BoldItalic", fontSize=13, textColor=BURGUNDY, spaceBefore=12, spaceAfter=4),
        "body": ParagraphStyle("body", parent=base["Normal"], fontName="Times-Roman", fontSize=10, textColor=BODY, leading=14, spaceAfter=4),
        "small": ParagraphStyle("small", parent=base["Normal"], fontName="Times-Italic", fontSize=9, textColor=MUTED, leading=12, spaceAfter=3),
    }


def build_pdf(export_type: str, data: Dict[str, Any]) -> Tuple[bytes, str, str]:
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=letter, leftMargin=54, rightMargin=54, topMargin=50, bottomMargin=50)
    st = _styles()
    story = [
        Paragraph("ANEIRA &bull; ACHIEVEMENT CENTER", st["brand"]),
        Paragraph(_esc(data.get("title", "Goal Export")), st["title"]),
        HRFlowable(width="100%", thickness=1.5, color=GOLD, spaceAfter=10),
    ]

    if export_type == "intake_qa":
        story.append(Paragraph("Original Intake Record", st["h2"]))
        for qa in data.get("intake_qas", []):
            story.append(Paragraph(f"<b>Q{_esc(qa.get('sequence_num'))}: {_esc(qa.get('question_text'))}</b>", st["body"]))
            ans = qa.get("answer_text") or ("[Skipped / Not Applicable]" if qa.get("skipped") else "")
            story.append(Paragraph(_esc(ans), st["body"]))
            story.append(Spacer(1, 6))

    elif export_type == "research_report":
        story.append(Paragraph("Saved Research Report &amp; Sources", st["h2"]))
        for rec in data.get("research_records", []):
            story.append(Paragraph(f"<b>Query:</b> {_esc(rec.get('query_text'))}", st["body"]))
            if rec.get("is_fixture"):
                story.append(Paragraph("<i>Note: Offline test fixture (not live web research).</i>", st["small"]))
            story.append(Paragraph(_esc(rec.get("synthesis")), st["body"]))
            if rec.get("implications"):
                story.append(Paragraph(f"<b>Implications:</b> {_esc(rec.get('implications'))}", st["body"]))
            if rec.get("limitations"):
                story.append(Paragraph(f"<b>Limitations:</b> {_esc(rec.get('limitations'))}", st["small"]))
            for src in rec.get("sources_json", []):
                story.append(Paragraph(f"&bull; {_esc(src.get('title', 'Source'))} — {_esc(src.get('url', ''))}", st["small"]))
            story.append(Spacer(1, 10))

    elif export_type == "approved_strategy":
        strategy = data["approved_snapshot"]
        story.append(Paragraph("Approved Strategy", st["h2"]))
        for label, key in (("Exact Objective", "exact_objective"), ("Success Criteria", "success_criteria"),
                           ("Strategy", "recommended_strategy"), ("Rationale", "rationale"),
                           ("Resources & Requirements", "resources_and_requirements")):
            story.append(Paragraph(label, st["h2"]))
            story.append(Paragraph(_esc(strategy.get(key)), st["body"]))
        for m in strategy.get("milestones", []):
            story.append(Paragraph("Milestone: " + _esc(m.get("title")), st["h2"]))
            story.append(Paragraph(_esc(m.get("completion_criteria")), st["body"]))
        for a in strategy.get("actions", []):
            story.append(Paragraph("Action: " + _esc(a.get("title")) + " — " + _esc(a.get("deliverable")), st["body"]))
        for r in strategy.get("routines", []):
            story.append(Paragraph("Routine: " + _esc(r.get("name")) + " (" + _esc(r.get("recurrence_rule")) + ")", st["body"]))
            for step in r.get("steps", []):
                story.append(Paragraph(_esc(step.get("title")), st["small"]))
    elif export_type == "milestone_detail":
        story.append(Paragraph("Milestone Detail", st["h2"]))
        for m in data.get("milestones", []):
            story.append(Paragraph(_esc(m.get("title")), st["h2"]))
            story.append(Paragraph("Due: " + _esc(m.get("due_date") or "Unscheduled"), st["body"]))
            story.append(Paragraph("Criteria: " + _esc(m.get("completion_criteria")), st["body"]))
            story.append(Paragraph("Status: " + _esc(m.get("status")), st["body"]))
            for a in data.get("actions", []):
                if a.get("milestone_id") == m.get("id"):
                    story.append(Paragraph(_esc(a.get("title")) + " — " + _esc(a.get("status")), st["small"]))
    else:
        story.append(Paragraph("Objective", st["h2"]))
        story.append(Paragraph(_esc(data.get("exact_objective", "")), st["body"]))
        if data.get("success_criteria"):
            story.append(Paragraph("Success Criteria", st["h2"]))
            story.append(Paragraph(_esc(data.get("success_criteria")), st["body"]))
        if data.get("recommended_strategy"):
            story.append(Paragraph("Recommended Strategy", st["h2"]))
            story.append(Paragraph(_esc(data.get("recommended_strategy")), st["body"]))
        if data.get("milestones"):
            story.append(Paragraph("Milestones &amp; Completion Criteria", st["h2"]))
            for m in data["milestones"]:
                due = f" (Due: {_esc(m['due_date'])})" if m.get("due_date") else ""
                story.append(Paragraph(f"<b>{_esc(m.get('title'))}</b>{due} — Criteria: {_esc(m.get('completion_criteria', ''))}", st["body"]))
        if data.get("actions"):
            story.append(Paragraph("Scheduled &amp; Planned Actions", st["h2"]))
            for a in data["actions"]:
                dt = f" [{_esc(a['scheduled_date'])}]" if a.get("scheduled_date") else " [Unscheduled]"
                story.append(Paragraph(f"&bull; {_esc(a.get('title'))}{dt} ({_esc(a.get('status', 'pending'))})", st["body"]))
        if data.get("measurements"):
            story.append(Paragraph("Measurements", st["h2"]))
            for item in data["measurements"]:
                story.append(Paragraph(_esc(item.get("metric_name")) + " — Baseline: " + _esc(item.get("baseline_value")) +
                    " | Current: " + _esc(item.get("current_value")) + " | Target: " + _esc(item.get("target_value")) +
                    " " + _esc(item.get("unit")), st["body"]))
        if data.get("notes"):
            story.append(Paragraph("Goal Notes", st["h2"]))
            for n in data["notes"]:
                story.append(Paragraph(_esc(n.get("content")), st["body"]))
        if data.get("research_records"):
            story.append(Paragraph("Referenced Research", st["h2"]))
            for r in data["research_records"]:
                story.append(Paragraph(f"<b>{_esc(r.get('query_text'))}</b>: {_esc(r.get('synthesis'))}", st["small"]))

    doc.build(story)
    pdf_bytes = buf.getvalue()
    sha = hashlib.sha256(pdf_bytes).hexdigest()
    filename = f"aneira_{export_type}_{str(data.get('goal_id', 'export'))[:8]}.pdf"
    return pdf_bytes, filename, sha
