import { createContext, useCallback, useContext, useMemo, useRef, useState } from "react";
import { AlertTriangle, CheckCircle2, Info, X } from "lucide-react";

/** Lightweight toast queue. toast({ title, body, tone, duration }) --
 * tone: success | error | info. Errors stay until dismissed unless a
 * duration is given; everything else auto-hides after 3.5s. */
const ToastContext = createContext(null);

const ICONS = { success: CheckCircle2, error: AlertTriangle, info: Info };

export function ToastProvider({ children }) {
  const [toasts, setToasts] = useState([]);
  const idRef = useRef(0);

  const dismiss = useCallback((id) => {
    setToasts((list) => list.map((t) => (t.id === id ? { ...t, leaving: true } : t)));
    setTimeout(() => setToasts((list) => list.filter((t) => t.id !== id)), 200);
  }, []);

  const toast = useCallback(
    ({ title, body, tone = "info", duration }) => {
      const id = ++idRef.current;
      setToasts((list) => [...list.slice(-3), { id, title, body, tone }]);
      const ms = duration ?? (tone === "error" ? null : 3500);
      if (ms) setTimeout(() => dismiss(id), ms);
      return id;
    },
    [dismiss]
  );

  const value = useMemo(() => ({ toast, dismiss }), [toast, dismiss]);

  return (
    <ToastContext.Provider value={value}>
      {children}
      <div className="bwa-toaster" role="region" aria-label="Notifications">
        {toasts.map((t) => {
          const Icon = ICONS[t.tone] || Info;
          return (
            <div
              key={t.id}
              className={`bwa-toast ${t.tone} ${t.leaving ? "leaving" : ""}`}
              role={t.tone === "error" ? "alert" : "status"}
            >
              <Icon aria-hidden="true" />
              <div style={{ minWidth: 0 }}>
                <div className="bwa-toast-title">{t.title}</div>
                {t.body ? <div className="bwa-toast-body">{t.body}</div> : null}
              </div>
              <button type="button" className="bwa-icon-btn" aria-label="Dismiss" onClick={() => dismiss(t.id)}>
                <X />
              </button>
            </div>
          );
        })}
      </div>
    </ToastContext.Provider>
  );
}

export function useToast() {
  const ctx = useContext(ToastContext);
  if (!ctx) throw new Error("useToast must be used inside <ToastProvider>");
  return ctx.toast;
}
