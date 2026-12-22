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


def main():
    st.set_page_config(page_title="RoleLens | Resume studio", page_icon="🔎", layout="wide")
    s = st.session_state
    s.setdefault("cv", SAMPLE)
    s.setdefault("version", 0)
    s.setdefault("role", next(iter(roles)))
    s.setdefault("report", analyze(SAMPLE, "", next(iter(roles))))

    def invalidate():
        s.report = None

    def reset(sample):
        s.version += 1
        s.cv = SAMPLE if sample else ""
        s.role = next(iter(roles))
        s.jd = ""
        s.report = analyze(SAMPLE, "", s.role) if sample else None

    def load():
        file = s.get(f"file{s.version}")
        invalidate()
        s.cv = ""
        if file:
            try:
                s.cv = read_resume(file)
            except (HTTPException, ValueError) as exc:
                st.error(getattr(exc, "detail", str(exc)))

    st.title("RoleLens")
    st.caption("Compare your resume with six technical roles or a custom job description.")
    left, right = st.columns([2, 3], gap="large")
    with left:
        st.subheader("Your resume")
        a, b = st.columns(2)
        a.button("Load sample", on_click=reset, args=(True,))
        b.button("Clear", on_click=reset, args=(False,))
        st.caption("Uploaded files and text are processed on the server. Remove personal details first.")
        st.file_uploader("PDF, DOCX or TXT · 5 MB max", type=["pdf","docx","txt"],
                         key=f"file{s.version}", on_change=load)
        st.text_area("Resume text", key="cv", height=215, max_chars=40000, on_change=invalidate)
        st.selectbox("Target role", [*roles, "Custom job"], key="role", on_change=invalidate)
        if s.role == "Custom job":
            st.text_area("Job description", key="jd", max_chars=12000, on_change=invalidate)
        if st.button("Analyze resume", type="primary"):
            try:
                s.report = analyze(s.cv, s.get("jd", ""), s.role)
            except ValueError as exc:
                invalidate()
                st.error(str(exc))
    with right:
        result = s.report
        if not result:
            st.info("Check your resume text, choose a role and click Analyze resume.")
            return
        r = result["current"]
        st.subheader(r["name"])
        if s.cv == SAMPLE:
            st.caption("Sample resume")
        a, b, c = st.columns(3)
        a.metric("Skill match", f'{r["score"]}%')
        b.metric("Skills found", len(r["hits"]))
        c.metric("Skill gaps", len(r["missing"]))
        st.progress(r["score"])
        st.caption("Each recognized target skill counts once. This score cannot predict hiring decisions.")
        overview, compare, plan = st.tabs(["Overview", "Compare roles", "Action plan"])
        with overview:
            st.success("Matched · " + (", ".join(r["hits"]) or "None"))
            if r["missing"]:
                st.warning("Missing · " + ", ".join(r["missing"]))
            if r["hits"]:
                skill = st.selectbox("Find evidence in your resume", r["hits"])
                st.text(result["evidence"][skill])
            st.markdown("#### Resume checklist")
            for label, found in result["checks"].items():
                st.write(("✓ Found · " if found else "Review · ") + label)
            st.markdown("#### Relevant resume lines")
            for excerpt in result["excerpts"] or ["No shared terms found."]:
                st.text(excerpt)
        with compare:
            for row in result["ranking"]:
                st.progress(row["score"], text=f'{row["name"]} · {row["score"]}%')
        with plan:
            for title, steps in zip(["Next steps", "Interview practice"], suggestions(result)):
                st.markdown("#### " + title)
                for step in steps:
                    st.write("• " + step)
        st.download_button("Download PDF summary", pdf(result), "RoleLens.pdf", "application/pdf")


if __name__ == "__main__":
    main()
