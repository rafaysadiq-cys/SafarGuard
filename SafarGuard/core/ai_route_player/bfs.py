from collections import deque
import time

from core.graph import RoadNetwork
from core.ai_route_player.astar import (
    SearchStep, SearchResult, _reconstruct_partial_path, _reconstruct_final_path,
)


def bfs_search(
    network: RoadNetwork,
    start_node: str,
    dest_node: str,
    lambda_risk: float = 2.0,
    segment_risks: dict[str, float] | None = None,
) -> SearchResult:
    """Breadth-First Search minimizing number of road segments (hops)."""
    t_start = time.perf_counter()
    if start_node not in network.nodes or dest_node not in network.nodes:
        return SearchResult([], [], 0.0, 0.0, 0, (time.perf_counter() - t_start) * 1000, [], False, "Start or destination node not in network.")
    if start_node == dest_node:
        return SearchResult([start_node], [], 0.0, 0.0, 0, (time.perf_counter() - t_start) * 1000, [], True, "")

    queue = deque([start_node])
    visited = {start_node}
    came_from: dict[str, tuple[str, str, float, float]] = {}
    g_scores = {start_node: 0.0}
    trace: list[SearchStep] = []
    nodes_expanded = 0

    while queue:
        current = queue.popleft()
        nodes_expanded += 1
        open_snapshot = [(n, round(g_scores.get(n, 0.0), 3)) for n in queue]

        trace.append(SearchStep(
            step_num=nodes_expanded,
            current_node=current,
            open_set=open_snapshot,
            closed_set=set(visited),
            g_scores={k: round(v, 3) for k, v in g_scores.items()},
            f_scores={k: round(v, 3) for k, v in g_scores.items()},
            h_scores={},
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
            if neighbor in visited:
                continue
            visited.add(neighbor)
            if segment_risks and segment_id in segment_risks:
                risk = segment_risks[segment_id]
            else:
                edge = network.get_edge(segment_id)
                risk = edge.risk_score if edge else 0.0
            edge_cost = length_km * (1.0 + lambda_risk * risk)
            g_scores[neighbor] = g_scores[current] + edge_cost
            came_from[neighbor] = (current, segment_id, length_km, edge_cost)
            queue.append(neighbor)

    return SearchResult([], [], 0.0, 0.0, nodes_expanded, (time.perf_counter() - t_start) * 1000, trace, False, "No valid route found.")
