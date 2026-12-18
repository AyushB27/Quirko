import { useState } from "react";
import {
  BookOpen,
  CheckCircle2,
  ChevronDown,
  FileText,
  FlaskConical,
  FolderPlus,
  Pencil,
  Plus,
  Save,
  Sparkles,
  Trash2,
  X,
  Upload,
} from "lucide-react";
import { motion } from "framer-motion";
import { api } from "../api/client";
import type { ConceptOut, ConceptType, OutlineResponse, SpaceResponse } from "../api/types";
import { InteractiveCard, TactileButton } from "../components/MotionPrimitives";
import { QuirkMascot } from "../components/QuirkMascot";
import { StateBadge } from "../components/StateBadge";

interface MyLearningPageProps {
  spaces: SpaceResponse[];
  activeSpace: SpaceResponse | null;
  outline: OutlineResponse | null;
  onSelectSpace: (spaceId: string) => Promise<void>;
  onSpaceCreated: (space: SpaceResponse) => Promise<void>;
  onOutlineUpdated: (outline: OutlineResponse) => void;
  onLaunchOsiDemo: () => Promise<void>;
  onStudyConcept: (concept: ConceptOut) => void;
}

export function MyLearningPage({
  spaces,
  activeSpace,
  outline,
  onSelectSpace,
  onSpaceCreated,
  onOutlineUpdated,
  onLaunchOsiDemo,
  onStudyConcept,
}: MyLearningPageProps) {
  const [spaceTitle, setSpaceTitle] = useState("");
  const [spaceSubject, setSpaceSubject] = useState("");
  const [ingestMode, setIngestMode] = useState<"file" | "text">("file");
  const [matTitle, setMatTitle] = useState("");
  const [matText, setMatText] = useState("");
  const [matFile, setMatFile] = useState<File | null>(null);
  const [isDragging, setIsDragging] = useState(false);

  const [newConceptName, setNewConceptName] = useState("");
  const [newConceptSummary, setNewConceptSummary] = useState("");
  const [newConceptType, setNewConceptType] = useState<ConceptType>("abstract_mechanism");
  const [editingConceptId, setEditingConceptId] = useState<string | null>(null);
  const [editName, setEditName] = useState("");
  const [editSummary, setEditSummary] = useState("");

  const [busy, setBusy] = useState(false);
  const [processingLabel, setProcessingLabel] = useState<string | null>(null);
  const [statusMsg, setStatusMsg] = useState<string | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [collapsedChapters, setCollapsedChapters] = useState<Record<string, boolean>>({});

  async function handleCreateSpace(e: React.FormEvent) {
    e.preventDefault();
    if (!spaceTitle.trim() || !spaceSubject.trim()) return;
    setBusy(true);
    setErrorMsg(null);
    setStatusMsg(null);
    try {
      const created = await api.createSpace({
        title: spaceTitle.trim(),
        subject: spaceSubject.trim(),
      });
      setSpaceTitle("");
      setSpaceSubject("");
      await onSpaceCreated(created);
      setStatusMsg(`Created "${created.title}". Upload a PDF, notes file, or paste your syllabus below.`);
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Failed to create subject.");
    } finally {
      setBusy(false);
    }
  }

  async function handleIngest(e: React.FormEvent) {
    e.preventDefault();
    if (!activeSpace) return;
    setBusy(true);
    setErrorMsg(null);
    setStatusMsg(null);
    setProcessingLabel(
      ingestMode === "file"
        ? "Extracting text, chunking chapters, and mapping prerequisites..."
        : "Analyzing study notes and building your concept hierarchy..."
    );
    try {
      let updated: OutlineResponse;
      if (ingestMode === "text") {
        updated = await api.ingestTextMaterial(activeSpace.id, {
          title: matTitle.trim() || "Study Notes",
          source_type: "manual_text",
          text: matText.trim(),
        });
        setMatTitle("");
        setMatText("");
      } else {
        if (!matFile) throw new Error("Choose or drop a .pdf, .txt, or .md file first.");
        updated = await api.uploadMaterialFile(
          activeSpace.id,
          matTitle.trim() || matFile.name,
          matFile
        );
        setMatTitle("");
        setMatFile(null);
      }
      onOutlineUpdated(updated);
      setStatusMsg(
        `Processed material: ${updated.concepts.length} concept(s) across ${updated.chapters.length} chapter(s).`
      );
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Material ingestion failed.");
    } finally {
      setBusy(false);
      setProcessingLabel(null);
    }
  }

  async function handleAddConcept(e: React.FormEvent) {
    e.preventDefault();
    if (!activeSpace || !outline || !newConceptName.trim() || !newConceptSummary.trim()) return;
    setBusy(true);
    setErrorMsg(null);
    try {
      const chapterMap = new Map(outline.chapters.map((c) => [c.id, c.title]));
      const nameById = new Map(outline.concepts.map((c) => [c.id, c.name]));
      const conceptsPayload = [
        ...outline.concepts.map((c) => ({
          id: c.id,
          chapter_title: (c.chapter_id && chapterMap.get(c.chapter_id)) || "Core Concepts",
          name: c.name,
          summary: c.summary,
          concept_type: c.concept_type,
          is_approved: c.is_approved,
        })),
        {
          chapter_title: outline.chapters[0]?.title || "Core Concepts",
          name: newConceptName.trim(),
          summary: newConceptSummary.trim(),
          concept_type: newConceptType,
          is_approved: true,
        },
      ];
      const edgesPayload = outline.edges
        .map((edge) => ({
          source_name: nameById.get(edge.source_concept_id) ?? "",
          target_name: nameById.get(edge.target_concept_id) ?? "",
          edge_type: edge.edge_type,
          weight: edge.weight,
        }))
        .filter((edge) => edge.source_name && edge.target_name);

      const updated = await api.updateOutline(activeSpace.id, {
        concepts: conceptsPayload,
        edges: edgesPayload,
      });
      onOutlineUpdated(updated);
      setNewConceptName("");
      setNewConceptSummary("");
      setStatusMsg("Outline updated and validated as an acyclic prerequisite graph.");
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Failed to update outline.");
    } finally {
      setBusy(false);
    }
  }

  async function handleToggleApprove(target: ConceptOut) {
    if (!activeSpace || !outline) return;
    const chapterMap = new Map(outline.chapters.map((c) => [c.id, c.title]));
    const nameById = new Map(outline.concepts.map((c) => [c.id, c.name]));
    const updated = await api.updateOutline(activeSpace.id, {
      concepts: outline.concepts.map((c) => ({
        id: c.id,
        chapter_title: (c.chapter_id && chapterMap.get(c.chapter_id)) || "Core Concepts",
        name: c.name,
        summary: c.summary,
        concept_type: c.concept_type,
        is_approved: c.id === target.id ? !c.is_approved : c.is_approved,
      })),
      edges: outline.edges
        .map((edge) => ({
          source_name: nameById.get(edge.source_concept_id) ?? "",
          target_name: nameById.get(edge.target_concept_id) ?? "",
          edge_type: edge.edge_type,
          weight: edge.weight,
        }))
        .filter((edge) => edge.source_name && edge.target_name),
    });
    onOutlineUpdated(updated);
  }

  async function persistConceptChanges(concepts: ConceptOut[]) {
    if (!activeSpace || !outline) return;
    const chapterMap = new Map(outline.chapters.map((chapter) => [chapter.id, chapter.title]));
    const nameById = new Map(concepts.map((concept) => [concept.id, concept.name]));
    const updated = await api.updateOutline(activeSpace.id, {
      concepts: concepts.map((concept) => ({
        id: concept.id,
        chapter_title: (concept.chapter_id && chapterMap.get(concept.chapter_id)) || "Core Concepts",
        name: concept.name,
        summary: concept.summary,
        concept_type: concept.concept_type,
        is_approved: concept.is_approved,
      })),
      edges: outline.edges.map((edge) => ({
        source_name: nameById.get(edge.source_concept_id) ?? "",
        target_name: nameById.get(edge.target_concept_id) ?? "",
        edge_type: edge.edge_type,
        weight: edge.weight,
      })).filter((edge) => edge.source_name && edge.target_name),
    });
    onOutlineUpdated(updated);
  }

  async function handleSaveConceptEdit() {
    if (!outline || !editingConceptId || !editName.trim() || !editSummary.trim()) return;
    setBusy(true);
    setErrorMsg(null);
    try {
      await persistConceptChanges(outline.concepts.map((concept) => concept.id === editingConceptId
        ? { ...concept, name: editName.trim(), summary: editSummary.trim() }
        : concept));
      setEditingConceptId(null);
      setStatusMsg("Concept updated. Its learning and recall history is preserved.");
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Failed to update concept.");
    } finally {
      setBusy(false);
    }
  }

  async function handleRemoveConcept(target: ConceptOut) {
    if (!outline || !window.confirm(`Remove “${target.name}”? Its learning history and links will also be removed.`)) return;
    setBusy(true);
    setErrorMsg(null);
    try {
      await persistConceptChanges(outline.concepts.filter((concept) => concept.id !== target.id));
      setStatusMsg(`Removed “${target.name}” from this learning outline.`);
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Failed to remove concept.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="space-y-6">
      {(statusMsg || errorMsg) && (
        <motion.div
          initial={{ opacity: 0, y: -6 }}
          animate={{ opacity: 1, y: 0 }}
          role="status"
          className={`rounded-2xl px-4 py-3 text-sm border flex items-center gap-2 ${
            errorMsg
              ? "bg-[#FDECE8] border-[#F4B4A7] text-[#B33A2B]"
              : "bg-[#F2FCF8] border-[#70D6B2]/55 text-[#12684B]"
          }`}
        >
          <CheckCircle2 className="h-4 w-4 shrink-0" />
          <span>{errorMsg || statusMsg}</span>
        </motion.div>
      )}

      {/* Subject Cards & Create Space */}
      <section className="rounded-3xl clay-card p-6 space-y-5">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h3 className="text-lg font-extrabold text-[#17182B] flex items-center gap-2">
              <BookOpen className="h-5 w-5 text-[#9B8CFF]" />
              Your Subjects
            </h3>
            <p className="text-xs text-[#777586] mt-0.5">
              Select a subject to manage materials or create a new learning space
            </p>
          </div>
          <TactileButton
            type="button"
            disabled={busy}
            onClick={onLaunchOsiDemo}
            className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-[#FFF2D9] border border-[#FFB45D]/60 text-xs font-bold text-[#8E4F07] hover:bg-[#ffe8bf]"
          >
            <FlaskConical className="h-3.5 w-3.5" />
            Load OSI Reference Model Demo
          </TactileButton>
        </div>

        {spaces.length > 0 && (
          <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
            {spaces.map((space) => {
              const isSelected = activeSpace?.id === space.id;
              const pct =
                space.concept_count > 0
                  ? Math.round((space.retained_count / space.concept_count) * 100)
                  : 0;
              return (
                <motion.button
                  key={space.id}
                  type="button"
                  whileHover={{ y: -3 }}
                  whileTap={{ scale: 0.985 }}
                  onClick={() => void onSelectSpace(space.id)}
                  className={`text-left rounded-2xl border p-4 transition space-y-3 cursor-pointer ${
                    isSelected
                      ? "border-[#9B8CFF] bg-[#F7F5FF] shadow-xs"
                      : "border-[#ECE9E0] bg-[#FAF9F6] hover:border-[#D3CFC4]"
                  }`}
                >
                  <div className="flex items-start justify-between gap-2">
                    <div>
                      <p className="font-bold text-sm text-[#17182B]">{space.title}</p>
                      <p className="text-xs text-[#777586]">{space.subject}</p>
                    </div>
                    <span className="text-xs font-bold text-[#12684B] bg-[#70D6B2]/25 px-2.5 py-0.5 rounded-full">
                      {pct}%
                    </span>
                  </div>
                  <div className="h-2 rounded-full bg-[#E8E5DC] overflow-hidden">
                    <motion.div
                      initial={{ width: 0 }}
                      animate={{ width: `${pct}%` }}
                      transition={{ duration: 0.4 }}
                      className="h-full rounded-full bg-[#70D6B2]"
                    />
                  </div>
                  <div className="flex items-center justify-between text-[11px] text-[#777586]">
                    <span>{space.concept_count} concepts</span>
                    <span>{space.retained_count} retained</span>
                  </div>
                </motion.button>
              );
            })}
          </div>
        )}

        <form
          onSubmit={handleCreateSpace}
          className="pt-4 border-t border-[#ECE9E0] grid grid-cols-1 lg:grid-cols-3 gap-3"
        >
          <input
            type="text"
            placeholder="New space title (e.g. Computer Networks)"
            value={spaceTitle}
            onChange={(e) => setSpaceTitle(e.target.value)}
            className="rounded-xl bg-[#F6F5F2] border border-[#DFDDD4] px-3.5 py-2.5 text-sm text-[#25243A] placeholder:text-[#777586]/70 focus:bg-white focus:border-[#9B8CFF] focus:outline-none"
          />
          <input
            type="text"
            placeholder="Subject (e.g. Engineering)"
            value={spaceSubject}
            onChange={(e) => setSpaceSubject(e.target.value)}
            className="rounded-xl bg-[#F6F5F2] border border-[#DFDDD4] px-3.5 py-2.5 text-sm text-[#25243A] placeholder:text-[#777586]/70 focus:bg-white focus:border-[#9B8CFF] focus:outline-none"
          />
          <TactileButton
            type="submit"
            disabled={busy || !spaceTitle.trim() || !spaceSubject.trim()}
            className="inline-flex items-center justify-center gap-2 rounded-xl bg-[#17182B] text-white font-bold text-sm px-4 py-2.5 hover:bg-[#252643] disabled:opacity-45"
          >
            <FolderPlus className="h-4 w-4 text-[#FFB45D]" />
            Create Learning Space
          </TactileButton>
        </form>
      </section>

      {/* Material Ingestion with Interactive Drag & Drop + Quirk */}
      {activeSpace && (
        <section className="rounded-3xl clay-card p-6 space-y-5">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <h3 className="text-lg font-extrabold text-[#17182B]">
                Add Study Material to &ldquo;{activeSpace.title}&rdquo;
              </h3>
              <p className="text-xs text-[#777586] mt-0.5">
                Supports PDF, Markdown, plain text, or pasted syllabus outlines
              </p>
            </div>
            <div className="flex rounded-xl bg-[#F6F5F2] p-1 border border-[#E2DFD7]">
              <button
                type="button"
                onClick={() => setIngestMode("file")}
                className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold transition cursor-pointer ${
                  ingestMode === "file"
                    ? "bg-white text-[#17182B] shadow-xs"
                    : "text-[#777586] hover:text-[#25243A]"
                }`}
              >
                <Upload className="h-3.5 w-3.5" />
                Upload File
              </button>
              <button
                type="button"
                onClick={() => setIngestMode("text")}
                className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold transition cursor-pointer ${
                  ingestMode === "text"
                    ? "bg-white text-[#17182B] shadow-xs"
                    : "text-[#777586] hover:text-[#25243A]"
                }`}
              >
                <FileText className="h-3.5 w-3.5" />
                Paste Notes / Syllabus
              </button>
            </div>
          </div>

          <form onSubmit={handleIngest} className="space-y-4">
            <input
              type="text"
              placeholder="Chapter or material title (e.g. Chapter 4: TCP Congestion Control)"
              value={matTitle}
              onChange={(e) => setMatTitle(e.target.value)}
              className="w-full rounded-xl bg-[#F6F5F2] border border-[#DFDDD4] px-3.5 py-2.5 text-sm text-[#25243A] placeholder:text-[#777586]/70 focus:bg-white focus:border-[#9B8CFF] focus:outline-none"
            />

            {ingestMode === "file" ? (
              <motion.label
                animate={{ scale: isDragging ? 1.015 : 1 }}
                transition={{ type: "spring", stiffness: 320, damping: 22 }}
                onDragOver={(e) => {
                  e.preventDefault();
                  setIsDragging(true);
                }}
                onDragLeave={() => setIsDragging(false)}
                onDrop={(e) => {
                  e.preventDefault();
                  setIsDragging(false);
                  const dropped = e.dataTransfer.files?.[0];
                  if (dropped) setMatFile(dropped);
                }}
                className={`flex flex-col sm:flex-row items-center justify-center gap-5 rounded-2xl border-2 border-dashed p-7 cursor-pointer transition ${
                  isDragging
                    ? "border-[#9B8CFF] bg-[#F7F5FF] shadow-md"
                    : "border-[#D7D3C9] bg-[#FAF9F6] hover:border-[#9B8CFF]"
                }`}
              >
                <input
                  type="file"
                  accept=".txt,.md,.pdf"
                  className="hidden"
                  onChange={(e) => setMatFile(e.target.files?.[0] ?? null)}
                />
                <QuirkMascot
                  expression={busy ? "thinking" : matFile ? "excited" : "encouraging"}
                  prop={busy ? "sparks" : "document"}
                  size={80}
                />
                <div className="text-center sm:text-left space-y-1">
                  <p className="text-sm font-bold text-[#17182B]">
                    {processingLabel
                      ? processingLabel
                      : matFile
                        ? `Selected: ${matFile.name}`
                        : "Drag & drop your study file here, or click to browse"}
                  </p>
                  <p className="text-xs text-[#777586]">
                    Supported: <span className="font-semibold">.pdf</span>,{" "}
                    <span className="font-semibold">.md</span>,{" "}
                    <span className="font-semibold">.txt</span> · Handwritten note OCR coming soon
                  </p>
                </div>
              </motion.label>
            ) : (
              <textarea
                rows={5}
                placeholder="Paste chapter headings, definitions, or syllabus topics (min 20 characters)..."
                value={matText}
                onChange={(e) => setMatText(e.target.value)}
                className="w-full rounded-xl bg-[#F6F5F2] border border-[#DFDDD4] px-3.5 py-2.5 text-sm text-[#25243A] placeholder:text-[#777586]/70 focus:bg-white focus:border-[#9B8CFF] focus:outline-none"
              />
            )}

            {busy && (
              <motion.div
                initial={{ opacity: 0 }}
                animate={{ opacity: 1 }}
                className="h-2 rounded-full bg-[#ECE9E0] overflow-hidden"
              >
                <motion.div
                  className="h-full w-1/2 rounded-full bg-gradient-to-r from-[#9B8CFF] via-[#FFB45D] to-[#70D6B2]"
                  animate={{ x: ["-100%", "200%"] }}
                  transition={{ repeat: Infinity, duration: 1.15, ease: "easeInOut" }}
                />
              </motion.div>
            )}

            <TactileButton
              type="submit"
              disabled={busy || (ingestMode === "text" ? matText.trim().length < 20 : !matFile)}
              className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl clay-btn-tangerine text-sm font-bold disabled:opacity-45"
            >
              <Sparkles className="h-4 w-4" />
              {busy ? "Processing Study Material..." : "Extract & Build Learning Outline"}
            </TactileButton>
          </form>
        </section>
      )}

      {/* Structured Topic Hierarchy */}
      {outline && (
        <section className="rounded-3xl clay-card p-6 space-y-5">
          {outline.ingestion && (
            <div className={`rounded-2xl border px-4 py-3 text-xs ${outline.ingestion.warnings.length ? "border-[#FFB45D]/60 bg-[#FFF8EA] text-[#8E4F07]" : "border-[#70D6B2]/55 bg-[#F2FCF8] text-[#12684B]"}`}>
              <div className="flex flex-wrap items-center justify-between gap-2 font-bold">
                <span>Ingestion {outline.ingestion.status.replaceAll("_", " ")}</span>
                <span>{outline.ingestion.processed_pages}/{outline.ingestion.total_pages} pages · {outline.ingestion.chunk_count} source chunks</span>
              </div>
              {outline.ingestion.warnings.length > 0 && (
                <ul className="mt-2 list-disc pl-4 space-y-1 font-medium">
                  {outline.ingestion.warnings.slice(0, 3).map((warning) => <li key={warning}>{warning}</li>)}
                </ul>
              )}
            </div>
          )}
          <div>
            <h3 className="text-lg font-extrabold text-[#17182B]">
              Topic Hierarchy ({outline.concepts.length} concepts · {outline.edges.length} links)
            </h3>
            <p className="text-xs text-[#777586]">
              Review extracted chapters, approve topics, or jump straight into Learning Studio
            </p>
          </div>

          <div className="space-y-4">
            {(outline.chapters.length > 0
              ? outline.chapters
              : [{ id: "default", title: "Core Concepts", order_index: 0 }]
            ).map((chapter) => {
              const chapterConcepts = outline.concepts.filter(
                (c) => (c.chapter_id ?? "default") === chapter.id || outline.chapters.length === 0
              );
              if (chapterConcepts.length === 0) return null;
              const collapsed = Boolean(collapsedChapters[chapter.id]);
              const sectionById = new Map((outline.sections ?? []).map((section) => [section.id, section]));
              return (
                <div key={chapter.id} className="space-y-2.5">
                  <button type="button" onClick={() => setCollapsedChapters((current) => ({ ...current, [chapter.id]: !collapsed }))} className="w-full flex items-center justify-between text-left text-xs font-extrabold uppercase tracking-wider text-[#5846D6] cursor-pointer">
                    <span>{chapter.title}</span>
                    <ChevronDown className={`h-4 w-4 transition-transform ${collapsed ? "-rotate-90" : ""}`} />
                  </button>
                  {!collapsed && <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                    {chapterConcepts.map((concept) => (
                      <InteractiveCard
                        key={concept.id}
                        className={`rounded-2xl border p-4 flex flex-col justify-between gap-3 transition ${
                          concept.is_approved
                            ? "border-[#ECE9E0] bg-[#FAF9F6] hover:bg-white"
                            : "border-dashed border-[#DFDDD4] bg-[#F6F5F2]/50 opacity-75"
                        }`}
                      >
                        <div>
                          <div className="flex flex-wrap items-center justify-between gap-2 mb-1.5">
                            {editingConceptId === concept.id ? (
                              <div className="w-full space-y-2">
                                <input aria-label="Concept name" value={editName} onChange={(event) => setEditName(event.target.value)} className="w-full rounded-lg border border-[#D7D3C9] bg-white px-3 py-2 text-sm font-bold" />
                                <textarea aria-label="Concept summary" rows={2} value={editSummary} onChange={(event) => setEditSummary(event.target.value)} className="w-full rounded-lg border border-[#D7D3C9] bg-white px-3 py-2 text-xs leading-relaxed" />
                              </div>
                            ) : <span className="font-bold text-sm text-[#17182B]">{concept.name}</span>}
                            <StateBadge state={concept.state} />
                          </div>
                          <div className="mb-1 flex flex-wrap items-center gap-2 text-[10px] font-semibold uppercase tracking-wide text-[#8B86A7]">
                            {concept.section_id && sectionById.get(concept.section_id)?.title && <span>{sectionById.get(concept.section_id)?.title}</span>}
                            {concept.page_start && <span>Pages {concept.page_start}{concept.page_end && concept.page_end !== concept.page_start ? `–${concept.page_end}` : ""}</span>}
                          </div>
                          {editingConceptId !== concept.id && <p className="text-xs text-[#777586] leading-relaxed">{concept.summary}</p>}
                        </div>
                        <div className="flex flex-wrap items-center justify-between gap-x-3 gap-y-2 pt-2.5 border-t border-[#ECE9E0] text-xs">
                          <motion.button
                            type="button"
                            whileTap={{ scale: 0.94 }}
                            onClick={() => void handleToggleApprove(concept)}
                            className="text-[#777586] hover:text-[#17182B] font-semibold cursor-pointer"
                          >
                            {concept.is_approved ? "✓ Approved in outline" : "+ Approve concept"}
                          </motion.button>
                          {editingConceptId === concept.id ? (
                            <div className="flex items-center gap-2">
                              <button type="button" disabled={busy || !editName.trim() || !editSummary.trim()} onClick={() => void handleSaveConceptEdit()} className="inline-flex items-center gap-1 font-bold text-[#12684B] disabled:opacity-50"><Save className="h-3.5 w-3.5" />Save</button>
                              <button type="button" onClick={() => setEditingConceptId(null)} className="inline-flex items-center gap-1 font-semibold text-[#777586]"><X className="h-3.5 w-3.5" />Cancel</button>
                            </div>
                          ) : (
                            <div className="inline-flex items-center gap-2">
                              <button type="button" disabled={busy} aria-label={`Edit ${concept.name}`} title="Edit concept" onClick={() => { setEditingConceptId(concept.id); setEditName(concept.name); setEditSummary(concept.summary); }} className="text-[#777586] hover:text-[#5846D6] disabled:opacity-40"><Pencil className="h-3.5 w-3.5" /></button>
                              <button type="button" disabled={busy} aria-label={`Remove ${concept.name}`} title="Remove concept" onClick={() => void handleRemoveConcept(concept)} className="text-[#777586] hover:text-[#B33A2B] disabled:opacity-40"><Trash2 className="h-3.5 w-3.5" /></button>
                            </div>
                          )}
                          <button
                            type="button"
                            onClick={() => onStudyConcept(concept)}
                            className="font-bold text-[#5846D6] hover:underline cursor-pointer"
                          >
                            Open in Studio →
                          </button>
                        </div>
                      </InteractiveCard>
                    ))}
                  </div>}
                </div>
              );
            })}
          </div>

          <form
            onSubmit={handleAddConcept}
            className="pt-4 border-t border-[#ECE9E0] grid grid-cols-1 lg:grid-cols-4 gap-3"
          >
            <input
              type="text"
              placeholder="Add concept name"
              value={newConceptName}
              onChange={(e) => setNewConceptName(e.target.value)}
              className="rounded-xl bg-[#F6F5F2] border border-[#DFDDD4] px-3 py-2 text-sm text-[#25243A]"
            />
            <input
              type="text"
              placeholder="Concise concept definition"
              value={newConceptSummary}
              onChange={(e) => setNewConceptSummary(e.target.value)}
              className="lg:col-span-2 rounded-xl bg-[#F6F5F2] border border-[#DFDDD4] px-3 py-2 text-sm text-[#25243A]"
            />
            <div className="flex gap-2">
              <select
                aria-label="Concept type"
                value={newConceptType}
                onChange={(e) => setNewConceptType(e.target.value as ConceptType)}
                className="flex-1 rounded-xl bg-[#F6F5F2] border border-[#DFDDD4] px-2.5 py-2 text-xs text-[#25243A]"
              >
                <option value="abstract_mechanism">Mechanism</option>
                <option value="comparative">Comparative</option>
                <option value="ordered_list">Ordered List</option>
                <option value="procedure">Procedure</option>
              </select>
              <TactileButton
                type="submit"
                disabled={busy || !newConceptName.trim() || !newConceptSummary.trim()}
                aria-label="Add concept to outline"
                className="inline-flex items-center gap-1 px-3.5 py-2 rounded-xl clay-btn-mint text-xs font-bold disabled:opacity-45"
              >
                <Plus className="h-4 w-4" />
                Add
              </TactileButton>
            </div>
          </form>
        </section>
      )}
    </div>
  );
}
