import type { ReactNode } from 'react';

type BadgeTone =
  | 'healthy'
  | 'warning'
  | 'critical'
  | 'info'
  | 'synthetic'
  | 'fallback'
  | 'llm';

const TONE_CLASSES: Record<BadgeTone, string> = {
  healthy: 'border-emerald-200 bg-emerald-50 text-emerald-700',
  warning: 'border-amber-200 bg-amber-50 text-amber-800',
  critical: 'border-rose-200 bg-rose-50 text-rose-700',
  info: 'border-blue-200 bg-blue-50 text-blue-700',
  synthetic: 'border-cyan-200 bg-cyan-50 text-cyan-800',
  fallback: 'border-violet-200 bg-violet-50 text-violet-700',
  llm: 'border-indigo-200 bg-indigo-50 text-indigo-700',
};

interface StatusBadgeProps {
  tone?: BadgeTone;
  children: ReactNode;
  pulse?: boolean;
  className?: string;
}

export function StatusBadge({
  tone = 'info',
  children,
  pulse = false,
  className = '',
}: StatusBadgeProps) {
  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-xs font-semibold tracking-wide ${TONE_CLASSES[tone]} ${className}`}
    >
      {pulse && (
        <span className="relative flex h-2 w-2">
          <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-current opacity-70" />
          <span className="relative inline-flex rounded-full h-2 w-2 bg-current" />
        </span>
      )}
      {children}
    </span>
  );
}
