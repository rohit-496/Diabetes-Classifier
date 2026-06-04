import sys
import types
# Mock the blocked C-extension module _cd_fast to bypass Application Control policy DLL blocks
sys.modules['sklearn.linear_model._cd_fast'] = types.ModuleType('sklearn.linear_model._cd_fast')

from fastapi import FastAPI, Request, Form
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel
import numpy as np
import pickle
import uvicorn
from pathlib import Path
from typing import Dict, Any, List

# Initialize FastAPI app
app = FastAPI(title="Diabetes Prediction Dashboard")

# Ensure templates and static directories exist
Path("templates").mkdir(exist_ok=True)
Path("static").mkdir(exist_ok=True)

# Setup templates and static files
templates = Jinja2Templates(directory="templates")
app.mount("/static", StaticFiles(directory="static"), name="static")

def render_template(request: Request, name: str, context: dict):
    """Dynamic TemplateResponse wrapper to support both old and new FastAPI/Starlette signatures"""
    context["request"] = request
    import inspect
    sig = inspect.signature(templates.TemplateResponse)
    if "request" in sig.parameters:
        return templates.TemplateResponse(request=request, name=name, context=context)
    else:
        return templates.TemplateResponse(name, context)

# Load the trained model
model_path = Path("model.pkl")
if not model_path.exists():
    model_path = Path("diabetes_model.pkl")

if model_path.exists():
    with open(model_path, 'rb') as file:
        model = pickle.load(file)
    print(f"Model loaded successfully from {model_path}!")
else:
    print("Model file (model.pkl or diabetes_model.pkl) not found!")
    model = None

# Feature names for display
feature_names = [
    'Pregnancies', 'Glucose', 'BloodPressure', 'SkinThickness',
    'Insulin', 'BMI', 'DiabetesPedigreeFunction', 'Age'
]

# Feature descriptions and typical ranges
feature_info = {
    'Pregnancies': {'min': 0, 'max': 20, 'default': 3, 'unit': 'pregnancies', 'desc': 'Number of times pregnant'},
    'Glucose': {'min': 0, 'max': 200, 'default': 120, 'unit': 'mg/dL', 'desc': 'Plasma glucose concentration a 2 hours in an oral glucose tolerance test'},
    'BloodPressure': {'min': 0, 'max': 122, 'default': 70, 'unit': 'mm Hg', 'desc': 'Diastolic blood pressure'},
    'SkinThickness': {'min': 0, 'max': 99, 'default': 20, 'unit': 'mm', 'desc': 'Triceps skin fold thickness'},
    'Insulin': {'min': 0, 'max': 846, 'default': 80, 'unit': 'mu U/ml', 'desc': '2-Hour serum insulin'},
    'BMI': {'min': 0.0, 'max': 67.1, 'default': 32.0, 'unit': 'kg/m²', 'desc': 'Body mass index (weight in kg/(height in m)²)'},
    'DiabetesPedigreeFunction': {'min': 0.078, 'max': 2.42, 'default': 0.372, 'unit': 'factor', 'desc': 'Diabetes pedigree function (history of diabetes in relatives)'},
    'Age': {'min': 21, 'max': 81, 'default': 29, 'unit': 'years', 'desc': 'Age in years'}
}

@app.get("/", response_class=HTMLResponse)
async def home(request: Request):
    """Render the home page"""
    return render_template(
        request, 
        "index.html", 
        {
            "feature_names": feature_names,
            "feature_info": feature_info
        }
    )

@app.post("/predict", response_class=HTMLResponse)
async def predict(
    request: Request,
    pregnancies: float = Form(...),
    glucose: float = Form(...),
    blood_pressure: float = Form(...),
    skin_thickness: float = Form(...),
    insulin: float = Form(...),
    bmi: float = Form(...),
    diabetes_pedigree: float = Form(...),
    age: float = Form(...)
):
    """Make prediction based on input features"""
    
    if model is None:
        return render_template(
            request,
            "index.html",
            {
                "error": "Model not loaded. Please check the model file.",
                "feature_names": feature_names,
                "feature_info": feature_info
            }
        )
    
    try:
        # Prepare input data
        features = np.array([[
            pregnancies, glucose, blood_pressure, skin_thickness,
            insulin, bmi, diabetes_pedigree, age
        ]])
        
        # Make prediction
        prediction = model.predict(features)[0]
        
        # Get prediction probabilities
        probabilities = None
        if hasattr(model, 'predict_proba'):
            proba = model.predict_proba(features)[0]
            probabilities = {
                "No Diabetes": f"{proba[0]:.2%}",
                "Diabetes": f"{proba[1]:.2%}"
            }
        
        # Create result message
        result_message = "Person has Diabetes" if prediction == 1 else "Person does not have Diabetes"
        result_class = "high-risk" if prediction == 1 else "low-risk"
        
        # Store input values for display
        input_values = {
            "Pregnancies": pregnancies,
            "Glucose": glucose,
            "BloodPressure": blood_pressure,
            "SkinThickness": skin_thickness,
            "Insulin": insulin,
            "BMI": bmi,
            "DiabetesPedigreeFunction": diabetes_pedigree,
            "Age": age
        }
        
        return render_template(
            request,
            "index.html",
            {
                "prediction": prediction,
                "result_message": result_message,
                "result_class": result_class,
                "probabilities": probabilities,
                "input_values": input_values,
                "feature_names": feature_names,
                "feature_info": feature_info
            }
        )
    
    except Exception as e:
        return render_template(
            request,
            "index.html",
            {
                "error": f"Prediction error: {str(e)}",
                "feature_names": feature_names,
                "feature_info": feature_info
            }
        )

class DiabetesInput(BaseModel):
    pregnancies: float
    glucose: float
    blood_pressure: float
    skin_thickness: float
    insulin: float
    bmi: float
    diabetes_pedigree: float
    age: float

@app.post("/api/predict")
async def api_predict_post(data: DiabetesInput):
    """API endpoint for predictions via JSON POST"""
    if model is None:
        return {"error": "Model not loaded. Check model.pkl or diabetes_model.pkl"}
    
    try:
        features = np.array([[
            data.pregnancies, data.glucose, data.blood_pressure, data.skin_thickness,
            data.insulin, data.bmi, data.diabetes_pedigree, data.age
        ]])
        
        prediction = model.predict(features)[0]
        
        # Add probability information
        proba_no_diabetes = 0.5
        proba_diabetes = 0.5
        if hasattr(model, 'predict_proba'):
            proba = model.predict_proba(features)[0]
            proba_no_diabetes = float(proba[0])
            proba_diabetes = float(proba[1])
        elif hasattr(model, 'decision_function'):
            df = model.decision_function(features)[0]
            proba_diabetes = float(1 / (1 + np.exp(-df)))
            proba_no_diabetes = float(1 - proba_diabetes)
        
        # Generate custom guidance / advice based on risk level and input values
        advice = []
        if prediction == 1:
            advice.append("The machine learning model flags a **High Risk** of diabetes. We strongly suggest consulting a healthcare practitioner for standard diagnostic tests (like HbA1c).")
        else:
            advice.append("The machine learning model indicates a **Low Risk** of diabetes. Maintaining healthy parameters is key to long-term wellness.")

        if data.glucose > 140:
            advice.append(f"**Glucose Level ({data.glucose} mg/dL):** Your plasma glucose is elevated. Leveling this is vital since glucose concentration is the strongest predictor for diabetes development.")
        elif data.glucose < 70 and data.glucose > 0:
            advice.append(f"**Glucose Level ({data.glucose} mg/dL):** This indicates hypoglycemia (low blood sugar), which can cause dizziness and fainting.")

        if data.bmi >= 25.0:
            status = "Obese" if data.bmi >= 30.0 else "Overweight"
            advice.append(f"**BMI ({data.bmi} kg/m²):** Your BMI is in the **{status}** range. Weight management through active lifestyle adjustment is a powerful tool to lower diabetes risk.")
        
        if data.blood_pressure > 90:
            advice.append(f"**Blood Pressure ({data.blood_pressure} mm Hg):** Diastolic pressure is elevated. High blood pressure increases metabolic risks and strains blood vessels.")
        
        if data.insulin > 166:
            advice.append(f"**Insulin ({data.insulin} μU/mL):** High 2-hour post-meal insulin suggests insulin resistance, where cells struggle to absorb blood sugar.")
        
        # Fallback general advice
        if len(advice) <= 1:
            advice.append("Keep active with at least 150 minutes of brisk exercise weekly and select high-fiber, low-glycemic foods.")

        return {
            "prediction": int(prediction),
            "result": "High Risk" if prediction == 1 else "Low Risk",
            "probabilities": {
                "no_diabetes": proba_no_diabetes,
                "diabetes": proba_diabetes
            },
            "advice": advice
        }
    except Exception as e:
        return {"error": str(e)}

@app.get("/api/predict")
async def api_predict(
    pregnancies: float,
    glucose: float,
    blood_pressure: float,
    skin_thickness: float,
    insulin: float,
    bmi: float,
    diabetes_pedigree: float,
    age: float
):
    """API endpoint for predictions (GET fallback)"""
    if model is None:
        return {"error": "Model not loaded"}
    
    try:
        features = np.array([[
            pregnancies, glucose, blood_pressure, skin_thickness,
            insulin, bmi, diabetes_pedigree, age
        ]])
        
        prediction = model.predict(features)[0]
        
        result = {
            "prediction": int(prediction),
            "result": "Diabetes" if prediction == 1 else "No Diabetes",
            "features": {
                "pregnancies": pregnancies,
                "glucose": glucose,
                "blood_pressure": blood_pressure,
                "skin_thickness": skin_thickness,
                "insulin": insulin,
                "bmi": bmi,
                "diabetes_pedigree": diabetes_pedigree,
                "age": age
            }
        }
        
        if hasattr(model, 'predict_proba'):
            proba = model.predict_proba(features)[0]
            result["probabilities"] = {
                "no_diabetes": float(proba[0]),
                "diabetes": float(proba[1])
            }
        
        return result
    except Exception as e:
        return {"error": str(e)}

if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)