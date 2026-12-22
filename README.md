# RoleLens | Resume studio

Compare English technical resumes with 12 preset roles or a custom job description.

## Features

- Review evidence for each skill and compare coverage across 12 roles.
- Turn gaps into practice tasks and prepare for interviews.
- Download a one-page Streamlit PDF with role comparisons and next steps. Raw resume lines stay out of the PDF.

## Streamlit Community Cloud

[Deploy RoleLens](https://share.streamlit.io/deploy?repository=rakeshpathak6370%2FRoleLens&branch=main&mainModule=streamlit_app.py) or select repository `rakeshpathak6370/RoleLens`, branch `main` and entry point `streamlit_app.py` in Community Cloud. Use Python 3.12. No API keys required.

For a local Streamlit session, run `python -m pip install -r requirements.txt` and then `python -m streamlit run streamlit_app.py`. Hosted files and text are processed on the server. Try the sample or remove personal details before uploading. The downloadable summary excludes raw excerpts.

The instructions below cover the original FastAPI interface.

## Windows setup

1. Install Python 3.12 (64-bit) with the Python launcher or Add Python to PATH.
2. Extract the ZIP to a writable folder. Double-click START.bat. Internet is needed to install packages the first time. Keep the console open.
3. Open http://127.0.0.1:8765 if your browser does not open. Don't open index.html directly. Press Ctrl+C in the console to stop.
4. To run tests from the extracted folder use .venv\Scripts\python.exe -m unittest

For manual setup in a Python 3.12 virtual environment, run python -m pip install -r requirements.txt then python app.py. The server listens only on this computer. Mobile layouts can be demonstrated with Chrome device mode on the laptop.

## 2-minute college demo

- Sample load hote hi Backend Developer ke liye 7/10 skills ka 70% score dikhega. Testing pe click karo. Resume mein pytest wali line dikhegi.
- Compare roles kholo. Role select karne par skills ki list aur score change honge.
- Custom job select karo aur paste karo "We need Python, SQL, Git and Docker". Analyze resume dabao. Sample mein 3/4 match honge, Docker missing dikhega.
- Action plan mein practice tasks aur interview questions dekho. Save PDF se print dialog mein Save as PDF choose karo. Report mein resume ki lines ho sakti hain, share karne se pehle check karo.
- Clear dabao, apna PDF upload karo aur extracted text check karo. Jo skills aati hain wahi add karo.

## Viva notes

**Data flow** — index.html handles JavaScript events and responsive styling. FastAPI in app.py receives files at /extract and text at /review. engine.py runs matching, checklist and ranking. The frontend renders JSON results. No external model or database is needed.

**Score kaise aata hai?** Har role ki predefined skills hain. Custom job mein supported skills regex se identify hoti hain. Score = round(100 × unique matched skills / unique target skills). Repeated keywords se extra marks nahi milte. Edit roles and aliases in engine.py to change the vocabulary.

**NLP kahan use hai?** TF-IDF frequent common words ko kam weight deta hai. Job text aur resume lines ko normalized number vectors mein convert karte hain. Unka dot product cosine similarity deta hai. Top three positive matches relevant lines ke roop mein dikhte hain. This ranking is separate from the percentage. Interview prompts are templates.

**Limitations** — Keyword mentions cannot prove experience. Negations, optional requirements, ambiguous words and unknown skills can mislead scoring. No employer ATS access or selection predictions. PDF must contain selectable text, up to 15 pages. DOCX tables may appear out of order. No OCR. File limit 5 MB, resume 40,000 characters and job description 12,000 characters. For local demo use trusted documents. No application-level resume history is saved.
