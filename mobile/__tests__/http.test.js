import { ApiError, isOffline } from '../src/api/http';
import { isIncompleteProfile } from '../src/api/ApiService';

describe('penanganan galat API', () => {
  test('network & timeout dianggap offline', () => {
    expect(isOffline(new ApiError('x', { kind: 'network' }))).toBe(true);
    expect(isOffline(new ApiError('x', { kind: 'timeout' }))).toBe(true);
    expect(isOffline(new ApiError('x', { kind: 'http', status: 503 }))).toBe(false);
  });
  test('deteksi profil belum lengkap dari pesan backend', () => {
    expect(isIncompleteProfile(new ApiError('Lengkapi profil (lokasi) dulu lewat PUT /api/profile', { status: 400 }))).toBe(true);
    expect(isIncompleteProfile(new ApiError('Data cuaca sementara tidak tersedia', { status: 503 }))).toBe(false);
  });
});

describe('fetchJson', () => {
  afterEach(() => { global.fetch = undefined; });

  test('balasan galat memakai pesan "detail" dari backend', async () => {
    global.fetch = jest.fn().mockResolvedValue({ ok: false, status: 401, json: async () => ({ detail: 'Email atau password salah' }) });
    const { fetchJson } = require('../src/api/http');
    await expect(fetchJson('https://x/api/auth/login')).rejects.toMatchObject({ message: 'Email atau password salah', status: 401, kind: 'http' });
  });

  test('tanpa koneksi -> kind network', async () => {
    global.fetch = jest.fn().mockRejectedValue(new TypeError('Network request failed'));
    const { fetchJson } = require('../src/api/http');
    await expect(fetchJson('https://x/api/health')).rejects.toMatchObject({ kind: 'network' });
  });
});
