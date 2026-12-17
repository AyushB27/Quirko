import { useCallback, useEffect, useState } from "react";
import {
  BookOpen,
  Brain,
  LayoutDashboard,
  LogOut,
  Menu,
  Network,
  RotateCcw,
  Sparkles,
  User,
  X,
} from "lucide-react";
import { AnimatePresence, MotionConfig, motion } from "framer-motion";
import { api } from "./api/client";
import type {
  ConceptOut,
  DashboardOut,
  DebuggerInterventionOut,
  KnowledgeMapOut,
  OutlineResponse,
  SpaceResponse,
} from "./api/types";
import { QuirkoLogo } from "./components/QuirkoLogo";
import { DashboardPage } from "./pages/DashboardPage";
import { KnowledgeMapPage } from "./pages/KnowledgeMapPage";
import { LearningStudioPage } from "./pages/LearningStudioPage";
import { MyLearningPage } from "./pages/MyLearningPage";
import { RecallCenterPage } from "./pages/RecallCenterPage";
import { LandingPage } from "./pages/LandingPage";
import type { AuthResponse, UserAccount } from "./api/client";

type Destination =
  | "dashboard"
  | "my-learning"
  | "learning-studio"
  | "recall-center"
  | "knowledge-map";

const NAV_ITEMS: { id: Destination; label: string; icon: typeof LayoutDashboard; subtitle: string }[] = [
  {
    id: "dashboard",
    label: "Today",
    icon: LayoutDashboard,
    subtitle: "Your next small step toward knowing it for good",
  },
  {
    id: "my-learning",
    label: "Subjects",
    icon: BookOpen,
    subtitle: "Keep your notes and topics together",
  },
  {
    id: "learning-studio",
    label: "Learn",
    icon: Sparkles,
    subtitle: "Understand a concept in a way that clicks",
  },
  {
    id: "recall-center",
    label: "Practice",
    icon: RotateCcw,
    subtitle: "Quick practice that helps ideas stick",
  },
  {
    id: "knowledge-map",
    label: "Knowledge Map",
    icon: Network,
    subtitle: "See how your ideas connect",
  },
];

export function App() {
  const [activeTab, setActiveTab] = useState<Destination>("dashboard");
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const [apiStatus, setApiStatus] = useState<"checking" | "online" | "offline">("checking");
  const [spaces, setSpaces] = useState<SpaceResponse[]>([]);
  const [activeSpaceId, setActiveSpaceId] = useState<string | null>(null);
  const [dashboard, setDashboard] = useState<DashboardOut | null>(null);
  const [outline, setOutline] = useState<OutlineResponse | null>(null);
  const [knowledgeMap, setKnowledgeMap] = useState<KnowledgeMapOut | null>(null);
  const [selectedConcept, setSelectedConcept] = useState<ConceptOut | null>(null);
  const [selectedIntervention, setSelectedIntervention] =
    useState<DebuggerInterventionOut | null>(null);
  const [busy, setBusy] = useState(false);
  const [user, setUser] = useState<UserAccount | null>(null);
  const [authReady, setAuthReady] = useState(false);

  const loadWorkspaceData = useCallback(async (spaceId: string) => {
    const [dashData, outlineData, mapData] = await Promise.all([
      api.getDashboard(spaceId),
      api.getOutline(spaceId),
      api.getKnowledgeMap(spaceId),
    ]);
    setDashboard(dashData);
    setOutline(outlineData);
    setKnowledgeMap(mapData);
    setSelectedConcept((prev) => {
      if (prev) {
        const refreshed = outlineData.concepts.find((c) => c.id === prev.id);
        if (refreshed) return refreshed;
      }
      return dashData.recommended_next[0] ?? outlineData.concepts[0] ?? null;
    });
  }, []);

  const refreshSpacesAndActive = useCallback(
    async (preferredSpaceId?: string) => {
      const list = await api.listSpaces();
      setSpaces(list);
      const targetId = preferredSpaceId ?? activeSpaceId ?? list[0]?.id ?? null;
      setActiveSpaceId(targetId);
      if (targetId) {
        await loadWorkspaceData(targetId);
      } else {
        setDashboard(null);
        setOutline(null);
        setKnowledgeMap(null);
        setSelectedConcept(null);
      }
    },
    [activeSpaceId, loadWorkspaceData]
  );

  useEffect(() => {
    let mounted = true;
    api.checkHealth().then(async () => {
        if (!mounted) return;
        setApiStatus("online");
        if (!api.getSessionToken()) {
          setAuthReady(true);
          return;
        }
        try {
          const account = await api.me();
          if (mounted) setUser(account);
          await refreshSpacesAndActive();
        } catch {
          api.setSessionToken(null);
          if (mounted) setUser(null);
        } finally {
          if (mounted) setAuthReady(true);
        }
      })
      .catch(() => {
        if (mounted) {
          setApiStatus("offline");
          setAuthReady(true);
        }
      });
    return () => {
      mounted = false;
    };
  }, []);

  async function handleAuthenticated(session: AuthResponse) {
    api.setSessionToken(session.token);
    setUser(session.user);
    setAuthReady(true);
    await refreshSpacesAndActive();
  }

  async function handleSignOut() {
    try { await api.signout(); } catch { /* An expired session is still safe to clear locally. */ }
    api.setSessionToken(null);
    setUser(null);
    setSpaces([]);
    setActiveSpaceId(null);
    setDashboard(null);
    setOutline(null);
    setKnowledgeMap(null);
    setSelectedConcept(null);
  }

  async function handleLaunchAcidDemo() {
    setBusy(true);
    try {
      const res = await api.createAcidDemo();
      await refreshSpacesAndActive(res.space.id);
      const atomicity = res.outline.concepts.find((c) => c.name === "Atomicity");
      if (atomicity) setSelectedConcept(atomicity);
    } finally {
      setBusy(false);
    }
  }

  async function handleSelectSpace(spaceId: string) {
    setActiveSpaceId(spaceId);
    setSelectedIntervention(null);
    await loadWorkspaceData(spaceId);
  }

  const activeSpace = spaces.find((s) => s.id === activeSpaceId) ?? null;
  const current = NAV_ITEMS.find((item) => item.id === activeTab) ?? NAV_ITEMS[0];
  const concepts = outline?.concepts ?? [];

  const renderNavItems = (prefix: string) =>
    NAV_ITEMS.map((item) => {
      const Icon = item.icon;
      const isActive = item.id === activeTab;
      const alertBadge =
        item.id === "dashboard" && (dashboard?.active_interventions.length ?? 0) > 0
          ? dashboard!.active_interventions.length
          : item.id === "recall-center" && (dashboard?.due_concepts.length ?? 0) > 0
            ? dashboard!.due_concepts.length
            : null;

      return (
        <motion.button
          key={item.id}
          type="button"
          whileHover={{ x: 2 }}
          whileTap={{ scale: 0.98 }}
          onClick={() => {
            setActiveTab(item.id);
            setMobileMenuOpen(false);
          }}
          className={`relative w-full flex items-center justify-between gap-2 px-3.5 py-2.5 rounded-xl text-sm font-medium transition-colors text-left cursor-pointer ${
            isActive ? "text-white" : "text-[#BEB3FF]/80 hover:text-white"
          }`}
        >
          {isActive && (
            <motion.span
              layoutId={`sidebar-active-pill-${prefix}`}
              transition={{ type: "spring", stiffness: 380, damping: 28 }}
              className="absolute inset-0 rounded-xl bg-white/12 border border-white/10 shadow-xs"
            />
          )}
          <span className="relative z-10 flex items-center gap-3">
            <Icon
              className={`h-4 w-4 transition-colors ${
                isActive ? "text-[#FFB45D]" : "text-[#9B8CFF]"
              }`}
            />
            <span>{item.label}</span>
          </span>
          {alertBadge !== null && (
            <motion.span
              initial={{ scale: 0.5 }}
              animate={{ scale: 1 }}
              transition={{ type: "spring", stiffness: 450, damping: 18 }}
              className="relative z-10 px-2 py-0.5 rounded-full text-[10px] font-bold bg-[#FFB45D] text-[#17182B]"
            >
              {alertBadge}
            </motion.span>
          )}
        </motion.button>
      );
    });

  const renderSidebarContent = (prefix: string) => (
    <div className="flex flex-col justify-between h-full">
      <div>
        <motion.div
          whileHover={{ scale: 1.02 }}
          className="flex items-center gap-3 mb-7 cursor-default"
        >
          <QuirkoLogo size={38} />
          <div>
            <h1 className="text-xl font-extrabold tracking-tight text-white">Quirko</h1>
            <p className="text-[11px] text-[#BEB3FF]">Learn weird. Remember better.</p>
          </div>
        </motion.div>

        {/* Active Space Switcher */}
        <div className="mb-6">
          <label
            htmlFor={`space-switcher-${prefix}`}
            className="block text-[10px] font-semibold uppercase tracking-wider text-[#BEB3FF]/70 mb-1.5"
          >
            Learning Space
          </label>
          {spaces.length > 0 ? (
            <select
              id={`space-switcher-${prefix}`}
              value={activeSpaceId ?? ""}
              onChange={(e) => void handleSelectSpace(e.target.value)}
              className="w-full rounded-xl bg-[#22243E] border border-white/12 px-3 py-2 text-xs text-white focus:outline-none focus:border-[#9B8CFF] transition"
            >
              {spaces.map((s) => (
                <option key={s.id} value={s.id}>
                  {s.title}
                </option>
              ))}
            </select>
          ) : (
            <motion.button
              type="button"
              whileHover={{ y: -1 }}
              whileTap={{ scale: 0.98 }}
              disabled={busy || apiStatus !== "online"}
              onClick={() => void handleLaunchAcidDemo()}
              className="w-full rounded-xl clay-btn-tangerine px-3 py-2 text-xs font-bold disabled:opacity-50"
            >
              + Launch ACID Demo Space
            </motion.button>
          )}
        </div>

        <nav className="space-y-1" aria-label="Primary navigation">
          {renderNavItems(prefix)}
        </nav>
      </div>

      {/* Bottom Profile & Engine Status */}
      <div className="mt-8 pt-4 border-t border-white/10 space-y-3">
        <div className="flex items-center gap-2.5">
          <div className="h-8 w-8 rounded-full bg-[#262846] border border-white/15 flex items-center justify-center">
            <User className="h-4 w-4 text-[#BEB3FF]" />
          </div>
          <div className="min-w-0">
            <p className="text-xs font-semibold text-white truncate">{user?.display_name ?? "Your workspace"}</p>
            <p className="text-[11px] text-[#BEB3FF]/70 truncate">Adaptive Learning Mode</p>
          </div>
        </div>
        <button type="button" onClick={() => void handleSignOut()} className="inline-flex w-full items-center gap-2 rounded-lg px-2 py-1.5 text-left text-[11px] font-semibold text-[#BEB3FF]/80 hover:bg-white/10 hover:text-white"><LogOut className="h-3.5 w-3.5" />Log out</button>
        <div className="flex items-center justify-between text-[11px]">
          <span className="text-[#BEB3FF]/75 flex items-center gap-1.5">
            <Brain className="h-3.5 w-3.5 text-[#70D6B2]" />
            Learning Engine
          </span>
          <span
            className={`inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full font-semibold ${
              apiStatus === "online"
                ? "bg-[#70D6B2]/20 text-[#70D6B2]"
                : apiStatus === "offline"
                  ? "bg-[#FFB45D]/20 text-[#FFB45D]"
                  : "bg-white/10 text-white/70"
            }`}
          >
            {apiStatus === "online" && (
              <span className="relative flex h-1.5 w-1.5">
                <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-[#70D6B2] opacity-75" />
                <span className="relative inline-flex rounded-full h-1.5 w-1.5 bg-[#70D6B2]" />
              </span>
            )}
            {apiStatus === "online"
              ? "API Ready"
              : apiStatus === "offline"
                ? "API Offline"
                : "Checking..."}
          </span>
        </div>
      </div>
    </div>
  );

  return (
    !authReady ? <div className="flex min-h-screen items-center justify-center bg-[#F8F7F3]"><div className="text-center"><QuirkoLogo size={48} /><p className="mt-3 text-sm font-semibold text-[#777586]">Getting your study space ready…</p></div></div>
    : !user ? <LandingPage onAuthenticated={handleAuthenticated} />
    :
    <MotionConfig reducedMotion="user">
      <div className="min-h-screen bg-[#F6F5F2] text-[#25243A] flex flex-col lg:flex-row pb-16 lg:pb-0">
        {/* Desktop Persistent Midnight Navy Sidebar */}
        <aside className="hidden lg:flex lg:flex-col w-72 h-screen sticky top-0 bg-[#17182B] p-5 shrink-0 overflow-y-auto">
          {renderSidebarContent("desktop")}
        </aside>

        {/* Mobile/Tablet Header */}
        <div className="lg:hidden bg-[#17182B] text-white px-4 py-3 flex items-center justify-between sticky top-0 z-40">
          <div className="flex items-center gap-2.5">
            <QuirkoLogo size={30} />
            <span className="font-extrabold text-lg">Quirko</span>
          </div>
          <button
            type="button"
            aria-label="Toggle navigation menu"
            onClick={() => setMobileMenuOpen((v) => !v)}
            className="p-2 rounded-lg bg-white/10 text-white"
          >
            {mobileMenuOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
          </button>
        </div>

        {/* Mobile/Tablet Slide-over Drawer */}
        <AnimatePresence>
          {mobileMenuOpen && (
            <motion.div
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              exit={{ opacity: 0 }}
              className="fixed inset-0 z-50 bg-[#17182B]/50 lg:hidden flex"
            >
              <motion.div
                initial={{ x: -280 }}
                animate={{ x: 0 }}
                exit={{ x: -280 }}
                transition={{ type: "spring", stiffness: 340, damping: 30 }}
                className="w-72 bg-[#17182B] p-5 h-full overflow-y-auto"
              >
                {renderSidebarContent("mobile")}
              </motion.div>
              <div className="flex-1" onClick={() => setMobileMenuOpen(false)} />
            </motion.div>
          )}
        </AnimatePresence>

        {/* Main Workspace Canvas */}
        <main className="flex-1 min-w-0 p-5 sm:p-8 lg:p-10">
          <header className="mb-7 flex flex-wrap items-end justify-between gap-3">
            <div>
              <p className="text-xs font-bold uppercase tracking-widest text-[#5846D6] mb-1">
                {activeSpace ? activeSpace.subject : "Adaptive Learning Companion"}
              </p>
              <h2 className="text-2xl sm:text-3xl font-extrabold text-[#17182B]">
                {current.label}
              </h2>
              <p className="text-[#777586] mt-1 text-sm">{current.subtitle}</p>
            </div>
          </header>

          <AnimatePresence mode="wait">
            <motion.div
              key={activeTab}
              initial={{ opacity: 0, y: 8 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -4 }}
              transition={{ duration: 0.18, ease: "easeOut" }}
            >
              {activeTab === "dashboard" && (
                <DashboardPage
                  dashboard={dashboard}
                  outline={outline}
                  spaces={spaces}
                  loading={busy}
                  onLaunchAcidDemo={() => void handleLaunchAcidDemo()}
                  onOpenMyLearning={() => setActiveTab("my-learning")}
                  onStudyConcept={(c) => {
                    setSelectedConcept(c);
                    setActiveTab("learning-studio");
                  }}
                  onRecallConcept={(c) => {
                    setSelectedConcept(c);
                    setActiveTab("recall-center");
                  }}
                  onOpenIntervention={(inv) => {
                    const target = concepts.find((c) => c.id === inv.concept_id) ?? null;
                    if (target) setSelectedConcept(target);
                    setSelectedIntervention(inv);
                    setActiveTab("learning-studio");
                  }}
                  onSelectSpace={(id) => void handleSelectSpace(id)}
                />
              )}

              {activeTab === "my-learning" && (
                <MyLearningPage
                  spaces={spaces}
                  activeSpace={activeSpace}
                  outline={outline}
                  onSelectSpace={handleSelectSpace}
                  onSpaceCreated={async (space) => {
                    await refreshSpacesAndActive(space.id);
                  }}
                  onOutlineUpdated={(updated) => {
                    setOutline(updated);
                    if (activeSpaceId) void loadWorkspaceData(activeSpaceId);
                  }}
                  onLaunchAcidDemo={handleLaunchAcidDemo}
                  onStudyConcept={(c) => {
                    setSelectedConcept(c);
                    setActiveTab("learning-studio");
                  }}
                />
              )}

              {activeTab === "learning-studio" && (
                <LearningStudioPage
                  subject={activeSpace?.subject ?? "Study Space"}
                  chapters={outline?.chapters ?? []}
                  concepts={concepts}
                  selectedConcept={selectedConcept}
                  onSelectConcept={setSelectedConcept}
                  defaultTheme={activeSpace?.preferred_theme ?? "comedy_absurd"}
                  defaultComplexity={activeSpace?.complexity_level ?? "balanced"}
                  activeIntervention={selectedIntervention}
                  onWorkspaceMutated={async () => {
                    if (activeSpaceId) await refreshSpacesAndActive(activeSpaceId);
                  }}
                />
              )}

              {activeTab === "recall-center" && (
                <RecallCenterPage
                  concepts={concepts}
                  dueConcepts={dashboard?.due_concepts ?? []}
                  calibrationHistory={dashboard?.calibration_history ?? []}
                  selectedConcept={selectedConcept}
                  onSelectConcept={setSelectedConcept}
                  onWorkspaceMutated={async () => {
                    if (activeSpaceId) await refreshSpacesAndActive(activeSpaceId);
                  }}
                />
              )}

              {activeTab === "knowledge-map" && (
                <KnowledgeMapPage
                  knowledgeMap={knowledgeMap}
                  onStudyConcept={(c) => {
                    setSelectedConcept(c);
                    setActiveTab("learning-studio");
                  }}
                  onRecallConcept={(c) => {
                    setSelectedConcept(c);
                    setActiveTab("recall-center");
                  }}
                />
              )}
            </motion.div>
          </AnimatePresence>
        </main>

        {/* Mobile Bottom Navigation */}
        <nav
          aria-label="Mobile navigation"
          className="fixed bottom-0 inset-x-0 z-40 bg-[#17182B] border-t border-white/10 grid grid-cols-5 lg:hidden"
        >
          {NAV_ITEMS.map((item) => {
            const Icon = item.icon;
            const isActive = item.id === activeTab;
            return (
              <button
                key={item.id}
                type="button"
                onClick={() => setActiveTab(item.id)}
                className={`flex flex-col items-center justify-center py-2 text-[10px] font-medium ${
                  isActive ? "text-[#FFB45D]" : "text-[#BEB3FF]/75"
                }`}
              >
                <Icon className="h-4 w-4 mb-0.5" />
                <span className="truncate max-w-[64px]">{item.label.split(" ")[0]}</span>
              </button>
            );
          })}
        </nav>
      </div>
    </MotionConfig>
  );
}

export default App;
