import os
from flask import Flask, request, jsonify, send_from_directory
from google import genai

app = Flask(__name__, static_folder="static", static_url_path="")
client = genai.Client()  # reads GEMINI_API_KEY from Render's Environment

LANGS = {
    "en": "English", "hi": "Hindi", "gu": "Gujarati", "ta": "Tamil",
    "ml": "Malayalam", "te": "Telugu", "kn": "Kannada",
}

BASE = ("You are GharKendra, a friendly and knowledgeable AI assistant for Indian families. "
        "Answer any question clearly, practically and warmly. ")

TASKS = {
    "general": BASE,
    "bill": BASE + "Task: review hospital bill lines. Point out charges that look unusually high or unclear, "
                   "and suggest 3 questions to ask the hospital or insurer. Do not give medical advice or accuse anyone.",
    "debt": BASE + "Task: explain the user's debt plan in simple words and suggest one realistic step for this month.",
    "family": BASE + "Task: help plan a fair family care rota and suggest how to cover gaps.",
    "routine": BASE + "Task: suggest a home safety and maintenance schedule for the household.",
    "apartment": BASE + "Task: turn the issue into a polite complaint letter to the society committee.",
}

@app.route("/")
def index():
    return send_from_directory("static", "index.html")

@app.route("/api/ai", methods=["POST"])
def ai():
    body = request.get_json(silent=True) or {}
    task = body.get("task", "general")
    if task not in TASKS:
        task = "general"
    lang = LANGS.get(body.get("lang", "en"), "English")

    contents = []
    for m in (body.get("messages") or [])[-20:]:
        text = (m.get("text") or "").strip()
        if text:
            role = "model" if m.get("role") == "model" else "user"
            contents.append({"role": role, "parts": [{"text": text}]})

    if not contents or contents[-1]["role"] != "user":
        return jsonify({"error": "Please type something first."}), 400
    if sum(len(c["parts"][0]["text"]) for c in contents) > 8000:
        return jsonify({"error": "That is too long. Please shorten it."}), 400

    system = TASKS[task] + f" Always reply in {lang}."
    try:
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=contents,
            config={"system_instruction": system},
        )
        return jsonify({"reply": response.text})
    except Exception as e:
        print("AI error:", e)  # shows in Render > Logs
        return jsonify({"error": "The AI could not answer just now. Please try again in a minute."}), 500

if __name__ == "__main__":
    app.run(port=int(os.environ.get("PORT", 5000)))
