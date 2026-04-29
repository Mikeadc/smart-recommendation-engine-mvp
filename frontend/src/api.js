const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || "http://localhost:8000";

async function request(path, options = {}) {
  const response = await fetch(`${API_BASE_URL}${path}`, {
    headers: {
      "Content-Type": "application/json",
      ...(options.headers || {}),
    },
    ...options,
  });

  if (!response.ok) {
    const detail = await response.text();
    throw new Error(detail || `Request failed: ${response.status}`);
  }

  return response.json();
}

export const api = {
  getItems: () => request("/items"),
  getUsers: () => request("/users"),
  getUserRecommendations: (userId, limit = 6) =>
    request(`/recommend/users/${encodeURIComponent(userId)}?limit=${limit}`),
  getItemRecommendations: (itemId, limit = 6) =>
    request(`/recommend/items/${encodeURIComponent(itemId)}?limit=${limit}`),
  createEvent: (payload) =>
    request("/events", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
};
