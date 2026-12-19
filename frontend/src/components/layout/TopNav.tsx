import { Menu, Play, RefreshCw } from 'lucide-react';
import type { PlatformMeta } from '../../types/api';
import { StatusBadge } from '../ui/StatusBadge';
import { NAV_ITEMS, type NavSectionId } from './Sidebar';

interface TopNavProps {
  meta: PlatformMeta | null;
  activeSection: NavSectionId;
  onOpenMobileMenu: () => void;
  onQuickRunPipeline: () => void;
  onRefresh: () => void;
  isRunningPipeline: boolean;
}

export function TopNav({
  meta,
  activeSection,
  onOpenMobileMenu,
  onQuickRunPipeline,
  onRefresh,
  isRunningPipeline,
}: TopNavProps) {
  const currentTitle = NAV_ITEMS.find((i) => i.id === activeSection)?.label ?? 'Dashboard';

  return (
    <header className="sticky top-0 z-30 shrink-0 border-b border-slate-200/80 bg-white/90 backdrop-blur-xl px-4 lg:px-7 py-3">
      <div className="flex flex-wrap items-center justify-between gap-2.5">
        <div className="flex items-center gap-3 min-w-0">
          <button
            type="button"
            onClick={onOpenMobileMenu}
            className="lg:hidden p-2 rounded-lg border border-slate-200 text-slate-600 hover:bg-slate-50 shrink-0"
            aria-label="Open navigation menu"
          >
            <Menu className="h-4 w-4" />
          </button>
          <div className="min-w-0">
            <h1 className="font-display text-lg lg:text-xl font-bold text-slate-900 leading-tight truncate">
              {currentTitle}
            </h1>
            <p className="hidden sm:block text-xs text-slate-500 truncate">
              DE-075 • Scenario: <span className="font-mono font-semibold text-blue-700">{meta?.last_scenario ?? 'happy_path'}</span> • {meta?.dataset_label ?? 'Loading...'}
            </p>
          </div>
        </div>

        <div className="flex items-center gap-2 flex-wrap">
          {meta && (
            <>
              <StatusBadge tone="synthetic" pulse>
                SYNTHETIC MES + ERP
              </StatusBadge>
              <StatusBadge
                tone={
                  meta.ai_engine_mode === 'rule_based_analytical_engine'
                    ? 'fallback'
                    : 'llm'
                }
              >
                {meta.ai_engine_mode === 'rule_based_analytical_engine'
                  ? 'RULE-BASED ENGINE'
                  : meta.databricks_ai_model}
              </StatusBadge>
            </>
          )}

          <button
            type="button"
            onClick={onQuickRunPipeline}
            disabled={isRunningPipeline}
            className="inline-flex items-center gap-1.5 rounded-xl bg-gradient-to-r from-blue-600 to-indigo-600 px-3.5 py-1.5 text-xs font-semibold text-white shadow-sm hover:brightness-110 disabled:opacity-60 transition-all"
          >
            <Play className={`h-3.5 w-3.5 ${isRunningPipeline ? 'animate-spin' : ''}`} />
            {isRunningPipeline ? 'Running...' : 'Run Happy Path'}
          </button>

          <button
            type="button"
            onClick={onRefresh}
            className="inline-flex h-8 w-8 items-center justify-center rounded-xl border border-slate-200 bg-white text-slate-600 hover:border-blue-300 hover:text-blue-600 transition-colors"
            title="Refresh telemetry"
            aria-label="Refresh telemetry"
          >
            <RefreshCw className="h-3.5 w-3.5" />
          </button>
        </div>
      </div>
    </header>
  );
}
