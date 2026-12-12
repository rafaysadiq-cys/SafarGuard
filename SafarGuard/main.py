import os
import sys

BASE_DIR = sys._MEIPASS if (getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS")) else os.path.abspath(os.path.dirname(__file__))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)
os.chdir(BASE_DIR)

from gui.theme import enable_high_dpi
from core.data_loader import load_network
from core.risk_model import calculate_segment_risk_scores, RiskClassifierPipeline
from gui.app import SafeRouteDashboard


def main():
    if os.name == "nt":
        try:
            import ctypes
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("airuniversity.safarguard.ai.1.0")
        except Exception:
            pass
    enable_high_dpi()

    print("[1/3] Loading road network and accident records...")
    network, roads_df, accidents_df, locations_data = load_network(data_dir="data")
    print(f"      Loaded {len(locations_data)} junctions, {len(roads_df)} road segments, {len(accidents_df)} accident records.")

    print("[2/3] Computing severity-weighted risk scores & training ML models...")
    scored_df = calculate_segment_risk_scores(roads_df, accidents_df)
    classifier = RiskClassifierPipeline(max_depth=4, random_state=42)
    metrics = classifier.train(scored_df)
    print(f"      Decision Tree Test Accuracy:   {metrics['dt_accuracy']*100:.1f}%")
    print(f"      Logistic Regression Accuracy:  {metrics['lr_accuracy']*100:.1f}%")
    print(f"      Random Forest Test Accuracy:   {metrics['rf_accuracy']*100:.1f}%")
    print(f"      5-Fold Cross-Validation (DT):  {metrics['dt_cv_mean']*100:.1f}% +/- {metrics['dt_cv_std']*100:.1f}%")

    if "--headless" in sys.argv or "--test-run" in sys.argv:
        print("[3/3] Headless verification passed successfully.")
        return 0

    print("[3/3] Launching SafarGuard AI Desktop Interface...")
    app = SafeRouteDashboard(network, locations_data, roads_df, accidents_df, classifier)
    app.mainloop()
    return 0


if __name__ == "__main__":
    sys.exit(main())
