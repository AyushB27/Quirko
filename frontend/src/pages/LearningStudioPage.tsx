import { useEffect, useState } from "react";
import {
  BookOpen,
  Brain,
  Check,
  Columns3,
  Compass,
  FileQuestion,
  HelpCircle,
  KeyRound,
  Lightbulb,
  MessageSquareText,
  Music,
  Network,
  PanelRightOpen,
  Send,
  Sparkles,
  ThumbsDown,
  X,
} from "lucide-react";
import { AnimatePresence, motion } from "framer-motion";
import { api } from "../api/client";
import type {
  AnswerEvaluationOut,
  ArtifactResponse,
  ChapterOut,
  ComplexityLevel,
  ConceptOut,
  ConfidenceLevel,
  DebuggerInterventionOut,
  LearningTheme,
  QuestionOut,
  RecommendationOut,
  Technique,
} from "../api/types";
import { ArtifactCard } from "../components/ArtifactCard";
import { DebuggerPanel } from "../components/DebuggerPanel";
import { TactileButton } from "../components/MotionPrimitives";
import { QuirkMascot, type QuirkExpression } from "../components/QuirkMascot";
import { StateBadge, TECHNIQUE_LABELS, THEME_LABELS } from "../components/StateBadge";

interface LearningStudioPageProps {
  subject: string;
  chapters: ChapterOut[];
  concepts: ConceptOut[];
  selectedConcept: ConceptOut | null;
  onSelectConcept: (concept: ConceptOut) => void;
  defaultTheme: LearningTheme;
  defaultComplexity: ComplexityLevel;
  activeIntervention: DebuggerInterventionOut | null;
  onWorkspaceMutated: () => Promise<void>;
}

const LIVE_TECHNIQUES: { id: Technique; icon: typeof Sparkles }[] = [
  { id: "analogy", icon: Lightbulb },
  { id: "absurd_story", icon: Sparkles },
  { id: "mnemonic", icon: KeyRound },
  { id: "comparison_table", icon: Columns3 },
  { id: "feynman_teach_back", icon: MessageSquareText },
  { id: "active_recall", icon: HelpCircle },
];

const UPCOMING_TECHNIQUES = [
  { id: "visualization", name: "Visualization", hint: "Diagrams & spatial mental models", icon: Network },
  { id: "music_rhythm", name: "Music & Rhythm", hint: "Rhythmic recitations & hooks", icon: Music },
];

export function LearningStudioPage({
  subject,
  chapters,
  concepts,
  selectedConcept,
  onSelectConcept,
  defaultTheme,
  defaultComplexity,
  activeIntervention,
  onWorkspaceMutated,
}: LearningStudioPageProps) {
  const [recommendation, setRecommendation] = useState<RecommendationOut | null>(null);
  const [technique, setTechnique] = useState<Technique>("analogy");
  const [theme, setTheme] = useState<LearningTheme>(defaultTheme);
  const [complexity, setComplexity] = useState<ComplexityLevel>(defaultComplexity);
  const [artifact, setArtifact] = useState<ArtifactResponse | null>(null);
  const [generating, setGenerating] = useState(false);

  const [question, setQuestion] = useState<QuestionOut | null>(null);
  const [mcqChoice, setMcqChoice] = useState("");
  const [feynmanText, setFeynmanText] = useState("");
  const [confidence, setConfidence] = useState<ConfidenceLevel>("medium");
  const [evalResult, setEvalResult] = useState<AnswerEvaluationOut | null>(null);
  const [liveIntervention, setLiveIntervention] = useState<DebuggerInterventionOut | null>(
    activeIntervention
  );
  const [intelligenceOpen, setIntelligenceOpen] = useState(false);
  const [topicsOpenMobile, setTopicsOpenMobile] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  useEffect(() => {
    if (activeIntervention && selectedConcept && activeIntervention.concept_id === selectedConcept.id) {
      setLiveIntervention(activeIntervention);
    } else {
      setLiveIntervention((prev) =>
        prev && selectedConcept && prev.concept_id === selectedConcept.id ? prev : null
      );
    }
  }, [activeIntervention, selectedConcept?.id]);

  useEffect(() => {
    if (!selectedConcept) return;
    let mounted = true;
    const conceptId = selectedConcept.id;
    const matchingPropIntervention =
      activeIntervention && activeIntervention.concept_id === conceptId
        ? activeIntervention
        : null;
    setArtifact(null);
    setQuestion(null);
    setEvalResult(null);
    setErrorMsg(null);
    setLiveIntervention(matchingPropIntervention);
    api
      .recommendTechnique(conceptId)
      .then((rec) => {
        if (!mounted) return;
        setRecommendation(rec);
        setTechnique(rec.recommended);
        if (rec.latest_artifact) {
          setArtifact(rec.latest_artifact);
        }
        setLiveIntervention(rec.active_diagnosis ?? null);
      })
      .catch((err) => {
        if (mounted) {
          setErrorMsg(err instanceof Error ? err.message : "Failed to load recommendations.");
        }
      });
    return () => {
      mounted = false;
    };
  }, [selectedConcept?.id]);

  if (concepts.length === 0) {
    return (
      <div className="rounded-3xl clay-card p-8 flex items-center gap-5 max-w-2xl">
        <QuirkMascot expression="curious" prop="book" size={80} />
        <div className="space-y-1">
          <h3 className="text-lg font-extrabold text-[#17182B]">
            Learning Studio is waiting for material
          </h3>
          <p className="text-sm text-[#777586]">
            Visit <strong>Subjects</strong> to ingest notes or load the OSI Reference Model demo first.
          </p>
        </div>
      </div>
    );
  }

  const currentConcept = selectedConcept ?? concepts[0];
  const matchingIntervention =
    liveIntervention &&
    liveIntervention.status === "open" &&
    liveIntervention.concept_id === currentConcept.id
      ? liveIntervention
      : null;

  const mascotExpression: QuirkExpression = matchingIntervention
    ? "thinking"
    : evalResult
      ? evalResult.is_correct
        ? "celebrating"
        : "confused"
      : generating
        ? "excited"
        : "encouraging";

  async function handleGenerate(chosenTechnique?: Technique) {
    const activeTech = chosenTechnique ?? technique;
    setGenerating(true);
    setErrorMsg(null);
    try {
      const res = await api.generateStudioArtifact(currentConcept.id, {
        technique: activeTech,
        theme,
        complexity,
      });
      setArtifact(res);
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Generation failed.");
    } finally {
      setGenerating(false);
    }
  }

  async function handleRejectSuggested() {
    if (!recommendation) return;
    await api.sendTechniqueFeedback(currentConcept.id, {
      technique: recommendation.recommended,
      action: "reject",
    });
    const next = recommendation.ranked[1]?.technique ?? "comparison_table";
    setTechnique(next);
    await handleGenerate(next);
  }

  async function handleStartQuickCheck() {
    setEvalResult(null);
    setMcqChoice("");
    setErrorMsg(null);
    try {
      const q = await api.generateQuestion(currentConcept.id, {
        question_type: "mcq",
        is_unassisted: true,
      });
      setQuestion(q);
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Could not generate check question.");
    }
  }

  async function handleSubmitMcq(e: React.FormEvent) {
    e.preventDefault();
    if (!question || !mcqChoice) return;
    setErrorMsg(null);
    try {
      const res = await api.submitAnswer(question.id, {
        answer_text: mcqChoice,
        confidence,
        technique_used_before: artifact?.technique ?? technique,
      });
      setEvalResult(res);
      if (res.debugger_intervention) {
        setLiveIntervention(res.debugger_intervention);
      }
      await onWorkspaceMutated();
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Failed to grade answer.");
    }
  }

  async function handleSubmitFeynman(e: React.FormEvent) {
    e.preventDefault();
    if (feynmanText.trim().length < 10) return;
    setErrorMsg(null);
    try {
      const res = await api.submitFeynman(currentConcept.id, {
        explanation_text: feynmanText.trim(),
        confidence,
        technique_used_before: artifact?.technique ?? technique,
      });
      setEvalResult(res);
      if (res.debugger_intervention) {
        setLiveIntervention(res.debugger_intervention);
      }
      setFeynmanText("");
      await onWorkspaceMutated();
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Failed to evaluate teach-back.");
    }
  }

  const chapterGroups =
    chapters.length > 0 ? chapters : [{ id: "default", title: "Core Concepts", order_index: 0 }];

  const IntelligenceSidebarContent = (
    <div className="space-y-4">
      {/* AI Recommendation */}
      <div className="rounded-2xl clay-card p-4 space-y-3">
        <div className="flex items-center justify-between gap-2">
          <span className="text-xs font-extrabold uppercase tracking-wider text-[#5846D6] flex items-center gap-1.5">
            <Compass className="h-3.5 w-3.5" />
            Adaptive Engine
          </span>
          {recommendation && (
            <motion.button
              type="button"
              whileTap={{ scale: 0.94 }}
              onClick={handleRejectSuggested}
              className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg bg-[#F6F5F2] border border-[#E2DFD7] text-[11px] font-semibold text-[#25243A] hover:bg-[#ECEAE3] cursor-pointer"
            >
              <ThumbsDown className="h-3 w-3" />
              Switch
            </motion.button>
          )}
        </div>
        {recommendation ? (
          <>
            <p className="text-xs font-bold text-[#17182B]">
              Pick: {TECHNIQUE_LABELS[recommendation.recommended]?.name}
            </p>
            <p className="text-xs text-[#777586] leading-relaxed">{recommendation.reason}</p>
            <div className="space-y-1.5 pt-2 border-t border-[#ECE9E0]">
              {recommendation.ranked.slice(0, 4).map((item) => (
                <div key={item.technique} className="flex items-center justify-between text-[11px]">
                  <span className="text-[#25243A] font-medium">
                    {TECHNIQUE_LABELS[item.technique]?.name}
                  </span>
                  <span className="font-mono text-[#777586]">{item.score.toFixed(2)}</span>
                </div>
              ))}
            </div>
          </>
        ) : (
          <p className="text-xs text-[#777586]">Evaluating technique fit...</p>
        )}
      </div>

      {/* Mastery Estimate */}
      <div className="rounded-2xl clay-card p-4 space-y-3">
        <div className="flex items-center justify-between">
          <span className="text-xs font-extrabold uppercase tracking-wider text-[#12684B] flex items-center gap-1.5">
            <Brain className="h-3.5 w-3.5" />
            Mastery Estimate
          </span>
          <StateBadge state={currentConcept.state} />
        </div>
        <dl className="space-y-2 text-xs">
          <div className="flex justify-between">
            <dt className="text-[#777586]">Understanding</dt>
            <dd className="font-extrabold text-[#17182B]">
              {Math.round(currentConcept.understanding_score * 100)}%
            </dd>
          </div>
          <div className="flex justify-between">
            <dt className="text-[#777586]">Retrievability</dt>
            <dd className="font-extrabold text-[#17182B]">
              {Math.round(currentConcept.retrievability * 100)}%
            </dd>
          </div>
          <div className="flex justify-between">
            <dt className="text-[#777586]">Independent passes</dt>
            <dd className="font-extrabold text-[#12684B]">{currentConcept.independent_pass_count}</dd>
          </div>
          <div className="flex justify-between">
            <dt className="text-[#777586]">FSRS stability</dt>
            <dd className="font-bold text-[#25243A]">{currentConcept.stability_days.toFixed(1)}d</dd>
          </div>
        </dl>
      </div>

      {/* Debugger Status */}
      <div className="rounded-2xl clay-card p-4 space-y-2">
        <span className="text-xs font-extrabold uppercase tracking-wider text-[#8E4F07] flex items-center gap-1.5">
          <Lightbulb className="h-3.5 w-3.5" />
          Learning Debugger
        </span>
        {matchingIntervention ? (
          <p className="text-xs text-[#8E4F07] leading-relaxed font-medium">
            Active intervention open ({matchingIntervention.diagnosis_category.replace(/_/g, " ")}).
            Complete the unassisted check in the center workspace to resolve.
          </p>
        ) : (
          <p className="text-xs text-[#777586] leading-relaxed">
            Monitoring recall patterns. If you repeatedly mix up related concepts, Quirko will
            surface a targeted comparison here.
          </p>
        )}
      </div>
    </div>
  );

  return (
    <div className="space-y-4">
      {/* Mobile/Tablet Controls Bar */}
      <div className="flex flex-wrap items-center justify-between gap-2 xl:hidden">
        <TactileButton
          type="button"
          onClick={() => setTopicsOpenMobile((v) => !v)}
          className="inline-flex items-center gap-2 px-3.5 py-2 rounded-xl bg-white border border-[#E2DFD7] text-xs font-bold text-[#17182B]"
        >
          <BookOpen className="h-3.5 w-3.5 text-[#9B8CFF]" />
          {topicsOpenMobile ? "Hide Topics" : `Topics (${currentConcept.name})`}
        </TactileButton>
        <TactileButton
          type="button"
          onClick={() => setIntelligenceOpen(true)}
          className="inline-flex items-center gap-2 px-3.5 py-2 rounded-xl bg-white border border-[#E2DFD7] text-xs font-bold text-[#5846D6]"
        >
          <PanelRightOpen className="h-3.5 w-3.5" />
          Learning Intelligence
        </TactileButton>
      </div>

      <div className="flex flex-col lg:flex-row gap-6 items-start">
        {/* LEFT PANEL — Topic Navigation */}
        <aside
          className={`w-full lg:w-64 shrink-0 rounded-3xl clay-card p-4 space-y-4 ${
            topicsOpenMobile ? "block" : "hidden lg:block"
          }`}
        >
          <div>
            <p className="text-[11px] font-bold uppercase tracking-wider text-[#777586]">
              {subject}
            </p>
            <h3 className="text-sm font-extrabold text-[#17182B] mt-0.5">Topic Navigation</h3>
          </div>

          <div className="space-y-4">
            {chapterGroups.map((chap) => {
              const items = concepts.filter(
                (c) => (c.chapter_id ?? "default") === chap.id || chapters.length === 0
              );
              if (items.length === 0) return null;
              return (
                <div key={chap.id} className="space-y-1.5">
                  <p className="text-[11px] font-bold text-[#5846D6]">{chap.title}</p>
                  <div className="space-y-1">
                    {items.map((c) => {
                      const active = c.id === currentConcept.id;
                      return (
                        <motion.button
                          key={c.id}
                          type="button"
                          whileHover={{ x: 2 }}
                          whileTap={{ scale: 0.98 }}
                          onClick={() => {
                            onSelectConcept(c);
                            setTopicsOpenMobile(false);
                          }}
                          className={`w-full text-left rounded-xl px-3 py-2 border transition space-y-1 cursor-pointer ${
                            active
                              ? "bg-[#F7F5FF] border-[#9B8CFF] text-[#17182B] shadow-xs"
                              : "bg-[#FAF9F6] border-transparent hover:border-[#E2DFD7] text-[#25243A]"
                          }`}
                        >
                          <div className="flex items-center justify-between gap-2">
                            <span className="text-xs font-bold truncate">{c.name}</span>
                          </div>
                          <StateBadge state={c.state} />
                        </motion.button>
                      );
                    })}
                  </div>
                </div>
              );
            })}
          </div>
        </aside>

        {/* CENTER PANEL — Learning Experience */}
        <div className="flex-1 min-w-0 space-y-6 w-full">
          {errorMsg && (
            <div className="rounded-2xl border border-[#F4B4A7] bg-[#FDECE8] px-4 py-3 text-xs text-[#B33A2B]">
              {errorMsg}
            </div>
          )}

          {/* Learning Debugger Intervention (when triggered) */}
          <AnimatePresence>
            {matchingIntervention && (
              <DebuggerPanel
                key={matchingIntervention.id}
                intervention={matchingIntervention}
                onResolved={async (res) => {
                  if (res.is_correct && res.score >= 0.65) {
                    setLiveIntervention(null);
                  }
                  await onWorkspaceMutated();
                }}
              />
            )}
          </AnimatePresence>

          {/* Concept Header & Technique / Theme Selector */}
          <motion.section
            key={currentConcept.id}
            initial={{ opacity: 0, y: 8 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.2 }}
            className="rounded-3xl clay-card p-6 space-y-5"
          >
            <div className="flex flex-col sm:flex-row xl:flex-col 2xl:flex-row sm:items-center xl:items-start 2xl:items-center justify-between gap-4">
              <div className="flex flex-col sm:flex-row xl:flex-col 2xl:flex-row items-start sm:items-center xl:items-start 2xl:items-center gap-4">
                <div className="rounded-2xl bg-[#FFF2D9] p-2 border border-[#FFE1AD] shrink-0">
                  <QuirkMascot
                    expression={mascotExpression}
                    prop={generating ? "sparks" : "book"}
                    size={68}
                  />
                </div>
                <div className="min-w-0">
                  <div className="flex flex-wrap items-center gap-2 mb-1">
                    <span className="text-xs font-bold text-[#5846D6]">
                      {currentConcept.concept_type.replace(/_/g, " ")}
                    </span>
                    <StateBadge state={currentConcept.state} />
                  </div>
                  <h3 className="text-2xl font-extrabold text-[#17182B]">{currentConcept.name}</h3>
                  <p className="text-sm text-[#777586] mt-0.5">{currentConcept.summary}</p>
                </div>
              </div>
            </div>

            {/* Interactive Technique Selector */}
            <div className="space-y-2">
              <p className="text-xs font-bold text-[#777586]">
                Choose a learning technique
              </p>
              <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 lg:grid-cols-2 2xl:grid-cols-4 gap-2.5">
                {LIVE_TECHNIQUES.map(({ id, icon: Icon }) => {
                  const isSelected = technique === id;
                  const isRecommended = recommendation?.recommended === id;
                  return (
                    <motion.button
                      key={id}
                      type="button"
                      whileHover={{ y: -2 }}
                      whileTap={{ scale: 0.97 }}
                      onClick={() => setTechnique(id)}
                      className={`relative min-w-0 rounded-2xl p-3 text-left border transition cursor-pointer ${
                        isSelected
                          ? "bg-[#FFF8EC] border-[#FFB45D] shadow-xs"
                          : "bg-[#FAF9F6] border-[#ECE9E0] hover:border-[#D3CFC4]"
                      }`}
                    >
                      <div className="flex flex-wrap items-center justify-between gap-1 mb-1">
                        <Icon
                          className={`h-4 w-4 shrink-0 ${isSelected ? "text-[#8E4F07]" : "text-[#9B8CFF]"}`}
                        />
                        {isRecommended && (
                          <span className="text-[10px] font-bold px-1.5 py-0.5 rounded bg-[#70D6B2]/25 text-[#12684B]">
                            Recommended
                          </span>
                        )}
                      </div>
                      <p className="text-xs font-extrabold text-[#17182B]">
                        {TECHNIQUE_LABELS[id].name}
                      </p>
                      <p className="text-[11px] text-[#777586] mt-0.5 leading-snug">
                        {TECHNIQUE_LABELS[id].hint}
                      </p>
                    </motion.button>
                  );
                })}

                {UPCOMING_TECHNIQUES.map(({ id, name, hint, icon: Icon }) => (
                  <div
                    key={id}
                    aria-disabled="true"
                    title="Planned for Phase 2"
                    className="min-w-0 rounded-2xl p-3 text-left border border-dashed border-[#DFDDD4] bg-[#F6F5F2]/70 opacity-65"
                  >
                    <div className="flex flex-wrap items-center justify-between gap-1 mb-1">
                      <Icon className="h-4 w-4 shrink-0 text-[#777586]" />
                      <span className="text-[10px] font-semibold px-1.5 py-0.5 rounded bg-[#E7E4DC] text-[#777586]">
                        Soon
                      </span>
                    </div>
                    <p className="text-xs font-semibold text-[#777586]">{name}</p>
                    <p className="text-[11px] text-[#777586] mt-0.5 leading-snug">{hint}</p>
                  </div>
                ))}
              </div>
            </div>

            {/* Theme & Complexity Controls */}
            <div className="flex flex-wrap items-center justify-between gap-3 pt-2 border-t border-[#ECE9E0]">
              <div className="flex flex-wrap items-center gap-2.5">
                <select
                  aria-label="Presentation Theme"
                  value={theme}
                  onChange={(e) => setTheme(e.target.value as LearningTheme)}
                  className="rounded-xl bg-[#F6F5F2] border border-[#DFDDD4] px-3 py-2 text-xs font-semibold text-[#25243A]"
                >
                  {(Object.keys(THEME_LABELS) as LearningTheme[]).map((t) => (
                    <option key={t} value={t}>
                      Theme: {THEME_LABELS[t]}
                    </option>
                  ))}
                </select>

                <select
                  aria-label="Explanation Complexity"
                  value={complexity}
                  onChange={(e) => setComplexity(e.target.value as ComplexityLevel)}
                  className="rounded-xl bg-[#F6F5F2] border border-[#DFDDD4] px-3 py-2 text-xs font-semibold text-[#25243A]"
                >
                  <option value="simple">Complexity: Simple</option>
                  <option value="balanced">Complexity: Balanced</option>
                  <option value="rigorous">Complexity: Rigorous</option>
                </select>
              </div>

              <TactileButton
                type="button"
                disabled={generating}
                onClick={() => void handleGenerate()}
                className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl clay-btn-tangerine text-sm font-bold disabled:opacity-50"
              >
                <Sparkles className="h-4 w-4" />
                {generating
                  ? "Crafting Grounded Lesson..."
                  : `Generate ${TECHNIQUE_LABELS[technique].name}`}
              </TactileButton>
            </div>
          </motion.section>

          {/* Learning Content Surface */}
          {artifact ? (
            <ArtifactCard artifact={artifact} criticNotes={artifact.critic_notes} />
          ) : (
            <div className="rounded-3xl border border-dashed border-[#D7D3C9] bg-white/75 p-6 text-center text-xs text-[#777586]">
              Pick a technique and theme above, then click <strong>Generate</strong> to load a
              source-grounded lesson for <strong>{currentConcept.name}</strong>.
            </div>
          )}

          {/* Distinct Assessment Activities Section */}
          <section className="space-y-3">
            <div className="flex items-center gap-2">
              <FileQuestion className="h-4 w-4 text-[#5846D6]" />
              <h4 className="text-xs font-extrabold uppercase tracking-wider text-[#5846D6]">
                Learning Activities · Unassisted Assessment
              </h4>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
              {/* Quick Recall MCQ */}
              <div className="rounded-3xl clay-card p-5 space-y-4">
                <div className="flex items-center justify-between gap-2">
                  <div>
                    <h5 className="text-sm font-extrabold text-[#17182B]">Quick Recall Check</h5>
                    <p className="text-xs text-[#777586]">
                      Distinguishes {currentConcept.name} from similar concepts
                    </p>
                  </div>
                  <TactileButton
                    type="button"
                    onClick={() => void handleStartQuickCheck()}
                    className="px-3.5 py-1.5 rounded-xl bg-[#9B8CFF]/15 text-[#5846D6] text-xs font-bold hover:bg-[#9B8CFF]/25"
                  >
                    {question ? "New Question" : "Start Check"}
                  </TactileButton>
                </div>

                {question && (
                  <form onSubmit={handleSubmitMcq} className="space-y-3">
                    <p className="text-sm font-bold text-[#17182B]">{question.prompt}</p>
                    <div className="space-y-2">
                      {(question.options ?? []).map((opt) => (
                        <motion.label
                          key={opt}
                          whileTap={{ scale: 0.985 }}
                          className={`flex items-start gap-2.5 rounded-xl border p-3 text-xs cursor-pointer transition ${
                            mcqChoice === opt
                              ? "bg-[#F7F5FF] border-[#9B8CFF] text-[#17182B] shadow-xs"
                              : "bg-[#FAF9F6] border-[#ECE9E0] text-[#25243A] hover:border-[#D3CFC4]"
                          }`}
                        >
                          <input
                            type="radio"
                            name="studio-mcq"
                            value={opt}
                            checked={mcqChoice === opt}
                            onChange={() => setMcqChoice(opt)}
                            className="mt-0.5"
                          />
                          <span className="leading-relaxed">{opt}</span>
                        </motion.label>
                      ))}
                    </div>
                    <div className="flex items-center justify-between gap-2 pt-1">
                      <select
                        aria-label="Confidence"
                        value={confidence}
                        onChange={(e) => setConfidence(e.target.value as ConfidenceLevel)}
                        className="rounded-lg bg-[#F6F5F2] border border-[#DFDDD4] px-2.5 py-1.5 text-xs text-[#25243A]"
                      >
                        <option value="low">Confidence: Low</option>
                        <option value="medium">Confidence: Medium</option>
                        <option value="high">Confidence: High</option>
                      </select>
                      <TactileButton
                        type="submit"
                        disabled={!mcqChoice}
                        className="inline-flex items-center gap-1.5 px-4 py-1.5 rounded-xl clay-btn-mint text-xs font-bold disabled:opacity-45"
                      >
                        <Check className="h-3.5 w-3.5" />
                        Submit Answer
                      </TactileButton>
                    </div>
                  </form>
                )}
              </div>

              {/* Feynman Teach-Back */}
              <div className="rounded-3xl clay-card p-5 space-y-3">
                <div>
                  <h5 className="text-sm font-extrabold text-[#17182B]">
                    Explain in Your Own Words
                  </h5>
                  <p className="text-xs text-[#777586]">
                    Feynman teach-back for {currentConcept.name} without looking at notes
                  </p>
                </div>
                <form onSubmit={handleSubmitFeynman} className="space-y-3">
                  <textarea
                    rows={4}
                    value={feynmanText}
                    onChange={(e) => setFeynmanText(e.target.value)}
                    placeholder={`Explain ${currentConcept.name} simply, including what it prevents...`}
                    className="w-full rounded-xl bg-[#F6F5F2] border border-[#DFDDD4] px-3.5 py-2.5 text-sm text-[#25243A] placeholder:text-[#777586]/70 focus:bg-white focus:border-[#9B8CFF] focus:outline-none"
                  />
                  <div className="flex items-center justify-between gap-2">
                    <select
                      aria-label="Teach-back confidence"
                      value={confidence}
                      onChange={(e) => setConfidence(e.target.value as ConfidenceLevel)}
                      className="rounded-lg bg-[#F6F5F2] border border-[#DFDDD4] px-2.5 py-1.5 text-xs text-[#25243A]"
                    >
                      <option value="low">Confidence: Low</option>
                      <option value="medium">Confidence: Medium</option>
                      <option value="high">Confidence: High</option>
                    </select>
                    <TactileButton
                      type="submit"
                      disabled={feynmanText.trim().length < 10}
                      className="inline-flex items-center gap-1.5 px-4 py-1.5 rounded-xl clay-btn-tangerine text-xs font-bold disabled:opacity-45"
                    >
                      <Send className="h-3.5 w-3.5" />
                      Evaluate Teach-Back
                    </TactileButton>
                  </div>
                </form>
              </div>
            </div>

            {evalResult && (
              <motion.div
                initial={{ opacity: 0, y: 6 }}
                animate={{ opacity: 1, y: 0 }}
                className={`rounded-2xl border p-4 text-xs space-y-1.5 ${
                  evalResult.is_correct
                    ? "bg-[#F2FCF8] border-[#70D6B2]/55 text-[#12684B]"
                    : "bg-[#FFF8EC] border-[#FFB45D]/60 text-[#8E4F07]"
                }`}
              >
                <div className="font-bold flex items-center justify-between">
                  <span>
                    {evalResult.is_correct
                      ? "Great job — verified independent recall!"
                      : `Supportive diagnosis: ${evalResult.error_category.replace(/_/g, " ")}`}{" "}
                    · Score {Math.round(evalResult.score * 100)}%
                  </span>
                  <StateBadge state={evalResult.updated_mastery.state} />
                </div>
                <p className="text-[#25243A]">{evalResult.feedback_summary}</p>
              </motion.div>
            )}
          </section>
        </div>

        {/* RIGHT PANEL — Learning Intelligence (Desktop) */}
        <aside className="hidden xl:block w-80 shrink-0">{IntelligenceSidebarContent}</aside>
      </div>

      {/* Collapsible Drawer on <xl screens */}
      <AnimatePresence>
        {intelligenceOpen && (
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            className="fixed inset-0 z-50 bg-[#17182B]/40 flex justify-end xl:hidden"
          >
            <motion.div
              initial={{ x: 320 }}
              animate={{ x: 0 }}
              exit={{ x: 320 }}
              transition={{ type: "spring", stiffness: 320, damping: 28 }}
              className="w-full max-w-sm bg-[#F6F5F2] h-full p-5 overflow-y-auto shadow-xl space-y-4"
            >
              <div className="flex items-center justify-between">
                <h3 className="text-base font-extrabold text-[#17182B]">Learning Intelligence</h3>
                <button
                  type="button"
                  aria-label="Close Learning Intelligence drawer"
                  onClick={() => setIntelligenceOpen(false)}
                  className="p-1.5 rounded-lg bg-white border border-[#E2DFD7]"
                >
                  <X className="h-4 w-4 text-[#25243A]" />
                </button>
              </div>
              {IntelligenceSidebarContent}
            </motion.div>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
}
