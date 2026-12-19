import { motion } from 'framer-motion';
import { Sparkles } from 'lucide-react';

export function AiThinkingIndicator({
  label = 'Synthesizing grounded telemetry facts...',
}: {
  label?: string;
}) {
  return (
    <div className="flex items-center gap-3 rounded-xl border border-indigo-200 bg-gradient-to-r from-indigo-50 via-blue-50 to-cyan-50 px-4 py-3 text-sm text-indigo-900 shadow-sm">
      <motion.div
        animate={{ rotate: 360 }}
        transition={{ duration: 2.2, repeat: Infinity, ease: 'linear' }}
        className="flex h-8 w-8 items-center justify-center rounded-lg bg-gradient-to-br from-blue-600 to-violet-600 text-white shadow-sm"
      >
        <Sparkles className="h-4 w-4" />
      </motion.div>
      <div className="flex-1">
        <p className="font-semibold text-indigo-950">{label}</p>
      </div>
      <div className="flex items-center gap-1.5">
        {[0, 1, 2].map((dot) => (
          <motion.span
            key={dot}
            animate={{ opacity: [0.35, 1, 0.35], y: [0, -3, 0] }}
            transition={{ duration: 0.9, repeat: Infinity, delay: dot * 0.18 }}
            className="h-2 w-2 rounded-full bg-blue-600"
          />
        ))}
      </div>
    </div>
  );
}
