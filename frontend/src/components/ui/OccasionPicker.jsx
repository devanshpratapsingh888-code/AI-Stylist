import React from 'react';
import { Sparkles } from 'lucide-react';
import { OCCASIONS } from '../../data/occasions';

/**
 * Shared OccasionPicker used by both AI Stylist and Outfit Matcher.
 * Renders Lucide line icons (no emojis) and non-truncated labels.
 */
export default function OccasionPicker({
  value,
  onChange,
  includeAny = false,
  showDescriptions = true,
  columns = 2,
}) {
  const options = includeAny
    ? [
        {
          id: '',
          label: 'Any occasion',
          description: 'Show all compatible matches',
          icon: Sparkles,
        },
        ...OCCASIONS,
      ]
    : OCCASIONS;

  const gridCols = columns === 3 ? 'grid-cols-1 sm:grid-cols-2 lg:grid-cols-3' : 'grid-cols-1 sm:grid-cols-2';

  return (
    <div className={`grid ${gridCols} gap-2`} role="radiogroup" aria-label="Occasion">
      {options.map((occ) => {
        const Icon = occ.icon;
        const selected = value === occ.id;
        return (
          <button
            key={occ.id || 'any'}
            type="button"
            role="radio"
            aria-checked={selected}
            onClick={() => onChange(occ.id)}
            className={`min-h-[44px] p-3 rounded-[8px] border text-left transition-colors flex items-start gap-2.5 ${
              selected
                ? 'bg-primary text-surface border-primary'
                : 'bg-surface text-ink border-border hover:bg-surface-muted'
            }`}
          >
            <Icon
              className={`w-4 h-4 mt-0.5 shrink-0 ${
                selected ? 'text-accent' : 'text-ink-muted'
              }`}
            />
            <div className="min-w-0">
              <span className="block text-sm font-medium leading-snug">
                {occ.label}
              </span>
              {showDescriptions && occ.description && (
                <span
                  className={`block text-xs mt-0.5 leading-snug ${
                    selected ? 'text-surface/80' : 'text-ink-muted'
                  }`}
                >
                  {occ.description}
                </span>
              )}
            </div>
          </button>
        );
      })}
    </div>
  );
}
