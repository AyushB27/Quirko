import { useState } from "react";
import {
  AlertCircle,
  ArrowRight,
  Columns3,
  KeyRound,
  Lightbulb,
  ShieldCheck,
  Sparkles,
} from "lucide-react";
import { AnimatePresence, motion } from "framer-motion";
import { TactileButton } from "./MotionPrimitives";
import { StateBadge, TECHNIQUE_LABELS } from "./StateBadge";

type PreviewTechnique = "analogy" | "mnemonic" | "comparison_table";

interface LandingStudioPreviewProps {
  onExploreDemo: () => void;
  demoBusy?: boolean;
}

const PREVIEW_TABS: {
  id: PreviewTechnique;
  icon: typeof Lightbulb;
  badge?: string;
}[] = [
  { id: "analogy", icon: Lightbulb, badge: "Recommended" },
  { id: "mnemonic", icon: KeyRound },
  { id: "comparison_table", icon: Columns3 },
];

export function LandingStudioPreview({
  onExploreDemo,
  demoBusy = false,
}: LandingStudioPreviewProps) {
  const [activeTech, setActiveTech] = useState<PreviewTechnique>("analogy");

  return (
    <div className="rounded-[2rem] clay-card overflow-hidden border border-[#E5E0D5] bg-white">
      {/* Studio Top Chrome */}
      <div className="bg-[#17182B] px-5 py-3.5 flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2.5">
          <span className="h-2.5 w-2.5 rounded-full bg-[#FFB45D]" aria-hidden="true" />
          <span className="text-xs font-bold text-[#FFF2D9]">
            Learning Studio · Computer Networks (OSI Model)
          </span>
        </div>
        <span className="inline-flex items-center gap-1 rounded-full bg-[#70D6B2]/20 px-2.5 py-0.5 text-[11px] font-bold text-[#70D6B2]">
          <ShieldCheck className="h-3 w-3" aria-hidden="true" />
          Source Grounded
        </span>
      </div>

      {/* Active Concept Header + Technique Switcher */}
      <div className="p-5 sm:p-7 space-y-5">
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div className="space-y-1">
            <div className="flex flex-wrap items-center gap-2">
              <span className="text-[11px] font-bold uppercase tracking-wider text-[#5846D6]">
                Layer 3 · Comparative
              </span>
              <StateBadge state="learning" />
            </div>
            <h2 className="font-display text-xl font-extrabold text-[#17182B]">
              Network Layer
            </h2>
            <p className="text-[13px] leading-relaxed text-[#4E4C5E]">
              Logical host-to-host IP addressing, packet forwarding, and routing across networks.
            </p>
          </div>
          <div className="rounded-xl bg-[#F6F5F2] border border-[#E8E4DA] px-3.5 py-2 text-right">
            <p className="text-[10px] font-bold uppercase tracking-wider text-[#5D5B6C]">
              OSI Stack
            </p>
            <p className="font-display text-sm font-extrabold text-[#17182B]">7 Layers</p>
          </div>
        </div>

        {/* Interactive Technique Tabs */}
        <div
          role="tablist"
          aria-label="Preview learning techniques"
          className="grid grid-cols-1 sm:grid-cols-3 gap-2.5"
        >
          {PREVIEW_TABS.map(({ id, icon: Icon, badge }) => {
            const selected = activeTech === id;
            return (
              <button
                key={id}
                type="button"
                role="tab"
                aria-selected={selected}
                onClick={() => setActiveTech(id)}
                className={`min-w-0 rounded-xl p-3 text-left border transition cursor-pointer ${
                  selected
                    ? "bg-[#FFF8EC] border-[#FFB45D] shadow-xs"
                    : "bg-[#FAF9F6] border-[#ECE9E0] hover:border-[#D3CFC4]"
                }`}
              >
                <div className="flex items-center justify-between gap-1">
                  <Icon
                    className={`h-3.5 w-3.5 shrink-0 ${selected ? "text-[#8E4F07]" : "text-[#5846D6]"}`}
                    aria-hidden="true"
                  />
                  {badge && (
                    <span className="hidden sm:inline-block rounded bg-[#70D6B2]/25 px-1.5 py-0.5 text-[10px] font-bold text-[#12684B]">
                      {badge}
                    </span>
                  )}
                </div>
                <p className="mt-1.5 text-[11px] sm:text-xs font-extrabold leading-tight text-[#17182B]">
                  {TECHNIQUE_LABELS[id].name}
                </p>
              </button>
            );
          })}
        </div>

        {/* Dynamic Studio Lesson Surface */}
        <AnimatePresence mode="wait">
          <motion.div
            key={activeTech}
            initial={{ opacity: 0, y: 6 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -4 }}
            transition={{ duration: 0.16, ease: "easeOut" }}
            className="space-y-3.5"
          >
            {activeTech === "analogy" && (
              <>
                <div className="rounded-2xl border border-[#ECE8DD] bg-[#FAF9F6] p-4 sm:p-5 space-y-2.5">
                  <span className="inline-block rounded-full bg-[#9B8CFF]/15 px-2.5 py-0.5 text-[11px] font-bold text-[#5846D6]">
                    Analogy · Everyday Frame
                  </span>
                  <p className="text-sm text-[#25243A] leading-relaxed">
                    Think of the Network Layer as a <strong>national postal highway system</strong>:
                    regional sorting hubs read the destination city&apos;s ZIP code (IP address)
                    and pick the best road across interconnected cities.
                  </p>
                </div>
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5 text-xs">
                  <div className="rounded-xl border border-[#ECE9E0] bg-[#FAF9F6] px-3.5 py-2.5 flex items-center justify-between gap-2">
                    <span className="text-[#5D5B6C]">City ZIP code</span>
                    <span className="font-bold text-[#12684B]">→ Logical IP Address</span>
                  </div>
                  <div className="rounded-xl border border-[#ECE9E0] bg-[#FAF9F6] px-3.5 py-2.5 flex items-center justify-between gap-2">
                    <span className="text-[#5D5B6C]">Highway junction hub</span>
                    <span className="font-bold text-[#12684B]">→ Layer 3 Router</span>
                  </div>
                </div>
              </>
            )}

            {activeTech === "mnemonic" && (
              <>
                <div className="rounded-2xl border border-[#ECE8DD] bg-[#FAF9F6] p-4 sm:p-5 space-y-2.5">
                  <span className="inline-block rounded-full bg-[#FFB45D]/20 px-2.5 py-0.5 text-[11px] font-bold text-[#8E4F07]">
                    Mnemonic · 7-Layer OSI Order
                  </span>
                  <p className="text-sm text-[#25243A] leading-relaxed">
                    <strong>All People Seem To Need Data Processing</strong> —{" "}
                    <strong>A</strong>pplication (L7), <strong>P</strong>resentation (L6),{" "}
                    <strong>S</strong>ession (L5), <strong>T</strong>ransport (L4),{" "}
                    <strong>N</strong>etwork (L3), <strong>D</strong>ata Link (L2),{" "}
                    <strong>P</strong>hysical (L1).
                  </p>
                </div>
                <div className="rounded-xl border border-[#ECE9E0] bg-[#FAF9F6] px-3.5 py-2.5 text-xs flex items-center justify-between gap-2">
                  <span className="text-[#5D5B6C]">&ldquo;Need&rdquo; (Layer 3)</span>
                  <span className="font-bold text-[#12684B]">
                    → Network Layer (IP &amp; Routing)
                  </span>
                </div>
              </>
            )}

            {activeTech === "comparison_table" && (
              <div className="overflow-hidden rounded-2xl border border-[#E2DFD7]">
                <table className="w-full text-left text-xs">
                  <thead className="bg-[#17182B] text-[#FFF2D9]">
                    <tr>
                      <th className="px-3.5 py-2.5 font-semibold">Dimension</th>
                      <th className="px-3.5 py-2.5 font-semibold">Network (L3)</th>
                      <th className="px-3.5 py-2.5 font-semibold">Transport (L4)</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[#ECE9E0] bg-white">
                    <tr>
                      <td className="px-3.5 py-2.5 font-bold text-[#17182B]">Addressing</td>
                      <td className="px-3.5 py-2.5 text-[#25243A]">IP addresses (host-to-host)</td>
                      <td className="px-3.5 py-2.5 text-[#25243A]">Port numbers (process-to-process)</td>
                    </tr>
                    <tr className="bg-[#FAF9F6]">
                      <td className="px-3.5 py-2.5 font-bold text-[#17182B]">Protocols</td>
                      <td className="px-3.5 py-2.5 text-[#25243A]">IP, ICMP, OSPF, BGP</td>
                      <td className="px-3.5 py-2.5 text-[#25243A]">TCP, UDP</td>
                    </tr>
                  </tbody>
                </table>
              </div>
            )}

            <div className="rounded-xl border border-[#FFB45D]/55 bg-[#FFF8EC] px-4 py-3 flex items-start gap-2.5 text-xs leading-relaxed text-[#25243A]">
              <AlertCircle className="h-3.5 w-3.5 text-[#8E4F07] shrink-0 mt-0.5" aria-hidden="true" />
              <span>
                <strong className="text-[#8E4F07]">Where this breaks down: </strong>
                The Network Layer routes packets between hosts best-effort—tracking app ports and
                reliable retransmission belongs to the Transport Layer above it.
              </span>
            </div>
          </motion.div>
        </AnimatePresence>

        {/* Preview Action Footer */}
        <div className="pt-2 border-t border-[#ECE9E0] flex flex-wrap items-center justify-between gap-2">
          <span className="text-[11px] font-semibold text-[#5D5B6C]">
            Interactive preview · Switch formats above
          </span>
          <TactileButton
            type="button"
            disabled={demoBusy}
            onClick={onExploreDemo}
            className="inline-flex items-center gap-1.5 rounded-xl bg-[#F2FCF8] border border-[#70D6B2]/70 px-3 py-1.5 text-xs font-extrabold text-[#12684B] hover:bg-[#E4F9F0] disabled:opacity-60"
          >
            <Sparkles className="h-3.5 w-3.5" aria-hidden="true" />
            <span>Open OSI demo</span>
            <ArrowRight className="h-3.5 w-3.5" aria-hidden="true" />
          </TactileButton>
        </div>
      </div>
    </div>
  );
}
