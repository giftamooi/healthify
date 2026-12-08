import { useState } from 'react';
import { KeyboardAvoidingView, Platform, ScrollView, Text, View } from 'react-native';
import { Button, Card, Header, Icon, Screen, TextField } from '../components/ui';
import Kapsi from '../components/Kapsi';
import { api } from '../api/ApiService';
import { useAuth } from '../context/AuthContext';
import { colors, font, text } from '../theme';
import { validateTeduhCode } from '../utils/validation';
import { setFlash } from '../utils/flash';

const STEPS = [
  ['Buka Teduh', 'Profil → Privasi & Tentang → Bagikan ke aplikasi lain'],
  ['Nyalakan izin untuk Healthify', 'Kalau diminta, nyalakan juga cadangan ke server'],
  ['Salin Kode Teduh', 'Lalu tempel di kolom bawah ini'],
];

export default function HubungkanTeduhScreen({ navigation }) {
  const { token } = useAuth();
  const [code, setCode] = useState('');
  const [error, setError] = useState('');
  const [saving, setSaving] = useState(false);

  const submit = async () => {
    const msg = validateTeduhCode(code);
    setError(msg);
    if (msg) return;
    setSaving(true);
    try {
      const r = await api.linkTeduh(token, code.trim());
      setFlash({ message: r.verified ? 'Teduh terhubung' : 'Kode disimpan, Teduh akan dicek lagi nanti' });
      navigation.goBack();
    } catch (e) {
      setError(e.message);
      setSaving(false);
    }
  };

  return (
    <Screen edges={['top', 'bottom']}>
      <KeyboardAvoidingView style={{ flex: 1 }} behavior={Platform.OS === 'ios' ? 'padding' : undefined}>
        <ScrollView contentContainerStyle={{ flexGrow: 1 }} keyboardShouldPersistTaps="handled">
          <Header title="Hubungkan Teduh" subtitle="Tampilkan mood-mu di Healthify." onBack={() => navigation.goBack()}
            right={<Kapsi size={72} pose="heart" />} />
          <View style={{ flex: 1, paddingHorizontal: 20, paddingTop: 4, paddingBottom: 24, gap: 14 }}>
            <Card style={{ padding: 16, gap: 14 }}>
              {STEPS.map(([t, d], i) => (
                <View key={t} style={{ flexDirection: 'row', gap: 12, alignItems: 'flex-start' }}>
                  <View style={{ width: 30, height: 30, borderRadius: 15, backgroundColor: colors.primary, borderBottomWidth: 2, borderBottomColor: colors.primaryDark, alignItems: 'center', justifyContent: 'center' }}>
                    <Text style={{ fontFamily: font.black, fontSize: 15, color: colors.white }}>{i + 1}</Text>
                  </View>
                  <View style={{ flex: 1 }}>
                    <Text style={{ fontFamily: font.black, fontSize: 15, color: colors.ink }}>{t}</Text>
                    <Text style={[text.help, { lineHeight: 18 }]}>{d}</Text>
                  </View>
                </View>
              ))}
            </Card>
            <TextField label="Kode Teduh" placeholder="contoh: 3f2b8c1e-…" autoCapitalize="none" autoCorrect={false}
              value={code} onChangeText={setCode} error={error} help="Kode berbentuk UUID dari aplikasi Teduh" />
            <View style={{ padding: 12, paddingHorizontal: 14, borderRadius: 16, backgroundColor: colors.white, borderWidth: 1.5, borderColor: colors.line, flexDirection: 'row', gap: 10, alignItems: 'flex-start' }}>
              <Icon name="lock" size={18} color={colors.primary} />
              <Text style={[text.sub, { flex: 1, fontSize: 14, lineHeight: 19 }]}>
                Healthify hanya membaca rata-rata mood 7 hari dan skor WHO-5 terakhir. Bukan diagnosis. Bisa diputus kapan saja di Profil.
              </Text>
            </View>
            <View style={{ flex: 1 }} />
            <Button title="Hubungkan" icon="link" onPress={submit} loading={saving} />
          </View>
        </ScrollView>
      </KeyboardAvoidingView>
    </Screen>
  );
}
