"""
Dedicated Machine Learning Anomaly Detection Service for IT Operations Logs.

Uses deterministic feature engineering (Pandas) and Scikit-learn Isolation Forest
combined with documented statistical spike thresholds to flag unusual error
frequencies, sudden spikes, abnormal recurring patterns, and severity shifts.
"""

from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest
from sklearn.metrics import accuracy_score, f1_score, precision_score, recall_score

FEATURE_COLUMNS = [
    "total",
    "error_and_critical",
    "error_ratio",
    "critical_ratio",
    "severity_score",
    "repeated_pattern_ratio",
    "error_spike_delta",
]

DOCUMENTED_THRESHOLDS = {
    "isolation_forest_contamination": 0.12,
    "isolation_forest_n_estimators": 100,
    "isolation_forest_random_state": 42,
    "min_windows_for_isolation_forest": 6,
    "error_spike_zscore_threshold": 2.0,
    "high_error_ratio_threshold": 0.45,
    "critical_burst_threshold": 3,
}


class LogAnomalyDetectionService:
    """Separate ML service for model loading, training, prediction, and evaluation."""

    def __init__(self, model_dir: str = "./ml_models") -> None:
        self.model_dir = Path(model_dir)
        self.model_path = self.model_dir / "isolation_forest_logs_v1.joblib"
        self._model: Optional[IsolationForest] = None

    def extract_features(self, timeline_buckets: List[Dict[str, Any]]) -> pd.DataFrame:
        """Deterministically convert log time/line windows into ML feature vectors."""
        if not timeline_buckets:
            return pd.DataFrame(columns=["window"] + FEATURE_COLUMNS)

        df = pd.DataFrame(timeline_buckets).copy()
        for col in ("total", "critical", "error", "warning", "info", "debug", "unique_error_sigs"):
            if col not in df.columns:
                df[col] = 0
            df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0.0)

        safe_total = df["total"].replace(0, 1.0)
        df["error_and_critical"] = df["error"] + df["critical"]
        df["error_ratio"] = df["error_and_critical"] / safe_total
        df["critical_ratio"] = df["critical"] / safe_total
        df["severity_score"] = (
            df["critical"] * 5.0 + df["error"] * 3.0 + df["warning"] * 1.0
        ) / safe_total

        safe_err = df["error_and_critical"].replace(0, 1.0)
        # High repeated_pattern_ratio indicates the same error signature repeating heavily
        df["repeated_pattern_ratio"] = np.where(
            df["error_and_critical"] > 1,
            np.clip(1.0 - (df["unique_error_sigs"] / safe_err), 0.0, 1.0),
            0.0,
        )

        rolling_med = df["error_and_critical"].rolling(window=3, min_periods=1).median().shift(1)
        rolling_med = rolling_med.fillna(df["error_and_critical"].median())
        df["error_spike_delta"] = (df["error_and_critical"] - rolling_med).clip(lower=0.0)
        return df

    def generate_synthetic_benchmark_dataset(self, seed: int = 42) -> Tuple[pd.DataFrame, np.ndarray]:
        """
        Build a reproducible labeled dataset of normal vs anomalous operational log windows
        (normal steady traffic + injected error spikes, critical bursts, and recurring loops).
        """
        rng = np.random.default_rng(seed)
        rows: List[Dict[str, Any]] = []
        labels: List[int] = []  # 0 = normal, 1 = anomaly

        for i in range(120):
            if i in (18, 19, 42, 67, 68, 85, 102, 114):
                # Sudden error spike / recurring crash loop anomaly
                total = int(rng.integers(55, 110))
                critical = int(rng.integers(4, 14))
                error = int(rng.integers(25, 55))
                warning = int(rng.integers(6, 15))
                info = max(1, total - critical - error - warning)
                unique_sigs = int(rng.integers(1, 3))
                labels.append(1)
            elif i in (30, 74, 96):
                # Abnormal severity distribution shift (moderate volume, high critical ratio)
                total = int(rng.integers(20, 35))
                critical = int(rng.integers(6, 12))
                error = int(rng.integers(6, 12))
                warning = int(rng.integers(2, 5))
                info = max(1, total - critical - error - warning)
                unique_sigs = int(rng.integers(1, 3))
                labels.append(1)
            else:
                # Normal IT application log window
                total = int(rng.integers(20, 45))
                critical = 0
                error = int(rng.integers(0, 3))
                warning = int(rng.integers(1, 6))
                info = max(5, total - error - warning)
                unique_sigs = min(error, int(rng.integers(1, 3))) if error > 0 else 0
                labels.append(0)

            rows.append(
                {
                    "window": f"2026-12-01 {i // 60:02d}:{i % 60:02d}",
                    "total": total,
                    "critical": critical,
                    "error": error,
                    "warning": warning,
                    "info": info,
                    "debug": 0,
                    "unique_error_sigs": unique_sigs,
                }
            )

        feature_df = self.extract_features(rows)
        return feature_df, np.array(labels, dtype=int)

    def train_and_save_baseline_model(self) -> IsolationForest:
        df, _ = self.generate_synthetic_benchmark_dataset(seed=42)
        X = df[FEATURE_COLUMNS].to_numpy(dtype=float)
        model = IsolationForest(
            n_estimators=DOCUMENTED_THRESHOLDS["isolation_forest_n_estimators"],
            contamination=DOCUMENTED_THRESHOLDS["isolation_forest_contamination"],
            random_state=DOCUMENTED_THRESHOLDS["isolation_forest_random_state"],
        )
        model.fit(X)
        self.model_dir.mkdir(parents=True, exist_ok=True)
        joblib.dump(model, self.model_path)
        self._model = model
        return model

    def load_or_train_model(self) -> IsolationForest:
        if self._model is not None:
            return self._model
        if self.model_path.exists():
            try:
                self._model = joblib.load(self.model_path)
                return self._model
            except Exception:
                pass
        return self.train_and_save_baseline_model()

    def detect_anomalies(self, timeline_buckets: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Run Isolation Forest + deterministic statistical checks on parsed log windows."""
        if not timeline_buckets:
            return []

        df = self.extract_features(timeline_buckets)
        X = df[FEATURE_COLUMNS].to_numpy(dtype=float)

        if len(df) >= DOCUMENTED_THRESHOLDS["min_windows_for_isolation_forest"]:
            # Fit on combined baseline + current log windows or current windows when sufficient
            model = IsolationForest(
                n_estimators=DOCUMENTED_THRESHOLDS["isolation_forest_n_estimators"],
                contamination=min(0.25, max(0.08, 1.5 / len(df))),
                random_state=DOCUMENTED_THRESHOLDS["isolation_forest_random_state"],
            )
            preds = model.fit_predict(X)
            raw_scores = -model.decision_function(X)
        else:
            baseline_model = self.load_or_train_model()
            preds = baseline_model.predict(X)
            raw_scores = -baseline_model.decision_function(X)

        err_mean = float(df["error_and_critical"].mean())
        err_std = float(df["error_and_critical"].std(ddof=0))

        findings: List[Dict[str, Any]] = []
        for idx, row in df.iterrows():
            reasons: List[str] = []
            iforest_flag = int(preds[idx]) == -1
            score = float(raw_scores[idx])

            if err_std > 0:
                z_score = (float(row["error_and_critical"]) - err_mean) / err_std
                if z_score >= DOCUMENTED_THRESHOLDS["error_spike_zscore_threshold"] and row["error_and_critical"] >= 3:
                    reasons.append(
                        f"Sudden error frequency spike ({int(row['error_and_critical'])} errors, z-score={z_score:.2f})"
                    )
            if float(row["error_ratio"]) >= DOCUMENTED_THRESHOLDS["high_error_ratio_threshold"] and row["error_and_critical"] >= 2:
                reasons.append(
                    f"Abnormal severity distribution ({row['error_ratio'] * 100:.1f}% error/critical events)"
                )
            if float(row["critical"]) >= DOCUMENTED_THRESHOLDS["critical_burst_threshold"]:
                reasons.append(
                    f"Elevated CRITICAL event burst ({int(row['critical'])} critical events)"
                )
            if float(row["repeated_pattern_ratio"]) >= 0.7 and row["error_and_critical"] >= 4:
                reasons.append(
                    f"Abnormal recurring error loop (repeat ratio={row['repeated_pattern_ratio']:.2f})"
                )

            # Flag if Isolation Forest flagged it AND there are actual errors/severity signals, or strong rule hit
            is_anom = (iforest_flag and (row["error_and_critical"] >= 2 or row["severity_score"] >= 1.5)) or bool(reasons)
            if is_anom:
                if iforest_flag and not reasons:
                    reasons.append(
                        f"Multivariate Isolation Forest outlier (anomaly_score={score:.3f})"
                    )
                elif iforest_flag:
                    reasons.append(f"Confirmed by Isolation Forest (score={score:.3f})")

                findings.append(
                    {
                        "window_label": str(row["window"]),
                        "anomaly_score": round(max(0.0, score), 4),
                        "is_anomaly": True,
                        "reasons": reasons,
                        "metrics": {
                            "total_events": float(row["total"]),
                            "error_count": float(row["error"]),
                            "critical_count": float(row["critical"]),
                            "error_ratio": round(float(row["error_ratio"]), 3),
                            "severity_score": round(float(row["severity_score"]), 3),
                            "repeated_pattern_ratio": round(float(row["repeated_pattern_ratio"]), 3),
                        },
                        "classification": "statistical_anomaly",
                        "disclaimer": (
                            "Statistical log anomaly detected by Isolation Forest / threshold analysis; "
                            "not a confirmed security or outage incident until verified by an engineer."
                        ),
                    }
                )

        findings.sort(key=lambda f: f["anomaly_score"], reverse=True)
        return findings

    def evaluate_model(self) -> Dict[str, Any]:
        """Evaluate Isolation Forest against a held-out synthetic labeled operational log dataset."""
        train_df, _ = self.generate_synthetic_benchmark_dataset(seed=42)
        eval_df, y_true = self.generate_synthetic_benchmark_dataset(seed=99)

        model = IsolationForest(
            n_estimators=DOCUMENTED_THRESHOLDS["isolation_forest_n_estimators"],
            contamination=DOCUMENTED_THRESHOLDS["isolation_forest_contamination"],
            random_state=DOCUMENTED_THRESHOLDS["isolation_forest_random_state"],
        )
        model.fit(train_df[FEATURE_COLUMNS].to_numpy(dtype=float))
        raw_pred = model.predict(eval_df[FEATURE_COLUMNS].to_numpy(dtype=float))
        y_pred = (raw_pred == -1).astype(int)

        return {
            "model_name": "isolation_forest_logs_v1",
            "algorithm": "Scikit-learn IsolationForest + Deterministic Window Features",
            "dataset_name": "synthetic_it_ops_log_windows_120_seed99",
            "total_windows": int(len(y_true)),
            "labeled_anomalies": int(y_true.sum()),
            "predicted_anomalies": int(y_pred.sum()),
            "precision": round(float(precision_score(y_true, y_pred, zero_division=0)), 4),
            "recall": round(float(recall_score(y_true, y_pred, zero_division=0)), 4),
            "f1_score": round(float(f1_score(y_true, y_pred, zero_division=0)), 4),
            "accuracy": round(float(accuracy_score(y_true, y_pred)), 4),
            "thresholds": DOCUMENTED_THRESHOLDS,
            "evaluated_at": datetime.now(timezone.utc),
        }


anomaly_service = LogAnomalyDetectionService()
