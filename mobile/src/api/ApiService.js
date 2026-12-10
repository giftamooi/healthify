import { fetchJson } from './http';

// Microservice Healthify di STB (lewat Cloudflare Tunnel).
// Teduh dan TidurKu dipanggil oleh server ini, jadi app tidak menyimpan API key kelompok lain.
export const BASE_URL = 'https://healthify.stei.site/api';

// Akun bersama: alamat dasar API Teduh dan TidurKu (sesuai dokumen kesepakatan)
export const PARTNERS = {
  teduh: { name: 'Teduh', baseUrl: 'https://teduh.stei.site/api' },
  tidurku: { name: 'TidurKu', baseUrl: 'https://nomtan.stei.fun/api' },
};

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
  linkTeduhLogin: (token, email, password) =>
    request('/integrations/teduh/login', { method: 'POST', body: { email, password }, token, timeoutMs: 25000 }),
  linkTeduhShared: (token) => request('/integrations/teduh/akun-bersama', { method: 'POST', token, timeoutMs: 20000 }),
  unlinkTeduh: (token) => request('/integrations/teduh', { method: 'DELETE', token }),
  // akun TidurKu pribadi (data tidur pengguna sendiri)
  linkTidurkuLogin: (token, email, password) =>
    request('/integrations/tidurku/login', { method: 'POST', body: { email, password }, token, timeoutMs: 25000 }),
  linkTidurkuShared: (token, password) =>
    request('/integrations/tidurku/akun-bersama', { method: 'POST', body: password ? { password } : {}, token, timeoutMs: 25000 }),
  unlinkTidurku: (token) => request('/integrations/tidurku', { method: 'DELETE', token }),
  // akun bersama (login bersama Teduh, Healthify, TidurKu)
  getFederation: (token) => request('/auth/federation', { token }),
  addConsent: (token, app) => request(`/auth/federation/consents/${app}`, { method: 'PUT', token }),
  removeConsent: (token, app) => request(`/auth/federation/consents/${app}`, { method: 'DELETE', token }),
  unlinkIdentity: (token, issuer) => request(`/auth/federation/link?${qs({ issuer })}`, { method: 'DELETE', token }),
  federationToken: (token, audience) => request('/auth/federation-token', { method: 'POST', body: { audience }, token }),
  // token jaminan dari Teduh/TidurKu -> token masuk Healthify
  federatedLogin: (assertion, password) =>
    request('/auth/federated', { method: 'POST', body: password ? { token: assertion, password } : { token: assertion } }),
  // lupa & ganti password
  forgotPassword: (email) => request('/auth/password/forgot', { method: 'POST', body: { email } }),
  resetPassword: (email, code, newPassword) =>
    request('/auth/password/reset', { method: 'POST', body: { email, code, new_password: newPassword } }),
  changePassword: (token, currentPassword, newPassword) =>
    request('/auth/password/change', { method: 'POST', token, body: { current_password: currentPassword, new_password: newPassword } }),
  requestEmailCode: (token) => request('/auth/email/verify/request', { method: 'POST', token }),
  verifyEmailCode: (token, code) => request('/auth/email/verify', { method: 'POST', body: { code }, token }),
  setPassword: (token, newPassword, currentPassword) =>
    request('/auth/password', {
      method: 'POST',
      token,
      body: currentPassword ? { new_password: newPassword, current_password: currentPassword } : { new_password: newPassword },
    }),
  // Kirim token jaminan Healthify ke server aplikasi tujuan (Teduh/TidurKu)
  openPartner: (app, assertion) =>
    fetchJson(`${PARTNERS[app].baseUrl}/auth/federated`, { method: 'POST', body: { token: assertion }, timeoutMs: 15000 }),
};

// Ambil token jaminan dari tautan, misalnya healthify://federated?token=... (atau exp://.../--/federated?token=... di Expo Go)
export function federatedTokenFromUrl(url) {
  if (!url || !/federated/.test(url)) return null;
  const m = url.match(/[?&]token=([^&#]+)/);
  return m ? decodeURIComponent(m[1]) : null;
}

// Backend menolak /readiness dan /pharmacies/nearby bila lokasi profil belum diisi
export const isIncompleteProfile = (e) =>
  e?.kind === 'http' && [400, 404, 409, 422].includes(e.status) && /profil|lokasi/i.test(e.message);
