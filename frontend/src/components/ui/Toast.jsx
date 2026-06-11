import { createContext, useContext, useState, useCallback } from "react";
import { CheckCircle, AlertCircle, Info, X } from "lucide-react";

const ToastContext = createContext(null);

const ICONS = {
  success: <CheckCircle size={18} className="text-green-400 flex-shrink-0" />,
  error:   <AlertCircle size={18} className="text-red-400   flex-shrink-0" />,
  info:    <Info        size={18} className="text-blue-400  flex-shrink-0" />,
};

const BORDERS = {
  success: "border-green-500/30 bg-green-500/10",
  error:   "border-red-500/30   bg-red-500/10",
  info:    "border-blue-500/30  bg-blue-500/10",
};

function ToastItem({ toast, onRemove }) {
  return (
    <div
      className={`flex items-start gap-3 px-4 py-3 rounded-xl border shadow-lg
        backdrop-blur-sm animate-in slide-in-from-right-5 duration-300
        ${BORDERS[toast.type] || BORDERS.info}`}
      style={{ minWidth: 280, maxWidth: 380 }}
    >
      {ICONS[toast.type]}
      <p className="text-sm text-white flex-1 leading-snug">{toast.message}</p>
      <button
        onClick={() => onRemove(toast.id)}
        className="text-gray-400 hover:text-white transition-colors mt-0.5"
      >
        <X size={14} />
      </button>
    </div>
  );
}

export function ToastProvider({ children }) {
  const [toasts, setToasts] = useState([]);

  const add = useCallback((message, type = "info", duration = 4000) => {
    const id = Date.now() + Math.random();
    setToasts((prev) => [...prev, { id, message, type }]);
    setTimeout(() => setToasts((prev) => prev.filter((t) => t.id !== id)), duration);
    return id;
  }, []);

  const remove = useCallback((id) => {
    setToasts((prev) => prev.filter((t) => t.id !== id));
  }, []);

  const toast = {
    success: (msg, d) => add(msg, "success", d),
    error:   (msg, d) => add(msg, "error",   d),
    info:    (msg, d) => add(msg, "info",     d),
  };

  return (
    <ToastContext.Provider value={toast}>
      {children}
      {/* Portal-like fixed container */}
      <div className="fixed bottom-6 right-6 z-50 flex flex-col gap-2 pointer-events-none">
        {toasts.map((t) => (
          <div key={t.id} className="pointer-events-auto">
            <ToastItem toast={t} onRemove={remove} />
          </div>
        ))}
      </div>
    </ToastContext.Provider>
  );
}

export function useToast() {
  const ctx = useContext(ToastContext);
  if (!ctx) throw new Error("useToast must be used inside <ToastProvider>");
  return ctx;
}
