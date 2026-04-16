# 🥗 NutriLens — AI Food Recognition & Calorie Estimator

A complete end-to-end web application that uses deep learning (MobileNetV2)
to identify food from photos and provide detailed calorie + nutrition tracking.

---

## 📁 Folder Structure

```
food_calorie_app/
│
├── app.py                    ← Flask backend (main entry point)
├── train_model.py            ← Model training script (run on Colab/GPU)
├── requirements.txt          ← Python dependencies
├── .env.example              ← Environment variable template
│
├── model/
│   ├── __init__.py
│   ├── model_handler.py      ← MobileNetV2 inference + demo mode
│   └── food_model.h5         ← (Place trained model here after training)
│
├── data/
│   ├── __init__.py
│   ├── nutrition_db.py       ← 150+ foods: calories + macros per 100g
│   └── calorie_utils.py      ← BMR/TDEE, portion scaling, BMI logic
│
├── templates/
│   └── index.html            ← Single-page frontend
│
└── static/
    ├── css/
    │   └── style.css
    ├── js/
    │   └── app.js
    └── uploads/              ← Temporary image storage (auto-created)
```

---

## 🚀 How to Run (VS Code)

### Step 1 — Clone / Extract project
```bash
cd your-workspace
# Extract the zip or clone
```

### Step 2 — Create virtual environment
```bash
python -m venv venv

# Windows:
venv\Scripts\activate

# Mac/Linux:
source venv/bin/activate
```

### Step 3 — Install dependencies
```bash
pip install flask werkzeug numpy Pillow
```

> **Optional: Install TensorFlow for real model inference**
> ```bash
> # CPU (most common):
> pip install tensorflow-cpu
>
> # GPU (NVIDIA with CUDA):
> pip install tensorflow
> ```
>
> Without TensorFlow, the app runs in **Demo Mode** — it still works
> fully but predictions cycle through demo food items deterministically.

### Step 4 — Run the app
```bash
python app.py
```

Open in browser: **http://localhost:5000**

---

## 🧠 Model Training (Google Colab — GPU Recommended)

1. Open [Google Colab](https://colab.research.google.com)
2. Enable GPU: **Runtime → Change runtime type → GPU**
3. Upload `train_model.py`
4. Download Food-101 dataset (optional):
   ```python
   !wget http://data.vision.ee.ethz.ch/cvl/food-101.tar.gz
   !tar -xf food-101.tar.gz
   ```
5. Run training:
   ```bash
   !python train_model.py
   ```
6. Download `food_model.h5`
7. Place it in `food_calorie_app/model/`

---

## 🔬 System Flow

```
User uploads food image
        ↓
Flask receives image + user profile
        ↓
MobileNetV2 predicts food class (224×224 input)
        ↓
Label normalized → Nutrition DB lookup
        ↓
Calories calculated (PRIMARY) per portion
        ↓
Protein, Carbs, Fat, Fiber, Sugar, Sodium scaled
        ↓
Mifflin-St Jeor → BMR × Activity = Daily Requirement
        ↓
Session history updated → Remaining calories
        ↓
JSON response → Frontend renders dashboard
```

---

## 📊 Calorie Calculation

**Mifflin-St Jeor Equation:**

| | Formula |
|---|---|
| Men | BMR = 10W + 6.25H − 5A + 5 |
| Women | BMR = 10W + 6.25H − 5A − 161 |

| Activity Level | Factor |
|---|---|
| Sedentary | 1.2 |
| Light (1–3x/week) | 1.375 |
| Moderate (3–5x/week) | 1.55 |
| Active (6–7x/week) | 1.725 |

**Portion scaling:**
```
actual_calories = (calories_per_100g × portion_g) / 100
```

---

## 🌐 Deployment

### Render.com (Free)
1. Push to GitHub
2. Create new Web Service on render.com
3. Build command: `pip install -r requirements.txt`
4. Start command: `python app.py`
5. Add env var: `SECRET_KEY=your-secret-key`

### Railway.app
1. Connect GitHub repo
2. Set `PORT=5000`
3. Deploy

---

## 🔑 API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/` | Main UI |
| POST | `/api/predict` | Food prediction + calorie data |
| GET | `/api/history` | Session food history |
| POST | `/api/reset_session` | Clear today's log |

**POST /api/predict form fields:**
| Field | Type | Default | Description |
|-------|------|---------|-------------|
| `image` | file | required | Food photo (JPG/PNG/WEBP) |
| `portion` | float | 100 | Portion size in grams |
| `weight` | float | 70 | User weight (kg) |
| `height` | float | 170 | User height (cm) |
| `age` | int | 25 | User age |
| `gender` | string | male | male / female |
| `activity` | string | moderate | sedentary/light/moderate/active |

---

## ⚠️ Limitations

- Portion size is user-estimated
- Nutrition values are approximate averages
- Cooking methods affect actual calories
- Demo mode uses deterministic predictions (not real ML inference)
- Model accuracy depends on training data quality

---

## 🛠️ VS Code Tips

- Install **Python** extension
- Use the integrated terminal: `` Ctrl+` ``
- Set Python interpreter to your venv: `Ctrl+Shift+P` → "Python: Select Interpreter"
- Use **Live Server** or just run Flask directly
