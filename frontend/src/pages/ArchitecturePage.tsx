import type { ArchitectureResponse } from '../types/api';
import { InteractiveArchitectureFlow } from '../components/architecture/InteractiveArchitectureFlow';
import { GlassCard } from '../components/ui/GlassCard';
import { GitBranch } from 'lucide-react';

interface ArchitecturePageProps {
  data: ArchitectureResponse;
  onRunPipeline: () => Promise<void>;
  isRunning: boolean;
}

export function ArchitecturePage({
  data,
  onRunPipeline,
  isRunning,
}: ArchitecturePageProps) {
  return (
    <div className="space-y-6">
      <GlassCard className="p-5 flex flex-wrap items-center justify-between gap-4 bg-gradient-to-r from-white via-blue-50/40 to-cyan-50/40">
        <div className="flex items-center gap-3">
          <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-blue-50 border border-blue-200 text-blue-600">
            <GitBranch className="h-5 w-5" />
          </div>
          <div>
            <h2 className="font-display text-base font-bold text-slate-900">
              Interactive Solution Architecture & Data Flow
            </h2>
            <p className="text-xs text-slate-600 mt-0.5">
              Inspect every transformation boundary from operational telemetry ingestion through Bronze/Silver/Gold storage to Grounded AI inference.
            </p>
          </div>
        </div>
        <div className="flex items-center gap-3 text-xs font-mono text-slate-600 bg-white px-3.5 py-2 rounded-xl border border-slate-200">
          <span>Stages: {data.stages.length}</span>
          <span>•</span>
          <span>Edges: {data.edges.length}</span>
          <span>•</span>
          <span className="text-blue-700 font-semibold">Run: {data.last_run_id}</span>
        </div>
      </GlassCard>

      <InteractiveArchitectureFlow
        data={data}
        onRunPipeline={onRunPipeline}
        isRunning={isRunning}
      />
    </div>
  );
}
