import joblib
import numpy as np

model = joblib.load("../models/dropout_model.pkl")

def predict(features):

    arr = np.array(features).reshape(1,-1)

    return model.predict(arr)