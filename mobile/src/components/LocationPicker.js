// Dipakai di layar Profil kesehatan (setup dan ubah).
// value = { latitude, longitude, label, city }, onChange(newValue)
import { useState } from 'react';
import { Pressable, Text, View } from 'react-native';
import { Button, Icon, TextField } from './ui';
import { colors, font, text } from '../theme';
import { getMyLocation } from '../utils/location';

export default function LocationPicker({ value, onChange, errors = {} }) {
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState('');
  const [manual, setManual] = useState(false);

  const useGps = async () => {
    setBusy(true);
    setMsg('');
    try {
      onChange(await getMyLocation());
    } catch (e) {
      setMsg(e.message || 'Lokasi tidak bisa diambil');
      setManual(true);
    } finally {
      setBusy(false);
    }
  };

  const hasLoc = value.latitude !== '' && value.latitude != null;

  return (
    <View style={{ gap: 12 }}>
      <Button title="Gunakan lokasi saya" icon="navigation" variant="secondary" loading={busy} onPress={useGps} height={50} />
      {msg ? <Text style={text.error}>{msg}</Text> : null}
      {hasLoc ? (
        <View style={{ flexDirection: 'row', alignItems: 'center', gap: 10, padding: 12, borderRadius: 14, backgroundColor: colors.bg }}>
          <Icon name="map-pin" size={18} color={colors.primary} />
          <View>
            <Text style={{ fontFamily: font.xbold, fontSize: 15, color: colors.ink }}>{value.label || 'Lokasi tersimpan'}</Text>
            <Text style={text.help}>{value.latitude}, {value.longitude}</Text>
          </View>
        </View>
      ) : null}
      <Pressable onPress={() => setManual(!manual)} accessibilityRole="button" hitSlop={8}>
        <Text style={{ fontFamily: font.xbold, fontSize: 14, color: colors.primary }}>
          {manual ? 'Sembunyikan isian manual' : 'Isi koordinat manual'}
        </Text>
      </Pressable>
      {manual ? (
        <View style={{ gap: 12 }}>
          <View style={{ flexDirection: 'row', gap: 10 }}>
            <TextField style={{ flex: 1 }} label="Latitude" placeholder="-6.89" keyboardType="numbers-and-punctuation"
              value={String(value.latitude ?? '')} error={errors.latitude}
              onChangeText={(v) => onChange({ ...value, latitude: v, label: null })} />
            <TextField style={{ flex: 1 }} label="Longitude" placeholder="107.61" keyboardType="numbers-and-punctuation"
              value={String(value.longitude ?? '')} error={errors.longitude}
              onChangeText={(v) => onChange({ ...value, longitude: v, label: null })} />
          </View>
          <TextField label="Kota" placeholder="contoh: Bandung" help="Dipakai untuk data tidur TidurKu"
            value={value.city ?? ''} onChangeText={(v) => onChange({ ...value, city: v })} />
        </View>
      ) : null}
    </View>
  );
}
