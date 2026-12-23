/**
 * Centralized API client for communicating with the Flask backend.
 * Zero API secrets are ever stored in frontend code.
 */

import { firebaseAuth, isFirebaseEnabled } from '../firebase';

const BASE_URL = (import.meta.env.VITE_API_BASE_URL || '').replace(/\/$/, '');
const TOKEN_KEY = 'ecotrack_auth_token';

export function getToken() {
  return localStorage.getItem(TOKEN_KEY);
}

export function setToken(token) {
  if (token) {
    localStorage.setItem(TOKEN_KEY, token);
  } else {
    localStorage.removeItem(TOKEN_KEY);
  }
}

async function resolveAuthToken() {
  // Prefer a fresh Firebase ID token when Firebase Authentication is enabled
  if (isFirebaseEnabled && firebaseAuth?.currentUser) {
    try {
      return await firebaseAuth.currentUser.getIdToken();
    } catch {
      return getToken();
    }
  }
  return getToken();
}

async function request(path, options = {}) {
  const { auth = true, headers: optionHeaders, ...fetchOptions } = options;
  const token = auth ? await resolveAuthToken() : null;
  const headers = {
    'Content-Type': 'application/json',
    ...(optionHeaders || {}),
  };

  if (token) {
    headers.Authorization = `Bearer ${token}`;
  }

  let response;
  try {
    response = await fetch(`${BASE_URL}${path}`, {
      ...fetchOptions,
      headers,
    });
  } catch {
    throw new Error(
      'Unable to reach the EcoTrack server. Please check that the backend API is online and try again.'
    );
  }

  const contentType = response.headers.get('content-type') || '';
  const data = contentType.includes('application/json') ? await response.json() : null;

  if (!response.ok) {
    const err = new Error(data?.error || `Request failed (HTTP ${response.status}).`);
    err.status = response.status;
    throw err;
  }

  return data;
}

export const api = {
  // System health (public)
  health: () => request('/api/health', { auth: false }),

  // Auth & Profile
  getAuthConfig: () => request('/api/auth/config', { auth: false }),
  register: (payload) =>
    request('/api/auth/register', { method: 'POST', body: JSON.stringify(payload), auth: false }),
  login: (payload) =>
    request('/api/auth/login', { method: 'POST', body: JSON.stringify(payload), auth: false }),
  syncProfile: (payload) =>
    request('/api/auth/sync', { method: 'POST', body: JSON.stringify(payload) }),
  getMe: () => request('/api/auth/me'),
  updateMe: (payload) =>
    request('/api/auth/me', { method: 'PUT', body: JSON.stringify(payload) }),

  // Emission factors & tracking
  getFactors: () => request('/api/emissions/factors', { auth: false }),
  calculatePreview: (payload) =>
    request('/api/emissions/calculate', { method: 'POST', body: JSON.stringify(payload) }),
  listEmissions: (params = {}) => {
    const qs = new URLSearchParams(
      Object.entries(params).filter(([, v]) => v !== undefined && v !== null && v !== '')
    ).toString();
    return request(`/api/emissions${qs ? `?${qs}` : ''}`);
  },
  createEmission: (payload) =>
    request('/api/emissions', { method: 'POST', body: JSON.stringify(payload) }),
  listSummaries: () => request('/api/emissions/summaries'),
  deleteEmission: (id) =>
    request(`/api/emissions/${id}`, { method: 'DELETE' }),

  // Budget
  getBudget: () => request('/api/budget'),
  updateBudget: (monthlyBudgetKg) =>
    request('/api/budget', {
      method: 'PUT',
      body: JSON.stringify({ monthly_budget_kg: monthlyBudgetKg }),
    }),

  // Analytics & Badges
  getSummary: () => request('/api/analytics/summary'),
  getHistory: (period = 'weekly') => request(`/api/analytics/history?period=${period}`),
  getBadges: () => request('/api/analytics/badges'),

  // AI Recommendations
  generateRecommendations: (question = '') =>
    request('/api/ai/recommendations', {
      method: 'POST',
      body: JSON.stringify({ question }),
    }),
  listRecommendations: () => request('/api/ai/recommendations'),
};
