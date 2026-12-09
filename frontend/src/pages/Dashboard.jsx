import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import { 
  Film, 
  Clock, 
  Percent, 
  CheckCircle2, 
  AlertCircle, 
  RefreshCw, 
  Upload, 
  ArrowRight,
  Eye,
  Download,
  AlertTriangle,
  Scissors
} from 'lucide-react';
import { fetchDashboardStats, fetchVideos } from '../services/api';
import StatusBadge from '../components/StatusBadge';

export default function Dashboard() {
  const [stats, setStats] = useState(null);
  const [recentVideos, setRecentVideos] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    loadData();
    const interval = setInterval(loadData, 5000); // Polling every 5s for dashboard
    return () => clearInterval(interval);
  }, []);

  async function loadData() {
    try {
      const [statsData, videosData] = await Promise.all([
        fetchDashboardStats(),
        fetchVideos()
      ]);
      setStats(statsData);
      setRecentVideos(videosData.slice(0, 6));
      setError(null);
    } catch (err) {
      console.error(err);
      setError('Unable to synchronize dashboard data with backend server.');
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="space-y-8">
      {/* Page Title & Quick Action */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h2 className="text-xl font-bold text-slate-100 tracking-tight">
            Surveillance Intelligence Dashboard
          </h2>
          <p className="text-xs text-slate-400 mt-0.5">
            Overview of CCTV recordings, human motion events, and temporal compression statistics.
          </p>
        </div>
        <Link
          to="/upload"
          className="inline-flex items-center gap-2 px-4 py-2 rounded bg-cyan-600 hover:bg-cyan-500 text-slate-950 font-semibold text-xs tracking-wider uppercase transition shadow-sm"
        >
          <Upload className="w-4 h-4" />
          <span>Upload CCTV Footage</span>
        </Link>
      </div>

      {error && (
        <div className="p-4 rounded border border-rose-900/60 bg-rose-950/30 text-rose-300 text-xs flex items-center gap-3">
          <AlertCircle className="w-4 h-4 shrink-0 text-rose-400" />
          <span>{error}</span>
        </div>
      )}

      {/* Metrics Grid */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        {/* Metric 1: Total Uploads */}
        <div className="p-4 rounded bg-slate-900/80 border border-slate-800 space-y-2">
          <div className="flex items-center justify-between text-slate-400 text-xs">
            <span>Total Recordings</span>
            <Film className="w-4 h-4 text-slate-400" />
          </div>
          <div className="text-2xl font-bold font-mono text-slate-100">
            {stats ? stats.total_videos : '--'}
          </div>
          <div className="text-[11px] text-slate-400 flex items-center gap-2">
            <span className="text-emerald-400 font-medium">{stats ? stats.completed_count : 0} completed</span>
            <span>&bull;</span>
            <span className="text-cyan-400 font-medium">{stats ? stats.processing_count : 0} active</span>
          </div>
        </div>

        {/* Metric 2: Original Duration */}
        <div className="p-4 rounded bg-slate-900/80 border border-slate-800 space-y-2">
          <div className="flex items-center justify-between text-slate-400 text-xs">
            <span>Total Original Time</span>
            <Clock className="w-4 h-4 text-slate-400" />
          </div>
          <div className="text-2xl font-bold font-mono text-slate-100">
            {stats ? stats.total_original_duration_formatted : '--:--:--'}
          </div>
          <div className="text-[11px] text-slate-400">
            Cumulative footage analyzed
          </div>
        </div>

        {/* Metric 3: Summarized Duration */}
        <div className="p-4 rounded bg-slate-900/80 border border-slate-800 space-y-2">
          <div className="flex items-center justify-between text-slate-400 text-xs">
            <span>Summarized Time</span>
            <Scissors className="w-4 h-4 text-slate-400" />
          </div>
          <div className="text-2xl font-bold font-mono text-cyan-400">
            {stats ? stats.total_summary_duration_formatted : '--:--:--'}
          </div>
          <div className="text-[11px] text-slate-400">
            Human movement retained
          </div>
        </div>

        {/* Metric 4: Reduction Percentage */}
        <div className="p-4 rounded bg-slate-900/80 border border-slate-800 space-y-2">
          <div className="flex items-center justify-between text-slate-400 text-xs">
            <span>Overall Reduction</span>
            <Percent className="w-4 h-4 text-emerald-400" />
          </div>
          <div className="text-2xl font-bold font-mono text-emerald-400">
            {stats ? `${stats.overall_reduction_percentage}%` : '--%'}
          </div>
          <div className="text-[11px] text-slate-400">
            {stats ? `Saved ${stats.time_saved_formatted} of review time` : 'Stationary periods removed'}
          </div>
        </div>
      </div>

      {/* Secondary Status Row */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4 text-xs font-mono">
        <div className="p-3 rounded bg-slate-900/50 border border-slate-800/80 flex items-center justify-between">
          <span className="text-slate-400">Active Processing Jobs:</span>
          <span className="text-cyan-400 font-bold">{stats ? stats.processing_count : 0}</span>
        </div>
        <div className="p-3 rounded bg-slate-900/50 border border-slate-800/80 flex items-center justify-between">
          <span className="text-slate-400">No Movement Detected:</span>
          <span className="text-slate-300 font-bold">{stats ? stats.no_movement_count : 0}</span>
        </div>
        <div className="p-3 rounded bg-slate-900/50 border border-slate-800/80 flex items-center justify-between">
          <span className="text-slate-400">Failed Jobs:</span>
          <span className="text-rose-400 font-bold">{stats ? stats.failed_count : 0}</span>
        </div>
      </div>

      {/* Recent Surveillance Jobs Table */}
      <div className="rounded bg-slate-900/80 border border-slate-800 overflow-hidden">
        <div className="px-6 py-4 border-b border-slate-800 flex items-center justify-between">
          <div>
            <h3 className="text-sm font-semibold text-slate-100 uppercase font-mono tracking-wider">
              Recent Video Jobs
            </h3>
            <p className="text-xs text-slate-400">
              Latest CCTV footage processed by the system
            </p>
          </div>
          <Link
            to="/history"
            className="text-xs text-cyan-400 hover:text-cyan-300 flex items-center gap-1 font-medium transition"
          >
            <span>View All</span>
            <ArrowRight className="w-3.5 h-3.5" />
          </Link>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-950/60 border-b border-slate-800 text-slate-400 font-mono uppercase text-[11px]">
              <tr>
                <th className="py-3 px-6">Filename</th>
                <th className="py-3 px-4">Status</th>
                <th className="py-3 px-4">Original</th>
                <th className="py-3 px-4">Summary</th>
                <th className="py-3 px-4">Reduction</th>
                <th className="py-3 px-4">Events</th>
                <th className="py-3 px-6 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/60 text-slate-300">
              {loading && recentVideos.length === 0 ? (
                <tr>
                  <td colSpan="7" className="py-8 text-center text-slate-500">
                    <RefreshCw className="w-5 h-5 animate-spin mx-auto mb-2 text-slate-600" />
                    Loading CCTV recordings...
                  </td>
                </tr>
              ) : recentVideos.length === 0 ? (
                <tr>
                  <td colSpan="7" className="py-8 text-center text-slate-500">
                    No CCTV recordings uploaded yet. Click "Upload CCTV Footage" to begin.
                  </td>
                </tr>
              ) : (
                recentVideos.map((vid) => {
                  const isProc = [
                    'PREPARING', 'DETECTING', 'TRACKING', 'ANALYZING',
                    'EXTRACTING', 'OVERLAYING', 'COMBINING', 'GENERATING'
                  ].includes(vid.status);

                  return (
                    <tr key={vid.id} className="hover:bg-slate-800/40 transition">
                      <td className="py-3.5 px-6 font-mono text-slate-200 font-medium truncate max-w-xs">
                        {vid.original_filename}
                      </td>
                      <td className="py-3.5 px-4">
                        <StatusBadge status={vid.status} />
                      </td>
                      <td className="py-3.5 px-4 font-mono text-slate-400">
                        {formatDuration(vid.original_duration)}
                      </td>
                      <td className="py-3.5 px-4 font-mono text-cyan-400">
                        {vid.status === 'COMPLETED' ? formatDuration(vid.summary_duration) : '--:--'}
                      </td>
                      <td className="py-3.5 px-4 font-mono font-medium text-emerald-400">
                        {vid.status === 'COMPLETED' ? `${vid.reduction_percentage}%` : '--'}
                      </td>
                      <td className="py-3.5 px-4 font-mono text-slate-300">
                        {vid.movement_events_count}
                      </td>
                      <td className="py-3.5 px-6 text-right space-x-2">
                        {isProc ? (
                          <Link
                            to={`/processing/${vid.id}`}
                            className="inline-flex items-center gap-1 px-2.5 py-1 rounded bg-cyan-950 border border-cyan-800 text-cyan-300 hover:bg-cyan-900 transition text-[11px]"
                          >
                            <RefreshCw className="w-3 h-3 animate-spin" />
                            <span>Live Progress</span>
                          </Link>
                        ) : vid.status === 'COMPLETED' ? (
                          <div className="inline-flex items-center gap-1.5">
                            <Link
                              to={`/results/${vid.id}`}
                              className="inline-flex items-center gap-1 px-2.5 py-1 rounded bg-slate-800 border border-slate-700 text-slate-200 hover:bg-slate-700 transition text-[11px]"
                            >
                              <Eye className="w-3 h-3 text-cyan-400" />
                              <span>Results</span>
                            </Link>
                            <a
                              href={`/api/videos/${vid.id}/download/`}
                              className="inline-flex items-center gap-1 px-2.5 py-1 rounded bg-emerald-950 border border-emerald-800 text-emerald-300 hover:bg-emerald-900 transition text-[11px]"
                              download
                            >
                              <Download className="w-3 h-3" />
                              <span>MP4</span>
                            </a>
                          </div>
                        ) : (
                          <Link
                            to={`/results/${vid.id}`}
                            className="inline-flex items-center gap-1 px-2.5 py-1 rounded bg-slate-800 border border-slate-700 text-slate-300 hover:bg-slate-700 transition text-[11px]"
                          >
                            <Eye className="w-3 h-3" />
                            <span>Details</span>
                          </Link>
                        )}
                      </td>
                    </tr>
                  );
                })
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}

function formatDuration(sec) {
  if (!sec || sec <= 0) return '00:00';
  const h = Math.floor(sec / 3600);
  const m = Math.floor((sec % 3600) / 60);
  const s = Math.floor(sec % 60);
  if (h > 0) {
    return `${String(h).padStart(2, '0')}:${String(m).padStart(2, '0')}:${String(s).padStart(2, '0')}`;
  }
  return `${String(m).padStart(2, '0')}:${String(s).padStart(2, '0')}`;
}
