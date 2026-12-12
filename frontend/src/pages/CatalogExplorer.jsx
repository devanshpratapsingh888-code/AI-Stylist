import { useState, useEffect, useMemo, useCallback, useRef } from 'react';
import {
  BookOpen,
  UploadCloud,
  AlertCircle,
  ChevronLeft,
  ChevronRight,
  ChevronDown,
  CheckCircle2,
  Trash2,
  RotateCcw,
  Settings,
  RefreshCw,
} from 'lucide-react';
import PageHeader from '../components/PageHeader';
import {
  Button,
  Dialog,
  EmptyState,
  FilterBar,
  GarmentCard,
  GarmentCardSkeleton,
  SegmentedControl,
} from '../components/ui';
import {
  fetchCatalogItems,
  importKaggleDataset,
  clearCatalog,
  restoreDemoCatalog,
  resolveImageUrl,
} from '../api/stylist';
import { useToast } from '../context/ToastContext';
import { useAuth } from '../context/AuthContext';
import {
  formatGarmentTitle,
  formatSentenceCase,
  GARMENT_FALLBACK_IMAGE,
  resolveColorHex,
} from '../utils/garment';

const CATEGORY_DEFS = [
  { id: 'all', label: 'All' },
  { id: 'top', label: 'Tops' },
  { id: 'bottom', label: 'Bottoms' },
  { id: 'dress', label: 'Dresses' },
  { id: 'outerwear', label: 'Outerwear' },
  { id: 'shoes', label: 'Shoes' },
  { id: 'accessory', label: 'Accessories' },
];

const GENDER_OPTIONS = [
  { id: 'all', label: 'All' },
  { id: 'Men', label: 'Men' },
  { id: 'Women', label: 'Women' },
];

const SORT_OPTIONS = [
  { id: 'default', label: 'Default order' },
  { id: 'name-asc', label: 'Name (A–Z)' },
  { id: 'price-asc', label: 'Price: low to high' },
  { id: 'price-desc', label: 'Price: high to low' },
];

const PAGE_SIZE = 24;
const MAX_FETCH_PAGES = 10; // Up to 1,000 items for whole-catalog client search/sort

function parseNumericPrice(priceStr) {
  const num = Number(String(priceStr || '').replace(/[^0-9.]/g, ''));
  return Number.isFinite(num) && num > 0 ? num : null;
}

export default function CatalogExplorer() {
  const [allItems, setAllItems] = useState([]);
  const [totalInDb, setTotalInDb] = useState(0);
  const [truncatedCatalog, setTruncatedCatalog] = useState(false);

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  const [category, setCategory] = useState('all');
  const [gender, setGender] = useState('all');
  const [searchQuery, setSearchQuery] = useState('');
  const [sortBy, setSortBy] = useState('default');
  const [page, setPage] = useState(1);

  // Admin menu
  const [adminMenuOpen, setAdminMenuOpen] = useState(false);
  const adminMenuRef = useRef(null);

  // Modals
  const [showImportModal, setShowImportModal] = useState(false);
  const [showClearDialog, setShowClearDialog] = useState(false);
  const [showDemoDialog, setShowDemoDialog] = useState(false);
  const [previewItem, setPreviewItem] = useState(null);

  // Kaggle import state
  const [csvPath, setCsvPath] = useState('C:\\Users\\ASUS\\Downloads\\archive\\styles.csv');
  const [imagesPath, setImagesPath] = useState('C:\\Users\\ASUS\\Downloads\\archive\\images');
  const [maxImportItems, setMaxImportItems] = useState(500);
  const [replaceExisting, setReplaceExisting] = useState(false);
  const [confirmReplaceOpen, setConfirmReplaceOpen] = useState(false);
  const [importLoading, setImportLoading] = useState(false);
  const [importMessage, setImportMessage] = useState(null);
  const [catalogActionLoading, setCatalogActionLoading] = useState(false);

  const { addToast } = useToast();

  // Close admin dropdown on outside click or Escape
  useEffect(() => {
    if (!adminMenuOpen) return;
    const handleOutside = (e) => {
      if (adminMenuRef.current && !adminMenuRef.current.contains(e.target)) {
        setAdminMenuOpen(false);
      }
    };
    const handleEsc = (e) => {
      if (e.key === 'Escape') setAdminMenuOpen(false);
    };
    document.addEventListener('mousedown', handleOutside);
    document.addEventListener('keydown', handleEsc);
    return () => {
      document.removeEventListener('mousedown', handleOutside);
      document.removeEventListener('keydown', handleEsc);
    };
  }, [adminMenuOpen]);

  // Fetch full catalog pool across pages (up to 1,000 items) so search, sort, and category counts reflect real whole-catalog data
  const loadCatalog = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const first = await fetchCatalogItems({
        category: 'all',
        gender: 'all',
        page: 1,
        limit: 100,
      });

      const dbTotal = first.total ?? (first.items?.length || 0);
      let combined = [...(first.items || [])];
      const totalPagesNeeded = Math.min(MAX_FETCH_PAGES, Math.ceil(dbTotal / 100));

      if (totalPagesNeeded > 1) {
        const restPromises = [];
        for (let p = 2; p <= totalPagesNeeded; p += 1) {
          restPromises.push(
            fetchCatalogItems({
              category: 'all',
              gender: 'all',
              page: p,
              limit: 100,
            })
          );
        }
        const restResponses = await Promise.all(restPromises);
        for (const res of restResponses) {
          if (res?.items?.length) {
            combined = combined.concat(res.items);
          }
        }
      }

      setAllItems(combined);
      setTotalInDb(dbTotal);
      setTruncatedCatalog(dbTotal > combined.length);
    } catch (err) {
      setError(
        err.message || 'Could not load the catalog. Check that the backend is running.'
      );
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadCatalog();
  }, [loadCatalog]);

  // Category counts computed from real catalog items (filtered by gender if selected)
  const categoriesWithCounts = useMemo(() => {
    const genderMatched =
      gender === 'all'
        ? allItems
        : allItems.filter((item) => item.gender === gender || item.gender === 'Unisex');

    const counts = {
      all: genderMatched.length,
      top: 0,
      bottom: 0,
      dress: 0,
      outerwear: 0,
      shoes: 0,
      accessory: 0,
    };

    for (const item of genderMatched) {
      const cat = (item.category || '').toLowerCase();
      if (cat in counts) {
        counts[cat] += 1;
      }
    }

    return CATEGORY_DEFS.map((c) => ({
      ...c,
      count: counts[c.id] ?? 0,
    }));
  }, [allItems, gender]);

  // Filter + search + sort across the whole catalog
  const filteredAndSorted = useMemo(() => {
    let list = allItems;

    if (gender !== 'all') {
      list = list.filter((item) => item.gender === gender || item.gender === 'Unisex');
    }

    if (category !== 'all') {
      list = list.filter((item) => (item.category || '').toLowerCase() === category);
    }

    if (searchQuery.trim()) {
      const q = searchQuery.toLowerCase().trim();
      list = list.filter(
        (item) =>
          item.name?.toLowerCase().includes(q) ||
          item.color?.toLowerCase().includes(q) ||
          item.palette_family?.toLowerCase().includes(q) ||
          item.sub_category?.toLowerCase().includes(q) ||
          item.usage?.toLowerCase().includes(q)
      );
    }

    if (sortBy === 'default') return list;

    const sorted = [...list];
    sorted.sort((a, b) => {
      if (sortBy === 'name-asc') {
        return (a.name || '').localeCompare(b.name || '');
      }
      if (sortBy === 'price-asc' || sortBy === 'price-desc') {
        const pa = parseNumericPrice(a.price);
        const pb = parseNumericPrice(b.price);
        if (pa === null && pb === null) return 0;
        if (pa === null) return 1;
        if (pb === null) return -1;
        return sortBy === 'price-asc' ? pa - pb : pb - pa;
      }
      return 0;
    });

    return sorted;
  }, [allItems, gender, category, searchQuery, sortBy]);

  // Reset to page 1 when filters/search/sort change
  useEffect(() => {
    setPage(1);
  }, [category, gender, searchQuery, sortBy]);

  const totalFiltered = filteredAndSorted.length;
  const totalPages = Math.max(1, Math.ceil(totalFiltered / PAGE_SIZE));
  const safePage = Math.min(page, totalPages);
  const startIdx = (safePage - 1) * PAGE_SIZE;
  const pageItems = filteredAndSorted.slice(startIdx, startIdx + PAGE_SIZE);

  const runKaggleImport = async () => {
    setImportLoading(true);
    setImportMessage(null);
    try {
      const res = await importKaggleDataset(
        csvPath.trim(),
        imagesPath.trim() || null,
        maxImportItems,
        replaceExisting
      );
      setImportMessage({ type: 'success', text: res.message });
      addToast(res.message || 'Kaggle dataset imported.', 'success');
      setPage(1);
      await loadCatalog();
    } catch (err) {
      setImportMessage({
        type: 'error',
        text: err.message || 'Failed to import dataset.',
      });
      addToast('Import failed.', 'error');
    } finally {
      setImportLoading(false);
    }
  };

  const handleKaggleImport = async (e) => {
    e.preventDefault();
    if (!csvPath.trim()) return;

    if (replaceExisting && totalInDb > 0) {
      setConfirmReplaceOpen(true);
      return;
    }

    await runKaggleImport();
  };

  const handleClearCatalog = async () => {
    setCatalogActionLoading(true);
    try {
      const res = await clearCatalog();
      addToast(res.message || 'Catalog cleared.', 'info');
      setShowClearDialog(false);
      setPage(1);
      await loadCatalog();
    } catch (err) {
      addToast(err.message || 'Could not clear catalog.', 'error');
    } finally {
      setCatalogActionLoading(false);
    }
  };

  const handleRestoreDemo = async () => {
    setCatalogActionLoading(true);
    try {
      const res = await restoreDemoCatalog();
      addToast(res.message || 'Demo catalog restored.', 'success');
      setShowDemoDialog(false);
      setPage(1);
      await loadCatalog();
    } catch (err) {
      addToast(err.message || 'Could not restore demo catalog.', 'error');
    } finally {
      setCatalogActionLoading(false);
    }
  };

  const { isAdmin } = useAuth();

  return (
    <div className="page-shell">
      <PageHeader
        title="Catalog"
        description={`Browse ${totalInDb.toLocaleString()} indexed garments powering AI Stylist outfits.`}
        action={
          isAdmin ? (
          <div ref={adminMenuRef} className="relative">
            <Button
              variant="secondary"
              onClick={() => setAdminMenuOpen((v) => !v)}
              aria-expanded={adminMenuOpen}
              aria-haspopup="menu"
            >
              <Settings className="w-4 h-4" />
              <span>Admin</span>
              <ChevronDown className="w-4 h-4 text-ink-muted" />
            </Button>

            {adminMenuOpen && (
              <div
                role="menu"
                className="absolute right-0 mt-2 w-56 rounded-[14px] bg-surface border border-border shadow-dialog py-1.5 z-30"
              >
                <button
                  type="button"
                  role="menuitem"
                  onClick={() => {
                    setAdminMenuOpen(false);
                    setImportMessage(null);
                    setShowImportModal(true);
                  }}
                  className="w-full min-h-[44px] px-4 py-2 text-left text-sm text-ink hover:bg-surface-muted flex items-center gap-2.5 transition-colors"
                >
                  <UploadCloud className="w-4 h-4 text-ink-muted shrink-0" />
                  <span>Import Kaggle dataset</span>
                </button>

                <button
                  type="button"
                  role="menuitem"
                  onClick={() => {
                    setAdminMenuOpen(false);
                    setShowDemoDialog(true);
                  }}
                  className="w-full min-h-[44px] px-4 py-2 text-left text-sm text-ink hover:bg-surface-muted flex items-center gap-2.5 transition-colors"
                >
                  <RotateCcw className="w-4 h-4 text-ink-muted shrink-0" />
                  <span>Restore demo catalog</span>
                </button>

                <div className="my-1 border-t border-border" />

                <button
                  type="button"
                  role="menuitem"
                  disabled={totalInDb === 0}
                  onClick={() => {
                    setAdminMenuOpen(false);
                    setShowClearDialog(true);
                  }}
                  className="w-full min-h-[44px] px-4 py-2 text-left text-sm text-danger hover:bg-danger-soft disabled:opacity-50 disabled:cursor-not-allowed flex items-center gap-2.5 transition-colors"
                >
                  <Trash2 className="w-4 h-4 shrink-0" />
                  <span>Clear all ({totalInDb.toLocaleString()})</span>
                </button>
              </div>
            )}
          </div>
          ) : null
        }
      />

      <FilterBar
        categories={categoriesWithCounts}
        selectedCategory={category}
        onSelectCategory={setCategory}
        searchValue={searchQuery}
        onSearchChange={setSearchQuery}
        searchPlaceholder="Search catalog..."
        sortOptions={SORT_OPTIONS}
        sortValue={sortBy}
        onSortChange={setSortBy}
        extraControls={
          <SegmentedControl
            ariaLabel="Filter by gender"
            options={GENDER_OPTIONS}
            value={gender}
            onChange={setGender}
          />
        }
      />

      {/* Result Count Bar */}
      {!loading && !error && (
        <div className="flex flex-wrap items-center justify-between gap-2 text-xs text-ink-muted">
          <p className="tabular-nums">
            {totalFiltered === 0
              ? '0 matching items'
              : `Showing ${startIdx + 1}–${Math.min(
                  startIdx + PAGE_SIZE,
                  totalFiltered
                )} of ${totalFiltered.toLocaleString()} ${
                  totalFiltered === 1 ? 'item' : 'items'
                }`}
            {truncatedCatalog &&
              ` (loaded first ${allItems.length.toLocaleString()} of ${totalInDb.toLocaleString()} items)`}
          </p>
        </div>
      )}

      {/* Loading */}
      {loading && (
        <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-4 lg:grid-cols-5 gap-4">
          {[1, 2, 3, 4, 5, 6, 7, 8, 9, 10].map((n) => (
            <GarmentCardSkeleton key={n} />
          ))}
        </div>
      )}

      {/* Error */}
      {!loading && error && (
        <div className="alert-error justify-between items-center" role="alert">
          <div className="flex items-start gap-3">
            <AlertCircle className="w-5 h-5 shrink-0 mt-0.5" />
            <div className="space-y-1">
              <p className="font-medium">Unable to load catalog</p>
              <p className="text-xs">{error}</p>
            </div>
          </div>
          <Button variant="secondary" size="sm" onClick={loadCatalog}>
            <RefreshCw className="w-4 h-4" />
            <span>Retry</span>
          </Button>
        </div>
      )}

      {/* Empty / No results */}
      {!loading && !error && totalInDb === 0 && (
        <EmptyState
          icon={BookOpen}
          title="Catalog is empty"
          description="Restore the built-in demo catalog or import a Kaggle Fashion Product Images dataset from the Admin menu."
          action={
            <Button variant="primary" onClick={() => setShowDemoDialog(true)}>
              <RotateCcw className="w-4 h-4" />
              <span>Restore demo catalog</span>
            </Button>
          }
        />
      )}

      {!loading && !error && totalInDb > 0 && pageItems.length === 0 && (
        <EmptyState
          icon={BookOpen}
          title="No matching items"
          description="No catalog items match your active filters or search query."
          action={
            <Button
              variant="secondary"
              onClick={() => {
                setCategory('all');
                setGender('all');
                setSearchQuery('');
              }}
            >
              Reset filters
            </Button>
          }
        />
      )}

      {/* Catalog Grid */}
      {!loading && !error && pageItems.length > 0 && (
        <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-4 lg:grid-cols-5 gap-4">
          {pageItems.map((item) => (
            <GarmentCard
              key={item.id}
              imageUrl={resolveImageUrl(item.image_url)}
              title={formatGarmentTitle(item)}
              color={item.color}
              price={item.price}
              meta={`${item.gender} · ${item.usage}`}
              tags={
                item.palette_family
                  ? [formatSentenceCase(item.palette_family)]
                  : []
              }
              onClick={() => setPreviewItem(item)}
            />
          ))}
        </div>
      )}

      {/* Pagination */}
      {!loading && !error && totalPages > 1 && (
        <div className="flex flex-col sm:flex-row items-center justify-between gap-4 pt-4 border-t border-border text-sm text-ink-muted">
          <span className="tabular-nums">
            Page {safePage} of {totalPages}
          </span>
          <div className="flex items-center gap-2">
            <Button
              variant="secondary"
              size="sm"
              disabled={safePage <= 1}
              onClick={() => setPage((p) => Math.max(1, p - 1))}
            >
              <ChevronLeft className="w-4 h-4" />
              <span>Previous</span>
            </Button>
            <Button
              variant="secondary"
              size="sm"
              disabled={safePage >= totalPages}
              onClick={() => setPage((p) => Math.min(totalPages, p + 1))}
            >
              <span>Next</span>
              <ChevronRight className="w-4 h-4" />
            </Button>
          </div>
        </div>
      )}

      {/* Item Detail Dialog */}
      <Dialog
        open={Boolean(previewItem)}
        onClose={() => setPreviewItem(null)}
        title={previewItem ? formatGarmentTitle(previewItem) : ''}
        description={
          previewItem ? `${previewItem.gender} · ${previewItem.usage}` : ''
        }
        footer={
          <Button variant="primary" onClick={() => setPreviewItem(null)}>
            Close
          </Button>
        }
      >
        {previewItem && (
          <div className="space-y-4">
            <div className="aspect-[3/4] max-h-80 mx-auto rounded-[8px] overflow-hidden bg-surface-muted border border-border">
              <img
                src={resolveImageUrl(previewItem.image_url)}
                alt={formatGarmentTitle(previewItem)}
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
                <span className="text-xs text-ink-muted block">Price</span>
                <span className="font-medium text-ink tabular-nums">
                  {previewItem.price}
                </span>
              </div>
              <div className="p-3 rounded-[8px] bg-canvas border border-border">
                <span className="text-xs text-ink-muted block">Colour</span>
                <span className="inline-flex items-center gap-1.5 font-medium text-ink capitalize">
                  <span
                    className="w-3 h-3 rounded-full border border-border-strong"
                    style={{ backgroundColor: resolveColorHex(previewItem.color) }}
                    aria-hidden="true"
                  />
                  {previewItem.color}
                </span>
              </div>
              <div className="p-3 rounded-[8px] bg-canvas border border-border">
                <span className="text-xs text-ink-muted block">Category</span>
                <span className="font-medium text-ink capitalize">
                  {previewItem.sub_category || previewItem.category}
                </span>
              </div>
              <div className="p-3 rounded-[8px] bg-canvas border border-border">
                <span className="text-xs text-ink-muted block">Season palette</span>
                <span className="font-medium text-ink">
                  {formatSentenceCase(previewItem.palette_family || 'Universal')}
                </span>
              </div>
            </div>
          </div>
        )}
      </Dialog>

      {/* Clear All Confirmation Dialog */}
      <Dialog
        open={showClearDialog}
        onClose={() => !catalogActionLoading && setShowClearDialog(false)}
        title="Clear entire catalog?"
        description={`This will permanently remove all ${totalInDb.toLocaleString()} catalog items.`}
        maxWidth="max-w-md"
        footer={
          <>
            <Button
              variant="secondary"
              onClick={() => setShowClearDialog(false)}
              disabled={catalogActionLoading}
            >
              Cancel
            </Button>
            <Button
              variant="danger"
              onClick={handleClearCatalog}
              loading={catalogActionLoading}
            >
              Clear {totalInDb.toLocaleString()} items
            </Button>
          </>
        }
      >
        <p className="text-sm text-ink-muted leading-relaxed">
          AI Stylist will have no catalog garments to recommend until you restore the demo catalog or import a Kaggle dataset.
        </p>
      </Dialog>

      {/* Restore Demo Confirmation Dialog */}
      <Dialog
        open={showDemoDialog}
        onClose={() => !catalogActionLoading && setShowDemoDialog(false)}
        title="Restore demo catalog?"
        description="Replace the current catalog with the built-in curated demo items."
        maxWidth="max-w-md"
        footer={
          <>
            <Button
              variant="secondary"
              onClick={() => setShowDemoDialog(false)}
              disabled={catalogActionLoading}
            >
              Cancel
            </Button>
            <Button
              variant="primary"
              onClick={handleRestoreDemo}
              loading={catalogActionLoading}
            >
              Restore demo catalog
            </Button>
          </>
        }
      >
        <p className="text-sm text-ink-muted leading-relaxed">
          {totalInDb > 0
            ? `This removes the current ${totalInDb.toLocaleString()} items and restores the built-in demo set.`
            : 'This loads the built-in curated demo items into your catalog.'}
        </p>
      </Dialog>

      {/* Import Kaggle Dialog */}
      <Dialog
        open={showImportModal}
        onClose={() => !importLoading && setShowImportModal(false)}
        title="Import Kaggle Fashion dataset"
        description="Load items from a local Fashion Product Images dataset (styles.csv + images folder)."
      >
        <form onSubmit={handleKaggleImport} className="space-y-4">
          <label className="flex items-start gap-3 p-3.5 rounded-[8px] border border-border bg-canvas cursor-pointer">
            <input
              type="checkbox"
              checked={replaceExisting}
              onChange={(e) => setReplaceExisting(e.target.checked)}
              className="mt-1 rounded border-border text-primary focus:ring-primary"
            />
            <span className="text-xs text-ink-muted leading-relaxed">
              <span className="font-medium text-ink block mb-0.5">
                Replace existing catalog before import
              </span>
              Removes all {totalInDb.toLocaleString()} current items, then loads up to{' '}
              {maxImportItems} rows from your CSV.
            </span>
          </label>

          <div className="space-y-1.5">
            <label htmlFor="kaggle-csv" className="block text-sm font-medium text-ink">
              Path to styles.csv
            </label>
            <input
              id="kaggle-csv"
              type="text"
              value={csvPath}
              onChange={(e) => setCsvPath(e.target.value)}
              className="input-field font-mono text-xs"
              required
            />
          </div>

          <div className="space-y-1.5">
            <label htmlFor="kaggle-images" className="block text-sm font-medium text-ink">
              Images directory (optional)
            </label>
            <input
              id="kaggle-images"
              type="text"
              value={imagesPath}
              onChange={(e) => setImagesPath(e.target.value)}
              className="input-field font-mono text-xs"
            />
          </div>

          <div className="space-y-1.5">
            <label htmlFor="kaggle-max" className="block text-sm font-medium text-ink">
              Maximum items to import
            </label>
            <input
              id="kaggle-max"
              type="number"
              min="50"
              max="10000"
              value={maxImportItems}
              onChange={(e) => setMaxImportItems(Number(e.target.value))}
              className="input-field"
            />
          </div>

          {importMessage && (
            <div
              role="status"
              className={`p-3 rounded-[8px] border text-xs flex items-center gap-2 ${
                importMessage.type === 'success'
                  ? 'bg-primary-soft border-accent-border text-primary'
                  : 'bg-danger-soft border-danger-border text-danger'
              }`}
            >
              {importMessage.type === 'success' ? (
                <CheckCircle2 className="w-4 h-4 shrink-0" />
              ) : (
                <AlertCircle className="w-4 h-4 shrink-0" />
              )}
              <span>{importMessage.text}</span>
            </div>
          )}

          <div className="pt-2 flex flex-wrap items-center justify-end gap-2">
            <Button
              type="button"
              variant="secondary"
              onClick={() => setShowImportModal(false)}
              disabled={importLoading}
            >
              Cancel
            </Button>
            <Button type="submit" variant="primary" loading={importLoading}>
              {importLoading ? 'Importing...' : 'Start import'}
            </Button>
          </div>
        </form>
      </Dialog>
      {/* Confirm Replace Existing Catalog Dialog */}
      <Dialog
        open={confirmReplaceOpen}
        onClose={() => !importLoading && setConfirmReplaceOpen(false)}
        title="Replace existing catalog?"
        description={`This will remove all ${totalInDb.toLocaleString()} current items once the new CSV is validated and imported.`}
        maxWidth="max-w-md"
        footer={
          <>
            <Button
              variant="secondary"
              onClick={() => setConfirmReplaceOpen(false)}
              disabled={importLoading}
            >
              Cancel
            </Button>
            <Button
              variant="danger"
              loading={importLoading}
              onClick={async () => {
                setConfirmReplaceOpen(false);
                await runKaggleImport();
              }}
            >
              Replace and import
            </Button>
          </>
        }
      >
        <p className="text-sm text-ink-muted leading-relaxed">
          If the CSV path is invalid or contains no usable items, your existing catalog will remain untouched.
        </p>
      </Dialog>
    </div>
  );
}
