import React, { useState, useEffect, useCallback } from 'react';
import {
  Sparkles,
  Heart,
  RefreshCw,
  AlertCircle,
  X,
  ArrowLeftRight,
} from 'lucide-react';
import {
  Button,
  Dialog,
  SegmentedControl,
  Skeleton,
  UploadZone,
} from '../components/ui';
import {
  getStylistRecommendations,
  reRecommendOutfit,
  replaceOutfitItem,
  resolveImageUrl,
} from '../api/stylist';
import { useSavedLooks } from '../context/SavedLooksContext';
import { useToast } from '../context/ToastContext';
import { OCCASIONS } from '../data/occasions';
import {
  formatGarmentTitle,
  formatSentenceCase,
  GARMENT_FALLBACK_IMAGE,
  resolveColorHex,
} from '../utils/garment';

const CATEGORY_OPTIONS = [
  { id: 'All', label: 'Any' },
  { id: 'Men', label: 'Men' },
  { id: 'Women', label: 'Women' },
];

const ACCEPTED_TYPES = new Set(['image/jpeg', 'image/png', 'image/webp']);
const MAX_FILE_BYTES = 10 * 1024 * 1024;

const PIECE_SLOTS = [
  { key: 'top', slot: 'top' },
  { key: 'bottom', slot: 'bottom' },
  { key: 'dress', slot: 'dress' },
  { key: 'shoes', slot: 'shoes' },
  { key: 'outerwear', slot: 'outerwear' },
];

function getOutfitSignature(outfit) {
  if (!outfit) return '';
  const ids = PIECE_SLOTS.map(({ key }) => outfit[key]?.id)
    .filter(Boolean)
    .sort();
  return ids.join('|');
}

function getUndertoneSummary(analysis) {
  const undertone = (analysis?.undertone || '').toLowerCase();
  if (undertone.includes('warm')) {
    return 'Your skin tone has warm golden balance, so warm-based colours brighten your features.';
  }
  if (undertone.includes('neutral')) {
    return 'Your skin tone sits near neutral with cool balance, so soft muted shades suit you best.';
  }
  return 'Your skin tone has cool pink-blue balance, so crisp and cool-tinted hues keep you balanced.';
}

export default function StylistPage() {
  const [selectedFile, setSelectedFile] = useState(null);
  const [previewUrl, setPreviewUrl] = useState(null);
  const [uploadError, setUploadError] = useState(null);

  const [occasion, setOccasion] = useState('Casual');
  const [gender, setGender] = useState('All');

  const [showForm, setShowForm] = useState(true);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  const [analysis, setAnalysis] = useState(null);
  const [uploadedImageUrl, setUploadedImageUrl] = useState('');
  const [outfit, setOutfit] = useState(null);
  const [shownSignatures, setShownSignatures] = useState([]);
  const [exhausted, setExhausted] = useState(false);

  // "Why these colours?" drawer
  const [colorsDrawerOpen, setColorsDrawerOpen] = useState(false);

  // "Replace this item" modal
  const [selectedPiece, setSelectedPiece] = useState(null); // { slot, item }
  const [replacing, setReplacing] = useState(false);
  const [replacedIdsBySlot, setReplacedIdsBySlot] = useState({});

  const { isSaved, toggleSaveLook, removeLookWithUndo } = useSavedLooks();
  const { addToast } = useToast();

  // Revoke object URLs cleanly
  useEffect(() => {
    return () => {
      if (previewUrl && previewUrl.startsWith('blob:')) {
        URL.revokeObjectURL(previewUrl);
      }
    };
  }, [previewUrl]);

  // Close drawer on Escape
  useEffect(() => {
    if (!colorsDrawerOpen) return;
    const onKeyDown = (e) => {
      if (e.key === 'Escape') setColorsDrawerOpen(false);
    };
    document.addEventListener('keydown', onKeyDown);
    return () => document.removeEventListener('keydown', onKeyDown);
  }, [colorsDrawerOpen]);

  const validateAndSetFile = useCallback((file) => {
    if (!file) return;
    if (!ACCEPTED_TYPES.has(file.type)) {
      setUploadError('Unsupported file type. Choose a JPG, PNG, or WebP photo.');
      return;
    }
    if (file.size > MAX_FILE_BYTES) {
      setUploadError('This photo is larger than 10 MB. Choose a smaller file.');
      return;
    }
    setUploadError(null);
    setError(null);
    setSelectedFile(file);
    setPreviewUrl(URL.createObjectURL(file));
  }, []);

  // Clipboard paste support
  useEffect(() => {
    const handlePaste = (e) => {
      const items = e.clipboardData?.items;
      if (!items) return;
      for (const item of items) {
        if (item.type.indexOf('image') !== -1) {
          const pasted = item.getAsFile();
          if (pasted) {
            validateAndSetFile(pasted);
            setShowForm(true);
            break;
          }
        }
      }
    };
    window.addEventListener('paste', handlePaste);
    return () => window.removeEventListener('paste', handlePaste);
  }, [validateAndSetFile]);

  const handleClearFile = () => {
    setSelectedFile(null);
    setPreviewUrl(null);
    setUploadError(null);
    setError(null);
  };

  const handleGetOutfit = async () => {
    if (!selectedFile) {
      setUploadError('Add a photo first to get your outfit.');
      return;
    }

    setLoading(true);
    setError(null);
    setExhausted(false);
    setReplacedIdsBySlot({});

    try {
      const data = await getStylistRecommendations(selectedFile, gender, occasion);
      const nextOutfit = data.outfits?.[0] || null;
      const sig = getOutfitSignature(nextOutfit);

      setAnalysis(data.person_analysis);
      setUploadedImageUrl(data.uploaded_image_url || '');
      setOutfit(nextOutfit);
      setShownSignatures(sig ? [sig] : []);
      setExhausted(Boolean(data.exhausted));
      setShowForm(false);
    } catch (err) {
      const msg = err.message || '';
      if (msg.toLowerCase().includes('failed to fetch') || msg.toLowerCase().includes('network')) {
        setError('Could not reach the styling server. Check that the backend is running on port 8000 and try again.');
      } else {
        setError(msg || 'Could not analyze this photo. Try a clearer, well-lit portrait.');
      }
    } finally {
      setLoading(false);
    }
  };

  const runReRecommend = async (nextOccasion, nextGender, nextExcludeSigs = []) => {
    if (!analysis) return;
    setLoading(true);
    setError(null);
    setReplacedIdsBySlot({});

    try {
      const data = await reRecommendOutfit(analysis, nextOccasion, nextGender, nextExcludeSigs);
      const nextOutfit = data.outfits?.[0] || null;

      if (data.exhausted || !nextOutfit) {
        setExhausted(true);
        if (!nextOutfit && nextExcludeSigs.length === 0) {
          setOutfit(null);
        }
      } else {
        const sig = getOutfitSignature(nextOutfit);
        setOutfit(nextOutfit);
        setExhausted(false);
        setShownSignatures(sig ? [...nextExcludeSigs, sig] : nextExcludeSigs);
      }
    } catch (err) {
      const msg = err.message || '';
      if (msg.toLowerCase().includes('failed to fetch')) {
        setError('Could not reach the styling server. Check that the backend is running and try again.');
      } else {
        setError(msg || 'Could not update your outfit. Try another occasion or category.');
      }
    } finally {
      setLoading(false);
    }
  };

  const handleOccasionChange = (nextOcc) => {
    setOccasion(nextOcc);
    if (!showForm && analysis) {
      setExhausted(false);
      runReRecommend(nextOcc, gender, []);
    }
  };

  const handleCategoryChange = (nextGender) => {
    setGender(nextGender);
    if (!showForm && analysis) {
      setExhausted(false);
      runReRecommend(occasion, nextGender, []);
    }
  };

  const handleShowAnother = () => {
    if (loading || exhausted || !analysis) return;
    runReRecommend(occasion, gender, shownSignatures);
  };

  const handleReplaceSelected = async () => {
    if (!selectedPiece || !analysis || !outfit || replacing) return;
    const { slot, item } = selectedPiece;
    const prevExcluded = replacedIdsBySlot[slot] || [];
    const nextExcluded = Array.from(new Set([...prevExcluded, item.id]));

    setReplacing(true);
    try {
      const res = await replaceOutfitItem(analysis, occasion, gender, slot, nextExcluded);
      if (!res.item) {
        addToast(res.message || `No other ${slot} options match these filters.`, 'info');
        setSelectedPiece(null);
        return;
      }

      const updatedOutfit = { ...outfit, [slot]: res.item };
      setOutfit(updatedOutfit);
      setReplacedIdsBySlot((prev) => ({ ...prev, [slot]: nextExcluded }));
      setSelectedPiece(null);
      addToast(`Replaced with ${formatGarmentTitle(res.item)}.`, 'success');
    } catch (err) {
      addToast(err.message || 'Could not replace this item.', 'error');
    } finally {
      setReplacing(false);
    }
  };

  const handleSaveToggle = () => {
    if (!outfit) return;
    if (isSaved(outfit.id)) {
      removeLookWithUndo(outfit);
    } else {
      toggleSaveLook(outfit);
    }
  };

  const portraitSrc = previewUrl || resolveImageUrl(uploadedImageUrl);
  const pieces = outfit
    ? PIECE_SLOTS.map(({ key, slot }) => ({ key, slot, item: outfit[key] })).filter((x) =>
        Boolean(x.item)
      )
    : [];
  const occasionObj = OCCASIONS.find((o) => o.id === occasion);
  const occasionLabel = (occasionObj?.label || occasion).toLowerCase();
  const saved = outfit ? isSaved(outfit.id) : false;

  // Before analysis (or when user clicks "Change"): single centred column max 560px
  if (showForm) {
    return (
      <div className="app-container py-8 sm:py-12">
        <div className="max-w-[560px] mx-auto space-y-6">
          <h1 className="font-serif text-2xl sm:text-3xl font-semibold text-ink text-center">
            Find your outfit
          </h1>

          <div className="space-y-6">
            <UploadZone
              previewUrl={previewUrl}
              onFileSelect={validateAndSetFile}
              onClear={handleClearFile}
              title="Upload your photo"
              subtitle="Drag and drop, browse, or paste (Ctrl+V)"
              hint="JPG, PNG, or WebP up to 10 MB"
              previewAlt="Your uploaded portrait"
              error={uploadError}
            />

            <div className="space-y-2">
              <p className="text-base font-medium text-ink">Occasion</p>
              <div className="flex flex-wrap gap-2" role="radiogroup" aria-label="Occasion">
                {OCCASIONS.map((occ) => {
                  const Icon = occ.icon;
                  const active = occasion === occ.id;
                  return (
                    <button
                      key={occ.id}
                      type="button"
                      role="radio"
                      aria-checked={active}
                      onClick={() => setOccasion(occ.id)}
                      className={`min-h-[44px] px-3.5 py-2 rounded-[8px] border text-sm font-medium inline-flex items-center gap-2 transition-colors ${
                        active
                          ? 'bg-primary text-surface border-primary'
                          : 'bg-surface text-ink border-border hover:bg-surface-muted'
                      }`}
                    >
                      <Icon className={`w-4 h-4 ${active ? 'text-accent' : 'text-ink-muted'}`} />
                      <span>{occ.label}</span>
                    </button>
                  );
                })}
              </div>
            </div>

            <div className="space-y-2">
              <p className="text-base font-medium text-ink">Category</p>
              <SegmentedControl
                ariaLabel="Category"
                options={CATEGORY_OPTIONS}
                value={gender}
                onChange={setGender}
                fullWidth
              />
            </div>

            {error && (
              <div className="alert-error" role="alert">
                <AlertCircle className="w-5 h-5 shrink-0 mt-0.5" />
                <span>{error}</span>
              </div>
            )}

            <Button
              variant="primary"
              size="lg"
              fullWidth
              loading={loading}
              disabled={!selectedFile}
              disabledReason={!selectedFile ? 'Add a photo to continue.' : ''}
              onClick={handleGetOutfit}
            >
              <Sparkles className="w-4 h-4" />
              <span>{loading ? 'Finding your outfit...' : 'Get my outfit'}</span>
            </Button>
          </div>
        </div>
      </div>
    );
  }

  // After analysis: slim summary bar + max-w-[960px] single outfit result
  return (
    <div className="app-container py-4 pb-28 sm:pb-6 space-y-4">
      <div className="max-w-[960px] mx-auto space-y-4">
        {/* Slim summary bar */}
        <div className="bg-surface border border-border rounded-[14px] px-4 py-3 flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-3 min-w-0">
            <div className="w-10 h-12 rounded-[8px] overflow-hidden bg-surface-muted border border-border shrink-0">
              <img
                src={portraitSrc}
                alt="Your portrait"
                className="w-full h-full object-cover"
                onError={(e) => {
                  if (e.currentTarget.dataset.fallbackApplied) return;
                  e.currentTarget.dataset.fallbackApplied = '1';
                  e.currentTarget.src = GARMENT_FALLBACK_IMAGE;
                }}
              />
            </div>
            <div className="flex flex-wrap items-center gap-2">
              <select
                aria-label="Change occasion"
                value={occasion}
                disabled={loading}
                onChange={(e) => handleOccasionChange(e.target.value)}
                className="min-h-[40px] px-3 py-1.5 rounded-[8px] border border-border bg-canvas text-sm font-medium text-ink"
              >
                {OCCASIONS.map((o) => (
                  <option key={o.id} value={o.id}>
                    {o.label}
                  </option>
                ))}
              </select>

              <SegmentedControl
                ariaLabel="Change category"
                options={CATEGORY_OPTIONS}
                value={gender}
                onChange={handleCategoryChange}
              />
            </div>
          </div>

          <Button
            variant="ghost"
            size="sm"
            disabled={loading}
            onClick={() => setShowForm(true)}
          >
            Change
          </Button>
        </div>

        {/* Loading skeleton */}
        {loading && (
          <div className="space-y-4" aria-live="polite">
            <p className="text-base text-ink-muted flex items-center gap-2">
              <RefreshCw className="w-4 h-4 animate-spin text-primary" />
              <span>Finding your {occasionLabel} outfit...</span>
            </p>
            <div className="grid grid-cols-2 sm:grid-cols-3 gap-4 sm:gap-6">
              {[1, 2, 3].map((n) => (
                <div key={n} className="space-y-2">
                  <Skeleton className="aspect-[3/4] w-full rounded-[14px]" />
                  <Skeleton className="h-4 w-4/5" />
                  <Skeleton className="h-4 w-1/3" />
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Error banner (keeps user's choices) */}
        {!loading && error && (
          <div className="alert-error justify-between items-center" role="alert">
            <div className="flex items-start gap-3">
              <AlertCircle className="w-5 h-5 shrink-0 mt-0.5" />
              <span>{error}</span>
            </div>
            <Button variant="secondary" size="sm" onClick={() => runReRecommend(occasion, gender, [])}>
              Try again
            </Button>
          </div>
        )}

        {/* Single outfit result */}
        {!loading && !error && outfit && (
          <div className="space-y-4">
            <div className="space-y-1">
              <h1 className="font-serif text-2xl sm:text-3xl font-semibold text-ink">
                Your {occasionLabel} outfit
              </h1>
              {analysis?.season_type && (
                <p className="text-base text-ink-muted">
                  Picked for your {analysis.season_type.toLowerCase()} colouring
                </p>
              )}
            </div>

            {outfit.missing_slots?.length > 0 && (
              <p className="text-base text-ink-muted">
                No matching {outfit.missing_slots.join(', ')} found in your dataset for this palette and occasion.
              </p>
            )}

            {/* One row on desktop, 2-column grid at 375px */}
            {pieces.length > 0 && (
              <div
                className={`grid grid-cols-2 gap-4 sm:gap-5 ${
                  pieces.length === 2
                    ? 'sm:grid-cols-2 max-w-xl'
                    : pieces.length === 4
                    ? 'sm:grid-cols-4'
                    : 'sm:grid-cols-3 max-w-3xl'
                }`}
              >
                {pieces.map(({ key, slot, item }) => {
                  const title = formatGarmentTitle(item);
                  return (
                    <button
                      key={`${key}-${item.id}`}
                      type="button"
                      onClick={() => setSelectedPiece({ slot, item })}
                      className="group text-left space-y-2 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-primary rounded-[14px]"
                    >
                      <div className="aspect-[3/4] w-full sm:max-w-[220px] rounded-[14px] overflow-hidden bg-surface border border-border group-hover:border-border-strong transition-colors flex items-center justify-center p-2">
                        <img
                          src={resolveImageUrl(item.image_url)}
                          alt={title}
                          className="w-full h-full object-contain"
                          onError={(e) => {
                            if (e.currentTarget.dataset.fallbackApplied) return;
                            e.currentTarget.dataset.fallbackApplied = '1';
                            e.currentTarget.src = GARMENT_FALLBACK_IMAGE;
                          }}
                        />
                      </div>
                      <div className="space-y-1 px-0.5">
                        <p className="text-sm sm:text-base font-medium text-ink leading-snug">
                          {title}
                        </p>
                        <span className="inline-flex items-center gap-1.5 text-sm text-ink-muted">
                          <span
                            className="w-3 h-3 rounded-full border border-border-strong shrink-0"
                            style={{ backgroundColor: resolveColorHex(item.color) }}
                            aria-hidden="true"
                          />
                          <span className="capitalize">{item.color}</span>
                        </span>
                      </div>
                    </button>
                  );
                })}
              </div>
            )}

            {/* One short sentence (< 20 words) */}
            {outfit.stylist_notes && (
              <p className="text-base text-ink leading-relaxed">{outfit.stylist_notes}</p>
            )}

            {exhausted && (
              <p className="text-sm text-ink-muted">
                No other distinct outfits match these filters. Try another occasion or category.
              </p>
            )}

            {/* Desktop actions + Why these colours? link */}
            <div className="flex flex-wrap items-center justify-between gap-4 pt-1">
              <div className="hidden sm:flex items-center gap-3">
                <Button variant="primary" onClick={handleSaveToggle}>
                  <Heart className={`w-4 h-4 ${saved ? 'fill-current' : ''}`} />
                  <span>{saved ? 'Saved' : 'Save outfit'}</span>
                </Button>
                <Button
                  variant="secondary"
                  disabled={exhausted || loading}
                  onClick={handleShowAnother}
                >
                  Show another
                </Button>
              </div>

              <button
                type="button"
                onClick={() => setColorsDrawerOpen(true)}
                className="min-h-[44px] text-sm font-medium text-primary underline underline-offset-4 hover:text-primary-hover"
              >
                Why these colours?
              </button>
            </div>
          </div>
        )}
      </div>

      {/* Fixed bottom bar on 375px mobile */}
      {!loading && !error && outfit && (
        <div className="sm:hidden fixed bottom-0 inset-x-0 z-30 bg-surface border-t border-border px-4 py-3 flex items-center gap-3">
          <Button variant="primary" fullWidth onClick={handleSaveToggle}>
            <Heart className={`w-4 h-4 ${saved ? 'fill-current' : ''}`} />
            <span>{saved ? 'Saved' : 'Save outfit'}</span>
          </Button>
          <Button
            variant="secondary"
            fullWidth
            disabled={exhausted || loading}
            onClick={handleShowAnother}
          >
            Show another
          </Button>
        </div>
      )}

      {/* Replace this item Dialog */}
      <Dialog
        open={Boolean(selectedPiece)}
        onClose={() => !replacing && setSelectedPiece(null)}
        title={selectedPiece ? formatGarmentTitle(selectedPiece.item) : ''}
        description={
          selectedPiece ? `Colour: ${selectedPiece.item.color}` : ''
        }
        maxWidth="max-w-sm"
        footer={
          <>
            <Button
              variant="secondary"
              onClick={() => setSelectedPiece(null)}
              disabled={replacing}
            >
              Close
            </Button>
            <Button
              variant="primary"
              onClick={handleReplaceSelected}
              loading={replacing}
            >
              <ArrowLeftRight className="w-4 h-4" />
              <span>Replace this item</span>
            </Button>
          </>
        }
      >
        {selectedPiece && (
          <div className="aspect-[3/4] max-h-72 mx-auto rounded-[8px] overflow-hidden bg-surface border border-border flex items-center justify-center p-2">
            <img
              src={resolveImageUrl(selectedPiece.item.image_url)}
              alt={formatGarmentTitle(selectedPiece.item)}
              className="w-full h-full object-contain"
              onError={(e) => {
                if (e.currentTarget.dataset.fallbackApplied) return;
                e.currentTarget.dataset.fallbackApplied = '1';
                e.currentTarget.src = GARMENT_FALLBACK_IMAGE;
              }}
            />
          </div>
        )}
      </Dialog>

      {/* "Why these colours?" Slide-over Drawer */}
      {colorsDrawerOpen && analysis && (
        <div
          className="fixed inset-0 z-50 flex justify-end bg-ink/40"
          role="dialog"
          aria-modal="true"
          aria-labelledby="colors-drawer-title"
          onClick={() => setColorsDrawerOpen(false)}
        >
          <div
            className="w-full max-w-md bg-surface h-full border-l border-border shadow-dialog flex flex-col"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="px-6 py-4 border-b border-border flex items-center justify-between">
              <h2 id="colors-drawer-title" className="font-serif text-xl font-semibold text-ink">
                Why these colours?
              </h2>
              <button
                type="button"
                onClick={() => setColorsDrawerOpen(false)}
                aria-label="Close colour details"
                className="w-11 h-11 -mr-2 rounded-[8px] text-ink-muted hover:text-ink hover:bg-surface-muted flex items-center justify-center"
              >
                <X className="w-5 h-5" />
              </button>
            </div>

            <div className="p-6 overflow-y-auto space-y-6 flex-1">
              <div className="space-y-1">
                <p className="text-xs font-medium text-ink-muted">
                  {analysis.undertone} undertone
                </p>
                <p className="font-serif text-2xl font-semibold text-ink">
                  {formatSentenceCase(analysis.season_type)}
                </p>
                <p className="text-base text-ink-muted leading-relaxed pt-1">
                  {getUndertoneSummary(analysis)}
                </p>
              </div>

              <div className="space-y-3 pt-4 border-t border-border">
                <h3 className="font-serif text-lg font-semibold text-ink">
                  Flattering colours
                </h3>
                <div className="grid grid-cols-2 gap-2.5">
                  {(analysis.flattering_colors || []).slice(0, 6).map((c) => (
                    <div
                      key={c.name}
                      className="p-2.5 rounded-[8px] border border-border bg-canvas flex items-center gap-2.5"
                    >
                      <span
                        className="w-5 h-5 rounded-[8px] border border-border-strong shrink-0"
                        style={{ backgroundColor: c.hex }}
                        aria-hidden="true"
                      />
                      <span className="text-sm text-ink">{c.name}</span>
                    </div>
                  ))}
                </div>
              </div>

              {analysis.avoid_colors?.length > 0 && (
                <div className="space-y-3 pt-4 border-t border-border">
                  <h3 className="font-serif text-lg font-semibold text-ink">
                    Colours to avoid
                  </h3>
                  <div className="flex flex-wrap gap-2">
                    {analysis.avoid_colors.map((c) => (
                      <span
                        key={c.name}
                        className="inline-flex items-center gap-2 px-3 py-1.5 rounded-[8px] bg-surface-muted border border-border text-sm text-ink"
                      >
                        <span
                          className="w-3 h-3 rounded-full border border-border-strong shrink-0"
                          style={{ backgroundColor: c.hex }}
                          aria-hidden="true"
                        />
                        <span>{c.name}</span>
                      </span>
                    ))}
                  </div>
                </div>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
