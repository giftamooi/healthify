import { useState } from 'react';
import { Text, View } from 'react-native';
import { Button, TextField } from '../components/ui';
import { AuthLayout } from './LoginScreen';
import { useAuth } from '../context/AuthContext';
import { colors, font, text } from '../theme';
import { hasErrors, validateRegister } from '../utils/validation';

export default function RegisterScreen({ navigation }) {
  const { signUp } = useAuth();
  const [form, setForm] = useState({ email: '', password: '', confirm: '' });
  const [errors, setErrors] = useState({});
  const [formError, setFormError] = useState('');
  const [loading, setLoading] = useState(false);
  const set = (k) => (v) => setForm({ ...form, [k]: v });

  const submit = async () => {
    const e = validateRegister(form);
    setErrors(e);
    setFormError('');
    if (hasErrors(e)) return;
    setLoading(true);
    try {
      await signUp(form.email.trim(), form.password); // otomatis masuk -> layar Profil kesehatan
    } catch (err) {
      setFormError(err.message);
      setLoading(false);
    }
  };

  return (
    <AuthLayout sceneHeight={210} pose="cheer" kapsiSize={110}>
      <View>
        <Text style={text.h1}>Buat akun</Text>
        <Text style={[text.sub, { marginTop: 4 }]}>Satu akun untuk obat, profil, dan skor risikomu.</Text>
      </View>
      <TextField label="Email" placeholder="nama@email.com" autoCapitalize="none" keyboardType="email-address"
        value={form.email} onChangeText={set('email')} error={errors.email} />
      <TextField label="Password" placeholder="Minimal 8 karakter" secureTextEntry help="Minimal 8 karakter"
        value={form.password} onChangeText={set('password')} error={errors.password} />
      <TextField label="Konfirmasi password" placeholder="Ulangi password" secureTextEntry
        value={form.confirm} onChangeText={set('confirm')} error={errors.confirm} />
      {formError ? <Text style={text.error}>{formError}</Text> : null}
      <Button title="Daftar" onPress={submit} loading={loading} style={{ marginTop: 4 }} />
      <Text style={[text.sub, { textAlign: 'center' }]}>
        Sudah punya akun?{' '}
        <Text style={{ fontFamily: font.black, color: colors.primary }} onPress={() => navigation.goBack()}>Masuk</Text>
      </Text>
    </AuthLayout>
  );
}
