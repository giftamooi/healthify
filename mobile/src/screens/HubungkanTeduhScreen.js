import { useEffect, useState } from 'react';
import { KeyboardAvoidingView, ScrollView, Text, View } from 'react-native';
import { Button, Card, Chip, Header, Icon, Screen, TextField } from '../components/ui';
import Kapsi from '../components/Kapsi';
import { api } from '../api/ApiService';
import { useAuth } from '../context/AuthContext';
import { colors, font, text } from '../theme';
import { validateTeduhCode } from '../utils/validation';
import { setFlash } from '../utils/flash';

const CONSENT_STEP = ['Nyalakan izin untuk Healthify di Teduh', 'Profil → Privasi & Tentang → Bagikan ke aplikasi lain'];

const MODES = [
  { id: 'login', label: 'Akun Teduh', icon: 'user' },
  { id: 'shared', label: 'Akun bersama', icon: 'users' },
  { id: 'code', label: 'Kode Teduh', icon: 'hash' },
];

const STEPS = {
  login: [CONSENT_STEP, ['Masuk dengan akun Teduh', 'Email dan password yang kamu pakai di Teduh']],
  shared: [CONSENT_STEP, ['Sambungkan akun di Akun bersama', 'Profil → Akun bersama, lalu kembali ke sini']],
  code: [
    ['Buka Teduh', 'Profil → Privasi & Tentang → Bagikan ke aplikasi lain'],
    ['Nyalakan izin untuk Healthify', 'Kalau diminta, nyalakan juga cadangan ke server'],
    ['Salin Kode Teduh', 'Lalu tempel di kolom bawah ini'],
  ],
};

function Steps({ items }) {
  return (
    <Card style={{ padding: 16, gap: 14 }}>
      {items.map(([t, d], i) => (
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
  );
}

function Note({ icon = 'lock', children }) {
  return (
    <View style={{ padding: 12, paddingHorizontal: 14, borderRadius: 16, backgroundColor: colors.white, borderWidth: 1.5, borderColor: colors.line, flexDirection: 'row', gap: 10, alignItems: 'flex-start' }}>
      <Icon name={icon} size={18} color={colors.primary} />
      <Text style={[text.sub, { flex: 1, fontSize: 14, lineHeight: 19 }]}>{children}</Text>
    </View>
  );
}

export default function HubungkanTeduhScreen({ navigation }) {
  const { token } = useAuth();
  const [mode, setMode] = useState('login');
  const [code, setCode] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [accountLinked, setAccountLinked] = useState(false);
  const [errors, setErrors] = useState({});
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    api.getIntegrations(token).then((r) => setAccountLinked(!!r.teduh_account_linked)).catch(() => {});
  }, [token]);

  const pick = (m) => { setMode(m); setErrors({}); };

  const submit = async () => {
    const e = {};
    if (mode === 'code') e.code = validateTeduhCode(code);
    if (mode === 'login') {
      if (!email.trim()) e.email = 'Email Teduh wajib diisi';
      if (!password) e.password = 'Password Teduh wajib diisi';
    }
    if (mode === 'shared' && !accountLinked) e.form = 'Sambungkan akun Teduh dulu di Profil → Akun bersama';
    setErrors(e);
    if (Object.values(e).some(Boolean)) return;
    setSaving(true);
    try {
      const r = mode === 'code' ? await api.linkTeduh(token, code.trim())
        : mode === 'login' ? await api.linkTeduhLogin(token, email.trim(), password)
          : await api.linkTeduhShared(token);
      setPassword('');
      setFlash({ message: r.verified ? 'Teduh terhubung' : 'Tersimpan, Teduh akan dicek lagi nanti' });
      navigation.goBack();
    } catch (err) {
      setErrors(mode === 'code' ? { code: err.message } : { form: err.message });
      setSaving(false);
    }
  };

  return (
    <Screen edges={['top', 'bottom']}>
      <KeyboardAvoidingView style={{ flex: 1 }} behavior="padding">
        <ScrollView contentContainerStyle={{ flexGrow: 1 }} keyboardShouldPersistTaps="handled">
          <Header title="Hubungkan Teduh" subtitle="Tampilkan mood-mu di Healthify." onBack={() => navigation.goBack()}
            right={<Kapsi size={72} pose="heart" />} />
          <View style={{ flex: 1, paddingHorizontal: 20, paddingTop: 4, paddingBottom: 24, gap: 14 }}>
            <View style={{ flexDirection: 'row', flexWrap: 'wrap', gap: 8 }}>
              {MODES.map((m) => (
                <Chip key={m.id} label={m.label} icon={m.icon} selected={mode === m.id} onPress={() => pick(m.id)} />
              ))}
            </View>
            <Steps items={STEPS[mode]} />

            {mode === 'login' ? (
              <>
                <TextField label="Email Teduh" placeholder="email akun Teduh" autoCapitalize="none" autoCorrect={false}
                  keyboardType="email-address" value={email} onChangeText={setEmail} error={errors.email} />
                <TextField label="Password Teduh" placeholder="password akun Teduh" secureTextEntry
                  value={password} onChangeText={setPassword} error={errors.password} />
                <Note>Password hanya dipakai sekali untuk mencari akunmu di Teduh. Healthify tidak menyimpannya.</Note>
              </>
            ) : null}

            {mode === 'shared' ? (
              <Note icon={accountLinked ? 'check-circle' : 'info'}>
                {accountLinked
                  ? 'Akun Teduh-mu sudah tersambung lewat Akun bersama. Tinggal tekan Hubungkan, tanpa kode dan tanpa password.'
                  : 'Akun Teduh belum tersambung lewat Akun bersama. Sambungkan dulu di Profil → Akun bersama.'}
              </Note>
            ) : null}

            {mode === 'code' ? (
              <TextField label="Kode Teduh" placeholder="contoh: 3f2b8c1e-…" autoCapitalize="none" autoCorrect={false}
                value={code} onChangeText={setCode} error={errors.code} help="Kode berbentuk UUID dari aplikasi Teduh" />
            ) : null}

            {errors.form ? <Text style={text.error}>{errors.form}</Text> : null}
            <Note>Healthify hanya membaca rata-rata mood 7 hari dan skor WHO-5 terakhir. Bukan diagnosis. Bisa diputus kapan saja di Profil.</Note>
            <View style={{ flex: 1 }} />
            <Button title="Hubungkan" icon="link" onPress={submit} loading={saving} />
          </View>
        </ScrollView>
      </KeyboardAvoidingView>
    </Screen>
  );
}
