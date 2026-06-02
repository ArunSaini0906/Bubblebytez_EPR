from __future__ import annotations

from dataclasses import dataclass


def _clamp(value: float, low: float = 0.0, high: float = 1.0) -> float:
    return max(low, min(high, value))


def weak_student_risk(percentage: float, attendance_percent: float | None = None) -> dict:
    attendance = attendance_percent if attendance_percent is not None else 90.0

    risk = 0.0

    if percentage < 50:
        risk += 0.55
    elif percentage < 65:
        risk += 0.25

    if attendance < 75:
        risk += 0.35
    elif attendance < 85:
        risk += 0.15

    risk = min(1.0, risk)

    return {
        "risk": round(risk, 3),
        "label": "high" if risk >= 0.7 else "medium" if risk >= 0.35 else "low",
    }


@dataclass
class ModelMetric:
    accuracy: float
    precision: float
    recall: float
    f1_score: float
    confusion_matrix: list[list[int]]
    roc_auc: float


class PredictiveModelRegistry:
    """
    AI/ML Predictive Service Registry
    """

    def __init__(self) -> None:

        self.available_algorithms: dict[str, list[str]] = {
            "student_performance": ["heuristic"],
            "attendance": ["heuristic"],
            "fee_default": ["heuristic"],
            "student_risk": ["heuristic"],
        }

        self.metrics: dict[str, ModelMetric] = {}

        self._performance_model = None
        self._attendance_model = None
        self._fee_model = None
        self._risk_model = None

        self._train_default_models()

    def _train_default_models(self) -> None:

        try:
            import numpy as np
            import matplotlib.pyplot as plt
            import seaborn as sns

            from sklearn.ensemble import (
                IsolationForest,
                RandomForestClassifier,
            )

            from sklearn.linear_model import LogisticRegression

            from sklearn.metrics import (
                accuracy_score,
                confusion_matrix,
                f1_score,
                precision_score,
                recall_score,
                roc_curve,
                auc,
            )

            from sklearn.model_selection import train_test_split

        except Exception as error:
            print("Dependency Error:", error)
            return

        rng = np.random.default_rng(42)

        rows = 1200

        attendance = rng.normal(82, 12, rows).clip(35, 100)
        homework = rng.normal(76, 18, rows).clip(0, 100)
        previous_marks = rng.normal(68, 16, rows).clip(0, 100)
        participation = rng.normal(70, 20, rows).clip(0, 100)
        test_scores = rng.normal(66, 18, rows).clip(0, 100)

        x = np.column_stack([
            attendance,
            homework,
            previous_marks,
            participation,
            test_scores,
        ])

        weighted_score = (
            attendance * 0.18
            + homework * 0.16
            + previous_marks * 0.28
            + participation * 0.10
            + test_scores * 0.28
        )
        
        threshold = np.percentile(weighted_score, 55)

        y_pass = (
            weighted_score + rng.normal(0, 5, rows) >= 45
        ).astype(int)

        x_train, x_test, y_train, y_test = train_test_split(
            x,
            y_pass,
            test_size=0.22,
            random_state=42,
        )

        self._performance_model = RandomForestClassifier(
            n_estimators=120,
            max_depth=8,
            random_state=42,
        )

        self._performance_model.fit(x_train, y_train)

        y_pred = self._performance_model.predict(x_test)

        y_probs = self._performance_model.predict_proba(x_test)[:, 1]

        self.metrics["student_performance"] = self._metric(
            y_test,
            y_pred,
            y_probs,
            accuracy_score,
            precision_score,
            recall_score,
            f1_score,
            confusion_matrix,
            roc_curve,
            auc,
        )

        self.available_algorithms["student_performance"] = [
            "RandomForestClassifier"
        ]

        ###############################################
        # CONFUSION MATRIX GRAPH
        ###############################################

        cm = confusion_matrix(y_test, y_pred)

        plt.figure(figsize=(6, 5))

        sns.heatmap(
            cm,
            annot=True,
            fmt="d",
            cmap="Blues",
        )

        plt.xlabel("Predicted")
        plt.ylabel("Actual")
        plt.title("Confusion Matrix")

        plt.savefig("confusion_matrix.png")
        plt.close()

        ###############################################
        # ROC CURVE GRAPH
        ###############################################

        fpr, tpr, _ = roc_curve(y_test, y_probs)

        roc_auc = auc(fpr, tpr)

        plt.figure(figsize=(6, 5))

        plt.plot(
            fpr,
            tpr,
            color="blue",
            label=f"AUC = {roc_auc:.2f}",
        )

        plt.plot([0, 1], [0, 1], "r--")

        plt.xlabel("False Positive Rate")
        plt.ylabel("True Positive Rate")

        plt.title("ROC Curve")
        plt.legend(loc="lower right")

        plt.savefig("roc_curve.png")
        plt.close()

        ###############################################
        # ATTENDANCE MODEL
        ###############################################

        y_absent = (
            (attendance < 75)
            | ((homework < 45) & (participation < 55))
        ).astype(int)

        x_train, x_test, y_train, y_test = train_test_split(
            x[:, [0, 1, 3]],
            y_absent,
            test_size=0.22,
            random_state=42,
        )

        self._attendance_model = LogisticRegression(max_iter=500)

        self._attendance_model.fit(x_train, y_train)

        self.available_algorithms["attendance"] = [
            "LogisticRegression",
            "LSTM-ready sequence endpoint",
        ]

        ###############################################
        # FEE DEFAULT MODEL
        ###############################################

        fee_delay_days = rng.normal(8, 12, rows).clip(0, 90)

        previous_delays = rng.poisson(1.2, rows).clip(0, 8)

        partial_count = rng.poisson(0.4, rows).clip(0, 5)

        parent_engagement = rng.normal(68, 25, rows).clip(0, 100)

        fee_x = np.column_stack([
            fee_delay_days,
            previous_delays,
            partial_count,
            parent_engagement,
        ])

        y_fee = (
            (fee_delay_days > 20)
            | (previous_delays >= 3)
            | ((partial_count >= 2) & (parent_engagement < 40))
        ).astype(int)

        x_train, x_test, y_train, y_test = train_test_split(
            fee_x,
            y_fee,
            test_size=0.22,
            random_state=42,
        )

        self._fee_model = RandomForestClassifier(
            n_estimators=100,
            max_depth=7,
            random_state=42,
        )

        self._fee_model.fit(x_train, y_train)

        self.available_algorithms["fee_default"] = [
            "RandomForestClassifier"
        ]

        ###############################################
        # STUDENT RISK MODEL
        ###############################################

        risk_x = np.column_stack([
            attendance,
            homework,
            previous_marks,
            test_scores,
            fee_delay_days,
        ])

        self._risk_model = IsolationForest(
            contamination=0.14,
            random_state=42,
        )

        self._risk_model.fit(risk_x)

        self.available_algorithms["student_risk"] = [
            "IsolationForest",
            "weighted_risk_score",
        ]

        ###############################################
        # OPTIONAL XGBOOST / CATBOOST
        ###############################################

        for package_name, algorithm_name in [
            ("xgboost", "XGBoost-ready"),
            ("catboost", "CatBoost-ready"),
        ]:
            try:
                __import__(package_name)
                self.available_algorithms[
                    "student_performance"
                ].append(algorithm_name)
            except Exception:
                continue

        ###############################################
        # PRINT METRICS IN VS CODE TERMINAL
        ###############################################

        print("\n========== MODEL PERFORMANCE ==========\n")

        metric = self.metrics["student_performance"]

        print(f"Accuracy  : {metric.accuracy}")
        print(f"Precision : {metric.precision}")
        print(f"Recall    : {metric.recall}")
        print(f"F1 Score  : {metric.f1_score}")
        print(f"ROC AUC   : {metric.roc_auc}")

        print("\nConfusion Matrix:")
        print(metric.confusion_matrix)

        print("\nGraphs Saved:")
        print("1. confusion_matrix.png")
        print("2. roc_curve.png")

    @staticmethod
    def _metric(
        y_true,
        y_pred,
        y_probs,
        accuracy_score,
        precision_score,
        recall_score,
        f1_score,
        confusion_matrix,
        roc_curve,
        auc,
    ) -> ModelMetric:

        fpr, tpr, _ = roc_curve(y_true, y_probs)

        roc_auc = auc(fpr, tpr)

        return ModelMetric(
            accuracy=round(
                float(accuracy_score(y_true, y_pred)),
                4,
            ),

            precision=round(
                float(precision_score(
                    y_true,
                    y_pred,
                    zero_division=0
                )),
                4,
            ),

            recall=round(
                float(recall_score(
                    y_true,
                    y_pred,
                    zero_division=0
                )),
                4,
            ),

            f1_score=round(
                float(f1_score(
                    y_true,
                    y_pred,
                    zero_division=0
                )),
                4,
            ),

            confusion_matrix=[
                [int(item) for item in row]
                for row in confusion_matrix(
                    y_true,
                    y_pred
                ).tolist()
            ],

            roc_auc=round(float(roc_auc), 4),
        )


registry = PredictiveModelRegistry()
