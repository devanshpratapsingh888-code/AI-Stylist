import React from 'react';

/**
 * Shared EmptyState component with editorial serif heading, concise description, and action slot.
 */
export default function EmptyState({
  icon: Icon,
  title,
  description,
  action = null,
  className = '',
}) {
  return (
    <div
      className={`surface-card p-8 sm:p-12 text-center flex flex-col items-center justify-center space-y-4 ${className}`}
    >
      {Icon && (
        <div className="w-12 h-12 rounded-[14px] bg-surface-muted border border-border text-primary flex items-center justify-center">
          <Icon className="w-6 h-6" />
        </div>
      )}
      <div className="space-y-1 max-w-md">
        <h3 className="font-serif text-lg font-semibold text-ink">{title}</h3>
        {description && (
          <p className="text-sm text-ink-muted leading-relaxed">{description}</p>
        )}
      </div>
      {action && <div className="pt-2">{action}</div>}
    </div>
  );
}
