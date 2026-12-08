import { useCallback, useState } from 'react';
import { View, Text, TextInput, FlatList, TouchableOpacity, StyleSheet } from 'react-native';
import { useFocusEffect } from '@react-navigation/native';
import { api } from '../api/ApiService';
import { useAuth } from '../context/AuthContext';

export default function MedicinesScreen() {
  const { token } = useAuth();
  const [meds, setMeds] = useState([]);
  const [error, setError] = useState('');
  const [form, setForm] = useState({ name: '', dose: '', perDay: '', stock: '' });

  const load = async () => {
    try {
      setMeds(await api.getMedicines(token));
      setError('');
    } catch (e) {
      setError(e.message);
    }
  };
  useFocusEffect(useCallback(() => { load(); }, []));

  const handleAdd = async () => {
    const dose = Number(form.dose), perDay = Number(form.perDay), stock = Number(form.stock);
    if (!form.name.trim()) return setError('Nama obat wajib diisi');
    if (!(dose > 0)) return setError('Dosis harus lebih dari 0');
    if (!(perDay >= 1)) return setError('Frekuensi minimal 1 kali sehari');
    if (!(stock >= 0) || form.stock === '') return setError('Stok wajib diisi');
    try {
      await api.addMedicine(token, {
        name: form.name.trim(), dose_per_intake: dose, intakes_per_day: perDay, stock_units: stock,
      });
      setForm({ name: '', dose: '', perDay: '', stock: '' });
      load();
    } catch (e) {
      setError(e.message);
    }
  };

  return (
    <View style={styles.container}>
      <View style={styles.form}>
        <TextInput style={styles.input} placeholder="Nama obat" value={form.name}
          onChangeText={(v) => setForm({ ...form, name: v })} />
        <View style={styles.row}>
          <TextInput style={[styles.input, styles.third]} placeholder="Dosis" keyboardType="numeric"
            value={form.dose} onChangeText={(v) => setForm({ ...form, dose: v })} />
          <TextInput style={[styles.input, styles.third]} placeholder="x/hari" keyboardType="numeric"
            value={form.perDay} onChangeText={(v) => setForm({ ...form, perDay: v })} />
          <TextInput style={[styles.input, styles.third]} placeholder="Stok" keyboardType="numeric"
            value={form.stock} onChangeText={(v) => setForm({ ...form, stock: v })} />
        </View>
        {error ? <Text style={styles.error}>{error}</Text> : null}
        <TouchableOpacity style={styles.button} onPress={handleAdd}>
          <Text style={styles.buttonText}>Tambah Obat</Text>
        </TouchableOpacity>
      </View>

      <FlatList
        data={meds}
        keyExtractor={(item) => String(item.id)}
        ListEmptyComponent={<Text style={styles.empty}>Belum ada obat yang dicatat</Text>}
        renderItem={({ item }) => (
          <View style={styles.item}>
            <Text style={styles.name}>{item.name}</Text>
            <Text>{item.dose_per_intake} x {item.intakes_per_day}/hari · stok {item.stock_units}</Text>
          </View>
        )}
      />
    </View>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, padding: 16 },
  form: { backgroundColor: '#fff', padding: 12, borderRadius: 12, marginBottom: 12 },
  row: { flexDirection: 'row', justifyContent: 'space-between' },
  input: { borderWidth: 1, borderColor: '#ccc', borderRadius: 8, padding: 10, marginBottom: 8 },
  third: { width: '32%' },
  button: { backgroundColor: '#2e7d5b', padding: 12, borderRadius: 8, alignItems: 'center' },
  buttonText: { color: '#fff', fontWeight: 'bold' },
  error: { color: '#c0392b', marginBottom: 8 },
  item: { backgroundColor: '#fff', padding: 12, borderRadius: 8, marginBottom: 8 },
  name: { fontWeight: 'bold', fontSize: 16 },
  empty: { textAlign: 'center', color: '#888', marginTop: 24 },
});