import { useCallback, useRef, useState } from 'react';
import { FlatList, Pressable, RefreshControl, Text, View } from 'react-native';
import { useFocusEffect } from '@react-navigation/native';
import { Banner, Button, Card, Header, Icon, IconTile, KapsiTip, ProgressBar, Screen, StateCard, Toast } from '../components/ui';
import ConfirmDialog from '../components/ConfirmDialog';
import Kapsi from '../components/Kapsi';
import { api } from '../api/ApiService';
import { isOffline } from '../api/http';
import { useAuth } from '../context/AuthContext';
import { colors, font, LOW_STOCK_DAYS, text } from '../theme';
import { formatDays } from '../utils/validation';
import { stockPct } from '../utils/format';
import { takeFlash } from '../utils/flash';

export default function MedicinesScreen({ navigation }) {
  const { token } = useAuth();
  const [meds, setMeds] = useState(null); // null = belum dimuat
  const [error, setError] = useState(null);
  const [stale, setStale] = useState(false);
  const [refreshing, setRefreshing] = useState(false);
  const [toast, setToast] = useState(null);
  const [toDelete, setToDelete] = useState(null);
  const [deleting, setDeleting] = useState(false);
  const [taking, setTaking] = useState(null);
  const [toTake, setToTake] = useState(null); // obat yang menunggu konfirmasi "sudah diminum"
  const [warn, setWarn] = useState(null);     // { med, message } bila server membalas 428 (terlalu dekat)
  const medsRef = useRef(null);

  const load = async () => {
    try {
      const list = await api.getMedicines(token);
      medsRef.current = list;
      setMeds(list);
      setError(null);
      setStale(false);
    } catch (e) {
      if (medsRef.current && isOffline(e)) setStale(true);
      else setError(e);
    } finally {
      setRefreshing(false);
    }
  };

  useFocusEffect(useCallback(() => {
    const f = takeFlash();
    if (f) setToast(f);
    load();
  }, [token]));

  // Pengaman salah pencet: konfirmasi dulu -> server cek jatah harian (409) dan jarak minum (428)
  const takeDose = async (m, confirm = false) => {
    setTaking(m.id);
    try {
      const r = await api.logIntake(token, m.id, confirm);
      setToTake(null);
      setWarn(null);
      setToast({
        message: `${m.name} dicatat (${r.taken_today}/${r.intakes_per_day} hari ini)`,
        points: r.points_earned,
        actionLabel: 'Batalkan',
        onAction: () => undoDose(m),
      });
      load();
    } catch (e) {
      setToTake(null);
      if (e.status === 428) {
        setWarn({ med: m, message: e.message });
      } else {
        setWarn(null);
        setToast({ message: e.status === 409 ? e.message : `Gagal mencatat: ${e.message}` });
        load();
      }
    } finally {
      setTaking(null);
    }
  };

  const undoDose = async (m) => {
    setToast(null);
    try {
      await api.undoIntake(token, m.id);
      setToast({ message: `Catatan ${m.name} dibatalkan, stok dikembalikan` });
      load();
    } catch (e) {
      setToast({ message: `Gagal membatalkan: ${e.message}` });
    }
  };

  const confirmDelete = async () => {
    setDeleting(true);
    try {
      await api.deleteMedicine(token, toDelete.id);
      setToast({ message: `${toDelete.name} dihapus` });
      setToDelete(null);
      load();
    } catch (e) {
      setToast({ message: `Gagal menghapus: ${e.message}` });
      setToDelete(null);
    } finally {
      setDeleting(false);
    }
  };

  const list = meds || [];
  const low = list.filter((m) => m.days_left != null && m.days_left < LOW_STOCK_DAYS).sort((a, b) => a.days_left - b.days_left);

  let content;
  if (meds === null && !error) {
    content = (
      <View style={{ flex: 1, alignItems: 'center', justifyContent: 'center', gap: 8 }}>
        <Kapsi size={110} pose="sleepy" />
        <Text style={text.sub}>Membuka lemari obat…</Text>
      </View>
    );
  } else if (error && !meds) {
    content = (
      <View style={{ flex: 1, justifyContent: 'center', paddingHorizontal: 20 }}>
        <StateCard pose="sad" title="Lemari obat gagal dibuka" message={error.message}
          actionLabel="Coba lagi" actionIcon="refresh-cw" onAction={() => { setError(null); load(); }} />
      </View>
    );
  } else if (list.length === 0) {
    content = (
      <View style={{ flex: 1, justifyContent: 'center', paddingHorizontal: 20 }}>
        <StateCard pose="clipboard" title="Lemarimu masih kosong"
          message="Catat obat rutinmu supaya Kapsi bisa menghitung sisa stok selama musim rawan."
          actionLabel="Tambah obat pertama" actionIcon="plus" onAction={() => navigation.navigate('AddMedicine')} />
      </View>
    );
  } else {
    content = (
      <FlatList
        data={list}
        keyExtractor={(m) => String(m.id)}
        contentContainerStyle={{ paddingHorizontal: 20, paddingBottom: 110, gap: 10 }}
        ListHeaderComponent={low.length ? (
          <View style={{ marginBottom: 2 }}>
            <KapsiTip pose="clipboard" size={70} text={`${low[0].name} hampir habis. Isi ulang sebelum musim hujan, ya!`} />
          </View>
        ) : null}
        refreshControl={<RefreshControl refreshing={refreshing} onRefresh={() => { setRefreshing(true); load(); }} colors={[colors.primary]} />}
        renderItem={({ item }) => (
          <MedicineCard med={item} busy={taking === item.id} onTake={() => setToTake(item)} onDelete={() => setToDelete(item)}
            onEdit={() => navigation.navigate('AddMedicine', { med: item })} />
        )}
      />
    );
  }

  return (
    <Screen>
      <Header title="Lemari obat" subtitle={list.length ? `${list.length} obat dicatat` : 'Belum ada obat yang dicatat'} />
      {stale ? <Banner message="Kamu offline. Menampilkan daftar terakhir." /> : null}
      <View style={{ flex: 1 }}>
        {content}
        {list.length > 0 ? (
          <Button title="Tambah obat" icon="plus" onPress={() => navigation.navigate('AddMedicine')}
            style={{ position: 'absolute', right: 20, bottom: 18, borderRadius: 28, height: 56 }} />
        ) : null}
        <Toast message={toast?.message} points={toast?.points} onHide={() => setToast(null)} bottom={86}
          actionLabel={toast?.actionLabel} onAction={toast?.onAction} />
      </View>
      <ConfirmDialog visible={!!toDelete} busy={deleting}
        title={`Hapus ${toDelete?.name ?? ''}?`}
        message="Data stok obat ini akan dihapus dan skor kesiapan dihitung ulang."
        onConfirm={confirmDelete} onCancel={() => setToDelete(null)} />
      <ConfirmDialog visible={!!toTake} busy={taking === toTake?.id} pose="clipboard" variant="primary"
        title={`Catat minum ${toTake?.name ?? ''}?`}
        message={toTake ? `${formatDays(toTake.dose_per_intake)} ${toTake.unit || 'dosis'} · hari ini sudah ${toTake.taken_today ?? 0} dari ${toTake.intakes_per_day} kali` : ''}
        confirmLabel="Ya, sudah" onConfirm={() => takeDose(toTake)} onCancel={() => setToTake(null)} />
      <ConfirmDialog visible={!!warn} busy={taking === warn?.med.id} pose="sad" variant="danger"
        title="Tunggu dulu"
        message={`${warn?.message ?? ''}\nIkuti jadwal dari dokter atau label obat.`}
        confirmLabel="Tetap catat" onConfirm={() => takeDose(warn.med, true)} onCancel={() => setWarn(null)} />
    </Screen>
  );
}

function MedicineCard({ med, onTake, onDelete, onEdit, busy }) {
  const low = med.days_left != null && med.days_left < LOW_STOCK_DAYS;
  const takenToday = med.taken_today ?? 0;
  const doneToday = takenToday >= med.intakes_per_day;
  const mental = med.category === 'mental';
  const tone = low ? colors.red : colors.primary;
  return (
    <Card style={{ padding: 14, gap: 10 }}>
      <View style={{ flexDirection: 'row', alignItems: 'center', gap: 12 }}>
        <IconTile name="pill" size={46} bg={low ? colors.redTint : colors.mint} fg={tone} />
        <View style={{ flex: 1, minWidth: 0 }}>
          <View style={{ flexDirection: 'row', alignItems: 'center', gap: 8, flexWrap: 'wrap' }}>
            <Text style={{ fontFamily: font.black, fontSize: 17, color: colors.ink }}>{med.name}</Text>
            {low ? (
              <View style={{ height: 24, paddingHorizontal: 9, borderRadius: 12, backgroundColor: colors.redTint, justifyContent: 'center' }}>
                <Text style={{ fontFamily: font.black, fontSize: 12, color: colors.red }}>Menipis</Text>
              </View>
            ) : null}
            <View style={{ height: 24, paddingHorizontal: 9, borderRadius: 12, justifyContent: 'center',
              backgroundColor: mental ? colors.purpleTint : colors.blueTint }}>
              <Text style={{ fontFamily: font.black, fontSize: 12, color: mental ? colors.purple : colors.blue }}>
                {mental ? 'Mental' : 'Fisik'}
              </Text>
            </View>
          </View>
          <Text style={text.help}>{formatDays(med.dose_per_intake)} {med.unit || 'dosis'} × {med.intakes_per_day}/hari · stok {formatDays(med.stock_units)}</Text>
          {med.side_effects?.length ? (
            <View style={{ flexDirection: 'row', alignItems: 'center', gap: 5, marginTop: 2 }}>
              <Icon name="moon" size={13} color={colors.purple} />
              <Text style={[text.help, { flex: 1, color: colors.purple }]}>{med.side_effects.join(', ')}</Text>
            </View>
          ) : null}
        </View>
        <Pressable onPress={onEdit} accessibilityRole="button" accessibilityLabel={`Edit ${med.name}`} hitSlop={6}
          style={{ width: 44, height: 44, borderRadius: 12, alignItems: 'center', justifyContent: 'center' }}>
          <Icon name="edit-2" size={19} color={colors.muted} />
        </Pressable>
        <Pressable onPress={onDelete} accessibilityRole="button" accessibilityLabel={`Hapus ${med.name}`} hitSlop={6}
          style={{ width: 44, height: 44, borderRadius: 12, alignItems: 'center', justifyContent: 'center' }}>
          <Icon name="trash-2" size={20} color={colors.muted} />
        </Pressable>
      </View>
      <View style={{ flexDirection: 'row', alignItems: 'center', gap: 10 }}>
        <ProgressBar pct={stockPct(med.days_left)} color={low ? colors.red : colors.leaf} />
        <Text style={{ fontFamily: font.black, fontSize: 13, color: tone, minWidth: 64, textAlign: 'right' }}>±{formatDays(med.days_left)} hari</Text>
      </View>
      <Button title={doneToday ? `Jatah hari ini selesai (${takenToday}/${med.intakes_per_day})` : `Sudah diminum (${takenToday}/${med.intakes_per_day})`}
        icon="check" variant="secondary" height={44} loading={busy} onPress={onTake}
        disabled={med.stock_units <= 0 || doneToday} />
    </Card>
  );
}
