import React, { useEffect } from 'react';
import { X } from 'lucide-react';

/**
 * Shared accessible Dialog with Escape-to-close, backdrop click, 14px card radius,
 * and 44px close button.
 */
export default function Dialog({
  open,
  onClose,
  title,
  description,
  children,
  footer = null,
  maxWidth = 'max-w-lg',
}) {
  useEffect(() => {
    if (!open) return;
    const onKeyDown = (e) => {
      if (e.key === 'Escape') onClose?.();
    };
    document.addEventListener('keydown', onKeyDown);
    return () => document.removeEventListener('keydown', onKeyDown);
  }, [open, onClose]);

  if (!open) return null;

  return (
    <div
      className="modal-backdrop"
      role="dialog"
      aria-modal="true"
      aria-labelledby="dialog-title"
      onClick={onClose}
    >
      <div
        className={`bg-surface rounded-[14px] border border-border shadow-dialog w-full ${maxWidth} max-h-[90vh] flex flex-col overflow-hidden`}
        onClick={(e) => e.stopPropagation()}
      >
        <div className="px-6 py-4 border-b border-border flex items-start justify-between gap-4">
          <div className="space-y-1 min-w-0">
            <h2 id="dialog-title" className="font-serif text-lg font-semibold text-ink">
              {title}
            </h2>
            {description && (
              <p className="text-sm text-ink-muted">{description}</p>
            )}
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close dialog"
            className="w-11 h-11 -mr-2 -my-1 rounded-[8px] text-ink-muted hover:text-ink hover:bg-surface-muted flex items-center justify-center shrink-0 transition-colors"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        <div className="p-6 overflow-y-auto space-y-4">{children}</div>

        {footer && (
          <div className="px-6 py-4 border-t border-border bg-canvas flex flex-wrap items-center justify-end gap-2">
            {footer}
          </div>
        )}
      </div>
    </div>
  );
}
