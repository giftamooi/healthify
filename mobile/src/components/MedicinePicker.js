// Kolom "Nama obat" dengan dropdown pencarian dari katalog Healthify.
// Kalau obat tidak ada di daftar, pengguna bisa memilih "masukkan manual".
// onChange({ name, unit, form }); unit & form null bila diketik manual.
import { useEffect, useState } from 'react';
import { ActivityIndicator, Pressable, Text, View } from 'react-native';
import { Card, Icon, TextField } from './ui';
import { api } from '../api/ApiService';
import { useAuth } from '../context/AuthContext';
import { colors, font, text } from '../theme';

export default function MedicinePicker({ value, form, onChange, error }) {
  const { token } = useAuth();
  const [q, setQ] = useState(value || '');
  const [open, setOpen] = useState(false);
  const [results, setResults] = useState([]);
  const [loading, setLoading] = useState(false);
  const [failed, setFailed] = useState(false);
  const query = q.trim();

  useEffect(() => {
    if (!open || query.length < 2) { setResults([]); return undefined; }
    setLoading(true);
    const t = setTimeout(() => {
      api.searchMedicineCatalog(token, query)
        .then((r) => { setResults(r); setFailed(false); })
        .catch(() => { setResults([]); setFailed(true); })
        .finally(() => setLoading(false));
    }, 250); // tunggu berhenti mengetik
    return () => clearTimeout(t);
  }, [query, open, token]);

  const type = (t) => {
    setQ(t);
    setOpen(true);
    onChange({ name: t, unit: null, form: null });
  };
  const pick = (item) => {
    setQ(item.name);
    setOpen(false);
    onChange(item);
  };
  const manual = () => {
    setOpen(false);
    onChange({ name: query, unit: null, form: null });
  };

  return (
    <View style={{ gap: 6 }}>
      <TextField label="Nama obat" placeholder="Cari obat, contoh: salbu" value={q} onChangeText={type}
        onFocus={() => setOpen(true)} autoCorrect={false} error={error}
        help={form ? `Dipilih dari daftar · ${form}` : 'Ketik minimal 2 huruf untuk mencari'} />
      {open && query.length >= 2 ? (
        <Card style={{ paddingVertical: 4, overflow: 'hidden' }} accessibilityLabel="Hasil pencarian obat">
          {loading ? (
            <View style={{ flexDirection: 'row', alignItems: 'center', gap: 10, padding: 12 }}>
              <ActivityIndicator color={colors.primary} />
              <Text style={text.help}>Mencari…</Text>
            </View>
          ) : null}
          {!loading && results.map((item) => (
            <Pressable key={`${item.name}-${item.form}`} onPress={() => pick(item)} accessibilityRole="button"
              accessibilityLabel={`${item.name}, ${item.form}`}
              style={({ pressed }) => [{ flexDirection: 'row', alignItems: 'center', gap: 12, paddingVertical: 10, paddingHorizontal: 14 }, pressed && { backgroundColor: colors.mint }]}>
              <Icon name="pill" size={20} color={colors.primary} />
              <View style={{ flex: 1 }}>
                <Text style={{ fontFamily: font.black, fontSize: 15, color: colors.ink }}>{item.name}</Text>
                <Text style={text.help}>{item.form} · satuan {item.unit}</Text>
              </View>
            </Pressable>
          ))}
          {!loading && results.length === 0 ? (
            <Text style={[text.help, { paddingHorizontal: 14, paddingTop: 10 }]}>
              {failed ? 'Daftar obat sedang tidak bisa dibuka.' : 'Tidak ada di daftar.'}
            </Text>
          ) : null}
          {!loading ? (
            <Pressable onPress={manual} accessibilityRole="button"
              style={({ pressed }) => [{ flexDirection: 'row', alignItems: 'center', gap: 12, paddingVertical: 12, paddingHorizontal: 14, borderTopWidth: results.length ? 1.5 : 0, borderTopColor: colors.line }, pressed && { backgroundColor: colors.mint }]}>
              <Icon name="edit-2" size={18} color={colors.primary} />
              <Text style={{ flex: 1, fontFamily: font.xbold, fontSize: 15, color: colors.primary }}>Masukkan "{query}" secara manual</Text>
            </Pressable>
          ) : null}
        </Card>
      ) : null}
    </View>
  );
}
