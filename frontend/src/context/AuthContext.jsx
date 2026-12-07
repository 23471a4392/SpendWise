import React, { createContext, useCallback, useContext, useEffect, useState } from "react";
import { apiRequest, getStoredToken, setStoredToken } from "../services/api";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [sessions, setSessions] = useState([]);
  const [platformNotice, setPlatformNotice] = useState("");
  const [unreadCount, setUnreadCount] = useState(0);
  const [loading, setLoading] = useState(true);

  const applyTheme = useCallback((themeName) => {
    const theme = themeName || "charcoal-emerald";
    document.documentElement.setAttribute("data-theme", theme);
  }, []);

  const refreshUnreadCount = useCallback(async () => {
    if (!getStoredToken()) return;
    try {
      const data = await apiRequest("/notifications");
      setUnreadCount(data.unread_count || 0);
    } catch {
      // ignore silent poll failure
    }
  }, []);

  const fetchMe = useCallback(async () => {
    const token = getStoredToken();
    if (!token) {
      setUser(null);
      setLoading(false);
      return;
    }
    try {
      const data = await apiRequest("/auth/me");
      setUser(data.user);
      setSessions(data.sessions || []);
      setPlatformNotice(data.platform_notice || "");
      applyTheme(data.user?.theme_preference);
      await refreshUnreadCount();
    } catch {
      setStoredToken("");
      setUser(null);
    } finally {
      setLoading(false);
    }
  }, [applyTheme, refreshUnreadCount]);

  useEffect(() => {
    fetchMe();
    const onUnauthorized = () => {
      setStoredToken("");
      setUser(null);
    };
    window.addEventListener("spendwise:unauthorized", onUnauthorized);
    return () => window.removeEventListener("spendwise:unauthorized", onUnauthorized);
  }, [fetchMe]);

  const login = async (email, password) => {
    const data = await apiRequest("/auth/login", {
      method: "POST",
      body: { email, password },
    });
    setStoredToken(data.token);
    setUser(data.user);
    applyTheme(data.user?.theme_preference);
    await fetchMe();
    return data.user;
  };

  const register = async (full_name, email, password) => {
    const data = await apiRequest("/auth/register", {
      method: "POST",
      body: { full_name, email, password },
    });
    setStoredToken(data.token);
    setUser(data.user);
    applyTheme(data.user?.theme_preference);
    await fetchMe();
    return data.user;
  };

  const logout = async () => {
    try {
      if (getStoredToken()) {
        await apiRequest("/auth/logout", { method: "POST" });
      }
    } catch {
      // proceed with client logout
    }
    setStoredToken("");
    setUser(null);
    setSessions([]);
    setUnreadCount(0);
  };

  const updateUser = (updatedUser) => {
    setUser(updatedUser);
    applyTheme(updatedUser?.theme_preference);
  };

  return (
    <AuthContext.Provider
      value={{
        user,
        sessions,
        platformNotice,
        unreadCount,
        loading,
        login,
        register,
        logout,
        fetchMe,
        updateUser,
        refreshUnreadCount,
        setUnreadCount,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  return useContext(AuthContext);
}
