import { API_BASE_URL } from '../constants';
import { authFetch } from './client';

export const getRecommendations = async (baseItemId, occasionTag = '') => {
  const response = await authFetch(`${API_BASE_URL}/recommend`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({
      base_item_id: baseItemId,
      occasion_tag: occasionTag || null,
    }),
  });

  if (!response.ok) {
    const errorData = await response.json().catch(() => ({}));
    throw new Error(errorData.detail || 'Failed to get recommendations');
  }

  return response.json();
};

export const submitFeedback = async (suggestionId, liked) => {
  const response = await authFetch(`${API_BASE_URL}/feedback`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({
      suggestion_id: suggestionId,
      liked: liked,
    }),
  });

  if (!response.ok) {
    const errorData = await response.json().catch(() => ({}));
    throw new Error(errorData.detail || 'Failed to submit feedback');
  }

  return response.json();
};
