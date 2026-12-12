import { API_BASE_URL } from '../constants';
import { authFetch } from './client';

export function resolveImageUrl(url) {
  if (!url) return 'https://images.unsplash.com/photo-1523381210434-271e8be1f52b?auto=format&fit=crop&w=600&q=80';
  if (url.startsWith('http://') || url.startsWith('https://')) {
    return url;
  }
  const clean = url.startsWith('/') ? url : `/${url}`;
  return `${API_BASE_URL}${clean}`;
}

export async function getStylistRecommendations(imageFile, gender = 'All', occasion = 'Casual') {
  const formData = new FormData();
  formData.append('file', imageFile);
  if (gender && gender !== 'All') {
    formData.append('gender', gender);
  }
  if (occasion && occasion !== 'All') {
    formData.append('occasion', occasion);
  }

  const response = await fetch(`${API_BASE_URL}/stylist/recommend`, {
    method: 'POST',
    body: formData,
  });

  if (!response.ok) {
    const errorData = await response.json().catch(() => ({}));
    throw new Error(errorData.detail || `Server responded with ${response.status}`);
  }

  return response.json();
}

export async function reRecommendOutfit(personAnalysis, occasion = 'Casual', gender = 'All', excludeSignatures = []) {
  const response = await fetch(`${API_BASE_URL}/stylist/re-recommend`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      person_analysis: personAnalysis,
      occasion,
      gender: gender && gender !== 'All' ? gender : null,
      exclude_signatures: excludeSignatures,
    }),
  });

  if (!response.ok) {
    const errorData = await response.json().catch(() => ({}));
    throw new Error(errorData.detail || `Server responded with ${response.status}`);
  }

  return response.json();
}

export async function replaceOutfitItem(personAnalysis, occasion = 'Casual', gender = 'All', slot, excludeItemIds = []) {
  const response = await fetch(`${API_BASE_URL}/stylist/replace-item`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      person_analysis: personAnalysis,
      occasion,
      gender: gender && gender !== 'All' ? gender : null,
      slot,
      exclude_item_ids: excludeItemIds,
    }),
  });

  if (!response.ok) {
    const errorData = await response.json().catch(() => ({}));
    throw new Error(errorData.detail || `Server responded with ${response.status}`);
  }

  return response.json();
}

export async function getDemoRecommendations(seasonType = 'Warm Autumn', gender = 'Men', occasion = 'Casual') {
  const formData = new FormData();
  formData.append('season_type', seasonType);
  formData.append('gender', gender);
  formData.append('occasion', occasion);

  const response = await fetch(`${API_BASE_URL}/stylist/demo-recommend`, {
    method: 'POST',
    body: formData,
  });

  if (!response.ok) {
    const errorData = await response.json().catch(() => ({}));
    throw new Error(errorData.detail || `Server responded with ${response.status}`);
  }

  return response.json();
}

export async function fetchCatalogItems({ category = 'all', gender = 'all', usage = 'all', color = 'all', page = 1, limit = 24 } = {}) {
  const params = new URLSearchParams({
    category,
    gender,
    usage,
    color,
    page: String(page),
    limit: String(limit),
  });

  const response = await fetch(`${API_BASE_URL}/catalog/items?${params.toString()}`);
  if (!response.ok) {
    const errorData = await response.json().catch(() => ({}));
    throw new Error(errorData.detail || `Failed to fetch catalog (${response.status})`);
  }

  return response.json();
}

export async function importKaggleDataset(
  stylesCsvPath,
  imagesDir = null,
  maxItems = 500,
  replaceExisting = false,
) {
  const response = await authFetch(`${API_BASE_URL}/catalog/import-kaggle`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      styles_csv_path: stylesCsvPath,
      images_dir: imagesDir,
      max_items: maxItems,
      replace_existing: replaceExisting,
    }),
  });

  if (!response.ok) {
    const errorData = await response.json().catch(() => ({}));
    throw new Error(errorData.detail || 'Import failed');
  }

  return response.json();
}

export async function clearCatalog() {
  const response = await authFetch(`${API_BASE_URL}/catalog/clear`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ confirm: true }),
  });

  if (!response.ok) {
    const errorData = await response.json().catch(() => ({}));
    throw new Error(errorData.detail || 'Failed to clear catalog');
  }

  return response.json();
}

export async function restoreDemoCatalog() {
  const response = await authFetch(`${API_BASE_URL}/catalog/seed?force=true`, {
    method: 'POST',
  });

  if (!response.ok) {
    const errorData = await response.json().catch(() => ({}));
    throw new Error(errorData.detail || 'Failed to restore demo catalog');
  }

  return response.json();
}
