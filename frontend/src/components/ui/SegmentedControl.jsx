import React from 'react';

/**
 * Shared SegmentedControl with 8px radius, 44px touch targets, and radiogroup accessibility.
 */
export default function SegmentedControl({
  options = [],
  value,
  onChange,
  ariaLabel = 'Select option',
  fullWidth = false,
  className = '',
}) {
  return (
    <div
      role="radiogroup"
      aria-label={ariaLabel}
      className={`${fullWidth ? 'flex w-full' : 'inline-flex flex-wrap'} rounded-[8px] border border-border bg-canvas p-1 gap-1 ${className}`}
    >
      {options.map((opt) => {
        const active = value === opt.id;
        return (
          <button
            key={opt.id}
            type="button"
            role="radio"
            aria-checked={active}
            onClick={() => onChange(opt.id)}
            className={`min-h-[44px] sm:min-h-[36px] px-3 py-1.5 rounded-[8px] text-sm font-medium transition-colors whitespace-nowrap ${
              fullWidth ? 'flex-1' : 'flex-1 sm:flex-initial'
            } ${
              active
                ? 'bg-surface text-ink border border-border shadow-card'
                : 'text-ink-muted hover:text-ink border border-transparent'
            }`}
          >
            {opt.label}
          </button>
        );
      })}
    </div>
  );
}
