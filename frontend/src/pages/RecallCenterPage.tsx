import { useState } from "react";
import {
  CalendarClock,
  CheckCircle2,
  FlipHorizontal,
  HelpCircle,
  History,
  Layers,
  Lightbulb,
  Send,
  Shuffle,
} from "lucide-react";
import { AnimatePresence, motion } from "framer-motion";
import { api } from "../api/client";
import type {
  AnswerEvaluationOut,
  CalibrationPoint,
  ConceptOut,
  ConfidenceLevel,
  DebuggerInterventionOut,
  QuestionOut,
  QuestionType,
} from "../api/types";
import { DebuggerPanel } from "../components/DebuggerPanel";
import { TactileButton } from "../components/MotionPrimitives";
import { QuirkMascot } from "../components/QuirkMascot";
import { StateBadge } from "../components/StateBadge";

interface RecallCenterPageProps {
  concepts: ConceptOut[];
  dueConcepts: ConceptOut[];
  calibrationHistory: CalibrationPoint[];
  selectedConcept: ConceptOut | null;
  onSelectConcept: (concept: ConceptOut) => void;
  onWorkspaceMutated: () => Promise<void>;
}

type RecallMode = "quick" | "flashcards" | "mixed" | "history";

export function RecallCenterPage({
  concepts,
  dueConcepts,
  calibrationHistory,
  selectedConcept,
  onSelectConcept,
  onWorkspaceMutated,
}: RecallCenterPageProps) {
  const [mode, setMode] = useState<RecallMode>("quick");
  const [questionType, setQuestionType] = useState<QuestionType>("mcq");
  const [useHint, setUseHint] = useState(false);
  const [question, setQuestion] = useState<QuestionOut | null>(null);
  const [answerText, setAnswerText] = useState("");
  const [confidence, setConfidence] = useState<ConfidenceLevel>("medium");
  const [loading, setLoading] = useState(false);
  const [evaluation, setEvaluation] = useState<AnswerEvaluationOut | null>(null);
  const [intervention, setIntervention] = useState<DebuggerInterventionOut | null>(null);
  const [error, setError] = useState<string | null>(null);

  const [cardIndex, setCardIndex] = useState(0);
  const [cardFlipped, setCardFlipped] = useState(false);
  const [mixedIndex, setMixedIndex] = useState(0);

  if (concepts.length === 0) {
    return (
      <div className="rounded-3xl clay-card p-8 flex items-center gap-5 max-w-2xl">
        <QuirkMascot expression="resting" prop="book" size={80} />
        <div className="space-y-1">
          <h3 className="text-lg font-extrabold text-[#17182B]">
            Recall Center is ready when you are
          </h3>
          <p className="text-sm text-[#777586]">
            Add concepts in <strong>My Learning</strong> first to practice flashcards, mixed recall,
            and FSRS spaced repetition.
          </p>
        </div>
      </div>
    );
  }

  const activeConcept = selectedConcept ?? dueConcepts[0] ?? concepts[0];
  const flashcardConcept = concepts[cardIndex % concepts.length];

  async function handleCreateQuestion(targetConcept: ConceptOut, typeOverride?: QuestionType) {
    const qtype = typeOverride ?? questionType;
    onSelectConcept(targetConcept);
    setLoading(true);
    setEvaluation(null);
    setAnswerText("");
    setError(null);
    try {
      const q = await api.generateQuestion(targetConcept.id, {
        question_type: qtype,
        is_unassisted: !useHint,
      });
      setQuestion(q);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to generate recall question.");
    } finally {
      setLoading(false);
    }
  }

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    if (!question || !answerText.trim()) return;
    setLoading(true);
    setError(null);
    try {
      const res = await api.submitAnswer(question.id, {
        answer_text: answerText.trim(),
        confidence,
      });
      setEvaluation(res);
      if (res.debugger_intervention) {
        setIntervention(res.debugger_intervention);
      }
      await onWorkspaceMutated();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to grade response.");
    } finally {
      setLoading(false);
    }
  }

  async function handleFlashcardAssess(outcome: "missed" | "hinted" | "clean") {
    setLoading(true);
    setError(null);
    try {
      const isUnassisted = outcome !== "hinted";
      const q = await api.generateQuestion(flashcardConcept.id, {
        question_type: "short_answer",
        is_unassisted: isUnassisted,
      });
      const responseText =
        outcome === "missed"
          ? "I could not recall this concept cleanly yet."
          : flashcardConcept.summary;
      const res = await api.submitAnswer(q.id, {
        answer_text: responseText,
        confidence: outcome === "clean" ? "high" : outcome === "hinted" ? "medium" : "low",
      });
      setEvaluation(res);
      if (res.debugger_intervention) {
        setIntervention(res.debugger_intervention);
      }
      setCardFlipped(false);
      setCardIndex((prev) => (prev + 1) % concepts.length);
      await onWorkspaceMutated();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to record flashcard rating.");
    } finally {
      setLoading(false);
    }
  }

  async function handleNextMixed() {
    const nextIdx = (mixedIndex + 1) % concepts.length;
    setMixedIndex(nextIdx);
    const target = concepts[nextIdx];
    const qtype: QuestionType = nextIdx % 2 === 0 ? "mcq" : "transfer";
    await handleCreateQuestion(target, qtype);
  }

  return (
    <div className="space-y-6">
      {/* Sliding Pill Mode Switcher */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="inline-flex flex-wrap rounded-2xl bg-white border border-[#E7E4DC] p-1 gap-1 shadow-xs">
          {(
            [
              { id: "quick", label: "Quick Recall", icon: HelpCircle },
              { id: "flashcards", label: "Flashcards", icon: Layers },
              { id: "mixed", label: "Mixed Practice", icon: Shuffle },
              { id: "history", label: "Recall History", icon: History },
            ] as const
          ).map(({ id, label, icon: Icon }) => {
            const active = mode === id;
            return (
              <button
                key={id}
                type="button"
                onClick={() => {
                  setMode(id);
                  setError(null);
                  if (id === "mixed" && !question) {
                    void handleNextMixed();
                  }
                }}
                className={`relative inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl text-xs font-bold transition cursor-pointer ${
                  active ? "text-white" : "text-[#777586] hover:text-[#25243A]"
                }`}
              >
                {active && (
                  <motion.span
                    layoutId="recall-mode-pill"
                    transition={{ type: "spring", stiffness: 400, damping: 28 }}
                    className="absolute inset-0 rounded-xl bg-[#17182B]"
                  />
                )}
                <Icon className="relative z-10 h-3.5 w-3.5" />
                <span className="relative z-10">{label}</span>
              </button>
            );
          })}
        </div>

        <span className="text-xs font-semibold text-[#777586]">
          Due for revision: <strong className="text-[#17182B]">{dueConcepts.length}</strong> concept(s)
        </span>
      </div>

      <AnimatePresence>
        {intervention && intervention.status === "open" && (
          <DebuggerPanel
            key={intervention.id}
            intervention={intervention}
            onResolved={async (res) => {
              if (res.is_correct && res.score >= 0.65) {
                setIntervention(null);
              }
              await onWorkspaceMutated();
            }}
          />
        )}
      </AnimatePresence>

      {error && (
        <div className="rounded-2xl border border-[#F4B4A7] bg-[#FDECE8] px-4 py-3 text-xs text-[#B33A2B]">
          {error}
        </div>
      )}

      {/* FLASHCARDS MODE with true 3D spring flip */}
      {mode === "flashcards" && (
        <div className="max-w-2xl mx-auto space-y-5">
          <div className="flex items-center justify-between text-xs text-[#777586]">
            <span className="font-semibold">
              Card {(cardIndex % concepts.length) + 1} of {concepts.length}
            </span>
            <StateBadge state={flashcardConcept.state} />
          </div>

          <div className="perspective-1000">
            <motion.button
              type="button"
              onClick={() => setCardFlipped((f) => !f)}
              whileHover={{ y: -2 }}
              animate={{ rotateY: cardFlipped ? 180 : 0 }}
              transition={{ type: "spring", stiffness: 260, damping: 22 }}
              className="w-full h-[270px] relative preserve-3d cursor-pointer text-left"
            >
              {/* Front */}
              <div className="absolute inset-0 backface-hidden rounded-3xl clay-card p-8 flex flex-col justify-between">
                <div className="flex items-center justify-between">
                  <span className="text-xs font-extrabold uppercase tracking-wider text-[#5846D6]">
                    Recall Prompt
                  </span>
                  <span className="inline-flex items-center gap-1 text-xs font-semibold text-[#777586]">
                    <FlipHorizontal className="h-3.5 w-3.5" />
                    Click to flip card
                  </span>
                </div>
                <div>
                  <h3 className="text-2xl font-extrabold text-[#17182B]">
                    {flashcardConcept.name}
                  </h3>
                  <p className="text-sm text-[#777586] mt-2">
                    State the core definition, what problem it prevents, and how it differs from
                    neighboring concepts before flipping.
                  </p>
                </div>
                <div className="text-xs font-medium text-[#777586]">
                  FSRS stability: {flashcardConcept.stability_days.toFixed(1)} days
                </div>
              </div>

              {/* Back */}
              <div
                className="absolute inset-0 backface-hidden rounded-3xl clay-card bg-[#FAF9F6] p-8 flex flex-col justify-between"
                style={{ transform: "rotateY(180deg)" }}
              >
                <div className="flex items-center justify-between">
                  <span className="text-xs font-extrabold uppercase tracking-wider text-[#12684B]">
                    Concept Answer · {flashcardConcept.name}
                  </span>
                  <span className="text-xs text-[#777586]">Click to flip back</span>
                </div>
                <p className="text-base text-[#25243A] leading-relaxed font-medium">
                  {flashcardConcept.summary}
                </p>
                <p className="text-xs text-[#777586]">
                  Rate honestly below to update your FSRS interval (assisted recall won&apos;t mark
                  the concept retained).
                </p>
              </div>
            </motion.button>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
            <TactileButton
              type="button"
              disabled={loading}
              onClick={() => void handleFlashcardAssess("missed")}
              className="rounded-2xl border border-[#F4B4A7] bg-[#FDECE8] py-3 px-3 text-xs font-bold text-[#B33A2B] hover:bg-[#fbdcd5] disabled:opacity-50"
            >
              Missed It (Review Soon)
            </TactileButton>
            <TactileButton
              type="button"
              disabled={loading}
              onClick={() => void handleFlashcardAssess("hinted")}
              className="rounded-2xl border border-[#FFB45D]/60 bg-[#FFF8EC] py-3 px-3 text-xs font-bold text-[#8E4F07] hover:bg-[#ffefc9] disabled:opacity-50"
            >
              Recalled With Hint (Assisted)
            </TactileButton>
            <TactileButton
              type="button"
              disabled={loading}
              onClick={() => void handleFlashcardAssess("clean")}
              className="rounded-2xl clay-btn-mint py-3 px-3 text-xs font-bold disabled:opacity-50"
            >
              Recalled Cleanly (Independent)
            </TactileButton>
          </div>
        </div>
      )}

      {/* RECALL HISTORY MODE */}
      {mode === "history" && (
        <section className="rounded-3xl clay-card p-6 space-y-4">
          <div>
            <h3 className="text-lg font-extrabold text-[#17182B]">Recall History</h3>
            <p className="text-xs text-[#777586]">
              Distinguishes independent mastery from assisted recall and tracks recurring error
              signals
            </p>
          </div>

          {calibrationHistory.length === 0 ? (
            <div className="py-10 text-center space-y-2">
              <QuirkMascot expression="curious" size={72} />
              <p className="text-sm text-[#777586]">
                No recall attempts recorded yet. Try Quick Recall or Flashcards to build your
                history.
              </p>
            </div>
          ) : (
            <div className="overflow-x-auto rounded-2xl border border-[#ECE9E0]">
              <table className="w-full text-left text-xs">
                <thead className="bg-[#F6F5F2] text-[#777586] uppercase text-[11px]">
                  <tr>
                    <th className="px-4 py-3 font-semibold">Concept</th>
                    <th className="px-4 py-3 font-semibold">Format</th>
                    <th className="px-4 py-3 font-semibold">Outcome</th>
                    <th className="px-4 py-3 font-semibold">Confidence</th>
                    <th className="px-4 py-3 font-semibold">Signal</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[#ECE9E0]">
                  {[...calibrationHistory].reverse().map((row) => {
                    const isUnassisted = row.is_unassisted !== 0;
                    const outcomeLabel = row.is_correct
                      ? isUnassisted
                        ? "Correct (Independent)"
                        : "Correct (With Assistance)"
                      : "Incorrect";
                    const outcomeClass = row.is_correct
                      ? isUnassisted
                        ? "bg-[#F2FCF8] text-[#12684B]"
                        : "bg-[#FFF8EC] text-[#8E4F07]"
                      : "bg-[#FDECE8] text-[#B33A2B]";
                    return (
                      <tr key={row.id} className="hover:bg-[#FAF9F6]">
                        <td className="px-4 py-3 font-bold text-[#17182B]">
                          {row.concept_name}
                        </td>
                        <td className="px-4 py-3 text-[#777586] capitalize">
                          {(row.question_type ?? "recall").replace(/_/g, " ")}
                        </td>
                        <td className="px-4 py-3">
                          <span
                            className={`inline-block px-2.5 py-0.5 rounded-full font-bold ${outcomeClass}`}
                          >
                            {outcomeLabel} ({Math.round(row.score * 100)}%)
                          </span>
                        </td>
                        <td className="px-4 py-3 capitalize text-[#25243A]">{row.confidence}</td>
                        <td className="px-4 py-3 text-[#777586]">
                          {(row.error_category ?? "none").replace(/_/g, " ")}
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          )}
        </section>
      )}

      {/* QUICK RECALL & MIXED PRACTICE */}
      {(mode === "quick" || mode === "mixed") && (
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          {/* Left: Due for Revision Queue */}
          <aside className="rounded-3xl clay-card p-5 space-y-4">
            <h3 className="text-sm font-extrabold text-[#17182B] flex items-center gap-2">
              <CalendarClock className="h-4 w-4 text-[#FFB45D]" />
              Due for Revision ({dueConcepts.length})
            </h3>

            <div className="space-y-2">
              {concepts.map((c) => {
                const isSelected = c.id === activeConcept.id;
                const isDue = dueConcepts.some((d) => d.id === c.id);
                return (
                  <motion.button
                    key={c.id}
                    type="button"
                    whileHover={{ x: 2 }}
                    whileTap={{ scale: 0.985 }}
                    onClick={() => {
                      onSelectConcept(c);
                      setQuestion(null);
                      setEvaluation(null);
                    }}
                    className={`w-full text-left rounded-2xl p-3 border transition cursor-pointer ${
                      isSelected
                        ? "bg-[#F7F5FF] border-[#9B8CFF] shadow-xs"
                        : "bg-[#FAF9F6] border-[#ECE9E0] hover:border-[#D3CFC4]"
                    }`}
                  >
                    <div className="flex items-center justify-between gap-2 mb-1">
                      <span className="font-bold text-xs text-[#17182B]">{c.name}</span>
                      <StateBadge state={c.state} />
                    </div>
                    <div className="flex items-center justify-between text-[11px] text-[#777586]">
                      <span>Understanding {Math.round(c.understanding_score * 100)}%</span>
                      <span className={isDue ? "text-[#8E4F07] font-bold" : ""}>
                        {isDue
                          ? "Due now"
                          : c.next_review_at
                            ? `Stability ${c.stability_days.toFixed(1)}d`
                            : "Unscheduled"}
                      </span>
                    </div>
                  </motion.button>
                );
              })}
            </div>
          </aside>

          {/* Right: Practice Card */}
          <section className="lg:col-span-2 rounded-3xl clay-card p-6 space-y-5">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div>
                <span className="text-[11px] uppercase tracking-wider text-[#5846D6] font-extrabold">
                  {mode === "mixed" ? "Mixed Interleaved Practice" : "Quick Recall Challenge"}
                </span>
                <h3 className="text-xl font-extrabold text-[#17182B]">{activeConcept.name}</h3>
              </div>

              <div className="flex flex-wrap items-center gap-2">
                {mode === "quick" ? (
                  <>
                    <select
                      aria-label="Question format"
                      value={questionType}
                      onChange={(e) => setQuestionType(e.target.value as QuestionType)}
                      className="rounded-xl bg-[#F6F5F2] border border-[#DFDDD4] px-3 py-2 text-xs font-semibold text-[#25243A]"
                    >
                      <option value="mcq">Multiple Choice</option>
                      <option value="short_answer">Short Answer</option>
                      <option value="transfer">Transfer Challenge</option>
                      <option value="feynman_teach_back">Feynman Explain</option>
                    </select>
                    <TactileButton
                      type="button"
                      disabled={loading}
                      onClick={() => void handleCreateQuestion(activeConcept)}
                      className="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl clay-btn-tangerine text-xs font-bold disabled:opacity-50"
                    >
                      <HelpCircle className="h-3.5 w-3.5" />
                      {loading ? "Preparing..." : question ? "New Prompt" : "Start Recall"}
                    </TactileButton>
                  </>
                ) : (
                  <TactileButton
                    type="button"
                    disabled={loading}
                    onClick={() => void handleNextMixed()}
                    className="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl clay-btn-lavender text-xs font-bold disabled:opacity-50"
                  >
                    <Shuffle className="h-3.5 w-3.5" />
                    Next Mixed Concept
                  </TactileButton>
                )}
              </div>
            </div>

            {/* Hint / Assisted toggle */}
            <div className="flex flex-wrap items-center justify-between gap-2 rounded-2xl bg-[#FAF9F6] border border-[#ECE9E0] px-3.5 py-2.5 text-xs">
              <label className="inline-flex items-center gap-2 cursor-pointer text-[#25243A] font-medium">
                <input
                  type="checkbox"
                  checked={useHint}
                  onChange={(e) => setUseHint(e.target.checked)}
                />
                <span>Show concept summary hint (marks attempt as assisted)</span>
              </label>
              {useHint && (
                <span className="inline-flex items-center gap-1 text-[#8E4F07] font-semibold">
                  <Lightbulb className="h-3.5 w-3.5" />
                  <span className="text-left text-clamp-3">{activeConcept.summary}</span>
                </span>
              )}
            </div>

            {!question ? (
              <div className="rounded-2xl border border-dashed border-[#D7D3C9] bg-[#FAF9F6] p-8 flex flex-col sm:flex-row items-center gap-5">
                <QuirkMascot expression="curious" size={72} />
                <div className="space-y-1 text-center sm:text-left">
                  <p className="text-sm font-bold text-[#17182B]">
                    Test independent recall for {activeConcept.name}
                  </p>
                  <p className="text-xs text-[#777586]">
                    Understanding: {Math.round(activeConcept.understanding_score * 100)}% ·
                    Independent passes: {activeConcept.independent_pass_count} · FSRS stability:{" "}
                    {activeConcept.stability_days.toFixed(1)} days
                  </p>
                </div>
              </div>
            ) : (
              <form onSubmit={handleSubmit} className="space-y-4">
                <div className="rounded-2xl border border-[#ECE9E0] bg-[#FAF9F6] p-4">
                  <span className="text-[11px] uppercase tracking-wider text-[#5846D6] font-extrabold">
                    {question.question_type.replace(/_/g, " ")} ·{" "}
                    {question.is_unassisted ? "Independent" : "Assisted with Hint"}
                  </span>
                  <p className="text-base font-bold text-[#17182B] mt-1">{question.prompt}</p>
                </div>

                {question.options && question.options.length > 0 ? (
                  <div className="space-y-2">
                    {question.options.map((opt) => (
                      <motion.label
                        key={opt}
                        whileTap={{ scale: 0.985 }}
                        className={`flex items-start gap-3 rounded-2xl border p-3.5 text-sm cursor-pointer transition ${
                          answerText === opt
                            ? "bg-[#F7F5FF] border-[#9B8CFF] text-[#17182B] shadow-xs"
                            : "bg-[#FAF9F6] border-[#ECE9E0] text-[#25243A] hover:border-[#D3CFC4]"
                        }`}
                      >
                        <input
                          type="radio"
                          name="recall-mcq"
                          value={opt}
                          checked={answerText === opt}
                          onChange={() => setAnswerText(opt)}
                          className="mt-1"
                        />
                        <span>{opt}</span>
                      </motion.label>
                    ))}
                  </div>
                ) : (
                  <textarea
                    rows={4}
                    value={answerText}
                    onChange={(e) => setAnswerText(e.target.value)}
                    placeholder="Write your answer from memory..."
                    className="w-full rounded-xl bg-[#F6F5F2] border border-[#DFDDD4] px-3.5 py-2.5 text-sm text-[#25243A] placeholder:text-[#777586]/70 focus:bg-white focus:border-[#9B8CFF] focus:outline-none"
                  />
                )}

                <div className="flex flex-wrap items-center justify-between gap-3">
                  <div className="flex items-center gap-2 text-xs">
                    <span className="text-[#777586]">Confidence:</span>
                    {(["low", "medium", "high"] as ConfidenceLevel[]).map((lvl) => (
                      <motion.button
                        key={lvl}
                        type="button"
                        whileTap={{ scale: 0.94 }}
                        onClick={() => setConfidence(lvl)}
                        className={`px-3 py-1 rounded-lg capitalize border transition cursor-pointer ${
                          confidence === lvl
                            ? "bg-[#9B8CFF] text-white border-[#9B8CFF] font-bold"
                            : "bg-[#F6F5F2] border-[#DFDDD4] text-[#25243A]"
                        }`}
                      >
                        {lvl}
                      </motion.button>
                    ))}
                  </div>

                  <TactileButton
                    type="submit"
                    disabled={loading || !answerText.trim()}
                    className="inline-flex items-center gap-2 px-5 py-2 rounded-xl clay-btn-mint text-xs font-bold disabled:opacity-45"
                  >
                    <Send className="h-3.5 w-3.5" />
                    Submit &amp; Update FSRS
                  </TactileButton>
                </div>
              </form>
            )}

            {evaluation && (
              <motion.div
                initial={{ opacity: 0, y: 6 }}
                animate={{ opacity: 1, y: 0 }}
                className={`rounded-2xl border p-4 space-y-1.5 text-xs ${
                  evaluation.is_correct
                    ? question?.is_unassisted
                      ? "bg-[#F2FCF8] border-[#70D6B2]/55 text-[#12684B]"
                      : "bg-[#FFF8EC] border-[#FFB45D]/60 text-[#8E4F07]"
                    : "bg-[#FFF8EC] border-[#FFB45D]/60 text-[#8E4F07]"
                }`}
              >
                <div className="flex items-center justify-between font-bold">
                  <span className="flex items-center gap-1.5">
                    <CheckCircle2 className="h-4 w-4" />
                    {evaluation.is_correct
                      ? question?.is_unassisted
                        ? "Correct (Independent Recall)"
                        : "Correct (With Assistance — does not count as independent mastery)"
                      : `Supportive Note (${evaluation.error_category.replace(/_/g, " ")})`}
                  </span>
                  <span>Score {Math.round(evaluation.score * 100)}%</span>
                </div>
                <p className="text-[#25243A]">{evaluation.feedback_summary}</p>
                {evaluation.updated_mastery.next_review_at && (
                  <p className="text-[#777586]">
                    Next FSRS review:{" "}
                    {new Date(evaluation.updated_mastery.next_review_at).toLocaleString()}
                  </p>
                )}
              </motion.div>
            )}
          </section>
        </div>
      )}
    </div>
  );
}
