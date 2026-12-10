// Komponen dasar gaya "Kebun Kapsi": kartu & tombol tebal dengan bayangan bawah.
import { useEffect, useRef, useState } from 'react';
import { ActivityIndicator, Animated, Pressable, Text, TextInput, View, StyleSheet } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import { Feather, MaterialCommunityIcons } from '@expo/vector-icons';
import Kapsi from './Kapsi';
import { colors, font, radius, text } from '../theme';

const MCI = new Set(['pill', 'fire', 'leaf', 'star', 'star-outline', 'lungs', 'flower-outline']);

export function Icon({ name, size = 20, color = colors.ink }) {
  if (MCI.has(name)) return <MaterialCommunityIcons name={name} size={size} color={color} />;
  return <Feather name={name} size={size} color={color} />;
}

export function Screen({ children, style, edges = ['top'] }) {
  return <SafeAreaView edges={edges} style={[{ flex: 1, backgroundColor: colors.bg }, style]}>{children}</SafeAreaView>;
}

export function Header({ title, subtitle, onBack, right }) {
  return (
    <View style={st.header}>
      <View style={{ flex: 1 }}>
        {onBack ? (
          <Pressable onPress={onBack} accessibilityRole="button" accessibilityLabel="Kembali" hitSlop={8} style={st.back}>
            <Icon name="chevron-left" size={22} />
          </Pressable>
        ) : null}
        <Text style={text.h1} accessibilityRole="header">{title}</Text>
        {subtitle ? <Text style={[text.sub, { marginTop: 2 }]}>{subtitle}</Text> : null}
      </View>
      {right}
    </View>
  );
}

const BTN = {
  primary: { bg: colors.primary, edge: colors.primaryDark, fg: colors.white, border: colors.primary },
  secondary: { bg: colors.white, edge: '#CFE3C4', fg: colors.primary, border: '#CFE3C4' },
  danger: { bg: colors.red, edge: colors.redDark, fg: colors.white, border: colors.red },
  dangerOutline: { bg: colors.white, edge: '#F2CFC8', fg: colors.red, border: '#F2CFC8' },
};

export function Button({ title, onPress, icon, loading, disabled, variant = 'primary', style, height = 54 }) {
  const v = BTN[variant];
  return (
    <Pressable
      onPress={onPress}
      disabled={disabled || loading}
      accessibilityRole="button"
      accessibilityState={{ disabled: !!(disabled || loading) }}
      style={({ pressed }) => [
        st.btn,
        { height, backgroundColor: v.bg, borderColor: v.border, borderBottomColor: v.edge },
        variant !== 'primary' && variant !== 'danger' && { borderWidth: 2 },
        pressed && { borderBottomWidth: 1, transform: [{ translateY: 2 }] },
        (disabled || loading) && { opacity: 0.6 },
        style,
      ]}
    >
      {loading ? <ActivityIndicator color={v.fg} /> : (
        <>
          {icon ? <Icon name={icon} size={19} color={v.fg} /> : null}
          <Text style={[st.btnText, { color: v.fg }]}>{title}</Text>
        </>
      )}
    </Pressable>
  );
}

export function TextField({ label, error, help, style, secureTextEntry, ...props }) {
  // Kolom password punya tombol mata untuk menampilkan/menyembunyikan isinya
  const [shown, setShown] = useState(false);
  return (
    <View style={[{ gap: 6 }, style]}>
      <Text style={text.label}>{label}</Text>
      <View style={{ justifyContent: 'center' }}>
        <TextInput
          placeholderTextColor="#8A9A92"
          accessibilityLabel={label}
          style={[st.input, secureTextEntry && { paddingRight: 52 }, error && { borderColor: colors.red, backgroundColor: '#FFF8F6' }]}
          secureTextEntry={secureTextEntry && !shown}
          {...(secureTextEntry ? { autoCapitalize: 'none', autoCorrect: false } : null)}
          {...props}
        />
        {secureTextEntry ? (
          <Pressable onPress={() => setShown((v) => !v)} hitSlop={8} accessibilityRole="button"
            accessibilityLabel={shown ? 'Sembunyikan password' : 'Tampilkan password'}
            style={{ position: 'absolute', right: 6, width: 42, height: 42, alignItems: 'center', justifyContent: 'center' }}>
            <Icon name={shown ? 'eye-off' : 'eye'} size={20} color={colors.muted} />
          </Pressable>
        ) : null}
      </View>
      {error ? <Text style={text.error}>{error}</Text> : help ? <Text style={text.help}>{help}</Text> : null}
    </View>
  );
}

export function Card({ children, style }) {
  return <View style={[st.card, style]}>{children}</View>;
}

export function Chip({ label, selected, onPress, icon }) {
  const fg = selected ? colors.white : colors.ink;
  return (
    <Pressable onPress={onPress} accessibilityRole="button" accessibilityState={{ selected: !!selected }}
      style={[st.chip, selected && st.chipOn]}>
      {icon ? <Icon name={icon} size={15} color={fg} /> : null}
      <Text style={[st.chipText, { color: fg }]}>{label}</Text>
    </Pressable>
  );
}

export function IconTile({ name, size = 44, bg = colors.mint, fg = colors.primary }) {
  return (
    <View style={{ width: size, height: size, borderRadius: 14, backgroundColor: bg, alignItems: 'center', justifyContent: 'center' }}>
      <Icon name={name} size={Math.round(size * 0.5)} color={fg} />
    </View>
  );
}

// Pil statistik di atas: beruntun & poin daun
export function StatPill({ icon, iconColor, value, label }) {
  return (
    <View style={st.pill} accessibilityLabel={label}>
      <Icon name={icon} size={18} color={iconColor} />
      <Text style={{ fontFamily: font.black, fontSize: 15, color: colors.ink }}>{value}</Text>
    </View>
  );
}

export function Points({ value, size = 14 }) {
  return (
    <View style={{ flexDirection: 'row', alignItems: 'center', gap: 2 }}>
      <Text style={{ fontFamily: font.black, fontSize: size, color: colors.primary }}>+{value}</Text>
      <Icon name="leaf" size={size} color={colors.leaf} />
    </View>
  );
}

export function ProgressBar({ pct, color = colors.leaf, track = '#EDF3E8', height = 10 }) {
  return (
    <View style={{ flex: 1, height, borderRadius: height / 2, backgroundColor: track, overflow: 'hidden' }}>
      <View style={{ width: `${pct}%`, height, borderRadius: height / 2, backgroundColor: color }} />
    </View>
  );
}

export function Speech({ children }) {
  return (
    <View style={st.speech}>
      <View style={st.speechTail} />
      <Text style={{ fontFamily: font.bold, fontSize: 15, lineHeight: 21, color: colors.ink }}>{children}</Text>
    </View>
  );
}

export function KapsiTip({ text: t, pose = 'wave', size = 72 }) {
  return (
    <View style={{ flexDirection: 'row', alignItems: 'center', gap: 10 }}>
      <Kapsi size={size} pose={pose} />
      <Speech>{t}</Speech>
    </View>
  );
}

// Kartu keadaan besar (kosong, error, belum terhubung) dengan Kapsi
export function StateCard({ pose = 'sad', title, message, actionLabel, actionIcon, onAction, linkLabel, onLink, kapsiSize = 130 }) {
  return (
    <Card style={{ padding: 20, paddingBottom: 22, alignItems: 'center', gap: 10 }}>
      <Kapsi size={kapsiSize} pose={pose} />
      <Text style={[text.title, { textAlign: 'center' }]}>{title}</Text>
      {message ? <Text style={[text.sub, { textAlign: 'center' }]}>{message}</Text> : null}
      {actionLabel ? <Button title={actionLabel} icon={actionIcon} onPress={onAction} style={{ alignSelf: 'stretch', marginTop: 6 }} /> : null}
      {linkLabel ? (
        <Text onPress={onLink} accessibilityRole="link" style={{ fontFamily: font.xbold, fontSize: 15, color: colors.primary, padding: 6 }}>{linkLabel}</Text>
      ) : null}
    </Card>
  );
}

export function Banner({ icon = 'wifi-off', message, tone = 'dark' }) {
  const bg = tone === 'amber' ? colors.amberTint : colors.ink;
  const fg = tone === 'amber' ? colors.amberText : colors.white;
  return (
    <View accessibilityRole="alert" style={[st.banner, { backgroundColor: bg }]}>
      <Icon name={icon} size={18} color={fg} />
      <Text style={{ flex: 1, fontFamily: font.bold, fontSize: 14, color: fg }}>{message}</Text>
    </View>
  );
}

// Pesan sukses melayang; points > 0 menampilkan "+10 daun"
// actionLabel + onAction: tombol kecil di toast, contoh "Batalkan" setelah catat minum obat
export function Toast({ message, points, onHide, bottom = 20, actionLabel, onAction, duration }) {
  const opacity = useRef(new Animated.Value(0)).current;
  useEffect(() => {
    if (!message) return undefined;
    Animated.timing(opacity, { toValue: 1, duration: 180, useNativeDriver: true }).start();
    const t = setTimeout(() => {
      Animated.timing(opacity, { toValue: 0, duration: 180, useNativeDriver: true }).start(() => onHide?.());
    }, duration ?? (actionLabel ? 6000 : 2600));
    return () => clearTimeout(t);
  }, [message]);
  if (!message) return null;
  return (
    <Animated.View accessibilityLiveRegion="polite" style={[st.toast, { opacity, bottom }]}>
      <Icon name="check-circle" size={22} color="#7FD1A8" />
      <Text style={{ flex: 1, fontFamily: font.xbold, fontSize: 15, color: colors.white }}>{message}</Text>
      {points ? (
        <View style={{ flexDirection: 'row', alignItems: 'center', gap: 3 }}>
          <Text style={{ fontFamily: font.black, fontSize: 15, color: colors.sun }}>+{points}</Text>
          <Icon name="leaf" size={16} color={colors.sun} />
        </View>
      ) : null}
      {actionLabel ? (
        <Pressable onPress={onAction} accessibilityRole="button" accessibilityLabel={actionLabel} hitSlop={8}
          style={{ paddingHorizontal: 10, paddingVertical: 6, borderRadius: 10, backgroundColor: 'rgba(255,255,255,0.15)' }}>
          <Text style={{ fontFamily: font.black, fontSize: 14, color: colors.sun }}>{actionLabel}</Text>
        </Pressable>
      ) : null}
    </Animated.View>
  );
}

export function Skeleton({ width = '100%', height = 12, r = 10, style }) {
  return <View style={[{ width, height, borderRadius: r, backgroundColor: colors.skeleton }, style]} />;
}

export const VULNS = [
  { value: 'asma', label: 'Asma', icon: 'wind' },
  { value: 'alergi', label: 'Alergi', icon: 'flower-outline' },
  { value: 'ispa', label: 'ISPA', icon: 'lungs' },
  { value: 'flu', label: 'Flu', icon: 'thermometer' },
];

// Ubin kerentanan 2x2 (layar setup)
export function VulnerabilityTiles({ value, onChange }) {
  const toggle = (v) => onChange(value.includes(v) ? value.filter((x) => x !== v) : [...value, v]);
  return (
    <View style={{ flexDirection: 'row', flexWrap: 'wrap', gap: 10 }}>
      {VULNS.map((o) => {
        const on = value.includes(o.value);
        return (
          <Pressable key={o.value} onPress={() => toggle(o.value)} accessibilityRole="checkbox" accessibilityState={{ checked: on }}
            style={[st.tile, on && st.tileOn]}>
            <Icon name={o.icon} size={22} color={on ? colors.primaryDark : colors.muted} />
            <Text style={{ flex: 1, fontFamily: font.black, fontSize: 16, color: on ? colors.primaryDark : colors.ink }}>{o.label}</Text>
            {on ? (
              <View style={st.tick}><Icon name="check" size={14} color={colors.white} /></View>
            ) : null}
          </Pressable>
        );
      })}
    </View>
  );
}

// Tombol centang ala checklist (misi)
export function CheckButton({ done, onPress, label, arrow }) {
  return (
    <Pressable onPress={done ? undefined : onPress} accessibilityRole="button" accessibilityLabel={label}
      accessibilityState={{ checked: !!done }}
      style={({ pressed }) => [st.chk, done && st.chkDone, pressed && !done && { transform: [{ translateY: 2 }], borderBottomWidth: 1 }]}>
      <Icon name={done ? 'check' : arrow ? 'chevron-right' : 'check'} size={22} color={done ? colors.white : arrow ? colors.primary : '#B9C9B0'} />
    </Pressable>
  );
}

const st = StyleSheet.create({
  header: { paddingHorizontal: 20, paddingTop: 12, paddingBottom: 12, flexDirection: 'row', alignItems: 'flex-end', gap: 12 },
  back: { width: 44, height: 44, marginLeft: -6, marginBottom: 6, borderRadius: 14, backgroundColor: colors.white, borderWidth: 1.5, borderColor: colors.line, alignItems: 'center', justifyContent: 'center' },
  btn: { borderRadius: radius.button, borderBottomWidth: 4, flexDirection: 'row', alignItems: 'center', justifyContent: 'center', gap: 8, paddingHorizontal: 20 },
  btnText: { fontFamily: font.xbold, fontSize: 17 },
  input: { height: 52, borderWidth: 2, borderColor: colors.inputBorder, borderRadius: radius.input, backgroundColor: colors.white, paddingHorizontal: 16, fontSize: 16, fontFamily: font.semibold, color: colors.ink },
  card: { backgroundColor: colors.card, borderWidth: 1.5, borderColor: colors.line, borderBottomWidth: 4, borderRadius: radius.card },
  chip: { height: 40, paddingHorizontal: 16, borderRadius: 20, borderWidth: 2, borderColor: colors.inputBorder, backgroundColor: colors.white, flexDirection: 'row', alignItems: 'center', gap: 6 },
  chipOn: { backgroundColor: colors.primary, borderColor: colors.primary, borderBottomColor: colors.primaryDark, borderBottomWidth: 4 },
  chipText: { fontFamily: font.xbold, fontSize: 14 },
  pill: { height: 34, paddingHorizontal: 12, borderRadius: 17, backgroundColor: colors.white, borderWidth: 1.5, borderColor: colors.line, flexDirection: 'row', alignItems: 'center', gap: 6 },
  speech: { flex: 1, backgroundColor: colors.white, borderWidth: 1.5, borderColor: colors.line, borderRadius: 18, paddingVertical: 12, paddingHorizontal: 14 },
  speechTail: { position: 'absolute', left: -7, top: 20, width: 12, height: 12, backgroundColor: colors.white, borderLeftWidth: 1.5, borderBottomWidth: 1.5, borderColor: colors.line, transform: [{ rotate: '45deg' }] },
  banner: { marginHorizontal: 20, marginBottom: 10, padding: 12, borderRadius: 14, flexDirection: 'row', alignItems: 'center', gap: 10 },
  toast: { position: 'absolute', left: 20, right: 20, padding: 14, borderRadius: 18, backgroundColor: colors.ink, flexDirection: 'row', alignItems: 'center', gap: 10, elevation: 6, shadowColor: '#000', shadowOpacity: 0.18, shadowRadius: 12, shadowOffset: { width: 0, height: 6 } },
  tile: { width: '48%', flexGrow: 1, height: 60, borderRadius: 18, borderWidth: 2, borderColor: colors.inputBorder, borderBottomWidth: 4, backgroundColor: colors.white, flexDirection: 'row', alignItems: 'center', gap: 10, paddingHorizontal: 14 },
  tileOn: { borderColor: colors.primary, backgroundColor: colors.mint },
  tick: { width: 22, height: 22, borderRadius: 11, backgroundColor: colors.primary, alignItems: 'center', justifyContent: 'center' },
  chk: { width: 48, height: 48, borderRadius: 14, backgroundColor: colors.white, borderWidth: 2, borderColor: '#E1EBDA', borderBottomWidth: 4, alignItems: 'center', justifyContent: 'center' },
  chkDone: { backgroundColor: colors.primary, borderColor: colors.primary, borderBottomColor: colors.primaryDark },
});
