/* ══════════════════════════════════════════════
   NutriLens — Frontend JS
   Claude Vision API powered food recognition
══════════════════════════════════════════════ */

const FOOD_EMOJIS = {
  pizza:"🍕",hamburger:"🍔",sushi:"🍱",biryani:"🍛",dosa:"🫓",
  masala_dosa:"🫓",idli:"🥞",samosa:"🥟",chicken_curry:"🍗",
  butter_chicken:"🍗",paneer:"🧀",paneer_butter_masala:"🧀",
  palak_paneer:"🥬",ice_cream:"🍦",cheesecake:"🍰",chocolate_cake:"🎂",
  caesar_salad:"🥗",greek_salad:"🥗",french_fries:"🍟",tacos:"🌮",
  ramen:"🍜",pasta:"🍝",spaghetti_bolognese:"🍝",naan:"🫓",roti:"🫓",
  chapati:"🫓",paratha:"🫓",waffles:"🧇",pancakes:"🥞",donuts:"🍩",
  cup_cakes:"🧁",spring_rolls:"🥟",dumplings:"🥟",gyoza:"🥟",
  fried_rice:"🍚",pad_thai:"🍜",pho:"🍜",steak:"🥩",
  grilled_salmon:"🐟",chicken_wings:"🍗",nachos:"🧀",guacamole:"🥑",
  hummus:"🫘",dal_makhani:"🍲",dal_tadka:"🍲",tikka_masala:"🍗",
  tandoori_chicken:"🍗",seekh_kebab:"🍢",vada:"🍩",vada_pav:"🥪",
  pav_bhaji:"🍛",jalebi:"🍬",gulab_jamun:"🍡",halwa:"🍮",
  rasmalai:"🍮",kulfi:"🍦",dhokla:"🟡",poha:"🌾",upma:"🍚",
  uttapam:"🥞",khichdi:"🍲",pulao:"🍚",raita:"🥛",sambar:"🥣",
  rasam:"🥣",chana_masala:"🫘",korma:"🍲",vindaloo:"🌶️",pakora:"🧆",
  default:"🍽️"
};

function getFoodEmoji(label) {
  if (FOOD_EMOJIS[label]) return FOOD_EMOJIS[label];
  for (const [key, emoji] of Object.entries(FOOD_EMOJIS)) {
    if (label.includes(key) || key.includes(label)) return emoji;
  }
  return FOOD_EMOJIS.default;
}

let selectedPortion = 100;
let currentData = null;

const dropZone    = document.getElementById("dropZone");
const dropInner   = document.getElementById("dropInner");
const imageInput  = document.getElementById("imageInput");
const previewImg  = document.getElementById("previewImg");
const analyzeBtn  = document.getElementById("analyzeBtn");
const emptyState  = document.getElementById("emptyState");
const loadingState= document.getElementById("loadingState");
const resultContent = document.getElementById("resultContent");

// ── Check AI status on load ──
async function checkAiStatus() {
  try {
    const res = await fetch("/api/status");
    const d = await res.json();
    const dot  = document.getElementById("aiDot");
    const text = document.getElementById("aiStatusText");
    const banner = document.getElementById("apiBanner");
    if (d.api_configured) {
      dot.className = "ai-dot green";
      text.textContent = "Claude Vision AI active";
      banner.classList.add("hidden");
    } else {
      dot.className = "ai-dot orange";
      text.textContent = "Fallback mode";
      banner.classList.remove("hidden");
    }
  } catch(e) {
    document.getElementById("aiStatusText").textContent = "Offline";
  }
}
checkAiStatus();

// ── Set API key ──
async function setApiKey() {
  const key = document.getElementById("apiKeyInput").value.trim();
  if (!key) { showToast("Please enter your API key"); return; }
  try {
    const res = await fetch("/api/set_api_key", {
      method: "POST",
      headers: {"Content-Type":"application/json"},
      body: JSON.stringify({api_key: key})
    });
    const d = await res.json();
    if (d.success) {
      showToast("✅ API key saved! Claude Vision is now active.");
      document.getElementById("apiKeyInput").value = "";
      checkAiStatus();
    } else {
      showToast("❌ " + d.message);
    }
  } catch(e) {
    showToast("❌ Could not save key: " + e.message);
  }
}

// ── Tab navigation ──
function showTab(name) {
  document.querySelectorAll(".tab-section").forEach(s => s.classList.remove("active"));
  document.querySelectorAll(".nav-btn").forEach(b => b.classList.remove("active"));
  document.getElementById(`tab-${name}`).classList.add("active");
  const idx = ["scan","history","profile"].indexOf(name);
  document.querySelectorAll(".nav-btn")[idx]?.classList.add("active");
  if (name === "history") loadHistory();
  if (name === "profile") loadProfile();
}

// ── Drop Zone ──
dropZone.addEventListener("click", () => imageInput.click());
dropZone.addEventListener("dragover", e => { e.preventDefault(); dropZone.classList.add("drag-over"); });
dropZone.addEventListener("dragleave", () => dropZone.classList.remove("drag-over"));
dropZone.addEventListener("drop", e => {
  e.preventDefault(); dropZone.classList.remove("drag-over");
  const file = e.dataTransfer.files[0];
  if (file) handleFile(file);
});
imageInput.addEventListener("change", e => { if (e.target.files[0]) handleFile(e.target.files[0]); });

function handleFile(file) {
  if (!file.type.startsWith("image/")) { showToast("Please upload an image file"); return; }
  previewImg.src = URL.createObjectURL(file);
  previewImg.classList.remove("hidden");
  dropInner.classList.add("hidden");
  analyzeBtn.disabled = false;
}

// ── Portion selection ──
document.querySelectorAll(".portion-btn").forEach(btn => {
  btn.addEventListener("click", () => {
    document.querySelectorAll(".portion-btn").forEach(b => b.classList.remove("active"));
    btn.classList.add("active");
    selectedPortion = parseInt(btn.dataset.val);
    document.getElementById("customPortion").value = "";
  });
});
document.getElementById("customPortion").addEventListener("input", e => {
  const val = parseFloat(e.target.value);
  if (val > 0) {
    selectedPortion = val;
    document.querySelectorAll(".portion-btn").forEach(b => b.classList.remove("active"));
  }
});

// ── Analyze ──
analyzeBtn.addEventListener("click", async () => {
  const file = imageInput.files[0];
  if (!file) { showToast("Please select a food image"); return; }

  const fd = new FormData();
  fd.append("image", file);
  fd.append("portion", selectedPortion);
  fd.append("weight", document.getElementById("weight").value);
  fd.append("height", document.getElementById("height").value);
  fd.append("age",    document.getElementById("age").value);
  fd.append("gender", document.getElementById("gender").value);
  fd.append("activity", document.getElementById("activity").value);

  emptyState.classList.add("hidden");
  resultContent.classList.add("hidden");
  loadingState.classList.remove("hidden");
  analyzeBtn.disabled = true;
  analyzeBtn.querySelector(".btn-text").textContent = "Analyzing…";

  // Cycling loading messages
  const messages = [
    "Claude is examining your food…",
    "Identifying ingredients and dish type…",
    "Calculating nutritional values…",
    "Preparing your calorie report…"
  ];
  let mi = 0;
  const msgEl = document.getElementById("loadingText");
  const msgInterval = setInterval(() => {
    mi = (mi + 1) % messages.length;
    msgEl.textContent = messages[mi];
  }, 1800);

  try {
    const res = await fetch("/api/predict", { method: "POST", body: fd });
    const data = await res.json();

    if (res.status === 422 && data.error === "not_food") {
      throw new Error("No food detected in the image. Please upload a photo of food.");
    }
    if (!res.ok) throw new Error(data.error || "Server error");

    currentData = data;
    renderResults(data);
  } catch (err) {
    loadingState.classList.add("hidden");
    emptyState.classList.remove("hidden");
    showToast("⚠️ " + err.message, 5000);
  } finally {
    clearInterval(msgInterval);
    analyzeBtn.disabled = false;
    analyzeBtn.querySelector(".btn-text").textContent = "Analyze Food";
  }
});

// ── Render Results ──
function renderResults(d) {
  loadingState.classList.add("hidden");
  resultContent.classList.remove("hidden");

  const f = d.food, cal = d.calories, nut = d.nutrition;
  const dash = d.dashboard, prof = d.user_profile;

  // Food name + description
  document.getElementById("rFoodName").textContent = f.name;
  const descEl = document.getElementById("rFoodDesc");
  descEl.textContent = f.description || "";
  descEl.style.display = f.description ? "block" : "none";

  // Confidence + cuisine
  document.getElementById("rConfidence").textContent = `${f.confidence}%`;
  const cuisineEl = document.getElementById("rCuisineTag");
  if (f.cuisine_type) {
    cuisineEl.textContent = f.cuisine_type;
    cuisineEl.style.display = "inline";
  } else {
    cuisineEl.style.display = "none";
  }

  // Emoji
  document.getElementById("rFoodEmoji").textContent = getFoodEmoji(f.raw_label);

  // AI powered badge
  const aiRow = document.getElementById("aiPoweredRow");
  if (f.powered_by_ai) {
    aiRow.innerHTML = `<span class="ai-powered-badge">✨ Identified by Claude AI · ${f.model}</span>`;
  } else {
    aiRow.innerHTML = `<span class="fallback-badge">⚠️ ${f.model}</span>`;
  }

  // Top 5
  const top5El = document.getElementById("rTop5");
  top5El.innerHTML = f.top5.map((t, i) => `
    <div class="top5-item">
      <span>${i + 1}. ${t.name}</span>
      <div class="top5-bar-wrap"><div class="top5-bar" style="width:${Math.min(100, t.confidence)}%"></div></div>
      <span>${t.confidence}%</span>
    </div>`).join("");

  // Calories
  document.getElementById("rCalories").textContent = cal.total;
  document.getElementById("rPer100").textContent    = `${cal.per_100g} kcal per 100g`;
  document.getElementById("rPortion").textContent   = `Portion: ${cal.portion_g}g`;

  const arcPct = Math.min(cal.total / 800, 1);
  document.getElementById("arcPath").style.strokeDashoffset = 157 * (1 - arcPct);

  // Macros
  const maxMacro = Math.max(nut.protein, nut.carbs, nut.fat, 1);
  setMacroBar("rProtein","macroProtein", nut.protein, maxMacro);
  setMacroBar("rCarbs",  "macroCarbs",   nut.carbs,   maxMacro);
  setMacroBar("rFat",    "macroFat",     nut.fat,     maxMacro);
  document.getElementById("rFiber").textContent  = `${nut.fiber}g`;
  document.getElementById("rSugar").textContent  = `${nut.sugar}g`;
  document.getElementById("rSodium").textContent = `${nut.sodium}mg`;

  // Dashboard
  document.getElementById("dRequired").textContent = dash.daily_requirement;
  document.getElementById("dConsumed").textContent  = dash.consumed;
  document.getElementById("dRemaining").textContent = Math.max(0, dash.remaining);
  const pct = Math.min(dash.percent, 100);
  document.getElementById("progressFill").style.width = pct + "%";
  document.getElementById("progressPct").textContent  = `${pct}%`;
  const chip = document.getElementById("statusChip");
  chip.textContent = dash.status_label;
  chip.style.background = dash.status_color + "22";
  chip.style.color = dash.status_color;

  // User tags
  document.getElementById("userSummary").innerHTML = [
    `⚖️ ${prof.weight}kg`, `📏 ${prof.height}cm`, `🎂 ${prof.age}y`,
    `${prof.gender==="Male"?"♂":"♀"} ${prof.gender}`, `🏃 ${prof.activity}`,
    `📊 BMI ${prof.bmi} (${prof.bmi_category})`
  ].map(t => `<span class="user-tag">${t}</span>`).join("");

  // Toast
  if (!f.found_in_db) {
    showToast(`ℹ️ "${f.name}" matched to nearest food in database`, 3500);
  } else if (f.powered_by_ai) {
    showToast(`✅ ${f.name} · ${f.confidence}% confidence`);
  } else {
    showToast(`⚠️ Fallback mode — add ANTHROPIC_API_KEY for accurate recognition`, 4000);
  }

  // Refresh AI status indicator
  checkAiStatus();
}

function setMacroBar(valId, cardId, val, max) {
  document.getElementById(valId).textContent = `${val}g`;
  const bar = document.querySelector(`#${cardId} .macro-bar`);
  if (bar) bar.style.height = `${Math.round((val / max) * 56) + 4}px`;
}

// ── History ──
async function loadHistory() {
  try {
    const res = await fetch("/api/history");
    const d = await res.json();
    const el = document.getElementById("historyContent");
    if (!d.history || d.history.length === 0) {
      el.innerHTML = `<div class="empty-state small"><div class="empty-icon">📋</div><p>No foods logged yet.</p></div>`;
      return;
    }
    el.innerHTML = `<div class="history-list">
      ${d.history.map((item, i) => `
        <div class="history-item">
          <div>
            <div class="history-food">${item.food || item.label?.replace(/_/g," ")?.replace(/\b\w/g,c=>c.toUpperCase())}</div>
            <div class="history-meta">Portion: ${item.portion}g · Entry #${i+1}</div>
          </div>
          <div class="history-cal">${item.calories} kcal</div>
        </div>`).join("")}
      <div class="history-total">
        <span class="history-total-label">Total Consumed</span>
        <span class="history-total-val">${d.total_consumed} kcal</span>
      </div>
    </div>`;
  } catch(e) { console.error(e); }
}

async function resetSession() {
  await fetch("/api/reset_session", {method:"POST"});
  showToast("🗑 Log cleared!");
  loadHistory();
}

// ── Profile ──
function loadProfile() {
  if (!currentData) {
    document.getElementById("pWeight").textContent   = document.getElementById("weight").value + " kg";
    document.getElementById("pHeight").textContent   = document.getElementById("height").value + " cm";
    document.getElementById("pAge").textContent      = document.getElementById("age").value + " yrs";
    document.getElementById("pActivity").textContent = document.getElementById("activity").options[document.getElementById("activity").selectedIndex].text;
    document.getElementById("pDaily").textContent    = "Scan first";
    document.getElementById("pBMI").textContent      = "—";
    return;
  }
  const p = currentData.user_profile, d = currentData.dashboard;
  document.getElementById("pWeight").textContent   = `${p.weight} kg`;
  document.getElementById("pHeight").textContent   = `${p.height} cm`;
  document.getElementById("pAge").textContent      = `${p.age} yrs`;
  document.getElementById("pActivity").textContent = p.activity;
  document.getElementById("pDaily").textContent    = `${d.daily_requirement} kcal`;
  document.getElementById("pBMI").textContent      = `${p.bmi} (${p.bmi_category})`;
}

// ── Toast ──
function showToast(msg, dur=2500) {
  const el = document.getElementById("toast");
  el.textContent = msg; el.classList.add("show");
  setTimeout(() => el.classList.remove("show"), dur);
}
