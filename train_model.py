"""
train_model.py — MobileNetV2 Transfer Learning for Food Recognition
Run this in Google Colab with GPU for best results.

Steps:
  1. Upload this file to Colab
  2. Enable GPU: Runtime → Change runtime type → GPU
  3. Run: !python train_model.py
  4. Download food_model.h5 and place in: food_calorie_app/model/
"""

import os
import json
import numpy as np

# ─── CONFIG ───────────────────────────────────
IMG_SIZE     = 224
BATCH_SIZE   = 32
EPOCHS_HEAD  = 5     # Train classification head only
EPOCHS_FINETUNE = 5  # Fine-tune top layers
LEARNING_RATE = 1e-4
MODEL_SAVE_PATH = "food_model.h5"
DATASET_DIR  = "./food-101/images"   # adjust if using full dataset
# ──────────────────────────────────────────────

try:
    import tensorflow as tf
    from tensorflow.keras.applications import MobileNetV2
    from tensorflow.keras.layers import (
        GlobalAveragePooling2D, Dense, Dropout, BatchNormalization
    )
    from tensorflow.keras.models import Model
    from tensorflow.keras.preprocessing.image import ImageDataGenerator
    from tensorflow.keras.callbacks import (
        ModelCheckpoint, EarlyStopping, ReduceLROnPlateau
    )
    print(f"TensorFlow {tf.__version__} | GPU: {tf.config.list_physical_devices('GPU')}")
except ImportError:
    raise SystemExit("Install TensorFlow: pip install tensorflow")


# ─── FOOD LABELS (Food-101 + Indian) ───
FOOD_LABELS = [
    "apple_pie","baby_back_ribs","baklava","beef_carpaccio","beef_tartare",
    "beet_salad","beignets","bibimbap","bread_pudding","breakfast_burrito",
    "bruschetta","caesar_salad","cannoli","caprese_salad","carrot_cake",
    "ceviche","cheesecake","cheese_plate","chicken_curry","chicken_quesadilla",
    "chicken_wings","chocolate_cake","chocolate_mousse","churros","clam_chowder",
    "club_sandwich","crab_cakes","creme_brulee","croque_madame","cup_cakes",
    "deviled_eggs","donuts","dumplings","edamame","eggs_benedict",
    "escargots","falafel","filet_mignon","fish_and_chips","foie_gras",
    "french_fries","french_onion_soup","french_toast","fried_calamari","fried_rice",
    "frozen_yogurt","garlic_bread","gnocchi","greek_salad","grilled_cheese_sandwich",
    "grilled_salmon","guacamole","gyoza","hamburger","hot_and_sour_soup",
    "hot_dog","huevos_rancheros","hummus","ice_cream","lasagna",
    "lobster_bisque","lobster_roll_sandwich","macaroni_and_cheese","macarons","miso_soup",
    "mussels","nachos","omelette","onion_rings","oysters",
    "pad_thai","paella","pancakes","panna_cotta","peking_duck",
    "pho","pizza","pork_chop","poutine","prime_rib",
    "pulled_pork_sandwich","ramen","ravioli","red_velvet_cake","risotto",
    "samosa","sashimi","scallops","seaweed_salad","shrimp_and_grits",
    "spaghetti_bolognese","spaghetti_carbonara","spring_rolls","steak","strawberry_shortcake",
    "sushi","tacos","takoyaki","tiramisu","tuna_tartare","waffles",
    # Indian
    "biryani","butter_chicken","chapati","chana_masala","dal_makhani",
    "dal_tadka","dhokla","dosa","gulab_jamun","halwa",
    "idli","jalebi","khichdi","korma","kulfi",
    "masala_dosa","naan","pakora","palak_paneer","paneer_butter_masala",
    "paratha","pav_bhaji","poha","pulao","raita",
    "rasam","rasmalai","roti","sambar","seekh_kebab",
    "tandoori_chicken","tikka_masala","upma","uttapam","vada",
    "vada_pav","vindaloo",
]
NUM_CLASSES = len(FOOD_LABELS)
print(f"Total classes: {NUM_CLASSES}")


# ─── DATA AUGMENTATION ───
train_gen = ImageDataGenerator(
    rescale=1./127.5,
    preprocessing_function=lambda x: x - 1.0,
    rotation_range=20,
    width_shift_range=0.2,
    height_shift_range=0.2,
    zoom_range=0.2,
    horizontal_flip=True,
    brightness_range=[0.8, 1.2],
    validation_split=0.2,
)
val_gen = ImageDataGenerator(
    rescale=1./127.5,
    preprocessing_function=lambda x: x - 1.0,
    validation_split=0.2,
)

if os.path.isdir(DATASET_DIR):
    train_data = train_gen.flow_from_directory(
        DATASET_DIR, target_size=(IMG_SIZE, IMG_SIZE),
        batch_size=BATCH_SIZE, subset="training",
        classes=FOOD_LABELS, class_mode="categorical"
    )
    val_data = val_gen.flow_from_directory(
        DATASET_DIR, target_size=(IMG_SIZE, IMG_SIZE),
        batch_size=BATCH_SIZE, subset="validation",
        classes=FOOD_LABELS, class_mode="categorical"
    )
else:
    print(f"Dataset not found at {DATASET_DIR}.")
    print("Generating synthetic data for demo training…")
    # Synthetic for demo only
    x = np.random.rand(200, IMG_SIZE, IMG_SIZE, 3).astype("float32") * 2 - 1
    y = tf.keras.utils.to_categorical(np.random.randint(0, NUM_CLASSES, 200), NUM_CLASSES)
    train_data = tf.data.Dataset.from_tensor_slices((x[:160], y[:160])).batch(BATCH_SIZE)
    val_data   = tf.data.Dataset.from_tensor_slices((x[160:], y[160:])).batch(BATCH_SIZE)


# ─── BUILD MODEL ───
base = MobileNetV2(input_shape=(IMG_SIZE, IMG_SIZE, 3), include_top=False, weights="imagenet")
# Freeze base
for layer in base.layers:
    layer.trainable = False

x = base.output
x = GlobalAveragePooling2D()(x)
x = BatchNormalization()(x)
x = Dense(512, activation="relu")(x)
x = Dropout(0.4)(x)
x = Dense(256, activation="relu")(x)
x = Dropout(0.3)(x)
outputs = Dense(NUM_CLASSES, activation="softmax")(x)
model = Model(inputs=base.input, outputs=outputs)

model.compile(
    optimizer=tf.keras.optimizers.Adam(LEARNING_RATE),
    loss="categorical_crossentropy",
    metrics=["accuracy", "top_k_categorical_accuracy"]
)
model.summary(print_fn=lambda x: None)  # Suppress full summary


# ─── PHASE 1: Train head ───
print("\n=== Phase 1: Training classification head ===")
callbacks = [
    ModelCheckpoint(MODEL_SAVE_PATH, save_best_only=True, monitor="val_accuracy", verbose=1),
    EarlyStopping(patience=4, restore_best_weights=True, monitor="val_accuracy"),
    ReduceLROnPlateau(factor=0.5, patience=2, min_lr=1e-6, monitor="val_loss"),
]
history1 = model.fit(
    train_data, validation_data=val_data,
    epochs=EPOCHS_HEAD, callbacks=callbacks, verbose=1
)

# ─── PHASE 2: Fine-tune top layers ───
print("\n=== Phase 2: Fine-tuning top 20 layers ===")
for layer in base.layers[-20:]:
    layer.trainable = True

model.compile(
    optimizer=tf.keras.optimizers.Adam(LEARNING_RATE / 10),
    loss="categorical_crossentropy",
    metrics=["accuracy", "top_k_categorical_accuracy"]
)
history2 = model.fit(
    train_data, validation_data=val_data,
    epochs=EPOCHS_FINETUNE, callbacks=callbacks, verbose=1
)

print(f"\n✅ Model saved to: {MODEL_SAVE_PATH}")
print("📦 Place food_model.h5 in: food_calorie_app/model/")

# ─── Save label map ───
label_map = {i: label for i, label in enumerate(FOOD_LABELS)}
with open("label_map.json", "w") as f:
    json.dump(label_map, f, indent=2)
print("📄 label_map.json saved.")

# ─── Training summary ───
all_acc = history1.history.get("accuracy", []) + history2.history.get("accuracy", [])
all_val = history1.history.get("val_accuracy", []) + history2.history.get("val_accuracy", [])
if all_acc:
    print(f"\n📊 Final train accuracy: {all_acc[-1]:.4f}")
    print(f"📊 Final val   accuracy: {all_val[-1]:.4f}")
