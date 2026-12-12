import json
import os
import sys
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import OneHotEncoder
from core.graph import RoadNetwork, haversine_distance

BASE_DIR = sys._MEIPASS if (getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS")) else os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_DATA_DIR = os.path.join(BASE_DIR, "data")

CATEGORICAL_FEATURES = ["road_type", "surface_condition", "traffic_density", "lighting", "time_period"]
NUMERICAL_FEATURES = ["speed_limit", "lanes", "junction_count"]


def build_preprocessor() -> ColumnTransformer:
    return ColumnTransformer(
        transformers=[
            ("cat", OneHotEncoder(handle_unknown="ignore", sparse_output=False), CATEGORICAL_FEATURES),
            ("num", "passthrough", NUMERICAL_FEATURES),
        ]
    )


def extract_features(df: pd.DataFrame) -> pd.DataFrame:
    return df[CATEGORICAL_FEATURES + NUMERICAL_FEATURES].copy()


def load_network(data_dir: str | None = None) -> tuple[RoadNetwork, pd.DataFrame, pd.DataFrame, list[dict]]:
    data_dir = data_dir or DEFAULT_DATA_DIR
    with open(os.path.join(data_dir, "locations.json"), "r", encoding="utf-8") as f:
        locations_data = json.load(f)

    roads_df = pd.read_csv(os.path.join(data_dir, "roads.csv"))
    accidents_df = pd.read_csv(os.path.join(data_dir, "accidents.csv"))

    network = RoadNetwork()
    valid_nodes = set()
    for loc in locations_data:
        network.add_node(loc["node_id"], loc["name"], float(loc["latitude"]), float(loc["longitude"]))
        valid_nodes.add(loc["node_id"])

    for _, row in roads_df.iterrows():
        u, v = str(row["from_node"]), str(row["to_node"])
        if u not in valid_nodes or v not in valid_nodes:
            continue
        network.add_edge(
            segment_id=str(row["segment_id"]),
            u=u,
            v=v,
            length_km=float(row["length_km"]),
            bidirectional=True,
            road_name=str(row.get("road_name", "Road Segment")),
            road_type=str(row.get("road_type", "Local")),
            surface_condition=str(row.get("surface_condition", "Good")),
            speed_limit=int(row.get("speed_limit", 50)),
            lanes=int(row.get("lanes", 2)),
            traffic_density=str(row.get("traffic_density", "Medium")),
            lighting=str(row.get("lighting", "Good")),
            junction_count=int(row.get("junction_count", 2)),
            risk_score=0.0,
        )

    return network, roads_df, accidents_df, locations_data


def save_new_location(
    name: str,
    latitude: float,
    longitude: float,
    connect_to_id: str,
    road_type: str = "Arterial",
    surface_condition: str = "Good",
    lighting: str = "Good",
    speed_limit: int = 50,
    traffic_density: str = "Medium",
    lanes: int = 2,
    junction_count: int = 2,
    data_dir: str | None = None,
) -> tuple[dict, dict]:
    """Persist a new location and its connecting road segment to locations.json & roads.csv."""
    data_dir = data_dir or DEFAULT_DATA_DIR
    locs_path = os.path.join(data_dir, "locations.json")
    roads_path = os.path.join(data_dir, "roads.csv")

    with open(locs_path, "r", encoding="utf-8") as f:
        locations_data = json.load(f)
    roads_df = pd.read_csv(roads_path)

    existing_n = [int(str(l["node_id"])[1:]) for l in locations_data if str(l["node_id"]).startswith("N") and str(l["node_id"])[1:].isdigit()]
    new_nid = f"N{(max(existing_n) + 1) if existing_n else 1:02d}"

    existing_s = [int(str(s)[1:]) for s in roads_df["segment_id"] if str(s).startswith("S") and str(s)[1:].isdigit()]
    new_sid = f"S{(max(existing_s) + 1) if existing_s else 1:02d}"

    target_loc = next((l for l in locations_data if l["node_id"] == connect_to_id), locations_data[0])
    dist_km = round(max(0.3, haversine_distance(latitude, longitude, float(target_loc["latitude"]), float(target_loc["longitude"]))), 2)

    new_loc = {
        "node_id": new_nid,
        "name": name.strip(),
        "latitude": round(float(latitude), 6),
        "longitude": round(float(longitude), 6),
        "major": True,
    }
    locations_data.append(new_loc)
    with open(locs_path, "w", encoding="utf-8") as f:
        json.dump(locations_data, f, indent=2)

    new_road = {
        "segment_id": new_sid,
        "from_node": new_nid,
        "to_node": target_loc["node_id"],
        "road_name": f"{name.strip()} Link",
        "length_km": dist_km,
        "road_type": road_type,
        "surface_condition": surface_condition,
        "speed_limit": int(speed_limit),
        "lanes": int(lanes),
        "traffic_density": traffic_density,
        "lighting": lighting,
        "junction_count": int(junction_count),
    }
    roads_df = pd.concat([roads_df, pd.DataFrame([new_road])], ignore_index=True)
    roads_df.to_csv(roads_path, index=False)

    return new_loc, new_road
