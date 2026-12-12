import React from 'react';

/**
 * Standard left-aligned page header used across all routes.
 * Contains serif title, one-line description, and optional right-aligned actions.
 */
export default function PageHeader({
  title,
  description,
  action = null,
}) {
  return (
    <header className="pb-4 border-b border-border flex flex-col sm:flex-row sm:items-end justify-between gap-4">
      <div className="space-y-1 max-w-2xl">
        <h1 className="font-serif text-2xl sm:text-3xl font-semibold text-ink">
          {title}
        </h1>
        {description && (
          <p className="text-sm sm:text-base text-ink-muted">
            {description}
          </p>
        )}
      </div>
      {action && (
        <div className="flex flex-wrap items-center gap-2 shrink-0">
          {action}
        </div>
      )}
    </header>
  );
}
