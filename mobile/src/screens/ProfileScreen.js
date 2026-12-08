import { useCallback, useState } from 'react';
import { View, Text, TextInput, TouchableOpacity, StyleSheet } from 'react-native';
import { useFocusEffect } from '@react-navigation/native';
import { api } from '../api/ApiService';
import { useAuth } from '../context/AuthContext';

const OPTIONS = ['asma', 'alergi', 'ispa', 'flu'];

export default function ProfileScreen() {
  const { token, logout } = useAuth();
  const [email, setEmail] = useState('');
  const [lat, setLat] = useState('');
  const [lon, setLon] = useState('');
  const [vulns, setVulns] = useState([]);
  const [msg, setMsg] = useState('');

  useFocusEffect(useCallback(() => {
    api.getProfile(token).then((p) => {
      setEmail(p.email);
      setLat(p.latitude != null ? String(p.latitude) : '');
      setLon(p.longitude != null ? String(p.longitude) : '');
      setVulns(p.vulnerabilities || []);
    }).catch((e) => setMsg(e.message));
  }, []));

  const toggle = (v) => setVulns(vulns.includes(v) ? vulns.filter((x) => x !== v) : [...vulns, v]);

  const save = async () => {
    const la = Number(lat), lo = Number(lon);
    if (lat === '' || isNaN(la) || la < -90 || la > 90) return setMsg('Latitude harus antara -90 dan 90');
    if (lon === '' || isNaN(lo) || lo < -180 || lo > 180) return setMsg('Longitude harus antara -180 dan 180');
    try {
      await api.updateProfile(token, { latitude: la, longitude: lo, vulnerabilities: vulns });
      setMsg('Profil tersimpan');
    } catch (e) {
      setMsg(e.message);
    }
  };

  return (
    <View style={styles.container}>
      <Text style={styles.email}>{email}</Text>

      <Text style={styles.label}>Lokasi (contoh Bandung: -6.89, 107.61)</Text>
      <View style={styles.row}>
        <TextInput style={[styles.input, styles.half]} placeholder="Latitude" keyboardType="numeric"
          value={lat} onChangeText={setLat} />
        <TextInput style={[styles.input, styles.half]} placeholder="Longitude" keyboardType="numeric"
          value={lon} onChangeText={setLon} />
      </View>

      <Text style={styles.label}>Kerentanan</Text>
      <View style={styles.chips}>
        {OPTIONS.map((v) => (
          <TouchableOpacity key={v} onPress={() => toggle(v)}
            style={[styles.chip, vulns.includes(v) && styles.chipOn]}>
            <Text style={vulns.includes(v) ? styles.chipTextOn : null}>{v}</Text>
          </TouchableOpacity>
        ))}
      </View>

      {msg ? <Text style={styles.msg}>{msg}</Text> : null}

      <TouchableOpacity style={styles.button} onPress={save}>
        <Text style={styles.buttonText}>Simpan</Text>
      </TouchableOpacity>
      <TouchableOpacity style={styles.logout} onPress={logout}>
        <Text style={{ color: '#c0392b' }}>Keluar</Text>
      </TouchableOpacity>
    </View>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, padding: 16 },
  email: { fontSize: 18, fontWeight: 'bold', marginBottom: 16 },
  label: { color: '#555', marginBottom: 6 },
  row: { flexDirection: 'row', justifyContent: 'space-between' },
  input: { backgroundColor: '#fff', borderWidth: 1, borderColor: '#ccc', borderRadius: 8, padding: 10, marginBottom: 12 },
  half: { width: '48%' },
  chips: { flexDirection: 'row', flexWrap: 'wrap', marginBottom: 12 },
  chip: { borderWidth: 1, borderColor: '#2e7d5b', borderRadius: 16, paddingVertical: 6, paddingHorizontal: 14, marginRight: 8, marginBottom: 8 },
  chipOn: { backgroundColor: '#2e7d5b' },
  chipTextOn: { color: '#fff' },
  msg: { marginBottom: 12, color: '#2e7d5b' },
  button: { backgroundColor: '#2e7d5b', padding: 14, borderRadius: 8, alignItems: 'center' },
  buttonText: { color: '#fff', fontWeight: 'bold' },
  logout: { alignItems: 'center', marginTop: 16 },
});