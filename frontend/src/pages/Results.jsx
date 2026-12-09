import React, { useState, useEffect, useRef } from 'react';
import { useParams, Link } from 'react-router-dom';
import { 
  Download, 
  Play, 
  Pause, 
  RotateCcw, 
  Volume2, 
  VolumeX, 
  Maximize2, 
  Clock, 
  Film, 
  Scissors, 
  Percent, 
  CheckCircle2, 
  Layers, 
  ExternalLink,
  ChevronRight,
  HardDrive
} from 'lucide-react';
import { fetchVideoDetails, fetchVideoEvents } from '../services/api';
import StatusBadge from '../components/StatusBadge';

export default function ResultsPage() {
  const { videoId } = useParams();
  const [video, setVideo] = useState(null);
  const [events, setEvents] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  const videoRef = useRef(null);
  const [isPlaying, setIsPlaying] = useState(false);
  const [isMuted, setIsMuted] = useState(false);
  const [playbackTime, setPlaybackTime] = useState(0);
  const [videoDuration, setVideoDuration] = useState(0);

  useEffect(() => {
    async function load() {
      try {
        const [videoData, eventsData] = await Promise.all([
          fetchVideoDetails(videoId),
          fetchVideoEvents(videoId)
        ]);
        setVideo(videoData);
        setEvents(eventsData.events || []);
        setError(null);
      } catch (err) {
        console.error(err);
        setError('Failed to load video results.');
      } finally {
        setLoading(false);
      }
    }
    load();
  }, [videoId]);

  function togglePlay() {
    if (!videoRef.current) return;
    if (isPlaying) {
      videoRef.current.pause();
      setIsPlaying(false);
    } else {
      videoRef.current.play();
      setIsPlaying(true);
    }
  }

  function toggleMute() {
    if (!videoRef.current) return;
    videoRef.current.muted = !isMuted;
    setIsMuted(!isMuted);
  }

  function handleTimeUpdate() {
    if (videoRef.current) {
      setPlaybackTime(videoRef.current.currentTime);
    }
  }

  function handleLoadedMetadata() {
    if (videoRef.current) {
      setVideoDuration(videoRef.current.duration);
    }
  }

  function handleSeek(e) {
    const time = parseFloat(e.target.value);
    if (videoRef.current) {
      videoRef.current.currentTime = time;
      setPlaybackTime(time);
    }
  }

  function jumpToEventOffset(eventIdx) {
    // In summary video, event i starts at the sum of durations of all preceding events
    let accumulatedTime = 0;
    for (let i = 0; i < eventIdx; i++) {
      accumulatedTime += (events[i].duration || 0);
    }
    if (videoRef.current) {
      videoRef.current.currentTime = accumulatedTime;
      videoRef.current.play();
      setIsPlaying(true);
    }
  }

  if (loading) {
    return (
      <div className="py-20 text-center text-slate-400 font-mono text-xs">
        Loading CCTV summarization results...
      </div>
    );
  }

  if (error || !video) {
    return (
      <div className="p-6 rounded bg-rose-950/40 border border-rose-900 text-rose-300 text-xs">
        {error || 'Video not found.'}
      </div>
    );
  }

  const timeRemovedSec = Math.max(0, video.original_duration - video.summary_duration);

  return (
    <div className="max-w-5xl mx-auto space-y-8">
      {/* Title & Actions Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <div className="flex items-center gap-3">
            <h2 className="text-xl font-bold text-slate-100 tracking-tight">
              CCTV Summarization Results
            </h2>
            <StatusBadge status={video.status} />
          </div>
          <p className="text-xs text-slate-400 mt-1 font-mono truncate max-w-lg">
            Source: {video.original_filename}
          </p>
        </div>

        <div className="flex items-center gap-3">
          <a
            href={`/api/videos/${video.id}/original/`}
            target="_blank"
            rel="noreferrer"
            className="inline-flex items-center gap-1.5 px-3 py-2 rounded bg-slate-800 hover:bg-slate-700 text-slate-300 font-mono text-xs transition border border-slate-700"
          >
            <ExternalLink className="w-3.5 h-3.5" />
            <span>Original Video</span>
          </a>

          {video.summary_file && (
            <a
              href={`/api/videos/${video.id}/download/`}
              className="inline-flex items-center gap-2 px-4 py-2 rounded bg-emerald-600 hover:bg-emerald-500 text-slate-950 font-semibold text-xs tracking-wider uppercase transition shadow font-mono"
              download
            >
              <Download className="w-4 h-4" />
              <span>Download MP4</span>
            </a>
          )}
        </div>
      </div>

      {/* Surveillance Reduction Performance Card */}
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
        <div className="p-4 rounded bg-slate-900/80 border border-slate-800 space-y-1">
          <div className="text-[11px] font-mono uppercase text-slate-400">Original Duration</div>
          <div className="text-xl font-bold font-mono text-slate-200">
            {formatDuration(video.original_duration)}
          </div>
          <div className="text-[10px] text-slate-400">Unfiltered CCTV footage</div>
        </div>

        <div className="p-4 rounded bg-slate-900/80 border border-slate-800 space-y-1">
          <div className="text-[11px] font-mono uppercase text-slate-400">Summarized Duration</div>
          <div className="text-xl font-bold font-mono text-cyan-400">
            {formatDuration(video.summary_duration)}
          </div>
          <div className="text-[10px] text-slate-400">Active movement clips</div>
        </div>

        <div className="p-4 rounded bg-slate-900/80 border border-slate-800 space-y-1">
          <div className="text-[11px] font-mono uppercase text-slate-400">Duration Reduced</div>
          <div className="text-xl font-bold font-mono text-emerald-400">
            {video.reduction_percentage}%
          </div>
          <div className="text-[10px] text-slate-400">
            Saved {formatDuration(timeRemovedSec)}
          </div>
        </div>

        <div className="p-4 rounded bg-slate-900/80 border border-slate-800 space-y-1">
          <div className="text-[11px] font-mono uppercase text-slate-400">Movement Events</div>
          <div className="text-xl font-bold font-mono text-slate-100">
            {video.movement_events_count}
          </div>
          <div className="text-[10px] text-slate-400">Chronologically retained</div>
        </div>
      </div>

      {/* Summarized Video Player Card */}
      <div className="rounded-lg bg-slate-900 border border-slate-800 overflow-hidden shadow-lg">
        <div className="p-4 border-b border-slate-800 flex items-center justify-between bg-slate-950/60">
          <div className="flex items-center gap-2">
            <Film className="w-4 h-4 text-cyan-400" />
            <span className="text-xs font-semibold text-slate-200 uppercase font-mono tracking-wider">
              Summarized Video Preview (Original Timestamp Burn-In)
            </span>
          </div>
          <div className="text-[11px] font-mono text-slate-400">
            Yellow OSD displays corresponding original CCTV wall/recording time
          </div>
        </div>

        {/* Video Canvas Container */}
        <div className="relative bg-black flex items-center justify-center aspect-video max-h-[500px]">
          {video.summary_file ? (
            <video
              ref={videoRef}
              src={`/media/${video.summary_file}`}
              className="w-full h-full object-contain"
              onTimeUpdate={handleTimeUpdate}
              onLoadedMetadata={handleLoadedMetadata}
              onEnded={() => setIsPlaying(false)}
            />
          ) : (
            <div className="text-slate-500 font-mono text-xs">
              No summarized video file available.
            </div>
          )}
        </div>

        {/* Player Controls */}
        {video.summary_file && (
          <div className="p-4 bg-slate-950/80 border-t border-slate-800 space-y-3">
            {/* Scrubber */}
            <div className="flex items-center gap-3">
              <span className="text-xs font-mono text-slate-400 w-12 text-right">
                {formatDuration(playbackTime)}
              </span>
              <input
                type="range"
                min="0"
                max={videoDuration || 1}
                step="0.1"
                value={playbackTime}
                onChange={handleSeek}
                className="flex-1 accent-cyan-500 bg-slate-800 h-1.5 rounded cursor-pointer"
              />
              <span className="text-xs font-mono text-slate-400 w-12">
                {formatDuration(videoDuration)}
              </span>
            </div>

            {/* Control Buttons */}
            <div className="flex items-center justify-between text-xs font-mono">
              <div className="flex items-center gap-3">
                <button
                  type="button"
                  onClick={togglePlay}
                  className="p-2 rounded bg-cyan-600 hover:bg-cyan-500 text-slate-950 transition"
                  title={isPlaying ? "Pause" : "Play"}
                >
                  {isPlaying ? <Pause className="w-4 h-4" /> : <Play className="w-4 h-4" />}
                </button>
                <button
                  type="button"
                  onClick={() => {
                    if (videoRef.current) {
                      videoRef.current.currentTime = 0;
                      setPlaybackTime(0);
                    }
                  }}
                  className="p-2 rounded bg-slate-800 hover:bg-slate-700 text-slate-300 transition"
                  title="Replay from start"
                >
                  <RotateCcw className="w-4 h-4" />
                </button>
                <button
                  type="button"
                  onClick={toggleMute}
                  className="p-2 rounded bg-slate-800 hover:bg-slate-700 text-slate-300 transition"
                  title={isMuted ? "Unmute" : "Mute"}
                >
                  {isMuted ? <VolumeX className="w-4 h-4" /> : <Volume2 className="w-4 h-4" />}
                </button>
              </div>

              <div className="text-[11px] text-slate-400">
                Resolution: {video.width}x{video.height} &bull; FPS: {video.fps}
              </div>
            </div>
          </div>
        )}
      </div>

      {/* Detected Movement Events Table */}
      <div className="rounded bg-slate-900/80 border border-slate-800 overflow-hidden">
        <div className="px-6 py-4 border-b border-slate-800 flex items-center justify-between">
          <div>
            <h3 className="text-sm font-semibold text-slate-100 uppercase font-mono tracking-wider">
              Chronological Movement Events Index ({events.length})
            </h3>
            <p className="text-xs text-slate-400">
              Filtered periods where human movement was detected with 2s contextual buffers
            </p>
          </div>
          <span className="text-[11px] text-cyan-400 font-mono">
            Click 'Jump to Clip' to seek player
          </span>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-950/60 border-b border-slate-800 text-slate-400 font-mono uppercase text-[11px]">
              <tr>
                <th className="py-3 px-6">Event</th>
                <th className="py-3 px-4">Original Start</th>
                <th className="py-3 px-4">Original End</th>
                <th className="py-3 px-4">Duration</th>
                <th className="py-3 px-4">Confidence</th>
                <th className="py-3 px-4">Moving Humans</th>
                <th className="py-3 px-6 text-right">Quick Seek</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/60 font-mono text-slate-300">
              {events.length === 0 ? (
                <tr>
                  <td colSpan="7" className="py-6 text-center text-slate-500">
                    No movement events recorded.
                  </td>
                </tr>
              ) : (
                events.map((ev, idx) => (
                  <tr key={ev.id} className="hover:bg-slate-800/40 transition">
                    <td className="py-3 px-6 font-semibold text-slate-200">
                      #{ev.event_number}
                    </td>
                    <td className="py-3 px-4 text-cyan-300">
                      {ev.start_timestamp_str}
                    </td>
                    <td className="py-3 px-4 text-cyan-300">
                      {ev.end_timestamp_str}
                    </td>
                    <td className="py-3 px-4 text-slate-200">
                      {ev.duration}s
                    </td>
                    <td className="py-3 px-4 text-emerald-400">
                      {(ev.confidence_avg * 100).toFixed(0)}%
                    </td>
                    <td className="py-3 px-4 text-slate-300">
                      {ev.peak_moving_people}
                    </td>
                    <td className="py-3 px-6 text-right">
                      <button
                        type="button"
                        onClick={() => jumpToEventOffset(idx)}
                        className="inline-flex items-center gap-1 px-2.5 py-1 rounded bg-slate-800 hover:bg-cyan-900/60 hover:text-cyan-300 border border-slate-700 text-slate-300 text-[11px] transition"
                      >
                        <Play className="w-2.5 h-2.5" />
                        <span>Jump to Clip</span>
                      </button>
                    </td>
                  </tr>
                ))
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
