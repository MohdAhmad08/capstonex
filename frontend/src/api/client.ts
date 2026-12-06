const API_BASE =
  import.meta.env.VITE_API_BASE_URL ||
  (import.meta.env.PROD ? '/api/v1' : 'http://localhost:8000/api/v1');

export const TOKEN_STORAGE_KEY = 'capstonex_access_token';
export const REFRESH_STORAGE_KEY = 'capstonex_refresh_token';

export class ApiError extends Error {
  status: number;
  constructor(message: string, status: number) {
    super(message);
    this.status = status;
  }
}

let refreshInFlight: Promise<string | null> | null = null;

async function tryRefreshToken(): Promise<string | null> {
  const refreshToken = localStorage.getItem(REFRESH_STORAGE_KEY);
  if (!refreshToken) return null;

  if (!refreshInFlight) {
    refreshInFlight = (async () => {
      try {
        const res = await fetch(`${API_BASE}/auth/refresh`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ refresh_token: refreshToken }),
        });
        if (!res.ok) {
          localStorage.removeItem(TOKEN_STORAGE_KEY);
          localStorage.removeItem(REFRESH_STORAGE_KEY);
          return null;
        }
        const data = await res.json();
        localStorage.setItem(TOKEN_STORAGE_KEY, data.access_token);
        localStorage.setItem(REFRESH_STORAGE_KEY, data.refresh_token);
        return data.access_token as string;
      } catch {
        return null;
      } finally {
        refreshInFlight = null;
      }
    })();
  }
  return refreshInFlight;
}

export async function apiRequest<T>(
  path: string,
  options: RequestInit = {},
  retryOn401 = true,
): Promise<T> {
  const token = localStorage.getItem(TOKEN_STORAGE_KEY);
  const headers: Record<string, string> = {
    'Content-Type': 'application/json',
    ...(options.headers as Record<string, string> | undefined),
  };
  if (token) {
    headers['Authorization'] = `Bearer ${token}`;
  }

  const response = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers,
  });

  if (response.status === 401 && retryOn401 && !path.startsWith('/auth/login') && !path.startsWith('/auth/refresh')) {
    const newAccess = await tryRefreshToken();
    if (newAccess) {
      return apiRequest<T>(path, options, false);
    }
  }

  if (!response.ok) {
    let detail = `Request failed (${response.status})`;
    try {
      const errBody = await response.json();
      if (typeof errBody.detail === 'string') {
        detail = errBody.detail;
      } else if (Array.isArray(errBody.detail)) {
        detail = errBody.detail.map((d: { msg?: string }) => d.msg || 'Validation error').join('; ');
      }
    } catch {
      // ignore non-json error body
    }
    throw new ApiError(detail, response.status);
  }

  if (response.status === 204) {
    return undefined as T;
  }
  return response.json() as Promise<T>;
}

export function getWsUrl(projectId: string): string {
  const configured = import.meta.env.VITE_WS_BASE_URL || 'ws://localhost:8000/api/v1/ws';
  let base = configured;
  if (configured.startsWith('/') && typeof window !== 'undefined') {
    const proto = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
    base = `${proto}//${window.location.host}${configured}`;
  } else if (typeof window !== 'undefined' && window.location.protocol === 'https:' && configured.startsWith('ws://')) {
    base = configured.replace(/^ws:\/\//, 'wss://');
  }
  const token = localStorage.getItem(TOKEN_STORAGE_KEY) || '';
  return `${base}/${projectId}?token=${encodeURIComponent(token)}`;
}
