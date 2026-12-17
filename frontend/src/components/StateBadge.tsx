import {
  AlertCircle,
  CheckCircle2,
  Circle,
  Clock,
  Sparkles,
} from "lucide-react";
import type { LearningState, LearningTheme, Technique } from "../api/types";

export const STATE_META: Record<
  LearningState,
  {
    label: string;
    badgeClass: string;
    nodeBorder: string;
    nodeBg: string;
    nodeText: string;
    icon: typeof Circle;
  }
> = {
  not_explored: {
    label: "Not Explored",
    badgeClass: "bg-[#F0EFEA] text-[#5D5B6B] border-[#DFDDD4]",
    nodeBorder: "#A3A1B0",
    nodeBg: "#FFFFFF",
    nodeText: "#25243A",
    icon: Circle,
  },
  learning: {
    label: "Learning",
    badgeClass: "bg-[#9B8CFF]/15 text-[#5846D6] border-[#9B8CFF]/40",
    nodeBorder: "#9B8CFF",
    nodeBg: "#F7F5FF",
    nodeText: "#25243A",
    icon: Sparkles,
  },
  needs_revision: {
    label: "Needs Revision",
    badgeClass: "bg-[#FFB45D]/20 text-[#8E4F07] border-[#FFB45D]/55",
    nodeBorder: "#E59436",
    nodeBg: "#FFF8EC",
    nodeText: "#25243A",
    icon: Clock,
  },
  struggling: {
    label: "Struggling",
    badgeClass: "bg-[#FDECE8] text-[#B33A2B] border-[#F4B4A7]",
    nodeBorder: "#E57363",
    nodeBg: "#FFF5F3",
    nodeText: "#25243A",
    icon: AlertCircle,
  },
  retained: {
    label: "Retained",
    badgeClass: "bg-[#70D6B2]/20 text-[#12684B] border-[#70D6B2]/55",
    nodeBorder: "#3EB98E",
    nodeBg: "#F2FCF8",
    nodeText: "#25243A",
    icon: CheckCircle2,
  },
};

export const TECHNIQUE_LABELS: Record<Technique, { name: string; hint: string }> = {
  analogy: { name: "Analogy", hint: "Familiar real-world mapping + limitations" },
  absurd_story: { name: "Absurd Story", hint: "Vivid narrative memory hook" },
  mnemonic: { name: "Mnemonic", hint: "Acronym or rhythmic anchor" },
  comparison_table: { name: "Comparison Table", hint: "Side-by-side distinction matrix" },
  feynman_teach_back: { name: "Feynman Explain", hint: "Explain in your own words" },
  active_recall: { name: "Active Recall", hint: "Unassisted retrieval practice" },
};

export const THEME_LABELS: Record<LearningTheme, string> = {
  comedy_absurd: "Comedy & Absurd",
  fantasy_adventure: "Fantasy & Adventure",
  pop_culture: "Pop Culture",
  music_rhythm: "Music & Rhythm",
  mystery_detective: "Mystery & Detective",
  sports: "Sports",
  minimalist: "Minimalist",
  visual_artistic: "Visual & Artistic",
};

export function StateBadge({ state }: { state: LearningState }) {
  const meta = STATE_META[state] ?? STATE_META.not_explored;
  const Icon = meta.icon;
  return (
    <span
      className={`inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-xs font-medium border ${meta.badgeClass}`}
    >
      <Icon className="h-3 w-3 shrink-0" aria-hidden="true" />
      <span>{meta.label}</span>
    </span>
  );
}
