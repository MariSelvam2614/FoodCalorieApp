"""
Food Recognition & Calorie Estimation — Flask Backend
Powered by Claude Vision API for accurate food identification.
"""
import os
import sys
import json
import uuid
import logging
from pathlib import Path
from flask import Flask, request, jsonify, render_template, session
from werkzeug.utils import secure_filename

BASE_DIR = Path(__file__).parent
sys.path.insert(0, str(BASE_DIR))

from data.nutrition_db import lookup_nutrition
from data.calorie_utils import (
    calculate_daily_calories, scale_nutrition, get_calorie_status, bmi_category,
)
from model.model_handler import predict_food

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "food-cal-secret-2024")
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024 * 1024

UPLOAD_FOLDER = BASE_DIR / "static" / "uploads"
UPLOAD_FOLDER.mkdir(parents=True, exist_ok=True)
ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "webp", "gif", "bmp"}

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS

def get_session_history():
    return session.get("food_history", [])

def add_to_history(entry):
    history = get_session_history()
    history.append(entry)
    session["food_history"] = history
    session.modified = True


@app.route("/")
def index():
    api_configured = bool(os.environ.get("ANTHROPIC_API_KEY", ""))
    return render_template("index.html", api_configured=api_configured)


@app.route("/api/set_api_key", methods=["POST"])
def set_api_key():
    """Allow user to set their API key via the UI (stored in session only)."""
    data = request.get_json()
    key = (data or {}).get("api_key", "").strip()
    if key and key.startswith("sk-ant-"):
        session["anthropic_api_key"] = key
        os.environ["ANTHROPIC_API_KEY"] = key
        return jsonify({"success": True, "message": "API key set successfully"})
    return jsonify({"success": False, "message": "Invalid API key format"}), 400


@app.route("/api/predict", methods=["POST"])
def predict():
    # Check for session-stored API key
    session_key = session.get("anthropic_api_key", "")
    if session_key and not os.environ.get("ANTHROPIC_API_KEY"):
        os.environ["ANTHROPIC_API_KEY"] = session_key

    if "image" not in request.files:
        return jsonify({"error": "No image provided"}), 400
    file = request.files["image"]
    if not file or file.filename == "":
        return jsonify({"error": "Empty file"}), 400
    if not allowed_file(file.filename):
        return jsonify({"error": "Unsupported file type"}), 400

    fname = f"{uuid.uuid4().hex}_{secure_filename(file.filename)}"
    save_path = UPLOAD_FOLDER / fname
    file.save(str(save_path))

    try:
        weight   = float(request.form.get("weight", 70))
        height   = float(request.form.get("height", 170))
        age      = int(request.form.get("age", 25))
        gender   = request.form.get("gender", "male")
        activity = request.form.get("activity", "moderate")
        portion_g = float(request.form.get("portion", 100))
    except (ValueError, TypeError) as e:
        save_path.unlink(missing_ok=True)
        return jsonify({"error": f"Invalid profile data: {e}"}), 400

    # ── Model inference ──
    pred = predict_food(str(save_path))

    # ── Not food? ──
    if not pred.get("success") and pred.get("error") == "not_food":
        save_path.unlink(missing_ok=True)
        return jsonify({"error": "not_food", "message": "No food detected in the image. Please upload a food photo."}), 422

    food_label   = pred["top_prediction"]
    confidence   = pred["confidence"]
    display_name = pred.get("display_name", food_label.replace("_", " ").title())
    description  = pred.get("description", "")
    cuisine_type = pred.get("cuisine_type", "")
    powered_by_ai = pred.get("powered_by_ai", False)

    nutrition_100g, canonical_name, found = lookup_nutrition(food_label)
    nutrition_portion = scale_nutrition(nutrition_100g, portion_g)
    daily_req = calculate_daily_calories(weight, height, age, gender, activity)

    add_to_history({
        "food": display_name or canonical_name,
        "label": canonical_name,
        "calories": nutrition_portion["calories"],
        "portion": portion_g,
    })
    history = get_session_history()
    total_consumed = round(sum(h["calories"] for h in history), 1)
    cal_status = get_calorie_status(daily_req, total_consumed)
    bmi_info   = bmi_category(weight, height)

    try:
        save_path.unlink()
    except Exception:
        pass

    return jsonify({
        "food": {
            "name": display_name or canonical_name.replace("_", " ").title(),
            "raw_label": food_label,
            "canonical": canonical_name,
            "confidence": round(confidence * 100, 1),
            "description": description,
            "cuisine_type": cuisine_type,
            "found_in_db": found,
            "model": pred.get("model", "Claude Vision"),
            "powered_by_ai": powered_by_ai,
            "top5": [
                {
                    "name": t.get("display_name", t["label"].replace("_", " ").title()),
                    "label": t["label"],
                    "confidence": round(t["confidence"] * 100, 1),
                }
                for t in pred.get("top5", [])
            ],
        },
        "calories": {
            "per_100g": nutrition_100g["calories"],
            "total":    nutrition_portion["calories"],
            "portion_g": portion_g,
        },
        "nutrition": {
            "protein": nutrition_portion["protein"],
            "carbs":   nutrition_portion["carbs"],
            "fat":     nutrition_portion["fat"],
            "fiber":   nutrition_portion.get("fiber", 0),
            "sugar":   nutrition_portion.get("sugar", 0),
            "sodium":  nutrition_portion.get("sodium", 0),
        },
        "user_profile": {
            "weight": weight, "height": height, "age": age,
            "gender": gender.capitalize(), "activity": activity.capitalize(),
            "bmi": bmi_info["bmi"], "bmi_category": bmi_info["category"],
        },
        "dashboard": {
            "daily_requirement": daily_req,
            "consumed":  total_consumed,
            "remaining": cal_status["remaining"],
            "percent":   cal_status["percent_consumed"],
            "status":    cal_status["status"],
            "status_label": cal_status["status_label"],
            "status_color": cal_status["status_color"],
            "history": history[-10:],
        },
    })


@app.route("/api/reset_session", methods=["POST"])
def reset_session():
    session.pop("food_history", None)
    return jsonify({"message": "Session reset"})


@app.route("/api/history", methods=["GET"])
def history():
    h = get_session_history()
    total = round(sum(item["calories"] for item in h), 1)
    return jsonify({"history": h, "total_consumed": total})


@app.route("/api/status", methods=["GET"])
def status():
    has_key = bool(os.environ.get("ANTHROPIC_API_KEY") or session.get("anthropic_api_key"))
    return jsonify({"api_configured": has_key, "mode": "Claude Vision AI" if has_key else "Fallback mode"})


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(debug=True, host="0.0.0.0", port=port)
