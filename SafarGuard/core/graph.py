import math

def haversine_distance(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371.0
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    delta_phi = math.radians(lat2 - lat1)
    delta_lambda = math.radians(lon2 - lon1)

    a = math.sin(delta_phi / 2.0) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(delta_lambda / 2.0) ** 2
    c = 2.0 * math.atan2(math.sqrt(a), math.sqrt(1.0 - a))
    return r * c

class Node:
    __slots__ = ("node_id", "name", "latitude", "longitude")

    def __init__(self, node_id: str, name: str, latitude: float, longitude: float):
        self.node_id = node_id
        self.name = name
        self.latitude = latitude
        self.longitude = longitude

class Edge:
    __slots__ = ("segment_id", "u", "v", "length_km", "road_name", "road_type", "surface_condition", 
                 "speed_limit", "lanes", "traffic_density", "lighting", "junction_count", "risk_score")

    def __init__(self, segment_id: str, u: str, v: str, length_km: float, **attributes):
        self.segment_id = segment_id
        self.u = u
        self.v = v
        self.length_km = length_km
        self.road_name = attributes.get("road_name", "City Street")
        self.road_type = attributes.get("road_type", "Local")
        self.surface_condition = attributes.get("surface_condition", "Good")
        self.speed_limit = attributes.get("speed_limit", 50)
        self.lanes = attributes.get("lanes", 2)
        self.traffic_density = attributes.get("traffic_density", "Medium")
        self.lighting = attributes.get("lighting", "Good")
        self.junction_count = attributes.get("junction_count", 2)
        self.risk_score = attributes.get("risk_score", 0.0)

class RoadNetwork:
    def __init__(self):
        self.nodes: dict[str, Node] = {}
        self.edges: dict[str, Edge] = {}
        self.adjacency: dict[str, list[tuple[str, float, str]]] = {}

    def add_node(self, node_id: str, name: str, latitude: float, longitude: float):
        self.nodes[node_id] = Node(node_id, name, latitude, longitude)
        if node_id not in self.adjacency:
            self.adjacency[node_id] = []

    def add_edge(self, segment_id: str, u: str, v: str, length_km: float, bidirectional: bool = True, **attributes):
        if u not in self.nodes or v not in self.nodes:
            raise ValueError(f"Cannot add edge {segment_id}: node {u} or {v} does not exist.")

        min_dist = self.haversine(u, v)
        if length_km < min_dist:
            length_km = round(min_dist * 1.05, 3)

        edge = Edge(segment_id, u, v, length_km, **attributes)
        self.edges[segment_id] = edge

        self.adjacency[u].append((v, length_km, segment_id))
        if bidirectional:
            self.adjacency[v].append((u, length_km, segment_id))

    def haversine(self, u: str, v: str) -> float:
        node_u = self.nodes[u]
        node_v = self.nodes[v]
        return haversine_distance(node_u.latitude, node_u.longitude, node_v.latitude, node_v.longitude)

    def get_neighbors(self, node_id: str) -> list[tuple[str, float, str]]:
        return self.adjacency.get(node_id, [])

    def get_edge(self, segment_id: str) -> Edge | None:
        return self.edges.get(segment_id)

    def update_edge_risk(self, segment_id: str, risk_score: float):
        if segment_id in self.edges:
            self.edges[segment_id].risk_score = risk_score
