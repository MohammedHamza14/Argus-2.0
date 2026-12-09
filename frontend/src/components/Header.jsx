import React, { useState, useEffect } from 'react';
import { Cpu, Clock, HardDriveDownload } from 'lucide-react';

export default function Header({ title, subtitle }) {
  const [currentTime, setCurrentTime] = useState('');

  useEffect(() => {
    const update = () => {
      const now = new Date();
      setCurrentTime(now.toLocaleTimeString('en-US', { hour12: false }));
    };
    update();
    const interval = setInterval(update, 1000);
    return () => clearInterval(interval);
  }, []);

  return (
    <header className="h-16 bg-slate-900/60 border-b border-slate-800 px-8 flex items-center justify-between shrink-0">
      <div>
        <h1 className="text-base font-semibold text-slate-100 tracking-tight">
          {title}
        </h1>
        {subtitle && (
          <p className="text-xs text-slate-400">{subtitle}</p>
        )}
      </div>

      <div className="flex items-center gap-5">
        {/* Device indicator */}
        <div className="flex items-center gap-2 px-3 py-1.5 rounded bg-slate-800/80 border border-slate-700/60 text-xs text-slate-300 font-mono">
          <Cpu className="w-3.5 h-3.5 text-cyan-400" />
          <span>Device:</span>
          <span className="text-cyan-300 font-semibold uppercase">Auto (CUDA / CPU)</span>
        </div>

        {/* Live system clock */}
        <div className="flex items-center gap-2 px-3 py-1.5 rounded bg-slate-800/80 border border-slate-700/60 text-xs text-slate-300 font-mono">
          <Clock className="w-3.5 h-3.5 text-emerald-400" />
          <span>SYS UTC:</span>
          <span className="text-emerald-400 font-semibold">{currentTime || '--:--:--'}</span>
        </div>
      </div>
    </header>
  );
}
