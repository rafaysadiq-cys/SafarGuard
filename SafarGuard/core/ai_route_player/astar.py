import heapq
import time
from dataclasses import dataclass, field
from core.graph import RoadNetwork


@dataclass
class SearchStep:
    step_num: int
    current_node: str
    open_set: list[tuple[str, float]]
    closed_set: set[str]
    g_scores: dict[str, float]
    f_scores: dict[str, float]
    h_scores: dict[str, float]
    current_path: list[str] = field(default_factory=list)


@dataclass
class SearchResult:
    path: list[str]
    segment_ids: list[str]
    total_distance_km: float
    total_cost: float
    nodes_expanded: int
    execution_time_ms: float
    trace: list[SearchStep]
    success: bool
    error_message: str = ""


def _reconstruct_partial_path(current: str, came_from: dict) -> list[str]:
    path = [current]
    while current in came_from:
        current = came_from[current][0]
        path.append(current)
    path.reverse()
    return path


def _reconstruct_final_path(dest: str, came_from: dict) -> tuple[list[str], list[str], float, float]:
    path, seg_ids, total_dist, total_cost, cur = [dest], [], 0.0, 0.0, dest
    while cur in came_from:
        parent, seg_id, length_km, edge_cost = came_from[cur]
        path.append(parent)
        seg_ids.append(seg_id)
        total_dist += length_km
        total_cost += edge_cost
        cur = parent
    path.reverse()
    seg_ids.reverse()
    return path, seg_ids, total_dist, total_cost


def graph_search(
    network: RoadNetwork,
    start_node: str,
    dest_node: str,
    lambda_risk: float = 2.0,
    segment_risks: dict[str, float] | None = None,
    use_heuristic: bool = True,
) -> SearchResult:
    """Shared best-first search supporting both A* (use_heuristic=True) and Dijkstra (use_heuristic=False)."""
    t_start = time.perf_counter()
    if start_node not in network.nodes or dest_node not in network.nodes:
        return SearchResult([], [], 0.0, 0.0, 0, (time.perf_counter() - t_start) * 1000, [], False, "Start or destination node not in network.")
    if start_node == dest_node:
        return SearchResult([start_node], [], 0.0, 0.0, 0, (time.perf_counter() - t_start) * 1000, [], True, "")

    tie_counter = 0
    start_h = network.haversine(start_node, dest_node) if use_heuristic else 0.0
    open_pq = [(start_h, start_h, tie_counter, start_node)]

    g_scores = {start_node: 0.0}
    f_scores = {start_node: start_h}
    h_scores = {start_node: start_h}
    came_from: dict[str, tuple[str, str, float, float]] = {}
    closed_set: set[str] = set()
    trace: list[SearchStep] = []
    nodes_expanded = 0

    while open_pq:
        _, _, _, current = heapq.heappop(open_pq)
        if current in closed_set:
            continue

        closed_set.add(current)
        nodes_expanded += 1
        open_snapshot = [(item[3], round(item[0], 3)) for item in open_pq if item[3] not in closed_set]

        trace.append(SearchStep(
            step_num=nodes_expanded,
            current_node=current,
            open_set=open_snapshot,
            closed_set=set(closed_set),
            g_scores={k: round(v, 3) for k, v in g_scores.items()},
            f_scores={k: round(v, 3) for k, v in f_scores.items()},
            h_scores={k: round(v, 3) for k, v in h_scores.items()},
            current_path=_reconstruct_partial_path(current, came_from),
        ))

        if current == dest_node:
            exec_time = (time.perf_counter() - t_start) * 1000
            final_path, seg_ids, total_dist, total_cost = _reconstruct_final_path(current, came_from)
            return SearchResult(
                path=final_path, segment_ids=seg_ids,
                total_distance_km=round(total_dist, 3), total_cost=round(total_cost, 3),
                nodes_expanded=nodes_expanded, execution_time_ms=round(exec_time, 2),
                trace=trace, success=True,
            )

        for neighbor, length_km, segment_id in network.get_neighbors(current):
            if neighbor in closed_set:
                continue
            if segment_risks and segment_id in segment_risks:
                risk = segment_risks[segment_id]
            else:
                edge = network.get_edge(segment_id)
                risk = edge.risk_score if edge else 0.0

            edge_cost = length_km * (1.0 + lambda_risk * risk)
            tentative_g = g_scores[current] + edge_cost

            if neighbor not in g_scores or tentative_g < g_scores[neighbor]:
                g_scores[neighbor] = tentative_g
                h_val = network.haversine(neighbor, dest_node) if use_heuristic else 0.0
                h_scores[neighbor] = h_val
                f_val = tentative_g + h_val
                f_scores[neighbor] = f_val
                came_from[neighbor] = (current, segment_id, length_km, edge_cost)
                tie_counter += 1
                heapq.heappush(open_pq, (f_val, h_val, tie_counter, neighbor))

    exec_time = (time.perf_counter() - t_start) * 1000
    return SearchResult([], [], 0.0, 0.0, nodes_expanded, round(exec_time, 2), trace, False, "No path found to destination.")


def astar_search(network: RoadNetwork, start_node: str, dest_node: str, lambda_risk: float = 2.0, segment_risks: dict[str, float] | None = None) -> SearchResult:
    return graph_search(network, start_node, dest_node, lambda_risk, segment_risks, use_heuristic=True)
