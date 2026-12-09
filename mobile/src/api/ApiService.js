import { fetchJson } from './http';

// Microservice Healthify di STB (lewat Cloudflare Tunnel).
// Teduh dan TidurKu dipanggil oleh server ini, jadi app tidak menyimpan API key kelompok lain.
export const BASE_URL = 'https://healthify.stei.site/api';

function request(path, { method = 'GET', body, token, timeoutMs = 12000 } = {}) {
  const headers = token ? { Authorization: `Bearer ${token}` } : {};
  return fetchJson(`${BASE_URL}${path}`, { method, body, headers, timeoutMs });
}

const qs = (params) =>
  Object.entries(params)
    .filter(([, v]) => v !== undefined && v !== null)
    .map(([k, v]) => `${k}=${encodeURIComponent(v)}`)
    .join('&');

export const api = {
  // auth
  login: (email, password) => request('/auth/login', { method: 'POST', body: { email, password } }),
  register: (email, password) => request('/auth/register', { method: 'POST', body: { email, password } }),
  // profil
  getProfile: (token) => request('/profile', { token }),
  updateProfile: (token, profile) => request('/profile', { method: 'PUT', body: profile, token }),
  // obat
  getMedicines: (token) => request('/medicines', { token }),
  addMedicine: (token, med) => request('/medicines', { method: 'POST', body: med, token }),
  // PATCH: kirim isian yang berubah saja (stok, dosis, jadwal, kategori). Nama tidak bisa diubah.
  updateMedicine: (token, id, changes) => request(`/medicines/${id}`, { method: 'PATCH', body: changes, token }),
  deleteMedicine: (token, id) => request(`/medicines/${id}`, { method: 'DELETE', token }),
  // confirm=true dipakai setelah server membalas 428 (jarak minum terlalu dekat)
  logIntake: (token, id, confirm = false) =>
    request(`/medicines/${id}/intakes${confirm ? '?confirm=true' : ''}`, { method: 'POST', token }),
  undoIntake: (token, id) => request(`/medicines/${id}/intakes/last`, { method: 'DELETE', token }),
  searchMedicineCatalog: (token, q) => request(`/medicine-catalog?${qs({ q, limit: 6 })}`, { token }),
  // risiko
  getReadiness: (token) => request('/readiness', { token }),
  // misi
  getQuests: (token) => request('/quests/today', { token }),
  getProgress: (token) => request('/progress', { token }),
  // apotek (OpenStreetMap lewat server; bisa lambat, jadi timeout lebih panjang)
  getNearbyPharmacies: (token, radiusM = 3000) =>
    request(`/pharmacies/nearby?${qs({ radius_m: radiusM })}`, { token, timeoutMs: 30000 }),
  getFavorites: (token) => request('/pharmacies/favorites', { token }),
  addFavorite: (token, p) =>
    request('/pharmacies/favorites', {
      method: 'POST',
      token,
      body: { id: p.id, name: p.name, latitude: p.latitude, longitude: p.longitude, address: p.address, opening_hours: p.opening_hours },
    }),
  removeFavorite: (token, id) => request(`/pharmacies/favorites/${encodeURIComponent(id)}`, { method: 'DELETE', token }),
  // kondisi (Teduh + TidurKu)
  getWellbeing: (token) => request('/wellbeing', { token, timeoutMs: 25000 }),
  getIntegrations: (token) => request('/integrations', { token }),
  linkTeduh: (token, code) => request('/integrations/teduh', { method: 'PUT', body: { code }, token, timeoutMs: 20000 }),
  unlinkTeduh: (token) => request('/integrations/teduh', { method: 'DELETE', token }),
};

// Backend menolak /readiness dan /pharmacies/nearby bila lokasi profil belum diisi
export const isIncompleteProfile = (e) =>
  e?.kind === 'http' && [400, 404, 409, 422].includes(e.status) && /profil|lokasi/i.test(e.message);
