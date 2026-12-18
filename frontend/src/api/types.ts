export type ConceptType =
  | "abstract_mechanism"
  | "ordered_list"
  | "comparative"
  | "procedure";

export type LearningState =
  | "not_explored"
  | "learning"
  | "needs_revision"
  | "struggling"
  | "retained";

export type ConfidenceLevel = "low" | "medium" | "high";

export type Technique =
  | "analogy"
  | "absurd_story"
  | "mnemonic"
  | "comparison_table"
  | "feynman_teach_back"
  | "active_recall";

export type LearningTheme =
  | "comedy_absurd"
  | "fantasy_adventure"
  | "pop_culture"
  | "music_rhythm"
  | "mystery_detective"
  | "sports"
  | "minimalist"
  | "visual_artistic";

export type ComplexityLevel = "simple" | "balanced" | "rigorous";
export type QuestionType = "mcq" | "short_answer" | "feynman_teach_back" | "transfer";
export type ErrorCategory =
  | "none"
  | "slip"
  | "recall_failure"
  | "conceptual_misunderstanding"
  | "concept_confusion"
  | "missing_prerequisite";

export interface SpaceResponse {
  id: string;
  title: string;
  subject: string;
  preferred_theme: LearningTheme;
  complexity_level: ComplexityLevel;
  created_at: string;
  concept_count: number;
  retained_count: number;
}

export interface ChapterOut {
  id: string;
  title: string;
  order_index: number;
}

export interface ConceptOut {
  id: string;
  chapter_id: string | null;
  section_id?: string | null;
  parent_concept_id?: string | null;
  name: string;
  summary: string;
  page_start?: number | null;
  page_end?: number | null;
  source_chunk_ids?: string[];
  concept_type: ConceptType;
  difficulty_prior: number;
  is_approved: boolean;
  state: LearningState;
  understanding_score: number;
  retrievability: number;
  stability_days: number;
  independent_pass_count: number;
  next_review_at: string | null;
}

export interface EdgeOut {
  id: string;
  source_concept_id: string;
  target_concept_id: string;
  edge_type: "prerequisite" | "related" | "often_confused_with";
  weight: number;
  evidence_source: string;
}

export interface OutlineResponse {
  space_id: string;
  chapters: ChapterOut[];
  sections: DocumentSectionOut[];
  concepts: ConceptOut[];
  edges: EdgeOut[];
  ingestion?: IngestionStatusOut | null;
  removed_cycle_edges: number;
}

export interface DocumentSectionOut {
  id: string;
  material_id: string;
  space_id: string;
  parent_id: string | null;
  kind: "chapter" | "section" | "subsection";
  title: string;
  page_start: number | null;
  page_end: number | null;
  order_index: number;
}

export interface IngestionStatusOut {
  material_id: string | null;
  status: string;
  total_pages: number;
  processed_pages: number;
  failed_pages: number[];
  scanned_pages: number[];
  extracted_sections: number;
  chunk_count: number;
  warnings: string[];
  quality_score: number;
}

export interface TechniqueScoreOut {
  technique: Technique;
  score: number;
  reason: string;
}

export interface RecommendationOut {
  concept_id: string;
  recommended: Technique;
  reason: string;
  ranked: TechniqueScoreOut[];
  active_diagnosis: DebuggerInterventionOut | null;
  latest_artifact?: ArtifactResponse | null;
}

export interface SourceFact {
  statement: string;
  chunk_id: string;
  quote_span: string;
  origin: "uploaded_source" | "general_knowledge";
}

export interface ConceptMappingItem {
  creative_element: string;
  technical_term: string;
}

export interface GeneratedPayload {
  title: string;
  technique: Technique;
  theme: string;
  source_facts: SourceFact[];
  creative_content: string;
  comparison_rows: Record<string, string>[];
  concept_mapping: ConceptMappingItem[];
  analogy_limitations: string;
  confidence_note: string | null;
}

export interface ArtifactResponse {
  id: string;
  concept_id: string;
  technique: Technique;
  theme: string;
  complexity: string;
  validation_status: "verified" | "flagged";
  critic_notes: string | null;
  payload: GeneratedPayload;
  created_at: string;
}

export interface QuestionOut {
  id: string;
  concept_id: string;
  question_type: QuestionType;
  prompt: string;
  options: string[] | null;
  is_unassisted: boolean;
  created_at: string;
}

export interface DebuggerInterventionOut {
  id: string;
  space_id: string;
  concept_id: string;
  concept_name: string | null;
  confused_with_concept_id: string | null;
  confused_with_name: string | null;
  diagnosis_category: ErrorCategory;
  evidence_summary: string;
  recommended_technique: Technique;
  intervention_payload: GeneratedPayload;
  verification_question: QuestionOut | null;
  status: "open" | "verified_resolved";
  created_at: string;
}

export interface AnswerEvaluationOut {
  response_id: string;
  concept_id: string;
  is_correct: boolean;
  score: number;
  calibration: number;
  error_category: ErrorCategory;
  confused_with_concept_id: string | null;
  feedback_summary: string;
  missing_points: string[];
  updated_mastery: ConceptOut;
  debugger_intervention: DebuggerInterventionOut | null;
}

export interface ConfusionPairOut {
  id: string;
  concept_a_id: string;
  concept_a_name: string;
  concept_b_id: string;
  concept_b_name: string;
  occurrence_count: number;
  status: "active" | "resolved";
  evidence_ids: string[];
}

export interface KnowledgeMapOut {
  space_id: string;
  nodes: ConceptOut[];
  edges: EdgeOut[];
  confusion_pairs: ConfusionPairOut[];
}

export interface CalibrationPoint {
  id: string;
  confidence: ConfidenceLevel;
  is_correct: number;
  score: number;
  error_category?: ErrorCategory | null;
  question_type?: QuestionType;
  is_unassisted?: number;
  created_at: string;
  concept_name: string;
}

export interface TechniqueStatOut {
  technique: Technique;
  attempts: number;
  subsequent_passes: number;
  rejections: number;
}

export interface DashboardOut {
  space: SpaceResponse;
  state_counts: Record<LearningState, number>;
  due_concepts: ConceptOut[];
  recommended_next: ConceptOut[];
  active_interventions: DebuggerInterventionOut[];
  calibration_history: CalibrationPoint[];
  technique_stats: TechniqueStatOut[];
}
