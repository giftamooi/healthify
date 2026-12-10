// Sambungkan akun TidurKu milik pengguna supaya Healthify bisa menampilkan catatan tidurnya sendiri.
import { useState } from 'react';
import { KeyboardAvoidingView, ScrollView, Text, View } from 'react-native';
import { Button, Chip, Header, Icon, Screen, TextField } from '../components/ui';
import Kapsi from '../components/Kapsi';
import { api } from '../api/ApiService';
import { useAuth } from '../context/AuthContext';
import { colors, text } from '../theme';
import { setFlash } from '../utils/flash';

const MODES = [
  { id: 'login', label: 'Akun TidurKu', icon: 'user' },
  { id: 'shared', label: 'Akun bersama', icon: 'users' },
];

function Note({ icon = 'lock', children }) {
  return (
    <View style={{ padding: 12, paddingHorizontal: 14, borderRadius: 16, backgroundColor: colors.white, borderWidth: 1.5, borderColor: colors.line, flexDirection: 'row', gap: 10, alignItems: 'flex-start' }}>
      <Icon name={icon} size={18} color={colors.primary} />
      <Text style={[text.sub, { flex: 1, fontSize: 14, lineHeight: 19 }]}>{children}</Text>
    </View>
  );
}

export default function HubungkanTidurkuScreen({ navigation }) {
  const { token } = useAuth();
  const [mode, setMode] = useState('login');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [needsPassword, setNeedsPassword] = useState(false);
  const [errors, setErrors] = useState({});
  const [saving, setSaving] = useState(false);

  const pick = (m) => { setMode(m); setErrors({}); setPassword(''); setNeedsPassword(false); };

  const done = () => {
    setPassword('');
    setFlash({ message: 'TidurKu tersambung' });
    navigation.goBack();
  };

  const submit = async () => {
    const e = {};
    if (mode === 'login' && !email.trim()) e.email = 'Email TidurKu wajib diisi';
    if ((mode === 'login' || needsPassword) && !password) e.password = 'Password TidurKu wajib diisi';
    setErrors(e);
    if (Object.values(e).some(Boolean)) return;
    setSaving(true);
    try {
      if (mode === 'login') await api.linkTidurkuLogin(token, email.trim(), password);
      else await api.linkTidurkuShared(token, needsPassword ? password : undefined);
      done();
    } catch (err) {
      if (mode === 'shared' && err.status === 409) {
        setNeedsPassword(true);
        setErrors({ form: 'Email ini sudah punya akun TidurKu. Masukkan password TidurKu sekali untuk menyambungkan.' });
      } else {
        setErrors({ form: err.message });
      }
      setSaving(false);
    }
  };

  return (
    <Screen edges={['top', 'bottom']}>
      <KeyboardAvoidingView style={{ flex: 1 }} behavior="padding">
        <ScrollView contentContainerStyle={{ flexGrow: 1 }} keyboardShouldPersistTaps="handled">
          <Header title="Hubungkan TidurKu" subtitle="Tampilkan catatan tidurmu sendiri." onBack={() => navigation.goBack()}
            right={<Kapsi size={72} pose="sleepy" />} />
          <View style={{ flex: 1, paddingHorizontal: 20, paddingTop: 4, paddingBottom: 24, gap: 14 }}>
            <View style={{ flexDirection: 'row', flexWrap: 'wrap', gap: 8 }}>
              {MODES.map((m) => (
                <Chip key={m.id} label={m.label} icon={m.icon} selected={mode === m.id} onPress={() => pick(m.id)} />
              ))}
            </View>

            {mode === 'login' ? (
              <>
                <TextField label="Email TidurKu" placeholder="email akun TidurKu" autoCapitalize="none" autoCorrect={false}
                  keyboardType="email-address" value={email} onChangeText={setEmail} error={errors.email} />
                <TextField label="Password TidurKu" placeholder="password akun TidurKu" secureTextEntry
                  value={password} onChangeText={setPassword} error={errors.password} />
                <Note>Password hanya diteruskan ke TidurKu untuk masuk. Healthify tidak menyimpannya, hanya token login TidurKu yang berumur pendek.</Note>
              </>
            ) : (
              <>
                <Note icon="users">Masuk ke TidurKu memakai akun Healthify-mu, tanpa password TidurKu. Menekan Hubungkan berarti kamu mengizinkan Healthify menautkan akunmu ke TidurKu. Healthify juga akan masuk ulang sendiri saat login TidurKu habis.</Note>
                {needsPassword ? (
                  <TextField label="Password TidurKu" placeholder="password akun TidurKu" secureTextEntry
                    value={password} onChangeText={setPassword} error={errors.password} />
                ) : null}
              </>
            )}

            {errors.form ? <Text style={text.error}>{errors.form}</Text> : null}
            <Note icon="moon">Yang dibaca hanya lama tidurmu 14 hari terakhir. Bukan diagnosis. Bisa diputus kapan saja di Profil.</Note>
            <View style={{ flex: 1 }} />
            <Button title="Hubungkan" icon="link" onPress={submit} loading={saving} />
          </View>
        </ScrollView>
      </KeyboardAvoidingView>
    </Screen>
  );
}
