// Design tokens "Kebun Kapsi": sama dengan canvas Healthify App Redesign
export const colors = {
  primary: '#2E7D5B',
  primaryDark: '#1F5C42', // bayangan bawah tombol
  leaf: '#58B368',
  mint: '#E3F2D9',
  meadow: '#CFE8BE',
  hill: '#B6DDA0',
  bg: '#EEF7E8',
  card: '#FFFFFF',
  line: '#DCEBD3',
  inputBorder: '#D5E6CB',
  ink: '#1D2B22',
  muted: '#55675C',
  red: '#C0392B',
  redDark: '#8E2A1F',
  redTint: '#FCE7E3',
  amber: '#E6A100',
  amberText: '#8A5F00',
  amberTint: '#FFF3D1',
  sun: '#F6C94C',
  flame: '#F08A3C',
  blue: '#2F6FB0',
  blueTint: '#E2EEFA',
  purple: '#5B4BA8',
  purpleBar: '#7A68C9',
  purpleTint: '#ECE8F8',
  outline: '#1F4D36', // garis maskot Kapsi
  blush: '#F4A3A0',
  skeleton: '#DFEBD7',
  white: '#FFFFFF',
};

// Font Nunito (dimuat di App.js). Di Android jangan pakai fontWeight bersama fontFamily kustom.
export const font = {
  semibold: 'Nunito_600SemiBold',
  bold: 'Nunito_700Bold',
  xbold: 'Nunito_800ExtraBold',
  black: 'Nunito_900Black',
};

export const radius = { card: 22, button: 16, input: 16, chip: 20 };

export const text = {
  h1: { fontFamily: font.black, fontSize: 28, lineHeight: 34, color: colors.ink },
  title: { fontFamily: font.black, fontSize: 21, lineHeight: 26, color: colors.ink },
  h2: { fontFamily: font.black, fontSize: 17, color: colors.ink },
  body: { fontFamily: font.bold, fontSize: 15, lineHeight: 21, color: colors.ink },
  sub: { fontFamily: font.semibold, fontSize: 15, lineHeight: 21, color: colors.muted },
  label: { fontFamily: font.xbold, fontSize: 14, color: colors.ink },
  help: { fontFamily: font.semibold, fontSize: 13, color: colors.muted },
  error: { fontFamily: font.bold, fontSize: 13, color: colors.red },
};

// Warna per level risiko dari GET /api/readiness + pose Kapsi
export const LEVEL = {
  rendah: { label: 'Risiko rendah', color: colors.primary, text: colors.primary, tint: colors.mint, pose: 'cheer' },
  sedang: { label: 'Risiko sedang', color: colors.amber, text: colors.amberText, tint: colors.amberTint, pose: 'wave' },
  tinggi: { label: 'Risiko tinggi', color: colors.red, text: colors.red, tint: colors.redTint, pose: 'umbrella' },
};
export const levelStyle = (level) => LEVEL[level] || LEVEL.sedang;

export const LOW_STOCK_DAYS = 7;
