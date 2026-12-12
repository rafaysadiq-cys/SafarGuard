from core.graph import RoadNetwork
from core.ai_route_player.astar import SearchResult, graph_search


def dijkstra_search(
    network: RoadNetwork,
    start_node: str,
    dest_node: str,
    lambda_risk: float = 2.0,
    segment_risks: dict[str, float] | None = None,
) -> SearchResult:
    """Blind shortest/safest path search (heuristic h(n) = 0)."""
    return graph_search(network, start_node, dest_node, lambda_risk, segment_risks, use_heuristic=False)
