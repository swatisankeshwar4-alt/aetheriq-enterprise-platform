import { useCallback, useEffect, useState } from 'react';
import { AnimatePresence, MotionConfig, motion } from 'framer-motion';
import { AlertTriangle, RefreshCw } from 'lucide-react';
import { apiClient } from './api/client';
import type {
  AiBriefResponse,
  AnalyticsStudioResponse,
  ArchitectureResponse,
  DataIntelligenceResponse,
  EngineeringWorkspaceResponse,
  ExecutiveOverviewResponse,
  PlatformMeta,
  ScenarioType,
  SystemHealthResponse,
} from './types/api';
import { Sidebar, type NavSectionId } from './components/layout/Sidebar';
import { TopNav } from './components/layout/TopNav';
import { SkeletonLoader } from './components/ui/SkeletonLoader';
import { LandingPage } from './pages/LandingPage';
import { ExecutiveOverviewPage } from './pages/ExecutiveOverviewPage';
import { ArchitecturePage } from './pages/ArchitecturePage';
import { DataIntelligencePage } from './pages/DataIntelligencePage';
import { EngineeringPage } from './pages/EngineeringPage';
import { AiIntelligencePage } from './pages/AiIntelligencePage';
import { AnalyticsStudioPage } from './pages/AnalyticsStudioPage';
import { SystemHealthPage } from './pages/SystemHealthPage';

export function App() {
  const [showLanding, setShowLanding] = useState<boolean>(true);
  const [activeSection, setActiveSection] = useState<NavSectionId>('overview');
  const [sidebarCollapsed, setSidebarCollapsed] = useState<boolean>(false);
  const [mobileMenuOpen, setMobileMenuOpen] = useState<boolean>(false);

  const [meta, setMeta] = useState<PlatformMeta | null>(null);
  const [overview, setOverview] = useState<ExecutiveOverviewResponse | null>(null);
  const [architecture, setArchitecture] = useState<ArchitectureResponse | null>(null);
  const [dataIntel, setDataIntel] = useState<DataIntelligenceResponse | null>(null);
  const [engineering, setEngineering] = useState<EngineeringWorkspaceResponse | null>(null);
  const [aiBrief, setAiBrief] = useState<AiBriefResponse | null>(null);
  const [analytics, setAnalytics] = useState<AnalyticsStudioResponse | null>(null);
  const [health, setHealth] = useState<SystemHealthResponse | null>(null);
  const [presetTraceId, setPresetTraceId] = useState<string>('');

  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);
  const [runningPipeline, setRunningPipeline] = useState<boolean>(false);

  const loadAll = useCallback(async () => {
    setError(null);
    try {
      const [m, ov, arch, di, eng, ai, an, hl] = await Promise.all([
        apiClient.getMeta(),
        apiClient.getOverview(),
        apiClient.getArchitecture(),
        apiClient.getDataIntelligence(),
        apiClient.getEngineering(),
        apiClient.getAiBrief(),
        apiClient.getAnalytics({ days: 30 }),
        apiClient.getSystemHealth(),
      ]);
      setMeta(m);
      setOverview(ov);
      setArchitecture(arch);
      setDataIntel(di);
      setEngineering(eng);
      setAiBrief(ai);
      setAnalytics(an);
      setHealth(hl);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to reach ContractPulse backend API');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadAll();
  }, [loadAll]);

  const handleRunPipeline = async (scenario: ScenarioType = 'happy_path') => {
    setRunningPipeline(true);
    try {
      await apiClient.runPipeline(scenario);
      await loadAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Pipeline execution failed');
    } finally {
      setRunningPipeline(false);
    }
  };

  const handleTraceFromTable = (recordId: string) => {
    setPresetTraceId(recordId);
    setActiveSection('data-intelligence');
  };

  const handleEnterWorkspace = (section: NavSectionId = 'overview') => {
    setActiveSection(section);
    setShowLanding(false);
  };

  if (error && !overview) {
    return (
      <MotionConfig reducedMotion="user">
        <div className="min-h-screen light-canvas-bg flex items-center justify-center p-6">
          <div className="saas-card max-w-md w-full p-6 text-center space-y-4">
            <div className="mx-auto flex h-12 w-12 items-center justify-center rounded-2xl bg-amber-50 border border-amber-200 text-amber-600">
              <AlertTriangle className="h-6 w-6" />
            </div>
            <h1 className="font-display text-lg font-bold text-slate-900">
              Backend Connection Interrupted
            </h1>
            <p className="text-xs text-slate-600">{error}</p>
            <button
              type="button"
              onClick={() => {
                setLoading(true);
                void loadAll();
              }}
              className="inline-flex items-center gap-2 rounded-xl bg-blue-600 px-4 py-2 text-xs font-semibold text-white hover:bg-blue-700"
            >
              <RefreshCw className="h-3.5 w-3.5" />
              Retry Connection
            </button>
          </div>
        </div>
      </MotionConfig>
    );
  }

  return (
    <MotionConfig reducedMotion="user">
      {showLanding ? (
        <LandingPage
          meta={meta}
          overview={overview}
          architecture={architecture}
          onEnterWorkspace={handleEnterWorkspace}
        />
      ) : (
        <div className="min-h-screen flex light-canvas-bg text-slate-900">
          <Sidebar
            activeSection={activeSection}
            onSelect={setActiveSection}
            collapsed={sidebarCollapsed}
            onToggleCollapse={() => setSidebarCollapsed((v) => !v)}
            mobileOpen={mobileMenuOpen}
            onCloseMobile={() => setMobileMenuOpen(false)}
            onGoHome={() => setShowLanding(true)}
            brandName={meta?.brand_name ?? 'ContractPulse'}
          />

          <div className="flex-1 min-w-0 flex flex-col">
            <TopNav
              meta={meta}
              activeSection={activeSection}
              onOpenMobileMenu={() => setMobileMenuOpen(true)}
              onQuickRunPipeline={() => void handleRunPipeline('happy_path')}
              onRefresh={() => void loadAll()}
              isRunningPipeline={runningPipeline}
            />

            <main className="flex-1 p-4 lg:p-7 max-w-[1600px] w-full mx-auto">
              {loading ? (
                <SkeletonLoader rows={5} />
              ) : (
                <AnimatePresence mode="wait">
                  <motion.div
                    key={activeSection}
                    initial={{ opacity: 0, y: 10 }}
                    animate={{ opacity: 1, y: 0 }}
                    exit={{ opacity: 0, y: -6 }}
                    transition={{ duration: 0.2 }}
                  >
                    {activeSection === 'overview' && overview && (
                      <ExecutiveOverviewPage data={overview} onNavigate={setActiveSection} />
                    )}
                    {activeSection === 'architecture' && architecture && (
                      <ArchitecturePage
                        data={architecture}
                        onRunPipeline={() => handleRunPipeline('happy_path')}
                        isRunning={runningPipeline}
                      />
                    )}
                    {activeSection === 'data-intelligence' && dataIntel && (
                      <DataIntelligencePage
                        data={dataIntel}
                        initialTraceId={presetTraceId}
                      />
                    )}
                    {activeSection === 'engineering' && engineering && (
                      <EngineeringPage
                        data={engineering}
                        onTriggerRun={handleRunPipeline}
                        onApprovalUpdated={() => void loadAll()}
                        isRunning={runningPipeline}
                      />
                    )}
                    {activeSection === 'ai-center' && aiBrief && (
                      <AiIntelligencePage brief={aiBrief} />
                    )}
                    {activeSection === 'analytics' && analytics && (
                      <AnalyticsStudioPage
                        initialData={analytics}
                        onTraceRecord={handleTraceFromTable}
                      />
                    )}
                    {activeSection === 'health' && health && <SystemHealthPage data={health} />}
                  </motion.div>
                </AnimatePresence>
              )}
            </main>
          </div>
        </div>
      )}
    </MotionConfig>
  );
}

export default App;
