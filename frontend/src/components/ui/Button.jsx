import React from 'react';
import { Loader2 } from 'lucide-react';

const VARIANT_CLASSES = {
  primary:
    'bg-primary text-surface hover:bg-primary-hover border border-transparent disabled:bg-surface-muted disabled:text-ink-muted disabled:border-border',
  secondary:
    'bg-surface text-ink border border-border hover:bg-surface-muted disabled:bg-surface-muted disabled:text-ink-muted',
  ghost:
    'bg-transparent text-ink-muted hover:text-ink hover:bg-surface-muted border border-transparent disabled:text-ink-muted',
  danger:
    'bg-danger text-surface hover:bg-danger-hover border border-transparent disabled:bg-surface-muted disabled:text-ink-muted disabled:border-border',
  'danger-outline':
    'bg-surface text-danger border border-danger-border hover:bg-danger-soft disabled:opacity-60',
};

const SIZE_CLASSES = {
  sm: 'min-h-[44px] px-3 py-2 text-xs',
  md: 'min-h-[44px] px-4 py-2 text-sm',
  lg: 'min-h-[48px] px-6 py-3 text-sm',
};

/**
 * Shared Button component with accessible 44px touch target, clear disabled states,
 * and optional disabledReason helper text.
 */
export default function Button({
  variant = 'primary',
  size = 'md',
  loading = false,
  disabled = false,
  disabledReason = '',
  fullWidth = false,
  className = '',
  type = 'button',
  children,
  ...props
}) {
  const isDisabled = disabled || loading;

  return (
    <div className={fullWidth ? 'w-full space-y-2' : 'inline-flex flex-col'}>
      <button
        type={type}
        disabled={isDisabled}
        aria-disabled={isDisabled}
        title={isDisabled && disabledReason ? disabledReason : props.title}
        className={`inline-flex items-center justify-center gap-2 rounded-[8px] font-medium transition-colors disabled:cursor-not-allowed ${
          VARIANT_CLASSES[variant] || VARIANT_CLASSES.primary
        } ${SIZE_CLASSES[size] || SIZE_CLASSES.md} ${fullWidth ? 'w-full' : ''} ${className}`}
        {...props}
      >
        {loading && <Loader2 className="w-4 h-4 animate-spin shrink-0" />}
        {children}
      </button>
      {isDisabled && disabledReason && (
        <p className="text-xs text-ink-muted">{disabledReason}</p>
      )}
    </div>
  );
}
