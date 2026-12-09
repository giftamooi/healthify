// Tab Apotek: apotek terdekat (OpenStreetMap lewat server Healthify) + favorit
import { useCallback, useState } from 'react';
import { ActivityIndicator, FlatList, Linking, Pressable, RefreshControl, Text, View } from 'react-native';
import { useFocusEffect } from '@react-navigation/native';
import { Card, Chip, Header, Icon, IconTile, KapsiTip, Screen, StateCard, Toast } from '../components/ui';
import { api, isIncompleteProfile } from '../api/ApiService';
import { useAuth } from '../context/AuthContext';
import { colors, font, text } from '../theme';
import { formatKm, hoursLabel } from '../utils/format';

const RADIUS_M = 3000;

export default function ApotekScreen({ navigation }) {
  const { token } = useAuth();
  const [tab, setTab] = useState('near');
  const [nearby, setNearby] = useState(null);
  const [usedRadius, setUsedRadius] = useState(RADIUS_M); // bisa diperluas server sampai 10 km
  const [favs, setFavs] = useState([]);
  const [error, setError] = useState(null);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [toast, setToast] = useState(null);

  const loadFavs = () => api.getFavorites(token).then(setFavs).catch(() => {});

  const load = async () => {
    setError(null);
    loadFavs();
    try {
      const r = await api.getNearbyPharmacies(token, RADIUS_M);
      setNearby(r.items);
      setUsedRadius(r.radius_m || RADIUS_M);
      if (r.points_earned) setToast({ message: 'Misi cek apotek selesai', points: r.points_earned });
    } catch (e) {
      setError(e);
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  };
  useFocusEffect(useCallback(() => { load(); }, [token]));

  const favIds = new Set(favs.map((f) => f.id));

  const toggleFav = async (p) => {
    const isFav = favIds.has(p.id);
    // ubah tampilan dulu, batalkan kalau server gagal
    setFavs(isFav ? favs.filter((f) => f.id !== p.id) : [{ ...p, is_favorite: true }, ...favs]);
    try {
      if (isFav) await api.removeFavorite(token, p.id);
      else await api.addFavorite(token, p);
      loadFavs();
    } catch (e) {
      setToast({ message: `Gagal menyimpan favorit: ${e.message}` });
      loadFavs();
    }
  };

  const openDirections = (p) =>
    Linking.openURL(`https://www.google.com/maps/dir/?api=1&destination=${p.latitude},${p.longitude}`);

  const items = tab === 'near' ? nearby || [] : favs;

  let empty = null;
  if (tab === 'near') {
    if (loading) {
      empty = (
        <View style={{ paddingTop: 48, alignItems: 'center', gap: 12 }}>
          <ActivityIndicator color={colors.primary} size="large" />
          <Text style={text.sub}>Mencari apotek di sekitarmu…</Text>
        </View>
      );
    } else if (error && isIncompleteProfile(error)) {
      empty = <StateCard pose="map" title="Lokasi belum diisi" message="Isi lokasi di Profil kesehatan supaya Kapsi bisa mencari apotek di sekitarmu."
        actionLabel="Isi profil" onAction={() => navigation.navigate('EditProfile')} />;
    } else if (error) {
      empty = <StateCard pose="sad" title="Peta sedang tidak merespons"
        message="Data apotek belum bisa dimuat. Apotek favoritmu tetap bisa dibuka."
        actionLabel="Coba lagi" actionIcon="refresh-cw" onAction={() => { setLoading(true); load(); }}
        linkLabel="Lihat favorit" onLink={() => setTab('fav')} />;
    } else if (items.length === 0) {
      empty = <StateCard pose="map" title="Belum ada apotek tercatat" message={`Tidak ada apotek di OpenStreetMap dalam radius ${usedRadius / 1000} km dari lokasimu.`} />;
    }
  } else if (items.length === 0) {
    empty = <KapsiTip pose="wave" size={76} text="Ketuk bintang di tab Terdekat untuk menyimpan apotek langgananmu." />;
  }

  return (
    <Screen>
      <Header title="Apotek" subtitle={usedRadius > RADIUS_M && tab === 'near' && items.length
        ? `Tidak ada dalam ${RADIUS_M / 1000} km, ini yang terdekat`
        : `Radius ${usedRadius / 1000} km dari lokasimu`} />
      <View style={{ flexDirection: 'row', gap: 8, paddingHorizontal: 20, paddingBottom: 12 }}>
        <Chip label="Terdekat" icon="navigation" selected={tab === 'near'} onPress={() => setTab('near')} />
        <Chip label={`Favorit (${favs.length})`} icon="star" selected={tab === 'fav'} onPress={() => setTab('fav')} />
      </View>
      <FlatList
        data={empty ? [] : items}
        keyExtractor={(p) => p.id}
        contentContainerStyle={{ paddingHorizontal: 20, paddingBottom: 28, gap: 10 }}
        refreshControl={<RefreshControl refreshing={refreshing} onRefresh={() => { setRefreshing(true); load(); }} colors={[colors.primary]} />}
        ListEmptyComponent={empty}
        renderItem={({ item }) => (
          <PharmacyCard p={item} fav={favIds.has(item.id)} onFav={() => toggleFav(item)} onDirections={() => openDirections(item)} />
        )}
        ListFooterComponent={!empty && items.length ? (
          <Text style={[text.help, { textAlign: 'center', marginTop: 4 }]}>Data lokasi © kontributor OpenStreetMap</Text>
        ) : null}
      />
      <Toast message={toast?.message} points={toast?.points} onHide={() => setToast(null)} />
    </Screen>
  );
}

function PharmacyCard({ p, fav, onFav, onDirections }) {
  const hours = hoursLabel(p);
  return (
    <Card style={{ paddingVertical: 12, paddingHorizontal: 14, gap: 8 }}>
      <View style={{ flexDirection: 'row', alignItems: 'center', gap: 12 }}>
        <IconTile name="map-pin" />
        <View style={{ flex: 1, minWidth: 0 }}>
          <Text style={{ fontFamily: font.black, fontSize: 16, color: colors.ink }}>{p.name}</Text>
          <Text style={text.help} numberOfLines={2}>{[formatKm(p.distance_km), p.address].filter(Boolean).join(' · ')}</Text>
        </View>
        <Pressable onPress={onFav} hitSlop={6} accessibilityRole="button" accessibilityState={{ selected: fav }}
          accessibilityLabel={`${fav ? 'Hapus dari' : 'Tambah ke'} favorit: ${p.name}`}
          style={{ width: 44, height: 44, marginRight: -8, alignItems: 'center', justifyContent: 'center' }}>
          <Icon name={fav ? 'star' : 'star-outline'} size={24} color={fav ? colors.sun : colors.muted} />
        </Pressable>
      </View>
      <View style={{ flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between', paddingLeft: 56, gap: 8 }}>
        {hours ? (
          <View style={{ flex: 1, flexDirection: 'row', alignItems: 'center', gap: 6 }}>
            <Icon name="clock" size={14} color={colors.primary} />
            <Text style={{ flex: 1, fontFamily: font.xbold, fontSize: 13, color: colors.primary }} numberOfLines={1}>{hours}</Text>
          </View>
        ) : <Text style={[text.help, { flex: 1 }]}>Jam buka tidak tercatat</Text>}
        <Pressable onPress={onDirections} accessibilityRole="button" accessibilityLabel={`Arah ke ${p.name}`}
          style={({ pressed }) => [{ height: 36, paddingHorizontal: 16, borderRadius: 18, backgroundColor: colors.primary, borderBottomWidth: 3, borderBottomColor: colors.primaryDark, justifyContent: 'center' },
            pressed && { transform: [{ translateY: 2 }], borderBottomWidth: 1 }]}>
          <Text style={{ fontFamily: font.black, fontSize: 14, color: colors.white }}>Arah</Text>
        </Pressable>
      </View>
    </Card>
  );
}
