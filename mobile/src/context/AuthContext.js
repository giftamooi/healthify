import { createContext, useContext, useState } from 'react';

// Menyimpan token login supaya bisa dipakai semua layar
const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [token, setToken] = useState(null);
  const logout = () => setToken(null);
  return (
    <AuthContext.Provider value={{ token, setToken, logout }}>
      {children}
    </AuthContext.Provider>
  );
}

export const useAuth = () => useContext(AuthContext);