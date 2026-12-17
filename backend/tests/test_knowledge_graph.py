"""Unit tests for knowledge-graph DAG validation and concept prioritization."""

from app.engine.knowledge_graph import (
    break_prerequisite_cycles,
    find_weak_prerequisites,
    next_recommended_concepts,
    topological_order,
)
from app.engine.types import ConceptEdge, ConceptMasteryRecord


def test_break_prerequisite_cycles_drops_weakest_edge() -> None:
    edges = [
        ConceptEdge("tx", "atomicity", "prerequisite", weight=0.95),
        ConceptEdge("atomicity", "isolation", "prerequisite", weight=0.80),
        ConceptEdge("isolation", "tx", "prerequisite", weight=0.30),
        ConceptEdge("atomicity", "isolation", "often_confused_with", weight=1.0),
    ]
    kept, removed = break_prerequisite_cycles(edges)
    assert len(removed) == 1
    assert removed[0].source_concept_id == "isolation"
    assert removed[0].target_concept_id == "tx"

    order = topological_order(["tx", "atomicity", "isolation"], kept)
    assert order == ["tx", "atomicity", "isolation"]


def test_next_recommended_prioritizes_struggling_and_unblocked_concepts() -> None:
    edges = [
        ConceptEdge("tx", "atomicity", "prerequisite", weight=1.0),
        ConceptEdge("tx", "isolation", "prerequisite", weight=1.0),
    ]
    mastery = {
        "tx": ConceptMasteryRecord("tx", state="retained", understanding_score=0.9),
        "atomicity": ConceptMasteryRecord("atomicity", state="struggling", understanding_score=0.35),
        "isolation": ConceptMasteryRecord("isolation", state="not_explored", understanding_score=0.0),
    }
    assert find_weak_prerequisites("atomicity", edges, mastery) == []
    recs = next_recommended_concepts(["tx", "atomicity", "isolation"], edges, mastery, limit=2)
    assert recs[0] == "atomicity"
    assert recs[1] == "isolation"
