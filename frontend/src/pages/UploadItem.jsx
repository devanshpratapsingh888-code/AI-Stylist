import React, { useState, useEffect, useCallback } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import {
  Sparkles,
  CheckCircle2,
  AlertCircle,
  X,
  Plus,
  ArrowRight,
} from 'lucide-react';
import PageHeader from '../components/PageHeader';
import { Button, UploadZone } from '../components/ui';
import { uploadItem, updateItemTags, deleteItem } from '../api/wardrobe';
import { resolveImageUrl } from '../api/stylist';
import { TEST_USER_ID } from '../constants';
import { useToast } from '../context/ToastContext';
import {
  formatGarmentTitle,
  GARMENT_FALLBACK_IMAGE,
  normalizeGarmentCategory,
  resolveColorHex,
} from '../utils/garment';

const CATEGORY_OPTIONS = [
  { id: 'top', label: 'Tops' },
  { id: 'bottom', label: 'Bottoms' },
  { id: 'dress', label: 'Dresses' },
  { id: 'outerwear', label: 'Outerwear' },
  { id: 'shoes', label: 'Shoes' },
  { id: 'accessory', label: 'Accessories' },
];

export default function UploadItem() {
  const [file, setFile] = useState(null);
  const [preview, setPreview] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  // Uploaded item & review state
  const [result, setResult] = useState(null);
  const [editCategory, setEditCategory] = useState('top');
  const [editColor, setEditColor] = useState('');
  const [editTags, setEditTags] = useState([]);
  const [newTagInput, setNewTagInput] = useState('');
  const [savingReview, setSavingReview] = useState(false);
  const [confirmed, setConfirmed] = useState(false);

  const { addToast } = useToast();
  const navigate = useNavigate();

  // Clipboard paste support
  useEffect(() => {
    const handlePaste = (e) => {
      const items = e.clipboardData?.items;
      if (!items) return;
      for (const item of items) {
        if (item.type.indexOf('image') !== -1) {
          const pastedFile = item.getAsFile();
          if (pastedFile) {
            setFile(pastedFile);
            setPreview(URL.createObjectURL(pastedFile));
            setError(null);
            setResult(null);
            setConfirmed(false);
            addToast('Garment photo pasted from clipboard.', 'info');
            break;
          }
        }
      }
    };
    window.addEventListener('paste', handlePaste);
    return () => window.removeEventListener('paste', handlePaste);
  }, [addToast]);

  const handleFileSelect = useCallback((selected) => {
    setFile(selected);
    setPreview(URL.createObjectURL(selected));
    setError(null);
    setResult(null);
    setConfirmed(false);
  }, []);

  const handleClear = useCallback(() => {
    setFile(null);
    setPreview(null);
    setError(null);
    setResult(null);
    setConfirmed(false);
  }, []);

  const compressImage = (imageFile) => {
    return new Promise((resolve) => {
      const reader = new FileReader();
      reader.readAsDataURL(imageFile);
      reader.onload = (event) => {
        const img = new Image();
        img.src = event.target.result;
        img.onload = () => {
          const canvas = document.createElement('canvas');
          const MAX_WIDTH = 1000;
          const MAX_HEIGHT = 1000;
          let { width, height } = img;
          if (width > height && width > MAX_WIDTH) {
            height *= MAX_WIDTH / width;
            width = MAX_WIDTH;
          } else if (height > MAX_HEIGHT) {
            width *= MAX_HEIGHT / height;
            height = MAX_HEIGHT;
          }
          canvas.width = width;
          canvas.height = height;
          const ctx = canvas.getContext('2d');
          ctx.drawImage(img, 0, 0, width, height);
          canvas.toBlob(
            (blob) => {
              resolve(
                new File([blob], imageFile.name, {
                  type: 'image/jpeg',
                  lastModified: Date.now(),
                })
              );
            },
            'image/jpeg',
            0.85
          );
        };
      };
    });
  };

  const handleUpload = async (e) => {
    e.preventDefault();
    if (!file) return;

    setLoading(true);
    setError(null);
    try {
      const compressed = await compressImage(file);
      const data = await uploadItem(TEST_USER_ID, compressed);
      setResult(data);
      setEditCategory(normalizeGarmentCategory(data.category));
      setEditColor(data.color || '');
      setEditTags([...(data.style_tags || [])]);
      setConfirmed(false);
      addToast('Photo analyzed. Review the detected details below.', 'info');
    } catch (err) {
      setError(
        err.message ||
          'Upload failed. Check that the image is under 5 MB and the backend is running.'
      );
      addToast('Upload failed.', 'error');
    } finally {
      setLoading(false);
    }
  };

  const handleAddTag = (e) => {
    if (e.key === 'Enter' || e.key === ',') {
      e.preventDefault();
      const val = newTagInput.trim().replace(/^#/, '');
      if (val && !editTags.includes(val)) {
        setEditTags((prev) => [...prev, val]);
      }
      setNewTagInput('');
    }
  };

  const handleConfirmAndSave = async (e) => {
    e.preventDefault();
    if (!result) return;

    setSavingReview(true);
    setError(null);
    try {
      const updated = await updateItemTags(result.id, {
        category: editCategory,
        color: editColor.trim() || result.color,
        style_tags: editTags,
      });
      setResult(updated);
      setConfirmed(true);
      addToast('Garment saved to your wardrobe.', 'success');
    } catch (err) {
      setError(err.message || 'Could not save tag updates.');
      addToast('Could not save changes.', 'error');
    } finally {
      setSavingReview(false);
    }
  };

  const handleAddAnother = () => {
    setResult(null);
    setFile(null);
    setPreview(null);
    setConfirmed(false);
    setError(null);
  };

  const handleDiscardReview = async () => {
    if (result?.id) {
      try {
        await deleteItem(result.id);
      } catch {
        // Ignore cleanup failure if already removed
      }
    }
    handleAddAnother();
  };

  return (
    <div className="page-shell">
      <PageHeader
        title="Add item"
        description="Upload a photo of a garment. We detect category, colour and style automatically."
      />

      {/* Step 1: Upload Form */}
      {!result && (
        <div className="surface-card p-6 max-w-3xl">
          <form onSubmit={handleUpload} className="space-y-6">
            <UploadZone
              previewUrl={preview}
              onFileSelect={handleFileSelect}
              onClear={handleClear}
              title="Upload garment photo"
              subtitle="Drag and drop, click to browse, or paste (Ctrl+V)"
              hint="JPG, PNG, or WebP. Best results on a flat surface or hanger."
              previewAlt="Selected garment preview"
            />

            {error && (
              <div className="alert-error" role="alert">
                <AlertCircle className="w-4 h-4 shrink-0 mt-0.5" />
                <span>{error}</span>
              </div>
            )}

            <Button
              type="submit"
              variant="primary"
              loading={loading}
              disabled={!file}
              disabledReason={!file ? 'Add a garment photo to continue.' : ''}
            >
              <Sparkles className="w-4 h-4" />
              <span>{loading ? 'Detecting category, colour and style...' : 'Analyze garment'}</span>
            </Button>
          </form>
        </div>
      )}

      {/* Step 2: Two-column Review & Edit */}
      {result && !confirmed && (
        <div className="surface-card p-6 space-y-6">
          <div className="space-y-1 pb-4 border-b border-border">
            <h2 className="font-serif text-xl font-semibold text-ink">
              Review detected details
            </h2>
            <p className="text-sm text-ink-muted">
              We detect category, colour and style from your photo. Correct any field before confirming.
            </p>
          </div>

          <form
            onSubmit={handleConfirmAndSave}
            className="grid grid-cols-1 md:grid-cols-12 gap-6 items-start"
          >
            {/* Left: Image preview */}
            <div className="md:col-span-5">
              <div className="aspect-[3/4] rounded-[14px] overflow-hidden bg-surface-muted border border-border">
                <img
                  src={resolveImageUrl(result.image_url)}
                  alt={formatGarmentTitle(result)}
                  className="w-full h-full object-cover"
                  onError={(e) => {
                    if (e.currentTarget.dataset.fallbackApplied) return;
                    e.currentTarget.dataset.fallbackApplied = '1';
                    e.currentTarget.src = GARMENT_FALLBACK_IMAGE;
                  }}
                />
              </div>
            </div>

            {/* Right: Editable category, colour and tags */}
            <div className="md:col-span-7 space-y-4">
              <div className="space-y-1.5">
                <label
                  htmlFor="upload-category"
                  className="block text-sm font-medium text-ink"
                >
                  Category
                </label>
                <select
                  id="upload-category"
                  value={editCategory}
                  onChange={(e) => setEditCategory(e.target.value)}
                  className="input-field"
                >
                  {CATEGORY_OPTIONS.map((opt) => (
                    <option key={opt.id} value={opt.id}>
                      {opt.label}
                    </option>
                  ))}
                </select>
              </div>

              <div className="space-y-1.5">
                <label
                  htmlFor="upload-color"
                  className="block text-sm font-medium text-ink"
                >
                  Colour
                </label>
                <div className="flex items-center gap-2.5">
                  <span
                    className="w-6 h-6 rounded-full border border-border-strong shrink-0"
                    style={{ backgroundColor: resolveColorHex(editColor) }}
                    aria-hidden="true"
                  />
                  <input
                    id="upload-color"
                    type="text"
                    value={editColor}
                    onChange={(e) => setEditColor(e.target.value)}
                    placeholder="e.g. Blue"
                    className="input-field"
                  />
                </div>
              </div>

              <div className="space-y-2">
                <label
                  htmlFor="upload-tag-input"
                  className="block text-sm font-medium text-ink"
                >
                  Style tags
                </label>
                {editTags.length > 0 && (
                  <div className="flex flex-wrap gap-1.5">
                    {editTags.map((tag) => (
                      <span
                        key={tag}
                        className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-[8px] bg-surface-muted border border-border text-xs text-ink capitalize"
                      >
                        <span>{tag}</span>
                        <button
                          type="button"
                          onClick={() =>
                            setEditTags((prev) => prev.filter((t) => t !== tag))
                          }
                          aria-label={`Remove ${tag} tag`}
                          className="text-ink-muted hover:text-ink"
                        >
                          <X className="w-3.5 h-3.5" />
                        </button>
                      </span>
                    ))}
                  </div>
                )}
                <input
                  id="upload-tag-input"
                  type="text"
                  value={newTagInput}
                  onChange={(e) => setNewTagInput(e.target.value)}
                  onKeyDown={handleAddTag}
                  placeholder="Type a style tag and press Enter..."
                  className="input-field"
                />
              </div>

              {error && (
                <div className="alert-error" role="alert">
                  <AlertCircle className="w-4 h-4 shrink-0 mt-0.5" />
                  <span>{error}</span>
                </div>
              )}

              <div className="pt-2 flex flex-wrap items-center gap-3">
                <Button type="submit" variant="primary" loading={savingReview}>
                  Save to wardrobe
                </Button>
                <Button
                  type="button"
                  variant="secondary"
                  onClick={handleDiscardReview}
                  disabled={savingReview}
                >
                  Upload a different photo
                </Button>
              </div>
            </div>
          </form>
        </div>
      )}

      {/* Step 3: Saved Confirmation */}
      {result && confirmed && (
        <div className="surface-card p-6 space-y-6 max-w-3xl">
          <div className="flex items-start gap-3">
            <CheckCircle2 className="w-5 h-5 text-primary shrink-0 mt-0.5" />
            <div className="space-y-1">
              <h2 className="font-serif text-xl font-semibold text-ink">
                Saved to wardrobe
              </h2>
              <p className="text-sm text-ink-muted">
                {formatGarmentTitle(result)} is ready to use in your closet and Outfit Matcher.
              </p>
            </div>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-12 gap-6 items-center bg-canvas p-4 rounded-[14px] border border-border">
            <div className="sm:col-span-4 aspect-[3/4] rounded-[8px] overflow-hidden bg-surface-muted border border-border">
              <img
                src={resolveImageUrl(result.image_url)}
                alt={formatGarmentTitle(result)}
                className="w-full h-full object-cover"
                onError={(e) => {
                  if (e.currentTarget.dataset.fallbackApplied) return;
                  e.currentTarget.dataset.fallbackApplied = '1';
                  e.currentTarget.src = GARMENT_FALLBACK_IMAGE;
                }}
              />
            </div>

            <div className="sm:col-span-8 space-y-3">
              <h3 className="font-serif text-lg font-semibold text-ink">
                {formatGarmentTitle(result)}
              </h3>
              <div className="flex flex-wrap items-center gap-3 text-sm text-ink-muted">
                <span className="inline-flex items-center gap-1.5">
                  <span
                    className="w-3 h-3 rounded-full border border-border-strong"
                    style={{ backgroundColor: resolveColorHex(result.color) }}
                    aria-hidden="true"
                  />
                  <span className="capitalize">{result.color}</span>
                </span>
                <span>·</span>
                <span className="capitalize">{result.category}</span>
              </div>
              {result.style_tags?.length > 0 && (
                <div className="flex flex-wrap gap-1.5">
                  {result.style_tags.map((tag) => (
                    <span
                      key={tag}
                      className="px-2.5 py-0.5 rounded-[8px] bg-surface border border-border text-xs text-ink-muted capitalize"
                    >
                      {tag}
                    </span>
                  ))}
                </div>
              )}
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-3">
            <Button variant="primary" onClick={handleAddAnother}>
              <Plus className="w-4 h-4" />
              <span>Add another</span>
            </Button>
            <Link to="/wardrobe" className="btn-secondary">
              <span>View wardrobe</span>
              <ArrowRight className="w-4 h-4" />
            </Link>
            <Button
              variant="ghost"
              onClick={() => navigate(`/recommend?baseId=${result.id}`)}
            >
              Find pairings
            </Button>
          </div>
        </div>
      )}
    </div>
  );
}
