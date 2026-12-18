"""Pydantic API request and response schemas for Quirko."""

from typing import Literal

from pydantic import BaseModel, Field


class SignUpRequest(BaseModel):
    display_name: str = Field(min_length=2, max_length=60)
    email: str = Field(min_length=5, max_length=254)
    password: str = Field(min_length=8, max_length=128)


class SignInRequest(BaseModel):
    email: str = Field(min_length=5, max_length=254)
    password: str = Field(min_length=1, max_length=128)


class UserOut(BaseModel):
    id: str
    email: str
    display_name: str
    is_demo: bool = False


class AuthResponse(BaseModel):
    token: str
    expires_at: str
    user: UserOut

from app.engine.types import (
    ConceptType,
    ConfidenceLevel,
    ErrorCategory,
    LearningState,
    QuestionType,
    Technique,
)

LearningTheme = Literal[
    "comedy_absurd",
    "fantasy_adventure",
    "pop_culture",
    "music_rhythm",
    "mystery_detective",
    "sports",
    "minimalist",
    "visual_artistic",
]
ComplexityLevel = Literal["simple", "balanced", "rigorous"]


class SpaceCreateRequest(BaseModel):
    title: str = Field(min_length=1, max_length=160)
    subject: str = Field(min_length=1, max_length=120)
    preferred_theme: LearningTheme = "comedy_absurd"
    complexity_level: ComplexityLevel = "balanced"


class SpaceResponse(BaseModel):
    id: str
    title: str
    subject: str
    preferred_theme: str
    complexity_level: str
    created_at: str
    concept_count: int = 0
    retained_count: int = 0


class MaterialTextRequest(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    source_type: Literal["manual_text", "syllabus"] = "manual_text"
    text: str = Field(min_length=20)


class ChapterOut(BaseModel):
    id: str
    title: str
    order_index: int


class ConceptOut(BaseModel):
    id: str
    chapter_id: str | None
    section_id: str | None = None
    parent_concept_id: str | None = None
    name: str
    summary: str
    page_start: int | None = None
    page_end: int | None = None
    source_chunk_ids: list[str] = Field(default_factory=list)
    concept_type: ConceptType
    difficulty_prior: float
    is_approved: bool
    state: LearningState = "not_explored"
    understanding_score: float = 0.0
    retrievability: float = 0.0
    stability_days: float = 0.0
    independent_pass_count: int = 0
    next_review_at: str | None = None


class EdgeOut(BaseModel):
    id: str
    source_concept_id: str
    target_concept_id: str
    edge_type: Literal["prerequisite", "related", "often_confused_with"]
    weight: float
    evidence_source: str


class DocumentSectionOut(BaseModel):
    id: str
    material_id: str
    space_id: str
    parent_id: str | None = None
    kind: Literal["chapter", "section", "subsection"]
    title: str
    page_start: int | None = None
    page_end: int | None = None
    order_index: int


class IngestionStatusOut(BaseModel):
    material_id: str | None = None
    status: str
    total_pages: int
    processed_pages: int
    failed_pages: list[int] = Field(default_factory=list)
    scanned_pages: list[int] = Field(default_factory=list)
    extracted_sections: int = 0
    chunk_count: int = 0
    warnings: list[str] = Field(default_factory=list)
    quality_score: float = 0.0


class OutlineResponse(BaseModel):
    space_id: str
    chapters: list[ChapterOut]
    sections: list[DocumentSectionOut] = Field(default_factory=list)
    concepts: list[ConceptOut]
    edges: list[EdgeOut]
    ingestion: IngestionStatusOut | None = None
    removed_cycle_edges: int = 0


class OutlineConceptInput(BaseModel):
    id: str | None = None
    chapter_title: str = "Core Concepts"
    name: str
    summary: str
    concept_type: ConceptType = "abstract_mechanism"
    is_approved: bool = True


class OutlineEdgeInput(BaseModel):
    source_name: str
    target_name: str
    edge_type: Literal["prerequisite", "related", "often_confused_with"] = "prerequisite"
    weight: float = 1.0


class OutlineUpdateRequest(BaseModel):
    concepts: list[OutlineConceptInput]
    edges: list[OutlineEdgeInput] = Field(default_factory=list)


class TechniqueScoreOut(BaseModel):
    technique: Technique
    score: float
    reason: str


class SourceFact(BaseModel):
    statement: str
    chunk_id: str
    quote_span: str
    origin: Literal["uploaded_source", "general_knowledge"] = "uploaded_source"


class ConceptMappingItem(BaseModel):
    creative_element: str
    technical_term: str


class GeneratedPayload(BaseModel):
    title: str
    technique: Technique
    theme: str
    source_facts: list[SourceFact]
    creative_content: str
    comparison_rows: list[dict[str, str]] = Field(default_factory=list)
    concept_mapping: list[ConceptMappingItem]
    analogy_limitations: str
    confidence_note: str | None = None


class ArtifactResponse(BaseModel):
    id: str
    concept_id: str
    technique: Technique
    theme: str
    complexity: str
    validation_status: Literal["verified", "flagged"]
    critic_notes: str | None = None
    payload: GeneratedPayload
    created_at: str


class RecommendationOut(BaseModel):
    concept_id: str
    recommended: Technique
    reason: str
    ranked: list[TechniqueScoreOut]
    active_diagnosis: dict | None = None
    latest_artifact: ArtifactResponse | None = None


class GenerateRequest(BaseModel):
    technique: Technique | None = None
    theme: LearningTheme | None = None
    complexity: ComplexityLevel | None = None
    confused_with_concept_id: str | None = None


class TechniqueFeedbackRequest(BaseModel):
    technique: Technique
    action: Literal["accept", "reject"]


class QuestionGenerateRequest(BaseModel):
    question_type: QuestionType = "mcq"
    is_unassisted: bool = True
    focus_confused_with_id: str | None = None


class QuestionOut(BaseModel):
    id: str
    concept_id: str
    question_type: QuestionType
    prompt: str
    options: list[str] | None = None
    is_unassisted: bool
    created_at: str


class AnswerSubmitRequest(BaseModel):
    answer_text: str = Field(min_length=1)
    confidence: ConfidenceLevel = "medium"
    technique_used_before: Technique | None = None


class FeynmanSubmitRequest(BaseModel):
    explanation_text: str = Field(min_length=10)
    confidence: ConfidenceLevel = "medium"
    technique_used_before: Technique | None = "feynman_teach_back"


class DebuggerInterventionOut(BaseModel):
    id: str
    space_id: str
    concept_id: str
    concept_name: str | None = None
    confused_with_concept_id: str | None = None
    confused_with_name: str | None = None
    diagnosis_category: ErrorCategory
    evidence_summary: str
    recommended_technique: Technique
    intervention_payload: dict
    verification_question: QuestionOut | None = None
    status: Literal["open", "verified_resolved"]
    created_at: str


class AnswerEvaluationOut(BaseModel):
    response_id: str
    concept_id: str
    is_correct: bool
    score: float
    calibration: float
    error_category: ErrorCategory
    confused_with_concept_id: str | None = None
    feedback_summary: str
    missing_points: list[str] = Field(default_factory=list)
    updated_mastery: ConceptOut
    debugger_intervention: DebuggerInterventionOut | None = None


class ConfusionPairOut(BaseModel):
    id: str
    concept_a_id: str
    concept_a_name: str
    concept_b_id: str
    concept_b_name: str
    occurrence_count: int
    status: Literal["active", "resolved"]
    evidence_ids: list[str]


class KnowledgeMapOut(BaseModel):
    space_id: str
    nodes: list[ConceptOut]
    edges: list[EdgeOut]
    confusion_pairs: list[ConfusionPairOut]


class DashboardOut(BaseModel):
    space: SpaceResponse
    state_counts: dict[str, int]
    due_concepts: list[ConceptOut]
    recommended_next: list[ConceptOut]
    active_interventions: list[DebuggerInterventionOut]
    calibration_history: list[dict]
    technique_stats: list[dict]
