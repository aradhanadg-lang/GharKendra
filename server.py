import os
from flask import Flask, request, jsonify, send_from_directory
from google import genai

app = Flask(__name__, static_folder="static", static_url_path="")
client = genai.Client()  # reads GEMINI_API_KEY from the environment

TASKS = {
    "bill": (
        "You are a careful assistant helping an Indian middle-class family check a hospital bill. "
        "Read each line. Point out charges that look unusually high or unclear, and say why in simple words. "
        "Suggest 3 specific questions to ask the hospital or insurer. "
        "Do not give medical advice and do not say the hospital is cheating. "
        "Reply in plain text with short bullet points. Keep it under 200 words."
    ),
}

@app.route("/")
def index():
    return send_from_directory("static", "index.html")

@app.route("/api/ai", methods=["POST"])
def ai():
    body = request.get_json(silent=True) or {}
    task = body.get("task", "")
    text = (body.get("text") or "").strip()
    if task not in TASKS:
        return jsonify({"error": "Unknown task."}), 400
    if not text:
        return jsonify({"error": "Nothing to check."}), 400
    if len(text) > 6000:
        return jsonify({"error": "Text is too long. Paste fewer lines."}), 400
    try:
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=text,
            config={"system_instruction": TASKS[task]},
        )
        return jsonify({"reply": response.text})
    except Exception:
        return jsonify({"error": "The AI is busy right now. Please try again in a minute."}), 500

if __name__ == "__main__":
    app.run(port=int(os.environ.get("PORT", 5000)))