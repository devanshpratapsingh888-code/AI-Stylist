import { API_BASE_URL } from '../constants';

export const getRecommendations = async (userId, baseItemId, occasionTag = '') => {
  const response = await fetch(`${API_BASE_URL}/recommend`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({
      user_id: userId,
      base_item_id: baseItemId,
      occasion_tag: occasionTag || null
    }),
  });

  if (!response.ok) {
    const errorData = await response.json();
    throw new Error(errorData.detail || 'Failed to get recommendations');
  }

  return response.json();
};

export const submitFeedback = async (userId, suggestionId, liked) => {
  const response = await fetch(`${API_BASE_URL}/feedback`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({
      user_id: userId,
      suggestion_id: suggestionId,
      liked: liked
    }),
  });

  if (!response.ok) {
    throw new Error('Failed to submit feedback');
  }

  return response.json();
};
