import { useCallback, useState } from 'react';
import { View, Text, ScrollView, RefreshControl, ActivityIndicator, StyleSheet } from 'react-native';
import { useFocusEffect } from '@react-navigation/native';
import { api } from '../api/ApiService';
import { useAuth } from '../context/AuthContext';

const LEVEL_COLOR = { rendah: '#2e7d5b', sedang: '#e6a100', tinggi: '#c0392b' };

export default function HomeScreen() {
  const { token } = useAuth();
  const [data, setData] = useState(null);
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(true);

  const load = async () => {
    setLoading(true);
    setError('');
    try {
      setData(await api.getReadiness(token));
    } catch (e) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  };

  // ambil ulang setiap kali tab Beranda dibuka
  useFocusEffect(useCallback(() => { load(); }, []));

  if (loading && !data) return <ActivityIndicator style={{ flex: 1 }} size="large" />;

  return (
    <ScrollView contentContainerStyle={styles.container}
      refreshControl={<RefreshControl refreshing={loading} onRefresh={load} />}>
      {error ? (
        <Text style={styles.error}>{error}</Text>
      ) : data && (
        <>
          <View style={[styles.card, { borderColor: LEVEL_COLOR[data.risk_level] }]}>
            <Text style={styles.label}>Skor risiko 7 hari ke depan</Text>
            <Text style={[styles.score, { color: LEVEL_COLOR[data.risk_level] }]}>{data.risk_score}</Text>
            <Text style={styles.level}>Risiko {data.risk_level}</Text>
          </View>

          <View style={styles.row}>
            <View style={styles.small}><Text style={styles.big}>{data.humid_days}</Text><Text>hari lembab</Text></View>
            <View style={styles.small}><Text style={styles.big}>{data.rainy_days}</Text><Text>hari hujan</Text></View>
            <View style={styles.small}><Text style={styles.big}>{data.stock_days_left ?? '-'}</Text><Text>hari stok</Text></View>
          </View>

          <View style={styles.card}>
            <Text style={styles.label}>Saran</Text>
            <Text>{data.advice}</Text>
          </View>
          <Text style={styles.disclaimer}>{data.disclaimer}</Text>
        </>
      )}
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  container: { padding: 16 },
  card: { backgroundColor: '#fff', borderRadius: 12, padding: 16, marginBottom: 12, borderWidth: 1, borderColor: '#ddd' },
  label: { color: '#666', marginBottom: 4 },
  score: { fontSize: 56, fontWeight: 'bold' },
  level: { fontSize: 18, fontWeight: '600' },
  row: { flexDirection: 'row', justifyContent: 'space-between', marginBottom: 12 },
  small: { flex: 1, backgroundColor: '#fff', borderRadius: 12, padding: 12, marginHorizontal: 4, alignItems: 'center', borderWidth: 1, borderColor: '#ddd' },
  big: { fontSize: 22, fontWeight: 'bold' },
  error: { color: '#c0392b', textAlign: 'center', marginTop: 32 },
  disclaimer: { fontSize: 12, color: '#888', textAlign: 'center' },
});