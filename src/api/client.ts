import type {
  AISettings,
  AuthConfig,
  AuthResponse,
  CareerCopilotBundle,
  HealthStatus,
  MatchAnalysisResult,
  ParsedResume,
  ResumeSuggestionReport,
  UserProfile,
} from '../types';

const API_BASE = '/api';
const AUTH_TOKEN_KEY = 'ai_resume_auth_token';

let unauthorizedHandler: (() => void) | null = null;

export function setUnauthorizedHandler(handler: (() => void) | null): void {
  unauthorizedHandler = handler;
}

export function getSavedAuthToken(): string | null {
  try {
    return localStorage.getItem(AUTH_TOKEN_KEY);
  } catch {
    return null;
  }
}

export function saveAuthToken(token: string): void {
  try {
    localStorage.setItem(AUTH_TOKEN_KEY, token);
  } catch {
    // ignore storage errors
  }
}

export function clearAuthToken(): void {
  try {
    localStorage.removeItem(AUTH_TOKEN_KEY);
  } catch {
    // ignore storage errors
  }
}

async function requestJson<T>(
  path: string,
  options: RequestInit = {},
  aiSettings?: Partial<AISettings>
): Promise<T> {
  const headers = new Headers(options.headers);
  const token = getSavedAuthToken();
  if (token) {
    headers.set('Authorization', `Bearer ${token}`);
  }
  if (aiSettings?.provider?.trim()) {
    headers.set('X-AI-Provider', aiSettings.provider.trim());
  }
  if (aiSettings?.model?.trim()) {
    headers.set('X-AI-Model', aiSettings.model.trim());
  }

  const response = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers,
  });

  if (response.status === 401 && !path.startsWith('/auth/login') && !path.startsWith('/auth/register')) {
    clearAuthToken();
    unauthorizedHandler?.();
  }

  if (!response.ok) {
    let detail = `Request failed (${response.status})`;
    try {
      const err = await response.json();
      if (err?.detail) detail = String(err.detail);
    } catch {
      // ignore non-json error body
    }
    throw new Error(detail);
  }
  return response.json() as Promise<T>;
}

export const api = {
  auth: {
    config: () => requestJson<AuthConfig>('/auth/config'),

    register: (params: {
      name: string;
      email: string;
      password: string;
      role_title?: string;
    }) =>
      requestJson<AuthResponse>('/auth/register', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(params),
      }),

    login: (params: { email: string; password: string }) =>
      requestJson<AuthResponse>('/auth/login', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(params),
      }),

    googleLogin: (credential: string) =>
      requestJson<AuthResponse>('/auth/google', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ credential }),
      }),

    configureGoogle: (clientId: string) =>
      requestJson<AuthConfig>('/auth/google/config', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ client_id: clientId }),
      }),

    linkGoogle: (credential: string) =>
      requestJson<UserProfile>('/auth/google/link', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ credential }),
      }),

    googleLocalLogin: (params: { email: string; name?: string }) =>
      requestJson<AuthResponse>('/auth/google/local', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(params),
      }),

    linkLocalGoogle: (params: { email: string }) =>
      requestJson<UserProfile>('/auth/google/local/link', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(params),
      }),

    me: () => requestJson<UserProfile>('/auth/me'),

    updateProfile: (params: { name?: string; role_title?: string }) =>
      requestJson<UserProfile>('/auth/me', {
        method: 'PATCH',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(params),
      }),

    logout: () =>
      requestJson<{ logged_out: boolean }>('/auth/logout', {
        method: 'POST',
      }),
  },

  getHealth: (aiSettings?: Partial<AISettings>) =>
    requestJson<HealthStatus>('/health', {}, aiSettings),

  uploadResume: (file: File, aiSettings: AISettings) => {
    const form = new FormData();
    form.append('file', file);
    form.append('engine_mode', aiSettings.engineMode);
    return requestJson<ParsedResume>(
      '/resumes/parse',
      { method: 'POST', body: form },
      aiSettings
    );
  },

  parseResumeText: (
    rawText: string,
    filename: string,
    aiSettings: AISettings
  ) =>
    requestJson<ParsedResume>(
      '/resumes/parse-text',
      {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          raw_text: rawText,
          filename,
          engine_mode: aiSettings.engineMode,
        }),
      },
      aiSettings
    ),

  getResume: (resumeId: string) =>
    requestJson<ParsedResume>(`/resumes/${resumeId}`),

  generateResumeSuggestions: (
    resumeId: string,
    params: { regenerate?: boolean; target_role_hint?: string },
    aiSettings: AISettings
  ) =>
    requestJson<ResumeSuggestionReport>(
      `/resumes/${resumeId}/suggestions`,
      {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          regenerate: Boolean(params.regenerate),
          target_role_hint: params.target_role_hint || undefined,
          engine_mode: aiSettings.engineMode,
        }),
      },
      aiSettings
    ),

  getResumeSuggestions: (resumeId: string) =>
    requestJson<ResumeSuggestionReport>(`/resumes/${resumeId}/suggestions`),

  extractJdFile: (file: File) => {
    const form = new FormData();
    form.append('file', file);
    return requestJson<{ filename: string; text: string }>('/match/extract-jd-file', {
      method: 'POST',
      body: form,
    });
  },

  analyzeMatch: (
    params: {
      resume_id: string;
      job_description: string;
      job_title_override?: string;
      company_override?: string;
    },
    aiSettings: AISettings
  ) =>
    requestJson<MatchAnalysisResult>(
      '/match/analyze',
      {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          ...params,
          engine_mode: aiSettings.engineMode,
        }),
      },
      aiSettings
    ),

  getMatchDetail: (matchId: string) =>
    requestJson<MatchAnalysisResult>(`/match/history/${matchId}`),

  generateCopilot: (
    params: {
      match_id: string;
      regenerate?: boolean;
    },
    aiSettings: AISettings
  ) =>
    requestJson<CareerCopilotBundle>(
      '/copilot/generate',
      {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          ...params,
          engine_mode: aiSettings.engineMode,
        }),
      },
      aiSettings
    ),

  getCopilot: (matchId: string) =>
    requestJson<CareerCopilotBundle>(`/copilot/${matchId}`),
};
