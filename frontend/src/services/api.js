export const base = (import.meta.env.VITE_API_BASE_URL || '/api/v1').replace(/\/$/, '');

export class ApiError extends Error {
  constructor(message, status, fields = {}) {
    super(message);
    this.status = status;
    this.fields = fields;
  }
}

export async function api(path, { method = 'GET', body } = {}) {
  if (import.meta.env.VITE_BACKEND_PENDING) {
    if (path === '/auth/me') return null;
    throw new ApiError('Accounts and AI are not available yet. Backend setup is in progress.', 503);
  }
  const controller = new AbortController();
  const generation = /\/(recommendations|similarity|innovation|ideas|plan|roadmap|assistant|documents)$/.test(path);
  const timeout = generation ? 375000 : path.endsWith('/research') ? 24000 : 15000;
  const timer = setTimeout(() => controller.abort(), timeout);
  try {
    const response = await fetch(base + path, {
      method, credentials: 'include', signal: controller.signal,
      headers: { ...(body !== undefined ? { 'Content-Type': 'application/json' } : {}),
        ...(method !== 'GET' ? { 'X-ProjectPath-Request': '1' } : {}) },
      ...(body !== undefined ? { body: JSON.stringify(body) } : {})
    });
    if (response.status === 204) return null;
    let data;
    try { data = await response.json(); } catch { throw new ApiError('The server returned an unexpected response. Try again.', response.status); }
    if (!response.ok) {
      if (response.status === 401 && !path.startsWith('/auth/')) window.dispatchEvent(new Event('session-expired'));
      throw new ApiError(data.message || 'Something went wrong. Please try again.', response.status, data.fields);
    }
    return data;
  } catch (error) {
    if (error instanceof ApiError) throw error;
    throw new ApiError(error.name === 'AbortError' ? 'The request timed out. Please try again.' : 'Unable to reach origo. Check your connection and try again.', 0);
  } finally { clearTimeout(timer); }
}
