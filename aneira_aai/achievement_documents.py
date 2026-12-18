"""Member-owned achievement exports; no provider call or external data transfer."""
from io import BytesIO
from xml.sax.saxutils import escape
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer

def document_pdf(report, extra, records, kind):
    styles=getSampleStyleSheet()
    styles["Title"].textColor=colors.HexColor("#713A50")
    styles["Heading2"].textColor=colors.HexColor("#713A50")
    styles["BodyText"].fontSize=11
    styles["BodyText"].leading=15
    output=BytesIO()
    doc=SimpleDocTemplate(output,pagesize=letter,rightMargin=72,leftMargin=72,topMargin=72,bottomMargin=72,title="ANEIRA Achievement Center")
    story=[]
    def add(value,style="BodyText"):
        if value is None or value=="":return
        story.append(Paragraph(escape(str(value)).replace("\n","<br/>"),styles[style]))
        story.append(Spacer(1,5))
    add("ANEIRA Achievement Center","Title")
    add(report["title"],"Heading1")
    goal=report["goal"]
    plan=goal.get("achievement_plan") or {}
    if kind=="overview":
        add("Goal and intake","Heading2")
        add(extra.get("original_goal") or report["title"])
        add(goal.get("description"))
        add("Target date: "+str(goal.get("target_date") or "Not set"))
        for item in extra.get("answers",[]):add(item)
        add("Approved strategy","Heading2")
        add(plan.get("strategy"))
        for key,label in (("constraints","Requirements and limits"),("tips","Tips for success"),("resources","What you'll need"),("barriers","Potential obstacles"),("contingencies","Backup plan")):
            if plan.get(key):
                add(label,"Heading3")
                for item in plan[key]:add(item)
        add("Milestones and progress","Heading2")
        for m in report.get("milestones",[]):
            add(m["title"],"Heading3")
            add(m.get("due_date"))
            add(m.get("completion_criteria"))
            for a in m.get("actions",[]):
                add(a["title"]+" — "+("Completed" if a.get("done") else str(a.get("progress",0))+"%"))
        add("Measurements","Heading2")
        for m in report.get("metrics",[]):add(f'{m.get("name")}: {m.get("current")} / {m.get("target")} {m.get("unit","")}')
        add("Linked routines","Heading2")
        for r in extra.get("routines",[]):
            add(r["name"],"Heading3")
            for s in r.get("steps",[]):add(s)
        add("Updates and notes","Heading2")
        for item in extra.get("updates",[]):add(item.get("text"))
        for item in goal.get("member_notes",[]):add(item.get("text"))
    add("Saved research","Heading2")
    if not records:add("No research saved.")
    for record in records:
        add(record.get("request"),"Heading3")
        add(record.get("date"))
        data=record.get("report") or {}
        for s in data.get("sources",[])+data.get("grounded_discovery_leads",[]):
            add(s.get("title"),"Heading3")
            add(s.get("kind"))
            add(s.get("text"))
            add(s.get("url"))
        for limit in data.get("limitations",[]):add(limit)
    def footer(canvas,doc):
        canvas.setFillColor(colors.HexColor("#713A50"))
        canvas.setFont("Helvetica",9)
        canvas.drawString(72,42,"ANEIRA | Private achievement workspace")
        canvas.drawRightString(540,42,str(doc.page))
    doc.build(story,onFirstPage=footer,onLaterPages=footer)
    return output.getvalue()
