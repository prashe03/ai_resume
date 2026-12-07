import React from 'react';
import {
  GraduationCap,
  Clock,
  TrendingUp,
  Lightbulb,
  BookOpen,
  CheckSquare,
  Square,
  Sparkles,
} from 'lucide-react';
import type { ResumeOptimizationTip, SkillLearningSuggestion } from '../types';

interface LearningRoadmapProps {
  roadmap: SkillLearningSuggestion[];
  tips: ResumeOptimizationTip[];
  baseScore: number;
  simulatedSkills: string[];
  onToggleSimulatedSkill: (skill: string) => void;
  onSelectAllSimulated: () => void;
  onClearSimulated: () => void;
}

export const LearningRoadmap: React.FC<LearningRoadmapProps> = ({
  roadmap,
  tips,
  baseScore,
  simulatedSkills,
  onToggleSimulatedSkill,
  onSelectAllSimulated,
  onClearSimulated,
}) => {
  const totalSimulatedBoost = roadmap
    .filter((item) => simulatedSkills.includes(item.skill))
    .reduce((acc, item) => acc + item.estimated_score_boost, 0);

  const projectedScore = Math.min(99, baseScore + totalSimulatedBoost);

  const priorityBadge = (priority: SkillLearningSuggestion['priority']) => {
    if (priority === 'Critical') {
      return 'border-rose-200 bg-rose-50 text-rose-700 dark:border-rose-800 dark:bg-rose-950/60 dark:text-rose-300';
    }
    if (priority === 'High') {
      return 'border-amber-200 bg-amber-50 text-amber-800 dark:border-amber-800 dark:bg-amber-950/60 dark:text-amber-300';
    }
    return 'border-neutral-300 bg-neutral-100 text-neutral-800 dark:border-neutral-700 dark:bg-neutral-800 dark:text-neutral-200';
  };

  return (
    <div className="space-y-6">
      {/* Interactive Score Simulator Banner */}
      {roadmap.length > 0 && (
        <div className="rounded-2xl border border-neutral-200 bg-white p-5 shadow-sm dark:border-neutral-800 dark:bg-neutral-900">
          <div className="flex flex-wrap items-center justify-between gap-4">
            <div>
              <h3 className="flex items-center gap-2 text-sm font-semibold text-neutral-900 dark:text-white">
                <TrendingUp className="h-4 w-4 text-emerald-600 dark:text-emerald-400" />
                Interactive Upskilling Score Simulator
              </h3>
              <p className="mt-1 text-xs text-neutral-600 dark:text-neutral-300">
                Toggle missing skills below to project how learning them raises your resume-to-job match score.
              </p>
            </div>

            <div className="flex items-center gap-4">
              <div className="text-right">
                <p className="text-[11px] uppercase tracking-wider text-neutral-500 dark:text-neutral-400">
                  Current → Projected
                </p>
                <p className="font-mono text-xl font-bold text-neutral-900 dark:text-white">
                  {Math.round(baseScore)}%{' '}
                  <span className="text-emerald-700 dark:text-emerald-400">→ {Math.round(projectedScore)}%</span>
                </p>
              </div>
              <div className="flex gap-1.5">
                <button
                  type="button"
                  onClick={onSelectAllSimulated}
                  className="rounded-lg bg-neutral-900 px-2.5 py-1.5 text-xs font-medium text-white hover:bg-neutral-800 dark:bg-white dark:text-neutral-900 dark:hover:bg-neutral-200"
                >
                  Select All
                </button>
                <button
                  type="button"
                  onClick={onClearSimulated}
                  className="rounded-lg border border-neutral-300 bg-white px-2.5 py-1.5 text-xs font-medium text-neutral-700 hover:bg-neutral-50 dark:border-neutral-700 dark:bg-neutral-950 dark:text-neutral-300 dark:hover:bg-neutral-800"
                >
                  Reset
                </button>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Skills to Learn Roadmap */}
      <div className="space-y-3">
        <div className="flex items-center justify-between">
          <h3 className="flex items-center gap-2 text-sm font-semibold text-neutral-900 dark:text-white">
            <GraduationCap className="h-4 w-4 text-neutral-700 dark:text-neutral-300" />
            Recommended Skills to Learn ({roadmap.length})
          </h3>
        </div>

        {roadmap.length === 0 ? (
          <div className="rounded-2xl border border-emerald-200 bg-emerald-50/70 p-6 text-center dark:border-emerald-800/60 dark:bg-emerald-950/30">
            <Sparkles className="mx-auto mb-2 h-6 w-6 text-emerald-600 dark:text-emerald-400" />
            <p className="text-sm font-semibold text-neutral-900 dark:text-white">
              Zero Skill Gaps Detected!
            </p>
            <p className="mt-1 text-xs text-neutral-600 dark:text-neutral-400">
              Your resume already covers all extracted required and preferred skills for this role. Focus on quantifying impact in your resume bullets below.
            </p>
          </div>
        ) : (
          <div className="grid gap-4 md:grid-cols-2">
            {roadmap.map((item) => {
              const checked = simulatedSkills.includes(item.skill);
              return (
                <div
                  key={item.skill}
                  className={`flex flex-col justify-between rounded-2xl border p-5 shadow-sm transition ${
                    checked
                      ? 'border-emerald-300 bg-emerald-50/40 dark:border-emerald-700 dark:bg-emerald-950/30'
                      : 'border-neutral-200 bg-white dark:border-neutral-800 dark:bg-neutral-900'
                  }`}
                >
                  <div>
                    <div className="mb-2.5 flex items-start justify-between gap-2">
                      <div>
                        <div className="flex items-center gap-2">
                          <h4 className="text-base font-semibold text-neutral-900 dark:text-white">
                            {item.skill}
                          </h4>
                          <span
                            className={`rounded-full border px-2 py-0.5 text-[10px] font-semibold ${priorityBadge(
                              item.priority
                            )}`}
                          >
                            {item.priority}
                          </span>
                        </div>
                        <p className="mt-0.5 text-[11px] text-neutral-500 dark:text-neutral-400">
                          {item.category} •{' '}
                          {item.is_required_by_jd ? 'Required by JD' : 'Preferred by JD'}
                        </p>
                      </div>

                      <button
                        type="button"
                        onClick={() => onToggleSimulatedSkill(item.skill)}
                        className={`inline-flex items-center gap-1 rounded-lg border px-2.5 py-1 text-xs font-medium transition ${
                          checked
                            ? 'border-emerald-300 bg-emerald-100 text-emerald-900 dark:border-emerald-700 dark:bg-emerald-900/60 dark:text-emerald-200'
                            : 'border-neutral-300 bg-white text-neutral-700 hover:border-neutral-400 dark:border-neutral-700 dark:bg-neutral-950 dark:text-neutral-300 dark:hover:border-neutral-600'
                        }`}
                        title="Include in projected match score"
                      >
                        {checked ? (
                          <CheckSquare className="h-3.5 w-3.5" />
                        ) : (
                          <Square className="h-3.5 w-3.5" />
                        )}
                        +{item.estimated_score_boost.toFixed(1)}%
                      </button>
                    </div>

                    <p className="text-xs leading-relaxed text-neutral-700 dark:text-neutral-300">
                      {item.why_it_matters}
                    </p>

                    <div className="mt-3 space-y-1.5">
                      <p className="flex items-center gap-1.5 text-[11px] font-semibold uppercase tracking-wider text-neutral-500 dark:text-neutral-400">
                        <BookOpen className="h-3 w-3 text-neutral-600 dark:text-neutral-400" />
                        Key Focus Topics
                      </p>
                      <ul className="list-disc space-y-1 pl-4 text-xs text-neutral-700 dark:text-neutral-300">
                        {item.learning_topics.map((topic) => (
                          <li key={topic}>{topic}</li>
                        ))}
                      </ul>
                    </div>
                  </div>

                  <div className="mt-4 rounded-xl border border-neutral-200 bg-neutral-50 p-3 dark:border-neutral-800 dark:bg-neutral-950">
                    <div className="mb-1 flex items-center justify-between text-[11px]">
                      <span className="font-semibold text-neutral-900 dark:text-white">
                        Portfolio Project Idea
                      </span>
                      <span className="inline-flex items-center gap-1 text-neutral-500 dark:text-neutral-400">
                        <Clock className="h-3 w-3" />~{item.estimated_weeks} wks
                      </span>
                    </div>
                    <p className="text-xs text-neutral-700 dark:text-neutral-300">{item.project_idea}</p>
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </div>

      {/* Resume Tailoring Tips */}
      {tips.length > 0 && (
        <div className="rounded-2xl border border-neutral-200 bg-white p-5 shadow-sm dark:border-neutral-800 dark:bg-neutral-900">
          <h3 className="mb-3 flex items-center gap-2 text-sm font-semibold text-neutral-900 dark:text-white">
            <Lightbulb className="h-4 w-4 text-amber-600 dark:text-amber-400" />
            Resume Tailoring &amp; Optimization Tips
          </h3>
          <div className="grid gap-3 md:grid-cols-2">
            {tips.map((tip, idx) => (
              <div
                key={`${tip.area}-${idx}`}
                className="rounded-xl border border-neutral-200 bg-neutral-50 p-3.5 dark:border-neutral-800 dark:bg-neutral-950"
              >
                <div className="mb-1 flex items-center justify-between gap-2">
                  <span className="text-xs font-semibold text-neutral-900 dark:text-white">{tip.area}</span>
                  <span
                    className={`rounded-full px-2 py-0.5 text-[10px] font-semibold ${
                      tip.impact === 'High'
                        ? 'bg-emerald-100 text-emerald-800 dark:bg-emerald-950/70 dark:text-emerald-300'
                        : 'bg-neutral-200 text-neutral-700 dark:bg-neutral-800 dark:text-neutral-300'
                    }`}
                  >
                    {tip.impact} Impact
                  </span>
                </div>
                <p className="text-xs leading-relaxed text-neutral-700 dark:text-neutral-300">{tip.suggestion}</p>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
};
