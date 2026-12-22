"""Streamlit Community Cloud entry point for RoleLens."""
import asyncio
from io import BytesIO

import streamlit as st
from fastapi import HTTPException, UploadFile
from reportlab.pdfgen.canvas import Canvas

from app import extract
from engine import analyze, roles

SAMPLE = """Aarav Shah
Backend Developer • aarav@example.com

EDUCATION
BCA, 2027

PROJECTS
Event Portal
Built REST APIs with Python and FastAPI to manage registrations for 250 students.
Designed SQL queries in PostgreSQL for attendance reports.
Wrote 18 unit tests using pytest.

SKILLS
Python, Git, SQL, FastAPI, HTML, CSS, JavaScript"""


def read_resume(file):
    if file.size > 5_000_000:
        raise ValueError("Choose a file under 5 MB.")
    upload = UploadFile(BytesIO(file.getvalue()), filename=file.name)
    return asyncio.run(extract(upload))["text"]


def suggestions(report):
    current = report["current"]
    tasks = [f"Build and test a small feature using {skill}. Document the result."
             for skill in current["missing"][:3]]
    if not tasks:
        tasks.append("Connect your skills to specific project decisions.")
    if not report["checks"]["Measurable impact"]:
        tasks.append("Add a verified result, such as test count or time saved.")
    if not report["checks"]["Portfolio link"]:
        tasks.append("Link a project repository with a working example.")
    questions = [template.format(skill) for skill, template in zip(current["hits"], [
        "Where did you use {} in a project, and why?",
        "How did you debug an issue involving {}?",
        "Which alternative to {} did you consider?"
    ])]
    return tasks, questions + ["Walk through a project and explain one trade-off."]


def pdf(report):
    # Only include catalog terms and generated tips, never raw resume excerpts.
    from textwrap import wrap
    buf = BytesIO()
    page = Canvas(buf, pagesize=(595, 842))
    y = 790

    def line(text, size=11):
        nonlocal y
        for part in wrap(text, 78 if size == 11 else 49):
            if y < 55:
                page.showPage()
                y = 790
            page.setFillColorRGB(0.12, 0.20, 0.42)
            page.setFont("Helvetica-Bold" if size > 11 else "Helvetica", size)
            page.drawString(45, y, part)
            y -= size + 6

    r = report["current"]
    line("RoleLens  /  Resume review", 19)
    line(f'{r["name"]}  |  {r["score"]}% skill coverage', 15)
    line("Matched: " + (", ".join(r["hits"]) or "None"))
    line("Missing: " + (", ".join(r["missing"]) or "None"))
    tasks, questions = suggestions(report)
    for title, rows in [
        ("Resume checklist", [k + (" - Found" if v else " - Review") for k,v in report["checks"].items()]),
        ("Role comparison", [f'{x["name"]}  {x["score"]}%' for x in report["ranking"]]),
        ("Next steps", tasks), ("Interview practice", questions)
    ]:
        y -= 10
        line(title, 14)
        for row in rows:
            line(row)
    line("Keyword coverage does not predict hiring decisions.")
    page.save()
    return buf.getvalue()


import base64
from pathlib import Path
from types import SimpleNamespace
from app import Input


def handle_request():
    req = st.session_state.studio.request
    reply = {"id": req["id"]}
    try:
        if req["path"] == "extract":
            if len(req["data"]) > 6666668:
                raise ValueError("Choose a file under 5 MB.")
            raw = base64.b64decode(req["data"], validate=True)
            file = SimpleNamespace(size=len(raw), name=req["name"], getvalue=lambda: raw)
            reply["result"] = {"text": read_resume(file)}
        else:
            fields = Input(**req["data"])
            result = analyze(fields.cv, fields.jd, fields.role)
            result["pdf"] = base64.b64encode(pdf(result)).decode("ascii")
            reply["result"] = result
    except HTTPException as exc:
        reply["error"] = exc.detail
    except (KeyError, TypeError, ValueError):
        reply["error"] = "Check your resume text and include supported skills in the job description."
    st.session_state.reply = reply


# Reuse the original layout and event handlers. Replace the local HTTP
# transport with Streamlit component events, keeping uploads in memory.
source = Path(__file__).with_name("index.html").read_text(encoding="utf-8")
css = source.split("<style>")[1].split("</style>")[0].replace("body{", ".studio{")
html, script = source.split("</style>")[1].split("<script>")
html = html.replace("Local processing", "Server processing").replace(
    "No account or API key required", "Processed on the server. Remove personal details first.")
css += """
.studio{display:flow-root;color-scheme:light}
.grid>*{min-width:0}
@media(max-width:480px){.score{padding:14px;gap:10px}.dial{width:86px}.dial b{font-size:25px}.score h2{font-size:17px}.tag{font-size:9px}}
"""
js = """
export default function({parentElement, data, setTriggerValue}) {
 const root = parentElement.querySelector('.studio')
 if(root.receive){root.receive(data.reply);return}
 let pending
 root.receive = msg => {
   if(!pending || msg?.id !== pending.id)return
   let request=pending;pending=null
   clearTimeout(request.timer)
   if(msg.error)request.reject(Error(msg.error))
   else request.resolve(msg.result)
 }
 async function send(path,body){
   let req={path,id:crypto.randomUUID()}
   if(path==='extract'){
     let f=body.get('file')
     req.name=f.name
     req.data=await new Promise((resolve,reject)=>{
       let reader=new FileReader()
       reader.onload=()=>resolve(reader.result.split(',')[1])
       reader.onerror=()=>reject(Error('Could not read file.'))
       reader.readAsDataURL(f)
     })
   }else req.data=JSON.parse(body)
   return new Promise((resolve,reject)=>{
     if(pending){clearTimeout(pending.timer);pending.reject(Error('Request replaced.'))}
     pending={id:req.id,resolve,reject,timer:setTimeout(()=>reject(Error('Please retry.')),45000)}
     setTriggerValue('request',req)
   })
 }
"""
js += script.split("async function send")[0].replace("document.getElementById(id)", "root.querySelector('#'+id)")
js += script[script.index("async function upload"):script.index("$('printBtn').onclick")]
js += """
 $('printBtn').onclick=()=>{
   if(!report)return
   const a=document.createElement('a')
   a.href='data:application/pdf;base64,'+report.pdf
   a.download='RoleLens.pdf'
   a.click()
 }
 for(const name of [...data.roles,'Custom job'])role.add(new Option(name,name))
 loadDemo()
}
"""

st.set_page_config(page_title="RoleLens | Resume studio", page_icon="🔎", layout="wide")
st.html("""<style>
.stApp{background:#f3f5f9}
.stMainBlockContainer{padding:3.8rem 0 0;max-width:none}
</style>""")
studio = st.components.v2.component("rolelens_studio", html='<div class="studio">'+html+'</div>',
                                    css=css, js=js)
studio(key="studio", data={"roles": list(roles), "reply": st.session_state.pop("reply", None)},
       on_request_change=handle_request)
