import {
  createContext,
  useCallback,
  useContext,
  useMemo,
  useState,
  type ReactNode,
} from "react";

const API_KEY_STORAGE = "meterstack_api_key";
const BASE_URL_STORAGE = "meterstack_base_url";

type AuthContextValue = {
  apiKey: string | null;
  baseUrl: string;
  setApiKey: (key: string | null) => void;
  setBaseUrl: (url: string) => void;
  authenticated: boolean;
  clearAuth: () => void;
};

const AuthContext = createContext<AuthContextValue | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [apiKey, setApiKeyState] = useState<string | null>(() =>
    localStorage.getItem(API_KEY_STORAGE)
  );
  const [baseUrl, setBaseUrlState] = useState<string>(
    () =>
      localStorage.getItem(BASE_URL_STORAGE) ||
      import.meta.env.VITE_API_BASE_URL ||
      "/api"
  );

  const setApiKey = useCallback((key: string | null) => {
    if (key) {
      localStorage.setItem(API_KEY_STORAGE, key);
    } else {
      localStorage.removeItem(API_KEY_STORAGE);
    }
    setApiKeyState(key);
  }, []);

  const setBaseUrl = useCallback((url: string) => {
    localStorage.setItem(BASE_URL_STORAGE, url);
    setBaseUrlState(url);
  }, []);

  const clearAuth = useCallback(() => {
    localStorage.removeItem(API_KEY_STORAGE);
    setApiKeyState(null);
  }, []);

  const value = useMemo<AuthContextValue>(
    () => ({
      apiKey,
      baseUrl,
      setApiKey,
      setBaseUrl,
      authenticated: !!apiKey,
      clearAuth,
    }),
    [apiKey, baseUrl, setApiKey, setBaseUrl, clearAuth]
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error("useAuth must be used within AuthProvider");
  return ctx;
}
