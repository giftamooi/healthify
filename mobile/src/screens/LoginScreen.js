import { useCallback, useEffect, useState } from 'react';
import { useFocusEffect } from '@react-navigation/native';
import { KeyboardAvoidingView, ScrollView, Text, View } from 'react-native';
import { Button, TextField } from '../components/ui';
import Kapsi, { Hills } from '../components/Kapsi';
import { useAuth } from '../context/AuthContext';
import { colors, font, text } from '../theme';
import { hasErrors, validateLogin } from '../utils/validation';
import { takeFlash } from '../utils/flash';

// Bagian atas layar masuk/daftar: bukit + Kapsi, lembar putih di bawahnya
export function AuthLayout({ sceneHeight, pose, kapsiSize, children }) {
  return (
    <KeyboardAvoidingView style={{ flex: 1, backgroundColor: colors.white }} behavior="padding">
      <ScrollView contentContainerStyle={{ flexGrow: 1 }} keyboardShouldPersistTaps="handled" bounces={false}>
        <View style={{ height: sceneHeight, alignItems: 'center', justifyContent: 'flex-end', overflow: 'hidden' }}>
          <Hills height={sceneHeight} />
          <View style={{ marginBottom: 18 }}><Kapsi size={kapsiSize} pose={pose} /></View>
        </View>
        <View style={{ flex: 1, marginTop: -28, backgroundColor: colors.white, borderTopLeftRadius: 28, borderTopRightRadius: 28, padding: 24, paddingTop: 28, paddingBottom: 32, gap: 16 }}>
          {children}
        </View>
      </ScrollView>
    </KeyboardAvoidingView>
  );
}

// Masuk lewat akun bersama: token jaminan dari Teduh/TidurKu (lewat tautan atau ditempel manual)
function FederatedLogin() {
  const { signInFederated, pendingAssertion } = useAuth();
  const [open, setOpen] = useState(false);
  const [assertion, setAssertion] = useState('');
  const [password, setPassword] = useState('');
  const [needsPassword, setNeedsPassword] = useState(false);
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  const submit = async (tok = assertion, pw = password) => {
    if (!tok.trim()) { setError('Tempel token dari Teduh atau TidurKu'); return; }
    setError('');
    setLoading(true);
    try {
      await signInFederated(tok.trim(), needsPassword ? pw : undefined);
    } catch (e) {
      if (e.code === 'LINK_REQUIRES_PASSWORD') {
        setNeedsPassword(true);
        setError(needsPassword ? 'Kata sandi salah' : 'Akun Healthify dengan email ini sudah ada. Masukkan kata sandi Healthify sekali untuk menyambungkan.');
      } else {
        setError(e.message);
      }
      setLoading(false);
    }
  };

  // dibuka dari tautan healthify://federated?token=... -> langsung ditukar
  useEffect(() => {
    if (!pendingAssertion) return;
    setOpen(true);
    setAssertion(pendingAssertion);
    submit(pendingAssertion, '');
  }, [pendingAssertion]);

  if (!open) {
    return <Button title="Masuk lewat Teduh / TidurKu" icon="link" variant="secondary" height={50} onPress={() => setOpen(true)} />;
  }
  return (
    <View style={{ gap: 12, padding: 14, borderRadius: 18, borderWidth: 1.5, borderColor: colors.line, backgroundColor: colors.bg }}>
      <Text style={text.label}>Masuk lewat akun bersama</Text>
      <Text style={text.help}>Dari Teduh atau TidurKu, pilih "Buka Healthify". Atau tempel token jaminan di sini (berlaku 2 menit).</Text>
      <TextField label="Token jaminan" placeholder="eyJhbGciOiJFZERTQSIs…" autoCapitalize="none" autoCorrect={false}
        value={assertion} onChangeText={setAssertion} multiline />
      {needsPassword ? (
        <TextField label="Kata sandi Healthify" placeholder="Hanya sekali, untuk menyambungkan" secureTextEntry
          value={password} onChangeText={setPassword} />
      ) : null}
      {error ? <Text style={text.error}>{error}</Text> : null}
      <Button title={needsPassword ? 'Sambungkan & masuk' : 'Masuk'} icon="log-in" onPress={() => submit()} loading={loading} height={50} />
    </View>
  );
}

export default function LoginScreen({ navigation }) {
  const { signIn } = useAuth();
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [errors, setErrors] = useState({});
  const [formError, setFormError] = useState('');
  const [loading, setLoading] = useState(false);
  const [notice, setNotice] = useState('');
  // pesan dari layar Lupa password (password baru tersimpan)
  useFocusEffect(useCallback(() => {
    const f = takeFlash();
    if (f) setNotice(f.message);
  }, []));

  const submit = async () => {
    const e = validateLogin({ email, password });
    setErrors(e);
    setFormError('');
    if (hasErrors(e)) return;
    setLoading(true);
    try {
      await signIn(email.trim(), password);
    } catch (err) {
      setFormError(err.message);
      setLoading(false);
    }
  };

  return (
    <AuthLayout sceneHeight={300} pose="wave" kapsiSize={130}>
      <View>
        <Text style={text.h1}>Masuk</Text>
        <Text style={[text.sub, { marginTop: 4 }]}>Kapsi sudah menunggumu.</Text>
      </View>
      {notice ? <Text style={{ fontFamily: font.bold, fontSize: 14, color: colors.primary }}>{notice}</Text> : null}
      <TextField label="Email" placeholder="nama@email.com" autoCapitalize="none" keyboardType="email-address"
        autoComplete="email" value={email} onChangeText={setEmail} error={errors.email} />
      <TextField label="Password" placeholder="Minimal 8 karakter" secureTextEntry autoComplete="password"
        value={password} onChangeText={setPassword} error={errors.password} onSubmitEditing={submit} />
      <Text onPress={() => navigation.navigate('LupaPassword', { email: email.trim() })} accessibilityRole="button"
        style={{ alignSelf: 'flex-end', fontFamily: font.black, fontSize: 14, color: colors.primary, marginTop: -6 }}>Lupa password?</Text>
      {formError ? <Text style={text.error}>{formError}</Text> : null}
      <Button title="Masuk" onPress={submit} loading={loading} style={{ marginTop: 6 }} />
      <FederatedLogin />
      <View style={{ flex: 1, minHeight: 16 }} />
      <Text style={[text.sub, { textAlign: 'center' }]}>
        Belum punya akun?{' '}
        <Text style={{ fontFamily: font.black, color: colors.primary }} onPress={() => navigation.navigate('Register')}>Daftar</Text>
      </Text>
    </AuthLayout>
  );
}
