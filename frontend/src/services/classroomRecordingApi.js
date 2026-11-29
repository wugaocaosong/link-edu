import { api } from './api';

export async function uploadClassroomRecording(sessionId, blob, metadata, onProgress) {
  const form = new FormData();
  form.append('file', blob, metadata.filename || 'classroom.webm');
  form.append('metadata', JSON.stringify({durationMs:metadata.durationMs,segments:metadata.segments}));
  const {data} = await api.post(`/classroom/sessions/${sessionId}/recording`, form,
    {timeout:600000,skipBusy:true,onUploadProgress:onProgress});
  return data;
}

export async function fetchClassroomRecording(sessionId) {
  try {
    const {data} = await api.get(`/classroom/sessions/${sessionId}/recording`, {skipBusy:true});
    return data;
  } catch (error) {
    if (error.response?.status === 404) return null;
    throw error;
  }
}
