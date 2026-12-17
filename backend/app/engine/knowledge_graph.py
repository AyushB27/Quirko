"""Deterministic knowledge-graph DAG validation, topological ordering, and gap analysis."""

from collections import defaultdict, deque

from app.engine.types import ConceptEdge, ConceptMasteryRecord, LearningState

STATE_PRIORITY: dict[LearningState, int] = {
    "struggling": 0,
    "needs_revision": 1,
    "learning": 2,
    "not_explored": 3,
    "retained": 4,
}


def break_prerequisite_cycles(edges: list[ConceptEdge]) -> tuple[list[ConceptEdge], list[ConceptEdge]]:
    """Ensure prerequisite edges form a DAG by removing lowest-weight cycle edges.

    Returns (kept_edges, removed_edges). Non-prerequisite edges are preserved unchanged.
    """
    prereq_edges = [e for e in edges if e.edge_type == "prerequisite" and e.source_concept_id != e.target_concept_id]
    other_edges = [e for e in edges if e.edge_type != "prerequisite"]

    # Sort descending by weight so higher-confidence prerequisites are kept first
    prereq_edges.sort(key=lambda e: e.weight, reverse=True)
    kept: list[ConceptEdge] = []
    removed: list[ConceptEdge] = []

    adj: dict[str, set[str]] = defaultdict(set)
    for edge in prereq_edges:
        # Adding source -> target creates a cycle iff source is reachable from target
        if _is_reachable(adj, start=edge.target_concept_id, target=edge.source_concept_id):
            removed.append(edge)
        else:
            kept.append(edge)
            adj[edge.source_concept_id].add(edge.target_concept_id)

    return kept + other_edges, removed


def topological_order(concept_ids: list[str], edges: list[ConceptEdge]) -> list[str]:
    """Return concept IDs in deterministic topological prerequisite order."""
    in_degree: dict[str, int] = {cid: 0 for cid in concept_ids}
    adj: dict[str, list[str]] = defaultdict(list)

    for edge in edges:
        if edge.edge_type != "prerequisite":
            continue
        if edge.source_concept_id in in_degree and edge.target_concept_id in in_degree:
            adj[edge.source_concept_id].append(edge.target_concept_id)
            in_degree[edge.target_concept_id] += 1

    queue = deque(sorted(cid for cid, deg in in_degree.items() if deg == 0))
    ordered: list[str] = []

    while queue:
        node = queue.popleft()
        ordered.append(node)
        for nxt in sorted(adj[node]):
            in_degree[nxt] -= 1
            if in_degree[nxt] == 0:
                queue.append(nxt)

    # Append any remaining nodes gracefully if caller passed an uncleaned cyclic graph
    seen = set(ordered)
    for cid in concept_ids:
        if cid not in seen:
            ordered.append(cid)

    return ordered


def find_weak_prerequisites(
    concept_id: str,
    edges: list[ConceptEdge],
    mastery_map: dict[str, ConceptMasteryRecord],
    *,
    understanding_threshold: float = 0.45,
) -> list[str]:
    """Return direct prerequisite IDs that are not yet sufficiently understood."""
    prereq_ids = [
        e.source_concept_id
        for e in edges
        if e.edge_type == "prerequisite" and e.target_concept_id == concept_id
    ]
    weak: list[str] = []
    for pid in prereq_ids:
        rec = mastery_map.get(pid)
        if rec is None:
            weak.append(pid)
        elif rec.state in ("not_explored", "struggling") or rec.understanding_score < understanding_threshold:
            weak.append(pid)
    return weak


def next_recommended_concepts(
    concept_ids: list[str],
    edges: list[ConceptEdge],
    mastery_map: dict[str, ConceptMasteryRecord],
    *,
    limit: int = 3,
) -> list[str]:
    """Select highest-priority concepts ready for study or revision."""
    topo = topological_order(concept_ids, edges)
    topo_rank = {cid: idx for idx, cid in enumerate(topo)}

    candidates: list[tuple[int, int, str]] = []
    for cid in concept_ids:
        rec = mastery_map.get(cid)
        state: LearningState = rec.state if rec else "not_explored"
        if state == "retained":
            continue
        weak_prereqs = find_weak_prerequisites(cid, edges, mastery_map)
        # Penalize concepts blocked by weak prerequisites unless they are already struggling
        prereq_penalty = 10 if (weak_prereqs and state == "not_explored") else 0
        candidates.append((STATE_PRIORITY[state] + prereq_penalty, topo_rank[cid], cid))

    candidates.sort()
    return [cid for _, _, cid in candidates[:limit]]


def _is_reachable(adj: dict[str, set[str]], *, start: str, target: str) -> bool:
    if start == target:
        return True
    visited: set[str] = set()
    stack = [start]
    while stack:
        curr = stack.pop()
        if curr == target:
            return True
        if curr in visited:
            continue
        visited.add(curr)
        stack.extend(adj.get(curr, ()))
    return False
