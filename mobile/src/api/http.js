// Helper fetch dengan timeout + jenis error yang jelas.
// kind: 'network' (tidak ada koneksi), 'timeout', 'http' (server balas error), 'config'
export class ApiError extends Error {
  constructor(message, { status = 0, kind = 'http', code = null } = {}) {
    super(message);
    this.status = status;
    this.kind = kind;
    this.code = code; // kode galat akun bersama, misalnya LINK_REQUIRES_PASSWORD
  }
}

export async function fetchJson(url, { method = 'GET', headers = {}, body, timeoutMs = 10000 } = {}) {
  const ctrl = new AbortController();
  const timer = setTimeout(() => ctrl.abort(), timeoutMs);
  let res;
  try {
    res = await fetch(url, {
      method,
      headers: { Accept: 'application/json', ...(body ? { 'Content-Type': 'application/json' } : {}), ...headers },
      body: body ? JSON.stringify(body) : undefined,
      signal: ctrl.signal,
    });
  } catch (e) {
    if (e.name === 'AbortError') throw new ApiError('Server terlalu lama merespons', { kind: 'timeout' });
    throw new ApiError('Tidak bisa terhubung ke server', { kind: 'network' });
  } finally {
    clearTimeout(timer);
  }
  const data = await res.json().catch(() => null);
  if (!res.ok) {
    // Backend Healthify: {"detail": "..."}. Endpoint akun bersama: {"error": {"code", "message"}}
    const msg = typeof data?.detail === 'string' ? data.detail
      : typeof data?.error?.message === 'string' ? data.error.message
      : `Error ${res.status}`;
    throw new ApiError(msg, { status: res.status, kind: 'http', code: data?.error?.code ?? null });
  }
  return data;
}

// true kalau error karena koneksi (pakai data cache + banner offline)
export const isOffline = (e) => e?.kind === 'network' || e?.kind === 'timeout';
