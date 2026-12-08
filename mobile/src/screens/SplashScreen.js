import { Text, View } from 'react-native';
import Kapsi, { Hills } from '../components/Kapsi';
import { colors } from '../theme';

// Dipakai saat font dan aplikasi sedang dimuat (font Nunito belum tentu siap, jadi pakai font sistem)
export default function SplashScreen() {
  return (
    <View style={{ flex: 1, backgroundColor: colors.mint, alignItems: 'center', justifyContent: 'center' }}>
      <Hills height={900} />
      <View style={{ alignItems: 'center', gap: 8, marginTop: -60 }}>
        <Kapsi size={190} pose="wave" />
        <Text style={{ fontSize: 42, fontWeight: '900', letterSpacing: -0.8, color: colors.primaryDark }}>Healthify</Text>
        <Text style={{ fontSize: 17, fontWeight: '700', color: colors.primary, textAlign: 'center', maxWidth: 270 }}>
          Siap hadapi musim rawan sakit, bareng Kapsi
        </Text>
      </View>
      <Text style={{ position: 'absolute', bottom: 56, fontSize: 13, fontWeight: '700', color: colors.primaryDark }}>
        Skor risiko musiman · bukan diagnosis
      </Text>
    </View>
  );
}
