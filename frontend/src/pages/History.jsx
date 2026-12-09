import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import { 
  Film, 
  Clock, 
  Trash2, 
  Download, 
  Eye, 
  RefreshCw, 
  Play, 
  AlertCircle,
  ExternalLink
} from 'lucide-react';
import { fetchVideos, deleteVideo, startVideoProcessing } from '../services/api';
import StatusBadge from '../components/StatusBadge';

export default function HistoryPage() {
  const [videos, setVideos] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [actionId, setActionId] = useState(null);

  useEffect(() => {
    loadVideos();
  }, []);

  async function loadVideos() {
    setLoading(true);
    try {
      const data = await fetchVideos();
      setVideos(data);
      setError(null);
    } catch (err) {
      console.error(err);
      setError('Failed to fetch surveillance recordings list.');
    } finally {
      setLoading(false);
    }
  }

  async function handleDelete(id) {
    if (!window.confirm('Delete this CCTV recording and its summarized video files?')) return;
    try {
      await deleteVideo(id);
      setVideos(videos.filter(v => v.id !== id));
    } catch (err) {
      alert('Failed to delete video.');
    }
  }

  async function handleReprocess(id) {
    try {
      setActionId(id);
      await startVideoProcessing(id);
      await loadVideos();
    } catch (err) {
      alert('Failed to restart video processing: ' + err.message);
    } finally {
      setActionId(null);
    }
  }

  return (
    <div className="space-y-6">
      {/* Page Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h2 className="text-xl font-bold text-slate-100 tracking-tight">
            Surveillance Footage Archive
          </h2>
          <p className="text-xs text-slate-400 mt-0.5">
            Log of all CCTV uploads, motion detection analytics, and temporal summaries.
          </p>
        </div>

        <button
          onClick={loadVideos}
          className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded bg-slate-800 hover:bg-slate-700 text-slate-300 font-mono text-xs transition border border-slate-700 self-start"
        >
          <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin' : ''}`} />
          <span>Refresh</span>
        </button>
      </div>

      {error && (
        <div className="p-4 rounded border border-rose-900/60 bg-rose-950/30 text-rose-300 text-xs flex items-center gap-3">
          <AlertCircle className="w-4 h-4 shrink-0 text-rose-400" />
          <span>{error}</span>
        </div>
      )}

      {/* Video Archive Table */}
      <div className="rounded bg-slate-900/80 border border-slate-800 overflow-hidden shadow-sm">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-950/80 border-b border-slate-800 text-slate-400 font-mono uppercase text-[11px]">
              <tr>
                <th className="py-3 px-6">Filename</th>
                <th className="py-3 px-4">Upload Date</th>
                <th className="py-3 px-4">Status</th>
                <th className="py-3 px-4">Original</th>
                <th className="py-3 px-4">Summary</th>
                <th className="py-3 px-4">Reduction</th>
                <th className="py-3 px-4">Events</th>
                <th className="py-3 px-6 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/60 text-slate-300 font-mono">
              {loading && videos.length === 0 ? (
                <tr>
                  <td colSpan="8" className="py-12 text-center text-slate-500">
                    <RefreshCw className="w-5 h-5 animate-spin mx-auto mb-2 text-slate-600" />
                    Loading archive records...
                  </td>
                </tr>
              ) : videos.length === 0 ? (
                <tr>
                  <td colSpan="8" className="py-12 text-center text-slate-500">
                    No CCTV recordings stored.
                  </td>
                </tr>
              ) : (
                videos.map((vid) => {
                  const isProc = [
                    'PREPARING', 'DETECTING', 'TRACKING', 'ANALYZING',
                    'EXTRACTING', 'OVERLAYING', 'COMBINING', 'GENERATING'
                  ].includes(vid.status);

                  const dateFormatted = new Date(vid.created_at).toLocaleDateString('en-US', {
                    year: 'numeric',
                    month: 'short',
                    day: 'numeric',
                    hour: '2-digit',
                    minute: '2-digit',
                  });

                  return (
                    <tr key={vid.id} className="hover:bg-slate-800/40 transition">
                      <td className="py-3.5 px-6 font-medium text-slate-100 max-w-xs truncate">
                        {vid.original_filename}
                      </td>
                      <td className="py-3.5 px-4 text-slate-400 text-[11px]">
                        {dateFormatted}
                      </td>
                      <td className="py-3.5 px-4">
                        <StatusBadge status={vid.status} />
                      </td>
                      <td className="py-3.5 px-4 text-slate-300">
                        {formatDuration(vid.original_duration)}
                      </td>
                      <td className="py-3.5 px-4 text-cyan-400">
                        {vid.status === 'COMPLETED' ? formatDuration(vid.summary_duration) : '--:--'}
                      </td>
                      <td className="py-3.5 px-4 font-semibold text-emerald-400">
                        {vid.status === 'COMPLETED' ? `${vid.reduction_percentage}%` : '--'}
                      </td>
                      <td className="py-3.5 px-4 text-slate-300">
                        {vid.movement_events_count}
                      </td>
                      <td className="py-3.5 px-6 text-right space-x-1.5 whitespace-nowrap">
                        {isProc ? (
                          <Link
                            to={`/processing/${vid.id}`}
                            className="inline-flex items-center gap-1 px-2.5 py-1 rounded bg-cyan-950 border border-cyan-800 text-cyan-300 hover:bg-cyan-900 transition text-[11px]"
                          >
                            <RefreshCw className="w-3 h-3 animate-spin" />
                            <span>Progress</span>
                          </Link>
                        ) : vid.status === 'COMPLETED' ? (
                          <>
                            <Link
                              to={`/results/${vid.id}`}
                              className="inline-flex items-center gap-1 px-2.5 py-1 rounded bg-slate-800 border border-slate-700 text-slate-200 hover:bg-slate-700 transition text-[11px]"
                              title="View summarization results"
                            >
                              <Eye className="w-3 h-3 text-cyan-400" />
                              <span>View</span>
                            </Link>
                            <a
                              href={`/api/videos/${vid.id}/download/`}
                              className="inline-flex items-center gap-1 px-2.5 py-1 rounded bg-emerald-950 border border-emerald-800 text-emerald-300 hover:bg-emerald-900 transition text-[11px]"
                              download
                              title="Download summarized MP4"
                            >
                              <Download className="w-3 h-3" />
                              <span>MP4</span>
                            </a>
                          </>
                        ) : (
                          <>
                            <Link
                              to={`/results/${vid.id}`}
                              className="inline-flex items-center gap-1 px-2 py-1 rounded bg-slate-800 border border-slate-700 text-slate-300 hover:bg-slate-700 transition text-[11px]"
                            >
                              <Eye className="w-3 h-3" />
                              <span>Details</span>
                            </Link>
                            <button
                              type="button"
                              onClick={() => handleReprocess(vid.id)}
                              disabled={actionId === vid.id}
                              className="inline-flex items-center gap-1 px-2 py-1 rounded bg-slate-800 hover:bg-cyan-950 hover:text-cyan-300 border border-slate-700 text-slate-400 transition text-[11px]"
                              title="Restart processing"
                            >
                              <Play className="w-3 h-3" />
                              <span>Reprocess</span>
                            </button>
                          </>
                        )}

                        <button
                          type="button"
                          onClick={() => handleDelete(vid.id)}
                          className="inline-flex items-center p-1 rounded bg-slate-800/80 hover:bg-rose-950 hover:text-rose-400 text-slate-500 border border-slate-800 transition"
                          title="Delete recording"
                        >
                          <Trash2 className="w-3 h-3" />
                        </button>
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
