import React, { useMemo, useState } from 'react';
import {
  MessageSquareCode,
  Eye,
  EyeOff,
  ChevronDown,
  ChevronUp,
  Target,
  CheckCircle2,
  RefreshCw,
} from 'lucide-react';
import type { InterviewQuestionItem } from '../types';

interface InterviewPrepPanelProps {
  questions: InterviewQuestionItem[];
  regenerating: boolean;
  onRegenerate: () => void;
}

type CategoryFilter =
  | 'All'
  | 'Technical'
  | 'Behavioral (STAR)'
  | 'Gap & Deep-Dive'
  | 'Role-Specific';

export const InterviewPrepPanel: React.FC<InterviewPrepPanelProps> = ({
  questions,
  regenerating,
  onRegenerate,
}) => {
  const [category, setCategory] = useState<CategoryFilter>('All');
  const [practiceMode, setPracticeMode] = useState(false);
  const [revealedIds, setRevealedIds] = useState<string[]>([]);

  const categories: CategoryFilter[] = [
    'All',
    'Technical',
    'Behavioral (STAR)',
    'Gap & Deep-Dive',
    'Role-Specific',
  ];

  const filtered = useMemo(() => {
    if (category === 'All') return questions;
    return questions.filter((q) => q.category === category);
  }, [questions, category]);

  const toggleReveal = (id: string) => {
    setRevealedIds((prev) =>
      prev.includes(id) ? prev.filter((item) => item !== id) : [...prev, id]
    );
  };

  const categoryColor = (cat: InterviewQuestionItem['category']) => {
    switch (cat) {
      case 'Technical':
        return 'border-neutral-300 bg-neutral-100 text-neutral-800 dark:border-neutral-700 dark:bg-neutral-800 dark:text-neutral-200';
      case 'Behavioral (STAR)':
        return 'border-emerald-200 bg-emerald-50 text-emerald-800 dark:border-emerald-800 dark:bg-emerald-950/60 dark:text-emerald-300';
      case 'Gap & Deep-Dive':
        return 'border-amber-200 bg-amber-50 text-amber-800 dark:border-amber-800 dark:bg-amber-950/60 dark:text-amber-300';
      case 'Role-Specific':
        return 'border-stone-300 bg-stone-100 text-stone-800 dark:border-stone-700 dark:bg-stone-800 dark:text-stone-200';
    }
  };

  return (
    <div className="space-y-5">
      {/* Controls Bar */}
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-neutral-200 bg-white p-4 shadow-sm dark:border-neutral-800 dark:bg-neutral-900">
        <div className="flex flex-wrap items-center gap-1.5">
          {categories.map((cat) => (
            <button
              key={cat}
              type="button"
              onClick={() => setCategory(cat)}
              className={`rounded-lg px-3 py-1.5 text-xs font-medium transition ${
                category === cat
                  ? 'bg-neutral-900 text-white dark:bg-white dark:text-neutral-900'
                  : 'bg-neutral-100 text-neutral-700 hover:bg-neutral-200 dark:bg-neutral-950 dark:text-neutral-300 dark:hover:bg-neutral-800'
              }`}
            >
              {cat}
            </button>
          ))}
        </div>

        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={() => {
              setPracticeMode((p) => !p);
              setRevealedIds([]);
            }}
            className={`inline-flex items-center gap-1.5 rounded-xl border px-3 py-1.5 text-xs font-medium transition ${
              practiceMode
                ? 'border-emerald-300 bg-emerald-50 text-emerald-800 dark:border-emerald-700 dark:bg-emerald-950/60 dark:text-emerald-200'
                : 'border-neutral-300 bg-white text-neutral-700 hover:border-neutral-400 dark:border-neutral-700 dark:bg-neutral-950 dark:text-neutral-300 dark:hover:border-neutral-600'
            }`}
          >
            {practiceMode ? (
              <>
                <EyeOff className="h-3.5 w-3.5" />
                Practice Mode On
              </>
            ) : (
              <>
                <Eye className="h-3.5 w-3.5" />
                Practice Mode Off
              </>
            )}
          </button>

          <button
            type="button"
            disabled={regenerating}
            onClick={onRegenerate}
            className="inline-flex items-center gap-1.5 rounded-xl border border-neutral-300 bg-white px-3 py-1.5 text-xs font-medium text-neutral-800 hover:border-neutral-400 hover:bg-neutral-50 disabled:opacity-50 dark:border-neutral-700 dark:bg-neutral-950 dark:text-neutral-200 dark:hover:border-neutral-600 dark:hover:bg-neutral-800"
          >
            <RefreshCw className={`h-3.5 w-3.5 ${regenerating ? 'animate-spin' : ''}`} />
            Regenerate
          </button>
        </div>
      </div>

      {/* Question Cards */}
      <div className="space-y-4">
        {filtered.map((q, index) => {
          const isRevealed = !practiceMode || revealedIds.includes(q.id);
          return (
            <div
              key={q.id}
              className="rounded-2xl border border-neutral-200 bg-white p-5 shadow-sm transition hover:border-neutral-300 dark:border-neutral-800 dark:bg-neutral-900 dark:hover:border-neutral-700"
            >
              <div className="mb-2.5 flex flex-wrap items-center justify-between gap-2">
                <div className="flex items-center gap-2">
                  <span className="font-mono text-xs font-semibold text-neutral-500 dark:text-neutral-400">
                    Q{index + 1}
                  </span>
                  <span
                    className={`rounded-full border px-2.5 py-0.5 text-[10px] font-semibold ${categoryColor(
                      q.category
                    )}`}
                  >
                    {q.category}
                  </span>
                  <span className="rounded-full bg-neutral-100 px-2 py-0.5 text-[10px] text-neutral-700 dark:bg-neutral-800 dark:text-neutral-300">
                    {q.difficulty}
                  </span>
                </div>

                {practiceMode && (
                  <button
                    type="button"
                    onClick={() => toggleReveal(q.id)}
                    className="inline-flex items-center gap-1 rounded-lg border border-neutral-300 bg-neutral-50 px-2.5 py-1 text-xs font-medium text-neutral-800 hover:bg-neutral-100 dark:border-neutral-700 dark:bg-neutral-950 dark:text-neutral-200 dark:hover:bg-neutral-800"
                  >
                    {isRevealed ? (
                      <>
                        Hide Answer <ChevronUp className="h-3.5 w-3.5" />
                      </>
                    ) : (
                      <>
                        Reveal Model Answer <ChevronDown className="h-3.5 w-3.5" />
                      </>
                    )}
                  </button>
                )}
              </div>

              <h3 className="flex items-start gap-2 text-sm font-semibold leading-snug text-neutral-900 dark:text-white">
                <MessageSquareCode className="mt-0.5 h-4 w-4 shrink-0 text-neutral-700 dark:text-neutral-300" />
                <span>{q.question}</span>
              </h3>

              <p className="mt-2 flex items-start gap-1.5 text-xs text-neutral-600 dark:text-neutral-400">
                <Target className="mt-0.5 h-3.5 w-3.5 shrink-0 text-amber-600 dark:text-amber-400" />
                <span>
                  <strong className="text-neutral-800 dark:text-neutral-200">Why asked:</strong> {q.why_asked}
                </span>
              </p>

              {isRevealed ? (
                <div className="mt-4 space-y-3 rounded-xl border border-neutral-200 bg-neutral-50 p-4 dark:border-neutral-800 dark:bg-neutral-950">
                  <div>
                    <p className="mb-1 text-[11px] font-semibold uppercase tracking-wider text-emerald-700 dark:text-emerald-400">
                      Tailored Model Answer
                    </p>
                    <p className="text-xs leading-relaxed text-neutral-800 dark:text-neutral-200">
                      {q.model_answer}
                    </p>
                  </div>

                  {q.key_talking_points.length > 0 && (
                    <div className="border-t border-neutral-200 pt-2.5 dark:border-neutral-800">
                      <p className="mb-1.5 text-[11px] font-semibold uppercase tracking-wider text-neutral-500 dark:text-neutral-400">
                        Key Talking Points
                      </p>
                      <ul className="space-y-1 text-xs text-neutral-700 dark:text-neutral-300">
                        {q.key_talking_points.map((pt, i) => (
                          <li key={i} className="flex items-start gap-1.5">
                            <CheckCircle2 className="mt-0.5 h-3.5 w-3.5 shrink-0 text-emerald-600 dark:text-emerald-400" />
                            <span>{pt}</span>
                          </li>
                        ))}
                      </ul>
                    </div>
                  )}
                </div>
              ) : (
                <div className="mt-3 rounded-xl border border-dashed border-neutral-300 bg-neutral-50 px-4 py-3 text-center text-xs text-neutral-500 dark:border-neutral-800 dark:bg-neutral-950/60 dark:text-neutral-400">
                  Answer hidden in Practice Mode — formulate your response out loud, then click &ldquo;Reveal Model Answer&rdquo;.
                </div>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
};
