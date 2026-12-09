import { useCallback, useState } from 'react';
import { KeyboardAvoidingView, Platform, ScrollView, Switch, Text, View } from 'react-native';
import { useFocusEffect } from '@react-navigation/native';
import { Button, Card, Header, Icon, IconTile, Screen, StateCard, TextField, Toast } from '../components/ui';
import Kapsi from '../components/Kapsi';
import { api, PARTNERS } from '../api/ApiService';
import { useAuth } from '../context/AuthContext';
import { colors, font, text } from '../theme';

const APP_STYLE = {
  teduh: { icon: 'smile', bg: colors.blueTint, fg: colors.blue },
  tidurku: { icon: 'moon', bg: colors.purpleTint, fg: colors.purple },
};

// Akun bersama Teduh, Healthify, TidurKu: verifikasi email, kata sandi, dan izin menautkan.
export default function AkunBersamaScreen({ navigation }) {
  const { token } = useAuth();
  const [status, setStatus] = useState(null);
  const [error, setError] = useState(null);
  const [toast, setToast] = useState(null);
  const [busy, setBusy] = useState(null); // nama aksi yang sedang berjalan

  const load = async () => {
    try {
      setStatus(await api.getFederation(token));
      setError(null);
    } catch (e) {
      setError(e);
    }
  };
  useFocusEffect(useCallback(() => { load(); }, [token]));

  const run = async (name, fn, okMessage) => {
    setBusy(name);
    try {
      const r = await fn();
      if (okMessage) setToast({ message: typeof okMessage === 'function' ? okMessage(r) : okMessage });
      await load();
      return r;
    } catch (e) {
      setToast({ message: e.message });
      return null;
    } finally {
      setBusy(null);
    }
  };

  return (
    <Screen edges={['top', 'bottom']}>
      <KeyboardAvoidingView style={{ flex: 1 }} behavior={Platform.OS === 'ios' ? 'padding' : undefined}>
        <ScrollView contentContainerStyle={{ flexGrow: 1 }} keyboardShouldPersistTaps="handled">
          <Header title="Akun bersama" subtitle="Satu login untuk Teduh, Healthify, TidurKu." onBack={() => navigation.goBack()}
            right={<Kapsi size={72} pose="heart" />} />
          <View style={{ paddingHorizontal: 20, paddingTop: 4, paddingBottom: 24, gap: 14 }}>
            {error ? (
              <StateCard pose="sad" title="Gagal dimuat" message={error.message} actionLabel="Coba lagi" actionIcon="refresh-cw" onAction={load} kapsiSize={100} />
            ) : null}
            {status ? (
              <>
                <EmailCard status={status} busy={busy} run={run} token={token} />
                {!status.has_password ? <PasswordCard busy={busy} run={run} token={token} /> : null}
                <ConsentCard status={status} busy={busy} run={run} token={token} />
                <LinksCard status={status} busy={busy} run={run} token={token} />
                <View style={{ padding: 12, paddingHorizontal: 14, borderRadius: 16, backgroundColor: colors.white, borderWidth: 1.5, borderColor: colors.line, flexDirection: 'row', gap: 10, alignItems: 'flex-start' }}>
                  <Icon name="lock" size={18} color={colors.primary} />
                  <Text style={[text.sub, { flex: 1, fontSize: 14, lineHeight: 19 }]}>
                    Kata sandi tidak pernah dikirim ke aplikasi lain. Yang dibagikan hanya email, id akun, dan status verifikasi email. Data obat tidak ikut.
                  </Text>
                </View>
              </>
            ) : null}
          </View>
        </ScrollView>
      </KeyboardAvoidingView>
      <Toast message={toast?.message} onHide={() => setToast(null)} />
    </Screen>
  );
}

function SectionTitle({ icon, title, right }) {
  return (
    <View style={{ flexDirection: 'row', alignItems: 'center', gap: 8 }}>
      <Icon name={icon} size={18} color={colors.primary} />
      <Text style={[text.h2, { flex: 1, fontSize: 16 }]}>{title}</Text>
      {right}
    </View>
  );
}

function Pill({ ok, label }) {
  return (
    <View style={{ paddingHorizontal: 10, height: 26, borderRadius: 13, justifyContent: 'center', backgroundColor: ok ? colors.mint : colors.amberTint }}>
      <Text style={{ fontFamily: font.xbold, fontSize: 12, color: ok ? colors.primary : colors.amberText }}>{label}</Text>
    </View>
  );
}

function EmailCard({ status, busy, run, token }) {
  const [code, setCode] = useState('');
  const [sent, setSent] = useState(false);
  const [codeError, setCodeError] = useState('');

  const send = async () => {
    const r = await run('send', () => api.requestEmailCode(token), 'Kode dikirim ke email');
    if (r) setSent(true);
  };
  const verify = async () => {
    if (!/^\d{6}$/.test(code.trim())) { setCodeError('Kode terdiri dari 6 angka'); return; }
    setCodeError('');
    await run('verify', () => api.verifyEmailCode(token, code.trim()), 'Email terverifikasi');
  };

  return (
    <Card style={{ padding: 16, gap: 12 }}>
      <SectionTitle icon="mail" title="Verifikasi email"
        right={<Pill ok={status.email_verified} label={status.email_verified ? 'Terverifikasi' : 'Belum'} />} />
      <Text style={text.help}>{status.email}</Text>
      {status.email_verified ? (
        <Text style={[text.sub, { fontSize: 14 }]}>Akun bisa tersambung otomatis dengan Teduh dan TidurKu bila emailnya juga terverifikasi di sana.</Text>
      ) : (
        <>
          <Text style={[text.sub, { fontSize: 14 }]}>
            {sent ? 'Cek email (juga folder spam), lalu ketik kode 6 angka di bawah. Berlaku 24 jam.' : 'Email terverifikasi membuat akun tersambung otomatis tanpa kata sandi.'}
          </Text>
          <TextField label="Kode verifikasi" placeholder="123456" keyboardType="number-pad" maxLength={6}
            value={code} onChangeText={setCode} error={codeError} />
          <View style={{ flexDirection: 'row', gap: 10 }}>
            <Button title="Kirim kode" icon="send" variant="secondary" height={48} style={{ flex: 1 }}
              onPress={send} loading={busy === 'send'} />
            <Button title="Verifikasi" icon="check" height={48} style={{ flex: 1 }}
              onPress={verify} loading={busy === 'verify'} />
          </View>
        </>
      )}
    </Card>
  );
}

function PasswordCard({ busy, run, token }) {
  const [pw, setPw] = useState('');
  const [confirm, setConfirm] = useState('');
  const [err, setErr] = useState('');
  const save = async () => {
    if (pw.length < 8) { setErr('Minimal 8 karakter'); return; }
    if (pw !== confirm) { setErr('Kata sandi tidak sama'); return; }
    setErr('');
    await run('password', () => api.setPassword(token, pw), 'Kata sandi tersimpan');
  };
  return (
    <Card style={{ padding: 16, gap: 12 }}>
      <SectionTitle icon="key" title="Atur kata sandi" />
      <Text style={[text.sub, { fontSize: 14 }]}>Akun ini dibuat lewat Teduh/TidurKu. Atur kata sandi supaya bisa masuk Healthify secara langsung juga.</Text>
      <TextField label="Kata sandi baru" placeholder="Minimal 8 karakter" secureTextEntry value={pw} onChangeText={setPw} />
      <TextField label="Ulangi kata sandi" secureTextEntry value={confirm} onChangeText={setConfirm} error={err} />
      <Button title="Simpan kata sandi" icon="save" height={48} onPress={save} loading={busy === 'password'} />
    </Card>
  );
}

function ConsentCard({ status, busy, run, token }) {
  const toggle = (app, on) =>
    run(`consent-${app}`, () => (on ? api.addConsent(token, app) : api.removeConsent(token, app)),
      on ? `Tertaut ke ${PARTNERS[app].name}` : `Tautan ke ${PARTNERS[app].name} dicabut`);

  // Coba buka aplikasi tujuan: minta token jaminan, lalu kirim ke server mereka
  const tryOpen = (app) =>
    run(`open-${app}`, async () => {
      const { token: assertion } = await api.federationToken(token, app);
      try {
        return await api.openPartner(app, assertion);
      } catch (e) {
        if (e.code === 'LINK_REQUIRES_PASSWORD') {
          throw new Error(`Akun ${PARTNERS[app].name} dengan email ini sudah ada. Sambungkan sekali dari aplikasi ${PARTNERS[app].name}.`);
        }
        throw new Error(`${PARTNERS[app].name}: ${e.message}`);
      }
    }, (r) => (r?.created ? `Akun ${PARTNERS[app].name} baru dibuat` : `Berhasil masuk ke ${PARTNERS[app].name}`));

  return (
    <Card style={{ padding: 16, gap: 4 }}>
      <SectionTitle icon="link" title="Tautkan ke aplikasi lain" />
      <Text style={[text.help, { marginBottom: 6 }]}>Izinkan Healthify menjamin identitasmu supaya kamu bisa masuk tanpa login ulang.</Text>
      {Object.keys(PARTNERS).map((app, i) => {
        const on = !!status.consents?.[app];
        const st = APP_STYLE[app];
        return (
          <View key={app} style={{ paddingVertical: 10, gap: 10, borderTopWidth: i ? 1.5 : 0, borderTopColor: colors.line }}>
            <View style={{ flexDirection: 'row', alignItems: 'center', gap: 12 }}>
              <IconTile name={st.icon} size={38} bg={st.bg} fg={st.fg} />
              <View style={{ flex: 1 }}>
                <Text style={{ fontFamily: font.black, fontSize: 15, color: colors.ink }}>Tautkan ke {PARTNERS[app].name}</Text>
                <Text style={text.help}>{on ? 'Diizinkan' : 'Belum diizinkan'}</Text>
              </View>
              <Switch value={on} disabled={busy === `consent-${app}`} onValueChange={(v) => toggle(app, v)}
                trackColor={{ true: colors.leaf, false: colors.line }} thumbColor={colors.white}
                accessibilityLabel={`Tautkan ke ${PARTNERS[app].name}`} />
            </View>
            {on ? (
              <Button title={`Coba masuk ke ${PARTNERS[app].name}`} icon="log-in" variant="secondary" height={44}
                onPress={() => tryOpen(app)} loading={busy === `open-${app}`} />
            ) : null}
          </View>
        );
      })}
    </Card>
  );
}

function LinksCard({ status, busy, run, token }) {
  const links = status.links || [];
  return (
    <Card style={{ padding: 16, gap: 8 }}>
      <SectionTitle icon="users" title="Akun yang tersambung" />
      {links.length === 0 ? (
        <Text style={text.help}>Belum ada. Akun Teduh/TidurKu tersambung saat kamu masuk Healthify lewat aplikasi itu.</Text>
      ) : links.map((l) => (
        <View key={l.issuer} style={{ flexDirection: 'row', alignItems: 'center', gap: 10 }}>
          <Text style={{ flex: 1, fontFamily: font.bold, fontSize: 15, color: colors.ink }}>
            {PARTNERS[l.issuer]?.name || l.issuer}
          </Text>
          <Text onPress={() => run(`unlink-${l.issuer}`, () => api.unlinkIdentity(token, l.issuer), 'Tautan diputus')}
            accessibilityRole="button" style={{ fontFamily: font.black, fontSize: 14, color: colors.red, padding: 6 }}>
            {busy === `unlink-${l.issuer}` ? '…' : 'Putuskan'}
          </Text>
        </View>
      ))}
    </Card>
  );
}
