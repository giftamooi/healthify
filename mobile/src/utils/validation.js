// Fungsi murni (tanpa React) supaya mudah diuji dengan Jest.

const EMAIL_RE = /^\S+@\S+\.\S+$/;

export function validateLogin({ email, password }) {
  const e = {};
  if (!email || !email.trim()) e.email = 'Email wajib diisi';
  else if (!EMAIL_RE.test(email.trim())) e.email = 'Format email tidak valid';
  if (!password) e.password = 'Password wajib diisi';
  else if (password.length < 8) e.password = 'Password minimal 8 karakter';
  return e;
}

export function validateRegister({ email, password, confirm }) {
  const e = validateLogin({ email, password });
  if (!confirm) e.confirm = 'Ulangi password';
  else if (confirm !== password) e.confirm = 'Password tidak sama';
  return e;
}

// Terima koma atau titik sebagai desimal ("0,5" -> 0.5)
export const toNumber = (v) => {
  if (v === null || v === undefined || String(v).trim() === '') return NaN;
  return Number(String(v).replace(',', '.'));
};

export function validateMedicine({ name, dose, perDay, stock }) {
  const e = {};
  if (!name || !name.trim()) e.name = 'Nama obat wajib diisi';
  const d = toNumber(dose);
  if (!(d > 0)) e.dose = 'Dosis harus lebih dari 0';
  const p = Number(perDay);
  if (!Number.isInteger(p) || p < 1 || p > 12) e.perDay = 'Antara 1 sampai 12 kali sehari';
  const st = toNumber(stock);
  if (Number.isNaN(st)) e.stock = 'Stok wajib diisi';
  else if (st < 0) e.stock = 'Stok tidak boleh negatif';
  return e;
}

export function validateCoords(lat, lon) {
  const e = {};
  const la = toNumber(lat);
  const lo = toNumber(lon);
  if (Number.isNaN(la) || la < -90 || la > 90) e.latitude = 'Latitude antara -90 dan 90';
  if (Number.isNaN(lo) || lo < -180 || lo > 180) e.longitude = 'Longitude antara -180 dan 180';
  return e;
}

export const hasErrors = (e) => Object.keys(e).length > 0;

// Berapa hari stok cukup: stok / (dosis x frekuensi)
export function stockDays(stock, dose, perDay) {
  const st = toNumber(stock);
  const perDayUse = toNumber(dose) * Number(perDay);
  if (Number.isNaN(st) || !(perDayUse > 0)) return null;
  return st / perDayUse;
}

// 2.666 -> "2,7"; 14 -> "14"
export function formatDays(n) {
  if (n === null || n === undefined || Number.isNaN(n)) return '-';
  const r = Math.round(n * 10) / 10;
  return Number.isInteger(r) ? String(r) : String(r).replace('.', ',');
}

// Kode Teduh berbentuk UUID, contoh 3f2b8c1e-4a5d-4c8e-9b1a-2d3e4f5a6b7c
const UUID_RE = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;
export function validateTeduhCode(code) {
  const c = (code || '').trim();
  if (!c) return 'Tempel Kode Teduh dulu';
  if (!UUID_RE.test(c)) return 'Kode Teduh tidak valid. Salin ulang dari aplikasi Teduh';
  return '';
}
