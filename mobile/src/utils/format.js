// Fungsi format tampilan (murni, diuji dengan Jest).
const HARI = ['Min', 'Sen', 'Sel', 'Rab', 'Kam', 'Jum', 'Sab'];
const HARI_PANJANG = ['Minggu', 'Senin', 'Selasa', 'Rabu', 'Kamis', 'Jumat', 'Sabtu'];
const BULAN = ['Januari', 'Februari', 'Maret', 'April', 'Mei', 'Juni', 'Juli', 'Agustus', 'September', 'Oktober', 'November', 'Desember'];

const parseDate = (iso) => {
  const [y, m, d] = iso.split('-').map(Number);
  return new Date(y, m - 1, d);
};

// "2026-12-08" -> "Sel"
export const dayShort = (iso) => HARI[parseDate(iso).getDay()];
// "2026-12-10" -> "Kamis"
export const dayLong = (iso) => HARI_PANJANG[parseDate(iso).getDay()];
// Date -> "Selasa, 8 Desember"
export const dateLabel = (d = new Date()) => `${HARI_PANJANG[d.getDay()]}, ${d.getDate()} ${BULAN[d.getMonth()]}`;
// "2026-12-07T10:00:00.000Z" -> "7 Des"
export const shortDate = (iso) => {
  if (!iso) return null;
  const d = new Date(iso);
  return Number.isNaN(d.getTime()) ? null : `${d.getDate()} ${BULAN[d.getMonth()].slice(0, 3)}`;
};
// Date -> "18.40"
export const hhmm = (d) => (d ? `${String(d.getHours()).padStart(2, '0')}.${String(d.getMinutes()).padStart(2, '0')}` : '');

// 1.25 -> "1,3 km"; 0.6 -> "0,6 km"
export const formatKm = (km) => (km == null ? '' : `${String(Math.round(km * 10) / 10).replace('.', ',')} km`);

// Teks jam buka dari data OpenStreetMap
export function hoursLabel(p) {
  if (p.open_24h) return 'Buka 24 jam';
  if (!p.opening_hours) return null;
  return p.opening_hours
    .replace(/Mo/g, 'Sen').replace(/Tu/g, 'Sel').replace(/We/g, 'Rab').replace(/Th/g, 'Kam')
    .replace(/Fr/g, 'Jum').replace(/Sa/g, 'Sab').replace(/Su/g, 'Min').replace(/PH/g, 'Libur')
    .replace(/off/g, 'tutup');
}

// Rata-rata mood 1-5 -> index wajah 0-4
export const moodIndex = (avg) => (avg == null ? null : Math.max(1, Math.min(5, Math.round(avg))) - 1);

// Progres level 0-100 (%)
export function levelPct(p) {
  if (!p) return 0;
  const span = p.next_level_at - p.level_start;
  return span > 0 ? Math.max(0, Math.min(100, Math.round(((p.points - p.level_start) / span) * 100))) : 0;
}

// Persentase bar stok obat (penuh = 14 hari)
export const stockPct = (days) => (days == null ? 0 : Math.max(4, Math.min(100, Math.round((days / 14) * 100))));
