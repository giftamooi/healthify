export const BASE_URL = 'https://healthify.stei.site/api';

async function request(path, { method = 'GET', body, token } = {}) {
  const headers = { 'Content-Type': 'application/json' };
  if (token) headers.Authorization = `Bearer ${token}`;

  let res;
  try {
    res = await fetch(`${BASE_URL}${path}`, {
      method,
      headers,
      body: body ? JSON.stringify(body) : undefined,
    });
  } catch (e) {
    throw new Error('Tidak bisa terhubung ke server');
  }

  const data = await res.json().catch(() => null);
  if (!res.ok) {
    const msg = typeof data?.detail === 'string' ? data.detail : `Error ${res.status}`;
    throw new Error(msg);
  }
  return data;
}

export const api = {
  login: (email, password) =>
    request('/auth/login', { method: 'POST', body: { email, password } }),
  register: (email, password) =>
    request('/auth/register', { method: 'POST', body: { email, password } }),
  getReadiness: (token) => request('/readiness', { token }),
  getMedicines: (token) => request('/medicines', { token }),
  addMedicine: (token, med) => request('/medicines', { method: 'POST', body: med, token }),
  getProfile: (token) => request('/profile', { token }),
  updateProfile: (token, profile) => request('/profile', { method: 'PUT', body: profile, token }),
};