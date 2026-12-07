import React, { useEffect, useState } from 'react';
import {
  FileCheck2,
  Copy,
  Check,
  Download,
  Printer,
  ShieldAlert,
  Sparkles,
  Pencil,
} from 'lucide-react';
import type { TailoredResumeDocument } from '../types';

interface TailoredResumePanelProps {
  doc: TailoredResumeDocument;
  baseScore: number;
}

export const TailoredResumePanel: React.FC<TailoredResumePanelProps> = ({
  doc,
  baseScore,
}) => {
  const [headline, setHeadline] = useState(doc.tailored_headline);
  const [summary, setSummary] = useState(doc.tailored_summary);
  const [bulletsByIdx, setBulletsByIdx] = useState<Record<number, string>>(
    () =>
      Object.fromEntries(
        doc.tailored_experience.map((exp, i) => [i, exp.tailored_bullets.join('\n')])
      )
  );
  const [editing, setEditing] = useState(false);
  const [copied, setCopied] = useState(false);

  useEffect(() => {
    setHeadline(doc.tailored_headline);
    setSummary(doc.tailored_summary);
    setBulletsByIdx(
      Object.fromEntries(
        doc.tailored_experience.map((exp, i) => [i, exp.tailored_bullets.join('\n')])
      )
    );
  }, [doc]);

  const buildCurrentMarkdown = () => {
    const lines: string[] = [
      `# ${doc.full_name}`,
      `**${headline}**`,
      doc.contact_line,
      '',
      '## Professional Summary',
      summary,
      '',
      '## Core Skills',
      doc.prioritized_skills.join(', '),
      '',
      '## Work Experience',
    ];
    doc.tailored_experience.forEach((exp, idx) => {
      lines.push(`### ${exp.title} — ${exp.company} (${exp.duration_text})`);
      const rawBullets = (bulletsByIdx[idx] ?? exp.tailored_bullets.join('\n'))
        .split('\n')
        .map((b) => b.trim())
        .filter(Boolean);
      rawBullets.forEach((b) => lines.push(`- ${b}`));
      lines.push('');
    });
    if (doc.projects.length > 0) {
      lines.push('## Projects');
      doc.projects.forEach((p) => {
        const tech = p.technologies.length ? ` [${p.technologies.join(', ')}]` : '';
        lines.push(`- **${p.name}**${tech}: ${p.description}`);
      });
      lines.push('');
    }
    if (doc.education.length > 0) {
      lines.push('## Education');
      doc.education.forEach((e) => {
        const yr = e.graduation_year ? ` (${e.graduation_year})` : '';
        const gpa = e.gpa ? ` — GPA: ${e.gpa}` : '';
        lines.push(`- **${e.degree}**, ${e.institution}${yr}${gpa}`);
      });
      lines.push('');
    }
    if (doc.certifications.length > 0) {
      lines.push('## Certifications');
      doc.certifications.forEach((c) => lines.push(`- ${c}`));
    }
    return lines.join('\n').trim();
  };

  const handleCopy = async () => {
    try {
      await navigator.clipboard.writeText(buildCurrentMarkdown());
      setCopied(true);
      setTimeout(() => setCopied(false), 1800);
    } catch {
      // ignore
    }
  };

  const handleDownloadMarkdown = () => {
    const blob = new Blob([buildCurrentMarkdown()], { type: 'text/markdown' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `${doc.full_name.toLowerCase().replace(/\s+/g, '_')}_tailored_${doc.target_role
      .toLowerCase()
      .replace(/[^a-z0-9]+/g, '_')}.md`;
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div className="space-y-5">
      {/* Top Optimization & Export Toolbar */}
      <div className="no-print rounded-2xl border border-neutral-200 bg-white p-5 shadow-sm dark:border-neutral-800 dark:bg-neutral-900">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <p className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-emerald-700 dark:text-emerald-400">
              <FileCheck2 className="h-4 w-4" />
              ATS-Tailored Resume for {doc.target_role}
            </p>
            <p className="mt-1 text-xs text-neutral-600 dark:text-neutral-300">
              Estimated Match Lift:{' '}
              <span className="font-mono font-bold text-neutral-900 dark:text-white">
                {Math.round(baseScore)}% → {Math.round(doc.estimated_new_score)}%
              </span>{' '}
              • {doc.ats_keywords_integrated.length} JD keywords aligned
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <button
              type="button"
              onClick={() => setEditing((e) => !e)}
              className={`inline-flex items-center gap-1.5 rounded-xl border px-3 py-1.5 text-xs font-medium transition ${
                editing
                  ? 'border-neutral-900 bg-neutral-900 text-white dark:border-white dark:bg-white dark:text-neutral-900'
                  : 'border-neutral-300 bg-white text-neutral-800 hover:border-neutral-400 hover:bg-neutral-50 dark:border-neutral-700 dark:bg-neutral-950 dark:text-neutral-200 dark:hover:border-neutral-600'
              }`}
            >
              <Pencil className="h-3.5 w-3.5" />
              {editing ? 'Preview Mode' : 'Edit Wording'}
            </button>

            <button
              type="button"
              onClick={handleCopy}
              className="inline-flex items-center gap-1.5 rounded-xl border border-neutral-300 bg-white px-3 py-1.5 text-xs font-medium text-neutral-800 hover:border-neutral-400 hover:bg-neutral-50 dark:border-neutral-700 dark:bg-neutral-950 dark:text-neutral-200 dark:hover:border-neutral-600"
            >
              {copied ? (
                <>
                  <Check className="h-3.5 w-3.5 text-emerald-600 dark:text-emerald-400" />
                  Copied
                </>
              ) : (
                <>
                  <Copy className="h-3.5 w-3.5" />
                  Copy Text
                </>
              )}
            </button>

            <button
              type="button"
              onClick={handleDownloadMarkdown}
              className="inline-flex items-center gap-1.5 rounded-xl border border-neutral-300 bg-white px-3 py-1.5 text-xs font-medium text-neutral-800 hover:border-neutral-400 hover:bg-neutral-50 dark:border-neutral-700 dark:bg-neutral-950 dark:text-neutral-200 dark:hover:border-neutral-600"
            >
              <Download className="h-3.5 w-3.5 text-neutral-700 dark:text-neutral-300" />
              Download .md
            </button>

            <button
              type="button"
              onClick={() => window.print()}
              className="inline-flex items-center gap-1.5 rounded-xl bg-neutral-900 px-3 py-1.5 text-xs font-semibold text-white hover:bg-neutral-800 dark:bg-white dark:text-neutral-900 dark:hover:bg-neutral-200"
            >
              <Printer className="h-3.5 w-3.5" />
              Print / Save PDF
            </button>
          </div>
        </div>

        {/* Truthfulness Guardrail Banner */}
        <div className="mt-3 flex items-start gap-2 rounded-xl border border-amber-200 bg-amber-50 px-3 py-2 text-xs text-amber-800 dark:border-amber-800 dark:bg-amber-950/60 dark:text-amber-200">
          <ShieldAlert className="mt-0.5 h-4 w-4 shrink-0 text-amber-600 dark:text-amber-400" />
          <span>{doc.integrity_note}</span>
        </div>
      </div>

      {/* Tailored Resume Sheet */}
      <div className="rounded-2xl border border-neutral-200 bg-white p-8 text-neutral-900 shadow-sm dark:border-neutral-700">
        <header className="border-b border-neutral-200 pb-4">
          <h2 className="text-2xl font-bold tracking-tight text-neutral-950">
            {doc.full_name}
          </h2>
          {editing ? (
            <input
              type="text"
              value={headline}
              onChange={(e) => setHeadline(e.target.value)}
              className="mt-1.5 w-full rounded-lg border border-neutral-300 bg-neutral-50 px-2.5 py-1 text-sm font-semibold text-neutral-900 focus:border-neutral-900 focus:outline-none"
            />
          ) : (
            <p className="mt-1 text-sm font-semibold text-emerald-700">{headline}</p>
          )}
          <p className="mt-1.5 text-xs text-neutral-600">{doc.contact_line}</p>
        </header>

        {/* Summary */}
        <section className="mt-5">
          <h3 className="text-xs font-bold uppercase tracking-wider text-neutral-500">
            Professional Summary
          </h3>
          {editing ? (
            <textarea
              rows={3}
              value={summary}
              onChange={(e) => setSummary(e.target.value)}
              className="mt-1.5 w-full rounded-lg border border-neutral-300 bg-neutral-50 p-2.5 text-sm leading-relaxed text-neutral-800 focus:border-neutral-900 focus:outline-none"
            />
          ) : (
            <p className="mt-1.5 text-sm leading-relaxed text-neutral-800">{summary}</p>
          )}
        </section>

        {/* Prioritized Core Skills */}
        <section className="mt-5">
          <h3 className="text-xs font-bold uppercase tracking-wider text-neutral-500">
            Core Technical &amp; Role Skills
          </h3>
          <div className="mt-2 flex flex-wrap gap-1.5">
            {doc.prioritized_skills.map((skill) => {
              const isAts = doc.ats_keywords_integrated.includes(skill);
              return (
                <span
                  key={skill}
                  className={`rounded-md px-2.5 py-0.5 text-xs font-medium ${
                    isAts
                      ? 'border border-emerald-300 bg-emerald-50 text-emerald-800'
                      : 'border border-neutral-200 bg-neutral-100 text-neutral-700'
                  }`}
                >
                  {isAts && <Sparkles className="mr-1 inline h-3 w-3 text-emerald-600" />}
                  {skill}
                </span>
              );
            })}
          </div>
        </section>

        {/* Tailored Experience */}
        <section className="mt-6">
          <h3 className="text-xs font-bold uppercase tracking-wider text-neutral-500">
            Work Experience
          </h3>
          <div className="mt-3 space-y-4">
            {doc.tailored_experience.map((exp, idx) => {
              const bullets = (bulletsByIdx[idx] ?? exp.tailored_bullets.join('\n'))
                .split('\n')
                .map((b) => b.trim())
                .filter(Boolean);

              return (
                <div key={`${exp.title}-${idx}`}>
                  <div className="flex flex-wrap items-baseline justify-between gap-2">
                    <h4 className="text-sm font-bold text-neutral-900">
                      {exp.title}{' '}
                      <span className="font-medium text-neutral-600">— {exp.company}</span>
                    </h4>
                    <span className="text-xs font-medium text-neutral-500">
                      {exp.duration_text}
                    </span>
                  </div>
                  {editing ? (
                    <textarea
                      rows={Math.max(2, bullets.length + 1)}
                      value={bulletsByIdx[idx] ?? ''}
                      onChange={(e) =>
                        setBulletsByIdx((prev) => ({
                          ...prev,
                          [idx]: e.target.value,
                        }))
                      }
                      className="mt-1.5 w-full rounded-lg border border-neutral-300 bg-neutral-50 p-2 text-xs leading-relaxed text-neutral-800 focus:border-neutral-900 focus:outline-none"
                    />
                  ) : (
                    <ul className="mt-1.5 list-disc space-y-1 pl-5 text-xs leading-relaxed text-neutral-700">
                      {bullets.map((b, bIdx) => (
                        <li key={bIdx}>{b}</li>
                      ))}
                    </ul>
                  )}
                </div>
              );
            })}
          </div>
        </section>

        {/* Projects & Education */}
        <div className="mt-6 grid gap-5 border-t border-neutral-200 pt-5 md:grid-cols-2">
          {doc.projects.length > 0 && (
            <section>
              <h3 className="text-xs font-bold uppercase tracking-wider text-neutral-500">
                Selected Projects
              </h3>
              <div className="mt-2 space-y-2">
                {doc.projects.map((p, i) => (
                  <div key={i} className="text-xs text-neutral-700">
                    <p className="font-semibold text-neutral-900">{p.name}</p>
                    <p>{p.description}</p>
                  </div>
                ))}
              </div>
            </section>
          )}

          {doc.education.length > 0 && (
            <section>
              <h3 className="text-xs font-bold uppercase tracking-wider text-neutral-500">
                Education &amp; Certifications
              </h3>
              <div className="mt-2 space-y-2 text-xs text-neutral-700">
                {doc.education.map((edu, i) => (
                  <div key={i}>
                    <p className="font-semibold text-neutral-900">{edu.degree}</p>
                    <p>
                      {edu.institution}
                      {edu.graduation_year ? ` • ${edu.graduation_year}` : ''}
                      {edu.gpa ? ` • GPA: ${edu.gpa}` : ''}
                    </p>
                  </div>
                ))}
                {doc.certifications.length > 0 && (
                  <ul className="mt-2 list-disc pl-4">
                    {doc.certifications.map((c, idx) => (
                      <li key={idx}>{c}</li>
                    ))}
                  </ul>
                )}
              </div>
            </section>
          )}
        </div>
      </div>
    </div>
  );
};
