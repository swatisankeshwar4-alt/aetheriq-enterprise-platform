import type { CSSProperties } from 'react';

export const CHART_COLORS = {
  blue: '#2563EB',
  violet: '#7C3AED',
  teal: '#0D9488',
  orange: '#F97316',
  emerald: '#10B981',
  cyan: '#0891B2',
  rose: '#E11D48',
} as const;

export const MULTI_SERIES_PALETTE = [
  CHART_COLORS.blue,
  CHART_COLORS.teal,
  CHART_COLORS.violet,
  CHART_COLORS.orange,
  CHART_COLORS.emerald,
  CHART_COLORS.cyan,
];

export const LIGHT_TOOLTIP_STYLE: CSSProperties = {
  backgroundColor: '#FFFFFF',
  border: '1px solid #E2E8F0',
  borderRadius: '12px',
  boxShadow: '0 10px 25px -5px rgba(15, 23, 42, 0.12)',
  color: '#0F172A',
  fontSize: '12px',
  padding: '10px 12px',
};

export const LIGHT_AXIS_TICK = {
  fontSize: 11,
  fill: '#64748B',
};

export const LIGHT_GRID_STROKE = '#E2E8F0';
