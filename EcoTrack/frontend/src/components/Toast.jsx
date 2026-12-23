import React from 'react';
import { AlertCircle, CheckCircle2, Info, X } from 'lucide-react';

const STYLES = {
  success: {
    container: 'border-emerald-200 bg-emerald-50 text-emerald-800',
    icon: CheckCircle2,
  },
  error: {
    container: 'border-red-200 bg-red-50 text-red-800',
    icon: AlertCircle,
  },
  info: {
    container: 'border-sky-200 bg-sky-50 text-sky-800',
    icon: Info,
  },
};

export default function Toast({ type = 'info', message, onClose }) {
  if (!message) return null;
  const { container, icon: Icon } = STYLES[type] || STYLES.info;

  return (
    <div
      role="alert"
      className={`flex items-start justify-between gap-3 rounded-xl border px-4 py-3 text-sm ${container}`}
    >
      <div className="flex items-start gap-2.5">
        <Icon className="mt-0.5 h-4 w-4 shrink-0" />
        <span>{message}</span>
      </div>
      {onClose && (
        <button
          type="button"
          onClick={onClose}
          className="rounded-md p-0.5 opacity-70 transition hover:opacity-100"
          aria-label="Dismiss alert"
        >
          <X className="h-4 w-4" />
        </button>
      )}
    </div>
  );
}
