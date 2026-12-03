import os
import sys
from flask import Flask, request, jsonify, send_from_directory
from google import genai
from google.genai import types

app = Flask(__name__, static_folder="static", static_url_path="")

GEMINI_API_KEY = (os.environ.get("GEMINI_API_KEY") or "").strip()
client = genai.Client(api_key=GEMINI_API_KEY) if GEMINI_API_KEY else None

LANGS = {
    "en": "English",
    "hi": "Hindi",
    "gu": "Gujarati",
    "ta": "Tamil",
    "ml": "Malayalam",
    "te": "Telugu",
    "kn": "Kannada",
}

BASE = (
    "You are Mitra, a friendly and knowledgeable AI assistant for Indian families "
    "inside GharKendra. Answer any question clearly, practically, and warmly. "
)

TASKS = {
    "general": BASE,
    "langlearn": BASE
    + "Task: help the user learn languages with clear script, phonetic pronunciation, "
    "brief grammar/usage notes, and practical daily examples.",
    "bill": BASE
    + "Task: review hospital bill lines or food/medicine authenticity checks. Point out charges or "
    "packaging signs that look unusually high or unclear, suggest practical verification steps, "
    "and recommend 3 questions to ask the hospital, insurer, or official authority. "
    "Do not give medical diagnosis or accuse anyone.",
    "debt": BASE
    + "Task: explain the user's debt or 6-jar money plan in simple words and suggest "
    "one realistic step for this month.",
    "family": BASE + "Task: help plan a fair family care rota and suggest how to cover gaps.",
    "routine": BASE + "Task: suggest a home safety and maintenance schedule for the household.",
    "apartment": BASE + "Task: turn the issue into a polite complaint letter to the society committee.",
}


@app.route("/")
def index():
    return send_from_directory("static", "index.html")


@app.route("/api/ai", methods=["POST"])
def ai():
    if not client:
        return (
            jsonify(
                {
                    "error": "GEMINI_API_KEY is not set in Render Environment variables.",
                }
            ),
            500,
        )

    body = request.get_json(silent=True) or {}
    task = body.get("task", "general")
    if task not in TASKS:
        task = "general"

    lang = LANGS.get(body.get("lang", "en"), "English")
    profile_ctx = (body.get("profile") or "").strip()

    contents = []
    for m in (body.get("messages") or [])[-20:]:
        text = (m.get("text") or "").strip()
        if text:
            role = "model" if m.get("role") == "model" else "user"
            contents.append(
                types.Content(
                    role=role,
                    parts=[types.Part.from_text(text=text)],
                )
            )

    if not contents or contents[-1].role != "user":
        return jsonify({"error": "Please type something first."}), 400
    if sum(len(p.text or "") for c in contents for p in (c.parts or [])) > 8000:
        return jsonify({"error": "That is too long. Please shorten it."}), 400

    system = TASKS[task] + f" Always reply in {lang}."
    if profile_ctx:
        system += f" Household context: {profile_ctx[:600]}."

    try:
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=contents,
            config=types.GenerateContentConfig(
                system_instruction=system,
            ),
        )
        reply_text = (response.text or "").strip()
        if not reply_text:
            return jsonify({"error": "Empty response returned by AI model."}), 502
        return jsonify({"reply": reply_text})
    except Exception as e:
        err_msg = str(e).strip() or e.__class__.__name__
        print("AI error:", err_msg, file=sys.stderr, flush=True)
        return (
            jsonify(
                {
                    "error": f"Server AI error: {err_msg[:220]}",
                }
            ),
            500,
        )


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))
