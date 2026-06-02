import pandas as pd
from sklearn.ensemble import RandomForestClassifier
import joblib

data = pd.read_csv("student_data.csv")

X = data[["attendance","grades","fees_due"]]
y = data["dropout"]

model = RandomForestClassifier()

model.fit(X,y)

joblib.dump(model,"models/dropout_model.pkl")