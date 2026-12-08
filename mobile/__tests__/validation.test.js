import {
  formatDays, hasErrors, stockDays, toNumber,
  validateCoords, validateLogin, validateMedicine, validateRegister, validateTeduhCode,
} from '../src/utils/validation';

describe('validateLogin', () => {
  test('email kosong ditolak', () => {
    expect(validateLogin({ email: '', password: 'demo12345' }).email).toBe('Email wajib diisi');
  });
  test('format email salah ditolak', () => {
    expect(validateLogin({ email: 'demo@', password: 'demo12345' }).email).toBe('Format email tidak valid');
  });
  test('password < 8 karakter ditolak', () => {
    expect(validateLogin({ email: 'demo@healthify.id', password: 'demo' }).password).toBe('Password minimal 8 karakter');
  });
  test('akun demo valid', () => {
    expect(hasErrors(validateLogin({ email: 'demo@healthify.id', password: 'demo12345' }))).toBe(false);
  });
});

describe('validateRegister', () => {
  test('konfirmasi password harus sama', () => {
    const e = validateRegister({ email: 'a@b.co', password: 'demo12345', confirm: 'demo1234' });
    expect(e.confirm).toBe('Password tidak sama');
  });
});

describe('validateMedicine', () => {
  const ok = { name: 'Salbutamol', dose: '1', perDay: 2, stock: '6' };
  test('data lengkap valid', () => expect(hasErrors(validateMedicine(ok))).toBe(false));
  test('nama wajib', () => expect(validateMedicine({ ...ok, name: ' ' }).name).toBeDefined());
  test('dosis harus > 0', () => expect(validateMedicine({ ...ok, dose: '0' }).dose).toBeDefined());
  test('frekuensi 1-12', () => expect(validateMedicine({ ...ok, perDay: 0 }).perDay).toBeDefined());
  test('stok tidak boleh negatif', () => expect(validateMedicine({ ...ok, stock: '-1' }).stock).toBeDefined());
  test('stok 0 boleh', () => expect(validateMedicine({ ...ok, stock: '0' }).stock).toBeUndefined());
  test('desimal pakai koma diterima', () => expect(validateMedicine({ ...ok, dose: '0,5' }).dose).toBeUndefined());
});

describe('validateCoords', () => {
  test('Bandung valid', () => expect(hasErrors(validateCoords('-6.89', '107.61'))).toBe(false));
  test('latitude di luar rentang', () => expect(validateCoords('95', '107').latitude).toBeDefined());
  test('kosong ditolak', () => expect(validateCoords('', '').longitude).toBeDefined());
});

describe('stockDays & formatDays', () => {
  test('6 unit, 1 dosis x 2/hari = 3 hari', () => expect(stockDays(6, 1, 2)).toBe(3));
  test('8 unit, 1 x 3/hari = 2,7 hari', () => expect(formatDays(stockDays(8, 1, 3))).toBe('2,7'));
  test('dosis 0 -> null', () => expect(stockDays(6, 0, 2)).toBeNull());
  test('null -> "-"', () => expect(formatDays(null)).toBe('-'));
  test('toNumber koma', () => expect(toNumber('1,5')).toBe(1.5));
});

describe('validateTeduhCode', () => {
  test('kosong ditolak', () => expect(validateTeduhCode('')).toBe('Tempel Kode Teduh dulu'));
  test('bukan UUID ditolak', () => expect(validateTeduhCode('abc-123')).toMatch(/tidak valid/));
  test('UUID valid diterima (spasi diabaikan)', () => expect(validateTeduhCode(' 3f2b8c1e-4a5d-4c8e-9b1a-2d3e4f5a6b7c ')).toBe(''));
});
