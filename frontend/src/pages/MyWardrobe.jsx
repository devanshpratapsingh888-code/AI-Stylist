import React, { useEffect, useState, useMemo, useCallback } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import {
  Shirt,
  Plus,
  Sparkles,
  Trash2,
  Edit3,
  AlertCircle,
  RefreshCw,
  X,
} from 'lucide-react';
import PageHeader from '../components/PageHeader';
import {
  Button,
  Dialog,
  EmptyState,
  FilterBar,
  GarmentCard,
  GarmentCardSkeleton,
} from '../components/ui';
import { getWardrobe, deleteItem, updateItemTags } from '../api/wardrobe';
import { resolveImageUrl } from '../api/stylist';
import { TEST_USER_ID } from '../constants';
import { useToast } from '../context/ToastContext';
import {
  formatGarmentTitle,
  formatSentenceCase,
  normalizeGarmentCategory,
  resolveColorHex,
} from '../utils/garment';

const CATEGORY_DEFS = [
  { id: '', label: 'All' },
  { id: 'top', label: 'Tops' },
  { id: 'bottom', label: 'Bottoms' },
  { id: 'dress', label: 'Dresses' },
  { id: 'outerwear', label: 'Outerwear' },
  { id: 'shoes', label: 'Shoes' },
  { id: 'accessory', label: 'Accessories' },
];

const SORT_OPTIONS = [
  { id: 'newest', label: 'Newest first' },
  { id: 'oldest', label: 'Oldest first' },
  { id: 'name-asc', label: 'Name (A–Z)' },
  { id: 'color-asc', label: 'Color (A–Z)' },
];

export default function MyWardrobe() {
  const [items, setItems] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [categoryFilter, setCategoryFilter] = useState('');
  const [searchQuery, setSearchQuery] = useState('');
  const [sortBy, setSortBy] = useState('newest');

  // Edit dialog state
  const [editingItem, setEditingItem] = useState(null);
  const [editCategory, setEditCategory] = useState('top');
  const [editColor, setEditColor] = useState('');
  const [editTags, setEditTags] = useState([]);
  const [newTagInput, setNewTagInput] = useState('');
  const [savingEdit, setSavingEdit] = useState(false);

  // Delete dialog state
  const [itemToDelete, setItemToDelete] = useState(null);
  const [deleting, setDeleting] = useState(false);

  const { addToast } = useToast();
  const navigate = useNavigate();

  const fetchItems = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      // Fetch full wardrobe so category filter counts always reflect the whole closet
      // and non-canonical categories like "Tshirt" are counted under Tops.
      const data = await getWardrobe(TEST_USER_ID, '', 100, 0);
      setItems(Array.isArray(data) ? data : []);
    } catch (err) {
      setError(err.message || 'Could not load your wardrobe.');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchItems();
  }, [fetchItems]);

  // Compute accurate counts per canonical category
  const categoriesWithCounts = useMemo(() => {
    const counts = {
      '': items.length,
      top: 0,
      bottom: 0,
      dress: 0,
      outerwear: 0,
      shoes: 0,
      accessory: 0,
    };

    for (const item of items) {
      const normalized = normalizeGarmentCategory(item.category);
      if (normalized in counts) {
        counts[normalized] += 1;
      }
    }

    return CATEGORY_DEFS.map((cat) => ({
      ...cat,
      count: counts[cat.id] ?? 0,
    }));
  }, [items]);

  // Filter + search + sort
  const displayedItems = useMemo(() => {
    let list = items;

    if (categoryFilter) {
      list = list.filter(
        (item) => normalizeGarmentCategory(item.category) === categoryFilter
      );
    }

    if (searchQuery.trim()) {
      const q = searchQuery.toLowerCase().trim();
      list = list.filter((item) => {
        const titleMatch = formatGarmentTitle(item).toLowerCase().includes(q);
        const catMatch = (item.category || '').toLowerCase().includes(q);
        const colorMatch = (item.color || '').toLowerCase().includes(q);
        const tagMatch = (item.style_tags || []).some((t) =>
          t.toLowerCase().includes(q)
        );
        return titleMatch || catMatch || colorMatch || tagMatch;
      });
    }

    const sorted = [...list];
    sorted.sort((a, b) => {
      if (sortBy === 'newest') {
        return new Date(b.created_at || 0) - new Date(a.created_at || 0);
      }
      if (sortBy === 'oldest') {
        return new Date(a.created_at || 0) - new Date(b.created_at || 0);
      }
      if (sortBy === 'name-asc') {
        return formatGarmentTitle(a).localeCompare(formatGarmentTitle(b));
      }
      if (sortBy === 'color-asc') {
        return (a.color || '').localeCompare(b.color || '');
      }
      return 0;
    });

    return sorted;
  }, [items, categoryFilter, searchQuery, sortBy]);

  const openEditDialog = (item) => {
    setEditingItem(item);
    setEditCategory(normalizeGarmentCategory(item.category));
    setEditColor(item.color || '');
    setEditTags([...(item.style_tags || [])]);
    setNewTagInput('');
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

  const handleSaveEdit = async () => {
    if (!editingItem) return;
    setSavingEdit(true);
    try {
      const updated = await updateItemTags(editingItem.id, {
        category: editCategory,
        color: editColor.trim() || editingItem.color,
        style_tags: editTags,
      });
      setItems((prev) =>
        prev.map((item) => (item.id === updated.id ? updated : item))
      );
      setEditingItem(null);
      addToast('Garment details updated.', 'success');
    } catch (err) {
      addToast(err.message || 'Could not update garment.', 'error');
    } finally {
      setSavingEdit(false);
    }
  };

  const confirmDelete = async () => {
    if (!itemToDelete) return;
    setDeleting(true);
    try {
      await deleteItem(itemToDelete.id);
      setItems((prev) => prev.filter((i) => i.id !== itemToDelete.id));
      addToast('Garment removed from wardrobe.', 'info');
      setItemToDelete(null);
    } catch (err) {
      addToast(
        err.message || 'Could not delete garment. It may be linked to past recommendations.',
        'error'
      );
    } finally {
      setDeleting(false);
    }
  };

  return (
    <div className="page-shell">
      <PageHeader
        title="Wardrobe"
        description="Browse your saved garments, update tags, and launch outfit pairings."
        action={
          <Link to="/upload" className="btn-primary">
            <Plus className="w-4 h-4" />
            <span>Add item</span>
          </Link>
        }
      />

      <FilterBar
        categories={categoriesWithCounts}
        selectedCategory={categoryFilter}
        onSelectCategory={setCategoryFilter}
        searchValue={searchQuery}
        onSearchChange={setSearchQuery}
        searchPlaceholder="Search color, item, or tag..."
        sortOptions={SORT_OPTIONS}
        sortValue={sortBy}
        onSortChange={setSortBy}
      />

      {/* Loading State */}
      {loading && (
        <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-4 gap-4 sm:gap-6">
          {[1, 2, 3, 4].map((n) => (
            <GarmentCardSkeleton key={n} />
          ))}
        </div>
      )}

      {/* Error State */}
      {!loading && error && (
        <div className="alert-error justify-between items-center" role="alert">
          <div className="flex items-start gap-3">
            <AlertCircle className="w-5 h-5 shrink-0 mt-0.5" />
            <div className="space-y-1">
              <p className="font-medium">Could not load your wardrobe</p>
              <p className="text-xs">
                {error} Check that the backend server is running and try again.
              </p>
            </div>
          </div>
          <Button variant="secondary" size="sm" onClick={fetchItems}>
            <RefreshCw className="w-4 h-4" />
            <span>Retry</span>
          </Button>
        </div>
      )}

      {/* Empty Wardrobe State */}
      {!loading && !error && items.length === 0 && (
        <EmptyState
          icon={Shirt}
          title="Your wardrobe is empty"
          description="Add photos of your clothes to organize your closet by category and build outfit pairings."
          action={
            <Link to="/upload" className="btn-primary">
              <Plus className="w-4 h-4" />
              <span>Add your first item</span>
            </Link>
          }
        />
      )}

      {/* Filtered No-Results State */}
      {!loading && !error && items.length > 0 && displayedItems.length === 0 && (
        <EmptyState
          icon={Shirt}
          title="No matching garments"
          description="No items match your active category filter or search query."
          action={
            <Button
              variant="secondary"
              onClick={() => {
                setCategoryFilter('');
                setSearchQuery('');
              }}
            >
              Clear filters
            </Button>
          }
        />
      )}

      {/* Wardrobe Grid */}
      {!loading && !error && displayedItems.length > 0 && (
        <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-4 gap-4 sm:gap-6">
          {displayedItems.map((item) => (
            <GarmentCard
              key={item.id}
              imageUrl={resolveImageUrl(item.image_url)}
              title={formatGarmentTitle(item)}
              color={item.color}
              tags={(item.style_tags || []).map((t) => formatSentenceCase(t))}
              menuItems={[
                {
                  label: 'Edit details',
                  icon: Edit3,
                  onClick: () => openEditDialog(item),
                },
                {
                  label: 'Delete',
                  icon: Trash2,
                  destructive: true,
                  onClick: () => setItemToDelete(item),
                },
              ]}
              action={
                <Button
                  variant="secondary"
                  size="sm"
                  fullWidth
                  onClick={() => navigate(`/recommend?baseId=${item.id}`)}
                >
                  <Sparkles className="w-3.5 h-3.5 text-primary" />
                  <span>Find pairings</span>
                </Button>
              }
            />
          ))}
        </div>
      )}

      {/* Edit Garment Dialog */}
      <Dialog
        open={Boolean(editingItem)}
        onClose={() => setEditingItem(null)}
        title="Edit garment details"
        description="Update the category, color, or style tags for this piece."
        footer={
          <>
            <Button
              variant="secondary"
              onClick={() => setEditingItem(null)}
              disabled={savingEdit}
            >
              Cancel
            </Button>
            <Button
              variant="primary"
              onClick={handleSaveEdit}
              loading={savingEdit}
            >
              Save changes
            </Button>
          </>
        }
      >
        {editingItem && (
          <div className="space-y-4">
            <div className="space-y-1.5">
              <label
                htmlFor="edit-category"
                className="block text-sm font-medium text-ink"
              >
                Category
              </label>
              <select
                id="edit-category"
                value={editCategory}
                onChange={(e) => setEditCategory(e.target.value)}
                className="input-field"
              >
                {CATEGORY_DEFS.filter((c) => c.id !== '').map((c) => (
                  <option key={c.id} value={c.id}>
                    {c.label}
                  </option>
                ))}
              </select>
            </div>

            <div className="space-y-1.5">
              <label
                htmlFor="edit-color"
                className="block text-sm font-medium text-ink"
              >
                Color
              </label>
              <div className="flex items-center gap-2">
                <span
                  className="w-6 h-6 rounded-full border border-border-strong shrink-0"
                  style={{ backgroundColor: resolveColorHex(editColor) }}
                  aria-hidden="true"
                />
                <input
                  id="edit-color"
                  type="text"
                  value={editColor}
                  onChange={(e) => setEditColor(e.target.value)}
                  className="input-field"
                  placeholder="e.g. Blue"
                />
              </div>
            </div>

            <div className="space-y-2">
              <label
                htmlFor="edit-tag-input"
                className="block text-sm font-medium text-ink"
              >
                Style tags
              </label>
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
              <input
                id="edit-tag-input"
                type="text"
                value={newTagInput}
                onChange={(e) => setNewTagInput(e.target.value)}
                onKeyDown={handleAddTag}
                placeholder="Type a tag and press Enter..."
                className="input-field"
              />
            </div>
          </div>
        )}
      </Dialog>

      {/* Delete Confirmation Dialog */}
      <Dialog
        open={Boolean(itemToDelete)}
        onClose={() => !deleting && setItemToDelete(null)}
        title="Delete garment?"
        description={
          itemToDelete
            ? `Remove "${formatGarmentTitle(itemToDelete)}" from your wardrobe? This cannot be undone.`
            : ''
        }
        maxWidth="max-w-md"
        footer={
          <>
            <Button
              variant="secondary"
              onClick={() => setItemToDelete(null)}
              disabled={deleting}
            >
              Cancel
            </Button>
            <Button
              variant="danger"
              onClick={confirmDelete}
              loading={deleting}
            >
              Delete garment
            </Button>
          </>
        }
      >
        <p className="text-sm text-ink-muted">
          The garment photo and tags will be permanently deleted from your closet.
        </p>
      </Dialog>
    </div>
  );
}
