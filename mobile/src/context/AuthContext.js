import { createContext, useContext, useState } from 'react';
import { api } from '../api/ApiService';

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [token, setToken] = useState(null);
  const [email, setEmail] = useState('');
  const [needsSetup, setNeedsSetup] = useState(false);

  // token jaminan dari tautan Teduh/TidurKu yang menunggu ditukar (layar Masuk memprosesnya)
  const [pendingAssertion, setPendingAssertion] = useState(null);

  const startSession = async (tok, mail) => {
    // lokasi belum diisi -> tampilkan layar Profil kesehatan dulu
    const profile = await api.getProfile(tok).catch(() => null);
    setNeedsSetup(!profile || profile.latitude == null);
    setEmail(profile?.email || mail);
    setToken(tok);
  };

  const signIn = async (mail, password) => {
    const data = await api.login(mail, password);
    await startSession(data.access_token, mail);
  };

  // Masuk lewat akun bersama: tukar token jaminan dari Teduh/TidurKu dengan token Healthify.
  // Bila akun Healthify dengan email yang sama sudah ada, server meminta kata sandi sekali (409 LINK_REQUIRES_PASSWORD).
  const signInFederated = async (assertion, password) => {
    const data = await api.federatedLogin(assertion, password);
    setPendingAssertion(null);
    await startSession(data.accessToken, data.user?.email);
    return data;
  };

  const signUp = async (mail, password) => {
    await api.register(mail, password);
    await signIn(mail, password);
  };

  const finishSetup = () => setNeedsSetup(false);
  const logout = () => {
    setToken(null);
    setEmail('');
  };

  return (
    <AuthContext.Provider value={{ token, email, needsSetup, signIn, signUp, signInFederated, pendingAssertion, setPendingAssertion, finishSetup, logout }}>
      {children}
    </AuthContext.Provider>
  );
}

export const useAuth = () => useContext(AuthContext);
