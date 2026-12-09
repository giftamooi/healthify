import { useState } from 'react';
import { KeyboardAvoidingView, Platform, Pressable, ScrollView, Text, View } from 'react-native';
import { Button, Chip, Header, Icon, Screen, TextField } from '../components/ui';
import Kapsi from '../components/Kapsi';
import MedicinePicker from '../components/MedicinePicker';
import { api } from '../api/ApiService';
import { useAuth } from '../context/AuthContext';
import { colors, font, text } from '../theme';
import { formatDays, hasErrors, stockDays, toNumber, validateMedicine } from '../utils/validation';
import { setFlash } from '../utils/flash';

// Satu form untuk dua mode: tambah obat baru, atau edit obat (route.params.med terisi)
export default function AddMedicineScreen({ navigation, route }) {
  const editing = route?.params?.med ?? null;
  const { token } = useAuth();
  const [form, setForm] = useState(editing ? {
    name: editing.name, unit: editing.unit, medForm: null,
    dose: String(editing.dose_per_intake), perDay: editing.intakes_per_day, stock: String(editing.stock_units),
    category: editing.category || 'fisik', sideEffects: editing.side_effects || [],
  } : { name: '', unit: null, medForm: null, dose: '', perDay: 1, stock: '', category: 'fisik', sideEffects: [] });
  const [errors, setErrors] = useState({});
  const [formError, setFormError] = useState('');
  const [saving, setSaving] = useState(false);
  const set = (k) => (v) => setForm({ ...form, [k]: v });
  const step = (d) => setForm({ ...form, perDay: Math.min(12, Math.max(1, form.perDay + d)) });

  const days = stockDays(form.stock, form.dose, form.perDay);

  const save = async () => {
    const e = validateMedicine(form);
    setErrors(e);
    setFormError('');
    if (hasErrors(e)) return;
    setSaving(true);
    try {
      const name = form.name.trim();
      if (editing) {
        await api.updateMedicine(token, editing.id, {
          dose_per_intake: toNumber(form.dose),
          intakes_per_day: form.perDay,
          stock_units: toNumber(form.stock),
          category: form.category,
        });
        setFlash({ message: `${name} diperbarui` });
        navigation.goBack();
        return;
      }
      const res = await api.addMedicine(token, {
        name,
        unit: form.unit,
        dose_per_intake: toNumber(form.dose),
        intakes_per_day: form.perDay,
        stock_units: toNumber(form.stock),
        category: form.category,
      });
      setFlash({ message: `${name} ditambahkan`, points: res.points_earned });
      navigation.goBack();
    } catch (err) {
      setFormError(err.message);
      setSaving(false);
    }
  };

  return (
    <Screen edges={['top', 'bottom']}>
      <KeyboardAvoidingView style={{ flex: 1 }} behavior={Platform.OS === 'ios' ? 'padding' : undefined}>
        <ScrollView contentContainerStyle={{ flexGrow: 1 }} keyboardShouldPersistTaps="handled">
          <Header title={editing ? 'Edit obat' : 'Tambah obat'}
            subtitle={editing ? 'Ubah stok setelah beli lagi, atau sesuaikan jadwal.' : 'Kapsi bantu hitung sisa stok.'}
            onBack={() => navigation.goBack()}
            right={<Kapsi size={76} pose="clipboard" />} />
          <View style={{ flex: 1, paddingHorizontal: 20, paddingTop: 4, paddingBottom: 24, gap: 14 }}>
            {editing ? (
              <View style={{ gap: 6 }}>
                <Text style={text.label}>Nama obat</Text>
                <View style={{ height: 52, borderRadius: 16, paddingHorizontal: 14, justifyContent: 'center', backgroundColor: colors.mint }}>
                  <Text style={{ fontFamily: font.black, fontSize: 16, color: colors.ink }}>{form.name}</Text>
                </View>
                <Text style={text.help}>Nama tidak bisa diubah. Untuk obat lain, tambahkan obat baru.</Text>
              </View>
            ) : (
            <MedicinePicker value={form.name} form={form.medForm} error={errors.name}
              onChange={(m) => setForm((f) => ({
                ...f, name: m.name, unit: m.unit, medForm: m.form,
                // dari katalog: kategori & efek ikut terisi; diketik manual: kategori tetap pilihan pengguna
                category: m.category || f.category, sideEffects: m.side_effects || [],
              }))} />
            )}
            <View style={{ gap: 6 }}>
              <Text style={text.label}>Kategori obat</Text>
              <View style={{ flexDirection: 'row', gap: 8 }}>
                <Chip label="Fisik" icon="activity" selected={form.category === 'fisik'} onPress={() => set('category')('fisik')} />
                <Chip label="Mental" icon="smile" selected={form.category === 'mental'} onPress={() => set('category')('mental')} />
              </View>
              {form.sideEffects.length ? (
                <View style={{ padding: 12, borderRadius: 14, backgroundColor: colors.purpleTint, flexDirection: 'row', gap: 8, alignItems: 'flex-start' }}>
                  <Icon name="moon" size={18} color={colors.purple} />
                  <Text style={{ flex: 1, fontFamily: font.bold, fontSize: 13, lineHeight: 18, color: colors.purple }}>
                    Menurut label, obat ini {form.sideEffects.join(' dan ')}. Kapsi akan mencocokkannya dengan data tidur dan mood-mu. Bukan saran medis.
                  </Text>
                </View>
              ) : null}
            </View>
            <TextField label="Dosis per minum" placeholder="contoh: 1" keyboardType="decimal-pad" value={form.dose}
              onChangeText={set('dose')} error={errors.dose} help={form.unit ? `Berapa ${form.unit} tiap kali minum` : 'Unit tiap kali minum (tablet, semprot, dll.)'} />
            <View style={{ gap: 6 }}>
              <Text style={text.label}>Berapa kali sehari</Text>
              <View style={{ flexDirection: 'row', alignItems: 'center', gap: 10 }}>
                <StepBtn icon="minus" label="Kurangi" onPress={() => step(-1)} />
                <View style={{ flex: 1, height: 52, borderRadius: 16, borderWidth: 2, borderColor: colors.inputBorder, backgroundColor: colors.white, alignItems: 'center', justifyContent: 'center' }}
                  accessibilityLabel={`${form.perDay} kali sehari`}>
                  <Text style={{ fontFamily: font.black, fontSize: 22, color: colors.ink }}>{form.perDay}×</Text>
                </View>
                <StepBtn icon="plus" label="Tambah" onPress={() => step(1)} />
              </View>
              {errors.perDay ? <Text style={text.error}>{errors.perDay}</Text> : null}
            </View>
            <TextField label="Stok saat ini" placeholder="contoh: 6" keyboardType="decimal-pad" value={form.stock}
              onChangeText={set('stock')} error={errors.stock} help={`Total ${form.unit || 'unit'} yang kamu punya sekarang`} />
            {days != null ? (
              <View style={{ padding: 12, paddingHorizontal: 14, borderRadius: 16, backgroundColor: colors.mint, flexDirection: 'row', gap: 10, alignItems: 'center' }}>
                <Icon name="info" size={20} color={colors.primary} />
                <Text style={{ flex: 1, fontFamily: font.bold, fontSize: 14, lineHeight: 19, color: colors.primaryDark }}>
                  Dengan {form.perDay}× sehari, stok {form.stock} {form.unit || 'unit'} cukup untuk ±{formatDays(days)} hari.
                </Text>
              </View>
            ) : null}
            <View style={{ flex: 1 }} />
            {formError ? <Text style={text.error}>{formError}</Text> : null}
            <Button title={editing ? 'Simpan perubahan' : 'Simpan obat'} onPress={save} loading={saving} />
          </View>
        </ScrollView>
      </KeyboardAvoidingView>
    </Screen>
  );
}

function StepBtn({ icon, label, onPress }) {
  return (
    <Pressable onPress={onPress} accessibilityRole="button" accessibilityLabel={label}
      style={({ pressed }) => [{ width: 52, height: 52, borderRadius: 14, borderWidth: 2, borderColor: '#E1EBDA', borderBottomWidth: 4, backgroundColor: colors.white, alignItems: 'center', justifyContent: 'center' },
        pressed && { transform: [{ translateY: 2 }], borderBottomWidth: 2 }]}>
      <Icon name={icon} size={22} />
    </Pressable>
  );
}