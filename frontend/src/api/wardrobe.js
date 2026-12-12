import { API_BASE_URL } from '../constants';
import { authFetch } from './client';

export const uploadItem = async (imageFile) => {
  const formData = new FormData();
  formData.append('file', imageFile);

  const response = await authFetch(`${API_BASE_URL}/wardrobe/upload`, {
    method: 'POST',
    body: formData,
  });

  if (!response.ok) {
    const errorData = await response.json().catch(() => ({}));
    throw new Error(errorData.detail || 'Upload failed');
  }

  return response.json();
};

export const getWardrobe = async (categoryFilter = '', limit = 50, offset = 0) => {
  let url = `${API_BASE_URL}/wardrobe?limit=${limit}&offset=${offset}`;
  if (categoryFilter) {
    url += `&category=${encodeURIComponent(categoryFilter)}`;
  }

  const response = await authFetch(url);
  if (!response.ok) {
    const errorData = await response.json().catch(() => ({}));
    throw new Error(errorData.detail || 'Failed to fetch wardrobe');
  }

  return response.json();
};

export const deleteItem = async (itemId) => {
  const response = await authFetch(`${API_BASE_URL}/wardrobe/${itemId}`, {
    method: 'DELETE',
  });

  if (!response.ok) {
    const errorData = await response.json().catch(() => ({}));
    throw new Error(errorData.detail || 'Failed to delete item');
  }
};

export const updateItemTags = async (itemId, updateData) => {
  const response = await authFetch(`${API_BASE_URL}/wardrobe/${itemId}`, {
    method: 'PATCH',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify(updateData),
  });

  if (!response.ok) {
    const errorData = await response.json().catch(() => ({}));
    throw new Error(errorData.detail || 'Failed to update tags');
  }

  return response.json();
};
