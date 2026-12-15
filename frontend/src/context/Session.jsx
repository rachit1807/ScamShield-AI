import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useRef,
  useState,
} from "react";
import { request } from "../services/api";

const Session = createContext(null);
const SESSION_KEY = "scamshield.session";

function readSession() {
  try {
    return JSON.parse(sessionStorage.getItem(SESSION_KEY));
  } catch {
    return null;
  }
}

export function SessionProvider({ children }) {
  const [session, setSession] = useState(readSession);
  const [language, setLanguage] = useState(() =>
    localStorage.getItem("scamshield.language") === "hi" ? "hi" : "en",
  );
  const [theme, setTheme] = useState(() =>
    localStorage.getItem("scamshield.theme") === "dark" ? "dark" : "light",
  );
  const [toast, setToast] = useState("");
  const current = useRef(session);
  const rotation = useRef(null);

  const commit = useCallback((next) => {
    current.current = next;
    setSession(next);
    if (next) sessionStorage.setItem(SESSION_KEY, JSON.stringify(next));
    else sessionStorage.removeItem(SESSION_KEY);
  }, []);

  const api = useCallback(
    async (path, options = {}) => {
      const previous = current.current;
      try {
        return await request(path, { ...options, token: previous?.access_token });
      } catch (error) {
        if (error.status !== 401 || !previous) throw error;
        if (current.current && current.current !== previous) {
          return request(path, { ...options, token: current.current.access_token });
        }
        if (!current.current) throw error;
        if (!rotation.current) {
          rotation.current = request("/auth/refresh", {
            method: "POST",
            body: { refresh_token: previous.refresh_token },
          })
            .then((next) => {
              if (current.current !== previous) throw error;
              commit(next);
              return next;
            })
            .catch((failure) => {
              if (failure.status === 401 && current.current === previous) commit(null);
              throw failure;
            })
            .finally(() => {
              rotation.current = null;
            });
        }
        const next = await rotation.current;
        return request(path, { ...options, token: next.access_token });
      }
    },
    [commit],
  );

  const signIn = useCallback(
    async (mode, body) => {
      const next = await request(`/auth/${mode}`, { method: "POST", body });
      commit(next);
      return next.user;
    },
    [commit],
  );

  const signOut = useCallback(async () => {
    if (rotation.current) await rotation.current.catch(() => {});
    const previous = current.current;
    if (!previous) return;
    try {
      await request("/auth/logout", {
        method: "POST",
        body: { refresh_token: previous.refresh_token },
      });
    } catch (error) {
      if (error.status !== 401) throw error;
    }
    if (current.current === previous) commit(null);
  }, [commit]);

  useEffect(() => {
    localStorage.setItem("scamshield.language", language);
  }, [language]);
  useEffect(() => {
    document.documentElement.dataset.theme = theme;
    localStorage.setItem("scamshield.theme", theme);
  }, [theme]);
  useEffect(() => {
    if (!toast) return undefined;
    const timer = setTimeout(() => setToast(""), 3600);
    return () => clearTimeout(timer);
  }, [toast]);

  const value = useMemo(
    () => ({
      user: session?.user ?? null,
      api,
      signIn,
      signOut,
      language,
      setLanguage,
      theme,
      setTheme,
      notify: setToast,
    }),
    [session, api, signIn, signOut, language, theme],
  );

  return (
    <Session.Provider value={value}>
      {children}
      {toast && (
        <div className="toast" role="status">
          {toast}
          <button onClick={() => setToast("")} aria-label="Dismiss notification">
            ×
          </button>
        </div>
      )}
    </Session.Provider>
  );
}

export const useSession = () => useContext(Session);
