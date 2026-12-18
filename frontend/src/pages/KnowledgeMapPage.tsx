import { useMemo, useState } from "react";
import {
  Background,
  Controls,
  MarkerType,
  MiniMap,
  ReactFlow,
  type Edge,
  type Node,
} from "@xyflow/react";
import "@xyflow/react/dist/style.css";
import { AlertCircle, ArrowRight, RotateCcw, Sparkles } from "lucide-react";
import { AnimatePresence, motion } from "framer-motion";
import type { ConceptOut, KnowledgeMapOut } from "../api/types";
import { ClayPuzzleIllustration } from "../components/ClayIllustrations";
import { TactileButton } from "../components/MotionPrimitives";
import { QuirkMascot } from "../components/QuirkMascot";
import { STATE_META, StateBadge } from "../components/StateBadge";

interface KnowledgeMapPageProps {
  knowledgeMap: KnowledgeMapOut | null;
  onStudyConcept: (concept: ConceptOut) => void;
  onRecallConcept: (concept: ConceptOut) => void;
}

export function KnowledgeMapPage({
  knowledgeMap,
  onStudyConcept,
  onRecallConcept,
}: KnowledgeMapPageProps) {
  const [selectedNodeId, setSelectedNodeId] = useState<string | null>(null);

  const { flowNodes, flowEdges } = useMemo(() => {
    if (!knowledgeMap) return { flowNodes: [] as Node[], flowEdges: [] as Edge[] };

    const depth = new Map<string, number>();
    const prereqParents = new Map<string, string[]>();
    for (const c of knowledgeMap.nodes) {
      depth.set(c.id, 0);
      prereqParents.set(c.id, []);
    }
    for (const e of knowledgeMap.edges) {
      if (e.edge_type === "prerequisite") {
        prereqParents.get(e.target_concept_id)?.push(e.source_concept_id);
      }
    }
    for (let pass = 0; pass < knowledgeMap.nodes.length; pass++) {
      for (const c of knowledgeMap.nodes) {
        const parents = prereqParents.get(c.id) ?? [];
        const maxParent = parents.reduce((acc, pid) => Math.max(acc, (depth.get(pid) ?? 0) + 1), 0);
        depth.set(c.id, Math.max(depth.get(c.id) ?? 0, maxParent));
      }
    }

    const rowCounts = new Map<number, number>();
    const nodes: Node[] = knowledgeMap.nodes.map((c) => {
      const layer = depth.get(c.id) ?? 0;
      const col = rowCounts.get(layer) ?? 0;
      rowCounts.set(layer, col + 1);
      const meta = STATE_META[c.state] ?? STATE_META.not_explored;
      const Icon = meta.icon;
      const isSelected = c.id === selectedNodeId;
      return {
        id: c.id,
        position: { x: col * 245 + 40, y: layer * 165 + 40 },
        data: {
          label: (
            <div className="text-left space-y-1.5">
              <div className="font-bold text-xs text-[#17182B]">{c.name}</div>
              <div className="flex items-center justify-between gap-1 text-[10px] text-[#777586]">
                <span className="inline-flex items-center gap-1 font-semibold">
                  <Icon className="h-3 w-3" style={{ color: meta.nodeBorder }} />
                  {meta.label}
                </span>
                <span className="font-bold text-[#25243A]">
                  {Math.round(c.understanding_score * 100)}%
                </span>
              </div>
            </div>
          ),
        },
        style: {
          background: meta.nodeBg,
          border: `${isSelected ? 3 : 2}px solid ${meta.nodeBorder}`,
          borderRadius: 16,
          padding: "11px 14px",
          width: 208,
          color: meta.nodeText,
          boxShadow: isSelected
            ? "0 8px 20px rgba(155, 140, 255, 0.25)"
            : "0 3px 10px rgba(23, 24, 43, 0.06)",
        },
      };
    });

    const activeConfusionKey = new Set(
      knowledgeMap.confusion_pairs
        .filter((p) => p.status === "active")
        .flatMap((p) => [
          `${p.concept_a_id}::${p.concept_b_id}`,
          `${p.concept_b_id}::${p.concept_a_id}`,
        ])
    );

    const edges: Edge[] = knowledgeMap.edges.map((e) => {
      const isConfusion = e.edge_type === "often_confused_with";
      const isActiveConfusion =
        isConfusion && activeConfusionKey.has(`${e.source_concept_id}::${e.target_concept_id}`);
      const stroke = isActiveConfusion
        ? "#E57363"
        : isConfusion
          ? "#E59436"
          : e.edge_type === "prerequisite"
            ? "#9B8CFF"
            : "#A3A1B0";

      return {
        id: e.id,
        source: e.source_concept_id,
        target: e.target_concept_id,
        label:
          e.edge_type === "prerequisite"
            ? "prereq"
            : isActiveConfusion
              ? "active confusion"
              : e.edge_type.replace(/_/g, " "),
        animated: isActiveConfusion,
        style: {
          stroke,
          strokeWidth: isActiveConfusion ? 2.5 : 1.75,
          strokeDasharray: e.edge_type === "prerequisite" ? undefined : "5 4",
        },
        labelStyle: { fill: "#25243A", fontSize: 10, fontWeight: 700 },
        labelBgStyle: { fill: "#FFFFFF", fillOpacity: 0.92 },
        markerEnd:
          e.edge_type === "prerequisite"
            ? { type: MarkerType.ArrowClosed, color: stroke }
            : undefined,
      };
    });

    return { flowNodes: nodes, flowEdges: edges };
  }, [knowledgeMap, selectedNodeId]);

  if (!knowledgeMap || knowledgeMap.nodes.length === 0) {
    return (
      <div className="rounded-3xl clay-card p-8 flex items-center gap-5 max-w-2xl">
        <QuirkMascot expression="curious" size={76} />
        <div>
          <h3 className="text-lg font-extrabold text-[#17182B]">Knowledge Map is empty</h3>
          <p className="text-sm text-[#777586] mt-0.5">
            Ingest study material or load the OSI Reference Model demo in <strong>Subjects</strong> to
            visualize prerequisites and mastery states.
          </p>
        </div>
      </div>
    );
  }

  const selectedConcept =
    knowledgeMap.nodes.find((n) => n.id === selectedNodeId) ?? knowledgeMap.nodes[0];

  const byId = new Map(knowledgeMap.nodes.map((n) => [n.id, n]));
  const prerequisites = knowledgeMap.edges
    .filter((e) => e.edge_type === "prerequisite" && e.target_concept_id === selectedConcept.id)
    .map((e) => byId.get(e.source_concept_id))
    .filter((c): c is ConceptOut => Boolean(c));

  const related = knowledgeMap.edges
    .filter(
      (e) =>
        e.edge_type !== "prerequisite" &&
        (e.source_concept_id === selectedConcept.id || e.target_concept_id === selectedConcept.id)
    )
    .map((e) =>
      byId.get(
        e.source_concept_id === selectedConcept.id ? e.target_concept_id : e.source_concept_id
      )
    )
    .filter((c): c is ConceptOut => Boolean(c));

  return (
    <div className="space-y-6">
      {/* Legend Bar (Color + Icon + Text for Accessibility) */}
      <div className="rounded-2xl clay-card px-5 py-3 flex flex-wrap items-center justify-between gap-3">
        <div className="flex flex-wrap items-center gap-2.5">
          <span className="text-xs font-extrabold text-[#777586] mr-1">States:</span>
          {(["not_explored", "learning", "needs_revision", "struggling", "retained"] as const).map(
            (st) => (
              <StateBadge key={st} state={st} />
            )
          )}
        </div>
        <span className="text-xs text-[#777586]">Click any node to inspect details</span>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Interactive React Flow Graph */}
        <div className="lg:col-span-2 rounded-3xl clay-card bg-[#FAF9F6] overflow-hidden h-[420px] sm:h-[480px] lg:h-[520px]">
          <ReactFlow
            nodes={flowNodes}
            edges={flowEdges}
            fitView
            fitViewOptions={{ padding: 0.28 }}
            onNodeClick={(_, node) => setSelectedNodeId(node.id)}
          >
            <Background color="#DFDDD4" gap={22} />
            <Controls position="top-left" />
            <MiniMap
              position="bottom-left"
              nodeColor={(n) => (n.style?.borderColor as string) || "#9B8CFF"}
              maskColor="rgba(246,245,242,0.75)"
              style={{ backgroundColor: "#FFFFFF", border: "1px solid #E7E4DC" }}
            />
          </ReactFlow>
        </div>

        {/* Concept Detail & Confusion Pairs */}
        <div className="space-y-4">
          <AnimatePresence mode="wait">
            {selectedConcept && (
              <motion.aside
                key={selectedConcept.id}
                initial={{ opacity: 0, y: 6 }}
                animate={{ opacity: 1, y: 0 }}
                exit={{ opacity: 0, y: -4 }}
                transition={{ duration: 0.16 }}
                className="rounded-3xl clay-card p-5 space-y-4"
              >
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <h3 className="font-extrabold text-lg text-[#17182B]">
                    {selectedConcept.name}
                  </h3>
                  <StateBadge state={selectedConcept.state} />
                </div>
                <p className="text-xs text-[#777586] leading-relaxed">
                  {selectedConcept.summary}
                </p>

                <dl className="grid grid-cols-2 gap-2.5 text-xs pt-2 border-t border-[#ECE9E0]">
                  <div className="rounded-xl bg-[#F6F5F2] p-2.5">
                    <dt className="text-[#777586]">Understanding</dt>
                    <dd className="font-extrabold text-[#17182B] mt-0.5">
                      {Math.round(selectedConcept.understanding_score * 100)}%
                    </dd>
                  </div>
                  <div className="rounded-xl bg-[#F6F5F2] p-2.5">
                    <dt className="text-[#777586]">Retrievability</dt>
                    <dd className="font-extrabold text-[#17182B] mt-0.5">
                      {Math.round(selectedConcept.retrievability * 100)}%
                    </dd>
                  </div>
                  <div className="rounded-xl bg-[#F2FCF8] p-2.5">
                    <dt className="text-[#12684B]">Independent Passes</dt>
                    <dd className="font-extrabold text-[#12684B] mt-0.5">
                      {selectedConcept.independent_pass_count}
                    </dd>
                  </div>
                  <div className="rounded-xl bg-[#F6F5F2] p-2.5">
                    <dt className="text-[#777586]">FSRS Stability</dt>
                    <dd className="font-extrabold text-[#17182B] mt-0.5">
                      {selectedConcept.stability_days.toFixed(1)}d
                    </dd>
                  </div>
                </dl>

                {prerequisites.length > 0 && (
                  <div className="space-y-1.5">
                    <p className="text-[11px] font-bold uppercase tracking-wider text-[#777586]">
                      Prerequisites
                    </p>
                    <div className="flex flex-wrap gap-1.5">
                      {prerequisites.map((p) => (
                        <motion.button
                          key={p.id}
                          type="button"
                          whileTap={{ scale: 0.94 }}
                          onClick={() => setSelectedNodeId(p.id)}
                          className="px-2.5 py-1 rounded-lg bg-[#F7F5FF] border border-[#9B8CFF]/35 text-xs font-semibold text-[#5846D6] cursor-pointer"
                        >
                          {p.name}
                        </motion.button>
                      ))}
                    </div>
                  </div>
                )}

                {related.length > 0 && (
                  <div className="space-y-1.5">
                    <p className="text-[11px] font-bold uppercase tracking-wider text-[#777586]">
                      Related Concepts
                    </p>
                    <div className="flex flex-wrap gap-1.5">
                      {related.map((r) => (
                        <motion.button
                          key={r.id}
                          type="button"
                          whileTap={{ scale: 0.94 }}
                          onClick={() => setSelectedNodeId(r.id)}
                          className="px-2.5 py-1 rounded-lg bg-[#FAF9F6] border border-[#E2DFD7] text-xs font-semibold text-[#25243A] cursor-pointer"
                        >
                          {r.name}
                        </motion.button>
                      ))}
                    </div>
                  </div>
                )}

                <div className="flex flex-col gap-2 pt-2 border-t border-[#ECE9E0]">
                  <p className="text-[11px] font-bold text-[#777586]">Suggested Next Action</p>
                  <TactileButton
                    type="button"
                    onClick={() => onStudyConcept(selectedConcept)}
                    className="inline-flex items-center justify-center gap-1.5 px-4 py-2.5 rounded-xl clay-btn-tangerine text-xs font-bold"
                  >
                    <Sparkles className="h-3.5 w-3.5" />
                    Study in Learning Studio
                    <ArrowRight className="h-3.5 w-3.5" />
                  </TactileButton>
                  <TactileButton
                    type="button"
                    onClick={() => onRecallConcept(selectedConcept)}
                    className="inline-flex items-center justify-center gap-1.5 px-4 py-2 rounded-xl border border-[#DFDDD4] bg-[#F6F5F2] text-[#25243A] text-xs font-semibold hover:bg-[#ECEAE3]"
                  >
                    <RotateCcw className="h-3.5 w-3.5" />
                    Practice in Recall Center
                  </TactileButton>
                </div>
              </motion.aside>
            )}
          </AnimatePresence>

          {/* Confusion Pairs */}
          <div className="rounded-3xl clay-card p-5 space-y-3">
            <div className="flex items-center justify-between">
              <h4 className="text-xs font-extrabold uppercase tracking-wider text-[#8E4F07] flex items-center gap-1.5">
                <AlertCircle className="h-3.5 w-3.5" />
                Tracked Confusion Pairs
              </h4>
              <ClayPuzzleIllustration size={28} />
            </div>
            {knowledgeMap.confusion_pairs.length === 0 ? (
              <p className="text-xs text-[#777586]">No recurring concept mix-ups recorded.</p>
            ) : (
              <div className="space-y-2">
                {knowledgeMap.confusion_pairs.map((pair) => (
                  <div
                    key={pair.id}
                    className="rounded-xl border border-[#ECE9E0] bg-[#FAF9F6] p-3 text-xs space-y-1"
                  >
                    <div className="flex items-center justify-between gap-2">
                      <span className="font-bold text-[#17182B]">
                        {pair.concept_a_name} ↔ {pair.concept_b_name}
                      </span>
                      <span
                        className={`px-2 py-0.5 rounded-full text-[10px] font-bold ${
                          pair.status === "active"
                            ? "bg-[#FFF8EC] text-[#8E4F07] border border-[#FFB45D]/50"
                            : "bg-[#F2FCF8] text-[#12684B] border border-[#70D6B2]/50"
                        }`}
                      >
                        {pair.status}
                      </span>
                    </div>
                    <p className="text-[11px] text-[#777586]">
                      Observed {pair.occurrence_count} time(s)
                    </p>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
