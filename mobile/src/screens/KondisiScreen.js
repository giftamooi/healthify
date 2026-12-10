// Tab Kondisi: mood & WHO-5 dari Teduh + skor tidur kota dari TidurKu (lewat server Healthify)
import { useCallback, useRef, useState } from 'react';
import { Linking, Pressable, RefreshControl, ScrollView, Text, View } from 'react-native';
import { useFocusEffect } from '@react-navigation/native';
import Svg, { Circle, Path } from 'react-native-svg';
import { Banner, Card, Header, Icon, IconTile, KapsiTip, ProgressBar, Screen, StateCard, Toast } from '../components/ui';
import Kapsi from '../components/Kapsi';
import { api } from '../api/ApiService';
import { isOffline } from '../api/http';
import { useAuth } from '../context/AuthContext';
import { colors, font, text } from '../theme';
import { formatDays } from '../utils/validation';
import { hhmm, moodIndex, shortDate } from '../utils/format';
import { takeFlash } from '../utils/flash';

const FACES = ['Berat', 'Sedih', 'Biasa', 'Baik', 'Senang'];
const MOUTHS = ['M8 16q4-4 8 0', 'M8 15.5q4-2 8 0', 'M8 15h8', 'M8 14q4 3 8 0', 'M7 13q5 5 10 0'];

function SourceTag({ label, bg, fg }) {
  return (
    <View style={{ height: 24, paddingHorizontal: 9, borderRadius: 12, backgroundColor: bg, justifyContent: 'center' }}>
      <Text style={{ fontFamily: font.black, fontSize: 12, color: fg }}>{label}</Text>
    </View>
  );
}

function Notice({ message }) {
  return (
    <View style={{ flexDirection: 'row', alignItems: 'center', gap: 8, padding: 10, paddingHorizontal: 12, borderRadius: 12, backgroundColor: colors.amberTint }}>
      <Icon name="alert-circle" size={16} color={colors.amberText} />
      <Text style={{ flex: 1, fontFamily: font.xbold, fontSize: 13, color: colors.amberText }}>{message}</Text>
    </View>
  );
}

function MoodCard({ teduh }) {
  const idx = moodIndex(teduh.average_mood_7d);
  return (
    <Card style={{ padding: 16, gap: 12 }}>
      <View style={{ flexDirection: 'row', alignItems: 'center', gap: 10 }}>
        <IconTile name="smile" size={40} bg={colors.blueTint} fg={colors.blue} />
        <View style={{ flex: 1 }}>
          <Text style={text.h2}>Suasana hati</Text>
          <Text style={text.help}>
            Rata-rata 7 hari: <Text style={{ fontFamily: font.black, color: colors.ink }}>
              {teduh.average_mood_7d == null ? 'belum ada check-in' : `${formatDays(teduh.average_mood_7d)} / 5`}
            </Text>
          </Text>
        </View>
        <SourceTag label="Teduh" bg={colors.blueTint} fg={colors.blue} />
      </View>
      <View style={{ flexDirection: 'row' }} accessibilityLabel={idx == null ? 'Belum ada data mood' : `Mood rata-rata ${FACES[idx]}`}>
        {FACES.map((f, i) => {
          const active = i === idx;
          const fill = active ? colors.blue : idx != null && i < idx ? '#9DBEE0' : '#E4ECF3';
          return (
            <View key={f} style={{ flex: 1, alignItems: 'center', gap: 4 }}>
              <Svg width={40} height={40} viewBox="0 0 24 24">
                <Circle cx={12} cy={12} r={11} fill={fill} />
                <Circle cx={9} cy={10} r={1.3} fill="#fff" />
                <Circle cx={15} cy={10} r={1.3} fill="#fff" />
                <Path d={MOUTHS[i]} stroke="#fff" strokeWidth={1.6} fill="none" strokeLinecap="round" />
              </Svg>
              <Text style={{ fontFamily: active ? font.black : font.bold, fontSize: 11, color: active ? colors.blue : colors.muted }}>{f}</Text>
            </View>
          );
        })}
      </View>
      <View style={{ flexDirection: 'row', alignItems: 'center', padding: 10, paddingHorizontal: 12, borderRadius: 14, backgroundColor: colors.bg }}>
        <Text style={{ flex: 1, fontFamily: font.xbold, fontSize: 14, color: colors.ink }}>
          Skor WHO-5 terakhir{teduh.updated_at ? ` · ${shortDate(teduh.updated_at)}` : ''}
        </Text>
        <Text style={{ fontFamily: font.black, fontSize: 17, color: colors.ink }}>{teduh.latest_who5 == null ? '–' : `${Math.round(teduh.latest_who5)}/100`}</Text>
      </View>
    </Card>
  );
}

// Mood rata-rata warga kota dari Teduh (anonim, tanpa akun)
function CityMoodCard({ c }) {
  const ok = c.status === 'ok';
  const notes = {
    no_city: 'Isi kota di Profil kesehatan untuk melihat mood di kotamu.',
    not_enough_data: 'Pengguna Teduh di kotamu belum cukup (minimal 5 orang).',
    unsupported_city: 'Kotamu belum ada di daftar kota Teduh.',
    unavailable: 'Teduh sedang tidak merespons. Coba lagi nanti.',
    not_configured: 'Data Teduh belum tersedia.',
  };
  return (
    <Card style={{ padding: 16, gap: 10 }}>
      <View style={{ flexDirection: 'row', alignItems: 'center', gap: 10 }}>
        <IconTile name="users" size={40} bg={colors.blueTint} fg={colors.blue} />
        <View style={{ flex: 1 }}>
          <Text style={text.h2}>Mood di kotamu</Text>
          <Text style={text.help}>{c.city || 'Kota belum diisi'}</Text>
        </View>
        <SourceTag label="Teduh" bg={colors.blueTint} fg={colors.blue} />
      </View>
      {ok ? (
        <>
          <View style={{ flexDirection: 'row', alignItems: 'center', gap: 12 }}>
            <Text style={{ fontFamily: font.black, fontSize: 40, lineHeight: 46, color: colors.ink }}>
              {c.average_mood == null ? '–' : formatDays(c.average_mood)}
            </Text>
            <View style={{ flex: 1 }}>
              <ProgressBar pct={c.average_mood == null ? 0 : (c.average_mood / 5) * 100} color={colors.blue} track={colors.blueTint} />
              <Text style={[text.help, { marginTop: 4 }]}>
                rata-rata mood 7 hari / 5{c.mood_label ? ` · ${c.mood_label}` : ''}{c.users ? ` · ${c.users} pengguna` : ''}
              </Text>
            </View>
          </View>
          {c.average_who5 != null ? (
            <Text style={text.help}>Rata-rata skor WHO-5 warga kotamu: {Math.round(c.average_who5)}/100</Text>
          ) : null}
        </>
      ) : <Notice message={notes[c.status] || notes.not_configured} />}
    </Card>
  );
}

function SleepCard({ tidurku }) {
  const ok = tidurku.status === 'ok';
  const notes = {
    no_city: 'Isi kota di Profil kesehatan untuk melihat data tidur.',
    not_enough_data: 'Data tidur di kotamu belum cukup.',
    unavailable: 'TidurKu sedang tidak merespons. Coba lagi nanti.',
    not_configured: 'Data TidurKu belum tersedia.',
  };
  return (
    <Card style={{ padding: 16, gap: 10 }}>
      <View style={{ flexDirection: 'row', alignItems: 'center', gap: 10 }}>
        <IconTile name="moon" size={40} bg={colors.purpleTint} fg={colors.purple} />
        <View style={{ flex: 1 }}>
          <Text style={text.h2}>Tidur di kotamu</Text>
          <Text style={text.help}>{tidurku.city || 'Kota belum diisi'}</Text>
        </View>
        <SourceTag label="TidurKu" bg={colors.purpleTint} fg={colors.purple} />
      </View>
      {ok ? (
        <View style={{ flexDirection: 'row', alignItems: 'center', gap: 12 }}>
          <Text style={{ fontFamily: font.black, fontSize: 40, lineHeight: 46, color: colors.ink }}>{Math.round(tidurku.average_score)}</Text>
          <View style={{ flex: 1 }}>
            <ProgressBar pct={tidurku.average_score} color={colors.purpleBar} track={colors.purpleTint} />
            <Text style={[text.help, { marginTop: 4 }]}>skor tidur rata-rata / 100{tidurku.sample_size ? ` · ${tidurku.sample_size} pengguna` : ''}</Text>
          </View>
        </View>
      ) : <Notice message={notes[tidurku.status] || notes.not_configured} />}
      <Text style={[text.sub, { fontSize: 14, lineHeight: 19 }]}>Usahakan tidur 7–9 jam dan jauhkan layar 30 menit sebelum tidur.</Text>
    </Card>
  );
}

const hm = (m) => (m == null ? '-' : `${Math.floor(m / 60)} j ${String(Math.round(m % 60)).padStart(2, '0')} m`);

// Tidur pribadi dari akun TidurKu pengguna (bila disambungkan)
function PersonalSleepCard({ p, onLink }) {
  const has = p.nights_7d > 0;
  const notes = {
    expired: 'Login TidurKu sudah habis. Sambungkan lagi untuk data terbaru.',
    unavailable: 'TidurKu sedang tidak merespons. Menampilkan data terakhir.',
  };
  if (p.status === 'not_connected') {
    return (
      <Card style={{ padding: 16, gap: 10 }}>
        <View style={{ flexDirection: 'row', alignItems: 'center', gap: 10 }}>
          <IconTile name="moon" size={40} bg={colors.purpleTint} fg={colors.purple} />
          <View style={{ flex: 1 }}>
            <Text style={text.h2}>Tidurmu sendiri</Text>
            <Text style={text.help}>Sambungkan akun TidurKu untuk melihat lama tidurmu</Text>
          </View>
        </View>
        <Text onPress={onLink} accessibilityRole="button" style={{ fontFamily: font.black, fontSize: 15, color: colors.primary }}>Hubungkan TidurKu</Text>
      </Card>
    );
  }
  return (
    <Card style={{ padding: 16, gap: 10 }}>
      <View style={{ flexDirection: 'row', alignItems: 'center', gap: 10 }}>
        <IconTile name="moon" size={40} bg={colors.purpleTint} fg={colors.purple} />
        <View style={{ flex: 1 }}>
          <Text style={text.h2}>Tidurmu 7 hari terakhir</Text>
          <Text style={text.help}>{p.email || 'Akun TidurKu'}</Text>
        </View>
        <SourceTag label="TidurKu" bg={colors.purpleTint} fg={colors.purple} />
      </View>
      {notes[p.status] ? <Notice message={notes[p.status]} /> : null}
      {p.status === 'expired' ? (
        <Text onPress={onLink} accessibilityRole="button" style={{ fontFamily: font.black, fontSize: 15, color: colors.primary }}>Sambungkan lagi</Text>
      ) : null}
      {has ? (
        <>
          <View style={{ flexDirection: 'row', alignItems: 'flex-end', gap: 8 }}>
            <Text style={{ fontFamily: font.black, fontSize: 34, lineHeight: 40, color: colors.ink }}>{hm(p.average_minutes_7d)}</Text>
            <Text style={[text.help, { marginBottom: 6 }]}>rata-rata per hari</Text>
          </View>
          <ProgressBar pct={(p.enough_nights_7d / 7) * 100} color={colors.purpleBar} track={colors.purpleTint} />
          <Text style={text.help}>{p.enough_nights_7d} dari {p.nights_7d} hari tercatat tidur 7 jam atau lebih · terakhir {hm(p.last_night_minutes)}</Text>
        </>
      ) : p.status === 'connected' ? (
        <Notice message="Belum ada catatan tidur 7 hari terakhir di TidurKu." />
      ) : null}
    </Card>
  );
}

export default function KondisiScreen({ navigation }) {
  const { token } = useAuth();
  const [data, setData] = useState(null);
  const [error, setError] = useState(null);
  const [stale, setStale] = useState(false);
  const [updatedAt, setUpdatedAt] = useState(null);
  const [refreshing, setRefreshing] = useState(false);
  const [toast, setToast] = useState(null);
  const dataRef = useRef(null);

  const load = async () => {
    try {
      const d = await api.getWellbeing(token);
      dataRef.current = d;
      setData(d);
      setError(null);
      setStale(false);
      setUpdatedAt(new Date());
      if (d.points_earned) setToast((t) => t || { message: 'Misi cek kondisi selesai', points: d.points_earned });
    } catch (e) {
      if (dataRef.current && isOffline(e)) setStale(true);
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

  let body;
  if (!data && !error) {
    body = (
      <View style={{ alignItems: 'center', paddingTop: 40, gap: 8 }}>
        <Kapsi size={110} pose="sleepy" />
        <Text style={text.sub}>Kapsi lagi tanya Teduh dan TidurKu…</Text>
      </View>
    );
  } else if (error && !data) {
    body = <StateCard pose="sad" title="Kondisi gagal dimuat" message={error.message} actionLabel="Coba lagi" actionIcon="refresh-cw" onAction={load} />;
  } else {
    const t = data.teduh;
    let teduhPart;
    if (t.status === 'connected') teduhPart = <MoodCard teduh={t} />;
    else if (t.status === 'consent_revoked') {
      teduhPart = <StateCard pose="sad" title="Izin Teduh dicabut" kapsiSize={110}
        message="Data mood lama sudah dihapus dari Healthify. Hubungkan lagi kalau ingin memakainya."
        linkLabel="Hubungkan lagi" onLink={() => navigation.navigate('HubungkanTeduh')} />;
    } else if (t.status === 'not_connected') {
      teduhPart = <StateCard pose="heart" title="Hubungkan Teduh" kapsiSize={110}
        message="Lihat mood 7 hari dan skor WHO-5 dari Teduh di sini. Kamu yang memberi izin."
        actionLabel="Hubungkan Teduh" actionIcon="link" onAction={() => navigation.navigate('HubungkanTeduh')} />;
    } else {
      teduhPart = (
        <Card style={{ padding: 16, gap: 10 }}>
          <Text style={text.h2}>Suasana hati</Text>
          <Notice message={t.status === 'unavailable' ? 'Teduh sedang tidak merespons. Coba lagi nanti.' : 'Data Teduh belum tersedia.'} />
        </Card>
      );
    }
    body = (
      <>
        <KapsiTip pose="heart" size={76} text={data.message} />
        {teduhPart}
        {data.teduh_city ? <CityMoodCard c={data.teduh_city} /> : null}
        <SleepCard tidurku={data.tidurku} />
        {data.tidurku_personal ? <PersonalSleepCard p={data.tidurku_personal} onLink={() => navigation.navigate('HubungkanTidurku')} /> : null}
        <MedicineNotesCard notes={data.medicine_notes} disclaimer={data.medicine_disclaimer} />
        {data.show_support ? (
          <Pressable onPress={() => Linking.openURL(data.support_url)} accessibilityRole="link">
            <Card style={{ paddingVertical: 12, paddingHorizontal: 16, flexDirection: 'row', alignItems: 'center', gap: 12 }}>
              <Icon name="heart" size={20} color={colors.red} />
              <Text style={{ flex: 1, fontFamily: font.xbold, fontSize: 15, color: colors.ink }}>Butuh teman bicara? Healing119.id</Text>
              <Icon name="external-link" size={16} color={colors.muted} />
            </Card>
          </Pressable>
        ) : null}
        <Text style={[text.help, { textAlign: 'center' }]}>Bukan diagnosis. Healthify hanya menampilkan ringkasan dari Teduh dan TidurKu.</Text>
      </>
    );
  }

  return (
    <Screen>
      <Header title="Kondisimu" subtitle="Mood dari Teduh, tidur dari TidurKu" />
      {stale ? <Banner message={`Kamu offline. Menampilkan data terakhir (${hhmm(updatedAt)}).`} /> : null}
      <ScrollView contentContainerStyle={{ paddingHorizontal: 20, paddingBottom: 28, gap: 12 }}
        refreshControl={<RefreshControl refreshing={refreshing} onRefresh={() => { setRefreshing(true); load(); }} colors={[colors.primary]} />}>
        {body}
      </ScrollView>
      <Toast message={toast?.message} points={toast?.points} onHide={() => setToast(null)} />
    </Screen>
  );
}


// Efek obat ke tidur/mood, dicocokkan server dengan data Teduh dan TidurKu
function MedicineNotesCard({ notes, disclaimer }) {
  if (!notes?.length) return null;
  const source = { teduh: 'Cocok dengan data Teduh', tidurku: 'Cocok dengan data TidurKu' };
  return (
    <Card style={{ padding: 16, gap: 10 }}>
      <Text style={text.h2}>Obatmu & kondisimu</Text>
      {notes.map((n) => (
        <View key={n.medicine} style={{ flexDirection: 'row', gap: 10, alignItems: 'flex-start' }}>
          <Icon name={n.related_to ? 'alert-circle' : 'moon'} size={18} color={n.related_to ? colors.amberText : colors.purple} />
          <View style={{ flex: 1, gap: 2 }}>
            <Text style={{ fontFamily: font.bold, fontSize: 14, lineHeight: 19, color: colors.ink }}>{n.text}</Text>
            {n.related_to ? (
              <Text style={{ fontFamily: font.xbold, fontSize: 12, color: colors.amberText }}>{source[n.related_to]}</Text>
            ) : null}
          </View>
        </View>
      ))}
      {disclaimer ? <Text style={text.help}>{disclaimer}</Text> : null}
    </Card>
  );
}
