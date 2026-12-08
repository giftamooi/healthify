import { useCallback, useRef, useState } from 'react';
import { RefreshControl, ScrollView, Text, View } from 'react-native';
import { useFocusEffect } from '@react-navigation/native';
import { Banner, Card, CheckButton, Icon, IconTile, Points, ProgressBar, Screen, Skeleton, StateCard, StatPill, Toast } from '../components/ui';
import Kapsi, { Hills } from '../components/Kapsi';
import { api, isIncompleteProfile } from '../api/ApiService';
import { isOffline } from '../api/http';
import { useAuth } from '../context/AuthContext';
import { colors, font, levelStyle, text } from '../theme';
import { dateLabel, dayLong, dayShort, hhmm } from '../utils/format';
import { takeFlash } from '../utils/flash';

// Ke mana tiap misi membawa pengguna
const QUEST_TARGET = { intake: 'Obat', medicine_added: 'AddMedicine', pharmacy_check: 'Apotek', wellbeing_check: 'Kondisi', profile_complete: 'EditProfile' };
const QUEST_ICON = {
  intake: ['pill', colors.mint, colors.primary],
  medicine_added: ['pill', colors.mint, colors.primary],
  pharmacy_check: ['map-pin', colors.redTint, colors.red],
  wellbeing_check: ['heart', colors.blueTint, colors.blue],
  profile_complete: ['user', colors.mint, colors.primary],
};

export default function HomeScreen({ navigation }) {
  const { token, email } = useAuth();
  const [data, setData] = useState(null);
  const [quests, setQuests] = useState(null);
  const [progress, setProgress] = useState(null);
  const [error, setError] = useState(null);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [stale, setStale] = useState(false);
  const [updatedAt, setUpdatedAt] = useState(null);
  const [toast, setToast] = useState(null);
  const dataRef = useRef(null);

  const load = async () => {
    // misi & poin tidak wajib: kalau gagal, beranda tetap tampil
    api.getQuests(token).then(setQuests).catch(() => {});
    api.getProgress(token).then(setProgress).catch(() => {});
    try {
      const d = await api.getReadiness(token);
      dataRef.current = d;
      setData(d);
      setError(null);
      setStale(false);
      setUpdatedAt(new Date());
    } catch (e) {
      if (dataRef.current && isOffline(e)) setStale(true); // tetap tampilkan data terakhir
      else { setError(e); setData(null); dataRef.current = null; }
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  };

  useFocusEffect(useCallback(() => {
    const f = takeFlash();
    if (f) setToast(f);
    load();
  }, [token]));

  const onRefresh = () => { setRefreshing(true); load(); };
  const name = email ? email.split('@')[0] : '';

  const topBar = (
    <View style={{ paddingHorizontal: 20, paddingTop: 8, paddingBottom: 10, flexDirection: 'row', alignItems: 'center', gap: 10 }}>
      <View style={{ width: 42, height: 42, borderRadius: 21, backgroundColor: colors.primary, alignItems: 'center', justifyContent: 'center' }}>
        <Text style={{ fontFamily: font.black, fontSize: 18, color: colors.white }}>{(name[0] || '?').toUpperCase()}</Text>
      </View>
      <View style={{ flex: 1 }}>
        <Text style={[text.help, { fontFamily: font.bold }]}>{dateLabel()}</Text>
        <Text style={{ fontFamily: font.black, fontSize: 22, lineHeight: 26, color: colors.ink }} numberOfLines={1}>Halo, {name}!</Text>
      </View>
      <StatPill icon="fire" iconColor={colors.flame} value={progress?.streak_days ?? '–'} label={`Beruntun ${progress?.streak_days ?? 0} hari`} />
      <StatPill icon="leaf" iconColor={colors.leaf} value={progress?.points ?? '–'} label={`${progress?.points ?? 0} poin daun`} />
    </View>
  );

  const questList = quests ? (
    <View style={{ gap: 8 }}>
      <View style={{ flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between' }}>
        <Text style={[text.h2, { fontSize: 18 }]}>Misi hari ini</Text>
        <Text style={[text.help, { fontFamily: font.xbold, fontSize: 14 }]}>{quests.done_count} dari {quests.quests.length} selesai</Text>
      </View>
      {quests.quests.map((q) => {
        const [ic, bg, fg] = QUEST_ICON[q.id] || QUEST_ICON.intake;
        return (
          <Card key={q.id} style={{ paddingVertical: 10, paddingHorizontal: 12, flexDirection: 'row', alignItems: 'center', gap: 12, opacity: q.done ? 0.75 : 1 }}>
            <IconTile name={ic} bg={bg} fg={fg} />
            <View style={{ flex: 1 }}>
              <Text style={{ fontFamily: font.black, fontSize: 16, color: colors.ink, textDecorationLine: q.done ? 'line-through' : 'none' }}>{q.title}</Text>
              <Text style={text.help}>{q.subtitle}</Text>
            </View>
            <Points value={q.points} />
            <CheckButton done={q.done} arrow label={q.done ? `${q.title}, selesai` : `Kerjakan: ${q.title}`}
              onPress={() => navigation.navigate(QUEST_TARGET[q.id] || 'Beranda')} />
          </Card>
        );
      })}
    </View>
  ) : null;

  // 1) memuat pertama kali
  if (loading && !data) {
    return (
      <Screen>
        {topBar}
        <View style={{ paddingHorizontal: 20, gap: 12 }} accessibilityLabel="Memuat skor">
          <Card style={{ padding: 18, flexDirection: 'row', alignItems: 'center', gap: 14 }}>
            <Kapsi size={100} pose="sleepy" />
            <View style={{ flex: 1, gap: 6 }}>
              <Text style={text.h2}>Kapsi lagi cek cuaca…</Text>
              <Text style={text.help}>Mengambil prakiraan 7 hari dari Open-Meteo</Text>
            </View>
          </Card>
          <Card style={{ padding: 16, gap: 12 }}>
            <Skeleton width="40%" height={16} />
            <View style={{ flexDirection: 'row', justifyContent: 'space-between' }}>
              {[0, 1, 2, 3, 4, 5, 6].map((i) => <Skeleton key={i} width={36} height={36} r={18} />)}
            </View>
          </Card>
          {[0, 1].map((i) => (
            <Card key={i} style={{ padding: 14, flexDirection: 'row', alignItems: 'center', gap: 12 }}>
              <Skeleton width={44} height={44} r={14} />
              <View style={{ flex: 1, gap: 8 }}><Skeleton width="60%" height={14} /><Skeleton width="40%" height={12} /></View>
            </Card>
          ))}
        </View>
      </Screen>
    );
  }

  // 2) profil belum lengkap / 3) galat
  if (error && !data) {
    const incomplete = isIncompleteProfile(error);
    return (
      <Screen>
        {topBar}
        <ScrollView contentContainerStyle={{ flexGrow: 1, padding: 20, paddingTop: 8, gap: 12, justifyContent: incomplete ? 'flex-start' : 'center' }}
          refreshControl={<RefreshControl refreshing={refreshing} onRefresh={onRefresh} colors={[colors.primary]} />}>
          {incomplete ? (
            <>
              <StateCard pose="map" title="Lengkapi profil dulu, yuk"
                message="Kapsi butuh lokasimu untuk mengambil prakiraan cuaca. Kerentanan membuat skor lebih akurat."
                actionLabel="Isi profil" onAction={() => navigation.navigate('EditProfile')} />
              {questList}
            </>
          ) : (
            <StateCard pose="sad" title={isOffline(error) ? 'Kamu sedang offline' : 'Ups, server tidak menjawab'}
              message={`${error.message}. Cek koneksi, lalu coba lagi.`}
              actionLabel="Coba lagi" actionIcon="refresh-cw" onAction={() => { setLoading(true); load(); }} />
          )}
        </ScrollView>
      </Screen>
    );
  }

  // 4) data normal
  const lv = levelStyle(data.risk_level);
  const score = Math.max(0, Math.min(100, Number(data.risk_score) || 0));
  const days = data.days || [];

  return (
    <Screen>
      {topBar}
      {stale ? <Banner message={`Kamu offline. Menampilkan data terakhir (${hhmm(updatedAt)}).`} /> : null}
      <ScrollView contentContainerStyle={{ paddingHorizontal: 20, paddingTop: 4, paddingBottom: 28, gap: 12 }}
        refreshControl={<RefreshControl refreshing={refreshing} onRefresh={onRefresh} colors={[colors.primary]} tintColor={colors.primary} />}>
        {/* kartu skor risiko */}
        <View style={{ borderRadius: 24, overflow: 'hidden', borderWidth: 1.5, borderColor: colors.line, borderBottomWidth: 4 }}>
          <Hills height={240} />
          <View style={{ padding: 16, paddingTop: 14, gap: 8 }}>
            <View style={{ flexDirection: 'row', alignItems: 'flex-start' }}>
              <View style={{ flex: 1, gap: 2 }} accessibilityLabel={`Skor risiko ${score} dari 100, ${lv.label}`}>
                <Text style={{ fontFamily: font.xbold, fontSize: 13, color: colors.primaryDark }}>Skor risiko 7 hari</Text>
                <View style={{ flexDirection: 'row', alignItems: 'baseline', gap: 4 }}>
                  <Text style={{ fontFamily: font.black, fontSize: 52, lineHeight: 58, letterSpacing: -2, color: lv.text }}>{score}</Text>
                  <Text style={{ fontFamily: font.xbold, fontSize: 16, color: colors.muted }}>/100</Text>
                </View>
                <View style={{ alignSelf: 'flex-start', height: 28, paddingHorizontal: 12, borderRadius: 14, backgroundColor: lv.tint, borderWidth: 1.5, borderColor: colors.white, justifyContent: 'center' }}>
                  <Text style={{ fontFamily: font.black, fontSize: 13, color: lv.text }}>{lv.label}</Text>
                </View>
              </View>
              <Kapsi size={104} pose={lv.pose} />
            </View>
            <ProgressBar pct={score} color={lv.color} track="rgba(255,255,255,0.8)" />
            <View style={{ backgroundColor: colors.white, borderRadius: 14, paddingVertical: 9, paddingHorizontal: 12 }}>
              <Text style={{ fontFamily: font.bold, fontSize: 14, lineHeight: 19, color: colors.ink }}>{data.advice}</Text>
            </View>
          </View>
        </View>

        {/* peta 7 hari */}
        {days.length ? (
          <Card style={{ paddingVertical: 14, paddingHorizontal: 16, gap: 10 }}>
            <View style={{ flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between' }}>
              <Text style={[text.h2, { fontSize: 16 }]}>Peta 7 hari</Text>
              <View style={{ flexDirection: 'row', gap: 10 }}>
                <Legend icon="cloud-rain" color={colors.blue} label="hujan" />
                <Legend icon="droplet" color={colors.amberText} label="lembab" />
              </View>
            </View>
            <View style={{ flexDirection: 'row', alignItems: 'flex-start' }}>
              {days.map((d, i) => {
                const kind = d.rainy ? 'rain' : d.humid ? 'humid' : 'clear';
                const [bg, fg, icon] = { rain: [colors.blueTint, colors.blue, 'cloud-rain'], humid: [colors.amberTint, colors.amberText, 'droplet'], clear: [colors.white, colors.primary, 'sun'] }[kind];
                const runout = d.date === data.stock_runs_out_on;
                const today = i === 0;
                return (
                  <View key={d.date} style={{ flexDirection: 'row', flex: i < days.length - 1 ? 1 : 0 }}>
                    <View style={{ width: 36, alignItems: 'center', gap: 4 }}
                      accessibilityLabel={`${dayLong(d.date)}: ${kind === 'rain' ? 'hujan' : kind === 'humid' ? 'lembab' : 'cerah'}${runout ? ', stok habis' : ''}`}>
                      <View style={{ width: 36, height: 36, borderRadius: 18, backgroundColor: bg, alignItems: 'center', justifyContent: 'center',
                        borderWidth: today || runout ? 3 : 2, borderColor: runout ? colors.red : today ? colors.primary : colors.line }}>
                        <Icon name={icon} size={16} color={fg} />
                      </View>
                      <Text style={{ fontFamily: today ? font.black : font.bold, fontSize: 11, color: runout ? colors.red : today ? colors.primary : colors.muted }}>{dayShort(d.date)}</Text>
                    </View>
                    {i < days.length - 1 ? (
                      <View style={{ flex: 1, height: 0, marginTop: 17, borderTopWidth: 3, borderColor: '#D5E3CC' }} />
                    ) : null}
                  </View>
                );
              })}
            </View>
            {data.stock_runs_out_on ? (
              <View style={{ flexDirection: 'row', alignItems: 'center', gap: 6 }}>
                <View style={{ width: 8, height: 8, borderRadius: 4, backgroundColor: colors.red }} />
                <Text style={{ fontFamily: font.xbold, fontSize: 13, color: colors.red }}>Stok obat habis sekitar {dayLong(data.stock_runs_out_on)}</Text>
              </View>
            ) : null}
          </Card>
        ) : null}

        {questList}

        <Text style={[text.help, { textAlign: 'center' }]}>
          {data.disclaimer}
          {updatedAt ? `\nDiperbarui ${hhmm(updatedAt)} · tarik ke bawah untuk memperbarui` : ''}
        </Text>
      </ScrollView>
      <Toast message={toast?.message} points={toast?.points} onHide={() => setToast(null)} />
    </Screen>
  );
}

function Legend({ icon, color, label }) {
  return (
    <View style={{ flexDirection: 'row', alignItems: 'center', gap: 3 }}>
      <Icon name={icon} size={13} color={color} />
      <Text style={{ fontFamily: font.bold, fontSize: 12, color }}>{label}</Text>
    </View>
  );
}
