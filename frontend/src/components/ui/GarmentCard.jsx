import React, { useState, useRef, useEffect } from 'react';
import { MoreVertical } from 'lucide-react';
import { GARMENT_FALLBACK_IMAGE, resolveColorHex } from '../../utils/garment';

/**
 * Shared GarmentCard with fixed 3:4 image ratio, uniform neutral background,
 * two-line title, accurate color dot, tags, primary action, and optional overflow menu.
 */
export default function GarmentCard({
  imageUrl,
  title,
  color,
  price,
  badge,
  meta,
  tags = [],
  onClick,
  action = null,
  menuItems = [],
  selected = false,
}) {
  const [menuOpen, setMenuOpen] = useState(false);
  const menuRef = useRef(null);

  useEffect(() => {
    if (!menuOpen) return;
    const handleOutside = (e) => {
      if (menuRef.current && !menuRef.current.contains(e.target)) {
        setMenuOpen(false);
      }
    };
    const handleEsc = (e) => {
      if (e.key === 'Escape') setMenuOpen(false);
    };
    document.addEventListener('mousedown', handleOutside);
    document.addEventListener('keydown', handleEsc);
    return () => {
      document.removeEventListener('mousedown', handleOutside);
      document.removeEventListener('keydown', handleEsc);
    };
  }, [menuOpen]);

  const colorHex = resolveColorHex(color);

  return (
    <article
      className={`group relative rounded-[14px] bg-surface border transition-colors flex flex-col justify-between overflow-hidden ${
        selected
          ? 'border-primary ring-2 ring-primary/20'
          : 'border-border hover:border-border-strong'
      }`}
    >
      {/* Image area: fixed 3:4 ratio with uniform neutral surface */}
      <div
        onClick={onClick}
        role={onClick ? 'button' : undefined}
        tabIndex={onClick ? 0 : undefined}
        onKeyDown={
          onClick
            ? (e) => {
                if (e.key === 'Enter' || e.key === ' ') {
                  e.preventDefault();
                  onClick();
                }
              }
            : undefined
        }
        className={`relative aspect-[3/4] w-full bg-surface-muted overflow-hidden ${
          onClick ? 'cursor-pointer' : ''
        }`}
      >
        <img
          src={imageUrl}
          alt={title}
          loading="lazy"
          className="w-full h-full object-cover"
          onError={(e) => {
            if (e.currentTarget.dataset.fallbackApplied) return;
            e.currentTarget.dataset.fallbackApplied = '1';
            e.currentTarget.src = GARMENT_FALLBACK_IMAGE;
          }}
        />

        {badge && (
          <span className="absolute top-2 left-2 px-2 py-1 rounded-[8px] bg-surface/95 border border-border text-xs font-medium text-ink">
            {badge}
          </span>
        )}

        {menuItems.length > 0 && (
          <div ref={menuRef} className="absolute top-2 right-2">
            <button
              type="button"
              onClick={(e) => {
                e.stopPropagation();
                setMenuOpen((v) => !v);
              }}
              aria-label={`Actions for ${title}`}
              aria-expanded={menuOpen}
              className="w-11 h-11 rounded-[8px] bg-surface/95 border border-border text-ink hover:bg-surface flex items-center justify-center shadow-card"
            >
              <MoreVertical className="w-4 h-4" />
            </button>

            {menuOpen && (
              <div
                role="menu"
                className="absolute right-0 mt-1 w-40 rounded-[8px] bg-surface border border-border shadow-dialog py-1 z-20"
              >
                {menuItems.map((item) => {
                  const ItemIcon = item.icon;
                  return (
                    <button
                      key={item.label}
                      type="button"
                      role="menuitem"
                      onClick={(e) => {
                        e.stopPropagation();
                        setMenuOpen(false);
                        item.onClick();
                      }}
                      className={`w-full min-h-[44px] px-3 py-2 text-left text-sm flex items-center gap-2 transition-colors ${
                        item.destructive
                          ? 'text-danger hover:bg-danger-soft'
                          : 'text-ink hover:bg-surface-muted'
                      }`}
                    >
                      {ItemIcon && <ItemIcon className="w-4 h-4 shrink-0" />}
                      <span>{item.label}</span>
                    </button>
                  );
                })}
              </div>
            )}
          </div>
        )}
      </div>

      {/* Body */}
      <div className="p-4 flex-1 flex flex-col justify-between gap-3">
        <div className="space-y-2">
          <h3
            onClick={onClick}
            className={`font-sans text-sm font-medium text-ink line-clamp-2 leading-snug ${
              onClick ? 'cursor-pointer hover:text-primary' : ''
            }`}
            title={title}
          >
            {title}
          </h3>

          <div className="flex items-center justify-between gap-2 text-xs text-ink-muted">
            {color && (
              <span className="inline-flex items-center gap-1.5 min-w-0">
                <span
                  className="w-3 h-3 rounded-full border border-border-strong shrink-0"
                  style={{ backgroundColor: colorHex }}
                  aria-hidden="true"
                />
                <span className="truncate capitalize">{color}</span>
              </span>
            )}
            {price && (
              <span className="font-medium text-ink shrink-0 tabular-nums">
                {price}
              </span>
            )}
          </div>

          {meta && <p className="text-xs text-ink-muted">{meta}</p>}

          {tags.length > 0 && (
            <div className="flex flex-wrap gap-1.5 pt-1">
              {tags.slice(0, 3).map((tag) => (
                <span
                  key={tag}
                  className="px-2 py-0.5 rounded-[8px] bg-surface-muted border border-border text-xs text-ink-muted"
                >
                  {tag}
                </span>
              ))}
            </div>
          )}
        </div>

        {action && <div className="pt-2 border-t border-border">{action}</div>}
      </div>
    </article>
  );
}
