import { useState } from "react";
import { CheckCircle2, Lightbulb, Send, Sparkles } from "lucide-react";
import { motion } from "framer-motion";
import { api } from "../api/client";
import type {
  AnswerEvaluationOut,
  ConfidenceLevel,
  DebuggerInterventionOut,
} from "../api/types";
import { ArtifactCard } from "./ArtifactCard";
import { ClayPuzzleIllustration } from "./ClayIllustrations";
import { TactileButton } from "./MotionPrimitives";
import { QuirkMascot } from "./QuirkMascot";
import { TECHNIQUE_LABELS } from "./StateBadge";

interface DebuggerPanelProps {
  intervention: DebuggerInterventionOut;
  onResolved: (evalResult: AnswerEvaluationOut) => void;
}

export function DebuggerPanel({ intervention, onResolved }: DebuggerPanelProps) {
  const [answer, setAnswer] = useState("");
  const [confidence, setConfidence] = useState<ConfidenceLevel>("medium");
  const [submitting, setSubmitting] = useState(false);
  const [feedback, setFeedback] = useState<AnswerEvaluationOut | null>(null);
  const [error, setError] = useState<string | null>(null);

  const isResolved = Boolean(feedback?.is_correct && feedback.score >= 0.65);

  async function handleVerify(e: React.FormEvent) {
    e.preventDefault();
    if (!answer.trim()) return;
    setSubmitting(true);
    setError(null);
    try {
      const res = await api.verifyIntervention(intervention.id, {
        answer_text: answer.trim(),
        confidence,
      });
      setFeedback(res);
      onResolved(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Verification failed.");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <motion.section
      initial={{ opacity: 0, y: 12, scale: 0.985 }}
      animate={{ opacity: 1, y: 0, scale: 1 }}
      transition={{ duration: 0.28, ease: "easeOut" }}
      aria-label="Learning Debugger Intervention"
      className="rounded-3xl border-2 border-[#FFB45D]/75 bg-[#FFF8EC] p-6 space-y-5 shadow-md"
    >
      {/* Learning Insight Card */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div className="flex items-start sm:items-center gap-4">
          <div className="rounded-2xl bg-white p-2 border border-[#F0DCB8] shrink-0 shadow-xs">
            <QuirkMascot
              expression={isResolved ? "celebrating" : "thinking"}
              prop={isResolved ? "sparks" : "none"}
              size={68}
            />
          </div>
          <div className="space-y-1">
            <div className="flex flex-wrap items-center gap-2">
              <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full bg-[#9B8CFF]/15 text-[#5846D6] text-xs font-bold">
                <Lightbulb className="h-3.5 w-3.5" />
                Learning Debugger · {intervention.diagnosis_category.replace(/_/g, " ")}
              </span>
              <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full bg-white border border-[#E7D3AC] text-[#8E4F07] text-xs font-bold">
                <Sparkles className="h-3 w-3" />
                Switched to{" "}
                {TECHNIQUE_LABELS[intervention.recommended_technique]?.name ??
                  intervention.recommended_technique}
              </span>
            </div>
            <h3 className="text-lg font-extrabold text-[#17182B]">
              &ldquo;Hmm... I think we&apos;ve mixed up two concepts. Let&apos;s untangle{" "}
              {intervention.concept_name}
              {intervention.confused_with_name ? ` and ${intervention.confused_with_name}` : ""}
              !&rdquo;
            </h3>
            <p className="text-xs text-[#777586]">{intervention.evidence_summary}</p>
          </div>
        </div>
        <div className="hidden md:block shrink-0">
          <ClayPuzzleIllustration size={56} />
        </div>
      </div>

      {/* Contrasting Intervention Content */}
      <ArtifactCard payloadOverride={intervention.intervention_payload} />

      {/* Reassessment without hints */}
      {intervention.verification_question && (
        <div className="rounded-2xl border border-[#70D6B2]/55 bg-white p-5 space-y-3 shadow-xs">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <span className="text-xs font-extrabold uppercase tracking-wider text-[#12684B]">
              Reassessment · Unassisted Check
            </span>
            <span className="text-[11px] text-[#777586]">
              Answer from memory to confirm the confusion is cleared
            </span>
          </div>
          <p className="text-sm font-bold text-[#17182B]">
            {intervention.verification_question.prompt}
          </p>

          <form onSubmit={handleVerify} className="space-y-3">
            <textarea
              rows={3}
              value={answer}
              onChange={(e) => setAnswer(e.target.value)}
              placeholder="Explain the distinction in your own words..."
              className="w-full rounded-xl bg-[#F6F5F2] border border-[#DFDDD4] px-3.5 py-2.5 text-sm text-[#25243A] placeholder:text-[#777586]/70 focus:bg-white focus:border-[#70D6B2] focus:outline-none"
            />
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div className="flex items-center gap-2 text-xs">
                <span className="text-[#777586]">Confidence:</span>
                {(["low", "medium", "high"] as ConfidenceLevel[]).map((lvl) => (
                  <motion.button
                    key={lvl}
                    type="button"
                    whileTap={{ scale: 0.94 }}
                    onClick={() => setConfidence(lvl)}
                    className={`px-2.5 py-1 rounded-lg capitalize border transition cursor-pointer ${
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
                disabled={submitting || !answer.trim()}
                className="inline-flex items-center gap-2 px-4 py-2 rounded-xl clay-btn-mint text-xs font-bold disabled:opacity-45"
              >
                <Send className="h-3.5 w-3.5" />
                {submitting ? "Checking..." : "Verify & Untangle"}
              </TactileButton>
            </div>
          </form>

          {error && <p className="text-xs text-[#B33A2B]">{error}</p>}

          {feedback && (
            <motion.div
              initial={{ opacity: 0, y: 4 }}
              animate={{ opacity: 1, y: 0 }}
              className={`rounded-xl p-3.5 border text-xs space-y-1 ${
                feedback.is_correct
                  ? "bg-[#F2FCF8] border-[#70D6B2]/55 text-[#12684B]"
                  : "bg-[#FFF8EC] border-[#FFB45D]/60 text-[#8E4F07]"
              }`}
            >
              <div className="flex items-center gap-1.5 font-bold">
                <CheckCircle2 className="h-4 w-4" />
                {feedback.is_correct
                  ? `Untangled! Mastery updated to "${feedback.updated_mastery.state.replace(/_/g, " ")}" and next recall scheduled.`
                  : "Still slightly tangled — review the side-by-side table above and try once more."}
              </div>
              <p className="text-[#25243A]">{feedback.feedback_summary}</p>
            </motion.div>
          )}
        </div>
      )}
    </motion.section>
  );
}
