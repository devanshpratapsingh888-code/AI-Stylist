import React from 'react';
import { CheckCircle2, AlertCircle, Info, X } from 'lucide-react';

export default function Toast({ toast, onDismiss }) {
  const isError = toast.type === 'error';
  const isSuccess = toast.type === 'success';

  return (
    <div
      role="status"
      className={`pointer-events-auto flex items-center gap-3 px-4 py-3 rounded-[14px] border shadow-dialog text-sm ${
        isError
          ? 'bg-danger-soft border-danger-border text-danger'
          : 'bg-surface border-border text-ink'
      }`}
    >
      <div className="shrink-0">
        {isSuccess && <CheckCircle2 className="w-4 h-4 text-primary" />}
        {isError && <AlertCircle className="w-4 h-4 text-danger" />}
        {!isSuccess && !isError && <Info className="w-4 h-4 text-ink-muted" />}
      </div>

      <p className="flex-1 leading-snug">{toast.message}</p>

      {toast.action && (
        <button
          type="button"
          onClick={() => {
            toast.action.onClick?.();
            onDismiss(toast.id);
          }}
          className="min-h-[36px] px-2.5 py-1 rounded-[8px] text-xs font-semibold text-primary hover:bg-surface-muted transition-colors shrink-0"
        >
          {toast.action.label}
        </button>
      )}

      <button
        type="button"
        onClick={() => onDismiss(toast.id)}
        aria-label="Close notification"
        className="w-8 h-8 flex items-center justify-center rounded-[8px] text-ink-muted hover:text-ink hover:bg-surface-muted transition-colors shrink-0"
      >
        <X className="w-4 h-4" />
      </button>
    </div>
  );
}
