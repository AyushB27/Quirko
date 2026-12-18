import { useState } from "react";
import {
  AlertCircle,
  ArrowRight,
  BookOpenCheck,
  Brain,
  CalendarClock,
  CheckCircle2,
  Columns3,
  Compass,
  FlaskConical,
  HelpCircle,
  KeyRound,
  Lightbulb,
  Loader2,
  Menu,
  MessageSquareText,
  Network,
  RotateCcw,
  ShieldCheck,
  Sparkles,
  X,
} from "lucide-react";
import { AnimatePresence, motion } from "framer-motion";
import { api, type AuthResponse } from "../api/client";
import type { Technique } from "../api/types";
import { AuthDialog, type AuthMode } from "../components/AuthDialog";
import { ClayPuzzleIllustration, ClayTrophyIllustration } from "../components/ClayIllustrations";
import { LandingStudioPreview } from "../components/LandingStudioPreview";
import { InteractiveCard, TactileButton } from "../components/MotionPrimitives";
import { QuirkMascot, type QuirkExpression } from "../components/QuirkMascot";
import { QuirkoLogo } from "../components/QuirkoLogo";
import { StateBadge } from "../components/StateBadge";

interface LandingPageProps {
  onAuthenticated: (session: AuthResponse, options?: { isDemo?: boolean }) => Promise<void>;
}

const JOURNEY_STEPS = [
  {
    step: "01",
    title: "Bring your material.",
    description: "Upload notes, PDFs or choose a topic.",
    detail:
      "Drop in lecture PDFs, markdown notes, or paste a syllabus. Quirko indexes every paragraph so lessons stay grounded in your actual source.",
    accentBg: "bg-[#FFF2D9]",
    accentText: "text-[#8E4F07]",
    chips: ["PDF Lecture", "Study Notes", "Topic Prompt"],
  },
  {
    step: "02",
    title: "Discover how you learn.",
    description: "Quirko breaks material into concepts and chooses suitable teaching techniques.",
    detail:
      "Your material becomes an editable outline of concepts and prerequisites. The adaptive engine ranks which teaching format fits each idea.",
    accentBg: "bg-[#F2EFFF]",
    accentText: "text-[#5846D6]",
    chips: ["Concept Outline", "Prerequisites", "Technique Fit"],
  },
  {
    step: "03",
    title: "Understand and test yourself.",
    description:
      "Learn through mnemonics, analogies, absurd stories, comparisons and active recall.",
    detail:
      "Explore concepts in your own style, then check real comprehension with unassisted recall questions and Feynman teach-back.",
    accentBg: "bg-[#E9FAF3]",
    accentText: "text-[#12684B]",
    chips: ["6 Learning Modes", "Feynman Check", "Confidence Tag"],
  },
  {
    step: "04",
    title: "Debug and remember.",
    description:
      "Identify misconceptions, correct weak areas and revisit concepts through adaptive revision.",
    detail:
      "Recurring mix-ups trigger the Learning Debugger, while spaced repetition schedules concepts right before they fade.",
    accentBg: "bg-[#F6F5F2]",
    accentText: "text-[#17182B]",
    chips: ["Debugger Repair", "FSRS Schedule", "Retained Mastery"],
  },
] as const;

interface TechniqueShowcaseItem {
  id: Technique;
  title: string;
  icon: typeof KeyRound;
  badgeColor: string;
  iconColor: string;
  summary: string;
  bestWhen: string;
  sampleLabel: string;
  sampleContent: string;
  sampleMapping: string;
}

const TECHNIQUE_SHOWCASE: TechniqueShowcaseItem[] = [
  {
    id: "mnemonic",
    title: "Mnemonics",
    icon: KeyRound,
    badgeColor: "bg-[#FFF2D9] border-[#FFD394]",
    iconColor: "text-[#8E4F07]",
    summary: "Compact acronyms and rhythmic memory anchors for multi-part rules and lists.",
    bestWhen: "Ordered stacks or multi-step hierarchies keep slipping.",
    sampleLabel: "OSI Stack · Top-Down Anchor",
    sampleContent:
      "All People Seem To Need Data Processing — Application, Presentation, Session, Transport, Network, Data Link, Physical.",
    sampleMapping: "Locks in Layer 7 down to Layer 1 so you never swap Network and Transport order.",
  },
  {
    id: "absurd_story",
    title: "Absurd Stories",
    icon: Sparkles,
    badgeColor: "bg-[#F2EFFF] border-[#C9C0FF]",
    iconColor: "text-[#5846D6]",
    summary: "Unforgettable, vivid mini-narratives that make abstract mechanisms stick.",
    bestWhen: "Dry textbook prose blurs together after one reading.",
    sampleLabel: "Comedy & Absurd · 7-Layer Relay",
    sampleContent:
      "A hungry CEO orders anchovy pizza (Application), a translator packs encrypted UTF-8 origami (Presentation), a clerk stamps port numbers on crates (Transport), and highway routers read ZIP codes (Network).",
    sampleMapping: "Each quirky character maps directly to an OSI layer's exact encapsulation job.",
  },
  {
    id: "analogy",
    title: "Analogies",
    icon: Lightbulb,
    badgeColor: "bg-[#E9FAF3] border-[#9EE4CA]",
    iconColor: "text-[#12684B]",
    summary: "Familiar real-world mental models paired with where the analogy breaks down.",
    bestWhen: "You need fast intuition for an unfamiliar technical mechanism.",
    sampleLabel: "Everyday Mapping + Boundary",
    sampleContent:
      "Network Layer routing is a regional postal hub reading city ZIP codes (IP addresses) to forward packets across highways between cities.",
    sampleMapping: "Break-down note: IP routing is stateless best-effort; TCP handles reliable receipts at Layer 4.",
  },
  {
    id: "comparison_table",
    title: "Comparison Tables",
    icon: Columns3,
    badgeColor: "bg-[#FFF2D9] border-[#FFD394]",
    iconColor: "text-[#8E4F07]",
    summary: "Side-by-side distinction matrices built to separate look-alike concepts.",
    bestWhen: "Two related layers or ideas keep getting swapped under exam pressure.",
    sampleLabel: "Boundary Matrix · Network vs. Transport",
    sampleContent:
      "Contrasts addressing (IP addresses vs. port numbers), scope (host-to-host vs. process-to-process), and protocols (IP/OSPF vs. TCP/UDP).",
    sampleMapping: "Directly resolves concept confusion pairs tracked on your Knowledge Map.",
  },
  {
    id: "feynman_teach_back",
    title: "Feynman Teach-Back",
    icon: MessageSquareText,
    badgeColor: "bg-[#F2EFFF] border-[#C9C0FF]",
    iconColor: "text-[#5846D6]",
    summary: "Explain a concept in plain language without notes and get pinpoint gap feedback.",
    bestWhen: "You feel like you understand it, until you have to explain it aloud.",
    sampleLabel: "Plain-English Verification",
    sampleContent:
      "Explain why switches use MAC addresses at Layer 2 while routers use IP addresses at Layer 3. Quirko highlights missing details instead of vague praise.",
    sampleMapping: "Exposes false fluency before high-stakes recall tests.",
  },
  {
    id: "active_recall",
    title: "Active Recall",
    icon: HelpCircle,
    badgeColor: "bg-[#E9FAF3] border-[#9EE4CA]",
    iconColor: "text-[#12684B]",
    summary: "Unassisted retrieval checks paired with confidence calibration ratings.",
    bestWhen: "Confirming independent memory before advancing a concept to Retained.",
    sampleLabel: "Unassisted Retrieval + Confidence",
    sampleContent:
      "Answer without hints and rate your confidence (low, medium, high) so Quirko catches overconfident misconceptions early.",
    sampleMapping: "Only independent passes count toward Retained status.",
  },
];

const DEBUGGER_CHECK_OPTIONS = [
  {
    id: "trap",
    label:
      "Network Layer guarantees reliable end-to-end delivery between app processes using TCP port numbers.",
    isCorrect: false,
    feedback:
      "That's the classic Network ↔ Transport mix-up! Port numbers and reliable TCP streams belong to the Transport Layer (Layer 4). The Network Layer (Layer 3) routes packets between hosts using IP addresses.",
  },
  {
    id: "correct",
    label:
      "Network Layer (L3) handles logical IP addressing and routing packets between hosts across networks, while Transport Layer (L4) handles port-based process delivery and TCP reliability.",
    isCorrect: true,
    feedback:
      "Untangled! You separated host-to-host IP routing (Network Layer) from process-to-process port delivery and reliability (Transport Layer). Quirko records an independent pass and updates your schedule.",
  },
] as const;

const RETENTION_PILLARS = [
  {
    title: "Adaptive learning techniques",
    description:
      "Quirko tracks which format actually leads to unassisted passes for you—not what you merely clicked—and adapts its recommendations per concept.",
    icon: Compass,
  },
  {
    title: "Knowledge Map",
    description:
      "See prerequisites, related ideas, and active confusion links in one interactive concept graph so weak foundations never stay hidden.",
    icon: Network,
  },
  {
    title: "Mastery tracking",
    description:
      "Every concept moves transparently across Not Explored, Learning, Needs Revision, Struggling, and Retained alongside confidence calibration.",
    icon: Brain,
  },
  {
    title: "Spaced repetition",
    description:
      "FSRS memory scheduling estimates stability and retrievability, surfacing concepts right before they fade.",
    icon: CalendarClock,
  },
  {
    title: "Independent recall",
    description:
      "Reading an analogy isn't mastery. Quirko requires unassisted recall and teach-back checks before marking a concept Retained.",
    icon: RotateCcw,
  },
] as const;

export function LandingPage({ onAuthenticated }: LandingPageProps) {
  const [authMode, setAuthMode] = useState<AuthMode | null>(null);
  const [mobileNavOpen, setMobileNavOpen] = useState(false);
  const [demoBusy, setDemoBusy] = useState(false);
  const [demoError, setDemoError] = useState<string | null>(null);
  const [selectedTechniqueId, setSelectedTechniqueId] = useState<Technique>("analogy");
  const [debuggerChoice, setDebuggerChoice] = useState<"trap" | "correct" | null>(null);

  const selectedTechnique =
    TECHNIQUE_SHOWCASE.find((item) => item.id === selectedTechniqueId) ?? TECHNIQUE_SHOWCASE[0];
  const debuggerOption = DEBUGGER_CHECK_OPTIONS.find((opt) => opt.id === debuggerChoice) ?? null;

  const debuggerMascotExpression: QuirkExpression = debuggerOption
    ? debuggerOption.isCorrect
      ? "celebrating"
      : "encouraging"
    : "thinking";

  async function handleExploreDemo() {
    if (demoBusy) return;
    setDemoBusy(true);
    setDemoError(null);
    try {
      const session = await api.demoSignin();
      await onAuthenticated(session, { isDemo: true });
    } catch (err) {
      setDemoError(
        err instanceof Error
          ? err.message
          : "Could not start the interactive demo. Please check that the API server is running."
      );
    } finally {
      setDemoBusy(false);
    }
  }

  return (
    <div className="min-h-screen bg-[#F6F5F2] text-[#25243A]">
      {/* Top Navigation */}
      <header className="sticky top-0 z-40 border-b border-[#E7E3D9] bg-[#F6F5F2]/95 backdrop-blur-xs">
        <div className="mx-auto flex max-w-7xl items-center justify-between gap-4 px-5 py-3.5 sm:px-8">
          <a href="#top" className="flex items-center gap-2.5 shrink-0" aria-label="Quirko home">
            <QuirkoLogo size={36} />
            <span className="font-display text-xl font-extrabold tracking-tight text-[#17182B]">
              quirko
            </span>
          </a>

          <nav
            aria-label="Landing page navigation"
            className="hidden lg:flex items-center gap-7 text-sm font-semibold text-[#4B495C]"
          >
            <a href="#features" className="transition hover:text-[#17182B]">
              Features
            </a>
            <a href="#how-it-works" className="transition hover:text-[#17182B]">
              How it works
            </a>
            <a href="#learning-debugger" className="transition hover:text-[#17182B]">
              Learning Debugger
            </a>
          </nav>

          <div className="hidden md:flex items-center gap-2.5">
            <TactileButton
              type="button"
              disabled={demoBusy}
              onClick={() => void handleExploreDemo()}
              className="inline-flex items-center gap-1.5 rounded-xl border border-[#70D6B2] bg-[#F2FCF8] px-3.5 py-2 text-xs font-extrabold text-[#12684B] hover:bg-[#E4F9F0] disabled:opacity-60"
            >
              <FlaskConical className="h-3.5 w-3.5" aria-hidden="true" />
              <span>{demoBusy ? "Opening demo…" : "Interactive Demo"}</span>
            </TactileButton>
            <button
              type="button"
              onClick={() => setAuthMode("signin")}
              className="rounded-xl px-3.5 py-2 text-xs font-bold text-[#25243A] transition hover:bg-white cursor-pointer"
            >
              Log in
            </button>
            <TactileButton
              type="button"
              onClick={() => setAuthMode("signup")}
              className="inline-flex items-center gap-1.5 rounded-xl bg-[#17182B] px-4 py-2 text-xs font-extrabold text-white shadow-xs transition hover:bg-[#262845]"
            >
              <span>Get started</span>
              <ArrowRight className="h-3.5 w-3.5" aria-hidden="true" />
            </TactileButton>
          </div>

          <button
            type="button"
            aria-label={mobileNavOpen ? "Close menu" : "Open menu"}
            aria-expanded={mobileNavOpen}
            onClick={() => setMobileNavOpen((prev) => !prev)}
            className="md:hidden inline-flex items-center justify-center rounded-xl border border-[#DFDDD4] bg-white p-2 text-[#17182B]"
          >
            {mobileNavOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
          </button>
        </div>

        {/* Mobile Navigation Drawer */}
        <AnimatePresence>
          {mobileNavOpen && (
            <motion.div
              initial={{ opacity: 0, height: 0 }}
              animate={{ opacity: 1, height: "auto" }}
              exit={{ opacity: 0, height: 0 }}
              transition={{ duration: 0.18 }}
              className="md:hidden overflow-hidden border-t border-[#E7E3D9] bg-white px-5 py-4 space-y-3"
            >
              <nav aria-label="Mobile landing navigation" className="flex flex-col gap-2 text-sm font-bold text-[#25243A]">
                <a
                  href="#features"
                  onClick={() => setMobileNavOpen(false)}
                  className="rounded-lg px-2 py-1.5 hover:bg-[#F6F5F2]"
                >
                  Features
                </a>
                <a
                  href="#how-it-works"
                  onClick={() => setMobileNavOpen(false)}
                  className="rounded-lg px-2 py-1.5 hover:bg-[#F6F5F2]"
                >
                  How it works
                </a>
                <a
                  href="#learning-debugger"
                  onClick={() => setMobileNavOpen(false)}
                  className="rounded-lg px-2 py-1.5 hover:bg-[#F6F5F2]"
                >
                  Learning Debugger
                </a>
              </nav>
              <div className="grid grid-cols-1 gap-2 pt-2 border-t border-[#ECE9E0]">
                <button
                  type="button"
                  disabled={demoBusy}
                  onClick={() => {
                    setMobileNavOpen(false);
                    void handleExploreDemo();
                  }}
                  className="inline-flex items-center justify-center gap-2 rounded-xl clay-btn-mint px-4 py-2.5 text-xs font-extrabold disabled:opacity-60"
                >
                  <FlaskConical className="h-3.5 w-3.5" aria-hidden="true" />
                  <span>{demoBusy ? "Opening demo…" : "Explore Interactive Demo"}</span>
                </button>
                <div className="grid grid-cols-2 gap-2">
                  <button
                    type="button"
                    onClick={() => {
                      setMobileNavOpen(false);
                      setAuthMode("signin");
                    }}
                    className="rounded-xl border border-[#DFDDD4] bg-[#F6F5F2] px-4 py-2.5 text-xs font-bold text-[#17182B]"
                  >
                    Log in
                  </button>
                  <button
                    type="button"
                    onClick={() => {
                      setMobileNavOpen(false);
                      setAuthMode("signup");
                    }}
                    className="rounded-xl bg-[#17182B] px-4 py-2.5 text-xs font-extrabold text-white"
                  >
                    Get started
                  </button>
                </div>
              </div>
            </motion.div>
          )}
        </AnimatePresence>
      </header>

      <main id="top">
        {demoError && (
          <div className="mx-auto max-w-7xl px-5 pt-4 sm:px-8">
            <div
              role="alert"
              className="flex items-center justify-between gap-3 rounded-2xl border border-[#F4B4A7] bg-[#FDECE8] px-4 py-3 text-xs font-semibold text-[#B33A2B]"
            >
              <span className="flex items-center gap-2">
                <AlertCircle className="h-4 w-4 shrink-0" aria-hidden="true" />
                {demoError}
              </span>
              <button
                type="button"
                onClick={() => setDemoError(null)}
                aria-label="Dismiss message"
                className="rounded-lg p-1 hover:bg-white/60"
              >
                <X className="h-4 w-4" />
              </button>
            </div>
          </div>
        )}

        {/* 1. HERO SECTION */}
        <section className="mx-auto max-w-7xl px-5 pt-8 pb-16 sm:px-8 lg:pt-10 lg:pb-20">
          <div className="rounded-[2.25rem] border border-[#E7E2D6] bg-white p-7 sm:p-10 lg:p-12 shadow-[0_18px_50px_-28px_rgba(23,24,43,0.16)]">
            <div className="grid grid-cols-1 lg:grid-cols-[0.98fr_1.02fr] gap-10 lg:gap-12 items-center">
              {/* Left Copy + Quirk + CTAs */}
              <motion.div
                initial={{ opacity: 0, y: 12 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ duration: 0.3, ease: "easeOut" }}
                className="space-y-6"
              >
                <div className="inline-flex items-center gap-3 rounded-2xl border border-[#FFE1AD] bg-[#FFF2D9] px-3.5 py-2">
                  <QuirkMascot expression="curious" prop="book" size={54} />
                  <div className="text-left">
                    <p className="text-[11px] font-extrabold uppercase tracking-wider text-[#8E4F07]">
                      Meet Quirk · Your Adaptive Tutor
                    </p>
                    <p className="text-xs font-semibold text-[#25243A]">
                      Curious about what makes ideas finally stick for you.
                    </p>
                  </div>
                </div>

                <h1 className="font-display text-4xl font-extrabold leading-[1.06] tracking-tight text-[#17182B] sm:text-5xl lg:text-[3.4rem]">
                  Learn weird.{" "}
                  <span className="text-[#5846D6]">Remember better.</span>
                </h1>

                <p className="max-w-xl text-base leading-relaxed text-[#5D5B6C] sm:text-lg">
                  Turn confusing concepts into unforgettable learning experiences. Quirko adapts
                  how it teaches you, discovers where you get stuck, and helps you remember what
                  matters.
                </p>

                <div className="flex flex-wrap items-center gap-3.5 pt-1">
                  <TactileButton
                    type="button"
                    disabled={demoBusy}
                    onClick={() => void handleExploreDemo()}
                    className="inline-flex items-center gap-2 rounded-2xl clay-btn-tangerine px-6 py-3.5 text-sm font-extrabold disabled:opacity-60"
                  >
                    {demoBusy ? (
                      <>
                        <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" />
                        <span>Launching Interactive Demo…</span>
                      </>
                    ) : (
                      <>
                        <FlaskConical className="h-4 w-4" aria-hidden="true" />
                        <span>Explore Interactive Demo</span>
                      </>
                    )}
                  </TactileButton>

                  <TactileButton
                    type="button"
                    onClick={() => setAuthMode("signup")}
                    className="inline-flex items-center gap-2 rounded-2xl border border-[#D8D4CA] bg-[#FAF9F6] px-6 py-3.5 text-sm font-extrabold text-[#17182B] transition hover:bg-white"
                  >
                    <span>Start learning</span>
                    <ArrowRight className="h-4 w-4" aria-hidden="true" />
                  </TactileButton>
                </div>

                <div className="flex flex-wrap items-center gap-x-5 gap-y-2 pt-2 text-xs font-semibold text-[#5D5B6C]">
                  <span className="inline-flex items-center gap-1.5">
                    <CheckCircle2 className="h-3.5 w-3.5 text-[#12684B]" aria-hidden="true" />
                    No signup required for the demo
                  </span>
                  <span className="inline-flex items-center gap-1.5">
                    <ShieldCheck className="h-3.5 w-3.5 text-[#5846D6]" aria-hidden="true" />
                    Source-grounded explanations
                  </span>
                </div>
              </motion.div>

              {/* Right Live Studio Preview */}
              <motion.div
                initial={{ opacity: 0, y: 14 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ duration: 0.35, delay: 0.06, ease: "easeOut" }}
              >
                <LandingStudioPreview
                  onExploreDemo={() => void handleExploreDemo()}
                  demoBusy={demoBusy}
                />
              </motion.div>
            </div>
          </div>
        </section>

        {/* 2. HOW QUIRKO WORKS */}
        <section
          id="how-it-works"
          className="scroll-mt-20 mx-auto max-w-7xl px-5 py-16 sm:px-8 lg:py-20"
        >
          <motion.div
            initial={{ opacity: 0, y: 12 }}
            whileInView={{ opacity: 1, y: 0 }}
            viewport={{ once: true, amount: 0.18 }}
            transition={{ duration: 0.28, ease: "easeOut" }}
            className="max-w-2xl space-y-3"
          >
            <span className="inline-flex items-center gap-1.5 rounded-full bg-[#FFF2D9] border border-[#FFD394] px-3 py-1 text-xs font-extrabold uppercase tracking-wider text-[#8E4F07]">
              How Quirko Works
            </span>
            <h2 className="font-display text-3xl font-extrabold tracking-tight text-[#17182B] sm:text-4xl">
              From dense notes to concepts you can explain cold.
            </h2>
            <p className="text-base text-[#5D5B6C] leading-relaxed">
              Quirko turns passive reading into an adaptive four-stage loop built around how your
              memory actually works.
            </p>
          </motion.div>

          <div className="mt-10 grid grid-cols-1 gap-5 md:grid-cols-2 xl:grid-cols-4">
            {JOURNEY_STEPS.map((item, idx) => (
              <InteractiveCard
                key={item.step}
                initial={{ opacity: 0, y: 12 }}
                whileInView={{ opacity: 1, y: 0 }}
                viewport={{ once: true, amount: 0.15 }}
                transition={{ duration: 0.25, delay: idx * 0.05, ease: "easeOut" }}
                className="rounded-3xl clay-card p-6 flex flex-col justify-between gap-5"
              >
                <div className="space-y-4">
                  <div className="flex items-center justify-between">
                    <span
                      className={`inline-flex h-10 w-10 items-center justify-center rounded-2xl font-display text-sm font-extrabold ${item.accentBg} ${item.accentText}`}
                    >
                      {item.step}
                    </span>
                    <span className="text-[11px] font-bold uppercase tracking-wider text-[#777586]">
                      Stage {idx + 1} of 4
                    </span>
                  </div>
                  <div className="space-y-1.5">
                    <h3 className="font-display text-lg font-extrabold text-[#17182B]">
                      {item.title}
                    </h3>
                    <p className="text-sm font-semibold text-[#5846D6]">{item.description}</p>
                    <p className="text-xs leading-relaxed text-[#5D5B6C] pt-1">{item.detail}</p>
                  </div>
                </div>

                <div className="flex flex-wrap gap-1.5 pt-3 border-t border-[#ECE9E0]">
                  {item.chips.map((chip) => (
                    <span
                      key={chip}
                      className="rounded-lg bg-[#F6F5F2] border border-[#E6E2D8] px-2.5 py-1 text-[11px] font-semibold text-[#25243A]"
                    >
                      {chip}
                    </span>
                  ))}
                </div>
              </InteractiveCard>
            ))}
          </div>
        </section>

        {/* 3. LEARNING TECHNIQUES */}
        <section
          id="features"
          className="scroll-mt-20 border-y border-[#E7E3D9] bg-white py-16 lg:py-20"
        >
          <div className="mx-auto max-w-7xl px-5 sm:px-8">
            <motion.div
              initial={{ opacity: 0, y: 12 }}
              whileInView={{ opacity: 1, y: 0 }}
              viewport={{ once: true, amount: 0.18 }}
              transition={{ duration: 0.28, ease: "easeOut" }}
              className="flex flex-col lg:flex-row lg:items-end justify-between gap-6"
            >
              <div className="max-w-2xl space-y-3">
                <span className="inline-flex items-center gap-1.5 rounded-full bg-[#F2EFFF] border border-[#D4CBFF] px-3 py-1 text-xs font-extrabold uppercase tracking-wider text-[#5846D6]">
                  Learning Techniques
                </span>
                <h2 className="font-display text-3xl font-extrabold tracking-tight text-[#17182B] sm:text-4xl">
                  Six ways to make an idea click—not one forced format.
                </h2>
                <p className="text-base text-[#5D5B6C] leading-relaxed">
                  Students don&apos;t all learn the same way. Quirko adapts its teaching approach
                  based on the concept type and which techniques actually help you pass unassisted
                  recall.
                </p>
              </div>
              <p className="text-xs font-bold text-[#5D5B6C] shrink-0">
                Select any card to preview how Quirko uses it
              </p>
            </motion.div>

            <div className="mt-10 grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
              {TECHNIQUE_SHOWCASE.map((tech) => {
                const Icon = tech.icon;
                const isSelected = tech.id === selectedTechniqueId;
                return (
                  <motion.button
                    key={tech.id}
                    type="button"
                    whileHover={{ y: -2 }}
                    whileTap={{ scale: 0.99 }}
                    aria-pressed={isSelected}
                    onClick={() => setSelectedTechniqueId(tech.id)}
                    className={`rounded-3xl border p-6 text-left transition cursor-pointer ${
                      isSelected
                        ? "border-[#17182B] bg-[#FFF8EC] shadow-[0_10px_24px_-14px_rgba(23,24,43,0.22)]"
                        : "border-[#E6E2D8] bg-[#FAF9F6] hover:border-[#C9C3B6] hover:bg-white"
                    }`}
                  >
                    <div className="flex items-center justify-between gap-2">
                      <span
                        className={`inline-flex h-10 w-10 items-center justify-center rounded-2xl border ${tech.badgeColor}`}
                      >
                        <Icon className={`h-5 w-5 ${tech.iconColor}`} aria-hidden="true" />
                      </span>
                      <span
                        className={`rounded-full px-2.5 py-0.5 text-[11px] font-bold ${
                          isSelected
                            ? "bg-[#17182B] text-[#FFF2D9]"
                            : "bg-[#EFECE4] text-[#5D5B6C]"
                        }`}
                      >
                        {isSelected ? "Previewing" : "Inspect"}
                      </span>
                    </div>
                    <h3 className="mt-4 font-display text-lg font-extrabold text-[#17182B]">
                      {tech.title}
                    </h3>
                    <p className="mt-1.5 text-sm leading-relaxed text-[#5D5B6C]">{tech.summary}</p>
                    <p className="mt-3 text-xs font-semibold text-[#25243A]">
                      <span className="text-[#5846D6]">Best when: </span>
                      {tech.bestWhen}
                    </p>
                  </motion.button>
                );
              })}
            </div>

            {/* Interactive Technique Example Spotlight */}
            <AnimatePresence mode="wait">
              <motion.div
                key={selectedTechnique.id}
                initial={{ opacity: 0, y: 8 }}
                animate={{ opacity: 1, y: 0 }}
                exit={{ opacity: 0, y: -4 }}
                transition={{ duration: 0.18, ease: "easeOut" }}
                className="mt-6 rounded-3xl border border-[#E5E0D5] bg-[#17182B] p-6 sm:p-8 text-white"
              >
                <div className="grid grid-cols-1 lg:grid-cols-[1.2fr_0.8fr] gap-6 items-center">
                  <div className="space-y-2.5">
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="rounded-full bg-[#FFB45D]/20 px-3 py-0.5 text-xs font-bold text-[#FFB45D]">
                        {selectedTechnique.title} Example
                      </span>
                      <span className="text-xs font-semibold text-[#BEB3FF]">
                        {selectedTechnique.sampleLabel}
                      </span>
                    </div>
                    <p className="font-display text-lg sm:text-xl font-bold leading-relaxed text-[#FFF2D9]">
                      &ldquo;{selectedTechnique.sampleContent}&rdquo;
                    </p>
                  </div>
                  <div className="rounded-2xl border border-white/15 bg-[#22243E] p-4 space-y-1.5">
                    <p className="text-[11px] font-bold uppercase tracking-wider text-[#70D6B2]">
                      Why it works
                    </p>
                    <p className="text-xs leading-relaxed text-[#E7E4F8]">
                      {selectedTechnique.sampleMapping}
                    </p>
                  </div>
                </div>
              </motion.div>
            </AnimatePresence>
          </div>
        </section>

        {/* 4. LEARNING DEBUGGER */}
        <section
          id="learning-debugger"
          className="scroll-mt-20 mx-auto max-w-7xl px-5 py-16 sm:px-8 lg:py-20"
        >
          <div className="grid grid-cols-1 lg:grid-cols-[0.95fr_1.05fr] gap-10 lg:gap-12 items-start">
            {/* Left Narrative */}
            <motion.div
              initial={{ opacity: 0, y: 12 }}
              whileInView={{ opacity: 1, y: 0 }}
              viewport={{ once: true, amount: 0.18 }}
              transition={{ duration: 0.28, ease: "easeOut" }}
              className="space-y-6"
            >
              <span className="inline-flex items-center gap-1.5 rounded-full bg-[#FFF2D9] border border-[#FFB45D] px-3 py-1 text-xs font-extrabold uppercase tracking-wider text-[#8E4F07]">
                <Lightbulb className="h-3.5 w-3.5" aria-hidden="true" />
                Learning Debugger
              </span>

              <h2 className="font-display text-3xl font-extrabold tracking-tight text-[#17182B] sm:text-4xl">
                Don&apos;t just know that you&apos;re wrong. Understand why.
              </h2>

              <p className="text-base leading-relaxed text-[#5D5B6C]">
                A red &ldquo;incorrect&rdquo; badge doesn&apos;t tell you what went wrong in your
                mental model. Quirko&apos;s Learning Debugger inspects recurring error patterns,
                separates simple slips from deeper conceptual misunderstandings or look-alike
                confusion, and switches its teaching format automatically.
              </p>

              <div className="space-y-3">
                <div className="rounded-2xl clay-card p-4 flex items-start gap-3">
                  <span className="mt-0.5 flex h-7 w-7 shrink-0 items-center justify-center rounded-xl bg-[#F2FCF8] text-[#12684B] font-display text-xs font-extrabold">
                    1
                  </span>
                  <div>
                    <h3 className="text-sm font-extrabold text-[#17182B]">
                      Separates slips from misconceptions
                    </h3>
                    <p className="mt-0.5 text-xs leading-relaxed text-[#5D5B6C]">
                      Distinguishes one-off memory slips from recurring concept confusion,
                      conceptual misunderstandings, or missing prerequisites.
                    </p>
                  </div>
                </div>

                <div className="rounded-2xl clay-card p-4 flex items-start gap-3">
                  <span className="mt-0.5 flex h-7 w-7 shrink-0 items-center justify-center rounded-xl bg-[#F2EFFF] text-[#5846D6] font-display text-xs font-extrabold">
                    2
                  </span>
                  <div>
                    <h3 className="text-sm font-extrabold text-[#17182B]">
                      Switches to targeted comparison
                    </h3>
                    <p className="mt-0.5 text-xs leading-relaxed text-[#5D5B6C]">
                      When two ideas keep colliding—like the Network Layer and Transport
                      Layer—Quirko pauses story mode and builds a side-by-side distinction table.
                    </p>
                  </div>
                </div>

                <div className="rounded-2xl clay-card p-4 flex items-start gap-3">
                  <span className="mt-0.5 flex h-7 w-7 shrink-0 items-center justify-center rounded-xl bg-[#FFF2D9] text-[#8E4F07] font-display text-xs font-extrabold">
                    3
                  </span>
                  <div>
                    <h3 className="text-sm font-extrabold text-[#17182B]">
                      Verifies with an unassisted check
                    </h3>
                    <p className="mt-0.5 text-xs leading-relaxed text-[#5D5B6C]">
                      The intervention only resolves once you explain the boundary cleanly from
                      memory—without hints.
                    </p>
                  </div>
                </div>
              </div>
            </motion.div>

            {/* Right Visual Walkthrough Example */}
            <motion.div
              initial={{ opacity: 0, y: 12 }}
              whileInView={{ opacity: 1, y: 0 }}
              viewport={{ once: true, amount: 0.15 }}
              transition={{ duration: 0.3, ease: "easeOut" }}
              className="rounded-[2rem] border-2 border-[#FFB45D]/75 bg-[#FFF8EC] p-5 sm:p-7 shadow-md space-y-5"
            >
              {/* Triggering Mistake Header */}
              <div className="rounded-2xl border border-[#F4B4A7] bg-white p-4 space-y-2">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <span className="text-[11px] font-extrabold uppercase tracking-wider text-[#B33A2B]">
                    Detected Recall Pattern · Concept Confusion
                  </span>
                  <span className="rounded-full bg-[#FDECE8] px-2.5 py-0.5 text-[11px] font-bold text-[#B33A2B]">
                    Network Layer ↔ Transport Layer
                  </span>
                </div>
                <p className="text-xs text-[#5D5B6C]">
                  Student wrote:{" "}
                  <span className="font-semibold text-[#17182B]">
                    &ldquo;The Network Layer uses TCP port numbers and flow control to ensure
                    reliable end-to-end delivery between processes.&rdquo;
                  </span>
                </p>
              </div>

              {/* Quirk Thinking Intervention */}
              <div className="flex items-start gap-4">
                <div className="rounded-2xl border border-[#F0DCB8] bg-white p-2 shrink-0 shadow-xs">
                  <QuirkMascot
                    expression={debuggerMascotExpression}
                    prop={debuggerOption?.isCorrect ? "sparks" : "none"}
                    size={68}
                    animateOnMount={false}
                  />
                </div>
                <div className="space-y-1.5">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="rounded-full bg-[#9B8CFF]/15 px-2.5 py-0.5 text-[11px] font-bold text-[#5846D6]">
                      Switched to Comparison Table
                    </span>
                    <ClayPuzzleIllustration size={26} />
                  </div>
                  <h3 className="font-display text-base sm:text-lg font-extrabold text-[#17182B]">
                    &ldquo;Hmm... I think we&apos;ve mixed up two layers. Let&apos;s untangle
                    Network Layer and Transport Layer!&rdquo;
                  </h3>
                </div>
              </div>

              {/* Side-by-side Intervention Table matching ArtifactCard */}
              <div className="overflow-x-auto rounded-2xl border border-[#E2DFD7] bg-white">
                <table className="w-full text-left text-xs">
                  <thead className="bg-[#17182B] text-[#FFF2D9]">
                    <tr>
                      <th className="px-3.5 py-2.5 font-semibold">Boundary</th>
                      <th className="px-3.5 py-2.5 font-semibold">Network Layer (L3)</th>
                      <th className="px-3.5 py-2.5 font-semibold">Transport Layer (L4)</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[#ECE9E0]">
                    <tr>
                      <td className="px-3.5 py-2.5 font-bold text-[#17182B]">Delivery scope</td>
                      <td className="px-3.5 py-2.5 text-[#25243A]">
                        Host-to-host packet routing across networks
                      </td>
                      <td className="px-3.5 py-2.5 text-[#25243A]">
                        Process-to-process end-to-end delivery
                      </td>
                    </tr>
                    <tr className="bg-[#FAF9F6]">
                      <td className="px-3.5 py-2.5 font-bold text-[#17182B]">Addressing &amp; protocols</td>
                      <td className="px-3.5 py-2.5 text-[#25243A]">
                        IPv4/IPv6 addresses · IP, ICMP, OSPF, BGP
                      </td>
                      <td className="px-3.5 py-2.5 text-[#25243A]">
                        Port numbers · TCP (reliable) &amp; UDP
                      </td>
                    </tr>
                  </tbody>
                </table>
              </div>

              {/* Interactive Mini Reassessment */}
              <div className="rounded-2xl border border-[#70D6B2]/70 bg-white p-4 space-y-3">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <span className="text-[11px] font-extrabold uppercase tracking-wider text-[#12684B]">
                    Try the Unassisted Check
                  </span>
                  {debuggerChoice && (
                    <button
                      type="button"
                      onClick={() => setDebuggerChoice(null)}
                      className="text-[11px] font-bold text-[#5846D6] hover:underline cursor-pointer"
                    >
                      Reset check
                    </button>
                  )}
                </div>
                <p className="text-xs font-bold text-[#17182B]">
                  Which statement cleanly separates Network Layer from Transport Layer?
                </p>
                <div className="space-y-2">
                  {DEBUGGER_CHECK_OPTIONS.map((opt) => {
                    const picked = debuggerChoice === opt.id;
                    return (
                      <button
                        key={opt.id}
                        type="button"
                        onClick={() => setDebuggerChoice(opt.id)}
                        className={`w-full rounded-xl border p-3 text-left text-xs transition cursor-pointer ${
                          picked
                            ? opt.isCorrect
                              ? "border-[#3EB98E] bg-[#F2FCF8] text-[#12684B] font-semibold"
                              : "border-[#E59436] bg-[#FFF8EC] text-[#8E4F07] font-semibold"
                            : "border-[#ECE9E0] bg-[#FAF9F6] text-[#25243A] hover:border-[#CFCAC0]"
                        }`}
                      >
                        {opt.label}
                      </button>
                    );
                  })}
                </div>
                {debuggerOption && (
                  <p
                    className={`rounded-xl px-3 py-2 text-xs font-medium leading-relaxed ${
                      debuggerOption.isCorrect
                        ? "bg-[#E9FAF3] text-[#12684B]"
                        : "bg-[#FFF2D9] text-[#8E4F07]"
                    }`}
                  >
                    {debuggerOption.feedback}
                  </p>
                )}
              </div>
            </motion.div>
          </div>
        </section>

        {/* 5. PERSONALIZATION AND RETENTION */}
        <section
          id="retention"
          className="scroll-mt-20 border-t border-[#E7E3D9] bg-white py-16 lg:py-20"
        >
          <div className="mx-auto max-w-7xl px-5 sm:px-8">
            <div className="grid grid-cols-1 lg:grid-cols-[1.05fr_0.95fr] gap-10 lg:gap-12 items-center">
              {/* Left Visual Retention & Knowledge Map Preview */}
              <motion.div
                initial={{ opacity: 0, y: 12 }}
                whileInView={{ opacity: 1, y: 0 }}
                viewport={{ once: true, amount: 0.16 }}
                transition={{ duration: 0.28, ease: "easeOut" }}
                className="space-y-4"
              >
                {/* Knowledge Map Mini Preview */}
                <div className="rounded-3xl clay-card bg-[#FAF9F6] p-5 sm:p-6 space-y-4">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div>
                      <p className="text-[11px] font-bold uppercase tracking-wider text-[#5846D6]">
                        Knowledge Map
                      </p>
                      <h3 className="font-display text-base font-extrabold text-[#17182B]">
                        Prerequisites, confusion pairs &amp; mastery states
                      </h3>
                    </div>
                    <Network className="h-5 w-5 text-[#5846D6]" aria-hidden="true" />
                  </div>

                  {/* Connected Nodes using real StateBadge */}
                  <div className="rounded-2xl border border-[#E6E2D8] bg-white p-4 space-y-3">
                    <div className="flex flex-wrap items-center justify-between gap-2 rounded-xl border-2 border-[#3EB98E] bg-[#F2FCF8] px-3.5 py-2.5">
                      <div>
                        <p className="text-xs font-extrabold text-[#17182B]">
                          Data Link Layer (Layer 2)
                        </p>
                        <p className="text-[11px] text-[#5D5B6C]">Prerequisite Foundation · MAC Frames</p>
                      </div>
                      <StateBadge state="retained" />
                    </div>

                    <div className="flex items-center justify-center gap-2 text-[11px] font-bold text-[#5846D6]">
                      <span className="h-4 w-px bg-[#9B8CFF]" aria-hidden="true" />
                      <span>unlocks</span>
                      <span className="h-4 w-px bg-[#9B8CFF]" aria-hidden="true" />
                    </div>

                    <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                      <div className="rounded-xl border-2 border-[#E57363] bg-[#FFF5F3] p-3 space-y-1.5">
                        <div className="flex items-center justify-between gap-1">
                          <span className="text-xs font-extrabold text-[#17182B]">Network Layer</span>
                          <StateBadge state="struggling" />
                        </div>
                        <p className="text-[11px] text-[#5D5B6C]">Debugger intervention active</p>
                      </div>

                      <div className="rounded-xl border-2 border-[#E59436] bg-[#FFF8EC] p-3 space-y-1.5">
                        <div className="flex items-center justify-between gap-1">
                          <span className="text-xs font-extrabold text-[#17182B]">Presentation Layer</span>
                          <StateBadge state="needs_revision" />
                        </div>
                        <p className="text-[11px] text-[#5D5B6C]">Due for FSRS review</p>
                      </div>
                    </div>

                    <div className="flex items-center justify-center">
                      <span className="inline-flex items-center gap-1.5 rounded-full border border-dashed border-[#E57363] bg-[#FFF5F3] px-3 py-1 text-[11px] font-bold text-[#B33A2B]">
                        often confused with: Network Layer ↔ Transport Layer
                      </span>
                    </div>
                  </div>

                  {/* All 5 Mastery States Legend */}
                  <div className="flex flex-wrap items-center gap-2 pt-1">
                    {(
                      [
                        "not_explored",
                        "learning",
                        "needs_revision",
                        "struggling",
                        "retained",
                      ] as const
                    ).map((st) => (
                      <StateBadge key={st} state={st} />
                    ))}
                  </div>
                </div>

                {/* FSRS + Independent Recall Strip */}
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                  <div className="rounded-2xl clay-card p-4 space-y-1.5">
                    <div className="flex items-center justify-between">
                      <span className="text-xs font-extrabold text-[#17182B]">
                        FSRS Spaced Repetition
                      </span>
                      <CalendarClock className="h-4 w-4 text-[#8E4F07]" aria-hidden="true" />
                    </div>
                    <p className="text-xs text-[#5D5B6C] leading-relaxed">
                      Tracks stability in days and retrievability so reviews arrive before decay.
                    </p>
                  </div>
                  <div className="rounded-2xl clay-card p-4 space-y-1.5">
                    <div className="flex items-center justify-between">
                      <span className="text-xs font-extrabold text-[#17182B]">
                        Independent Recall Gate
                      </span>
                      <ClayTrophyIllustration size={28} />
                    </div>
                    <p className="text-xs text-[#5D5B6C] leading-relaxed">
                      Concepts reach Retained only after unassisted recall—never from hints alone.
                    </p>
                  </div>
                </div>
              </motion.div>

              {/* Right Copy */}
              <motion.div
                initial={{ opacity: 0, y: 12 }}
                whileInView={{ opacity: 1, y: 0 }}
                viewport={{ once: true, amount: 0.18 }}
                transition={{ duration: 0.28, ease: "easeOut" }}
                className="space-y-6"
              >
                <span className="inline-flex items-center gap-1.5 rounded-full bg-[#E9FAF3] border border-[#9EE4CA] px-3 py-1 text-xs font-extrabold uppercase tracking-wider text-[#12684B]">
                  Personalization &amp; Retention
                </span>
                <h2 className="font-display text-3xl font-extrabold tracking-tight text-[#17182B] sm:text-4xl">
                  Built for long-term recall, not short-term cramming.
                </h2>
                <p className="text-base text-[#5D5B6C] leading-relaxed">
                  Every interaction updates your concept mastery graph and refines how Quirko
                  teaches you next.
                </p>

                <ul className="space-y-4">
                  {RETENTION_PILLARS.map(({ title, description, icon: Icon }) => (
                    <li key={title} className="flex items-start gap-3.5">
                      <span className="mt-0.5 flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-[#F6F5F2] border border-[#E6E2D8] text-[#17182B]">
                        <Icon className="h-4 w-4 text-[#5846D6]" aria-hidden="true" />
                      </span>
                      <div>
                        <h3 className="text-sm font-extrabold text-[#17182B]">{title}</h3>
                        <p className="mt-0.5 text-xs leading-relaxed text-[#5D5B6C]">
                          {description}
                        </p>
                      </div>
                    </li>
                  ))}
                </ul>
              </motion.div>
            </div>
          </div>
        </section>

        {/* 6. FINAL CTA */}
        <section className="mx-auto max-w-7xl px-5 py-16 sm:px-8 lg:py-20">
          <motion.div
            initial={{ opacity: 0, y: 12 }}
            whileInView={{ opacity: 1, y: 0 }}
            viewport={{ once: true, amount: 0.2 }}
            transition={{ duration: 0.28, ease: "easeOut" }}
            className="rounded-[2.25rem] bg-[#17182B] px-6 py-12 sm:px-12 sm:py-14 text-white shadow-xl"
          >
            <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-8">
              <div className="flex flex-col sm:flex-row sm:items-center gap-6 max-w-2xl">
                <div className="self-start rounded-3xl border border-white/15 bg-[#232542] p-3 shrink-0">
                  <QuirkMascot expression="excited" prop="sparks" size={88} />
                </div>
                <div className="space-y-2.5">
                  <span className="inline-block rounded-full bg-[#FFB45D]/20 px-3 py-0.5 text-xs font-bold text-[#FFB45D]">
                    Learn weird. Remember better.
                  </span>
                  <h2 className="font-display text-3xl font-extrabold tracking-tight text-[#FFF2D9] sm:text-4xl">
                    Ready to make difficult concepts click?
                  </h2>
                  <p className="text-sm leading-relaxed text-[#D8D3FF]">
                    Explore the pre-loaded Computer Networks (OSI Reference Model) workspace right
                    away, or create a private learning space for your own notes.
                  </p>
                </div>
              </div>

              <div className="flex flex-wrap items-center gap-3 shrink-0">
                <TactileButton
                  type="button"
                  disabled={demoBusy}
                  onClick={() => void handleExploreDemo()}
                  className="inline-flex items-center gap-2 rounded-2xl clay-btn-tangerine px-6 py-3.5 text-sm font-extrabold disabled:opacity-60"
                >
                  <FlaskConical className="h-4 w-4" aria-hidden="true" />
                  <span>{demoBusy ? "Opening demo…" : "Explore the demo"}</span>
                </TactileButton>
                <TactileButton
                  type="button"
                  onClick={() => setAuthMode("signup")}
                  className="inline-flex items-center gap-2 rounded-2xl clay-btn-mint px-6 py-3.5 text-sm font-extrabold"
                >
                  <BookOpenCheck className="h-4 w-4" aria-hidden="true" />
                  <span>Create your learning space</span>
                </TactileButton>
              </div>
            </div>
          </motion.div>
        </section>
      </main>

      {/* Footer */}
      <footer className="border-t border-[#E7E3D9] bg-[#F6F5F2]">
        <div className="mx-auto flex max-w-7xl flex-col sm:flex-row items-start sm:items-center justify-between gap-4 px-5 py-8 sm:px-8">
          <div className="flex items-center gap-2.5">
            <QuirkoLogo size={30} />
            <div>
              <span className="font-display text-sm font-extrabold text-[#17182B]">quirko</span>
              <p className="text-xs text-[#5D5B6C]">Learn weird. Remember better.</p>
            </div>
          </div>
          <div className="flex flex-wrap items-center gap-5 text-xs font-semibold text-[#5D5B6C]">
            <a href="#features" className="hover:text-[#17182B]">
              Features
            </a>
            <a href="#how-it-works" className="hover:text-[#17182B]">
              How it works
            </a>
            <a href="#learning-debugger" className="hover:text-[#17182B]">
              Learning Debugger
            </a>
            <button
              type="button"
              onClick={() => setAuthMode("signin")}
              className="hover:text-[#17182B] cursor-pointer"
            >
              Log in
            </button>
          </div>
        </div>
      </footer>

      {/* Dedicated Responsive Authentication Dialog */}
      <AuthDialog
        mode={authMode}
        onChangeMode={(next) => setAuthMode(next)}
        onClose={() => setAuthMode(null)}
        onAuthenticated={onAuthenticated}
      />
    </div>
  );
}
