import {
  ArrowRight,
  BookOpen,
  CheckCircle2,
  Clock,
  Compass,
  FlaskConical,
  Lightbulb,
  Play,
  Sparkles,
} from "lucide-react";
import { motion } from "framer-motion";
import type {
  ConceptOut,
  DashboardOut,
  DebuggerInterventionOut,
  OutlineResponse,
  SpaceResponse,
} from "../api/types";
import {
  ClayPuzzleIllustration,
  ClayTrophyIllustration,
} from "../components/ClayIllustrations";
import {
  AnimatedNumber,
  InteractiveCard,
  TactileButton,
} from "../components/MotionPrimitives";
import { QuirkMascot } from "../components/QuirkMascot";
import { StateBadge, TECHNIQUE_LABELS } from "../components/StateBadge";

interface DashboardPageProps {
  dashboard: DashboardOut | null;
  outline: OutlineResponse | null;
  spaces: SpaceResponse[];
  loading: boolean;
  isDemo?: boolean;
  onLaunchOsiDemo: () => void;
  onResetDemo?: () => void;
  onOpenMyLearning: () => void;
  onStudyConcept: (concept: ConceptOut) => void;
  onRecallConcept: (concept: ConceptOut) => void;
  onOpenIntervention: (intervention: DebuggerInterventionOut) => void;
  onSelectSpace: (spaceId: string) => void;
}

export function DashboardPage({
  dashboard,
  outline,
  spaces,
  loading,
  isDemo = false,
  onLaunchOsiDemo,
  onResetDemo,
  onOpenMyLearning,
  onStudyConcept,
  onRecallConcept,
  onOpenIntervention,
  onSelectSpace,
}: DashboardPageProps) {
  if (!dashboard) {
    return (
      <motion.div
        initial={{ opacity: 0, y: 12 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.28 }}
        className="rounded-3xl clay-card clay-hero-backdrop p-8 md:p-10 max-w-4xl"
      >
        <div className="flex flex-col md:flex-row items-start md:items-center gap-7">
          <div className="relative rounded-3xl bg-white/90 p-4 border border-[#FFE1AD] shadow-xs">
            <QuirkMascot expression="curious" prop="book" size={104} />
          </div>
          <div className="flex-1 space-y-3.5">
            <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-[#9B8CFF]/15 text-[#5846D6] text-xs font-bold">
              <Sparkles className="h-3.5 w-3.5" />
              Learn weird. Remember better.
            </span>
            <h3 className="text-2xl md:text-3xl font-extrabold text-[#17182B]">
              Welcome to Quirko — let&apos;s figure out how you learn best
            </h3>
            <p className="text-sm text-[#777586] leading-relaxed max-w-2xl">
              Upload your syllabus or notes, explore difficult concepts through analogies, absurd
              stories, and comparison tables, and let the Learning Debugger untangle tricky
              confusions before exam day.
            </p>
            <div className="flex flex-wrap items-center gap-3 pt-2">
              <TactileButton
                type="button"
                disabled={loading}
                onClick={onLaunchOsiDemo}
                className="inline-flex items-center gap-2 px-5 py-3 rounded-xl clay-btn-tangerine font-bold text-sm disabled:opacity-60"
              >
                <FlaskConical className="h-4 w-4" />
                {loading ? "Preparing Demo..." : "Launch OSI Reference Model Demo"}
              </TactileButton>
              <TactileButton
                type="button"
                onClick={onOpenMyLearning}
                className="inline-flex items-center gap-2 px-5 py-3 rounded-xl border border-[#DFDDD4] bg-white text-[#25243A] font-semibold text-sm hover:bg-[#FAF9F6]"
              >
                Upload Notes or Paste Syllabus
                <ArrowRight className="h-4 w-4" />
              </TactileButton>
            </div>
          </div>
        </div>
      </motion.div>
    );
  }

  const totalConcepts = dashboard.space.concept_count;
  const exploredCount = totalConcepts - (dashboard.state_counts.not_explored ?? 0);
  const retainedCount = dashboard.state_counts.retained ?? 0;
  const revisionCount =
    (dashboard.state_counts.needs_revision ?? 0) + (dashboard.state_counts.struggling ?? 0);
  const masteryPct = totalConcepts > 0 ? Math.round((retainedCount / totalConcepts) * 100) : 0;

  const primaryConcept =
    dashboard.recommended_next[0] ?? dashboard.due_concepts[0] ?? outline?.concepts[0] ?? null;

  const mascotExpression =
    dashboard.active_interventions.length > 0
      ? "thinking"
      : totalConcepts > 0 && retainedCount === totalConcepts
        ? "celebrating"
        : "curious";

  const bestTechnique = [...dashboard.technique_stats]
    .filter((t) => t.attempts > 0)
    .sort(
      (a, b) =>
        b.subsequent_passes / Math.max(b.attempts, 1) -
        a.subsequent_passes / Math.max(a.attempts, 1)
    )[0];

  const overconfidentCount = dashboard.calibration_history.filter(
    (pt) => pt.confidence === "high" && !pt.is_correct
  ).length;

  return (
    <div className="space-y-6">
      {/* Welcome Banner with tactile Cream-to-Mint Clay Backdrop */}
      <motion.section
        initial={{ opacity: 0, y: 10 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.24 }}
        className="rounded-3xl clay-card clay-hero-backdrop p-6 md:p-7 flex flex-col lg:flex-row lg:items-center justify-between gap-6"
      >
        <div className="flex items-start sm:items-center gap-5">
          <div className="rounded-2xl bg-white/95 p-2.5 border border-[#FFE1AD] shadow-xs shrink-0">
            <QuirkMascot expression={mascotExpression} prop="none" size={88} />
          </div>
          <div className="space-y-1.5">
            <div className="flex flex-wrap items-center gap-2">
              <p className="text-xs font-bold uppercase tracking-wider text-[#5846D6]">
                {dashboard.space.subject}
              </p>
              {isDemo && (
                <span className="inline-flex items-center gap-1 rounded-full bg-[#FFB45D]/25 border border-[#FFB45D]/60 px-2.5 py-0.5 text-[10px] font-extrabold uppercase tracking-wider text-[#8E4F07]">
                  <FlaskConical className="h-3 w-3" />
                  Interactive Demo Account
                </span>
              )}
            </div>
            <h3 className="text-2xl font-extrabold text-[#17182B]">
              {dashboard.active_interventions.length > 0
                ? "Let’s untangle a tricky concept together"
                : retainedCount === totalConcepts && totalConcepts > 0
                  ? "Every concept in this space is retained!"
                  : `Ready to master ${dashboard.space.title}?`}
            </h3>
            <p className="text-sm text-[#777586] max-w-xl">
              {dashboard.active_interventions.length > 0
                ? "Quirk spotted a recurring mix-up in your recent answers and prepared a side-by-side comparison to clear it up."
                : primaryConcept
                  ? `Suggested next step: dive into "${primaryConcept.name}" or clear your scheduled recalls.`
                  : "Add study material in My Learning to map out your next concepts."}
            </p>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-3 shrink-0">
          {totalConcepts > 0 && retainedCount === totalConcepts && (
            <ClayTrophyIllustration size={56} />
          )}
          {primaryConcept && (
            <TactileButton
              type="button"
              onClick={() => onStudyConcept(primaryConcept)}
              className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl clay-btn-tangerine font-bold text-sm"
            >
              <Play className="h-4 w-4 fill-current" />
              Start Learning
            </TactileButton>
          )}
          <TactileButton
            type="button"
            onClick={onOpenMyLearning}
            className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl border border-[#E2DFD7] bg-white text-[#25243A] text-sm font-semibold hover:bg-[#FAF9F6]"
          >
            <BookOpen className="h-4 w-4 text-[#777586]" />
            Manage Material
          </TactileButton>
          {isDemo && onResetDemo && (
            <TactileButton
              type="button"
              disabled={loading}
              onClick={onResetDemo}
              className="inline-flex items-center gap-1.5 px-3.5 py-2.5 rounded-xl border border-[#FFB45D]/70 bg-[#FFF2D9] text-[#8E4F07] text-xs font-bold hover:bg-[#ffe8bf] disabled:opacity-50"
            >
              {loading ? "Restoring..." : "Restore Initial Demo"}
            </TactileButton>
          )}
        </div>
      </motion.section>

      {/* Learning Debugger Gentle Insight Banner */}
      {dashboard.active_interventions.length > 0 && (
        <motion.section
          initial={{ opacity: 0, scale: 0.98 }}
          animate={{ opacity: 1, scale: 1 }}
          className="rounded-3xl border-2 border-[#FFB45D]/60 bg-[#FFF8EC] p-5 md:p-6 space-y-4 shadow-xs"
        >
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div className="flex items-center gap-3">
              <QuirkMascot expression="thinking" size={56} animateOnMount={false} />
              <div>
                <span className="inline-flex items-center gap-1 text-xs font-bold text-[#8E4F07]">
                  <Lightbulb className="h-3.5 w-3.5" />
                  Learning Debugger Insight
                </span>
                <p className="text-sm font-bold text-[#25243A]">
                  &ldquo;Hmm... I think we&apos;ve mixed up two concepts. Let&apos;s untangle
                  them!&rdquo;
                </p>
              </div>
            </div>
            <ClayPuzzleIllustration size={52} />
          </div>

          <div
            className={`grid grid-cols-1 gap-4 ${
              dashboard.active_interventions.length > 1 ? "xl:grid-cols-2" : ""
            }`}
          >
            {dashboard.active_interventions.map((inv) => {
              const rows = inv.intervention_payload?.comparison_rows ?? [];
              const cols =
                rows.length > 0
                  ? Object.keys(rows[0])
                      .filter((c) => c !== "common_trap")
                      .slice(0, 3)
                  : [];
              const showInlinePreview =
                dashboard.active_interventions.length === 1 && rows.length > 0 && cols.length > 0;

              return (
                <InteractiveCard
                  key={inv.id}
                  className="rounded-2xl border border-[#F0DCB8] bg-white p-5 shadow-xs"
                >
                  <div
                    className={
                      showInlinePreview
                        ? "grid grid-cols-1 lg:grid-cols-[0.95fr_1.05fr] gap-5 items-center"
                        : "flex flex-col justify-between gap-3"
                    }
                  >
                    <div className="space-y-3">
                      <div className="space-y-1.5">
                        <div className="flex flex-wrap items-center gap-2">
                          <span className="font-display font-extrabold text-base text-[#17182B]">
                            {inv.concept_name}
                            {inv.confused_with_name ? ` vs. ${inv.confused_with_name}` : ""}
                          </span>
                          <span className="text-[11px] px-2.5 py-0.5 rounded-full bg-[#9B8CFF]/15 text-[#5846D6] font-bold">
                            {inv.diagnosis_category.replace(/_/g, " ")}
                          </span>
                        </div>
                        <p className="text-xs leading-relaxed text-[#5D5B6C]">
                          {inv.evidence_summary}
                        </p>
                      </div>

                      <TactileButton
                        type="button"
                        onClick={() => onOpenIntervention(inv)}
                        className="inline-flex items-center gap-1.5 px-4 py-2.5 rounded-xl clay-btn-tangerine text-xs font-extrabold"
                      >
                        Open {TECHNIQUE_LABELS[inv.recommended_technique]?.name ?? "Comparison"}
                        <ArrowRight className="h-3.5 w-3.5" />
                      </TactileButton>
                    </div>

                    {showInlinePreview && (
                      <div className="overflow-x-auto rounded-xl border border-[#E2DFD7] bg-[#FAF9F6]">
                        <table className="w-full table-fixed text-left text-[11px]">
                          <thead className="bg-[#17182B] text-[#FFF2D9]">
                            <tr>
                              {cols.map((col) => (
                                <th
                                  key={col}
                                  className="px-3 py-2 font-semibold capitalize break-words"
                                >
                                  {col.replace(/_/g, " ")}
                                </th>
                              ))}
                            </tr>
                          </thead>
                          <tbody className="divide-y divide-[#ECE9E0] bg-white">
                            {rows.slice(0, 2).map((row, idx) => (
                              <tr key={idx} className={idx % 2 === 1 ? "bg-[#FAF9F6]" : ""}>
                                {cols.map((col, colIdx) => (
                                  <td
                                    key={col}
                                    className={`px-3 py-2 align-top break-words leading-relaxed ${
                                      colIdx === 0
                                        ? "font-bold text-[#17182B]"
                                        : "text-[#25243A]"
                                    }`}
                                  >
                                    {row[col]}
                                  </td>
                                ))}
                              </tr>
                            ))}
                          </tbody>
                        </table>
                      </div>
                    )}
                  </div>
                </InteractiveCard>
              );
            })}
          </div>
        </motion.section>
      )}

      {/* Learning Overview + Today's Focus */}
      <div className="grid grid-cols-1 xl:grid-cols-3 gap-6">
        {/* Today's Focus */}
        <section className="xl:col-span-2 rounded-3xl clay-card p-6 space-y-4">
          <div className="flex items-center justify-between">
            <div>
              <h3 className="text-lg font-extrabold text-[#17182B]">Today&apos;s Focus</h3>
              <p className="text-xs text-[#777586]">
                Prioritized from prerequisite dependencies, active gaps, and recall timing
              </p>
            </div>
            <Compass className="h-5 w-5 text-[#9B8CFF]" />
          </div>

          {dashboard.recommended_next.length === 0 ? (
            <div className="rounded-2xl border border-[#70D6B2]/45 bg-[#F2FCF8] p-5 flex items-center gap-4">
              <ClayTrophyIllustration size={54} />
              <p className="text-sm text-[#12684B] font-medium">
                All concepts in this space are currently retained! Try mixed practice in Recall
                Center or add new chapters in My Learning.
              </p>
            </div>
          ) : (
            <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
              {dashboard.recommended_next.map((concept, idx) => (
                <InteractiveCard
                  key={concept.id}
                  initial={{ opacity: 0, y: 8 }}
                  animate={{ opacity: 1, y: 0 }}
                  transition={{ delay: idx * 0.05, duration: 0.2 }}
                  className="rounded-2xl border border-[#ECE9E0] bg-[#FAF9F6] p-4 flex flex-col justify-between gap-3 hover:border-[#9B8CFF]/60 hover:bg-white transition-colors"
                >
                  <div className="space-y-2">
                    <div className="flex flex-wrap items-center justify-between gap-1.5">
                      <span className="font-bold text-sm text-[#17182B]">{concept.name}</span>
                      <StateBadge state={concept.state} />
                    </div>
                    <p className="text-xs text-[#777586] text-clamp-3 leading-relaxed">
                      {concept.summary}
                    </p>
                  </div>
                  <div className="flex items-center gap-2 pt-2 border-t border-[#ECE9E0]">
                    <TactileButton
                      type="button"
                      onClick={() => onStudyConcept(concept)}
                      className="flex-1 px-3 py-1.5 rounded-xl bg-[#9B8CFF]/15 text-[#5846D6] text-xs font-bold hover:bg-[#9B8CFF]/25"
                    >
                      Study
                    </TactileButton>
                    <TactileButton
                      type="button"
                      onClick={() => onRecallConcept(concept)}
                      className="px-3 py-1.5 rounded-xl border border-[#E2DFD7] bg-white text-[#25243A] text-xs font-semibold hover:bg-[#F6F5F2]"
                    >
                      Recall
                    </TactileButton>
                  </div>
                </InteractiveCard>
              ))}
            </div>
          )}
        </section>

        {/* Learning Overview */}
        <section className="rounded-3xl clay-card p-6 flex flex-col justify-between space-y-5">
          <div className="flex items-center justify-between">
            <div>
              <h3 className="text-lg font-extrabold text-[#17182B]">Learning Overview</h3>
              <p className="text-xs text-[#777586]">Understanding &amp; independent retention</p>
            </div>
            <CheckCircle2 className="h-5 w-5 text-[#3EB98E]" />
          </div>

          <div className="space-y-2.5">
            <div className="flex items-baseline justify-between gap-2">
              <span className="text-xs font-semibold text-[#777586]">Concepts Retained</span>
              <span className="text-lg font-extrabold text-[#12684B]">
                <AnimatedNumber value={retainedCount} /> of {totalConcepts} (
                <AnimatedNumber value={masteryPct} suffix="%" />)
              </span>
            </div>
            <div className="h-3 rounded-full bg-[#EFECE4] overflow-hidden p-0.5">
              <motion.div
                initial={{ width: 0 }}
                animate={{ width: `${masteryPct}%` }}
                transition={{ duration: 0.5, ease: "easeOut" }}
                className="h-full rounded-full bg-gradient-to-r from-[#70D6B2] to-[#3EB98E]"
              />
            </div>
            <p className="text-[11px] text-[#777586]">
              Verified through independent unassisted recall
            </p>
          </div>

          <dl className="grid grid-cols-2 gap-3 text-xs">
            <div className="rounded-2xl bg-[#F6F5F2] p-3">
              <dt className="text-[#777586]">Subjects</dt>
              <dd className="text-xl font-extrabold text-[#17182B] mt-0.5">
                <AnimatedNumber value={spaces.length} />
              </dd>
            </div>
            <div className="rounded-2xl bg-[#F7F5FF] p-3">
              <dt className="text-[#5846D6]">Explored</dt>
              <dd className="text-xl font-extrabold text-[#5846D6] mt-0.5">
                <AnimatedNumber value={exploredCount} />/{totalConcepts}
              </dd>
            </div>
            <div className="rounded-2xl bg-[#F2FCF8] p-3">
              <dt className="text-[#12684B]">Retained</dt>
              <dd className="text-xl font-extrabold text-[#12684B] mt-0.5">
                <AnimatedNumber value={retainedCount} />
              </dd>
            </div>
            <div className="rounded-2xl bg-[#FFF8EC] p-3">
              <dt className="text-[#8E4F07]">Need Revision</dt>
              <dd className="text-xl font-extrabold text-[#8E4F07] mt-0.5">
                <AnimatedNumber value={revisionCount} />
              </dd>
            </div>
          </dl>
        </section>
      </div>

      {/* Continue Learning + Upcoming Revisions + Learning Insights */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Continue Learning */}
        <section className="rounded-3xl clay-card p-6 space-y-4">
          <h3 className="text-base font-extrabold text-[#17182B]">Continue Learning</h3>
          <div className="space-y-2.5">
            {spaces.slice(0, 3).map((s) => {
              const pct =
                s.concept_count > 0 ? Math.round((s.retained_count / s.concept_count) * 100) : 0;
              const isCurrent = s.id === dashboard.space.id;
              return (
                <motion.button
                  key={s.id}
                  type="button"
                  whileHover={{ x: 3 }}
                  whileTap={{ scale: 0.99 }}
                  onClick={() => onSelectSpace(s.id)}
                  className={`w-full text-left rounded-2xl p-3.5 border transition cursor-pointer ${
                    isCurrent
                      ? "border-[#9B8CFF] bg-[#F7F5FF]"
                      : "border-[#ECE9E0] bg-[#FAF9F6] hover:border-[#D5D1C8]"
                  }`}
                >
                  <div className="flex items-center justify-between gap-2">
                    <span className="font-bold text-sm text-[#17182B] truncate">{s.title}</span>
                    <span className="text-xs font-bold text-[#5846D6]">{pct}%</span>
                  </div>
                  <p className="text-xs text-[#777586] mt-0.5">
                    {s.subject} · {s.concept_count} concepts
                  </p>
                </motion.button>
              );
            })}
          </div>
          {outline && outline.chapters.length > 0 && (
            <div className="pt-2 border-t border-[#ECE9E0] text-xs text-[#777586]">
              Chapters: {outline.chapters.map((ch) => ch.title).join(" · ")}
            </div>
          )}
        </section>

        {/* Upcoming Revisions */}
        <section className="rounded-3xl clay-card p-6 space-y-4">
          <div className="flex items-center justify-between">
            <h3 className="text-base font-extrabold text-[#17182B]">Upcoming Revisions</h3>
            <Clock className="h-4 w-4 text-[#E59436]" />
          </div>
          {dashboard.due_concepts.length === 0 ? (
            <p className="text-xs text-[#777586] leading-relaxed">
              No revisions are overdue right now. As you complete active recall checks, FSRS will
              surface concepts here right before you forget them.
            </p>
          ) : (
            <div className="space-y-2.5">
              {dashboard.due_concepts.slice(0, 4).map((c) => (
                <div
                  key={c.id}
                  className="rounded-2xl border border-[#ECE9E0] bg-[#FAF9F6] p-3 flex items-center justify-between gap-2"
                >
                  <div className="min-w-0">
                    <p className="font-bold text-xs text-[#17182B] truncate">{c.name}</p>
                    <p className="text-[11px] text-[#777586]">
                      {c.state === "struggling" ? "High priority" : "Scheduled review"}
                    </p>
                  </div>
                  <TactileButton
                    type="button"
                    onClick={() => onRecallConcept(c)}
                    className="px-3 py-1.5 rounded-xl clay-btn-tangerine text-xs font-bold shrink-0"
                  >
                    Practice
                  </TactileButton>
                </div>
              ))}
            </div>
          )}
        </section>

        {/* Learning Insights */}
        <section className="rounded-3xl clay-card p-6 space-y-4">
          <div className="flex items-center justify-between">
            <h3 className="text-base font-extrabold text-[#17182B]">Learning Insights</h3>
            <Lightbulb className="h-4 w-4 text-[#9B8CFF]" />
          </div>
          <ul className="space-y-2.5 text-xs text-[#25243A]">
            <li className="rounded-2xl bg-[#F6F5F2] p-3.5">
              <span className="font-bold text-[#17182B]">Best-performing method: </span>
              {bestTechnique
                ? `${TECHNIQUE_LABELS[bestTechnique.technique]?.name ?? bestTechnique.technique} (${bestTechnique.subsequent_passes}/${bestTechnique.attempts} unassisted passes)`
                : "Complete a studio lesson + recall check to measure which technique works best for you."}
            </li>
            <li className="rounded-2xl bg-[#F6F5F2] p-3.5">
              <span className="font-bold text-[#17182B]">Confidence calibration: </span>
              {dashboard.calibration_history.length === 0
                ? "No recall responses logged yet."
                : overconfidentCount > 0
                  ? `${overconfidentCount} high-confidence answer(s) missed — test yourself without notes before moving on.`
                  : "Your confidence ratings align well with your recall accuracy."}
            </li>
            <li className="rounded-2xl bg-[#F6F5F2] p-3.5">
              <span className="font-bold text-[#17182B]">Suggested next step: </span>
              {primaryConcept
                ? `Review "${primaryConcept.name}" using an adaptive explanation or Feynman teach-back.`
                : "Ingest study notes in My Learning to begin."}
            </li>
          </ul>
        </section>
      </div>
    </div>
  );
}
