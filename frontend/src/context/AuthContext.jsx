import { createContext, useCallback, useContext, useEffect, useState } from "react";
import api, { setMemoryAccessToken } from "../lib/api";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [profile, setProfile] = useState(null);
  const [loading, setLoading] = useState(true);

  const loadMe = useCallback(async () => {
    try {
      const res = await api.get("/me");
      setUser(res.data.user);
      setProfile(res.data.profile);
      return res.data;
    } catch {
      setUser(null);
      setProfile(null);
      return null;
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadMe();
  }, [loadMe]);

  const login = async ({ email, password, totpCode, recoveryCode }) => {
    const res = await api.post("/auth/login", {
      email,
      password,
      totp_code: totpCode || null,
      recovery_code: recoveryCode || null,
    });
    if (res.data?.access_token) {
      setMemoryAccessToken(res.data.access_token);
    }
    await loadMe();
    return res.data;
  };

  const register = async ({ email, password, displayName }) => {
    const res = await api.post("/auth/register", {
      email,
      password,
      display_name: displayName || "Creator",
    });
    return res.data;
  };

  const logout = async () => {
    try {
      await api.post("/auth/logout");
    } finally {
      setMemoryAccessToken(null);
      setUser(null);
      setProfile(null);
    }
  };

  return (
    <AuthContext.Provider
      value={{
        user,
        profile,
        loading,
        isAuthenticated: Boolean(user),
        login,
        register,
        logout,
        refreshMe: loadMe,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error("useAuth must be used inside AuthProvider");
  }
  return ctx;
}
