import React, { useEffect, useState } from 'react';
import {
  LayoutDashboard,
  Layers,
  GraduationCap,
  Rocket,
  MessageSquareCode,
  FileCheck2,
  UserCircle2,
  CheckCircle2,
  AlertCircle,
  Briefcase,
  Sparkles,
  Loader2,
  Wand2,
  RefreshCw,
} from 'lucide-react';
import type {
  CareerCopilotBundle,
  MatchAnalysisResult,
  ParsedResume,
  ResumeSuggestionReport,
} from '../types';
import { ScoreGauge } from './ScoreGauge';
import { SkillGapMatrix } from './SkillGapMatrix';
import { LearningRoadmap } from './LearningRoadmap';
import { JobStrategyPanel } from './JobStrategyPanel';
import { InterviewPrepPanel } from './InterviewPrepPanel';
import { TailoredResumePanel } from './TailoredResumePanel';
import { ResumeProfile } from './ResumeProfile';
import { ResumeSuggestionsPanel } from './ResumeSuggestionsPanel';

export type DashboardTab =
  | 'overview'
  | 'skills'
  | 'roadmap'
  | 'strategy'
  | 'interview'
  | 'tailored_resume'
  | 'ai_suggestions'
  | 'profile';

interface MatchDashboardProps {
  result: MatchAnalysisResult | null;
  resume: ParsedResume | null;
  resumeSuggestions: ResumeSuggestionReport | null;
  suggestionsLoading: boolean;
  suggestionsError: string | null;
  copilot: CareerCopilotBundle | null;
  copilotLoading: boolean;
  copilotError: string | null;
  activeTab: DashboardTab;
  onTabChange: (tab: DashboardTab) => void;
  matchRefreshing?: boolean;
  onRefreshMatch?: () => void;
  onGenerateSuggestions: (options?: { regenerate?: boolean; targetRoleHint?: string }) => void;
  onGenerateCopilot: (regenerate?: boolean) => void;
}

export const MatchDashboard: React.FC<MatchDashboardProps> = ({
  result,
  resume,
  resumeSuggestions,
  suggestionsLoading,
  suggestionsError,
  copilot,
  copilotLoading,
  copilotError,
  activeTab,
  onTabChange,
  matchRefreshing = false,
  onRefreshMatch,
  onGenerateSuggestions,
  onGenerateCopilot,
}) => {
  const [simulatedSkills, setSimulatedSkills] = useState<string[]>([]);

  useEffect(() => {
    setSimulatedSkills([]);
  }, [result?.id]);

  const toggleSimSkill = (skill: string) => {
    setSimulatedSkills((prev) =>
      prev.includes(skill) ? prev.filter((s) => s !== skill) : [...prev, skill]
    );
  };

  if (
    !result &&
    !((activeTab === 'profile' || activeTab === 'ai_suggestions') && resume)
  ) {
    return null;
  }

  const simulatedBoost = result
    ? result.learning_roadmap
        .filter((item) => simulatedSkills.includes(item.skill))
        .reduce((acc, item) => acc + item.estimated_score_boost, 0)
    : 0;
  const projectedScore = result
    ? Math.min(99, result.scores.overall_score + simulatedBoost)
    : undefined;

  const tabs: Array<{
    id: DashboardTab;
    label: string;
    icon: React.ReactNode;
    disabled?: boolean;
  }> = [
    {
      id: 'overview',
      label: 'Overview',
      icon: <LayoutDashboard className="h-3.5 w-3.5" />,
      disabled: !result,
    },
    {
      id: 'skills',
      label: 'Skill Gap Matrix',
      icon: <Layers className="h-3.5 w-3.5" />,
      disabled: !result,
    },
    {
      id: 'roadmap',
      label: `Learning Roadmap${
        result ? ` (${result.learning_roadmap.length})` : ''
      }`,
      icon: <GraduationCap className="h-3.5 w-3.5" />,
      disabled: !result,
    },
    {
      id: 'strategy',
      label: 'Job Strategy',
      icon: <Rocket className="h-3.5 w-3.5" />,
      disabled: !result,
    },
    {
      id: 'interview',
      label: 'Interview Prep',
      icon: <MessageSquareCode className="h-3.5 w-3.5" />,
      disabled: !result,
    },
    {
      id: 'tailored_resume',
      label: 'Tailored Resume',
      icon: <FileCheck2 className="h-3.5 w-3.5" />,
      disabled: !result,
    },
    {
      id: 'ai_suggestions',
      label: 'Resume Suggestions',
      icon: <Wand2 className="h-3.5 w-3.5" />,
      disabled: !resume,
    },
    {
      id: 'profile',
      label: 'Parsed Resume',
      icon: <UserCircle2 className="h-3.5 w-3.5" />,
      disabled: !resume,
    },
  ];

  return (
    <section className="space-y-5">
      {/* Tab Bar */}
      <div className="no-print flex flex-wrap gap-1.5 rounded-2xl border border-neutral-200 bg-white p-1.5 shadow-2xs dark:border-neutral-800 dark:bg-neutral-900">
        {tabs.map((tab) => (
          <button
            key={tab.id}
            type="button"
            disabled={tab.disabled}
            onClick={() => onTabChange(tab.id)}
            className={`inline-flex items-center gap-1.5 rounded-xl px-3.5 py-2 text-xs font-medium transition ${
              activeTab === tab.id
                ? 'bg-neutral-900 text-white shadow-xs dark:bg-white dark:text-neutral-900'
                : 'text-neutral-600 hover:bg-neutral-100 hover:text-neutral-900 disabled:cursor-not-allowed disabled:opacity-40 dark:text-neutral-400 dark:hover:bg-neutral-800 dark:hover:text-white'
            }`}
          >
            {tab.icon}
            <span>{tab.label}</span>
          </button>
        ))}
      </div>

      {/* Overview Tab */}
      {activeTab === 'overview' && result && (
        <div className="space-y-5">
          {/* Hero Card */}
          <div className="grid gap-6 rounded-2xl border border-neutral-200 bg-white p-6 shadow-sm dark:border-neutral-800 dark:bg-neutral-900 lg:grid-cols-[220px_1fr]">
            <div className="flex items-center justify-center border-b border-neutral-200 pb-5 dark:border-neutral-800 lg:border-b-0 lg:border-r lg:pb-0 lg:pr-6">
              <ScoreGauge
                score={result.scores.overall_score}
                projectedScore={projectedScore}
                fitTier={result.scores.fit_tier}
              />
            </div>

            <div className="flex flex-col justify-between space-y-4">
              <div>
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div>
                    <p className="text-xs font-medium uppercase tracking-wider text-emerald-700 dark:text-emerald-400">
                      Match Report •{' '}
                      {result.model_used
                        ? result.model_used
                        : result.engine_mode === 'gemini'
                        ? 'Gemini AI'
                        : 'Local NLP'}
                    </p>
                    <h2 className="mt-0.5 text-xl font-bold text-neutral-900 dark:text-white">
                      {result.candidate_name}{' '}
                      <span className="font-normal text-neutral-500 dark:text-neutral-400">for</span>{' '}
                      {result.job_title}
                    </h2>
                    <p className="text-xs text-neutral-500 dark:text-neutral-400">{result.company}</p>
                  </div>
                  {onRefreshMatch && (
                    <button
                      type="button"
                      disabled={matchRefreshing}
                      onClick={onRefreshMatch}
                      className="no-print inline-flex items-center gap-1.5 rounded-xl border border-neutral-300 bg-white px-3 py-1.5 text-xs font-medium text-neutral-800 transition hover:border-neutral-400 hover:bg-neutral-50 disabled:opacity-50 dark:border-neutral-700 dark:bg-neutral-950 dark:text-neutral-200 dark:hover:border-neutral-600 dark:hover:bg-neutral-800"
                    >
                      <RefreshCw className={`h-3.5 w-3.5 ${matchRefreshing ? 'animate-spin' : ''}`} />
                      Refresh
                    </button>
                  )}
                </div>
                <p className="mt-3 text-sm leading-relaxed text-neutral-700 dark:text-neutral-300">
                  {result.scores.summary_verdict}
                </p>
              </div>

              {/* KPI Strip */}
              <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
                <div className="rounded-xl border border-neutral-200 bg-neutral-50 p-3 dark:border-neutral-800 dark:bg-neutral-950">
                  <p className="text-[11px] text-neutral-500 dark:text-neutral-400">Matched Skills</p>
                  <p className="mt-1 flex items-center gap-1.5 font-mono text-lg font-bold text-emerald-700 dark:text-emerald-400">
                    <CheckCircle2 className="h-4 w-4" />
                    {result.skill_gap.matched_required.length +
                      result.skill_gap.matched_preferred.length}
                  </p>
                </div>
                <div className="rounded-xl border border-neutral-200 bg-neutral-50 p-3 dark:border-neutral-800 dark:bg-neutral-950">
                  <p className="text-[11px] text-neutral-500 dark:text-neutral-400">Missing Skills</p>
                  <p className="mt-1 flex items-center gap-1.5 font-mono text-lg font-bold text-rose-700 dark:text-rose-400">
                    <AlertCircle className="h-4 w-4" />
                    {result.skill_gap.missing_required.length +
                      result.skill_gap.missing_preferred.length}
                  </p>
                </div>
                <div className="rounded-xl border border-neutral-200 bg-neutral-50 p-3 dark:border-neutral-800 dark:bg-neutral-950">
                  <p className="text-[11px] text-neutral-500 dark:text-neutral-400">Required Coverage</p>
                  <p className="mt-1 font-mono text-lg font-bold text-neutral-900 dark:text-white">
                    {result.skill_gap.required_coverage_pct.toFixed(0)}%
                  </p>
                </div>
                <div className="rounded-xl border border-neutral-200 bg-neutral-50 p-3 dark:border-neutral-800 dark:bg-neutral-950">
                  <p className="text-[11px] text-neutral-500 dark:text-neutral-400">Skills To Learn</p>
                  <p className="mt-1 flex items-center gap-1.5 font-mono text-lg font-bold text-amber-700 dark:text-amber-400">
                    <Sparkles className="h-4 w-4" />
                    {result.learning_roadmap.length}
                  </p>
                </div>
              </div>
            </div>
          </div>

          {/* Extracted JD Summary */}
          <div className="flex flex-col justify-between rounded-2xl border border-neutral-200 bg-white p-5 shadow-sm dark:border-neutral-800 dark:bg-neutral-900">
              <div>
                <h3 className="mb-3 flex items-center gap-2 text-sm font-semibold text-neutral-900 dark:text-white">
                  <Briefcase className="h-4 w-4 text-neutral-700 dark:text-neutral-300" />
                  Extracted Job Requirements
                </h3>
                <div className="space-y-3 text-xs">
                  <div className="flex flex-wrap gap-2">
                    <span className="rounded-lg border border-neutral-200 bg-neutral-100 px-2.5 py-1 text-neutral-800 dark:border-neutral-700 dark:bg-neutral-800 dark:text-neutral-200">
                      Seniority: {result.parsed_jd.seniority_level}
                    </span>
                    <span className="rounded-lg border border-neutral-200 bg-neutral-100 px-2.5 py-1 text-neutral-800 dark:border-neutral-700 dark:bg-neutral-800 dark:text-neutral-200">
                      Min Exp:{' '}
                      {result.parsed_jd.min_experience_years
                        ? `${result.parsed_jd.min_experience_years}+ yrs`
                        : 'Not specified'}
                    </span>
                  </div>

                  {result.parsed_jd.required_skills.length > 0 && (
                    <div>
                      <p className="mb-1.5 text-[11px] font-semibold uppercase tracking-wider text-neutral-500 dark:text-neutral-400">
                        Required Skills
                      </p>
                      <div className="flex flex-wrap gap-1.5">
                        {result.parsed_jd.required_skills.map((skill) => {
                          const matched = result.skill_gap.matched_required.includes(skill);
                          return (
                            <span
                              key={skill}
                              className={`rounded-md border px-2 py-0.5 text-[11px] font-medium ${
                                matched
                                  ? 'border-emerald-200 bg-emerald-50 text-emerald-800 dark:border-emerald-800 dark:bg-emerald-950/60 dark:text-emerald-300'
                                  : 'border-rose-200 bg-rose-50 text-rose-800 dark:border-rose-800 dark:bg-rose-950/60 dark:text-rose-300'
                              }`}
                            >
                              {skill}
                            </span>
                          );
                        })}
                      </div>
                    </div>
                  )}

                  {result.parsed_jd.responsibilities.length > 0 && (
                    <div>
                      <p className="mb-1 text-[11px] font-semibold uppercase tracking-wider text-neutral-500 dark:text-neutral-400">
                        Key Responsibilities
                      </p>
                      <ul className="list-disc space-y-1 pl-4 text-neutral-700 dark:text-neutral-300">
                        {result.parsed_jd.responsibilities.slice(0, 4).map((r, i) => (
                          <li key={i}>{r}</li>
                        ))}
                      </ul>
                    </div>
                  )}
                </div>
              </div>

              <div className="mt-4 flex flex-wrap gap-2 pt-2">
                <button
                  type="button"
                  onClick={() => onTabChange('skills')}
                  className="rounded-xl border border-neutral-300 bg-white px-3 py-1.5 text-xs font-medium text-neutral-800 hover:border-neutral-400 hover:bg-neutral-50 dark:border-neutral-700 dark:bg-neutral-950 dark:text-neutral-200 dark:hover:border-neutral-600 dark:hover:bg-neutral-800"
                >
                  Inspect Skill Gap Matrix →
                </button>
                <button
                  type="button"
                  onClick={() => onTabChange('roadmap')}
                  className="rounded-xl border border-neutral-300 bg-white px-3 py-1.5 text-xs font-medium text-neutral-800 hover:border-neutral-400 hover:bg-neutral-50 dark:border-neutral-700 dark:bg-neutral-950 dark:text-neutral-200 dark:hover:border-neutral-600 dark:hover:bg-neutral-800"
                >
                  View Learning Roadmap →
                </button>
                <button
                  type="button"
                  onClick={() => onTabChange('strategy')}
                  className="rounded-xl border border-neutral-300 bg-white px-3 py-1.5 text-xs font-medium text-neutral-800 hover:border-neutral-400 hover:bg-neutral-50 dark:border-neutral-700 dark:bg-neutral-950 dark:text-neutral-200 dark:hover:border-neutral-600 dark:hover:bg-neutral-800"
                >
                  Job-Landing Strategy →
                </button>
                <button
                  type="button"
                  onClick={() => onTabChange('interview')}
                  className="rounded-xl border border-emerald-200 bg-emerald-50 px-3 py-1.5 text-xs font-medium text-emerald-800 hover:bg-emerald-100 dark:border-emerald-800 dark:bg-emerald-950/60 dark:text-emerald-300 dark:hover:bg-emerald-900/60"
                >
                  Interview Q&amp;A →
                </button>
                <button
                  type="button"
                  onClick={() => onTabChange('tailored_resume')}
                  className="rounded-xl bg-neutral-900 px-3 py-1.5 text-xs font-medium text-white hover:bg-neutral-800 dark:bg-white dark:text-neutral-900 dark:hover:bg-neutral-200"
                >
                  Build Tailored Resume →
                </button>
            </div>
          </div>
        </div>
      )}

      {activeTab === 'skills' && result && (
        <SkillGapMatrix gap={result.skill_gap} />
      )}

      {activeTab === 'roadmap' && result && (
        <LearningRoadmap
          roadmap={result.learning_roadmap}
          tips={result.resume_tips}
          baseScore={result.scores.overall_score}
          simulatedSkills={simulatedSkills}
          onToggleSimulatedSkill={toggleSimSkill}
          onSelectAllSimulated={() =>
            setSimulatedSkills(result.learning_roadmap.map((r) => r.skill))
          }
          onClearSimulated={() => setSimulatedSkills([])}
        />
      )}

      {(activeTab === 'strategy' ||
        activeTab === 'interview' ||
        activeTab === 'tailored_resume') &&
        result && (
          <>
            {copilotLoading && !copilot && (
              <div className="flex flex-col items-center justify-center rounded-2xl border border-neutral-200 bg-white p-12 text-center shadow-sm dark:border-neutral-800 dark:bg-neutral-900">
                <Loader2 className="mb-3 h-8 w-8 animate-spin text-neutral-900 dark:text-white" />
                <p className="text-sm font-semibold text-neutral-900 dark:text-white">
                  Building Personalized Career Copilot...
                </p>
                <p className="mt-1 text-xs text-neutral-500 dark:text-neutral-400">
                  Generating your job-landing playbook, tailored interview Q&amp;A, and ATS-optimized resume.
                </p>
              </div>
            )}

            {copilotError && (
              <div className="rounded-2xl border border-rose-200 bg-rose-50 p-4 text-xs text-rose-700 dark:border-rose-800 dark:bg-rose-950/60 dark:text-rose-200">
                <p>{copilotError}</p>
                <button
                  type="button"
                  onClick={() => onGenerateCopilot(true)}
                  className="mt-2 rounded-lg bg-rose-100 px-3 py-1 font-medium text-rose-900 hover:bg-rose-200 dark:bg-rose-900/60 dark:text-rose-100 dark:hover:bg-rose-900"
                >
                  Retry Generation
                </button>
              </div>
            )}

            {copilot && activeTab === 'strategy' && (
              <JobStrategyPanel
                strategy={copilot.job_landing_strategy}
                engineMode={copilot.engine_mode}
                modelUsed={copilot.model_used}
                regenerating={copilotLoading}
                onRegenerate={() => onGenerateCopilot(true)}
              />
            )}

            {copilot && activeTab === 'interview' && (
              <InterviewPrepPanel
                questions={copilot.interview_questions}
                regenerating={copilotLoading}
                onRegenerate={() => onGenerateCopilot(true)}
              />
            )}

            {copilot && activeTab === 'tailored_resume' && (
              <TailoredResumePanel
                doc={copilot.tailored_resume}
                baseScore={result.scores.overall_score}
              />
            )}
          </>
        )}

      {activeTab === 'ai_suggestions' && resume && (
        <ResumeSuggestionsPanel
          resume={resume}
          report={resumeSuggestions}
          loading={suggestionsLoading}
          error={suggestionsError}
          onGenerate={onGenerateSuggestions}
        />
      )}

      {activeTab === 'profile' && resume && (
        <ResumeProfile
          resume={resume}
          onOpenSuggestions={() => onTabChange('ai_suggestions')}
        />
      )}
    </section>
  );
};
