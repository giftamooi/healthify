
import { useState } from 'react';
import { View, Text, TextInput, TouchableOpacity, ActivityIndicator, StyleSheet } from 'react-native';
import { api } from '../api/ApiService';
import { useAuth } from '../context/AuthContext';

export default function LoginScreen() {
  const { setToken } = useAuth();
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  const validate = () => {
    if (!email.trim()) return 'Email wajib diisi';
    if (!/^\S+@\S+\.\S+$/.test(email)) return 'Format email tidak valid';
    if (password.length < 8) return 'Password minimal 8 karakter';
    return '';
  };

  const handleLogin = async () => {
    const msg = validate();
    if (msg) return setError(msg);
    setError('');
    setLoading(true);
    try {
      const data = await api.login(email.trim(), password);
      setToken(data.access_token);
    } catch (e) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <View style={styles.container}>
      <Text style={styles.title}>Healthify</Text>
      <Text style={styles.subtitle}>Siap hadapi musim rawan sakit</Text>

      <TextInput style={styles.input} placeholder="Email" autoCapitalize="none"
        keyboardType="email-address" value={email} onChangeText={setEmail} />
      <TextInput style={styles.input} placeholder="Password" secureTextEntry
        value={password} onChangeText={setPassword} />

      {error ? <Text style={styles.error}>{error}</Text> : null}

      <TouchableOpacity style={styles.button} onPress={handleLogin} disabled={loading}>
        {loading ? <ActivityIndicator color="#fff" /> : <Text style={styles.buttonText}>Masuk</Text>}
      </TouchableOpacity>
    </View>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, justifyContent: 'center', padding: 24, backgroundColor: '#f4faf7' },
  title: { fontSize: 32, fontWeight: 'bold', color: '#2e7d5b', textAlign: 'center' },
  subtitle: { textAlign: 'center', color: '#555', marginBottom: 32 },
  input: { backgroundColor: '#fff', borderWidth: 1, borderColor: '#ccc', borderRadius: 8, padding: 12, marginBottom: 12 },
  error: { color: '#c0392b', marginBottom: 12 },
  button: { backgroundColor: '#2e7d5b', padding: 14, borderRadius: 8, alignItems: 'center' },
  buttonText: { color: '#fff', fontWeight: 'bold', fontSize: 16 },
});