import React, { useMemo, useState } from 'react';
import {
  CheckCircle2,
  AlertTriangle,
  Sparkles,
  PlusCircle,
  Search,
} from 'lucide-react';
import type { SkillGapAnalysis } from '../types';

interface SkillGapMatrixProps {
  gap: SkillGapAnalysis;
}

type FilterMode = 'all' | 'matched' | 'missing';

export const SkillGapMatrix: React.FC<SkillGapMatrixProps> = ({ gap }) => {
  const [query, setQuery] = useState('');
  const [filter, setFilter] = useState<FilterMode>('all');

  const filterList = (items: string[]) => {
    const q = query.trim().toLowerCase();
    if (!q) return items;
    return items.filter((item) => item.toLowerCase().includes(q));
  };

  const groups = useMemo(
    () => [
      {
        key: 'missing_required',
        title: 'Missing Required Skills',
        subtitle: 'Highest priority gaps to close for ATS & hiring bar',
        items: filterList(gap.missing_required),
        badgeClass: 'border-rose-200 bg-rose-50 text-rose-800 dark:border-rose-800 dark:bg-rose-950/60 dark:text-rose-200',
        icon: <AlertTriangle className="h-4 w-4 text-rose-600 dark:text-rose-400" />,
        kind: 'missing' as const,
      },
      {
        key: 'matched_required',
        title: 'Matched Required Skills',
        subtitle: 'Core requirements verified in candidate resume',
        items: filterList(gap.matched_required),
        badgeClass: 'border-emerald-200 bg-emerald-50 text-emerald-800 dark:border-emerald-800 dark:bg-emerald-950/60 dark:text-emerald-200',
        icon: <CheckCircle2 className="h-4 w-4 text-emerald-600 dark:text-emerald-400" />,
        kind: 'matched' as const,
      },
      {
        key: 'missing_preferred',
        title: 'Missing Preferred Skills',
        subtitle: 'Nice-to-have differentiators that boost ranking',
        items: filterList(gap.missing_preferred),
        badgeClass: 'border-amber-200 bg-amber-50 text-amber-800 dark:border-amber-800 dark:bg-amber-950/60 dark:text-amber-200',
        icon: <PlusCircle className="h-4 w-4 text-amber-600 dark:text-amber-400" />,
        kind: 'missing' as const,
      },
      {
        key: 'matched_preferred',
        title: 'Matched Preferred Skills',
        subtitle: 'Bonus JD qualifications you already hold',
        items: filterList(gap.matched_preferred),
        badgeClass: 'border-neutral-300 bg-neutral-100 text-neutral-800 dark:border-neutral-700 dark:bg-neutral-800 dark:text-neutral-200',
        icon: <Sparkles className="h-4 w-4 text-neutral-700 dark:text-neutral-300" />,
        kind: 'matched' as const,
      },
    ],
    [gap, query]
  );

  const visibleGroups = groups.filter((g) => {
    if (filter === 'matched') return g.kind === 'matched';
    if (filter === 'missing') return g.kind === 'missing';
    return true;
  });

  const filteredExtra = filterList(gap.extra_candidate_skills);

  return (
    <div className="space-y-5">
      {/* Search & filter bar */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="relative min-w-[220px] max-w-sm flex-1">
          <Search className="pointer-events-none absolute left-3 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-neutral-400 dark:text-neutral-500" />
          <input
            type="text"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Filter skills..."
            className="w-full rounded-xl border border-neutral-300 bg-white py-2 pl-9 pr-3 text-xs text-neutral-900 placeholder-neutral-400 focus:border-neutral-900 focus:outline-none dark:border-neutral-700 dark:bg-neutral-900 dark:text-neutral-100 dark:placeholder-neutral-500 dark:focus:border-neutral-300"
          />
        </div>

        <div className="flex rounded-xl border border-neutral-200 bg-white p-1 text-xs shadow-2xs dark:border-neutral-800 dark:bg-neutral-900">
          {(
            [
              { id: 'all', label: 'All Groups' },
              { id: 'missing', label: 'Gaps Only' },
              { id: 'matched', label: 'Matched Only' },
            ] as const
          ).map((item) => (
            <button
              key={item.id}
              type="button"
              onClick={() => setFilter(item.id)}
              className={`rounded-lg px-3 py-1 font-medium transition ${
                filter === item.id
                  ? 'bg-neutral-900 text-white dark:bg-white dark:text-neutral-900'
                  : 'text-neutral-600 hover:text-neutral-900 dark:text-neutral-400 dark:hover:text-white'
              }`}
            >
              {item.label}
            </button>
          ))}
        </div>
      </div>

      {/* Skill Groups */}
      <div className="grid gap-4 md:grid-cols-2">
        {visibleGroups.map((group) => (
          <div
            key={group.key}
            className="rounded-2xl border border-neutral-200 bg-white p-5 shadow-sm dark:border-neutral-800 dark:bg-neutral-900"
          >
            <div className="mb-3 flex items-start justify-between gap-2">
              <div className="flex items-center gap-2">
                {group.icon}
                <div>
                  <h3 className="text-sm font-semibold text-neutral-900 dark:text-white">{group.title}</h3>
                  <p className="text-[11px] text-neutral-500 dark:text-neutral-400">{group.subtitle}</p>
                </div>
              </div>
              <span className="rounded-full bg-neutral-100 px-2.5 py-0.5 font-mono text-xs font-semibold text-neutral-700 dark:bg-neutral-800 dark:text-neutral-300">
                {group.items.length}
              </span>
            </div>

            {group.items.length > 0 ? (
              <div className="flex flex-wrap gap-2">
                {group.items.map((skill) => (
                  <span
                    key={skill}
                    className={`rounded-lg border px-2.5 py-1 text-xs font-medium ${group.badgeClass}`}
                  >
                    {skill}
                  </span>
                ))}
              </div>
            ) : (
              <p className="text-xs italic text-neutral-400 dark:text-neutral-500">No skills in this category.</p>
            )}
          </div>
        ))}
      </div>

      {/* Extra transferable skills */}
      {filter === 'all' && filteredExtra.length > 0 && (
        <div className="rounded-2xl border border-neutral-200 bg-white p-5 shadow-sm dark:border-neutral-800 dark:bg-neutral-900">
          <div className="mb-3 flex items-center justify-between">
            <div>
              <h3 className="text-sm font-semibold text-neutral-900 dark:text-white">
                Additional Candidate Skills
              </h3>
              <p className="text-[11px] text-neutral-500 dark:text-neutral-400">
                Skills present on the resume beyond what this job description explicitly asks for
              </p>
            </div>
            <span className="rounded-full bg-neutral-100 px-2.5 py-0.5 font-mono text-xs text-neutral-700 dark:bg-neutral-800 dark:text-neutral-300">
              {filteredExtra.length}
            </span>
          </div>
          <div className="flex flex-wrap gap-1.5">
            {filteredExtra.map((skill) => (
              <span
                key={skill}
                className="rounded-lg border border-neutral-200 bg-neutral-50 px-2.5 py-1 text-xs text-neutral-700 dark:border-neutral-700 dark:bg-neutral-950 dark:text-neutral-300"
              >
                {skill}
              </span>
            ))}
          </div>
        </div>
      )}
    </div>
  );
};
