import React, { useState, useEffect, useMemo, useCallback } from 'react';
import { useSearchParams, Link } from 'react-router-dom';
import {
  Sparkles,
  Heart,
  ThumbsUp,
  ThumbsDown,
  CheckCircle2,
  AlertCircle,
  Plus,
  Shuffle,
  Check,
  RefreshCw,
} from 'lucide-react';
import PageHeader from '../components/PageHeader';
import {
  Button,
  EmptyState,
  OccasionPicker,
  OutfitCardSkeleton,
} from '../components/ui';
import { getWardrobe } from '../api/wardrobe';
import { getRecommendations, submitFeedback } from '../api/recommend';
import { resolveImageUrl } from '../api/stylist';
import { TEST_USER_ID } from '../constants';
import { useToast } from '../context/ToastContext';
import { useSavedLooks } from '../context/SavedLooksContext';
import { OCCASIONS } from '../data/occasions';
import {
  formatGarmentTitle,
  GARMENT_FALLBACK_IMAGE,
  normalizeGarmentCategory,
  resolveColorHex,
} from '../utils/garment';

const PICKER_CATEGORIES = [
  { id: 'all', label: 'All' },
  { id: 'top', label: 'Tops' },
  { id: 'bottom', label: 'Bottoms' },
  { id: 'dress', label: 'Dresses' },
  { id: 'outerwear', label: 'Outerwear' },
  { id: 'shoes', label: 'Shoes' },
];

const NEUTRAL_COLORS = new Set(['black', 'white', 'beige', 'cream', 'grey', 'gray']);

function getSuggestedNextCategories(wardrobe) {
  const present = new Set(wardrobe.map((i) => normalizeGarmentCategory(i.category)));
  const missing = [];
  if (!present.has('top')) missing.push('a top');
  if (!present.has('bottom')) missing.push('a pair of bottoms');
  if (!present.has('shoes')) missing.push('shoes');
  if (!present.has('outerwear')) missing.push('outerwear');
  return missing;
}

function buildMatchReason(baseItem, recItem, occasionLabel) {
  const baseColor = (baseItem.color || '').toLowerCase().trim();
  const recColor = (recItem.color || '').toLowerCase().trim();

  let colorReason = '';
  if (NEUTRAL_COLORS.has(baseColor) || NEUTRAL_COLORS.has(recColor)) {
    colorReason = `${recItem.color} balances cleanly with neutral ${baseItem.color}.`;
  } else if (baseColor === recColor) {
    colorReason = `Tonal ${baseColor} pairing keeps the silhouette cohesive.`;
  } else {
    colorReason = `${baseItem.color} and ${recItem.color} create balanced visual contrast.`;
  }

  const sharedTags = (baseItem.style_tags || []).filter((t) =>
    (recItem.style_tags || []).some((rt) => rt.toLowerCase() === t.toLowerCase())
  );

  const styleReason =
    sharedTags.length > 0
      ? `Both share a ${sharedTags[0].toLowerCase()} style tag.`
      : occasionLabel && occasionLabel !== 'Any occasion'
      ? `Fits a ${occasionLabel.toLowerCase()} setting.`
      : 'Complementary wardrobe categories and textures.';

  return `${colorReason} ${styleReason}`;
}

function mapPairToSavedLook(baseItem, recItem, matchScore, reason, occasionLabel, suggestionId) {
  const look = {
    id: suggestionId ? `pair_${suggestionId}` : `pair_${baseItem.id}_${recItem.id}`,
    name: `${formatGarmentTitle(baseItem)} + ${formatGarmentTitle(recItem)}`,
    vibe: recItem.style_tags?.[0] || 'Wardrobe pairing',
    occasion: occasionLabel || 'Any occasion',
    match_score: Number(matchScore),
    stylist_notes: reason,
  };

  for (const piece of [baseItem, recItem]) {
    const slot = normalizeGarmentCategory(piece.category);
    const enriched = {
      ...piece,
      name: formatGarmentTitle(piece),
    };
    if (['top', 'bottom', 'dress', 'shoes', 'outerwear', 'accessory'].includes(slot) && !look[slot]) {
      look[slot] = enriched;
    } else if (!look.top) {
      look.top = enriched;
    } else if (!look.bottom) {
      look.bottom = enriched;
    }
  }

  return look;
}

export default function GetRecommendations() {
  const [searchParams] = useSearchParams();
  const [wardrobe, setWardrobe] = useState([]);
  const [loading, setLoading] = useState(true);
  const [wardrobeError, setWardrobeError] = useState(null);

  const [selectedBaseId, setSelectedBaseId] = useState(null);
  const [occasion, setOccasion] = useState('');
  const [categoryFilter, setCategoryFilter] = useState('all');

  const [recsLoading, setRecsLoading] = useState(false);
  const [recommendations, setRecommendations] = useState(null);
  const [recsError, setRecsError] = useState(null);
  const [feedbackState, setFeedbackState] = useState({});

  const { addToast } = useToast();
  const { isSaved, toggleSaveLook } = useSavedLooks();

  const runMatcher = useCallback(
    async (baseId, occId) => {
      if (!baseId) return;
      setRecsLoading(true);
      setRecsError(null);
      setFeedbackState({});

      const occasionObj = OCCASIONS.find((o) => o.id === occId);
      const matcherTag = occasionObj ? occasionObj.matcherTag : '';

      try {
        const data = await getRecommendations(TEST_USER_ID, baseId, matcherTag);
        setRecommendations(data);
      } catch (err) {
        const msg = err.message || 'Could not generate outfit pairings.';
        setRecsError(`${msg} Try again or choose another garment.`);
        addToast('Could not load pairings.', 'error');
      } finally {
        setRecsLoading(false);
      }
    },
    [addToast]
  );

  const loadWardrobe = useCallback(async () => {
    setLoading(true);
    setWardrobeError(null);
    try {
      const items = await getWardrobe(TEST_USER_ID, '', 100, 0);
      const list = Array.isArray(items) ? items : [];
      setWardrobe(list);

      const paramBaseId = searchParams.get('baseId');
      if (paramBaseId && list.some((i) => i.id === paramBaseId)) {
        setSelectedBaseId(paramBaseId);
        runMatcher(paramBaseId, '');
      } else if (list.length > 0) {
        setSelectedBaseId(list[0].id);
      }
    } catch (err) {
      setWardrobeError(
        err.message || 'Failed to load your wardrobe. Check that the backend is running.'
      );
    } finally {
      setLoading(false);
    }
  }, [searchParams, runMatcher]);

  useEffect(() => {
    loadWardrobe();
  }, [loadWardrobe]);

  const filteredWardrobe = useMemo(() => {
    if (categoryFilter === 'all') return wardrobe;
    return wardrobe.filter(
      (item) => normalizeGarmentCategory(item.category) === categoryFilter
    );
  }, [wardrobe, categoryFilter]);

  const selectedOccasionLabel = useMemo(() => {
    if (!occasion) return 'Any occasion';
    return OCCASIONS.find((o) => o.id === occasion)?.label || 'Any occasion';
  }, [occasion]);

  const missingNext = useMemo(() => getSuggestedNextCategories(wardrobe), [wardrobe]);

  const handleFeedback = async (recItemId, liked, suggestionId) => {
    try {
      await submitFeedback(TEST_USER_ID, suggestionId, liked);
      setFeedbackState((prev) => ({
        ...prev,
        [recItemId]: liked ? 'liked' : 'disliked',
      }));
      addToast(
        liked
          ? 'Saved preference. Similar pairings will rank higher.'
          : 'Noted. We will rank similar pairings lower.',
        'info'
      );
    } catch {
      addToast('Could not record feedback.', 'error');
    }
  };

  return (
    <div className="page-shell">
      <PageHeader
        title="Outfit matcher"
        description="Select a piece from your wardrobe to see compatible pairings from your closet."
      />

      {loading ? (
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
          <div className="lg:col-span-5">
            <OutfitCardSkeleton />
          </div>
          <div className="lg:col-span-7">
            <OutfitCardSkeleton />
          </div>
        </div>
      ) : wardrobeError ? (
        <div className="alert-error justify-between items-center" role="alert">
          <div className="flex items-start gap-3">
            <AlertCircle className="w-5 h-5 shrink-0 mt-0.5" />
            <div className="space-y-1">
              <p className="font-medium">Unable to load wardrobe</p>
              <p className="text-xs">{wardrobeError}</p>
            </div>
          </div>
          <Button variant="secondary" size="sm" onClick={loadWardrobe}>
            <RefreshCw className="w-4 h-4" />
            <span>Retry</span>
          </Button>
        </div>
      ) : wardrobe.length < 2 ? (
        <EmptyState
          icon={Shuffle}
          title="Your wardrobe needs at least two pieces to match"
          description={
            wardrobe.length === 0
              ? 'Your closet is currently empty. Add a top and a pair of bottoms first so we can suggest pairings.'
              : `You currently have 1 piece (${formatGarmentTitle(wardrobe[0])}). Add ${
                  missingNext.slice(0, 2).join(' or ') || 'another garment in a different category'
                } next to unlock outfit suggestions.`
          }
          action={
            <Link to="/upload" className="btn-primary">
              <Plus className="w-4 h-4" />
              <span>Add item</span>
            </Link>
          }
        />
      ) : (
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 lg:gap-8 items-start">
          {/* Left Column: Step 1 Garment Picker & Step 2 Occasion */}
          <aside className="lg:col-span-5 lg:sticky lg:top-20">
            <div className="surface-card p-5 space-y-5">
              {/* 1. Garment Picker */}
              <section className="space-y-3">
                <div className="flex items-center justify-between gap-2">
                  <h2 className="font-serif text-lg font-semibold text-ink">
                    1. Choose a garment
                  </h2>
                  <span className="text-xs text-ink-muted tabular-nums">
                    {wardrobe.length} in closet
                  </span>
                </div>

                {/* Category Filter */}
                <div className="flex flex-wrap gap-1.5">
                  {PICKER_CATEGORIES.map((cat) => {
                    const active = categoryFilter === cat.id;
                    return (
                      <button
                        key={cat.id}
                        type="button"
                        onClick={() => setCategoryFilter(cat.id)}
                        className={`min-h-[36px] px-2.5 py-1 rounded-[8px] text-xs font-medium transition-colors ${
                          active ? 'filter-pill-active' : 'filter-pill-idle'
                        }`}
                      >
                        {cat.label}
                      </button>
                    );
                  })}
                </div>

                {filteredWardrobe.length === 0 ? (
                  <p className="text-sm text-ink-muted py-4">
                    No garments in this category. Pick another category or add one.
                  </p>
                ) : (
                  <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-2 gap-3 max-h-[360px] overflow-y-auto pr-1">
                    {filteredWardrobe.map((item) => {
                      const selected = selectedBaseId === item.id;
                      const title = formatGarmentTitle(item);
                      return (
                        <button
                          key={item.id}
                          type="button"
                          onClick={() => setSelectedBaseId(item.id)}
                          aria-pressed={selected}
                          className={`text-left rounded-[14px] border overflow-hidden transition-colors bg-surface ${
                            selected
                              ? 'border-primary ring-2 ring-primary/20'
                              : 'border-border hover:border-border-strong'
                          }`}
                        >
                          <div className="relative aspect-[3/4] bg-surface-muted overflow-hidden">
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
                            {selected && (
                              <span
                                className="absolute top-2 right-2 w-6 h-6 rounded-full bg-primary text-surface flex items-center justify-center"
                                aria-hidden="true"
                              >
                                <Check className="w-3.5 h-3.5" />
                              </span>
                            )}
                          </div>
                          <div className="p-2.5 space-y-1">
                            <p className="text-xs font-medium text-ink truncate" title={title}>
                              {title}
                            </p>
                            <span className="inline-flex items-center gap-1.5 text-xs text-ink-muted">
                              <span
                                className="w-2.5 h-2.5 rounded-full border border-border-strong shrink-0"
                                style={{ backgroundColor: resolveColorHex(item.color) }}
                                aria-hidden="true"
                              />
                              <span className="truncate capitalize">{item.color}</span>
                            </span>
                          </div>
                        </button>
                      );
                    })}
                  </div>
                )}
              </section>

              {/* 2. Occasion */}
              <section className="space-y-2.5 pt-4 border-t border-border">
                <h2 className="font-serif text-lg font-semibold text-ink">
                  2. Choose an occasion
                </h2>
                <OccasionPicker
                  value={occasion}
                  onChange={setOccasion}
                  includeAny
                  showDescriptions={false}
                  columns={2}
                />
              </section>

              <Button
                variant="primary"
                fullWidth
                loading={recsLoading}
                disabled={!selectedBaseId}
                disabledReason={!selectedBaseId ? 'Select a garment above to continue.' : ''}
                onClick={() => runMatcher(selectedBaseId, occasion)}
              >
                <Sparkles className="w-4 h-4" />
                <span>{recsLoading ? 'Finding pairings...' : 'Find pairings'}</span>
              </Button>
            </div>
          </aside>

          {/* Right Column: Suggestions */}
          <section className="lg:col-span-7 space-y-4">
            {recsError && (
              <div className="alert-error" role="alert">
                <AlertCircle className="w-4 h-4 shrink-0 mt-0.5" />
                <span>{recsError}</span>
              </div>
            )}

            {recsLoading && (
              <div className="space-y-4">
                <OutfitCardSkeleton />
                <OutfitCardSkeleton />
              </div>
            )}

            {!recsLoading && !recommendations && !recsError && (
              <EmptyState
                icon={Shuffle}
                title="Suggestions appear here"
                description="Choose a garment and an occasion on the left, then select Find pairings to see outfits from your wardrobe."
              />
            )}

            {!recsLoading && recommendations && (
              <div className="space-y-4">
                <div className="flex flex-wrap items-baseline justify-between gap-2">
                  <div>
                    <h2 className="font-serif text-2xl font-semibold text-ink">
                      Suggested pairings
                    </h2>
                    <p className="text-sm text-ink-muted">
                      {recommendations.recommended_items.length}{' '}
                      {recommendations.recommended_items.length === 1 ? 'pairing' : 'pairings'} for{' '}
                      {formatGarmentTitle(recommendations.base_item)} · {selectedOccasionLabel}
                    </p>
                  </div>
                </div>

                {recommendations.recommended_items.length === 0 ? (
                  <EmptyState
                    icon={Plus}
                    title="No compatible pairings found"
                    description={
                      occasion
                        ? `No items matched "${selectedOccasionLabel}" for this piece. Try switching to Any occasion, or add ${
                            missingNext.slice(0, 2).join(' or ') || 'more garments in complementary categories'
                          }.`
                        : `Your wardrobe needs more variety to pair with ${formatGarmentTitle(
                            recommendations.base_item
                          )}. Add ${
                            missingNext.slice(0, 2).join(' or ') || 'items in another category'
                          } next.`
                    }
                    action={
                      <div className="flex flex-wrap items-center justify-center gap-2">
                        {occasion && (
                          <Button
                            variant="secondary"
                            onClick={() => {
                              setOccasion('');
                              runMatcher(selectedBaseId, '');
                            }}
                          >
                            Try Any occasion
                          </Button>
                        )}
                        <Link to="/upload" className="btn-primary">
                          <Plus className="w-4 h-4" />
                          <span>Add item</span>
                        </Link>
                      </div>
                    }
                  />
                ) : (
                  <div className="space-y-4">
                    {recommendations.recommended_items.map((recItem, idx) => {
                      const matchScore = recommendations.match_scores
                        ? Math.round(recommendations.match_scores[idx] * 100)
                        : Math.max(70, 95 - idx * 5);
                      const suggestionId = recommendations.suggestion_ids?.[idx];
                      const feedback = feedbackState[recItem.id];
                      const whyText = buildMatchReason(
                        recommendations.base_item,
                        recItem,
                        selectedOccasionLabel
                      );
                      const savedLookObj = mapPairToSavedLook(
                        recommendations.base_item,
                        recItem,
                        matchScore,
                        whyText,
                        selectedOccasionLabel,
                        suggestionId
                      );
                      const saved = isSaved(savedLookObj.id);

                      return (
                        <article key={recItem.id} className="surface-card p-5 space-y-4">
                          {/* Header */}
                          <div className="flex flex-wrap items-start justify-between gap-3">
                            <div className="space-y-1">
                              <div className="flex flex-wrap items-center gap-2">
                                <h3 className="font-serif text-lg font-semibold text-ink">
                                  {savedLookObj.name}
                                </h3>
                                <span className="px-2 py-0.5 rounded-[8px] bg-primary-soft border border-accent-border text-xs font-medium text-primary tabular-nums">
                                  {matchScore}% match
                                </span>
                              </div>
                              <p className="text-xs text-ink-muted">{selectedOccasionLabel}</p>
                            </div>

                            <Button
                              variant={saved ? 'primary' : 'secondary'}
                              size="sm"
                              onClick={() => toggleSaveLook(savedLookObj)}
                            >
                              <Heart className={`w-4 h-4 ${saved ? 'fill-current' : ''}`} />
                              <span>{saved ? 'Saved' : 'Save'}</span>
                            </Button>
                          </div>

                          {/* Pieces side by side */}
                          <div className="grid grid-cols-2 gap-4">
                            {[
                              { label: 'Selected piece', piece: recommendations.base_item },
                              { label: 'Suggested match', piece: recItem },
                            ].map(({ label, piece }) => {
                              const pieceTitle = formatGarmentTitle(piece);
                              return (
                                <div key={`${label}-${piece.id}`} className="space-y-2">
                                  <div className="aspect-[3/4] rounded-[8px] overflow-hidden bg-surface-muted border border-border">
                                    <img
                                      src={resolveImageUrl(piece.image_url)}
                                      alt={pieceTitle}
                                      className="w-full h-full object-cover"
                                      onError={(e) => {
                                        if (e.currentTarget.dataset.fallbackApplied) return;
                                        e.currentTarget.dataset.fallbackApplied = '1';
                                        e.currentTarget.src = GARMENT_FALLBACK_IMAGE;
                                      }}
                                    />
                                  </div>
                                  <div className="space-y-0.5">
                                    <p className="text-xs text-ink-muted">{label}</p>
                                    <p className="text-sm font-medium text-ink truncate">
                                      {pieceTitle}
                                    </p>
                                  </div>
                                </div>
                              );
                            })}
                          </div>

                          {/* Why they match */}
                          <div className="p-3.5 rounded-[8px] bg-canvas border border-border">
                            <p className="text-sm text-ink leading-relaxed">{whyText}</p>
                          </div>

                          {/* Feedback row */}
                          <div className="pt-2 border-t border-border flex flex-wrap items-center justify-between gap-3">
                            {feedback ? (
                              <span className="inline-flex items-center gap-2 text-xs font-medium text-primary">
                                <CheckCircle2 className="w-4 h-4" />
                                <span>
                                  {feedback === 'liked'
                                    ? 'Liked — similar pairings prioritized.'
                                    : 'Disliked — similar pairings ranked lower.'}
                                </span>
                              </span>
                            ) : (
                              <>
                                <span className="text-xs text-ink-muted">
                                  Does this pairing work for you?
                                </span>
                                <div className="flex items-center gap-2">
                                  <Button
                                    variant="secondary"
                                    size="sm"
                                    onClick={() =>
                                      handleFeedback(recItem.id, true, suggestionId)
                                    }
                                  >
                                    <ThumbsUp className="w-3.5 h-3.5" />
                                    <span>Works well</span>
                                  </Button>
                                  <Button
                                    variant="secondary"
                                    size="sm"
                                    onClick={() =>
                                      handleFeedback(recItem.id, false, suggestionId)
                                    }
                                  >
                                    <ThumbsDown className="w-3.5 h-3.5" />
                                    <span>Not for me</span>
                                  </Button>
                                </div>
                              </>
                            )}
                          </div>
                        </article>
                      );
                    })}
                  </div>
                )}
              </div>
            )}
          </section>
        </div>
      )}
    </div>
  );
}
