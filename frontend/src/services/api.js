const API_BASE = '/api';

export async function fetchDashboardStats() {
  const res = await fetch(`${API_BASE}/dashboard/stats/`);
  if (!res.ok) throw new Error('Failed to fetch dashboard statistics');
  return res.json();
}

export async function fetchVideos() {
  const res = await fetch(`${API_BASE}/videos/`);
  if (!res.ok) throw new Error('Failed to fetch videos');
  return res.json();
}

export async function fetchVideoDetails(videoId) {
  const res = await fetch(`${API_BASE}/videos/${videoId}/`);
  if (!res.ok) throw new Error('Failed to fetch video details');
  return res.json();
}

export async function fetchVideoEvents(videoId) {
  const res = await fetch(`${API_BASE}/videos/${videoId}/events/`);
  if (!res.ok) throw new Error('Failed to fetch movement events');
  return res.json();
}

export async function startVideoProcessing(videoId) {
  const res = await fetch(`${API_BASE}/videos/${videoId}/process/`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
  });
  if (!res.ok) throw new Error('Failed to start video processing');
  return res.json();
}

export async function deleteVideo(videoId) {
  const res = await fetch(`${API_BASE}/videos/${videoId}/`, {
    method: 'DELETE',
  });
  if (!res.ok) throw new Error('Failed to delete video');
  return true;
}

export function uploadVideoWithProgress(file, onProgress) {
  return new Promise((resolve, reject) => {
    const xhr = new XMLHttpRequest();
    const formData = new FormData();
    formData.append('file', file);
    formData.append('auto_process', 'true');

    xhr.upload.addEventListener('progress', (e) => {
      if (e.lengthComputable && onProgress) {
        const percent = Math.round((e.loaded / e.total) * 100);
        onProgress(percent);
      }
    });

    xhr.addEventListener('load', () => {
      if (xhr.status >= 200 && xhr.status < 300) {
        try {
          const data = JSON.parse(xhr.responseText);
          resolve(data);
        } catch (err) {
          reject(new Error('Invalid JSON response from server'));
        }
      } else {
        try {
          const errData = JSON.parse(xhr.responseText);
          reject(new Error(errData.error || `Upload failed with status ${xhr.status}`));
        } catch (_) {
          reject(new Error(`Upload failed with status ${xhr.status}`));
        }
      }
    });

    xhr.addEventListener('error', () => {
      reject(new Error('Network error during file upload'));
    });

    xhr.addEventListener('abort', () => {
      reject(new Error('Upload aborted'));
    });

    xhr.open('POST', `${API_BASE}/videos/upload/`);
    xhr.send(formData);
  });
}
