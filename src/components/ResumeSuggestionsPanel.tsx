import React, { useState } from 'react';
import {
  Sparkles,
  CheckCircle2,
  AlertCircle,
  Copy,
  Check,
  RefreshCw,
  Loader2,
  Wand2,
} from 'lucide-react';
import type { ParsedResume, ResumeSuggestionReport } from '../types';

interface ResumeSuggestionsPanelProps {
  resume: ParsedResume;
  report: ResumeSuggestionReport | null;
  loading: boolean;
  error: string | null;
  onGenerate: (options?: { regenerate?: boolean; targetRoleHint?: string }) => void;
}

export const ResumeSuggestionsPanel: React.FC<ResumeSuggestionsPanelProps> = ({
  report,
  loading,
  error,
  onGenerate,
}) => {
  const [copiedKey, setCopiedKey] = useState<string | null>(null);

  const handleCopy = async (key: string, text: string) => {
    try {
      await navigator.clipboard.writeText(text);
      setCopiedKey(key);
      setTimeout(() => setCopiedKey(null), 1800);
    } catch {
      // ignore clipboard restrictions
    }
  };

  if (loading && !report) {
    return (
      <div className="flex flex-col items-center justify-center rounded-2xl border border-neutral-200 bg-white p-10 text-center shadow-sm dark:border-neutral-800 dark:bg-neutral-900">
        <Loader2 className="mb-3 h-7 w-7 animate-spin text-neutral-900 dark:text-white" />
        <p className="text-sm font-semibold text-neutral-900 dark:text-white">Reviewing your resume...</p>
        <p className="mt-1 text-xs text-neutral-500 dark:text-neutral-400">
          Finding quick wins, summary upgrades, and best-fit roles.
        </p>
      </div>
    );
  }

  if (error && !report) {
    return (
      <div className="rounded-2xl border border-rose-200 bg-rose-50 p-5 text-xs text-rose-700 dark:border-rose-800 dark:bg-rose-950/60 dark:text-rose-200">
        <p>{error}</p>
        <button
          type="button"
          onClick={() => onGenerate({ regenerate: true })}
          className="mt-3 rounded-lg bg-rose-100 px-3 py-1.5 font-medium text-rose-900 hover:bg-rose-200 dark:bg-rose-900/60 dark:text-rose-100 dark:hover:bg-rose-900"
        >
          Try Again
        </button>
      </div>
    );
  }

  if (!report) {
    return (
      <div className="rounded-2xl border border-neutral-200 bg-white p-8 text-center shadow-sm dark:border-neutral-800 dark:bg-neutral-900">
        <Wand2 className="mx-auto mb-3 h-7 w-7 text-neutral-800 dark:text-neutral-200" />
        <h3 className="text-base font-semibold text-neutral-900 dark:text-white">Resume Suggestions</h3>
        <p className="mx-auto mt-1 max-w-md text-xs text-neutral-500 dark:text-neutral-400">
          Get a simple score, what to fix, and ready-to-copy wording improvements for your resume.
        </p>
        <button
          type="button"
          onClick={() => onGenerate({ regenerate: true })}
          className="mt-4 inline-flex items-center gap-2 rounded-xl bg-neutral-900 px-4 py-2 text-xs font-semibold text-white hover:bg-neutral-800 dark:bg-white dark:text-neutral-900 dark:hover:bg-neutral-200"
        >
          <Sparkles className="h-4 w-4" />
          Check My Resume
        </button>
      </div>
    );
  }

  const gradeBadgeStyle: Record<ResumeSuggestionReport['overall_grade'], string> = {
    Excellent: 'border-emerald-200 bg-emerald-50 text-emerald-800 dark:border-emerald-800 dark:bg-emerald-950/60 dark:text-emerald-300',
    Strong: 'border-neutral-300 bg-neutral-100 text-neutral-900 dark:border-neutral-700 dark:bg-neutral-800 dark:text-neutral-100',
    Good: 'border-amber-200 bg-amber-50 text-amber-800 dark:border-amber-800 dark:bg-amber-950/60 dark:text-amber-300',
    'Needs Work': 'border-rose-200 bg-rose-50 text-rose-800 dark:border-rose-800 dark:bg-rose-950/60 dark:text-rose-300',
  };

  return (
    <div className="space-y-4">
      {/* 1. Simple Score & Summary */}
      <div className="rounded-2xl border border-neutral-200 bg-white p-5 shadow-sm dark:border-neutral-800 dark:bg-neutral-900">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div className="flex items-center gap-4">
            <div className="flex h-16 w-16 shrink-0 flex-col items-center justify-center rounded-2xl border border-neutral-200 bg-neutral-50 dark:border-neutral-800 dark:bg-neutral-950">
              <span className="font-mono text-xl font-bold text-neutral-900 dark:text-white">
                {Math.round(report.overall_ats_score)}
              </span>
              <span className="text-[10px] text-neutral-500 dark:text-neutral-400">/ 100</span>
            </div>

            <div>
              <div className="flex items-center gap-2">
                <h2 className="text-base font-bold text-neutral-900 dark:text-white">
                  Resume Check: {report.candidate_name}
                </h2>
                <span
                  className={`rounded-full border px-2.5 py-0.5 text-[11px] font-semibold ${gradeBadgeStyle[report.overall_grade]}`}
                >
                  {report.overall_grade}
                </span>
              </div>
              <p className="mt-1 max-w-2xl text-xs leading-relaxed text-neutral-600 dark:text-neutral-300">
                {report.executive_summary}
              </p>
            </div>
          </div>

          <button
            type="button"
            disabled={loading}
            onClick={() => onGenerate({ regenerate: true })}
            className="no-print inline-flex items-center gap-1.5 rounded-xl border border-neutral-300 bg-white px-3 py-1.5 text-xs font-medium text-neutral-800 transition hover:border-neutral-400 hover:bg-neutral-50 disabled:opacity-50 dark:border-neutral-700 dark:bg-neutral-950 dark:text-neutral-200 dark:hover:border-neutral-600 dark:hover:bg-neutral-800"
          >
            <RefreshCw className={`h-3.5 w-3.5 ${loading ? 'animate-spin' : ''}`} />
            Refresh
          </button>
        </div>

        {error && (
          <div className="mt-3 rounded-xl border border-rose-200 bg-rose-50 px-3 py-2 text-xs text-rose-700 dark:border-rose-800 dark:bg-rose-950/60 dark:text-rose-200">
            {error}
          </div>
        )}
      </div>

      {/* 2. At a Glance: What's Good & What to Fix */}
      <div className="grid gap-4 md:grid-cols-2">
        <div className="rounded-2xl border border-neutral-200 bg-white p-5 shadow-sm dark:border-neutral-800 dark:bg-neutral-900">
          <h3 className="mb-2.5 text-sm font-semibold text-emerald-700 dark:text-emerald-400">
            What&apos;s Good
          </h3>
          <ul className="space-y-2 text-xs text-neutral-700 dark:text-neutral-200">
            {report.top_strengths.slice(0, 4).map((item, idx) => (
              <li key={idx} className="flex items-start gap-2">
                <CheckCircle2 className="mt-0.5 h-3.5 w-3.5 shrink-0 text-emerald-600 dark:text-emerald-400" />
                <span>{item}</span>
              </li>
            ))}
          </ul>
        </div>

        <div className="rounded-2xl border border-neutral-200 bg-white p-5 shadow-sm dark:border-neutral-800 dark:bg-neutral-900">
          <h3 className="mb-2.5 text-sm font-semibold text-amber-700 dark:text-amber-400">
            What to Fix
          </h3>
          <ul className="space-y-2 text-xs text-neutral-700 dark:text-neutral-200">
            {report.critical_improvements.slice(0, 4).map((item, idx) => (
              <li key={idx} className="flex items-start gap-2">
                <AlertCircle className="mt-0.5 h-3.5 w-3.5 shrink-0 text-amber-600 dark:text-amber-400" />
                <span>{item}</span>
              </li>
            ))}
          </ul>
        </div>
      </div>

      {/* 3. Copy-Ready Summary Upgrade */}
      <div className="rounded-2xl border border-neutral-200 bg-white p-5 shadow-sm dark:border-neutral-800 dark:bg-neutral-900">
        <div className="mb-2.5 flex items-center justify-between gap-2">
          <h3 className="text-sm font-semibold text-neutral-900 dark:text-white">
            Better Summary (Ready to Copy)
          </h3>
          <button
            type="button"
            onClick={() =>
              handleCopy(
                'summary',
                `${report.suggested_headline}\n\n${report.suggested_summary}`
              )
            }
            className="inline-flex items-center gap-1.5 rounded-lg border border-neutral-300 bg-white px-2.5 py-1 text-xs font-medium text-neutral-700 hover:border-neutral-400 hover:bg-neutral-50 dark:border-neutral-700 dark:bg-neutral-950 dark:text-neutral-200 dark:hover:border-neutral-600"
          >
            {copiedKey === 'summary' ? (
              <>
                <Check className="h-3.5 w-3.5 text-emerald-600 dark:text-emerald-400" />
                Copied
              </>
            ) : (
              <>
                <Copy className="h-3.5 w-3.5" />
                Copy
              </>
            )}
          </button>
        </div>

        <p className="text-xs font-semibold text-emerald-700 dark:text-emerald-400">
          {report.suggested_headline}
        </p>
        <p className="mt-1.5 text-xs leading-relaxed text-neutral-700 dark:text-neutral-200">
          {report.suggested_summary}
        </p>
      </div>

      {/* 4. Quick Bullet Upgrades */}
      {report.bullet_rewrites.length > 0 && (
        <div className="rounded-2xl border border-neutral-200 bg-white p-5 shadow-sm dark:border-neutral-800 dark:bg-neutral-900">
          <h3 className="mb-3 text-sm font-semibold text-neutral-900 dark:text-white">
            Stronger Bullet Points
          </h3>
          <div className="space-y-3">
            {report.bullet_rewrites.slice(0, 3).map((item, idx) => (
              <div
                key={idx}
                className="rounded-xl border border-neutral-200 bg-neutral-50 p-3.5 dark:border-neutral-800 dark:bg-neutral-950"
              >
                <div className="mb-2 flex items-center justify-between gap-2">
                  <span className="text-[11px] font-medium text-neutral-500 dark:text-neutral-400">
                    {item.experience_title}
                    {item.company ? ` • ${item.company}` : ''}
                  </span>
                  <button
                    type="button"
                    onClick={() => handleCopy(`bullet_${idx}`, item.suggested_bullet)}
                    className="inline-flex items-center gap-1 rounded-md border border-neutral-300 bg-white px-2 py-0.5 text-[11px] text-neutral-700 hover:border-neutral-400 dark:border-neutral-700 dark:bg-neutral-900 dark:text-neutral-300 dark:hover:border-neutral-500"
                  >
                    {copiedKey === `bullet_${idx}` ? (
                      <>
                        <Check className="h-3 w-3 text-emerald-600 dark:text-emerald-400" />
                        Copied
                      </>
                    ) : (
                      <>
                        <Copy className="h-3 w-3" />
                        Copy
                      </>
                    )}
                  </button>
                </div>

                <p className="text-xs text-neutral-500 line-through dark:text-neutral-400">
                  {item.original_bullet}
                </p>
                <p className="mt-1.5 text-xs font-medium text-emerald-800 dark:text-emerald-300">
                  → {item.suggested_bullet}
                </p>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
};
