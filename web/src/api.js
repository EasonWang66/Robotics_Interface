const API_ROOT = import.meta.env.VITE_API_ROOT || '';

export async function api(path, options = {}) {
  const response = await fetch(`${API_ROOT}${path}`, {
    headers: { 'Content-Type': 'application/json', ...(options.headers || {}) },
    ...options,
  });
  const payload = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(payload.error || `Request failed (${response.status})`);
  return payload;
}

export const sessionPath = (participant, domain) =>
  `/api/participants/${encodeURIComponent(participant)}/domains/${encodeURIComponent(domain)}`;
