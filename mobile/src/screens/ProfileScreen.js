import { useCallback, useState } from 'react';
import { Pressable, ScrollView, Text, View } from 'react-native';
import { useFocusEffect } from '@react-navigation/native';
import { Button, Card, Icon, IconTile, ProgressBar, Screen, StateCard, Toast, VULNS } from '../components/ui';
import { Hills } from '../components/Kapsi';
import { api } from '../api/ApiService';
import { useAuth } from '../context/AuthContext';
import { colors, font, text } from '../theme';
import { levelPct } from '../utils/format';
import { describePlace } from '../utils/location';
import { takeFlash } from '../utils/flash';

const BADGE_STYLE = {
  streak_5: ['award', colors.amberTint, colors.amberText],
  profile_complete: ['shield', colors.mint, colors.primary],
  stock_safe_7: ['pill', colors.mint, colors.primary],
  teduh_linked: ['heart', colors.blueTint, colors.blue],
};

export default function ProfileScreen({ navigation }) {
  const { token, email, logout } = useAuth();
  const [profile, setProfile] = useState(null);
  const [place, setPlace] = useState(null);
  const [progress, setProgress] = useState(null);
  const [links, setLinks] = useState(null);
  const [error, setError] = useState(null);
  const [toast, setToast] = useState(null);

  const load = async () => {
    try {
      const [p, pr, ln] = await Promise.all([
        api.getProfile(token),
        api.getProgress(token).catch(() => null),
        api.getIntegrations(token).catch(() => null),
      ]);
      setProfile(p);
      setProgress(pr);
      setLinks(ln);
      setError(null);
      if (p.latitude != null) setPlace(await describePlace(p.latitude, p.longitude));
    } catch (e) {
      setError(e);
    }
  };
  useFocusEffect(useCallback(() => {
    const f = takeFlash();
    if (f) setToast(f);
    load();
  }, [token]));

  const unlink = async () => {
    try {
      await api.unlinkTeduh(token);
      setToast({ message: 'Teduh diputuskan' });
      load();
    } catch (e) {
      setToast({ message: `Gagal: ${e.message}` });
    }
  };

  const unlinkSleep = async () => {
    try {
      await api.unlinkTidurku(token);
      setToast({ message: 'Akun TidurKu diputuskan' });
      load();
    } catch (e) {
      setToast({ message: `Gagal: ${e.message}` });
    }
  };

  const initial = (email || '?')[0].toUpperCase();
  const vulnLabels = VULNS.filter((v) => profile?.vulnerabilities?.includes(v.value)).map((v) => v.label);

  return (
    <Screen edges={[]}>
      <ScrollView contentContainerStyle={{ flexGrow: 1, paddingBottom: 24 }}>
        {/* kepala profil + level */}
        <View style={{ paddingTop: 64, paddingHorizontal: 20, paddingBottom: 18, overflow: 'hidden', borderBottomLeftRadius: 28, borderBottomRightRadius: 28 }}>
          <Hills height={220} />
          <View style={{ flexDirection: 'row', alignItems: 'center', gap: 14 }}>
            <View style={{ width: 64, height: 64, borderRadius: 32, backgroundColor: colors.primary, borderWidth: 3, borderColor: colors.white, alignItems: 'center', justifyContent: 'center' }}>
              <Text style={{ fontFamily: font.black, fontSize: 26, color: colors.white }}>{initial}</Text>
            </View>
            <View style={{ flex: 1 }}>
              <Text style={[text.title, { fontSize: 19 }]} numberOfLines={1}>{email}</Text>
              {progress ? (
                <>
                  <Text style={{ fontFamily: font.xbold, fontSize: 14, color: colors.primaryDark, marginTop: 2 }}>Level {progress.level} · {progress.title}</Text>
                  <View style={{ flexDirection: 'row', alignItems: 'center', gap: 8, marginTop: 6 }}
                    accessibilityLabel={`${progress.points} dari ${progress.next_level_at} poin menuju level berikutnya`}>
                    <ProgressBar pct={levelPct(progress)} track={colors.white} />
                    <Text style={{ fontFamily: font.xbold, fontSize: 12, color: colors.primaryDark }}>{progress.points}/{progress.next_level_at}</Text>
                  </View>
                </>
              ) : null}
            </View>
          </View>
        </View>

        <View style={{ paddingHorizontal: 20, paddingTop: 12, gap: 12, flex: 1 }}>
          {error ? (
            <StateCard pose="sad" title="Profil gagal dimuat" message={error.message} actionLabel="Coba lagi" actionIcon="refresh-cw" onAction={load} kapsiSize={100} />
          ) : null}

          {progress ? (
            <Card style={{ paddingVertical: 14, paddingHorizontal: 12 }}>
              <Text style={[text.h2, { fontSize: 16, marginLeft: 4, marginBottom: 10 }]}>Lencana</Text>
              <View style={{ flexDirection: 'row', gap: 6 }}>
                {progress.badges.map((b) => {
                  const [ic, bg, fg] = BADGE_STYLE[b.id] || ['award', colors.mint, colors.primary];
                  return (
                    <View key={b.id} style={{ flex: 1, alignItems: 'center', gap: 6, opacity: b.earned ? 1 : 0.45 }}
                      accessibilityLabel={`${b.name}, ${b.earned ? 'sudah didapat' : 'belum didapat'}`}>
                      <View style={{ width: 58, height: 58, borderRadius: 20, backgroundColor: bg, borderWidth: 2, borderColor: colors.white, alignItems: 'center', justifyContent: 'center' }}>
                        <Icon name={b.earned ? ic : 'lock'} size={26} color={fg} />
                      </View>
                      <Text style={{ fontFamily: font.xbold, fontSize: 12, lineHeight: 15, textAlign: 'center', color: colors.ink }}>{b.name}</Text>
                    </View>
                  );
                })}
              </View>
            </Card>
          ) : null}

          {profile ? (
            <Card style={{ paddingVertical: 14, paddingHorizontal: 16, gap: 10 }}>
              <View style={{ flexDirection: 'row', alignItems: 'center' }}>
                <Text style={[text.h2, { flex: 1, fontSize: 16 }]}>Profil kesehatan</Text>
                <Pressable onPress={() => navigation.navigate('EditProfile')} accessibilityRole="button" hitSlop={8}
                  style={{ flexDirection: 'row', alignItems: 'center', gap: 4 }}>
                  <Icon name="edit-2" size={15} color={colors.primary} />
                  <Text style={{ fontFamily: font.black, fontSize: 14, color: colors.primary }}>Ubah</Text>
                </Pressable>
              </View>
              <View style={{ flexDirection: 'row', alignItems: 'center', gap: 8 }}>
                <Icon name="map-pin" size={17} color={colors.primary} />
                <Text style={{ fontFamily: font.bold, fontSize: 15, color: colors.ink }}>
                  {profile.latitude == null ? 'Lokasi belum diisi' : place?.label || `${profile.latitude}, ${profile.longitude}`}
                </Text>
              </View>
              <View style={{ flexDirection: 'row', flexWrap: 'wrap', gap: 6 }}>
                {vulnLabels.length ? vulnLabels.map((l) => (
                  <View key={l} style={{ height: 32, paddingHorizontal: 12, borderRadius: 16, backgroundColor: colors.primary, justifyContent: 'center' }}>
                    <Text style={{ fontFamily: font.xbold, fontSize: 13, color: colors.white }}>{l}</Text>
                  </View>
                )) : <Text style={text.help}>Tidak ada kerentanan dipilih</Text>}
              </View>
            </Card>
          ) : null}

          <Card style={{ paddingHorizontal: 16, paddingVertical: 6 }}>
            <View style={{ flexDirection: 'row', alignItems: 'center', gap: 12, paddingVertical: 10, borderBottomWidth: 1.5, borderBottomColor: colors.line }}>
              <IconTile name="smile" size={38} bg={colors.blueTint} fg={colors.blue} />
              <View style={{ flex: 1 }}>
                <Text style={{ fontFamily: font.black, fontSize: 15, color: colors.ink }}>Teduh</Text>
                <Text style={text.help}>{links?.teduh_connected ? 'Terhubung · mood & WHO-5' : 'Belum terhubung'}</Text>
              </View>
              {links?.teduh_connected ? (
                <Text onPress={unlink} accessibilityRole="button" style={{ fontFamily: font.black, fontSize: 14, color: colors.red, padding: 6 }}>Putuskan</Text>
              ) : (
                <Text onPress={() => navigation.navigate('HubungkanTeduh')} accessibilityRole="button" style={{ fontFamily: font.black, fontSize: 14, color: colors.primary, padding: 6 }}>Hubungkan</Text>
              )}
            </View>
            <View style={{ flexDirection: 'row', alignItems: 'center', gap: 12, paddingVertical: 10 }}>
              <IconTile name="moon" size={38} bg={colors.purpleTint} fg={colors.purple} />
              <View style={{ flex: 1 }}>
                <Text style={{ fontFamily: font.black, fontSize: 15, color: colors.ink }}>TidurKu</Text>
                <Text style={text.help}>
                  {links?.tidurku_connected ? `Akun ${links.tidurku_email || 'TidurKu'} · tidur pribadi` : 'Akun belum tersambung'}
                  {links?.city ? ` · data kota ${links.city}` : ' · isi kota untuk data kota'}
                </Text>
              </View>
              {links?.tidurku_connected ? (
                <Text onPress={unlinkSleep} accessibilityRole="button" style={{ fontFamily: font.black, fontSize: 14, color: colors.red, padding: 6 }}>Putuskan</Text>
              ) : (
                <Text onPress={() => navigation.navigate('HubungkanTidurku')} accessibilityRole="button" style={{ fontFamily: font.black, fontSize: 14, color: colors.primary, padding: 6 }}>Hubungkan</Text>
              )}
            </View>
          </Card>

          <Card style={{ paddingHorizontal: 16, paddingVertical: 6 }}>
            <Pressable onPress={() => navigation.navigate(profile && profile.has_password === false ? 'AkunBersama' : 'GantiPassword')}
              accessibilityRole="button"
              style={{ flexDirection: 'row', alignItems: 'center', gap: 12, paddingVertical: 10, borderBottomWidth: 1.5, borderBottomColor: colors.line }}>
              <IconTile name="key" size={38} />
              <View style={{ flex: 1 }}>
                <Text style={{ fontFamily: font.black, fontSize: 15, color: colors.ink }}>
                  {profile && profile.has_password === false ? 'Atur password' : 'Ganti password'}
                </Text>
                <Text style={text.help}>
                  {profile && profile.has_password === false ? 'Akun ini dibuat lewat Teduh/TidurKu' : 'Perlu password lama'}
                </Text>
              </View>
              <Icon name="chevron-right" size={20} color={colors.muted} />
            </Pressable>
            <Pressable onPress={() => navigation.navigate('AkunBersama')} accessibilityRole="button"
              style={{ flexDirection: 'row', alignItems: 'center', gap: 12, paddingVertical: 10 }}>
              <IconTile name="link" size={38} />
              <View style={{ flex: 1 }}>
                <Text style={{ fontFamily: font.black, fontSize: 15, color: colors.ink }}>Akun bersama</Text>
                <Text style={text.help}>
                  {profile && !profile.email_verified ? 'Email belum diverifikasi · ' : ''}Login sekali untuk Teduh & TidurKu
                </Text>
              </View>
              <Icon name="chevron-right" size={20} color={colors.muted} />
            </Pressable>
          </Card>

          <View style={{ flex: 1, minHeight: 16 }} />
          <Button title="Keluar" icon="log-out" variant="dangerOutline" height={50} onPress={logout} />
        </View>
      </ScrollView>
      <Toast message={toast?.message} points={toast?.points} onHide={() => setToast(null)} />
    </Screen>
  );
}
