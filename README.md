# Keyword Extractor

Flask web app that extracts keywords and key phrases from PDF, DOCX and TXT files (or pasted text).

## Run locally
1. Install Python 3.10+ from https://www.python.org/downloads (tick "Add Python to PATH").
2. Open a terminal inside this folder.
3. Create a virtual environment:
   - Windows: `python -m venv venv` then `venv\Scripts\activate`
   - Mac/Linux: `python3 -m venv venv` then `source venv/bin/activate`
4. Install packages: `pip install -r requirements.txt`
5. Start: `python app.py`
6. Open http://127.0.0.1:5000

## Deploy for everyone (Render.com, free)
1. Create a GitHub account and a new repository. Upload all files in this folder.
2. Create a Render account at https://render.com and sign in with GitHub.
3. New > Web Service > choose your repository.
4. Build command: `pip install -r requirements.txt`
5. Start command: `gunicorn app:app`
6. Choose the Free plan and click Create. You get a public link like https://your-app.onrender.com
