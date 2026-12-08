import * as Location from 'expo-location';

const round = (n) => Math.round(n * 10000) / 10000;

// { label: "Bandung, Jawa Barat", city: "Bandung" } dari koordinat; null bila gagal
export async function describePlace(latitude, longitude) {
  try {
    const [g] = await Location.reverseGeocodeAsync({ latitude, longitude });
    if (!g) return null;
    const city = g.city || g.subregion || g.district || null;
    const label = [city, g.region].filter(Boolean).join(', ') || null;
    return { label, city };
  } catch {
    return null;
  }
}

// Tombol "Gunakan lokasi saya"
export async function getMyLocation() {
  const { status } = await Location.requestForegroundPermissionsAsync();
  if (status !== 'granted') throw new Error('Izin lokasi ditolak. Isi koordinat manual.');
  const pos = await Location.getCurrentPositionAsync({ accuracy: Location.Accuracy.Balanced });
  const latitude = round(pos.coords.latitude);
  const longitude = round(pos.coords.longitude);
  const place = await describePlace(latitude, longitude);
  return { latitude, longitude, label: place?.label ?? null, city: place?.city ?? null };
}
