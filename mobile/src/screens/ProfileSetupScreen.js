// Layar "Profil kesehatan": dipakai setelah daftar (setup) dan dari tab Profil (ubah).
import { useEffect, useState } from 'react';
import { KeyboardAvoidingView, Pressable, ScrollView, Text, View } from 'react-native';
import { Button, Card, Icon, KapsiTip, Screen, VulnerabilityTiles } from '../components/ui';
import LocationPicker from '../components/LocationPicker';
import { api } from '../api/ApiService';
import { useAuth } from '../context/AuthContext';
import { colors, text } from '../theme';
import { hasErrors, toNumber, validateCoords } from '../utils/validation';
import { describePlace } from '../utils/location';
import { setFlash } from '../utils/flash';

export default function ProfileSetupScreen({ navigation, route }) {
  const editing = route?.name === 'EditProfile';
  const { token, finishSetup } = useAuth();
  const [loc, setLoc] = useState({ latitude: '', longitude: '', label: null, city: null });
  const [vulns, setVulns] = useState([]);
  const [errors, setErrors] = useState({});
  const [msg, setMsg] = useState('');
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    if (!editing) return;
    api.getProfile(token).then(async (p) => {
      setVulns(p.vulnerabilities || []);
      if (p.latitude != null) {
        const place = await describePlace(p.latitude, p.longitude);
        setLoc({ latitude: p.latitude, longitude: p.longitude, label: place?.label ?? null, city: p.city ?? place?.city ?? null });
      }
    }).catch((e) => setMsg(e.message));
  }, [editing, token]);

  const save = async () => {
    const e = validateCoords(loc.latitude, loc.longitude);
    setErrors(e);
    if (hasErrors(e)) return setMsg('Isi lokasi dulu: pakai tombol lokasi atau isi koordinat manual.');
    setSaving(true);
    setMsg('');
    try {
      const res = await api.updateProfile(token, {
        latitude: toNumber(loc.latitude),
        longitude: toNumber(loc.longitude),
        city: loc.city ? String(loc.city).trim() || null : null,
        vulnerabilities: vulns,
      });
      setFlash({ message: 'Profil tersimpan', points: res.points_earned });
      if (editing) navigation.goBack();
      else finishSetup(); // pindah ke tab utama
    } catch (err) {
      setMsg(err.message);
      setSaving(false);
    }
  };

  return (
    <Screen edges={['top', 'bottom']}>
      <KeyboardAvoidingView style={{ flex: 1 }} behavior="padding">
      <ScrollView keyboardShouldPersistTaps="handled" contentContainerStyle={{ flexGrow: 1, paddingHorizontal: 20, paddingTop: 8, paddingBottom: 24, gap: 14 }}>
        {editing ? (
          <Pressable onPress={() => navigation.goBack()} accessibilityRole="button" accessibilityLabel="Kembali"
            style={{ width: 44, height: 44, borderRadius: 14, backgroundColor: colors.white, borderWidth: 1.5, borderColor: colors.line, alignItems: 'center', justifyContent: 'center' }}>
            <Icon name="chevron-left" size={22} />
          </Pressable>
        ) : (
          <View style={{ flexDirection: 'row', gap: 6 }} accessibilityLabel="Langkah 2 dari 3">
            {[colors.primary, colors.primary, colors.meadow].map((c, i) => (
              <View key={i} style={{ flex: 1, height: 8, borderRadius: 4, backgroundColor: c }} />
            ))}
          </View>
        )}
        <KapsiTip pose="map" size={88} text={editing ? 'Ubah lokasi atau kerentananmu di sini, ya.' : 'Biar aku bisa jaga kamu, kasih tahu lokasi dan kondisimu ya!'} />
        <Card style={{ padding: 16, gap: 12 }}>
          <Text style={text.h2}>Lokasi</Text>
          <LocationPicker value={loc} onChange={setLoc} errors={errors} />
        </Card>
        <Card style={{ padding: 16, gap: 12 }}>
          <View>
            <Text style={text.h2}>Kerentanan</Text>
            <Text style={[text.help, { marginTop: 2 }]}>Pilih yang sesuai. Boleh dikosongkan.</Text>
          </View>
          <VulnerabilityTiles value={vulns} onChange={setVulns} />
        </Card>
        <View style={{ flex: 1 }} />
        {msg ? <Text style={text.error}>{msg}</Text> : null}
        <Button title={editing ? 'Simpan perubahan' : 'Simpan dan lanjut'} onPress={save} loading={saving} />
      </ScrollView>
      </KeyboardAvoidingView>
    </Screen>
  );
}
