import React, { useEffect, useRef, useState } from 'react';
import { ExternalLink, Loader2 } from 'lucide-react';
import { api } from '../api/client';
import type { AuthConfig } from '../types';

declare global {
  interface Window {
    google?: {
      accounts?: {
        id?: {
          initialize: (opts: {
            client_id: string;
            callback: (resp: { credential?: string }) => void;
          }) => void;
          renderButton: (
            el: HTMLElement,
            opts: {
              theme?: string;
              size?: string;
              width?: number;
              text?: string;
              shape?: string;
            }
          ) => void;
        };
      };
    };
  }
}

interface SavedLocalGoogleAccount {
  email: string;
  name?: string;
}

const LOCAL_GOOGLE_STORAGE_KEY = 'ai_resume_local_google_accounts';

function loadSavedGoogleAccounts(): SavedLocalGoogleAccount[] {
  try {
    const raw = localStorage.getItem(LOCAL_GOOGLE_STORAGE_KEY);
    if (!raw) return [];
    const parsed = JSON.parse(raw);
    return Array.isArray(parsed) ? parsed.slice(0, 4) : [];
  } catch {
    return [];
  }
}

function saveLocalGoogleAccount(account: SavedLocalGoogleAccount): SavedLocalGoogleAccount[] {
  const normalizedEmail = account.email.trim().toLowerCase();
  const next = [
    { email: normalizedEmail, name: account.name?.trim() || undefined },
    ...loadSavedGoogleAccounts().filter((item) => item.email !== normalizedEmail),
  ].slice(0, 4);
  try {
    localStorage.setItem(LOCAL_GOOGLE_STORAGE_KEY, JSON.stringify(next));
  } catch {
    // ignore storage quota errors
  }
  return next;
}

interface GoogleConnectWidgetProps {
  authConfig: AuthConfig | null;
  buttonLabel?: string;
  buttonText?: 'continue_with' | 'signin_with';
  buttonWidth?: number;
  disabled?: boolean;
  showNameInput?: boolean;
  onCredential: (credential: string) => Promise<void>;
  onLocalConnect?: (params: { email: string; name?: string }) => Promise<void>;
  onConfigured: (config: AuthConfig) => void;
  onError: (message: string | null) => void;
}

export const GoogleConnectWidget: React.FC<GoogleConnectWidgetProps> = ({
  authConfig,
  buttonLabel = 'Continue with Google',
  buttonText = 'continue_with',
  buttonWidth = 360,
  disabled = false,
  showNameInput = false,
  onCredential,
  onLocalConnect,
  onConfigured,
  onError,
}) => {
  const googleBtnRef = useRef<HTMLDivElement>(null);
  const credentialHandlerRef = useRef(onCredential);
  const errorHandlerRef = useRef(onError);
  credentialHandlerRef.current = onCredential;
  errorHandlerRef.current = onError;

  const [showPanel, setShowPanel] = useState(false);
  const [panelTab, setPanelTab] = useState<'quick' | 'oauth'>(
    onLocalConnect ? 'quick' : 'oauth'
  );
  const [localEmail, setLocalEmail] = useState('');
  const [localName, setLocalName] = useState('');
  const [savedAccounts, setSavedAccounts] = useState<SavedLocalGoogleAccount[]>(() =>
    loadSavedGoogleAccounts()
  );
  const [submittingLocal, setSubmittingLocal] = useState(false);

  const [clientIdInput, setClientIdInput] = useState('');
  const [savingConfig, setSavingConfig] = useState(false);
  const [prefersDark, setPrefersDark] = useState(() =>
    typeof window !== 'undefined'
      ? window.matchMedia('(prefers-color-scheme: dark)').matches
      : false
  );

  useEffect(() => {
    const media = window.matchMedia('(prefers-color-scheme: dark)');
    const handleChange = (e: MediaQueryListEvent) => setPrefersDark(e.matches);
    media.addEventListener('change', handleChange);
    return () => media.removeEventListener('change', handleChange);
  }, []);

  useEffect(() => {
    if (!authConfig?.google_enabled || !authConfig.google_client_id) return;
    let cancelled = false;

    const initGoogleButton = () => {
      if (cancelled || !googleBtnRef.current || !window.google?.accounts?.id) return;
      googleBtnRef.current.innerHTML = '';
      window.google.accounts.id.initialize({
        client_id: authConfig.google_client_id,
        callback: async (response) => {
          if (!response.credential) {
            errorHandlerRef.current('Google sign-in did not return a credential.');
            return;
          }
          errorHandlerRef.current(null);
          try {
            await credentialHandlerRef.current(response.credential);
          } catch (err) {
            errorHandlerRef.current(
              err instanceof Error ? err.message : 'Google sign-in failed.'
            );
          }
        },
      });
      window.google.accounts.id.renderButton(googleBtnRef.current, {
        theme: prefersDark ? 'filled_black' : 'outline',
        size: 'large',
        width: buttonWidth,
        text: buttonText,
        shape: 'rectangular',
      });
    };

    if (window.google?.accounts?.id) {
      initGoogleButton();
      return () => {
        cancelled = true;
      };
    }

    const existingScript = document.querySelector<HTMLScriptElement>(
      'script[src="https://accounts.google.com/gsi/client"]'
    );
    const script = existingScript || document.createElement('script');
    if (!existingScript) {
      script.src = 'https://accounts.google.com/gsi/client';
      script.async = true;
      script.defer = true;
      document.head.appendChild(script);
    }
    script.addEventListener('load', initGoogleButton);
    return () => {
      cancelled = true;
      script.removeEventListener('load', initGoogleButton);
    };
  }, [authConfig, buttonText, buttonWidth, prefersDark]);

  const handleLocalSubmit = async (emailVal: string, nameVal?: string) => {
    if (!onLocalConnect) return;
    const trimmedEmail = emailVal.trim();
    if (!trimmedEmail || !trimmedEmail.includes('@')) {
      onError('Enter a valid Google email address.');
      return;
    }
    setSubmittingLocal(true);
    onError(null);
    try {
      await onLocalConnect({
        email: trimmedEmail,
        name: nameVal?.trim() || undefined,
      });
      setSavedAccounts(saveLocalGoogleAccount({ email: trimmedEmail, name: nameVal }));
      setShowPanel(false);
    } catch (err) {
      onError(err instanceof Error ? err.message : 'Could not connect Google account.');
    } finally {
      setSubmittingLocal(false);
    }
  };

  const handleSaveClientId = async () => {
    const trimmed = clientIdInput.trim();
    if (!trimmed) {
      onError('Paste your Google OAuth Web Client ID first.');
      return;
    }
    setSavingConfig(true);
    onError(null);
    try {
      const updated = await api.auth.configureGoogle(trimmed);
      setShowPanel(false);
      setClientIdInput('');
      onConfigured(updated);
    } catch (err) {
      onError(err instanceof Error ? err.message : 'Could not save Google Client ID.');
    } finally {
      setSavingConfig(false);
    }
  };

  if (authConfig?.google_enabled && authConfig.google_client_id) {
    return (
      <div
        ref={googleBtnRef}
        className={`flex justify-center ${disabled ? 'pointer-events-none opacity-60' : ''}`}
      />
    );
  }

  const origin =
    typeof window !== 'undefined' ? window.location.origin : 'http://localhost:5173';

  return (
    <div className="space-y-2.5">
      <button
        type="button"
        disabled={disabled || submittingLocal}
        onClick={() => {
          onError(null);
          setShowPanel((prev) => !prev);
        }}
        className="inline-flex w-full items-center justify-center gap-2.5 rounded-xl border border-neutral-300 bg-white px-4 py-2.5 text-xs font-semibold text-neutral-800 transition hover:border-neutral-400 hover:bg-neutral-50 disabled:opacity-50 dark:border-neutral-700 dark:bg-neutral-950 dark:text-neutral-200 dark:hover:border-neutral-500 dark:hover:bg-neutral-900"
      >
        <svg className="h-4 w-4 shrink-0" viewBox="0 0 24 24" aria-hidden="true">
          <path
            fill="#4285F4"
            d="M23.745 12.27c0-.7-.06-1.4-.19-2.07H12v4.51h6.6c-.29 1.52-1.14 2.82-2.4 3.68v3.05h3.88c2.27-2.09 3.665-5.17 3.665-9.17Z"
          />
          <path
            fill="#34A853"
            d="M12 24c3.24 0 5.95-1.08 7.93-2.91l-3.88-3.05c-1.08.72-2.45 1.16-4.05 1.16-3.12 0-5.77-2.11-6.72-4.96H1.29v3.14C3.26 21.3 7.31 24 12 24Z"
          />
          <path
            fill="#FBBC05"
            d="M5.28 14.24c-.24-.72-.38-1.49-.38-2.24s.14-1.52.38-2.24V6.62H1.29C.47 8.24 0 10.06 0 12s.47 3.76 1.29 5.38l3.99-3.14Z"
          />
          <path
            fill="#EA4335"
            d="M12 4.75c1.77 0 3.35.61 4.6 1.8l3.42-3.42C17.95 1.19 15.24 0 12 0 7.31 0 3.26 2.7 1.29 6.62l3.99 3.14c.95-2.85 3.6-4.96 6.72-4.96Z"
          />
        </svg>
        {buttonLabel}
      </button>

      {showPanel && (
        <div className="rounded-xl border border-neutral-200 bg-neutral-50 p-3 text-left text-xs dark:border-neutral-800 dark:bg-neutral-950">
          {onLocalConnect && (
            <div className="mb-2.5 grid grid-cols-2 rounded-lg border border-neutral-200 bg-white p-0.5 dark:border-neutral-800 dark:bg-neutral-900">
              <button
                type="button"
                onClick={() => {
                  onError(null);
                  setPanelTab('quick');
                }}
                className={`rounded-md px-2 py-1 text-[11px] font-semibold transition ${
                  panelTab === 'quick'
                    ? 'bg-neutral-900 text-white dark:bg-white dark:text-neutral-900'
                    : 'text-neutral-600 hover:text-neutral-900 dark:text-neutral-400 dark:hover:text-white'
                }`}
              >
                Connect Email
              </button>
              <button
                type="button"
                onClick={() => {
                  onError(null);
                  setPanelTab('oauth');
                }}
                className={`rounded-md px-2 py-1 text-[11px] font-semibold transition ${
                  panelTab === 'oauth'
                    ? 'bg-neutral-900 text-white dark:bg-white dark:text-neutral-900'
                    : 'text-neutral-600 hover:text-neutral-900 dark:text-neutral-400 dark:hover:text-white'
                }`}
              >
                Google OAuth Guide
              </button>
            </div>
          )}

          {panelTab === 'quick' && onLocalConnect ? (
            <div className="space-y-2">
              {savedAccounts.length > 0 && (
                <div>
                  <p className="mb-1 text-[10px] font-medium uppercase tracking-wider text-neutral-500 dark:text-neutral-400">
                    Saved Google Accounts
                  </p>
                  <div className="flex flex-wrap gap-1.5">
                    {savedAccounts.map((acc) => (
                      <button
                        key={acc.email}
                        type="button"
                        disabled={submittingLocal}
                        onClick={() => void handleLocalSubmit(acc.email, acc.name)}
                        className="rounded-lg border border-neutral-300 bg-white px-2 py-1 text-[11px] font-medium text-neutral-800 hover:border-neutral-400 hover:bg-neutral-100 disabled:opacity-50 dark:border-neutral-700 dark:bg-neutral-900 dark:text-neutral-200 dark:hover:border-neutral-500 dark:hover:bg-neutral-800"
                      >
                        {acc.email}
                      </button>
                    ))}
                  </div>
                </div>
              )}

              <div>
                <label className="mb-1 block text-[11px] font-medium text-neutral-700 dark:text-neutral-300">
                  Google Email
                </label>
                <input
                  type="email"
                  value={localEmail}
                  onChange={(e) => setLocalEmail(e.target.value)}
                  onKeyDown={(e) => {
                    if (e.key === 'Enter') {
                      e.preventDefault();
                      void handleLocalSubmit(localEmail, localName);
                    }
                  }}
                  placeholder="yourname@gmail.com"
                  aria-label="Google Email"
                  className="w-full rounded-lg border border-neutral-300 bg-white px-2.5 py-1.5 text-xs text-neutral-900 placeholder:text-neutral-400 focus:border-neutral-900 focus:outline-none dark:border-neutral-700 dark:bg-neutral-900 dark:text-neutral-100 dark:placeholder:text-neutral-500 dark:focus:border-neutral-300"
                />
              </div>

              {showNameInput && (
                <div>
                  <label className="mb-1 block text-[11px] font-medium text-neutral-700 dark:text-neutral-300">
                    Name (optional)
                  </label>
                  <input
                    type="text"
                    value={localName}
                    onChange={(e) => setLocalName(e.target.value)}
                    onKeyDown={(e) => {
                      if (e.key === 'Enter') {
                        e.preventDefault();
                        void handleLocalSubmit(localEmail, localName);
                      }
                    }}
                    placeholder="Your display name"
                    aria-label="Google Display Name"
                    className="w-full rounded-lg border border-neutral-300 bg-white px-2.5 py-1.5 text-xs text-neutral-900 placeholder:text-neutral-400 focus:border-neutral-900 focus:outline-none dark:border-neutral-700 dark:bg-neutral-900 dark:text-neutral-100 dark:placeholder:text-neutral-500 dark:focus:border-neutral-300"
                  />
                </div>
              )}

              <div className="flex items-center justify-between gap-2 pt-1">
                <span className="text-[10px] text-neutral-500 dark:text-neutral-400">
                  Local mode (no Client ID needed)
                </span>
                <div className="flex items-center gap-1.5">
                  <button
                    type="button"
                    onClick={() => setShowPanel(false)}
                    className="rounded-lg px-2 py-1 text-[11px] font-medium text-neutral-600 hover:text-neutral-900 dark:text-neutral-400 dark:hover:text-white"
                  >
                    Cancel
                  </button>
                  <button
                    type="button"
                    disabled={submittingLocal}
                    onClick={() => void handleLocalSubmit(localEmail, localName)}
                    className="inline-flex items-center gap-1.5 rounded-lg bg-neutral-900 px-3 py-1 text-[11px] font-semibold text-white hover:bg-neutral-800 disabled:opacity-50 dark:bg-white dark:text-neutral-900 dark:hover:bg-neutral-200"
                  >
                    {submittingLocal && <Loader2 className="h-3 w-3 animate-spin" />}
                    Connect
                  </button>
                </div>
              </div>
            </div>
          ) : (
            <div className="space-y-2">
              <div className="flex items-center justify-between gap-2">
                <span className="font-semibold text-neutral-900 dark:text-white">
                  Enable Real Google OAuth
                </span>
                <a
                  href="https://console.cloud.google.com/apis/credentials"
                  target="_blank"
                  rel="noreferrer"
                  className="inline-flex items-center gap-1 text-[11px] font-medium text-emerald-700 hover:underline dark:text-emerald-400"
                >
                  Google Console
                  <ExternalLink className="h-3 w-3" />
                </a>
              </div>
              <ol className="list-inside list-decimal space-y-1 text-[11px] leading-relaxed text-neutral-600 dark:text-neutral-400">
                <li>Create or select a project in Google Cloud Console.</li>
                <li>Set up OAuth consent screen (External) and add your Gmail as a Test user.</li>
                <li>
                  Click <strong>Create Credentials → OAuth client ID → Web application</strong>.
                </li>
                <li>
                  Add{' '}
                  <code className="rounded bg-neutral-200 px-1 py-0.5 text-[10px] text-neutral-900 dark:bg-neutral-800 dark:text-neutral-200">
                    {origin}
                  </code>{' '}
                  under Authorized JavaScript origins and paste the Client ID below:
                </li>
              </ol>
              <input
                type="text"
                value={clientIdInput}
                onChange={(e) => setClientIdInput(e.target.value)}
                onKeyDown={(e) => {
                  if (e.key === 'Enter') {
                    e.preventDefault();
                    void handleSaveClientId();
                  }
                }}
                placeholder="123456-abc.apps.googleusercontent.com"
                aria-label="Google OAuth Client ID"
                className="w-full rounded-lg border border-neutral-300 bg-white px-2.5 py-1.5 text-xs text-neutral-900 placeholder:text-neutral-400 focus:border-neutral-900 focus:outline-none dark:border-neutral-700 dark:bg-neutral-900 dark:text-neutral-100 dark:placeholder:text-neutral-500 dark:focus:border-neutral-300"
              />
              <div className="flex items-center justify-end gap-2">
                <button
                  type="button"
                  onClick={() => setShowPanel(false)}
                  className="rounded-lg px-2.5 py-1 text-[11px] font-medium text-neutral-600 hover:text-neutral-900 dark:text-neutral-400 dark:hover:text-white"
                >
                  Cancel
                </button>
                <button
                  type="button"
                  disabled={savingConfig}
                  onClick={() => void handleSaveClientId()}
                  className="inline-flex items-center gap-1.5 rounded-lg bg-neutral-900 px-3 py-1 text-[11px] font-semibold text-white hover:bg-neutral-800 disabled:opacity-50 dark:bg-white dark:text-neutral-900 dark:hover:bg-neutral-200"
                >
                  {savingConfig && <Loader2 className="h-3 w-3 animate-spin" />}
                  Save &amp; Enable
                </button>
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
};
