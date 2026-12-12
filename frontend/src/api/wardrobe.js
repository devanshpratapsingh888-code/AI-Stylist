import { API_BASE_URL } from '../constants';

export const uploadItem = async (userId, imageFile) => {
  const formData = new FormData();
  formData.append('user_id', userId);
  formData.append('file', imageFile);

  const response = await fetch(`${API_BASE_URL}/wardrobe/upload`, {
    method: 'POST',
    body: formData,
  });

  if (!response.ok) {
    const errorData = await response.json();
    throw new Error(errorData.detail || 'Upload failed');
  }

  return response.json();
};

export const getWardrobe = async (userId, categoryFilter = '', limit = 50, offset = 0) => {
  let url = `${API_BASE_URL}/wardrobe/${userId}?limit=${limit}&offset=${offset}`;
  if (categoryFilter) {
    url += `&category=${encodeURIComponent(categoryFilter)}`;
  }

  const response = await fetch(url);
  if (!response.ok) {
    throw new Error('Failed to fetch wardrobe');
  }

  return response.json();
};

export const deleteItem = async (itemId) => {
  const response = await fetch(`${API_BASE_URL}/wardrobe/${itemId}`, {
    method: 'DELETE',
  });

  if (!response.ok) {
    throw new Error('Failed to delete item');
  }
};

export const updateItemTags = async (itemId, updateData) => {
  const response = await fetch(`${API_BASE_URL}/wardrobe/${itemId}`, {
    method: 'PATCH',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify(updateData),
  });

  if (!response.ok) {
    throw new Error('Failed to update tags');
  }

  return response.json();
};
