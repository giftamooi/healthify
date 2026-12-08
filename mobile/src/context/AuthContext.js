import { createContext, useContext, useState } from 'react';
import { api } from '../api/ApiService';

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [token, setToken] = useState(null);
  const [email, setEmail] = useState('');
  const [needsSetup, setNeedsSetup] = useState(false);

  const signIn = async (mail, password) => {
    const data = await api.login(mail, password);
    const tok = data.access_token;
    // lokasi belum diisi -> tampilkan layar Profil kesehatan dulu
    const profile = await api.getProfile(tok).catch(() => null);
    setNeedsSetup(!profile || profile.latitude == null);
    setEmail(mail);
    setToken(tok);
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
    <AuthContext.Provider value={{ token, email, needsSetup, signIn, signUp, finishSetup, logout }}>
      {children}
    </AuthContext.Provider>
  );
}

export const useAuth = () => useContext(AuthContext);
