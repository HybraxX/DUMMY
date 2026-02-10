from fastapi import FastAPI, HTTPException, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
import joblib
import tensorflow as tf
import numpy as np
import os

# ---------------- PATH SETUP ----------------
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MODEL_DIR = os.path.join(BASE_DIR, "models")
UTILS_DIR = os.path.join(BASE_DIR, "utils")

# ---------------- IMPORT UTILS ----------------
from utils.preprocessing import preprocess_input_data, preprocess_image

# ---------------- GLOBAL MODELS ----------------
models = {}

@asynccontextmanager
async def lifespan(app: FastAPI):
    try:
        print("🚀 Loading ML models...")

        models["crop_model"] = joblib.load(
            os.path.join(MODEL_DIR, "crop_model.pkl")
        )
        models["yield_model"] = joblib.load(
            os.path.join(MODEL_DIR, "yield_model.pkl")
        )
        models["disease_model"] = tf.keras.models.load_model(
            os.path.join(MODEL_DIR, "disease_model.keras")
        )

        print("✅ Models loaded successfully")

    except Exception as e:
        print(f"❌ Model loading failed: {e}")

    yield
    models.clear()

# ---------------- FASTAPI APP ----------------
app = FastAPI(
    title="KrishiDrishti API",
    version="1.0.0",
    lifespan=lifespan
)

# ---------------- CORS ----------------
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---------------- HEALTH ----------------
@app.get("/health")
def health():
    return {"status": "running"}

# ---------------- CROP + YIELD (JSON INPUT) ----------------
@app.post("/api/predict-crop-yield")
def predict_crop_yield(data: dict):
    if "crop_model" not in models or "yield_model" not in models:
        raise HTTPException(status_code=500, detail="Models not loaded")

    try:
        input_data = preprocess_input_data(data)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

    crop = models["crop_model"].predict(input_data)[0]
    yield_value = models["yield_model"].predict(input_data)[0]

    return {
        "predicted_crop": crop,
        "predicted_yield": float(yield_value)
    }

# ---------------- DISEASE PREDICTION ----------------
@app.post("/api/predict-disease")
async def predict_disease(file: UploadFile = File(...)):
    try:
        image_bytes = await file.read()
        input_image = preprocess_image(image_bytes)
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid image")

    if "disease_model" not in models:
        raise HTTPException(status_code=500, detail="Disease model not loaded")

    predictions = models["disease_model"].predict(input_image)
    confidence = float(np.max(predictions))
    class_index = int(np.argmax(predictions))

    return {
        "disease_class": class_index,
        "confidence": confidence
    }
