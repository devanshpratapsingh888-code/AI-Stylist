import React, { useState } from 'react';
import { Search, SlidersHorizontal, X } from 'lucide-react';

/**
 * Shared FilterBar with wrapping filter chips (with counts), optional search input,
 * sort dropdown, and clean mobile collapse.
 */
export default function FilterBar({
  categories = [],
  selectedCategory,
  onSelectCategory,
  searchValue = '',
  onSearchChange,
  searchPlaceholder = 'Search...',
  sortOptions = [],
  sortValue,
  onSortChange,
  extraControls = null,
}) {
  const [mobileOpen, setMobileOpen] = useState(false);

  return (
    <div className="surface-card p-4 space-y-4">
      <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4">
        {/* Mobile filter toggle */}
        <div className="flex items-center justify-between gap-2 sm:hidden">
          <button
            type="button"
            onClick={() => setMobileOpen((v) => !v)}
            className="btn-secondary min-h-[44px] px-3 py-2 text-sm"
            aria-expanded={mobileOpen}
          >
            <SlidersHorizontal className="w-4 h-4" />
            <span>Categories</span>
          </button>
          {sortOptions.length > 0 && (
            <select
              aria-label="Sort items"
              value={sortValue}
              onChange={(e) => onSortChange?.(e.target.value)}
              className="input-field w-auto min-h-[44px] text-sm"
            >
              {sortOptions.map((opt) => (
                <option key={opt.id} value={opt.id}>
                  {opt.label}
                </option>
              ))}
            </select>
          )}
        </div>

        {/* Wrapping category pills on tablet/desktop, collapsible on mobile */}
        {categories.length > 0 && (
          <div
            className={`${
              mobileOpen ? 'flex' : 'hidden sm:flex'
            } flex-wrap items-center gap-2`}
          >
            {categories.map((cat) => {
              const active = selectedCategory === cat.id;
              return (
                <button
                  key={cat.id}
                  type="button"
                  onClick={() => onSelectCategory?.(cat.id)}
                  aria-pressed={active}
                  className={`min-h-[44px] sm:min-h-[38px] px-3.5 py-2 rounded-[8px] text-sm font-medium transition-colors inline-flex items-center gap-2 ${
                    active ? 'filter-pill-active' : 'filter-pill-idle'
                  }`}
                >
                  <span>{cat.label}</span>
                  {typeof cat.count === 'number' && (
                    <span
                      className={`text-xs px-1.5 py-0.5 rounded-[8px] tabular-nums ${
                        active
                          ? 'bg-surface/15 text-surface'
                          : 'bg-surface-muted text-ink-muted'
                      }`}
                    >
                      {cat.count}
                    </span>
                  )}
                </button>
              );
            })}
          </div>
        )}

        {/* Right controls: extraControls, sort, search */}
        <div className="flex flex-wrap sm:flex-nowrap items-center gap-3 shrink-0">
          {extraControls}

          {sortOptions.length > 0 && (
            <div className="hidden sm:block">
              <select
                aria-label="Sort items"
                value={sortValue}
                onChange={(e) => onSortChange?.(e.target.value)}
                className="input-field w-auto min-h-[44px] sm:min-h-[38px] text-sm pr-8"
              >
                {sortOptions.map((opt) => (
                  <option key={opt.id} value={opt.id}>
                    {opt.label}
                  </option>
                ))}
              </select>
            </div>
          )}

          {onSearchChange && (
            <div className="relative w-full sm:w-64">
              <Search className="w-4 h-4 text-ink-muted absolute left-3 top-1/2 -translate-y-1/2 pointer-events-none" />
              <input
                type="search"
                aria-label={searchPlaceholder}
                placeholder={searchPlaceholder}
                value={searchValue}
                onChange={(e) => onSearchChange(e.target.value)}
                className="input-field min-h-[44px] sm:min-h-[38px] pl-9 pr-9 text-sm"
              />
              {searchValue && (
                <button
                  type="button"
                  onClick={() => onSearchChange('')}
                  aria-label="Clear search"
                  className="absolute right-1 top-1/2 -translate-y-1/2 w-8 h-8 flex items-center justify-center text-ink-muted hover:text-ink rounded-[8px]"
                >
                  <X className="w-4 h-4" />
                </button>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
