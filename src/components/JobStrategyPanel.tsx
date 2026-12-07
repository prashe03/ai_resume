import React, { useState } from 'react';
import {
  Rocket,
  CheckCircle2,
  Copy,
  Check,
  Calendar,
  Mail,
  ShieldCheck,
  Sparkles,
  RefreshCw,
} from 'lucide-react';
import type { JobLandingStrategy } from '../types';

interface JobStrategyPanelProps {
  strategy: JobLandingStrategy;
  engineMode: string;
  modelUsed?: string | null;
  regenerating: boolean;
  onRegenerate: () => void;
}

export const JobStrategyPanel: React.FC<JobStrategyPanelProps> = ({
  strategy,
  engineMode,
  modelUsed,
  regenerating,
  onRegenerate,
}) => {
  const [completedTasks, setCompletedTasks] = useState<string[]>([]);
  const [copiedIdx, setCopiedIdx] = useState<number | null>(null);

  const toggleTask = (taskId: string) => {
    setCompletedTasks((prev) =>
      prev.includes(taskId) ? prev.filter((id) => id !== taskId) : [...prev, taskId]
    );
  };

  const handleCopy = async (text: string, idx: number) => {
    try {
      await navigator.clipboard.writeText(text);
      setCopiedIdx(idx);
      setTimeout(() => setCopiedIdx(null), 1800);
    } catch {
      // clipboard fallback not needed
    }
  };

  const totalTasks = strategy.weekly_action_plan.reduce(
    (sum, w) => sum + w.tasks.length,
    0
  );

  return (
    <div className="space-y-6">
      {/* Verdict Banner */}
      <div className="rounded-2xl border border-neutral-200 bg-white p-6 shadow-sm dark:border-neutral-800 dark:bg-neutral-900">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div className="max-w-3xl space-y-2">
            <div className="flex items-center gap-2">
              <Rocket className="h-4 w-4 text-neutral-900 dark:text-white" />
              <span className="text-xs font-semibold uppercase tracking-wider text-neutral-600 dark:text-neutral-400">
                High-Impact Job-Landing Playbook •{' '}
                {modelUsed
                  ? modelUsed
                  : engineMode === 'gemini'
                  ? 'Gemini AI'
                  : 'Local Strategy Engine'}
              </span>
            </div>
            <p className="text-sm font-medium leading-relaxed text-neutral-900 dark:text-white">
              {strategy.readiness_verdict}
            </p>
            <p className="flex items-start gap-2 text-xs leading-relaxed text-neutral-600 dark:text-neutral-400">
              <ShieldCheck className="mt-0.5 h-3.5 w-3.5 shrink-0 text-emerald-600 dark:text-emerald-400" />
              <span>{strategy.win_probability_note}</span>
            </p>
          </div>

          <button
            type="button"
            disabled={regenerating}
            onClick={onRegenerate}
            className="inline-flex items-center gap-1.5 rounded-xl border border-neutral-300 bg-white px-3 py-2 text-xs font-medium text-neutral-800 hover:border-neutral-400 hover:bg-neutral-50 disabled:opacity-50 dark:border-neutral-700 dark:bg-neutral-950 dark:text-neutral-200 dark:hover:border-neutral-600 dark:hover:bg-neutral-800"
          >
            <RefreshCw className={`h-3.5 w-3.5 ${regenerating ? 'animate-spin' : ''}`} />
            Regenerate Playbook
          </button>
        </div>

        {strategy.key_differentiators.length > 0 && (
          <div className="mt-4 flex flex-wrap gap-2 border-t border-neutral-200 pt-4 dark:border-neutral-800">
            {strategy.key_differentiators.map((diff) => (
              <span
                key={diff}
                className="inline-flex items-center gap-1.5 rounded-lg border border-emerald-200 bg-emerald-50 px-2.5 py-1 text-xs text-emerald-800 dark:border-emerald-800 dark:bg-emerald-950/60 dark:text-emerald-200"
              >
                <Sparkles className="h-3 w-3 text-emerald-600 dark:text-emerald-400" />
                {diff}
              </span>
            ))}
          </div>
        )}
      </div>

      {/* 4 Execution Pillars */}
      <div className="grid gap-4 md:grid-cols-2">
        {strategy.execution_pillars.map((pillar) => (
          <div
            key={pillar.title}
            className="rounded-2xl border border-neutral-200 bg-white p-5 shadow-sm dark:border-neutral-800 dark:bg-neutral-900"
          >
            <div className="mb-2 flex items-start justify-between gap-2">
              <h3 className="text-sm font-semibold text-neutral-900 dark:text-white">{pillar.title}</h3>
              <span
                className={`shrink-0 rounded-full px-2 py-0.5 text-[10px] font-semibold ${
                  pillar.priority === 'Critical'
                    ? 'bg-rose-100 text-rose-800 dark:bg-rose-950/70 dark:text-rose-300'
                    : pillar.priority === 'High'
                    ? 'bg-amber-100 text-amber-800 dark:bg-amber-950/70 dark:text-amber-300'
                    : 'bg-neutral-100 text-neutral-800 dark:bg-neutral-800 dark:text-neutral-200'
                }`}
              >
                {pillar.priority} • {pillar.timeline}
              </span>
            </div>
            <p className="mb-3 text-xs font-medium text-emerald-700 dark:text-emerald-400">{pillar.expected_impact}</p>
            <ul className="space-y-1.5 text-xs text-neutral-700 dark:text-neutral-300">
              {pillar.concrete_actions.map((action, idx) => (
                <li key={idx} className="flex items-start gap-2">
                  <CheckCircle2 className="mt-0.5 h-3.5 w-3.5 shrink-0 text-emerald-600 dark:text-emerald-400" />
                  <span>{action}</span>
                </li>
              ))}
            </ul>
          </div>
        ))}
      </div>

      {/* 4-Week Execution Checklist */}
      <div className="rounded-2xl border border-neutral-200 bg-white p-5 shadow-sm dark:border-neutral-800 dark:bg-neutral-900">
        <div className="mb-4 flex items-center justify-between">
          <h3 className="flex items-center gap-2 text-sm font-semibold text-neutral-900 dark:text-white">
            <Calendar className="h-4 w-4 text-neutral-700 dark:text-neutral-300" />
            4-Week Execution Roadmap
          </h3>
          <span className="font-mono text-xs text-neutral-500 dark:text-neutral-400">
            {completedTasks.length} / {totalTasks} completed
          </span>
        </div>

        <div className="grid gap-3 md:grid-cols-2 lg:grid-cols-4">
          {strategy.weekly_action_plan.map((week) => (
            <div
              key={week.week}
              className="rounded-xl border border-neutral-200 bg-neutral-50 p-3.5 dark:border-neutral-800 dark:bg-neutral-950"
            >
              <p className="text-[11px] font-bold uppercase tracking-wider text-neutral-500 dark:text-neutral-400">
                {week.week}
              </p>
              <p className="mb-2.5 text-xs font-semibold text-neutral-900 dark:text-white">{week.focus}</p>
              <div className="space-y-2">
                {week.tasks.map((task, idx) => {
                  const id = `${week.week}-${idx}`;
                  const done = completedTasks.includes(id);
                  return (
                    <label
                      key={id}
                      className="flex cursor-pointer items-start gap-2 text-xs text-neutral-700 dark:text-neutral-300"
                    >
                      <input
                        type="checkbox"
                        checked={done}
                        onChange={() => toggleTask(id)}
                        className="mt-0.5 rounded border-neutral-300 bg-white accent-neutral-900 dark:border-neutral-700 dark:bg-neutral-900 dark:accent-white"
                      />
                      <span className={done ? 'text-neutral-400 line-through dark:text-neutral-500' : ''}>
                        {task}
                      </span>
                    </label>
                  );
                })}
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* Copy-Ready Outreach Templates */}
      <div className="space-y-3">
        <h3 className="flex items-center gap-2 text-sm font-semibold text-neutral-900 dark:text-white">
          <Mail className="h-4 w-4 text-emerald-600 dark:text-emerald-400" />
          Personalized Outreach &amp; Referral Templates
        </h3>
        <div className="grid gap-4 lg:grid-cols-3">
          {strategy.outreach_templates.map((tpl, idx) => (
            <div
              key={tpl.audience}
              className="flex flex-col justify-between rounded-2xl border border-neutral-200 bg-white p-4 shadow-sm dark:border-neutral-800 dark:bg-neutral-900"
            >
              <div>
                <div className="mb-2 flex items-center justify-between gap-2">
                  <div>
                    <p className="text-xs font-semibold text-neutral-900 dark:text-white">{tpl.audience}</p>
                    <p className="text-[11px] text-neutral-500 dark:text-neutral-400">{tpl.channel}</p>
                  </div>
                  <button
                    type="button"
                    onClick={() =>
                      handleCopy(`Subject: ${tpl.subject}\n\n${tpl.message}`, idx)
                    }
                    className="inline-flex items-center gap-1 rounded-lg border border-neutral-300 bg-white px-2.5 py-1 text-[11px] font-medium text-neutral-700 hover:border-neutral-400 hover:bg-neutral-50 dark:border-neutral-700 dark:bg-neutral-950 dark:text-neutral-200 dark:hover:border-neutral-600"
                  >
                    {copiedIdx === idx ? (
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
                <p className="mb-2 rounded-lg border border-neutral-200 bg-neutral-50 px-2.5 py-1.5 text-[11px] font-medium text-neutral-800 dark:border-neutral-800 dark:bg-neutral-950 dark:text-neutral-200">
                  Subject: {tpl.subject}
                </p>
                <pre className="whitespace-pre-wrap font-sans text-xs leading-relaxed text-neutral-700 dark:text-neutral-300">
                  {tpl.message}
                </pre>
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
};
