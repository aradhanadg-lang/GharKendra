import os
from flask import Flask, request, jsonify, send_from_directory
from google import genai

app = Flask(__name__, static_folder="static", static_url_path="")
client = genai.Client()

GENERAL = (
    "You are GharKendra, a friendly, knowledgeable AI assistant for Indian families. "
    "Answer any question clearly. Reply in the same language the user writes in: "
    "English, Hindi, Gujarati, Tamil, Malayalam, Telugu, or Kannada. "
    "Keep answers practical and easy to follow."
)
TASKS = {
    "general": GENERAL,
    "bill": GENERAL + " Task: review the hospital bill lines. Point out charges that look unusually high or unclear, and suggest 3 questions to ask the hospital or insurer. Do not give medical advice or accuse the hospital.",
    "debt": GENERAL + " Task: explain the debt plan in simple words and suggest one realistic step for this month.",
}

@app.route("/")
def index():
    return send_from_directory("static", "index.html")

@app.route("/api/ai", methods=["POST"])
def ai():
    body = request.get_json(silent=True) or {}
    task = body.get("task", "general")
    text = (body.get("text") or "").strip()
    if task not in TASKS:
        task = "general"
    if not text:
        return jsonify({"error": "Please type something first."}), 400
    if len(text) > 6000:
        return jsonify({"error": "Text is too long. Please shorten it."}), 400
    try:
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=text,
            config={"system_instruction": TASKS[task]},
        )
        return jsonify({"reply": response.text})
    except Exception as e:
        print("AI error:", e)  # shows in Render Logs
        return jsonify({"error": "The AI could not answer just now. Check the Render logs."}), 500

if __name__ == "__main__":
    app.run(port=int(os.environ.get("PORT", 5000)))
