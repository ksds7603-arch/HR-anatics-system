import React, { createContext, useContext, useEffect, useState } from "react";
import { apiRequest, getToken, setActiveCompanyId, setToken } from "../api/client";

export interface UserInfo {
  id: number;
  company_id: number | null;
  email: string;
  full_name: string;
  role: "super_admin" | "company_admin" | "hr_manager" | "project_manager" | "employee";
  is_active: boolean;
}

interface AuthContextValue {
  user: UserInfo | null;
  loading: boolean;
  login: (email: string, password: string) => Promise<void>;
  registerCompany: (payload: {
    company_name: string;
    industry: string;
    admin_name: string;
    admin_email: string;
    password: string;
  }) => Promise<void>;
  logout: () => void;
}

const AuthContext = createContext<AuthContextValue | null>(null);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<UserInfo | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!getToken()) {
      setLoading(false);
      return;
    }
    apiRequest<UserInfo>("/api/auth/me")
      .then((u) => {
        setUser(u);
        localStorage.setItem("hr_analytics_saved_email", u.email);
        if (u.company_id) setActiveCompanyId(u.company_id);
      })
      .catch(() => {
        setToken(null);
      })
      .finally(() => setLoading(false));
  }, []);

  const login = async (email: string, password: string) => {
    const data = await apiRequest<{ access_token: string; user: UserInfo }>("/api/auth/login", {
      method: "POST",
      body: JSON.stringify({ email, password }),
    });
    setToken(data.access_token);
    if (data.user.company_id) setActiveCompanyId(data.user.company_id);
    setUser(data.user);
  };

  const registerCompany = async (payload: {
    company_name: string;
    industry: string;
    admin_name: string;
    admin_email: string;
    password: string;
  }) => {
    const data = await apiRequest<{ access_token: string; user: UserInfo }>("/api/auth/register-company", {
      method: "POST",
      body: JSON.stringify(payload),
    });
    setToken(data.access_token);
    if (data.user.company_id) setActiveCompanyId(data.user.company_id);
    setUser(data.user);
  };

  const logout = () => {
    setToken(null);
    setActiveCompanyId(null);
    setUser(null);
  };

  return (
    <AuthContext.Provider value={{ user, loading, login, registerCompany, logout }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used inside AuthProvider");
  return ctx;
}
