import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix
from sklearn.model_selection import StratifiedKFold, cross_val_score, train_test_split
from sklearn.tree import DecisionTreeClassifier, export_text

from core.data_loader import build_preprocessor, extract_features
from core.graph import RoadNetwork
from core.ai_route_player import compute_route_comparison

SEVERITY_WEIGHTS = {"minor": 1.0, "serious": 3.0, "fatal": 5.0}
RISK_NUMERICAL_MAP = {"Low": 0.0, "Medium": 0.5, "High": 1.0}


def calculate_segment_risk_scores(roads_df: pd.DataFrame, accidents_df: pd.DataFrame) -> pd.DataFrame:
    weights = accidents_df["severity"].map(lambda s: SEVERITY_WEIGHTS.get(str(s).lower(), 1.0))
    grouped = (
        accidents_df.assign(weight=weights)
        .groupby(["segment_id", "time_period"], sort=False)["weight"]
        .sum()
        .to_dict()
    )

    records = []
    for road in roads_df.itertuples(index=False):
        seg_id, length = road.segment_id, max(float(road.length_km), 0.1)
        for period in ("morning", "afternoon", "evening", "night"):
            rate = grouped.get((seg_id, period), 0.0) / length
            records.append({
                "segment_id": seg_id, "time_period": period,
                "road_type": road.road_type, "surface_condition": road.surface_condition,
                "speed_limit": road.speed_limit, "lanes": road.lanes,
                "traffic_density": road.traffic_density, "lighting": road.lighting,
                "junction_count": road.junction_count, "raw_rate_per_km": rate,
            })

    df = pd.DataFrame(records)
    p33, p66 = df["raw_rate_per_km"].quantile(0.33), df["raw_rate_per_km"].quantile(0.66)
    cats = df["raw_rate_per_km"].apply(lambda r: ("Low", 0.0) if r <= p33 else (("Medium", 0.5) if r <= p66 else ("High", 1.0)))
    df["risk_category"] = [c[0] for c in cats]
    df["risk_score"] = [c[1] for c in cats]
    return df


class RiskClassifierPipeline:
    def __init__(self, max_depth: int = 4, random_state: int = 42):
        self.max_depth = max_depth
        self.random_state = random_state
        self.preprocessor = build_preprocessor()
        self.model = DecisionTreeClassifier(max_depth=max_depth, random_state=random_state)
        self.rf_model = RandomForestClassifier(n_estimators=25, max_depth=max_depth, random_state=random_state)
        self.lr_model = LogisticRegression(max_iter=1000, random_state=random_state)
        self.classes_ = ["Low", "Medium", "High"]
        self.feature_names_out_ = []
        self.metrics = {}
        self.is_trained = False

    def train(self, training_df: pd.DataFrame) -> dict:
        X_encoded = self.preprocessor.fit_transform(extract_features(training_df))
        self.feature_names_out_ = self.preprocessor.get_feature_names_out()
        y = training_df["risk_category"].values

        X_train, X_test, y_train, y_test = train_test_split(
            X_encoded, y, test_size=0.20, random_state=self.random_state, stratify=y
        )
        self.model.fit(X_train, y_train)
        self.rf_model.fit(X_train, y_train)
        self.lr_model.fit(X_train, y_train)

        y_pred = self.model.predict(X_test)
        cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=self.random_state)
        dt_cv = cross_val_score(self.model, X_encoded, y, cv=cv, scoring="accuracy")

        importances = sorted(zip(self.feature_names_out_, self.model.feature_importances_), key=lambda x: x[1], reverse=True)
        self.metrics = {
            "dt_accuracy": accuracy_score(y_test, y_pred),
            "rf_accuracy": accuracy_score(y_test, self.rf_model.predict(X_test)),
            "lr_accuracy": accuracy_score(y_test, self.lr_model.predict(X_test)),
            "dt_cv_mean": float(np.mean(dt_cv)),
            "dt_cv_std": float(np.std(dt_cv)),
            "classification_report": classification_report(y_test, y_pred, output_dict=True, zero_division=0),
            "confusion_matrix": confusion_matrix(y_test, y_pred, labels=self.classes_).tolist(),
            "feature_importances": importances[:10],
            "tree_rules": export_text(self.model, feature_names=list(self.feature_names_out_)),
            "classes": self.classes_,
        }
        self.is_trained = True
        return self.metrics

    def predict_segment_risks(self, roads_df: pd.DataFrame, time_period: str = "evening") -> dict[str, float]:
        if not self.is_trained:
            raise RuntimeError("Model must be trained before predicting.")

        df_eval = roads_df[["segment_id", "road_type", "surface_condition", "speed_limit", "lanes", "traffic_density", "lighting", "junction_count"]].copy()
        df_eval["time_period"] = time_period
        X_enc = self.preprocessor.transform(extract_features(df_eval))

        dt_probs, lr_probs = self.model.predict_proba(X_enc), self.lr_model.predict_proba(X_enc)
        dt_cls, lr_cls = list(self.model.classes_), list(self.lr_model.classes_)

        def expected_risk(probs_row, classes):
            return sum(float(p) * RISK_NUMERICAL_MAP.get(c, 0.5) for p, c in zip(probs_row, classes))

        result = {}
        for idx, row in df_eval.reset_index(drop=True).iterrows():
            base_r = 0.65 * expected_risk(dt_probs[idx], dt_cls) + 0.35 * expected_risk(lr_probs[idx], lr_cls)
            lighting, density, speed = str(row["lighting"]), str(row["traffic_density"]), float(row["speed_limit"])

            if time_period == "night":
                base_r += 0.22 if lighting in ("Poor", "None") else -0.08
            elif time_period == "evening":
                base_r += 0.14 if density == "High" else (0.05 if density == "Medium" else 0.0)
            elif time_period == "morning":
                if density == "High" and str(row["road_type"]) in ("Arterial", "Local"):
                    base_r += 0.12
                elif speed >= 70:
                    base_r -= 0.06
            elif time_period == "afternoon":
                base_r += -0.10 + (0.06 if speed >= 70 else 0.0)

            result[row["segment_id"]] = round(float(np.clip(base_r, 0.0, 1.0)), 3)
        return result

    def predict_single_scenario(self, road_attributes: dict) -> dict:
        if not self.is_trained:
            raise RuntimeError("Model must be trained before predicting.")

        attrs = dict(road_attributes)
        if attrs.get("surface_condition") == "Broken / Potholed":
            attrs["surface_condition"] = "Poor"

        X_enc = self.preprocessor.transform(extract_features(pd.DataFrame([attrs])))
        hazard_flags = []
        if road_attributes.get("lighting") in ("Poor", "None") and road_attributes.get("time_period") == "night":
            hazard_flags.append("Nighttime darkness with inadequate street lighting (+2.4x crash multiplier)")
        if road_attributes.get("surface_condition") in ("Broken / Potholed", "Poor", "Fair"):
            hazard_flags.append("Degraded asphalt road surface causing hazardous braking")
        if int(road_attributes.get("junction_count", 0)) >= 3:
            hazard_flags.append(f"{road_attributes.get('junction_count')} unplanned street cuts / U-turns (#1 crash trigger in Multan)")
        if int(road_attributes.get("speed_limit", 50)) >= 70:
            hazard_flags.append("High vehicle design speed (≥70 km/h) elevating accident severity to fatal/serious")
        if road_attributes.get("traffic_density") == "High":
            hazard_flags.append("High traffic density with mixed vehicular traffic")

        return {
            "dt_prediction": self.model.predict(X_enc)[0],
            "dt_probabilities": dict(zip(self.model.classes_, self.model.predict_proba(X_enc)[0])),
            "lr_prediction": self.lr_model.predict(X_enc)[0],
            "lr_probabilities": dict(zip(self.lr_model.classes_, self.lr_model.predict_proba(X_enc)[0])),
            "rf_prediction": self.rf_model.predict(X_enc)[0],
            "rf_probabilities": dict(zip(self.rf_model.classes_, self.rf_model.predict_proba(X_enc)[0])),
            "hazard_flags": hazard_flags,
        }


def run_experiment_e1_e2(network: RoadNetwork, segment_risks: dict, test_pairs: list[tuple[str, str]]) -> list[dict]:
    results = []
    for start, dest in test_pairs:
        comp = compute_route_comparison(network, start, dest, lambda_risk=2.0, segment_risks=segment_risks)
        results.append({
            "start_node": start, "dest_node": dest,
            "shortest_dist_km": comp.shortest_route.total_distance_km,
            "safest_dist_km": comp.safest_route.total_distance_km,
            "extra_dist_km": comp.extra_distance_km,
            "extra_dist_pct": comp.extra_distance_pct,
            "risk_reduction_pct": comp.risk_cost_reduction_pct,
            "shortest_high_risk_segs": comp.shortest_high_risk_count,
            "safest_high_risk_segs": comp.safest_high_risk_count,
        })
    return results
