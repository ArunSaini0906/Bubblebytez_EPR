from fastapi import FastAPI
from services.dropout_service import predict_dropout
from services.analytics_services import student_performance

app = FastAPI()

@app.get("/")
def home():
    return {"status": "AI Engine Running"}

@app.post("/predict-dropout")
def predict(data: dict):
    return {"risk": predict_dropout(data)}

@app.post("/performance")
def performance(data: dict):
    return student_performance(data)