"""Keyword Extractor - Flask web app.
Upload a PDF / DOCX / TXT file (or paste text) and get the most important keywords.
"""
import io
import os
import re
from collections import Counter

from flask import Flask, jsonify, render_template, request
from docx import Document
from pypdf import PdfReader

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 10 * 1024 * 1024  # 10 MB upload limit

STOPWORDS = set("""
a about above after again against all also am an and any are as at be because been before being below
between both but by can could did do does doing down during each few for from further had has have having
he her here hers him his how i if in into is it its itself just me more most my no nor not now of off on
once only or other our ours out over own same she should so some such than that the their theirs them then
there these they this those through to too under until up very was we were what when where which while who
whom why will with would you your yours yourself may might must shall upon via per etc using use used uses
however therefore thus hence within without among across along around toward towards whether either neither
one two three first second new many much several often like make made get got given based
""".split())

TOKEN = re.compile(r"[a-z0-9][a-z0-9\-']*")


def extract_text(file_storage):
    """Read plain text out of an uploaded PDF, DOCX or TXT file."""
    name = (file_storage.filename or "").lower()
    data = file_storage.read()
    if name.endswith(".pdf"):
        reader = PdfReader(io.BytesIO(data))
        return "\n".join((page.extract_text() or "") for page in reader.pages)
    if name.endswith(".docx"):
        doc = Document(io.BytesIO(data))
        parts = [p.text for p in doc.paragraphs]
        for table in doc.tables:
            for row in table.rows:
                parts.extend(cell.text for cell in row.cells)
        return "\n".join(parts)
    if name.endswith(".txt"):
        return data.decode("utf-8", errors="ignore")
    raise ValueError("Unsupported file type. Please upload a PDF, DOCX or TXT file.")


def normalize(pairs, top_n):
    """Sort (keyword, raw_score) pairs and scale scores to 0-100."""
    pairs = sorted(pairs, key=lambda x: x[1], reverse=True)[:top_n]
    if not pairs:
        return []
    top = pairs[0][1] or 1
    return [{"keyword": k, "score": round(s / top * 100, 1)} for k, s in pairs]


def rake(text, top_n):
    """RAKE: finds multi-word key phrases by splitting text at stopwords."""
    phrases = []
    for sentence in re.split(r"[.!?,;:\n\t\r()\[\]{}\"“”]+", text.lower()):
        current = []
        for word in TOKEN.findall(sentence):
            if word in STOPWORDS or len(word) < 3 or word.isdigit():
                if current:
                    phrases.append(current)
                current = []
            else:
                current.append(word)
        if current:
            phrases.append(current)
    phrases = [p for p in phrases if len(p) <= 4]
    freq, degree = Counter(), Counter()
    for p in phrases:
        for w in p:
            freq[w] += 1
            degree[w] += len(p)
    scores = {}
    for p in phrases:
        scores[" ".join(p)] = sum(degree[w] / freq[w] for w in p)
    return normalize(list(scores.items()), top_n)


def frequency(text, top_n):
    """Most frequent single words after removing stopwords."""
    words = [w for w in TOKEN.findall(text.lower())
             if w not in STOPWORDS and len(w) > 2 and not w.isdigit()]
    return normalize(list(Counter(words).items()), top_n)


def ngrams(text, top_n):
    """Most frequent two- and three-word phrases that do not start/end with a stopword."""
    words = TOKEN.findall(text.lower())
    counts = Counter()
    for n in (2, 3):
        for i in range(len(words) - n + 1):
            chunk = words[i:i + n]
            if chunk[0] in STOPWORDS or chunk[-1] in STOPWORDS:
                continue
            if any(len(w) < 3 or w.isdigit() for w in chunk):
                continue
            counts[" ".join(chunk)] += 1
    repeated = [(k, v) for k, v in counts.items() if v > 1]
    return normalize(repeated, top_n)


METHODS = {"rake": rake, "frequency": frequency, "ngrams": ngrams}


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/extract", methods=["POST"])
def api_extract():
    method = request.form.get("method", "rake")
    try:
        top_n = max(5, min(int(request.form.get("top_n", 15)), 50))
    except ValueError:
        top_n = 15
    if method not in METHODS:
        return jsonify(error="Unknown method."), 400

    try:
        upload = request.files.get("file")
        if upload and upload.filename:
            text = extract_text(upload)
        else:
            text = request.form.get("text", "")
    except ValueError as err:
        return jsonify(error=str(err)), 400
    except Exception:
        return jsonify(error="Could not read this file. It may be corrupted or password protected."), 400

    text = text.strip()
    if len(text.split()) < 20:
        return jsonify(error="Not enough text found. Provide at least 20 words (scanned PDFs without text are not supported)."), 400

    keywords = METHODS[method](text, top_n)
    return jsonify(
        keywords=keywords,
        stats={"words": len(text.split()), "characters": len(text), "method": method},
    )


@app.errorhandler(413)
def too_large(_):
    return jsonify(error="File is too large. The limit is 10 MB."), 413


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=int(os.environ.get("PORT", 5000)), debug=True)
