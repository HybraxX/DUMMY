
import joblib
import numpy as np
import os

# Load models once (when FastAPI starts)
MODEL_DIR = os.path.dirname(__file__)

crop_model = joblib.load(os.path.join(MODEL_DIR, "crop_classifier.pkl"))
yield_model = joblib.load(os.path.join(MODEL_DIR, "yield_regressor.pkl"))
scaler = joblib.load(os.path.join(MODEL_DIR, "scaler.pkl"))
soil_encoder = joblib.load(os.path.join(MODEL_DIR, "soil_encoder.pkl"))
crop_encoder = joblib.load(os.path.join(MODEL_DIR, "crop_encoder.pkl"))
feature_columns = joblib.load(os.path.join(MODEL_DIR, "feature_columns.pkl"))


def predict_top3(sensor_data):
    '''
    Expected input:
    {
        "nitrogen": float,
        "phosphorus": float,
        "potassium": float,
        "temperature": float,
        "moisture": float,
        "ph": float,
        "soil_type": "Loamy"
    }
    '''

    try:
        # Extract values
        nitrogen = sensor_data["nitrogen"]
        phosphorus = sensor_data["phosphorus"]
        potassium = sensor_data["potassium"]
        temperature = sensor_data["temperature"]
        moisture = sensor_data["moisture"]
        ph = sensor_data["ph"]
        soil_type = sensor_data["soil_type"]

        # Encode soil type
        soil_encoded = soil_encoder.transform([soil_type])[0]

        # Feature vector (must match training order)
        features = np.array([[
            nitrogen,
            phosphorus,
            potassium,
            temperature,
            moisture,
            ph,
            soil_encoded
        ]])

        # Scale
        features_scaled = scaler.transform(features)

        # Predict crop probabilities
        probs = crop_model.predict_proba(features_scaled)[0]

        # Top 3 crops
        top3_indices = np.argsort(probs)[-3:][::-1]
        top3_crops = crop_encoder.inverse_transform(top3_indices)

        # Base yield prediction
        base_yield = yield_model.predict(features_scaled)[0]

        results = []
        for i, crop in enumerate(top3_crops):
            confidence = probs[top3_indices[i]]

            # Adjust yield slightly based on confidence
            adjusted_yield = base_yield * (0.85 + 0.15 * confidence)

            results.append({
                "crop": str(crop),
                "yield": round(float(adjusted_yield), 2),
                "confidence": round(float(confidence), 3)
            })

        return results

    except Exception as e:
        return {
            "error": str(e)
        }
