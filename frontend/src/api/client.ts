import type {
  AnswerEvaluationOut,
  ArtifactResponse,
  ComplexityLevel,
  ConceptType,
  ConfidenceLevel,
  DashboardOut,
  DebuggerInterventionOut,
  KnowledgeMapOut,
  LearningTheme,
  OutlineResponse,
  QuestionOut,
  QuestionType,
  RecommendationOut,
  SpaceResponse,
  Technique,
} from "./types";

export interface HealthResponse {
  status: string;
  service: string;
}

export interface UserAccount {
  id: string;
  email: string;
  display_name: string;
  is_demo?: boolean;
}

export interface AuthResponse {
  token: string;
  expires_at: string;
  user: UserAccount;
}

const API_BASE = import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000";
const TOKEN_KEY = "quirko.session";
let sessionToken = typeof localStorage === "undefined" ? null : localStorage.getItem(TOKEN_KEY);

function setSessionToken(token: string | null) {
  sessionToken = token;
  if (typeof localStorage !== "undefined") {
    if (token) localStorage.setItem(TOKEN_KEY, token);
    else localStorage.removeItem(TOKEN_KEY);
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    ...init,
    headers: {
      ...(init?.body instanceof FormData ? {} : { "Content-Type": "application/json" }),
      ...(sessionToken ? { Authorization: `Bearer ${sessionToken}` } : {}),
      ...(init?.headers ?? {}),
    },
  });
  if (!res.ok) {
    let detail = `Request failed (${res.status})`;
    try {
      const body = (await res.json()) as { detail?: string };
      if (body.detail) detail = body.detail;
    } catch {
      // ignore non-JSON error
    }
    throw new Error(detail);
  }
  if (res.status === 204) return undefined as T;
  return res.json() as Promise<T>;
}

export const api = {
  setSessionToken,
  getSessionToken: () => sessionToken,
  signup: (payload: { display_name: string; email: string; password: string }) =>
    request<AuthResponse>("/api/auth/signup", { method: "POST", body: JSON.stringify(payload) }),
  signin: (payload: { email: string; password: string }) =>
    request<AuthResponse>("/api/auth/signin", { method: "POST", body: JSON.stringify(payload) }),
  demoSignin: () => request<AuthResponse>("/api/auth/demo", { method: "POST" }),
  me: () => request<UserAccount>("/api/auth/me"),
  signout: () => request<void>("/api/auth/signout", { method: "POST" }),

  checkHealth: () => request<HealthResponse>("/health"),

  listSpaces: () => request<SpaceResponse[]>("/api/spaces"),

  createSpace: (payload: {
    title: string;
    subject: string;
    preferred_theme?: LearningTheme;
    complexity_level?: ComplexityLevel;
  }) =>
    request<SpaceResponse>("/api/spaces", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  createOsiDemo: (reset = false) =>
    request<{ space: SpaceResponse; outline: OutlineResponse }>(
      `/api/spaces/demo-osi${reset ? "?reset=true" : ""}`,
      { method: "POST" }
    ),

  ingestTextMaterial: (
    spaceId: string,
    payload: { title: string; source_type: "manual_text" | "syllabus"; text: string }
  ) =>
    request<OutlineResponse>(`/api/spaces/${spaceId}/materials`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  uploadMaterialFile: (spaceId: string, title: string, file: File) => {
    const form = new FormData();
    form.append("title", title);
    form.append("file", file);
    return request<OutlineResponse>(`/api/spaces/${spaceId}/materials/upload`, {
      method: "POST",
      body: form,
    });
  },

  getOutline: (spaceId: string) => request<OutlineResponse>(`/api/spaces/${spaceId}/outline`),

  updateOutline: (
    spaceId: string,
    payload: {
      concepts: {
        id?: string;
        chapter_title: string;
        name: string;
        summary: string;
        concept_type: ConceptType;
        is_approved: boolean;
      }[];
      edges: {
        source_name: string;
        target_name: string;
        edge_type: "prerequisite" | "related" | "often_confused_with";
        weight: number;
      }[];
    }
  ) =>
    request<OutlineResponse>(`/api/spaces/${spaceId}/outline`, {
      method: "PUT",
      body: JSON.stringify(payload),
    }),

  recommendTechnique: (conceptId: string) =>
    request<RecommendationOut>(`/api/concepts/${conceptId}/recommend`),

  generateStudioArtifact: (
    conceptId: string,
    payload: {
      technique?: Technique;
      theme?: LearningTheme;
      complexity?: ComplexityLevel;
      confused_with_concept_id?: string;
    }
  ) =>
    request<ArtifactResponse>(`/api/concepts/${conceptId}/generate`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  sendTechniqueFeedback: (
    conceptId: string,
    payload: { technique: Technique; action: "accept" | "reject" }
  ) =>
    request<{ status: string }>(`/api/concepts/${conceptId}/feedback`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  getDueRecallConcepts: (spaceId: string) =>
    request(`/api/spaces/${spaceId}/recall/due`),

  generateQuestion: (
    conceptId: string,
    payload: {
      question_type: QuestionType;
      is_unassisted?: boolean;
      focus_confused_with_id?: string;
    }
  ) =>
    request<QuestionOut>(`/api/concepts/${conceptId}/questions`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  submitAnswer: (
    questionId: string,
    payload: {
      answer_text: string;
      confidence: ConfidenceLevel;
      technique_used_before?: Technique;
    }
  ) =>
    request<AnswerEvaluationOut>(`/api/questions/${questionId}/submit`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  submitFeynman: (
    conceptId: string,
    payload: {
      explanation_text: string;
      confidence: ConfidenceLevel;
      technique_used_before?: Technique;
    }
  ) =>
    request<AnswerEvaluationOut>(`/api/concepts/${conceptId}/feynman`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  listActiveDebugger: (spaceId: string) =>
    request<DebuggerInterventionOut[]>(`/api/spaces/${spaceId}/debugger/active`),

  verifyIntervention: (
    interventionId: string,
    payload: { answer_text: string; confidence: ConfidenceLevel }
  ) =>
    request<AnswerEvaluationOut>(`/api/debugger/${interventionId}/verify`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  getKnowledgeMap: (spaceId: string) =>
    request<KnowledgeMapOut>(`/api/spaces/${spaceId}/knowledge-map`),

  getDashboard: (spaceId: string) => request<DashboardOut>(`/api/spaces/${spaceId}/dashboard`),
};
