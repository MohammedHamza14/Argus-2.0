import React from 'react';
import { CheckCircle2, Clock, AlertTriangle, AlertCircle, RefreshCw } from 'lucide-react';

const isProcessing = (status) => [
  'PREPARING', 'DETECTING', 'TRACKING', 'ANALYZING',
  'EXTRACTING', 'OVERLAYING', 'COMBINING', 'GENERATING'
].includes(status);

export default function StatusBadge({ status }) {
  if (status === 'COMPLETED') {
    return (
      <span className="inline-flex items-center gap-1.5 px-2.5 py-1 text-xs font-medium rounded border bg-emerald-950/60 text-emerald-400 border-emerald-800/80">
        <CheckCircle2 className="w-3.5 h-3.5" />
        Completed
      </span>
    );
  }

  if (isProcessing(status)) {
    return (
      <span className="inline-flex items-center gap-1.5 px-2.5 py-1 text-xs font-medium rounded border bg-cyan-950/60 text-cyan-400 border-cyan-800/80 animate-pulse">
        <RefreshCw className="w-3.5 h-3.5 animate-spin" />
        Processing
      </span>
    );
  }

  if (status === 'NO_MOVEMENT') {
    return (
      <span className="inline-flex items-center gap-1.5 px-2.5 py-1 text-xs font-medium rounded border bg-slate-900 text-slate-400 border-slate-700">
        <AlertTriangle className="w-3.5 h-3.5 text-amber-500" />
        No Movement
      </span>
    );
  }

  if (status === 'FAILED') {
    return (
      <span className="inline-flex items-center gap-1.5 px-2.5 py-1 text-xs font-medium rounded border bg-rose-950/60 text-rose-400 border-rose-800/80">
        <AlertCircle className="w-3.5 h-3.5" />
        Failed
      </span>
    );
  }

  return (
    <span className="inline-flex items-center gap-1.5 px-2.5 py-1 text-xs font-medium rounded border bg-slate-900 text-slate-300 border-slate-800">
      <Clock className="w-3.5 h-3.5 text-slate-400" />
      Uploaded
    </span>
  );
}
