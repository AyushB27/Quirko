import { AlertCircle, BookOpenCheck, CheckCircle2, ShieldCheck } from "lucide-react";
import { motion } from "framer-motion";
import type { ArtifactResponse, GeneratedPayload, LearningTheme } from "../api/types";
import { TECHNIQUE_LABELS, THEME_LABELS } from "./StateBadge";

interface ArtifactCardProps {
  artifact?: ArtifactResponse | null;
  payloadOverride?: GeneratedPayload | null;
  criticNotes?: string | null;
}

export function ArtifactCard({ artifact, payloadOverride, criticNotes }: ArtifactCardProps) {
  const payload = payloadOverride ?? artifact?.payload;
  if (!payload) return null;

  const techMeta = TECHNIQUE_LABELS[payload.technique];
  const themeLabel =
    THEME_LABELS[payload.theme as LearningTheme] ?? payload.theme.replace(/_/g, " ");
  const tableColumns =
    payload.comparison_rows.length > 0 ? Object.keys(payload.comparison_rows[0]) : [];

  return (
    <motion.article
      initial={{ opacity: 0, y: 12 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.24, ease: "easeOut" }}
      className="rounded-3xl clay-card p-6 space-y-5 min-w-0"
    >
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <span className="text-[11px] uppercase tracking-wider font-bold text-[#5846D6]">
            {techMeta?.name ?? payload.technique} · {themeLabel}
          </span>
          <h4 className="text-xl font-extrabold text-[#17182B] mt-0.5">{payload.title}</h4>
        </div>
        {artifact && (
          <motion.span
            initial={{ scale: 0.9, opacity: 0 }}
            animate={{ scale: 1, opacity: 1 }}
            className={`inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-semibold border ${
              artifact.validation_status === "verified"
                ? "bg-[#F2FCF8] text-[#12684B] border-[#70D6B2]/55"
                : "bg-[#FFF8EC] text-[#8E4F07] border-[#FFB45D]/60"
            }`}
          >
            <ShieldCheck className="h-3.5 w-3.5" />
            {artifact.validation_status === "verified" ? "Grounded & Verified" : "Review Flagged"}
          </motion.span>
        )}
      </div>

      {/* Main Creative Learning Content */}
      <div className="rounded-2xl border border-[#ECE8DD] bg-[#FAF9F6] p-5 space-y-2">
        <span className="inline-block text-[11px] font-bold px-2.5 py-0.5 rounded-full bg-[#9B8CFF]/15 text-[#5846D6]">
          Creative Learning Frame
        </span>
        <p className="text-[15px] text-[#25243A] leading-relaxed whitespace-pre-line">
          {payload.creative_content}
        </p>
      </div>

      {/* Side-by-Side Comparison Table */}
      {payload.comparison_rows.length > 0 && tableColumns.length > 0 && (
        <div className="overflow-x-auto rounded-2xl border border-[#E2DFD7]">
          <table className="w-full table-fixed text-left text-xs">
            <thead className="bg-[#17182B] text-[#FFF2D9]">
              <tr>
                {tableColumns.map((col) => (
                  <th key={col} className="px-3 py-2.5 font-semibold capitalize break-words">
                    {col.replace(/_/g, " ")}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody className="divide-y divide-[#ECE9E0] bg-white">
              {payload.comparison_rows.map((row, idx) => (
                <tr key={idx} className={idx % 2 === 1 ? "bg-[#FAF9F6]" : ""}>
                  {tableColumns.map((col) => (
                    <td
                      key={col}
                      className="px-3 py-2.5 text-[#25243A] align-top break-words leading-relaxed"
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

      {/* Concept Mapping */}
      {payload.concept_mapping.length > 0 && (
        <div className="space-y-2">
          <p className="text-xs font-bold text-[#777586]">How This Maps to Technical Reality</p>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
            {payload.concept_mapping.map((item, idx) => (
              <motion.div
                key={idx}
                whileHover={{ x: 2 }}
                className="rounded-xl border border-[#ECE9E0] bg-[#FAF9F6] px-3.5 py-2.5 text-xs flex items-center justify-between gap-2"
              >
                <span className="text-[#777586]">{item.creative_element}</span>
                <span className="text-[#12684B] font-bold">→ {item.technical_term}</span>
              </motion.div>
            ))}
          </div>
        </div>
      )}

      {/* Analogy Limitations */}
      <div className="rounded-2xl border border-[#FFB45D]/55 bg-[#FFF8EC] p-4 flex items-start gap-2.5">
        <AlertCircle className="h-4 w-4 text-[#8E4F07] shrink-0 mt-0.5" />
        <div className="text-xs text-[#25243A] leading-relaxed">
          <span className="font-bold text-[#8E4F07]">Where This Breaks Down: </span>
          {payload.analogy_limitations}
        </div>
      </div>

      {/* Source Facts */}
      {payload.source_facts.length > 0 && (
        <div className="space-y-2 pt-3 border-t border-[#ECE9E0]">
          <p className="text-xs font-bold text-[#12684B] flex items-center gap-1.5">
            <BookOpenCheck className="h-3.5 w-3.5" />
            Grounded Source Facts
          </p>
          <div className="space-y-2">
            {payload.source_facts.map((fact, idx) => (
              <div
                key={idx}
                className="rounded-xl border border-[#ECE9E0] bg-[#FAF9F6] px-3.5 py-2.5 text-xs space-y-1"
              >
                <div className="flex items-center justify-between gap-2">
                  <span className="text-[10px] font-bold uppercase tracking-wider text-[#12684B]">
                    {fact.origin === "uploaded_source"
                      ? `Source Chunk ${fact.chunk_id}`
                      : "Concept Summary"}
                  </span>
                  <CheckCircle2 className="h-3.5 w-3.5 text-[#3EB98E]" />
                </div>
                <p className="text-[#25243A] leading-relaxed">{fact.statement}</p>
              </div>
            ))}
          </div>
        </div>
      )}

      {criticNotes && <p className="text-[11px] text-[#777586]">Critic check: {criticNotes}</p>}
    </motion.article>
  );
}
