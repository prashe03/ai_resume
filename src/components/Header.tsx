import React, { useEffect, useRef, useState } from 'react';
import {
  Sparkles,
  ChevronDown,
  LogOut,
  Pencil,
  Check,
  X,
  Mail,
  Calendar,
  CheckCircle2,
} from 'lucide-react';
import { api } from '../api/client';
import type { AuthConfig, UserProfile } from '../types';
import { GoogleConnectWidget } from './GoogleConnectWidget';

interface HeaderProps {
  user: UserProfile;
  onUpdateProfile: (data: { name: string }) => Promise<void>;
  onUserUpdated: (user: UserProfile) => void;
  onLogout: () => void;
}

function getInitials(name: string): string {
  const parts = name.trim().split(/\s+/).filter(Boolean);
  if (parts.length === 0) return 'U';
  if (parts.length === 1) return parts[0][0].toUpperCase();
  return `${parts[0][0]}${parts[parts.length - 1][0]}`.toUpperCase();
}

export const Header: React.FC<HeaderProps> = ({
  user,
  onUpdateProfile,
  onUserUpdated,
  onLogout,
}) => {
  const [menuOpen, setMenuOpen] = useState(false);
  const [editing, setEditing] = useState(false);
  const [draftName, setDraftName] = useState(user.name);
  const [saving, setSaving] = useState(false);
  const [authConfig, setAuthConfig] = useState<AuthConfig | null>(null);
  const [linkingGoogle, setLinkingGoogle] = useState(false);
  const [googleError, setGoogleError] = useState<string | null>(null);
  const menuRef = useRef<HTMLDivElement>(null);

  const isGoogleConnected =
    user.auth_provider === 'google' || Boolean(user.google_email);
  const connectedGoogleEmail = user.google_email || user.email;

  useEffect(() => {
    setDraftName(user.name);
  }, [user]);

  useEffect(() => {
    if (menuOpen && !isGoogleConnected && !authConfig) {
      api.auth
        .config()
        .then(setAuthConfig)
        .catch(() => {});
    }
  }, [menuOpen, isGoogleConnected, authConfig]);

  useEffect(() => {
    const handleOutsideClick = (e: MouseEvent) => {
      if (menuRef.current && !menuRef.current.contains(e.target as Node)) {
        setMenuOpen(false);
        setEditing(false);
      }
    };
    if (menuOpen) {
      document.addEventListener('mousedown', handleOutsideClick);
    }
    return () => document.removeEventListener('mousedown', handleOutsideClick);
  }, [menuOpen]);

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    if (draftName.trim().length < 2) return;
    setSaving(true);
    try {
      await onUpdateProfile({
        name: draftName.trim(),
      });
      setEditing(false);
    } finally {
      setSaving(false);
    }
  };

  const memberSince = user.created_at
    ? new Date(user.created_at).toLocaleDateString()
    : '';

  return (
    <header className="no-print sticky top-0 z-30 border-b border-neutral-200 bg-white/90 backdrop-blur-md dark:border-neutral-800 dark:bg-neutral-950/90">
      <div className="mx-auto flex max-w-7xl items-center justify-between px-4 py-3.5 sm:px-6">
        <div className="flex items-center gap-3">
          <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-neutral-900 shadow-xs dark:bg-white">
            <Sparkles className="h-5 w-5 text-white dark:text-neutral-900" />
          </div>
          <div>
            <h1 className="text-base font-semibold tracking-tight text-neutral-900 dark:text-white sm:text-lg">
              AI Resume
            </h1>
            <p className="text-xs text-neutral-500 dark:text-neutral-400">
              Resume Parser &amp; Intelligent Job Matcher
            </p>
          </div>
        </div>

        {/* Top-Right User Profile */}
        <div ref={menuRef} className="relative">
          <button
            type="button"
            onClick={() => setMenuOpen((o) => !o)}
            aria-label="User Profile"
            className="inline-flex items-center gap-2.5 rounded-xl border border-neutral-200 bg-white px-2.5 py-1.5 text-left shadow-2xs transition hover:border-neutral-400 hover:bg-neutral-50 dark:border-neutral-800 dark:bg-neutral-900 dark:hover:border-neutral-700 dark:hover:bg-neutral-800"
          >
            {user.avatar_url ? (
              <img
                src={user.avatar_url}
                alt={user.name}
                className="h-8 w-8 shrink-0 rounded-lg object-cover"
                referrerPolicy="no-referrer"
              />
            ) : (
              <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-neutral-900 text-xs font-bold text-white dark:bg-white dark:text-neutral-900">
                {getInitials(user.name)}
              </div>
            )}
            <div className="hidden sm:block">
              <p className="text-xs font-semibold leading-tight text-neutral-900 dark:text-white">
                {user.name}
              </p>
              <p className="text-[11px] leading-tight text-neutral-500 dark:text-neutral-400">
                {user.email}
              </p>
            </div>
            <ChevronDown className="h-3.5 w-3.5 text-neutral-400 dark:text-neutral-500" />
          </button>

          {menuOpen && (
            <div className="absolute right-0 mt-2 w-80 rounded-2xl border border-neutral-200 bg-white p-4 shadow-xl dark:border-neutral-800 dark:bg-neutral-900">
              <div className="flex items-center gap-3 border-b border-neutral-200 pb-3 dark:border-neutral-800">
                {user.avatar_url ? (
                  <img
                    src={user.avatar_url}
                    alt={user.name}
                    className="h-10 w-10 shrink-0 rounded-xl object-cover"
                    referrerPolicy="no-referrer"
                  />
                ) : (
                  <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-neutral-900 text-sm font-bold text-white dark:bg-white dark:text-neutral-900">
                    {getInitials(user.name)}
                  </div>
                )}
                <div className="min-w-0 flex-1">
                  <p className="truncate text-sm font-semibold text-neutral-900 dark:text-white">
                    {user.name}
                  </p>
                  <p className="truncate text-xs text-neutral-500 dark:text-neutral-400">{user.email}</p>
                </div>
              </div>

              {editing ? (
                <form onSubmit={handleSave} className="mt-3 space-y-2.5">
                  <div>
                    <label className="mb-1 block text-[11px] font-medium text-neutral-600 dark:text-neutral-400">
                      Name
                    </label>
                    <input
                      type="text"
                      value={draftName}
                      onChange={(e) => setDraftName(e.target.value)}
                      required
                      className="w-full rounded-lg border border-neutral-300 bg-white px-2.5 py-1.5 text-xs text-neutral-900 focus:border-neutral-900 focus:outline-none dark:border-neutral-700 dark:bg-neutral-950 dark:text-neutral-100 dark:focus:border-neutral-300"
                    />
                  </div>
                  <div className="flex justify-end gap-1.5 pt-1">
                    <button
                      type="button"
                      onClick={() => setEditing(false)}
                      className="inline-flex items-center gap-1 rounded-lg border border-neutral-300 px-2.5 py-1 text-[11px] text-neutral-700 hover:bg-neutral-100 dark:border-neutral-700 dark:text-neutral-300 dark:hover:bg-neutral-800"
                    >
                      <X className="h-3 w-3" />
                      Cancel
                    </button>
                    <button
                      type="submit"
                      disabled={saving}
                      className="inline-flex items-center gap-1 rounded-lg bg-neutral-900 px-2.5 py-1 text-[11px] font-semibold text-white hover:bg-neutral-800 disabled:opacity-50 dark:bg-white dark:text-neutral-900 dark:hover:bg-neutral-200"
                    >
                      <Check className="h-3 w-3" />
                      Save
                    </button>
                  </div>
                </form>
              ) : (
                <div className="mt-3 space-y-2 text-xs text-neutral-700 dark:text-neutral-300">
                  <div className="flex items-center gap-2">
                    <Mail className="h-3.5 w-3.5 shrink-0 text-neutral-400 dark:text-neutral-500" />
                    <span className="truncate">{user.email}</span>
                  </div>
                  {memberSince && (
                    <div className="flex items-center gap-2 text-neutral-500 dark:text-neutral-400">
                      <Calendar className="h-3.5 w-3.5 shrink-0 text-neutral-400 dark:text-neutral-500" />
                      <span>Joined {memberSince}</span>
                    </div>
                  )}

                  <div className="border-t border-neutral-200 pt-3 dark:border-neutral-800">
                    {isGoogleConnected ? (
                      <div className="flex items-center gap-2 rounded-xl border border-emerald-200 bg-emerald-50 px-2.5 py-2 text-[11px] font-medium text-emerald-800 dark:border-emerald-800 dark:bg-emerald-950/60 dark:text-emerald-300">
                        <CheckCircle2 className="h-3.5 w-3.5 shrink-0" />
                        <span className="truncate">
                          Google connected ({connectedGoogleEmail})
                        </span>
                      </div>
                    ) : (
                      <div className="space-y-2">
                        {googleError && (
                          <div className="rounded-lg border border-rose-200 bg-rose-50 px-2.5 py-1.5 text-[11px] text-rose-700 dark:border-rose-800 dark:bg-rose-950/60 dark:text-rose-200">
                            {googleError}
                          </div>
                        )}
                        <GoogleConnectWidget
                          authConfig={authConfig}
                          buttonLabel="Connect Google Account"
                          buttonWidth={286}
                          disabled={linkingGoogle}
                          onCredential={async (credential) => {
                            setLinkingGoogle(true);
                            setGoogleError(null);
                            try {
                              const updated = await api.auth.linkGoogle(credential);
                              onUserUpdated(updated);
                            } finally {
                              setLinkingGoogle(false);
                            }
                          }}
                          onLocalConnect={async ({ email: googleEmail }) => {
                            setLinkingGoogle(true);
                            setGoogleError(null);
                            try {
                              const updated = await api.auth.linkLocalGoogle({
                                email: googleEmail,
                              });
                              onUserUpdated(updated);
                            } finally {
                              setLinkingGoogle(false);
                            }
                          }}
                          onConfigured={setAuthConfig}
                          onError={setGoogleError}
                        />
                      </div>
                    )}
                  </div>

                  <div className="mt-3 flex items-center gap-2 border-t border-neutral-200 pt-3 dark:border-neutral-800">
                    <button
                      type="button"
                      onClick={() => setEditing(true)}
                      className="inline-flex flex-1 items-center justify-center gap-1.5 rounded-lg border border-neutral-300 bg-white px-2.5 py-1.5 text-xs font-medium text-neutral-800 hover:border-neutral-400 hover:bg-neutral-50 dark:border-neutral-700 dark:bg-neutral-950 dark:text-neutral-200 dark:hover:border-neutral-600 dark:hover:bg-neutral-800"
                    >
                      <Pencil className="h-3 w-3" />
                      Edit Profile
                    </button>
                    <button
                      type="button"
                      onClick={() => {
                        setMenuOpen(false);
                        onLogout();
                      }}
                      className="inline-flex flex-1 items-center justify-center gap-1.5 rounded-lg border border-rose-200 bg-rose-50 px-2.5 py-1.5 text-xs font-medium text-rose-700 hover:bg-rose-100 dark:border-rose-800 dark:bg-rose-950/60 dark:text-rose-200 dark:hover:bg-rose-900/60"
                    >
                      <LogOut className="h-3 w-3" />
                      Sign Out
                    </button>
                  </div>
                </div>
              )}
            </div>
          )}
        </div>
      </div>
    </header>
  );
};
