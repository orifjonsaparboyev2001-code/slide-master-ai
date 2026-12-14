import os, json, re, tempfile, uuid
import requests
from pathlib import Path
from typing import Optional
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from dotenv import load_dotenv
from openai import OpenAI
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from reportlab.lib.pagesizes import landscape, A4
from reportlab.pdfgen import canvas
from reportlab.lib.colors import HexColor, white

load_dotenv()
app = FastAPI(title="SLIDE MASTER AI")
OUT = Path("generated")
OUT.mkdir(exist_ok=True)
app.mount("/static", StaticFiles(directory="static"), name="static")

class SlideRequest(BaseModel):
    topic: str = Field(min_length=2, max_length=250)
    count: int = Field(default=10, ge=3, le=30)
    language: str = "Uzbek"
    audience: str = "Maktab o‘quvchilari"
    style: str = "modern"
    mode: str = "ai"  # ai or template
    format: str = "pptx" # pptx or pdf

def fallback_content(topic, count, language, audience):
    slides = [
      ("Mavzuga kirish", f"{topic} mavzusi va uning ahamiyati haqida qisqacha kirish."),
      ("Asosiy tushunchalar", f"{topic} bo‘yicha eng muhim atamalar va tushunchalar."),
      ("Asosiy qoidalar", "Mavzuning asosiy qoidalari va ularni qo‘llash shartlari."),
      ("Misollar", "Mavzuga oid sodda misol va uning bosqichma-bosqich izohi."),
      ("Amaliy qo‘llanish", "Bilimlarni hayotiy yoki fanlararo vaziyatlarda qo‘llash."),
      ("Mustahkamlash", "O‘quvchilar uchun qisqa savollar va topshiriqlar."),
      ("Xulosa", "Mavzuning eng muhim fikrlarini umumlashtirish.")
    ]
    result=[]
    for i in range(count):
        title, body = slides[i % len(slides)]
        result.append({"title": title if i < len(slides) else f"{title} — {i+1}",
                       "bullets": [body, f"Mavzu: {topic}", f"Auditoriya: {audience}"],
                       "speaker_notes": "O‘qituvchi ushbu slayd mazmunini misollar bilan tushuntiradi."})
    return result

def make_content(req):
    key=os.getenv("OPENAI_API_KEY")
    if req.mode != "ai" or not key:
        return fallback_content(req.topic, req.count, req.language, req.audience)
    client=OpenAI(api_key=key)
    prompt=f"""Create a scientifically accurate educational presentation in {req.language}.
Topic: {req.topic}
Audience: {req.audience}
Create exactly {req.count} slides. Return ONLY valid JSON:
{{"slides":[{{"title":"short title","bullets":["fact 1","fact 2","fact 3"],"speaker_notes":"brief presenter explanation"}}]}}
Use accurate definitions, formulas or dates only when relevant. Do not invent facts.
Make explanations age-appropriate and concise. Include examples and a recap or questions near the end."""
    try:
        response=client.chat.completions.create(
            model=os.getenv("OPENAI_MODEL","gpt-4o-mini"),
            messages=[{"role":"system","content":"You create accurate, clear educational slide content."},
                      {"role":"user","content":prompt}],
            response_format={"type":"json_object"},
            temperature=0.4
        )
        data=json.loads(response.choices[0].message.content)
        slides=data.get("slides",[])
        if len(slides) < req.count:
            slides += fallback_content(req.topic, req.count-len(slides), req.language, req.audience)
        return slides[:req.count]
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"AI kontent yaratishda xatolik: {str(e)[:250]}")

def create_pptx(req, slides, path):
    prs=Presentation()
    prs.slide_width= Inches(13.333)
    prs.slide_height= Inches(7.5)
    blank=prs.slide_layouts[6]
    for idx,item in enumerate(slides):
        slide=prs.slides.add_slide(blank)
        bg=slide.background.fill
        bg.solid()
        bg.fore_color.rgb=RGBColor(12, 26, 54) if idx%2==0 else RGBColor(24, 39, 75)
        # accent stripe
        shape=slide.shapes.add_shape(1, Inches(0), Inches(0), Inches(.16), Inches(7.5))
        shape.fill.solid(); shape.fill.fore_color.rgb=RGBColor(0,190,190); shape.line.fill.background()
        title=slide.shapes.add_textbox(Inches(.7), Inches(.55), Inches(11.8), Inches(1.0))
        tf=title.text_frame; tf.clear()
        p=tf.paragraphs[0]; p.text=item.get("title","Slayd")
        p.font.size=Pt(30); p.font.bold=True; p.font.color.rgb=RGBColor(255,255,255)
        body=slide.shapes.add_textbox(Inches(.9), Inches(1.9), Inches(11.3), Inches(4.7))
        tf=body.text_frame; tf.word_wrap=True
        for j,b in enumerate(item.get("bullets",[])[:5]):
            p=tf.paragraphs[0] if j==0 else tf.add_paragraph()
            p.text="•  "+str(b); p.font.size=Pt(22); p.font.color.rgb=RGBColor(226,236,248)
            p.space_after=Pt(18)
        footer=slide.shapes.add_textbox(Inches(.8), Inches(7.0), Inches(11.5), Inches(.25))
        p=footer.text_frame.paragraphs[0]; p.text=f"{req.topic}  |  {idx+1}/{len(slides)}"
        p.font.size=Pt(10); p.font.color.rgb=RGBColor(150,175,205)
    prs.save(path)

def create_pdf(req, slides, path):
    page=landscape(A4); w,h=page
    c=canvas.Canvas(str(path), pagesize=page)
    for idx,item in enumerate(slides):
        c.setFillColor(HexColor("#0C1A36" if idx%2==0 else "#18274B")); c.rect(0,0,w,h,fill=1,stroke=0)
        c.setFillColor(HexColor("#00BEBE")); c.rect(0,0,12,h,fill=1,stroke=0)
        c.setFillColor(white); c.setFont("Helvetica-Bold",25)
        c.drawString(48,h-65,str(item.get("title","Slide"))[:90])
        y=h-120
        c.setFont("Helvetica",16)
        for b in item.get("bullets",[])[:6]:
            words=str(b).split()
            lines=[]; line=""
            for word in words:
                if len(line+" "+word)>78:
                    lines.append(line); line=word
                else: line=(line+" "+word).strip()
            if line: lines.append(line)
            for line in lines:
                c.drawString(58,y,"• "+line[:110]); y-=24
            y-=12
        c.setFont("Helvetica",9); c.setFillColor(HexColor("#AABBD0"))
        c.drawString(48,22,f"{req.topic} | {idx+1}/{len(slides)}")
        c.showPage()
    c.save()

def generate(req):
    slides=make_content(req)
    ext=req.format.lower()
    if ext not in ("pptx","pdf"): raise HTTPException(400,"Format pptx yoki pdf bo‘lishi kerak")
    file_id=uuid.uuid4().hex[:12]
    path=OUT/f"{file_id}.{ext}"
    if ext=="pptx": create_pptx(req,slides,path)
    else: create_pdf(req,slides,path)
    return path

@app.get("/", response_class=HTMLResponse)
def home():
    return Path("static/index.html").read_text(encoding="utf-8")

@app.get("/health")
def health(): return {"ok":True,"service":"SLIDE MASTER AI"}

@app.post("/api/generate")
def api_generate(req: SlideRequest):
    path=generate(req)
    return {"download_url":f"/api/download/{path.name}","filename":path.name}

@app.get("/api/download/{filename}")
def download(filename: str):
    if not re.fullmatch(r"[a-f0-9]{12}\.(pptx|pdf)",filename):
        raise HTTPException(404,"Fayl topilmadi")
    path=OUT/filename
    if not path.exists(): raise HTTPException(404,"Fayl topilmadi")
    return FileResponse(path, filename=filename)
