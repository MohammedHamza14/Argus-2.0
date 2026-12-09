import React, { useState, useEffect } from 'react';
import { useParams, Link, useNavigate } from 'react-router-dom';
import { 
  RefreshCw, 
  CheckCircle2, 
  AlertCircle, 
  AlertTriangle, 
  Eye, 
  Clock, 
  Film, 
  Layers, 
  ShieldAlert,
  ArrowRight,
  HardDrive
} from 'lucide-react';
import { fetchVideoDetails, fetchVideoEvents } from '../services/api';
import StatusBadge from '../components/StatusBadge';

const STAGES = [
  { id: 'UPLOADED', label: '1. Uploading video' },
  { id: 'PREPARING', label: '2. Preparing video' },
  { id: 'DETECTING', label: '3. Detecting humans' },
  { id: 'TRACKING', label: '4. Tracking human movement' },
  { id: 'ANALYZING', label: '5. Identifying movement events' },
  { id: 'EXTRACTING', label: '6. Extracting relevant clips' },
  { id: 'OVERLAYING', label: '7. Adding original timestamps' },
  { id: 'COMBINING', label: '8. Combining clips' },
  { id: 'GENERATING', label: '9. Generating final MP4' },
  { id: 'COMPLETED', label: '10. Completed' },
];

export default function ProcessingPage() {
  const { videoId } = useParams();
  const navigate = useNavigate();
  const [video, setVideo] = useState(null);
  const [events, setEvents] = useState([]);
  const [error, setError] = useState(null);
  const [startTime] = useState(Date.now());

  useEffect(() => {
    let timer = null;

    async function poll() {
      try {
        const data = await fetchVideoDetails(videoId);
        setVideo(data);
        setError(null);

        if (data.movement_events_count > 0) {
          const eventsData = await fetchVideoEvents(videoId);
          setEvents(eventsData.events || []);
        }

        // If not completed, continue polling every 2s
        const isFinished = ['COMPLETED', 'FAILED', 'NO_MOVEMENT'].includes(data.status);
        if (!isFinished) {
          timer = setTimeout(poll, 2000);
        }
      } catch (err) {
        console.error(err);
        setError('Error synchronizing with processing worker.');
        timer = setTimeout(poll, 3000);
      }
    }

    poll();

    return () => {
      if (timer) clearTimeout(timer);
    };
  }, [videoId]);

  // Determine stage active index
  function getActiveStageIndex(status) {
    switch (status) {
      case 'UPLOADED': return 0;
      case 'PREPARING': return 1;
      case 'DETECTING': return 2;
      case 'TRACKING': return 3;
      case 'ANALYZING': return 4;
      case 'EXTRACTING': return 5;
      case 'OVERLAYING': return 6;
      case 'COMBINING': return 7;
      case 'GENERATING': return 8;
      case 'COMPLETED': return 9;
      case 'NO_MOVEMENT': return 9;
      case 'FAILED': return -1;
      default: return 1;
    }
  }

  const activeIdx = video ? getActiveStageIndex(video.status) : 0;
  const isFinished = video && ['COMPLETED', 'FAILED', 'NO_MOVEMENT'].includes(video.status);

  return (
    <div className="max-w-4xl mx-auto space-y-8">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <div className="flex items-center gap-3">
            <h2 className="text-xl font-bold text-slate-100 tracking-tight">
              Processing CCTV Footage
            </h2>
            {video && <StatusBadge status={video.status} />}
          </div>
          <p className="text-xs text-slate-400 mt-1 font-mono">
            Job ID: {videoId}
          </p>
        </div>

        {video && video.status === 'COMPLETED' && (
          <Link
            to={`/results/${video.id}`}
            className="inline-flex items-center gap-2 px-4 py-2 rounded bg-cyan-600 hover:bg-cyan-500 text-slate-950 font-semibold text-xs tracking-wider uppercase transition shadow-sm"
          >
            <Eye className="w-4 h-4" />
            <span>View Summarization Results</span>
          </Link>
        )}
      </div>

      {error && (
        <div className="p-4 rounded border border-rose-900/60 bg-rose-950/30 text-rose-300 text-xs flex items-center gap-3">
          <AlertCircle className="w-4 h-4 shrink-0 text-rose-400" />
          <span>{error}</span>
        </div>
      )}

      {/* Main Status Card */}
      <div className="p-6 rounded bg-slate-900/80 border border-slate-800 space-y-6">
        {/* Video metadata row */}
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-4 text-xs font-mono pb-6 border-b border-slate-800">
          <div>
            <div className="text-slate-400">File Name:</div>
            <div className="text-slate-200 font-semibold truncate mt-0.5">
              {video ? video.original_filename : '--'}
            </div>
          </div>
          <div>
            <div className="text-slate-400">Original Duration:</div>
            <div className="text-slate-200 font-semibold mt-0.5">
              {video && video.original_duration > 0 ? formatDuration(video.original_duration) : 'Probing...'}
            </div>
          </div>
          <div>
            <div className="text-slate-400">Resolution / FPS:</div>
            <div className="text-slate-200 font-semibold mt-0.5">
              {video && video.width ? `${video.width}x${video.height} @ ${video.fps}fps` : '--'}
            </div>
          </div>
          <div>
            <div className="text-slate-400">Inference Device:</div>
            <div className="text-cyan-400 font-semibold uppercase mt-0.5">
              {video ? video.device_used : 'CPU'}
            </div>
          </div>
        </div>

        {/* Progress bar and message */}
        <div className="space-y-3">
          <div className="flex justify-between items-center text-xs font-mono">
            <span className="text-slate-300 font-medium">
              {video ? video.current_stage : 'Initializing pipeline...'}
            </span>
            <span className="text-cyan-400 font-bold text-sm">
              {video ? `${video.progress_percent}%` : '0%'}
            </span>
          </div>

          <div className="w-full bg-slate-950 rounded-full h-2.5 overflow-hidden border border-slate-800">
            <div
              className={`h-2.5 transition-all duration-300 ${
                video && video.status === 'COMPLETED'
                  ? 'bg-emerald-500'
                  : video && video.status === 'FAILED'
                  ? 'bg-rose-500'
                  : 'bg-cyan-500'
              }`}
              style={{ width: `${video ? video.progress_percent : 0}%` }}
            />
          </div>

          <div className="flex items-center justify-between text-[11px] text-slate-400 font-mono">
            <span>
              {isFinished ? 'Execution completed.' : 'Worker actively tracking frames...'}
            </span>
            <span>
              Movement events identified so far: <strong className="text-slate-200">{video ? video.movement_events_count : 0}</strong>
            </span>
          </div>
        </div>

        {/* 10 Processing Stages Checklist */}
        <div className="space-y-2 pt-2">
          <div className="text-xs font-semibold uppercase font-mono tracking-wider text-slate-400 mb-3">
            Processing Stages (Sequential Pipeline)
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-2 text-xs font-mono">
            {STAGES.map((stg, i) => {
              const isPast = activeIdx > i;
              const isCurrent = activeIdx === i && !isFinished;
              const isDone = isPast || (activeIdx === 9 && isFinished && video?.status === 'COMPLETED');

              return (
                <div
                  key={stg.id}
                  className={`p-2.5 rounded border flex items-center justify-between transition-colors ${
                    isCurrent
                      ? 'bg-cyan-950/40 border-cyan-800 text-cyan-300'
                      : isDone
                      ? 'bg-slate-950/40 border-slate-800/80 text-emerald-400'
                      : 'bg-slate-950/20 border-slate-900 text-slate-400'
                  }`}
                >
                  <span className="flex items-center gap-2">
                    {isDone ? (
                      <CheckCircle2 className="w-3.5 h-3.5 text-emerald-400" />
                    ) : isCurrent ? (
                      <RefreshCw className="w-3.5 h-3.5 text-cyan-400 animate-spin" />
                    ) : (
                      <span className="w-3.5 h-3.5 rounded-full border border-slate-700 inline-block" />
                    )}
                    <span>{stg.label}</span>
                  </span>
                  <span className="text-[10px] uppercase">
                    {isDone ? 'Done' : isCurrent ? 'Running' : 'Pending'}
                  </span>
                </div>
              );
            })}
          </div>
        </div>
      </div>

      {/* No Movement State */}
      {video && video.status === 'NO_MOVEMENT' && (
        <div className="p-6 rounded bg-slate-900 border border-amber-900/40 text-xs space-y-3">
          <div className="flex items-center gap-2 text-amber-400 font-semibold font-mono text-sm">
            <AlertTriangle className="w-4 h-4 text-amber-400" />
            <span>No Relevant Human Movement Detected</span>
          </div>
          <p className="text-slate-400 leading-relaxed">
            The AI analyzed all frames of this recording using YOLO11 and ByteTrack motion filtering. 
            No human movement met the spatial-temporal movement threshold. Per system design requirements, 
            fake summaries are not generated and your original uploaded video remains fully intact and accessible.
          </p>
          <div className="pt-2">
            <Link
              to="/upload"
              className="inline-flex items-center gap-2 px-3.5 py-1.5 rounded bg-slate-800 text-slate-200 hover:bg-slate-700 font-mono transition"
            >
              Upload Another Recording
            </Link>
          </div>
        </div>
      )}

      {/* Movement Events Live Timeline if available */}
      {events.length > 0 && (
        <div className="p-5 rounded bg-slate-900/80 border border-slate-800 space-y-4">
          <div className="flex items-center justify-between">
            <h3 className="text-xs font-semibold text-slate-200 uppercase font-mono tracking-wider">
              Detected Movement Events ({events.length})
            </h3>
            <span className="text-[11px] text-slate-400 font-mono">
              2s Buffers Applied &bull; Chronological
            </span>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 gap-3">
            {events.map((ev) => (
              <div
                key={ev.id}
                className="p-3 rounded bg-slate-950/60 border border-slate-800 text-xs font-mono space-y-1.5"
              >
                <div className="flex items-center justify-between text-slate-400">
                  <span>Event #{ev.event_number}</span>
                  <span className="text-cyan-400 font-semibold">{ev.duration}s</span>
                </div>
                <div className="text-slate-100 font-bold text-sm">
                  {ev.start_timestamp_str} &rarr; {ev.end_timestamp_str}
                </div>
                <div className="text-[10px] text-slate-400 flex justify-between">
                  <span>Confidence: {(ev.confidence_avg * 100).toFixed(0)}%</span>
                  <span>Moving: {ev.peak_moving_people}</span>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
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
