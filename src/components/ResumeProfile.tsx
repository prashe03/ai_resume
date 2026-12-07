import React from 'react';
import {
  Mail,
  Phone,
  MapPin,
  Briefcase,
  GraduationCap,
  FolderGit2,
  Award,
  Download,
  Printer,
  Globe,
  Sparkles,
} from 'lucide-react';
import type { ParsedResume } from '../types';

interface ResumeProfileProps {
  resume: ParsedResume;
  onOpenSuggestions?: () => void;
}

export const ResumeProfile: React.FC<ResumeProfileProps> = ({
  resume,
  onOpenSuggestions,
}) => {
  const handleDownloadJson = () => {
    const blob = new Blob([JSON.stringify(resume, null, 2)], {
      type: 'application/json',
    });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `${resume.contact.name.toLowerCase().replace(/\s+/g, '_')}_parsed.json`;
    a.click();
    URL.revokeObjectURL(url);
  };

  const categoryEntries: Array<{ label: string; items: string[] }> = [
    { label: 'Languages', items: resume.categorized_skills.languages },
    { label: 'Frameworks & Libraries', items: resume.categorized_skills.frameworks },
    { label: 'Cloud & DevOps', items: resume.categorized_skills.cloud_devops },
    { label: 'Databases', items: resume.categorized_skills.databases },
    { label: 'AI & Data', items: resume.categorized_skills.ai_data },
    { label: 'Tools & Practices', items: resume.categorized_skills.tools },
    { label: 'Soft Skills', items: resume.categorized_skills.soft_skills },
  ].filter((c) => c.items.length > 0);

  return (
    <div className="space-y-5">
      {/* Header card */}
      <div className="rounded-2xl border border-neutral-200 bg-white p-6 shadow-sm dark:border-neutral-800 dark:bg-neutral-900">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div>
            <div className="flex flex-wrap items-center gap-2.5">
              <h2 className="text-xl font-bold text-neutral-900 dark:text-white">{resume.contact.name}</h2>
              <span className="rounded-full border border-emerald-200 bg-emerald-50 px-2.5 py-0.5 text-xs font-medium text-emerald-800 dark:border-emerald-800 dark:bg-emerald-950/60 dark:text-emerald-300">
                {resume.seniority_level}
              </span>
              <span className="rounded-full bg-neutral-100 px-2.5 py-0.5 text-xs text-neutral-700 dark:bg-neutral-800 dark:text-neutral-300">
                {resume.total_experience_years} yrs exp
              </span>
            </div>
            {resume.headline && (
              <p className="mt-1 text-sm text-neutral-600 dark:text-neutral-300">{resume.headline}</p>
            )}

            <div className="mt-3 flex flex-wrap gap-x-4 gap-y-1.5 text-xs text-neutral-600 dark:text-neutral-400">
              {resume.contact.email && (
                <span className="inline-flex items-center gap-1.5">
                  <Mail className="h-3.5 w-3.5 text-neutral-400 dark:text-neutral-500" />
                  {resume.contact.email}
                </span>
              )}
              {resume.contact.phone && (
                <span className="inline-flex items-center gap-1.5">
                  <Phone className="h-3.5 w-3.5 text-neutral-400 dark:text-neutral-500" />
                  {resume.contact.phone}
                </span>
              )}
              {resume.contact.location && (
                <span className="inline-flex items-center gap-1.5">
                  <MapPin className="h-3.5 w-3.5 text-neutral-400 dark:text-neutral-500" />
                  {resume.contact.location}
                </span>
              )}
              {resume.contact.linkedin && (
                <span className="inline-flex items-center gap-1.5 text-neutral-800 dark:text-neutral-200">
                  <Globe className="h-3.5 w-3.5 text-neutral-500 dark:text-neutral-400" />
                  {resume.contact.linkedin}
                </span>
              )}
              {resume.contact.github && (
                <span className="inline-flex items-center gap-1.5 text-neutral-800 dark:text-neutral-200">
                  <FolderGit2 className="h-3.5 w-3.5 text-neutral-500 dark:text-neutral-400" />
                  {resume.contact.github}
                </span>
              )}
            </div>
          </div>

          <div className="no-print flex flex-wrap gap-2">
            {onOpenSuggestions && (
              <button
                type="button"
                onClick={onOpenSuggestions}
                className="inline-flex items-center gap-1.5 rounded-lg bg-neutral-900 px-3 py-1.5 text-xs font-semibold text-white hover:bg-neutral-800 dark:bg-white dark:text-neutral-900 dark:hover:bg-neutral-200"
              >
                <Sparkles className="h-3.5 w-3.5" />
                AI Resume Suggestions
              </button>
            )}
            <button
              type="button"
              onClick={handleDownloadJson}
              className="inline-flex items-center gap-1.5 rounded-lg border border-neutral-300 bg-white px-3 py-1.5 text-xs font-medium text-neutral-800 hover:bg-neutral-50 dark:border-neutral-700 dark:bg-neutral-950 dark:text-neutral-200 dark:hover:bg-neutral-800"
            >
              <Download className="h-3.5 w-3.5 text-neutral-700 dark:text-neutral-300" />
              Export JSON
            </button>
            <button
              type="button"
              onClick={() => window.print()}
              className="inline-flex items-center gap-1.5 rounded-lg border border-neutral-300 bg-white px-3 py-1.5 text-xs font-medium text-neutral-800 hover:bg-neutral-50 dark:border-neutral-700 dark:bg-neutral-950 dark:text-neutral-200 dark:hover:bg-neutral-800"
            >
              <Printer className="h-3.5 w-3.5 text-neutral-700 dark:text-neutral-300" />
              Print Report
            </button>
          </div>
        </div>

        {resume.summary && (
          <p className="mt-4 border-t border-neutral-200 pt-4 text-xs leading-relaxed text-neutral-700 dark:border-neutral-800 dark:text-neutral-300">
            {resume.summary}
          </p>
        )}
      </div>

      {/* Categorized Skills */}
      <div className="rounded-2xl border border-neutral-200 bg-white p-5 shadow-sm dark:border-neutral-800 dark:bg-neutral-900">
        <h3 className="mb-3 text-sm font-semibold text-neutral-900 dark:text-white">
          Extracted Skills ({resume.skills.length})
        </h3>
        <div className="grid gap-3 md:grid-cols-2">
          {categoryEntries.map((cat) => (
            <div
              key={cat.label}
              className="rounded-xl border border-neutral-200 bg-neutral-50 p-3.5 dark:border-neutral-800 dark:bg-neutral-950"
            >
              <p className="mb-2 text-[11px] font-semibold uppercase tracking-wider text-neutral-500 dark:text-neutral-400">
                {cat.label}
              </p>
              <div className="flex flex-wrap gap-1.5">
                {cat.items.map((skill) => (
                  <span
                    key={skill}
                    className="rounded-md border border-neutral-200 bg-white px-2 py-0.5 text-xs text-neutral-800 dark:border-neutral-700 dark:bg-neutral-900 dark:text-neutral-200"
                  >
                    {skill}
                  </span>
                ))}
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* Experience Timeline */}
      <div className="rounded-2xl border border-neutral-200 bg-white p-5 shadow-sm dark:border-neutral-800 dark:bg-neutral-900">
        <h3 className="mb-4 flex items-center gap-2 text-sm font-semibold text-neutral-900 dark:text-white">
          <Briefcase className="h-4 w-4 text-neutral-700 dark:text-neutral-300" />
          Work Experience ({resume.experience.length})
        </h3>
        {resume.experience.length === 0 ? (
          <p className="text-xs italic text-neutral-500 dark:text-neutral-400">
            No structured experience blocks detected.
          </p>
        ) : (
          <div className="space-y-4">
            {resume.experience.map((exp, i) => (
              <div
                key={`${exp.title}-${i}`}
                className="relative border-l-2 border-neutral-300 pl-4 dark:border-neutral-700"
              >
                <div className="flex flex-wrap items-baseline justify-between gap-2">
                  <div>
                    <h4 className="text-sm font-semibold text-neutral-900 dark:text-white">{exp.title}</h4>
                    <p className="text-xs font-medium text-emerald-700 dark:text-emerald-400">{exp.company}</p>
                  </div>
                  <span className="text-xs text-neutral-500 dark:text-neutral-400">
                    {exp.duration_text || `${exp.years} yrs`}
                  </span>
                </div>
                {exp.highlights.length > 0 && (
                  <ul className="mt-2 list-disc space-y-1 pl-4 text-xs text-neutral-700 dark:text-neutral-300">
                    {exp.highlights.map((h, idx) => (
                      <li key={idx}>{h}</li>
                    ))}
                  </ul>
                )}
                {exp.technologies.length > 0 && (
                  <div className="mt-2 flex flex-wrap gap-1">
                    {exp.technologies.map((tech) => (
                      <span
                        key={tech}
                        className="rounded border border-neutral-200 bg-neutral-100 px-1.5 py-0.5 text-[10px] text-neutral-700 dark:border-neutral-700 dark:bg-neutral-800 dark:text-neutral-300"
                      >
                        {tech}
                      </span>
                    ))}
                  </div>
                )}
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Education, Projects & Certifications */}
      <div className="grid gap-4 md:grid-cols-2">
        <div className="rounded-2xl border border-neutral-200 bg-white p-5 shadow-sm dark:border-neutral-800 dark:bg-neutral-900">
          <h3 className="mb-3 flex items-center gap-2 text-sm font-semibold text-neutral-900 dark:text-white">
            <GraduationCap className="h-4 w-4 text-neutral-700 dark:text-neutral-300" />
            Education
          </h3>
          {resume.education.length === 0 ? (
            <p className="text-xs italic text-neutral-500 dark:text-neutral-400">No education entries detected.</p>
          ) : (
            <div className="space-y-3">
              {resume.education.map((edu, idx) => (
                <div key={idx} className="rounded-xl border border-neutral-200 bg-neutral-50 p-3 dark:border-neutral-800 dark:bg-neutral-950">
                  <p className="text-xs font-semibold text-neutral-900 dark:text-white">{edu.degree}</p>
                  <p className="text-xs text-neutral-600 dark:text-neutral-400">{edu.institution}</p>
                  <div className="mt-1 flex gap-3 text-[11px] text-neutral-500 dark:text-neutral-400">
                    {edu.graduation_year && <span>Class of {edu.graduation_year}</span>}
                    {edu.gpa && <span>GPA: {edu.gpa}</span>}
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>

        <div className="rounded-2xl border border-neutral-200 bg-white p-5 shadow-sm dark:border-neutral-800 dark:bg-neutral-900">
          <h3 className="mb-3 flex items-center gap-2 text-sm font-semibold text-neutral-900 dark:text-white">
            <Award className="h-4 w-4 text-amber-600 dark:text-amber-400" />
            Projects &amp; Certifications
          </h3>
          <div className="space-y-3">
            {resume.projects.map((proj, idx) => (
              <div key={idx} className="rounded-xl border border-neutral-200 bg-neutral-50 p-3 dark:border-neutral-800 dark:bg-neutral-950">
                <p className="text-xs font-semibold text-neutral-900 dark:text-white">{proj.name}</p>
                {proj.description && (
                  <p className="mt-0.5 text-xs text-neutral-700 dark:text-neutral-300">{proj.description}</p>
                )}
                {proj.technologies.length > 0 && (
                  <div className="mt-1.5 flex flex-wrap gap-1">
                    {proj.technologies.map((t) => (
                      <span
                        key={t}
                        className="rounded border border-neutral-200 bg-white px-1.5 py-0.5 text-[10px] text-neutral-700 dark:border-neutral-700 dark:bg-neutral-900 dark:text-neutral-300"
                      >
                        {t}
                      </span>
                    ))}
                  </div>
                )}
              </div>
            ))}
            {resume.certifications.length > 0 && (
              <div className="rounded-xl border border-neutral-200 bg-neutral-50 p-3 dark:border-neutral-800 dark:bg-neutral-950">
                <p className="mb-1 text-[11px] font-semibold uppercase tracking-wider text-neutral-500 dark:text-neutral-400">
                  Certifications
                </p>
                <ul className="list-disc space-y-1 pl-4 text-xs text-neutral-700 dark:text-neutral-300">
                  {resume.certifications.map((cert, idx) => (
                    <li key={idx}>{cert}</li>
                  ))}
                </ul>
              </div>
            )}
            {resume.projects.length === 0 && resume.certifications.length === 0 && (
              <p className="text-xs italic text-neutral-500 dark:text-neutral-400">
                No projects or certifications detected.
              </p>
            )}
          </div>
        </div>
      </div>
    </div>
  );
};
