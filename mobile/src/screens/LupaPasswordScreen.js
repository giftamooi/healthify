// Lupa password: kirim kode ke email, lalu atur password baru dengan kode itu.
import { useState } from 'react';
import { KeyboardAvoidingView, ScrollView, Text, View } from 'react-native';
import { Button, Header, Icon, Screen, TextField } from '../components/ui';
import Kapsi from '../components/Kapsi';
import { api } from '../api/ApiService';
import { colors, font, text } from '../theme';
import { setFlash } from '../utils/flash';

const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

function Note({ icon = 'mail', children }) {
  return (
    <View style={{ padding: 12, paddingHorizontal: 14, borderRadius: 16, backgroundColor: colors.white, borderWidth: 1.5, borderColor: colors.line, flexDirection: 'row', gap: 10, alignItems: 'flex-start' }}>
      <Icon name={icon} size={18} color={colors.primary} />
      <Text style={[text.sub, { flex: 1, fontSize: 14, lineHeight: 19 }]}>{children}</Text>
    </View>
  );
}

export default function LupaPasswordScreen({ navigation, route }) {
  const [step, setStep] = useState('email');
  const [email, setEmail] = useState(route?.params?.email || '');
  const [code, setCode] = useState('');
  const [pw, setPw] = useState('');
  const [confirm, setConfirm] = useState('');
  const [errors, setErrors] = useState({});
  const [info, setInfo] = useState('');
  const [loading, setLoading] = useState(false);

  const sendCode = async () => {
    if (!EMAIL_RE.test(email.trim())) { setErrors({ email: 'Format email tidak valid' }); return; }
    setErrors({});
    setLoading(true);
    try {
      const r = await api.forgotPassword(email.trim());
      setInfo(r.message);
      setStep('code');
    } catch (e) {
      setErrors({ form: e.message });
    } finally {
      setLoading(false);
    }
  };

  const save = async () => {
    const e = {};
    if (!/^\d{6}$/.test(code.trim())) e.code = 'Kode berisi 6 angka dari email';
    if (pw.length < 8) e.pw = 'Minimal 8 karakter';
    else if (pw !== confirm) e.confirm = 'Password tidak sama';
    setErrors(e);
    if (Object.keys(e).length) return;
    setLoading(true);
    try {
      const r = await api.resetPassword(email.trim(), code.trim(), pw);
      setFlash({ message: r.message });
      navigation.goBack();
    } catch (err) {
      setErrors({ form: err.message });
      setLoading(false);
    }
  };

  return (
    <Screen edges={['top', 'bottom']}>
      <KeyboardAvoidingView style={{ flex: 1 }} behavior="padding">
        <ScrollView contentContainerStyle={{ flexGrow: 1 }} keyboardShouldPersistTaps="handled">
          <Header title="Lupa password" subtitle="Kapsi kirim kode ke emailmu." onBack={() => navigation.goBack()}
            right={<Kapsi size={72} pose="clipboard" />} />
          <View style={{ flex: 1, paddingHorizontal: 20, paddingTop: 4, paddingBottom: 24, gap: 14 }}>
            <TextField label="Email akun Healthify" placeholder="nama@email.com" autoCapitalize="none" autoCorrect={false}
              keyboardType="email-address" value={email} onChangeText={setEmail} error={errors.email}
              editable={step === 'email'} />

            {step === 'email' ? (
              <>
                <Note>Kode 6 angka akan dikirim ke email ini. Berlaku 30 menit.</Note>
                {errors.form ? <Text style={text.error}>{errors.form}</Text> : null}
                <View style={{ flex: 1 }} />
                <Button title="Kirim kode" icon="send" onPress={sendCode} loading={loading} />
              </>
            ) : (
              <>
                <Note icon="inbox">{info || 'Kode sudah dikirim.'}</Note>
                <TextField label="Kode dari email" placeholder="6 angka" keyboardType="number-pad" maxLength={6}
                  value={code} onChangeText={setCode} error={errors.code} />
                <TextField label="Password baru" placeholder="Minimal 8 karakter" secureTextEntry
                  value={pw} onChangeText={setPw} error={errors.pw} />
                <TextField label="Ulangi password baru" secureTextEntry
                  value={confirm} onChangeText={setConfirm} error={errors.confirm} />
                {errors.form ? <Text style={text.error}>{errors.form}</Text> : null}
                <Text onPress={() => { setStep('email'); setCode(''); setErrors({}); }} accessibilityRole="button"
                  style={{ fontFamily: font.black, fontSize: 14, color: colors.primary }}>
                  Belum dapat kode? Ganti email atau kirim ulang
                </Text>
                <View style={{ flex: 1 }} />
                <Button title="Simpan password baru" icon="save" onPress={save} loading={loading} />
              </>
            )}
          </View>
        </ScrollView>
      </KeyboardAvoidingView>
    </Screen>
  );
}
