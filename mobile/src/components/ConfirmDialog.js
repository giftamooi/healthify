// Dialog konfirmasi dengan Kapsi (contoh: hapus obat, catat minum obat)
import { Modal, Text, View } from 'react-native';
import Kapsi from './Kapsi';
import { Button } from './ui';
import { colors, text } from '../theme';

export default function ConfirmDialog({
  visible, title, message, confirmLabel = 'Hapus', cancelLabel = 'Batal', variant = 'danger', pose = 'sad',
  onConfirm, onCancel, busy,
}) {
  return (
    <Modal visible={visible} transparent animationType="fade" onRequestClose={onCancel}>
      <View style={{ flex: 1, backgroundColor: 'rgba(29,43,34,0.5)', justifyContent: 'center', padding: 28 }}>
        <View accessibilityViewIsModal style={{ backgroundColor: colors.white, borderRadius: 26, padding: 20, paddingBottom: 22, alignItems: 'center', gap: 8 }}>
          <Kapsi size={96} pose={pose} />
          <Text style={[text.title, { textAlign: 'center' }]}>{title}</Text>
          <Text style={[text.sub, { textAlign: 'center' }]}>{message}</Text>
          <View style={{ flexDirection: 'row', gap: 10, marginTop: 10, alignSelf: 'stretch' }}>
            <Button title={cancelLabel} variant="secondary" onPress={onCancel} style={{ flex: 1 }} height={50} />
            <Button title={confirmLabel} variant={variant} onPress={onConfirm} loading={busy} style={{ flex: 1 }} height={50} />
          </View>
        </View>
      </View>
    </Modal>
  );
}
