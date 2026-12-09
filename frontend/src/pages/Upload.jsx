import React, { useState, useRef } from 'react';
import { useNavigate } from 'react-router-dom';
import { 
  Upload, 
  FileVideo, 
  AlertCircle, 
  CheckCircle2, 
  Film, 
  ShieldAlert, 
  Info,
  Clock,
  Layers,
  ArrowRight
} from 'lucide-react';
import { uploadVideoWithProgress } from '../services/api';

const ALLOWED_EXTS = ['.mp4', '.avi', '.mov', '.mkv', '.wmv'];

export default function UploadPage() {
  const [selectedFile, setSelectedFile] = useState(null);
  const [dragActive, setDragActive] = useState(false);
  const [uploadProgress, setUploadProgress] = useState(0);
  const [isUploading, setIsUploading] = useState(false);
  const [error, setError] = useState(null);
  const fileInputRef = useRef(null);
  const navigate = useNavigate();

  function validateAndSetFile(file) {
    if (!file) return;
    setError(null);

    const ext = '.' + file.name.split('.').pop().toLowerCase();
    if (!ALLOWED_EXTS.includes(ext)) {
      setError(`Unsupported file format '${ext}'. CCTV footage must be in MP4, AVI, MOV, or MKV format.`);
      setSelectedFile(null);
      return;
    }

    setSelectedFile(file);
  }

  function handleDrag(e) {
    e.preventDefault();
    e.stopPropagation();
    if (e.type === 'dragenter' || e.type === 'dragover') {
      setDragActive(true);
    } else if (e.type === 'dragleave') {
      setDragActive(false);
    }
  }

  function handleDrop(e) {
    e.preventDefault();
    e.stopPropagation();
    setDragActive(false);
    if (e.dataTransfer.files && e.dataTransfer.files[0]) {
      validateAndSetFile(e.dataTransfer.files[0]);
    }
  }

  async function handleStartUpload() {
    if (!selectedFile || isUploading) return;
    setIsUploading(true);
    setUploadProgress(0);
    setError(null);

    try {
      const result = await uploadVideoWithProgress(selectedFile, (progress) => {
        setUploadProgress(progress);
      });
      // Navigate to Processing Page for this video
      navigate(`/processing/${result.id}`);
    } catch (err) {
      console.error(err);
      setError(err.message || 'Failed to upload video to server.');
      setIsUploading(false);
    }
  }

  return (
    <div className="max-w-4xl mx-auto space-y-8">
      {/* Page Title */}
      <div>
        <h2 className="text-xl font-bold text-slate-100 tracking-tight">
          Upload CCTV Footage
        </h2>
        <p className="text-xs text-slate-400 mt-0.5">
          Submit prerecorded surveillance video for human detection, tracking, and temporal summarization.
        </p>
      </div>

      {error && (
        <div className="p-4 rounded border border-rose-900/60 bg-rose-950/30 text-rose-300 text-xs flex items-center gap-3">
          <AlertCircle className="w-4 h-4 shrink-0 text-rose-400" />
          <span>{error}</span>
        </div>
      )}

      {/* Upload Dropzone */}
      <div
        onDragEnter={handleDrag}
        onDragLeave={handleDrag}
        onDragOver={handleDrag}
        onDrop={handleDrop}
        className={`relative border-2 border-dashed rounded-lg p-10 text-center transition-all ${
          dragActive
            ? 'border-cyan-400 bg-cyan-950/20'
            : selectedFile
            ? 'border-cyan-500/40 bg-slate-900/90'
            : 'border-slate-800 bg-slate-900/50 hover:border-slate-700'
        }`}
      >
        <input
          ref={fileInputRef}
          type="file"
          accept=".mp4,.avi,.mov,.mkv,.wmv"
          className="hidden"
          onChange={(e) => e.target.files && validateAndSetFile(e.target.files[0])}
          disabled={isUploading}
        />

        <div className="flex flex-col items-center justify-center space-y-4">
          <div className="w-14 h-14 rounded-full bg-slate-800/80 border border-slate-700 flex items-center justify-center text-cyan-400">
            {selectedFile ? (
              <FileVideo className="w-7 h-7 text-cyan-400" />
            ) : (
              <Upload className="w-7 h-7 text-slate-400" />
            )}
          </div>

          {!selectedFile ? (
            <div className="space-y-1.5">
              <p className="text-sm font-medium text-slate-200">
                Drag and drop your CCTV recording file here, or{' '}
                <button
                  type="button"
                  onClick={() => fileInputRef.current?.click()}
                  className="text-cyan-400 hover:text-cyan-300 font-semibold underline underline-offset-2"
                >
                  browse files
                </button>
              </p>
              <p className="text-xs text-slate-400">
                Supports MP4, AVI, MOV, MKV &bull; High and low resolution footage &bull; Daytime & nighttime
              </p>
            </div>
          ) : (
            <div className="space-y-3 w-full max-w-md">
              <div className="p-3 rounded bg-slate-950/80 border border-slate-800 text-left font-mono text-xs">
                <div className="flex items-center justify-between text-slate-200 font-medium">
                  <span className="truncate pr-2">{selectedFile.name}</span>
                  <span className="text-cyan-400 shrink-0 font-semibold">{formatBytes(selectedFile.size)}</span>
                </div>
                <div className="mt-1 text-[11px] text-slate-400 flex justify-between">
                  <span>Type: {selectedFile.type || 'Video Stream'}</span>
                  <span>Ready for AI analysis</span>
                </div>
              </div>

              {!isUploading ? (
                <div className="flex justify-center gap-3">
                  <button
                    type="button"
                    onClick={() => fileInputRef.current?.click()}
                    className="px-3.5 py-1.5 rounded bg-slate-800 hover:bg-slate-700 text-slate-300 text-xs font-mono transition"
                  >
                    Choose Different File
                  </button>
                  <button
                    type="button"
                    onClick={handleStartUpload}
                    className="px-5 py-1.5 rounded bg-cyan-600 hover:bg-cyan-500 text-slate-950 font-semibold text-xs tracking-wider uppercase transition shadow flex items-center gap-2"
                  >
                    <span>Start Video Processing</span>
                    <ArrowRight className="w-3.5 h-3.5" />
                  </button>
                </div>
              ) : null}
            </div>
          )}
        </div>

        {/* Upload Progress Bar */}
        {isUploading && (
          <div className="mt-6 space-y-2 max-w-md mx-auto">
            <div className="flex justify-between text-xs font-mono">
              <span className="text-cyan-300 font-medium">Uploading video to server...</span>
              <span className="text-slate-300 font-bold">{uploadProgress}%</span>
            </div>
            <div className="w-full bg-slate-800 rounded-full h-2 overflow-hidden">
              <div
                className="bg-cyan-500 h-2 transition-all duration-200"
                style={{ width: `${uploadProgress}%` }}
              />
            </div>
            <p className="text-[11px] text-slate-400 text-left">
              Transferring file to secure surveillance storage. Processing job will initialize immediately upon completion.
            </p>
          </div>
        )}
      </div>

      {/* System Technical Specifications & Methodology Callout */}
      <div className="p-5 rounded bg-slate-900/60 border border-slate-800 space-y-4">
        <h3 className="text-xs font-semibold text-slate-300 uppercase font-mono tracking-wider flex items-center gap-2">
          <Info className="w-4 h-4 text-cyan-400" />
          <span>Processing Pipeline & Movement Logic</span>
        </h3>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4 text-xs text-slate-400">
          <div className="space-y-1.5 p-3 rounded bg-slate-950/40 border border-slate-800/60">
            <div className="font-mono text-slate-200 font-semibold flex items-center gap-1.5">
              <Film className="w-3.5 h-3.5 text-cyan-400" />
              <span>YOLO11 Detection</span>
            </div>
            <p className="text-[11px] leading-relaxed">
              Exclusively detects person class (ID 0). Filters out non-human motion such as vehicles, swaying trees, and animals.
            </p>
          </div>

          <div className="space-y-1.5 p-3 rounded bg-slate-950/40 border border-slate-800/60">
            <div className="font-mono text-slate-200 font-semibold flex items-center gap-1.5">
              <Layers className="w-3.5 h-3.5 text-cyan-400" />
              <span>ByteTrack Motion Filtering</span>
            </div>
            <p className="text-[11px] leading-relaxed">
              Tracks people across frames. Evaluates scale-invariant centroid displacement over temporal windows to filter out stationary people and bounding-box jitter.
            </p>
          </div>

          <div className="space-y-1.5 p-3 rounded bg-slate-950/40 border border-slate-800/60">
            <div className="font-mono text-slate-200 font-semibold flex items-center gap-1.5">
              <Clock className="w-3.5 h-3.5 text-cyan-400" />
              <span>Buffers & Timestamp OSD</span>
            </div>
            <p className="text-[11px] leading-relaxed">
              Expands every movement clip by 2 seconds before and after. Merges gaps &le; 3 seconds. Burns original CCTV recording timestamps directly onto output frames.
            </p>
          </div>
        </div>
      </div>
    </div>
  );
}

function formatBytes(bytes) {
  if (!bytes || bytes === 0) return '0 B';
  const k = 1024;
  const sizes = ['B', 'KB', 'MB', 'GB', 'TB'];
  const i = Math.floor(Math.log(bytes) / Math.log(k));
  return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
}
