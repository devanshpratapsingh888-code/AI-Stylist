import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import { Bookmark, Trash2, Sparkles, Share2, Eye } from 'lucide-react';
import PageHeader from '../components/PageHeader';
import { Button, Dialog, EmptyState } from '../components/ui';
import { useSavedLooks } from '../context/SavedLooksContext';
import { useToast } from '../context/ToastContext';
import { resolveImageUrl } from '../api/stylist';
import {
  formatGarmentTitle,
  formatSentenceCase,
  GARMENT_FALLBACK_IMAGE,
  resolveColorHex,
} from '../utils/garment';

const PIECE_SLOTS = [
  { key: 'top', role: 'Top' },
  { key: 'bottom', role: 'Bottom' },
  { key: 'dress', role: 'Dress' },
  { key: 'shoes', role: 'Shoes' },
  { key: 'outerwear', role: 'Outerwear' },
];

export default function SavedPage() {
  const { savedLooks, removeLookWithUndo } = useSavedLooks();
  const { addToast } = useToast();
  const [zoomedItem, setZoomedItem] = useState(null);

  const copySummary = (look) => {
    const text = `${look.name}${look.match_score ? ` (${look.match_score}% match)` : ''}\nOccasion: ${look.occasion || 'Any'}\nNotes: ${look.stylist_notes || ''}`;
    navigator.clipboard?.writeText(text);
    addToast('Outfit notes copied.', 'success');
  };

  return (
    <div className="page-shell">
      <PageHeader
        title="Saved"
        description={
          savedLooks.length > 0
            ? `${savedLooks.length} saved ${savedLooks.length === 1 ? 'look' : 'looks'} from AI Stylist and Outfit Matcher.`
            : 'Outfits you save from AI Stylist and Outfit Matcher appear here.'
        }
      />

      {savedLooks.length === 0 ? (
        <EmptyState
          icon={Bookmark}
          title="No saved looks yet"
          description="Explore seasonal palettes and coordinated looks in AI Stylist, then save your favorites to revisit here."
          action={
            <Link to="/stylist" className="btn-primary">
              <Sparkles className="w-4 h-4" />
              <span>Go to AI Stylist</span>
            </Link>
          }
        />
      ) : (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          {savedLooks.map((look) => {
            const pieces = PIECE_SLOTS.map((slot) => ({
              ...slot,
              item: look[slot.key],
            })).filter((entry) => Boolean(entry.item));

            return (
              <article key={look.id} className="surface-card overflow-hidden flex flex-col">
                {/* Header */}
                <div className="px-6 py-4 border-b border-border bg-canvas flex flex-wrap items-center justify-between gap-3">
                  <div className="space-y-1 min-w-0">
                    <div className="flex flex-wrap items-center gap-2">
                      <h2 className="font-serif text-lg font-semibold text-ink">
                        {look.name}
                      </h2>
                      {look.match_score && (
                        <span className="px-2 py-0.5 rounded-[8px] bg-primary-soft border border-accent-border text-xs font-medium text-primary tabular-nums">
                          {look.match_score}% match
                        </span>
                      )}
                    </div>
                    <p className="text-xs text-ink-muted">
                      {[look.vibe, look.occasion].filter(Boolean).join(' · ')}
                    </p>
                  </div>

                  <div className="flex items-center gap-2 shrink-0">
                    <Button
                      variant="secondary"
                      size="sm"
                      onClick={() => copySummary(look)}
                      aria-label={`Copy summary for ${look.name}`}
                    >
                      <Share2 className="w-4 h-4" />
                      <span className="hidden sm:inline">Copy</span>
                    </Button>
                    <Button
                      variant="secondary"
                      size="sm"
                      onClick={() => removeLookWithUndo(look)}
                      aria-label={`Remove ${look.name}`}
                    >
                      <Trash2 className="w-4 h-4" />
                      <span>Remove</span>
                    </Button>
                  </div>
                </div>

                {/* Pieces */}
                <div className="p-6 space-y-4 flex-1 flex flex-col justify-between">
                  <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
                    {pieces.map(({ key, role, item }) => {
                      const title = formatGarmentTitle(item);
                      return (
                        <div
                          key={`${look.id}-${key}-${item.id}`}
                          className="rounded-[14px] border border-border bg-surface overflow-hidden flex flex-col"
                        >
                          <div
                            role="button"
                            tabIndex={0}
                            onClick={() => setZoomedItem(item)}
                            onKeyDown={(e) => {
                              if (e.key === 'Enter' || e.key === ' ') {
                                e.preventDefault();
                                setZoomedItem(item);
                              }
                            }}
                            aria-label={`Inspect ${title}`}
                            className="relative aspect-[3/4] bg-surface-muted overflow-hidden cursor-pointer group"
                          >
                            <img
                              src={resolveImageUrl(item.image_url)}
                              alt={title}
                              className="w-full h-full object-cover"
                              onError={(e) => {
                                if (e.currentTarget.dataset.fallbackApplied) return;
                                e.currentTarget.dataset.fallbackApplied = '1';
                                e.currentTarget.src = GARMENT_FALLBACK_IMAGE;
                              }}
                            />
                            <span className="absolute top-2 left-2 px-2 py-0.5 rounded-[8px] bg-surface/95 border border-border text-xs font-medium text-ink">
                              {role}
                            </span>
                            <span className="absolute bottom-2 right-2 w-8 h-8 rounded-[8px] bg-surface/90 border border-border text-ink opacity-0 group-hover:opacity-100 transition-opacity flex items-center justify-center">
                              <Eye className="w-4 h-4" />
                            </span>
                          </div>
                          <div className="p-2.5 space-y-1">
                            <p className="text-xs font-medium text-ink line-clamp-2 leading-snug">
                              {title}
                            </p>
                            {item.color && (
                              <span className="inline-flex items-center gap-1.5 text-xs text-ink-muted">
                                <span
                                  className="w-2.5 h-2.5 rounded-full border border-border-strong shrink-0"
                                  style={{ backgroundColor: resolveColorHex(item.color) }}
                                  aria-hidden="true"
                                />
                                <span className="truncate capitalize">{item.color}</span>
                              </span>
                            )}
                          </div>
                        </div>
                      );
                    })}
                  </div>

                  {look.stylist_notes && (
                    <div className="p-3.5 rounded-[8px] bg-canvas border border-border">
                      <p className="text-sm text-ink leading-relaxed">
                        {look.stylist_notes}
                      </p>
                    </div>
                  )}
                </div>
              </article>
            );
          })}
        </div>
      )}

      {/* Item Preview Dialog */}
      <Dialog
        open={Boolean(zoomedItem)}
        onClose={() => setZoomedItem(null)}
        title={zoomedItem ? formatGarmentTitle(zoomedItem) : ''}
        footer={
          <Button variant="primary" onClick={() => setZoomedItem(null)}>
            Close
          </Button>
        }
      >
        {zoomedItem && (
          <div className="space-y-4">
            <div className="aspect-[3/4] max-h-80 mx-auto rounded-[8px] overflow-hidden bg-surface-muted border border-border">
              <img
                src={resolveImageUrl(zoomedItem.image_url)}
                alt={formatGarmentTitle(zoomedItem)}
                className="w-full h-full object-cover"
                onError={(e) => {
                  if (e.currentTarget.dataset.fallbackApplied) return;
                  e.currentTarget.dataset.fallbackApplied = '1';
                  e.currentTarget.src = GARMENT_FALLBACK_IMAGE;
                }}
              />
            </div>

            <div className="grid grid-cols-2 gap-3 text-sm">
              <div className="p-3 rounded-[8px] bg-canvas border border-border">
                <span className="text-xs text-ink-muted block">Category</span>
                <span className="font-medium text-ink capitalize">{zoomedItem.category}</span>
              </div>
              <div className="p-3 rounded-[8px] bg-canvas border border-border">
                <span className="text-xs text-ink-muted block">Colour</span>
                <span className="font-medium text-ink capitalize">{zoomedItem.color}</span>
              </div>
              {zoomedItem.price && (
                <div className="p-3 rounded-[8px] bg-canvas border border-border">
                  <span className="text-xs text-ink-muted block">Price</span>
                  <span className="font-medium text-ink">{zoomedItem.price}</span>
                </div>
              )}
              {zoomedItem.palette_family && (
                <div className="p-3 rounded-[8px] bg-canvas border border-border">
                  <span className="text-xs text-ink-muted block">Season palette</span>
                  <span className="font-medium text-ink">
                    {formatSentenceCase(zoomedItem.palette_family)}
                  </span>
                </div>
              )}
            </div>
          </div>
        )}
      </Dialog>
    </div>
  );
}
