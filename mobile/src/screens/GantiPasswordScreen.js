// Ganti password saat sudah masuk: wajib password lama.
import { useState } from 'react';
import { KeyboardAvoidingView, ScrollView, Text, View } from 'react-native';
import { Button, Header, Screen, TextField } from '../components/ui';
import Kapsi from '../components/Kapsi';
import { api } from '../api/ApiService';
import { useAuth } from '../context/AuthContext';
import { colors, font, text } from '../theme';
import { setFlash } from '../utils/flash';

export default function GantiPasswordScreen({ navigation }) {
  const { token, email } = useAuth();
  const [current, setCurrent] = useState('');
  const [pw, setPw] = useState('');
  const [confirm, setConfirm] = useState('');
  const [errors, setErrors] = useState({});
  const [loading, setLoading] = useState(false);

  const save = async () => {
    const e = {};
    if (!current) e.current = 'Isi password lama';
    if (pw.length < 8) e.pw = 'Minimal 8 karakter';
    else if (pw === current) e.pw = 'Password baru harus berbeda dari yang lama';
    else if (pw !== confirm) e.confirm = 'Password tidak sama';
    setErrors(e);
    if (Object.keys(e).length) return;
    setLoading(true);
    try {
      const r = await api.changePassword(token, current, pw);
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
          <Header title="Ganti password" subtitle={email || 'Akun Healthify'} onBack={() => navigation.goBack()}
            right={<Kapsi size={72} pose="clipboard" />} />
          <View style={{ flex: 1, paddingHorizontal: 20, paddingTop: 4, paddingBottom: 24, gap: 14 }}>
            <TextField label="Password lama" secureTextEntry value={current} onChangeText={setCurrent} error={errors.current} />
            <Text onPress={() => navigation.navigate('LupaPassword', { email })} accessibilityRole="button"
              style={{ alignSelf: 'flex-end', fontFamily: font.black, fontSize: 14, color: colors.primary, marginTop: -6 }}>
              Lupa password lama?
            </Text>
            <TextField label="Password baru" placeholder="Minimal 8 karakter" secureTextEntry value={pw} onChangeText={setPw} error={errors.pw} />
            <TextField label="Ulangi password baru" secureTextEntry value={confirm} onChangeText={setConfirm} error={errors.confirm} />
            {errors.form ? <Text style={text.error}>{errors.form}</Text> : null}
            <View style={{ flex: 1 }} />
            <Button title="Simpan password" icon="save" onPress={save} loading={loading} />
          </View>
        </ScrollView>
      </KeyboardAvoidingView>
    </Screen>
  );
}
