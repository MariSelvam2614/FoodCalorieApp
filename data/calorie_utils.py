"""
Calorie tracking and user profile utilities.
"""
import math


ACTIVITY_FACTORS = {
    "sedentary": 1.2,
    "light": 1.375,
    "moderate": 1.55,
    "active": 1.725,
}


def calculate_bmr(weight_kg: float, height_cm: float, age: int, gender: str) -> float:
    """Mifflin-St Jeor Equation."""
    if gender.lower() in ("male", "m"):
        return 10 * weight_kg + 6.25 * height_cm - 5 * age + 5
    else:
        return 10 * weight_kg + 6.25 * height_cm - 5 * age - 161


def calculate_daily_calories(weight_kg: float, height_cm: float,
                              age: int, gender: str, activity: str) -> float:
    """TDEE = BMR × activity factor."""
    bmr = calculate_bmr(weight_kg, height_cm, age, gender)
    factor = ACTIVITY_FACTORS.get(activity.lower(), 1.2)
    return round(bmr * factor, 1)


def scale_nutrition(nutrition_per_100g: dict, portion_g: float) -> dict:
    """Scale nutrition values to actual portion."""
    return {
        key: round((val * portion_g) / 100, 1)
        for key, val in nutrition_per_100g.items()
    }


def get_calorie_status(daily_req: float, consumed: float) -> dict:
    """Compute remaining calories and status."""
    remaining = round(daily_req - consumed, 1)
    pct = round((consumed / daily_req) * 100, 1) if daily_req > 0 else 0
    if pct < 50:
        status = "under"
        status_label = "Under Budget"
        color = "#4ade80"
    elif pct < 85:
        status = "good"
        status_label = "On Track"
        color = "#60a5fa"
    elif pct < 100:
        status = "near"
        status_label = "Near Limit"
        color = "#fb923c"
    else:
        status = "over"
        status_label = "Exceeded"
        color = "#f87171"
    return {
        "remaining": remaining,
        "percent_consumed": min(pct, 100),
        "status": status,
        "status_label": status_label,
        "status_color": color,
    }


def bmi_category(weight_kg: float, height_cm: float) -> dict:
    """Calculate BMI and category."""
    h_m = height_cm / 100
    bmi = round(weight_kg / (h_m ** 2), 1)
    if bmi < 18.5:
        cat = "Underweight"
    elif bmi < 25:
        cat = "Normal"
    elif bmi < 30:
        cat = "Overweight"
    else:
        cat = "Obese"
    return {"bmi": bmi, "category": cat}
