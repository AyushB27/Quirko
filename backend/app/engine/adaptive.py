"""Adaptive teaching technique selector driven by observed student performance."""

from app.engine.types import (
    CORE_TECHNIQUES,
    ConceptType,
    DebuggerDiagnosis,
    RecommendationResult,
    Technique,
    TechniqueScore,
    TechniqueStatsRecord,
)

# Base affinity weights by concept taxonomy
CONCEPT_TYPE_AFFINITY: dict[ConceptType, dict[Technique, float]] = {
    "abstract_mechanism": {
        "analogy": 0.35,
        "absurd_story": 0.28,
        "feynman_teach_back": 0.22,
        "comparison_table": 0.15,
        "active_recall": 0.10,
        "mnemonic": 0.05,
    },
    "ordered_list": {
        "mnemonic": 0.38,
        "absurd_story": 0.30,
        "active_recall": 0.20,
        "comparison_table": 0.12,
        "analogy": 0.10,
        "feynman_teach_back": 0.08,
    },
    "comparative": {
        "comparison_table": 0.40,
        "analogy": 0.28,
        "active_recall": 0.20,
        "feynman_teach_back": 0.15,
        "absurd_story": 0.10,
        "mnemonic": 0.05,
    },
    "procedure": {
        "feynman_teach_back": 0.34,
        "active_recall": 0.30,
        "analogy": 0.22,
        "absurd_story": 0.12,
        "comparison_table": 0.10,
        "mnemonic": 0.08,
    },
}


class AdaptiveTechniqueSelector:
    """Ranks Core 6 teaching techniques using concept structure, debugger state, and outcomes."""

    def recommend(
        self,
        *,
        concept_type: ConceptType,
        stats_by_technique: dict[Technique, TechniqueStatsRecord] | None = None,
        diagnosis: DebuggerDiagnosis | None = None,
        last_failed_technique: Technique | None = None,
        preferred_technique: Technique | None = None,
        understanding_score: float = 0.0,
    ) -> RecommendationResult:
        stats = stats_by_technique or {}
        scored: list[TechniqueScore] = []

        for technique in CORE_TECHNIQUES:
            score = CONCEPT_TYPE_AFFINITY[concept_type][technique]
            reasons: list[str] = [f"fits {concept_type.replace('_', ' ')}"]

            # 1. Bayesian-smoothed empirical effectiveness: (passes + 2) / (attempts + 4)
            stat = stats.get(technique)
            if stat is not None:
                effectiveness = (stat.subsequent_passes + 2.0) / (stat.attempts + 4.0)
                score += (effectiveness - 0.5) * 0.45
                if stat.attempts >= 2 and effectiveness > 0.6:
                    reasons.append("high past recall success")
                if stat.rejections > 0:
                    score -= min(0.25, stat.rejections * 0.08)
                    reasons.append("adjusted for prior rejection")

            # 2. Active debugger intervention override
            if diagnosis and diagnosis.should_intervene:
                if diagnosis.error_category == "concept_confusion":
                    if technique == "comparison_table":
                        score += 0.60
                        reasons.append("directly resolves concept confusion")
                    elif technique == "analogy":
                        score += 0.35
                        reasons.append("contrasts confused mechanisms")
                elif diagnosis.error_category == "conceptual_misunderstanding":
                    if technique == "feynman_teach_back":
                        score += 0.50
                        reasons.append("surfaces causal gaps via teach-back")
                    elif technique == "analogy":
                        score += 0.35
                        reasons.append("reframes underlying intuition")
                elif diagnosis.error_category == "missing_prerequisite":
                    if technique == "analogy":
                        score += 0.35
                        reasons.append("builds foundational intuition")

            # 3. Shift toward recall/teach-back once baseline understanding exists
            if understanding_score >= 0.6 and technique in ("active_recall", "feynman_teach_back"):
                score += 0.18
                reasons.append("reinforces independent recall")

            # 4. Student autonomy bonus (respected unless contradicted by repeated failure)
            if preferred_technique == technique and technique != last_failed_technique:
                score += 0.15
                reasons.append("matches student preference")

            # 5. Cooldown penalty when a technique just failed to prevent repeating the same approach
            if last_failed_technique == technique:
                score -= 0.55
                reasons.append("cooling down after prior failed recall")

            scored.append(
                TechniqueScore(
                    technique=technique,
                    score=round(score, 4),
                    reason="; ".join(reasons),
                )
            )

        scored.sort(key=lambda item: item.score, reverse=True)
        top = scored[0]
        return RecommendationResult(
            recommended=top.technique,
            ranked=scored,
            reason=f"Recommended {top.technique}: {top.reason}.",
        )
