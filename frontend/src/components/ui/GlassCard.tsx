import type { ReactNode } from 'react';
import { motion } from 'framer-motion';

interface GlassCardProps {
  children: ReactNode;
  className?: string;
  hover?: boolean;
  delay?: number;
  variant?: 'default' | 'ai';
}

export function GlassCard({
  children,
  className = '',
  hover = false,
  delay = 0,
  variant = 'default',
}: GlassCardProps) {
  const baseClass =
    variant === 'ai'
      ? 'ai-surface'
      : hover
      ? 'saas-card-hover'
      : 'saas-card';

  return (
    <motion.div
      initial={{ opacity: 0, y: 12 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.32, delay }}
      className={`${baseClass} ${className}`}
    >
      {children}
    </motion.div>
  );
}
