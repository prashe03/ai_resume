import { useEffect, useState } from 'react';
import { ChevronDown, ChevronUp, Loader2 } from 'lucide-react';
import {
  api,
  clearAuthToken,
  getSavedAuthToken,
  saveAuthToken,
  setUnauthorizedHandler,
} from './api/client';
import { AuthPage } from './components/AuthPage';
import { Header } from './components/Header';
import { UploadPanel } from './components/UploadPanel';
import { JobInputPanel } from './components/JobInputPanel';
import { MatchDashboard, type DashboardTab } from './components/MatchDashboard';
import type {
  AISettings,
  AuthResponse,
  CareerCopilotBundle,
  HealthStatus,
  MatchAnalysisResult,
  ParsedResume,
  ResumeSuggestionReport,
  UserProfile,
} from './types';

const AI_PREFS_STORAGE_KEY = 'talentpulse_ai_prefs_v1';
const WORKSPACE_STORAGE_PREFIX = 'ai_resume_workspace_';

const VALID_TABS: DashboardTab[] = [
  'overview',
  'skills',
  'roadmap',
  'strategy',
  'interview',
  'tailored_resume',
  'ai_suggestions',
  'profile',
];

interface WorkspaceSnapshot {
  resumeId?: string;
  matchId?: string;
  activeTab?: DashboardTab;
  jobDescription?: string;
  jobTitleOverride?: string;
  studioCollapsed?: boolean;
}

function getTabFromHash(): DashboardTab | null {
  try {
    const match = window.location.hash.match(/tab=([a-z_]+)/);
    if (match && VALID_TABS.includes(match[1] as DashboardTab)) {
      return match[1] as DashboardTab;
    }
  } catch {
    // ignore
  }
  return null;
}

function loadWorkspaceSnapshot(userId: string): WorkspaceSnapshot | null {
  try {
    const raw = localStorage.getItem(`${WORKSPACE_STORAGE_PREFIX}${userId}`);
    return raw ? (JSON.parse(raw) as WorkspaceSnapshot) : null;
  } catch {
    return null;
  }
}

function saveWorkspaceSnapshot(userId: string, snapshot: WorkspaceSnapshot): void {
  try {
    localStorage.setItem(`${WORKSPACE_STORAGE_PREFIX}${userId}`, JSON.stringify(snapshot));
  } catch {
    // ignore
  }
}

function clearWorkspaceSnapshot(userId: string): void {
  try {
    localStorage.removeItem(`${WORKSPACE_STORAGE_PREFIX}${userId}`);
  } catch {
    // ignore
  }
}

function loadInitialAiSettings(): AISettings {
  const fallback: AISettings = {
    engineMode: 'auto',
    provider: 'gemini',
    model: 'gemini-2.5-flash',
  };
  try {
    const raw = localStorage.getItem(AI_PREFS_STORAGE_KEY);
    if (!raw) return fallback;
    const parsed = JSON.parse(raw) as Partial<AISettings>;
    const provider =
      parsed.provider &&
      (['gemini', 'openai', 'anthropic', 'ollama'] as const).includes(parsed.provider)
        ? parsed.provider
        : 'gemini';
    return {
      engineMode: parsed.engineMode || 'auto',
      provider,
      model: parsed.model ?? fallback.model,
    };
  } catch {
    return fallback;
  }
}

export function App() {
  const [user, setUser] = useState<UserProfile | null>(null);
  const [authChecking, setAuthChecking] = useState<boolean>(() =>
    Boolean(getSavedAuthToken())
  );
  const [restoringWorkspace, setRestoringWorkspace] = useState(false);

  const [health, setHealth] = useState<HealthStatus | null>(null);
  const [aiSettings, setAiSettings] = useState<AISettings>(loadInitialAiSettings);

  const [parsedResume, setParsedResume] = useState<ParsedResume | null>(null);
  const [resumeLoading, setResumeLoading] = useState(false);
  const [resumeError, setResumeError] = useState<string | null>(null);

  const [resumeSuggestions, setResumeSuggestions] =
    useState<ResumeSuggestionReport | null>(null);
  const [suggestionsLoading, setSuggestionsLoading] = useState(false);
  const [suggestionsError, setSuggestionsError] = useState<string | null>(null);

  const [jobDescription, setJobDescription] = useState('');
  const [jobTitleOverride, setJobTitleOverride] = useState('');
  const [matchLoading, setMatchLoading] = useState(false);
  const [matchError, setMatchError] = useState<string | null>(null);

  const [matchResult, setMatchResult] = useState<MatchAnalysisResult | null>(null);
  const [copilotBundle, setCopilotBundle] = useState<CareerCopilotBundle | null>(null);
  const [copilotLoading, setCopilotLoading] = useState(false);
  const [copilotError, setCopilotError] = useState<string | null>(null);
  const [activeTab, setActiveTab] = useState<DashboardTab>(
    () => getTabFromHash() || 'overview'
  );
  const [studioCollapsed, setStudioCollapsed] = useState(false);

  const resetWorkspace = (userId?: string) => {
    if (userId) clearWorkspaceSnapshot(userId);
    setParsedResume(null);
    setResumeSuggestions(null);
    setMatchResult(null);
    setCopilotBundle(null);
    setJobDescription('');
    setJobTitleOverride('');
    setResumeError(null);
    setSuggestionsError(null);
    setMatchError(null);
    setCopilotError(null);
    setActiveTab('overview');
    setStudioCollapsed(false);
    try {
      window.history.replaceState(null, '', window.location.pathname + window.location.search);
    } catch {
      // ignore
    }
  };

  useEffect(() => {
    setUnauthorizedHandler(() => {
      setUser((prev) => {
        if (prev?.id) clearWorkspaceSnapshot(prev.id);
        return null;
      });
      resetWorkspace();
    });
    return () => setUnauthorizedHandler(null);
  }, []);

  useEffect(() => {
    const token = getSavedAuthToken();
    if (!token) {
      setAuthChecking(false);
      return;
    }
    api.auth
      .me()
      .then((profile) => setUser(profile))
      .catch(() => {
        clearAuthToken();
        setUser(null);
      })
      .finally(() => setAuthChecking(false));
  }, []);

  // Restore saved resume, match, suggestions/copilot, and active tab after a browser reload
  useEffect(() => {
    if (!user?.id) return;
    const snapshot = loadWorkspaceSnapshot(user.id);
    if (!snapshot) return;

    let cancelled = false;
    const restore = async () => {
      setRestoringWorkspace(true);
      try {
        if (snapshot.jobDescription) setJobDescription(snapshot.jobDescription);
        if (snapshot.jobTitleOverride) setJobTitleOverride(snapshot.jobTitleOverride);
        if (typeof snapshot.studioCollapsed === 'boolean') {
          setStudioCollapsed(snapshot.studioCollapsed);
        }

        const hashTab = getTabFromHash();
        const targetTab = hashTab || snapshot.activeTab || 'overview';

        let restoredResume: ParsedResume | null = null;
        if (snapshot.resumeId) {
          restoredResume = await api.getResume(snapshot.resumeId).catch(() => null);
          if (!cancelled && restoredResume) {
            setParsedResume(restoredResume);
          }
        }

        let restoredMatch: MatchAnalysisResult | null = null;
        if (snapshot.matchId && restoredResume) {
          restoredMatch = await api.getMatchDetail(snapshot.matchId).catch(() => null);
          if (!cancelled && restoredMatch) {
            setMatchResult(restoredMatch);
          }
        }

        if (!cancelled && restoredResume) {
          const cachedSugg = await api
            .getResumeSuggestions(restoredResume.id)
            .catch(() => null);
          if (!cancelled && cachedSugg) {
            setResumeSuggestions(cachedSugg);
          } else if (!cancelled && targetTab === 'ai_suggestions') {
            void loadResumeSuggestions(restoredResume.id);
          }
        }

        if (!cancelled && restoredMatch) {
          const cachedCopilot = await api
            .getCopilot(restoredMatch.id)
            .catch(() => null);
          if (!cancelled && cachedCopilot) {
            setCopilotBundle(cachedCopilot);
          } else if (
            !cancelled &&
            (targetTab === 'strategy' ||
              targetTab === 'interview' ||
              targetTab === 'tailored_resume')
          ) {
            void loadCopilot(restoredMatch.id, false);
          }
        }

        if (!cancelled) {
          if (restoredMatch) {
            setActiveTab(targetTab);
          } else if (
            restoredResume &&
            (targetTab === 'ai_suggestions' || targetTab === 'profile')
          ) {
            setActiveTab(targetTab);
          }
        }
      } finally {
        if (!cancelled) setRestoringWorkspace(false);
      }
    };

    void restore();
    return () => {
      cancelled = true;
    };
  }, [user?.id]);

  // Persist current task/page state so browser refresh keeps user on the same task
  useEffect(() => {
    if (!user?.id || restoringWorkspace) return;
    saveWorkspaceSnapshot(user.id, {
      resumeId: parsedResume?.id,
      matchId: matchResult?.id,
      activeTab,
      jobDescription,
      jobTitleOverride,
      studioCollapsed,
    });
    try {
      if (parsedResume || matchResult) {
        window.history.replaceState(
          null,
          '',
          `${window.location.pathname}${window.location.search}#tab=${activeTab}`
        );
      }
    } catch {
      // ignore
    }
  }, [
    user?.id,
    restoringWorkspace,
    parsedResume?.id,
    matchResult?.id,
    activeTab,
    jobDescription,
    jobTitleOverride,
    studioCollapsed,
  ]);

  useEffect(() => {
    if (!user) return;
    api.getHealth(aiSettings).then(setHealth).catch(() => {});
  }, [user, aiSettings.provider, aiSettings.model]);

  const handleAuthenticated = (auth: AuthResponse) => {
    saveAuthToken(auth.token);
    setUser(auth.user);
  };

  const handleUpdateProfile = async (data: { name: string }) => {
    const updated = await api.auth.updateProfile(data);
    setUser(updated);
  };

  const handleLogout = async () => {
    const currentUserId = user?.id;
    try {
      await api.auth.logout();
    } catch {
      // ignore network errors during logout
    } finally {
      clearAuthToken();
      setUser(null);
      resetWorkspace(currentUserId);
    }
  };

  const handleAiSettingsChange = (next: AISettings) => {
    setAiSettings(next);
    try {
      localStorage.setItem(
        AI_PREFS_STORAGE_KEY,
        JSON.stringify({
          engineMode: next.engineMode,
          provider: next.provider,
          model: next.model,
        })
      );
    } catch {
      // ignore storage errors
    }
  };

  const loadResumeSuggestions = async (
    resumeId: string,
    options?: { regenerate?: boolean; targetRoleHint?: string }
  ) => {
    setSuggestionsLoading(true);
    setSuggestionsError(null);
    try {
      const report = await api.generateResumeSuggestions(
        resumeId,
        {
          regenerate: options?.regenerate,
          target_role_hint: options?.targetRoleHint,
        },
        aiSettings
      );
      setResumeSuggestions(report);
    } catch (err) {
      setSuggestionsError(
        err instanceof Error ? err.message : 'Failed to generate resume suggestions.'
      );
    } finally {
      setSuggestionsLoading(false);
    }
  };

  const loadCopilot = async (matchId: string, regenerate = false) => {
    setCopilotLoading(true);
    setCopilotError(null);
    try {
      const bundle = await api.generateCopilot(
        { match_id: matchId, regenerate },
        aiSettings
      );
      setCopilotBundle(bundle);
    } catch (err) {
      setCopilotError(
        err instanceof Error ? err.message : 'Failed to generate Career Copilot.'
      );
    } finally {
      setCopilotLoading(false);
    }
  };

  const handleTabChange = (tab: DashboardTab) => {
    setActiveTab(tab);
    if (
      parsedResume &&
      tab === 'ai_suggestions' &&
      (!resumeSuggestions || resumeSuggestions.resume_id !== parsedResume.id) &&
      !suggestionsLoading
    ) {
      void loadResumeSuggestions(parsedResume.id);
    }
    if (
      matchResult &&
      (tab === 'strategy' || tab === 'interview' || tab === 'tailored_resume') &&
      (!copilotBundle || copilotBundle.match_id !== matchResult.id) &&
      !copilotLoading
    ) {
      void loadCopilot(matchResult.id, false);
    }
  };

  const handleUploadResume = async (file: File) => {
    setResumeLoading(true);
    setResumeError(null);
    try {
      const parsed = await api.uploadResume(file, aiSettings);
      setParsedResume(parsed);
      setResumeSuggestions(null);
      setSuggestionsError(null);
      if (!matchResult) {
        setActiveTab('profile');
      }
    } catch (err) {
      setResumeError(err instanceof Error ? err.message : 'Failed to parse resume.');
    } finally {
      setResumeLoading(false);
    }
  };

  const handleParseResumeText = async (text: string, filename: string) => {
    setResumeLoading(true);
    setResumeError(null);
    try {
      const parsed = await api.parseResumeText(text, filename, aiSettings);
      setParsedResume(parsed);
      setResumeSuggestions(null);
      setSuggestionsError(null);
      if (!matchResult) {
        setActiveTab('profile');
      }
    } catch (err) {
      setResumeError(err instanceof Error ? err.message : 'Failed to parse resume text.');
    } finally {
      setResumeLoading(false);
    }
  };

  const handleUploadJdFile = async (file: File) => {
    setMatchError(null);
    try {
      const extracted = await api.extractJdFile(file);
      setJobDescription(extracted.text);
    } catch (err) {
      setMatchError(err instanceof Error ? err.message : 'Failed to load JD file.');
    }
  };

  const handleAnalyzeMatch = async (stayOnCurrentTab = false) => {
    if (!parsedResume) return;
    const jdText = jobDescription.trim() || matchResult?.parsed_jd.raw_text || '';
    if (jdText.length < 30) {
      setMatchError('Please enter a job description (at least 30 characters).');
      return;
    }

    setMatchLoading(true);
    setMatchError(null);
    try {
      const result = await api.analyzeMatch(
        {
          resume_id: parsedResume.id,
          job_description: jdText,
          job_title_override: jobTitleOverride.trim() || undefined,
        },
        aiSettings
      );
      setMatchResult(result);
      setCopilotBundle(null);
      setCopilotError(null);
      if (!stayOnCurrentTab) {
        setActiveTab('overview');
        setStudioCollapsed(true);
      }
    } catch (err) {
      setMatchError(err instanceof Error ? err.message : 'Failed to run match analysis.');
    } finally {
      setMatchLoading(false);
    }
  };

  if (authChecking) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-neutral-50 text-neutral-600 dark:bg-neutral-950 dark:text-neutral-300">
        <div className="flex items-center gap-2.5 text-sm">
          <Loader2 className="h-5 w-5 animate-spin text-neutral-900 dark:text-white" />
          <span>Loading your session...</span>
        </div>
      </div>
    );
  }

  if (!user) {
    return <AuthPage onAuthenticated={handleAuthenticated} />;
  }

  return (
    <div className="min-h-screen bg-neutral-50 text-neutral-900 dark:bg-neutral-950 dark:text-neutral-100">
      <Header
        user={user}
        onUpdateProfile={handleUpdateProfile}
        onUserUpdated={setUser}
        onLogout={handleLogout}
      />

      <main className="mx-auto max-w-7xl space-y-6 px-4 py-6 sm:px-6">
        {restoringWorkspace ? (
          <div className="flex items-center justify-center rounded-2xl border border-neutral-200 bg-white p-10 text-xs text-neutral-600 shadow-sm dark:border-neutral-800 dark:bg-neutral-900 dark:text-neutral-300">
            <Loader2 className="mr-2 h-4 w-4 animate-spin text-neutral-900 dark:text-white" />
            Restoring your active task...
          </div>
        ) : (
          <>
            {/* Collapsible Input Studio Header when a result is displayed */}
            {(matchResult || parsedResume) && (
              <div className="no-print flex items-center justify-between rounded-xl border border-neutral-200 bg-white px-4 py-2.5 shadow-2xs dark:border-neutral-800 dark:bg-neutral-900">
                <div className="text-xs text-neutral-600 dark:text-neutral-300">
                  {parsedResume ? (
                    <span>
                      Active Resume:{' '}
                      <strong className="text-neutral-900 dark:text-white">{parsedResume.contact.name}</strong>
                      {matchResult && (
                        <>
                          {' '}
                          • Matched against{' '}
                          <strong className="text-emerald-700 dark:text-emerald-400">{matchResult.job_title}</strong>
                        </>
                      )}
                    </span>
                  ) : (
                    <span>Upload a resume and paste a job description to begin</span>
                  )}
                </div>
                <button
                  type="button"
                  onClick={() => setStudioCollapsed((c) => !c)}
                  className="inline-flex items-center gap-1 rounded-lg border border-neutral-300 bg-white px-2.5 py-1 text-xs font-medium text-neutral-700 hover:border-neutral-400 hover:bg-neutral-50 dark:border-neutral-700 dark:bg-neutral-950 dark:text-neutral-200 dark:hover:border-neutral-600 dark:hover:bg-neutral-800"
                >
                  {studioCollapsed ? (
                    <>
                      <span>New Match / Edit Inputs</span>
                      <ChevronDown className="h-3.5 w-3.5" />
                    </>
                  ) : (
                    <>
                      <span>Collapse Inputs</span>
                      <ChevronUp className="h-3.5 w-3.5" />
                    </>
                  )}
                </button>
              </div>
            )}

            {/* Dual-Column Input Studio */}
            {!studioCollapsed && (
              <div className="no-print grid gap-5 lg:grid-cols-2">
                <UploadPanel
                  parsedResume={parsedResume}
                  loading={resumeLoading}
                  error={resumeError}
                  onUploadFile={handleUploadResume}
                  onParseText={handleParseResumeText}
                  onOpenSuggestions={() => handleTabChange('ai_suggestions')}
                />

                <JobInputPanel
                  jobDescription={jobDescription}
                  onJobDescriptionChange={setJobDescription}
                  jobTitleOverride={jobTitleOverride}
                  onJobTitleOverrideChange={setJobTitleOverride}
                  health={health}
                  aiSettings={aiSettings}
                  onAiSettingsChange={handleAiSettingsChange}
                  canAnalyze={Boolean(parsedResume) && jobDescription.trim().length >= 30}
                  analyzing={matchLoading}
                  error={matchError}
                  onUploadJdFile={handleUploadJdFile}
                  onAnalyze={() => handleAnalyzeMatch(false)}
                />
              </div>
            )}

            {/* Interactive Results Dashboard */}
            <MatchDashboard
              result={matchResult}
              resume={parsedResume}
              resumeSuggestions={resumeSuggestions}
              suggestionsLoading={suggestionsLoading}
              suggestionsError={suggestionsError}
              copilot={copilotBundle}
              copilotLoading={copilotLoading}
              copilotError={copilotError}
              activeTab={activeTab}
              onTabChange={handleTabChange}
              matchRefreshing={matchLoading}
              onRefreshMatch={() => void handleAnalyzeMatch(true)}
              onGenerateSuggestions={(options) => {
                if (parsedResume) void loadResumeSuggestions(parsedResume.id, options);
              }}
              onGenerateCopilot={(regenerate = false) => {
                if (matchResult) void loadCopilot(matchResult.id, regenerate);
              }}
            />
          </>
        )}
      </main>
    </div>
  );
}

export default App;
