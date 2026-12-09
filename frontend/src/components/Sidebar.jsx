import React from 'react';
import { NavLink } from 'react-router-dom';
import { 
  LayoutDashboard, 
  Upload, 
  History, 
  ShieldCheck, 
  Activity, 
  SlidersHorizontal,
  HardDrive
} from 'lucide-react';

export default function Sidebar() {
  const navItems = [
    { to: '/', label: 'Dashboard', icon: LayoutDashboard },
    { to: '/upload', label: 'Upload Footage', icon: Upload },
    { to: '/history', label: 'Video History', icon: History },
  ];

  return (
    <aside className="w-64 bg-slate-900/90 border-r border-slate-800 flex flex-col justify-between shrink-0 select-none">
      <div>
        {/* Brand header */}
        <div className="h-16 flex items-center gap-3 px-6 border-b border-slate-800">
          <div className="w-8 h-8 rounded bg-cyan-600/20 border border-cyan-500/40 flex items-center justify-center text-cyan-400">
            <ShieldCheck className="w-5 h-5" />
          </div>
          <div>
            <div className="text-sm font-semibold tracking-wider text-slate-100 uppercase font-mono">
              Sentinel CCTV
            </div>
            <div className="text-[10px] text-slate-400 tracking-tight">
              Movement Summarization
            </div>
          </div>
        </div>

        {/* Navigation links */}
        <nav className="p-4 space-y-1.5">
          <div className="px-3 py-2 text-[11px] font-semibold tracking-wider text-slate-400 uppercase font-mono">
            Surveillance Ops
          </div>
          {navItems.map((item) => {
            const Icon = item.icon;
            return (
              <NavLink
                key={item.to}
                to={item.to}
                className={({ isActive }) =>
                  `flex items-center gap-3 px-3.5 py-2.5 rounded text-sm font-medium transition-colors ${
                    isActive
                      ? 'bg-cyan-500/15 text-cyan-400 border border-cyan-500/30'
                      : 'text-slate-400 hover:text-slate-200 hover:bg-slate-800/60'
                  }`
                }
              >
                <Icon className="w-4 h-4 shrink-0" />
                <span>{item.label}</span>
              </NavLink>
            );
          })}
        </nav>
      </div>

      {/* System status footer */}
      <div className="p-4 border-t border-slate-800 bg-slate-950/40 space-y-2">
        <div className="text-[11px] font-mono uppercase tracking-wider text-slate-400 flex items-center justify-between">
          <span>Engine Status</span>
          <span className="flex items-center gap-1.5 text-emerald-400">
            <span className="w-1.5 h-1.5 rounded-full bg-emerald-400 animate-ping" />
            Online
          </span>
        </div>
        <div className="text-xs text-slate-400 font-mono space-y-1">
          <div className="flex justify-between">
            <span>Model:</span>
            <span className="text-slate-300">YOLO11 + ByteTrack</span>
          </div>
          <div className="flex justify-between">
            <span>Filter:</span>
            <span className="text-slate-300">Class 0 (Human)</span>
          </div>
          <div className="flex justify-between">
            <span>Merge:</span>
            <span className="text-slate-300">&le; 3s (+2s buffer)</span>
          </div>
        </div>
      </div>
    </aside>
  );
}
