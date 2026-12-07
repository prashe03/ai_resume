import React, { useRef } from 'react';
import { FileUp, ArrowRight, Loader2 } from 'lucide-react';
import type { AISettings, HealthStatus } from '../types';
import { AIModelSelector } from './AIModelSelector';

interface JobInputPanelProps {
  jobDescription: string;
  onJobDescriptionChange: (value: string) => void;
  jobTitleOverride: string;
  onJobTitleOverrideChange: (value: string) => void;
  health: HealthStatus | null;
  aiSettings: AISettings;
  onAiSettingsChange: (next: AISettings) => void;
  canAnalyze: boolean;
  analyzing: boolean;
  error: string | null;
  onUploadJdFile: (file: File) => void;
  onAnalyze: () => void;
}

export const JobInputPanel: React.FC<JobInputPanelProps> = ({
  jobDescription,
  onJobDescriptionChange,
  jobTitleOverride,
  onJobTitleOverrideChange,
  health,
  aiSettings,
  onAiSettingsChange,
  canAnalyze,
  analyzing,
  error,
  onUploadJdFile,
  onAnalyze,
}) => {
  const jdFileRef = useRef<HTMLInputElement>(null);

  return (
    <section className="flex flex-col justify-between rounded-2xl border border-neutral-200 bg-white p-5 shadow-sm dark:border-neutral-800 dark:bg-neutral-900">
      <div>
        <div className="mb-4 flex items-center justify-between gap-2">
          <div className="flex items-center gap-2.5">
            <span className="flex h-7 w-7 items-center justify-center rounded-full bg-neutral-900 text-xs font-bold text-white dark:bg-white dark:text-neutral-900">
              2
            </span>
            <div>
              <h2 className="text-sm font-semibold text-neutral-900 dark:text-white">Target Job Description</h2>
              <p className="text-xs text-neutral-500 dark:text-neutral-400">
                Paste role requirements or upload a JD file
              </p>
            </div>
          </div>

          <button
            type="button"
            onClick={() => jdFileRef.current?.click()}
            className="inline-flex items-center gap-1.5 rounded-lg border border-neutral-300 bg-white px-2.5 py-1.5 text-xs font-medium text-neutral-700 transition hover:border-neutral-400 hover:bg-neutral-50 dark:border-neutral-700 dark:bg-neutral-950 dark:text-neutral-200 dark:hover:border-neutral-600 dark:hover:bg-neutral-800"
          >
            <FileUp className="h-3.5 w-3.5 text-neutral-600 dark:text-neutral-400" />
            Load JD File
          </button>
          <input
            ref={jdFileRef}
            type="file"
            accept=".pdf,.docx,.txt"
            className="hidden"
            onChange={(e) => {
              const file = e.target.files?.[0];
              if (file) onUploadJdFile(file);
              e.target.value = '';
            }}
          />
        </div>

        <div className="mb-2.5">
          <input
            type="text"
            value={jobTitleOverride}
            onChange={(e) => onJobTitleOverrideChange(e.target.value)}
            placeholder="Optional: Target Role Title override (auto-detected if blank)"
            className="w-full rounded-xl border border-neutral-300 bg-white px-3 py-2 text-xs text-neutral-900 placeholder-neutral-400 focus:border-neutral-900 focus:outline-none dark:border-neutral-700 dark:bg-neutral-950 dark:text-neutral-100 dark:placeholder-neutral-500 dark:focus:border-neutral-300"
          />
        </div>

        <textarea
          value={jobDescription}
          onChange={(e) => onJobDescriptionChange(e.target.value)}
          rows={7}
          placeholder="Paste the full job description here (responsibilities, required skills, preferred qualifications, experience level)..."
          className="w-full rounded-xl border border-neutral-300 bg-white p-3 text-xs leading-relaxed text-neutral-900 placeholder-neutral-400 focus:border-neutral-900 focus:outline-none dark:border-neutral-700 dark:bg-neutral-950 dark:text-neutral-100 dark:placeholder-neutral-500 dark:focus:border-neutral-300"
        />

        {error && (
          <div className="mt-3 rounded-xl border border-rose-200 bg-rose-50 px-3 py-2 text-xs text-rose-700 dark:border-rose-800 dark:bg-rose-950/60 dark:text-rose-200">
            {error}
          </div>
        )}
      </div>

      <div>
        <AIModelSelector
          health={health}
          aiSettings={aiSettings}
          onAiSettingsChange={onAiSettingsChange}
        />

        <button
          type="button"
          disabled={!canAnalyze || analyzing}
          onClick={onAnalyze}
          className="mt-3 inline-flex w-full items-center justify-center gap-2 rounded-xl bg-neutral-900 px-5 py-3 text-sm font-semibold text-white shadow-sm transition hover:bg-neutral-800 disabled:cursor-not-allowed disabled:opacity-40 dark:bg-white dark:text-neutral-900 dark:hover:bg-neutral-200"
        >
          {analyzing ? (
            <>
              <Loader2 className="h-4 w-4 animate-spin" />
              Calculating Match Score &amp; Skill Roadmap...
            </>
          ) : (
            <>
              <span>Analyze Resume &amp; Match Job</span>
              <ArrowRight className="h-4 w-4" />
            </>
          )}
        </button>
      </div>
    </section>
  );
};
