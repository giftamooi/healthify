import { dateLabel, dayLong, dayShort, formatKm, hhmm, hoursLabel, levelPct, moodIndex, shortDate, stockPct } from '../src/utils/format';

describe('tanggal', () => {
  test('nama hari dari tanggal ISO', () => {
    expect(dayShort('2026-12-08')).toBe('Sel');
    expect(dayLong('2026-12-10')).toBe('Kamis');
  });
  test('label tanggal beranda', () => expect(dateLabel(new Date(2026, 11, 8))).toBe('Selasa, 8 Desember'));
  test('tanggal singkat dari ISO', () => expect(shortDate('2026-12-07T10:00:00.000Z')).toMatch(/^[78] Des$/));
  test('jam', () => expect(hhmm(new Date(2026, 11, 8, 18, 4))).toBe('18.04'));
});

describe('apotek', () => {
  test('jarak km memakai koma', () => {
    expect(formatKm(0.6)).toBe('0,6 km');
    expect(formatKm(1.25)).toBe('1,3 km');
    expect(formatKm(null)).toBe('');
  });
  test('jam buka OpenStreetMap diterjemahkan', () => {
    expect(hoursLabel({ open_24h: true })).toBe('Buka 24 jam');
    expect(hoursLabel({ opening_hours: 'Mo-Sa 08:00-22:00; Su off' })).toBe('Sen-Sab 08:00-22:00; Min tutup');
    expect(hoursLabel({ opening_hours: null })).toBeNull();
  });
});

describe('gamifikasi & kondisi', () => {
  test('progres level dalam persen', () => {
    expect(levelPct({ points: 120, level_start: 100, next_level_at: 150 })).toBe(40);
    expect(levelPct(null)).toBe(0);
  });
  test('index wajah mood 1-5', () => {
    expect(moodIndex(2.6)).toBe(2); // Biasa
    expect(moodIndex(1)).toBe(0);
    expect(moodIndex(null)).toBeNull();
  });
  test('bar stok penuh di 14 hari, minimal terlihat', () => {
    expect(stockPct(14)).toBe(100);
    expect(stockPct(3)).toBe(21);
    expect(stockPct(0)).toBe(4);
  });
});
