"""ANEIRA vector-typography professional PDF print studio.

Every card is retrieved server-side from the requesting member's own Vault.
No private Identity Ledger, calibration inputs, or journal data enters exports.
"""
from __future__ import annotations
from io import BytesIO
from pathlib import Path
from reportlab.pdfgen import canvas
from reportlab.lib.colors import HexColor, Color
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Paragraph
from reportlab.lib.styles import ParagraphStyle
from xml.sax.saxutils import escape

INCH=72
SIZES={"pocket":(2,3.5),"collector":(2.5,3.5),
       "desk":(3,5),"statement":(8.5,11)}
FONTS=Path(__file__).resolve().parent/"luxury_ui"/"fonts"


def register_fonts():
    for name,file in (("ANEIRA-Playfair","playfair-display.ttf"),
                      ("ANEIRA-Inter","inter.ttf")):
        if name not in pdfmetrics.getRegisteredFontNames():
            pdfmetrics.registerFont(TTFont(name,str(FONTS/file)))


def _card(c,box,text,card_type,ink_saver=False):
    x,y,w,h=box
    if ink_saver:
        c.setFillColor(HexColor("#FFFFFF"));c.rect(x,y,w,h,fill=1,stroke=0)
        ink=HexColor("#263C32");rim=HexColor("#9B7439")
    else:
        ink=HexColor("#FFF8EA");rim=HexColor("#E1C68A")
        # Layered metallic and dark gradients using independent translucent
        # overlapping vector shapes (no upscaled low-resolution rasters).
        base=("#153C31" if card_type!="standard" else "#30203E")
        c.setFillColor(HexColor(base));c.rect(x,y,w,h,fill=1,stroke=0)
        for i in range(16):
            c.setFillColor(Color(.31+i*.008,.47+i*.006,.39+i*.004,alpha=.045))
            c.roundRect(x+w*.04+i*.35,y+h*.53+i*.28,
                        max(1,w*.90-i*.70),max(1,h*.40-i*.55),
                        max(1,w*.07),stroke=0,fill=1)
        c.setFillColor(Color(.95,.83,.59,alpha=.09))
        c.circle(x+w*.82,y+h*.81,min(w,h)*.24,stroke=0,fill=1)
    margin=min(w*.075,19)
    c.setStrokeColor(rim);c.setLineWidth(.9)
    c.roundRect(x+margin,y+margin,w-2*margin,h-2*margin,9,fill=0,stroke=1)
    c.setLineWidth(.35)
    c.roundRect(x+margin+4,y+margin+4,w-2*(margin+4),h-2*(margin+4),7,fill=0,stroke=1)
    c.setFillColor(rim);c.setFont("ANEIRA-Inter",min(10,max(7,w*.045)))
    c.drawCentredString(x+w/2,y+h*.82,"A N E I R A")
    max_width=w-2*(margin+10)
    max_height=h*.55
    size=min(23,max(10,w*.12))
    content=escape(str(text))
    while size>=8:
        style=ParagraphStyle("a",fontName="ANEIRA-Playfair",fontSize=size,
                leading=size*1.27,alignment=1,textColor=ink,spaceAfter=0)
        paragraph=Paragraph(content,style)
        pw,ph=paragraph.wrap(max_width,max_height)
        if ph<=max_height:break
        size-=.6
    if ph>max_height:
        raise ValueError("Statement is too long for selected card size.")
    paragraph.drawOn(c,x+(w-max_width)/2,y+(h-ph)/2)
    c.setFillColor(rim);c.setFont("ANEIRA-Inter",7)
    c.drawCentredString(x+w/2,y+h*.13,card_type.upper())


def render_pdf(cards,format_name="collector",theme="botanical",title="",ink_saver=False):
    if format_name not in SIZES:raise ValueError("Unknown print size.")
    register_fonts()
    w_in,h_in=SIZES[format_name]
    page_w,page_h=8.5*INCH,11*INCH
    card_w,card_h=w_in*INCH,h_in*INCH
    if format_name=="statement":
        # Statement card uses a full US Letter page and a vector border.
        cols,rows,margin_x,margin_y=1,1,0,0
    else:
        margin_x=margin_y=.3*INCH
        gap=.13*INCH
        cols=max(1,int((page_w-2*margin_x+gap)//(card_w+gap)))
        rows=max(1,int((page_h-2*margin_y+gap)//(card_h+gap)))
    gap_x=(page_w-2*margin_x-cols*card_w)/max(1,cols-1) if cols>1 else 0
    gap_y=(page_h-2*margin_y-rows*card_h)/max(1,rows-1) if rows>1 else 0
    output=BytesIO();c=canvas.Canvas(output,pagesize=(page_w,page_h),pageCompression=1)
    c.setTitle(("ANEIRA · "+title.strip())[:128] if title else "ANEIRA · Personal Affirmation Collection")
    per_page=cols*rows
    for i,card in enumerate(cards):
        if i and i%per_page==0:c.showPage()
        slot=i%per_page;col=slot%cols;row=slot//cols
        x=margin_x+col*(card_w+gap_x)
        y=page_h-margin_y-(row+1)*card_h-row*gap_y
        kind=card.get("type",card.get("card_type","reality"))
        if theme=="amethyst" and kind!="standard":kind="standard"
        _card(c,(x,y,card_w,card_h),card["text"],kind,ink_saver)
        if format_name!="statement":
            c.setStrokeColor(HexColor("#B6A27F"));c.setLineWidth(.25)
            for cx,cy,dx,dy in ((x,y,-1,-1),(x+card_w,y,1,-1),
                                (x,y+card_h,-1,1),(x+card_w,y+card_h,1,1)):
                c.line(cx+dx*6,cy,cx+dx*2,cy)
                c.line(cx,cy+dy*6,cx,cy+dy*2)
    c.save()
    return output.getvalue()
