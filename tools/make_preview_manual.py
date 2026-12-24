#!/usr/bin/env python3
"""Build the preview user guide from the adjacent Markdown source."""
from pathlib import Path
import html
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.units import mm
from r2_version import VERSION

root=Path(__file__).resolve().parent.parent
pdfmetrics.registerFont(TTFont('DVS','/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'))
pdfmetrics.registerFont(TTFont('DVSB','/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'))
styles=getSampleStyleSheet()
body=ParagraphStyle('text',parent=styles['BodyText'],fontName='DVS',fontSize=10.8,leading=16,spaceAfter=8)
head=ParagraphStyle('heading',parent=body,fontName='DVSB',fontSize=16,leading=22,spaceBefore=12,spaceAfter=8,keepWithNext=True)
title=ParagraphStyle('title2',parent=head,fontSize=23,leading=29)
text=(root/'VORSCHAU.md').read_text(encoding='utf8')
story=[]
for block in text.strip().split('\n\n'):
    lines=block.splitlines();t=' '.join(x.strip() for x in lines)
    t=html.escape(t).replace('**','<b>',1).replace('**','</b>',1) if t.count('**')==2 else html.escape(t)
    t=t.replace('`','')
    if t.startswith('# '):
        story.append(Paragraph(t[2:],title))
        story.append(Paragraph('Version: '+VERSION,body))
    elif t.startswith('## '):story.append(Paragraph(t[3:],head))
    else:story.append(Paragraph(t,body))
SimpleDocTemplate(str(root/'docs'/'handbuecher'/'VORSCHAU.pdf'),pagesize=A4,leftMargin=20*mm,rightMargin=20*mm,topMargin=18*mm,bottomMargin=18*mm,title='3D-Vorschauen – Bedienung').build(story)
