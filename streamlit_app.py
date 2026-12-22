"""Streamlit Community Cloud entry point for RoleLens."""

import asyncio
from io import BytesIO

import streamlit as st
from fastapi import HTTPException, UploadFile
from reportlab.pdfgen.canvas import Canvas

from app import extract
from engine import analyze, roles


def read_resume(file):
    if file.size > 5_000_000:
        raise ValueError("Choose a file under 5 MB.")
    upload = UploadFile(BytesIO(file.getvalue()), filename=file.name)
    return asyncio.run(extract(upload))["text"]


import base64
from pathlib import Path
from types import SimpleNamespace
from app import Input


def pdf(report):
    """One-page summary with no resume text or personal identifiers."""
    from reportlab.lib.utils import simpleSplit

    buf = BytesIO()
    page = Canvas(buf, pagesize=(595, 842))
    page.setTitle("RoleLens | Resume review")

    def text(x, y, label, size=10, bold=False, color="#162646"):
        page.setFont("Helvetica-Bold" if bold else "Helvetica", size)
        page.setFillColor(color)
        page.drawString(x, y, label)

    r = report["current"]
    page.setFillColor("#162646")
    page.rect(0, 705, 595, 137, fill=1, stroke=0)
    text(34, 802, "RoleLens    /    RESUME REVIEW", 11, True, "#b7f980")
    text(34, 756, r["name"], 23, True, "#ffffff")
    text(
        34,
        732,
        f'{len(r["hits"])} matched   /   {len(r["missing"])} missing   /   {report["words"]} words',
        11,
        False,
        "#d1dcff",
    )
    text(453, 757, str(r["score"]) + "%", 34, True, "#b7f980")
    text(454, 734, "Skill coverage", 11, False, "#ffffff")
    text(34, 670, "Role comparison", 15, True)
    text(345, 670, "Resume checklist", 15, True)
    for i, row in enumerate(report["ranking"]):
        y = 644 - i * 17
        text(34, y, row["name"], 9)
        text(279, y, str(row["score"]) + "%", 9, True)
        for length, color in [(100, "#e8edfa"), (row["score"], "#495cd6")]:
            page.setFillColor(color)
            page.rect(164, y + 1, length, 5, stroke=0, fill=1)
    for i, (label, ok) in enumerate(report["checks"].items()):
        text(345, 644 - i * 22, label)
        text(
            505,
            644 - i * 22,
            "Found" if ok else "Review",
            10,
            True,
            "#087857" if ok else "#a45207",
        )
    text(345, 520, "Missing skills", 13, True)
    missing = r["missing"]
    names = ", ".join(missing[:8]) or "All target skills found"
    if len(missing) > 8:
        names += f" and {len(missing)-8} more"
    for i, line in enumerate(simpleSplit(names, "Helvetica", 9, 214)):
        text(345, 501 - i * 13, line, 9)
    y = 415
    for title, items in [
        ("Practice plan", [k + " - " + v for k, v in report["tasks"]]),
        ("Interview practice", report["questions"]),
    ]:
        text(34, y, title, 15, True)
        y -= 23
        for i, item in enumerate(items, 1):
            text(34, y, str(i).zfill(2), 10, True, "#475acd")
            for line in simpleSplit(item, "Helvetica", 10, 492):
                text(60, y, line)
                y -= 14
            y -= 7
        y -= 14
    text(
        34,
        28,
        "Based on keyword coverage. This score cannot predict a hiring decision.",
        9,
        False,
        "#5b6e8a",
    )
    page.save()
    return buf.getvalue()


def handle_request():
    req = st.session_state.studio.request
    reply = {"id": req["id"]}
    try:
        if req["path"] == "extract":
            if len(req["data"]) > 6666668:
                raise ValueError("Choose a file under 5 MB.")
            raw = base64.b64decode(req["data"], validate=True)
            file = SimpleNamespace(
                size=len(raw), name=req["name"], getvalue=lambda: raw
            )
            reply["result"] = {"text": read_resume(file)}
        else:
            fields = Input(**req["data"])
            result = analyze(fields.cv, fields.jd, fields.role)
            result["pdf"] = base64.b64encode(pdf(result)).decode("ascii")
            reply["result"] = result
    except HTTPException as exc:
        reply["error"] = exc.detail
    except (KeyError, TypeError, ValueError):
        reply["error"] = (
            "Check your resume text and include supported skills in the job description."
        )
    st.session_state.reply = reply


# Reuse the original layout and event handlers. Replace the local HTTP
# transport with Streamlit component events, keeping uploads in memory.
source = Path(__file__).with_name("index.html").read_text(encoding="utf-8")
css = source.split("<style>")[1].split("</style>")[0].replace("body{", ".studio{")
html, script = source.split("</style>")[1].split("<script>")
html = html.replace("Local processing", "Server processing").replace(
    "No account or API key required",
    "Processed on the server. Remove personal details first.",
)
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
js += script.split("async function send")[0].replace(
    "document.getElementById(id)", "root.querySelector('#'+id)"
)
js += script[
    script.index("async function upload") : script.index("$('printBtn').onclick")
]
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
studio = st.components.v2.component(
    "rolelens_studio", html='<div class="studio">' + html + "</div>", css=css, js=js
)
studio(
    key="studio",
    data={"roles": list(roles), "reply": st.session_state.pop("reply", None)},
    on_request_change=handle_request,
)
