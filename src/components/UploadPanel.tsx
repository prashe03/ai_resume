import React, { useRef, useState } from 'react';
import {
  UploadCloud,
  FileText,
  CheckCircle2,
  Loader2,
  ClipboardPaste,
  UserCheck,
  Sparkles,
} from 'lucide-react';
import type { ParsedResume } from '../types';

interface UploadPanelProps {
  parsedResume: ParsedResume | null;
  loading: boolean;
  error: string | null;
  onUploadFile: (file: File) => void;
  onParseText: (text: string, filename: string) => void;
  onOpenSuggestions?: () => void;
}

export const UploadPanel: React.FC<UploadPanelProps> = ({
  parsedResume,
  loading,
  error,
  onUploadFile,
  onParseText,
  onOpenSuggestions,
}) => {
  const [inputMode, setInputMode] = useState<'file' | 'paste'>('file');
  const [pastedText, setPastedText] = useState('');
  const [dragging, setDragging] = useState(false);
  const fileInputRef = useRef<HTMLInputElement>(null);

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault();
    setDragging(false);
    const file = e.dataTransfer.files?.[0];
    if (file) onUploadFile(file);
  };

  const handleFileSelect = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (file) onUploadFile(file);
    e.target.value = '';
  };

  return (
    <section className="flex flex-col rounded-2xl border border-neutral-200 bg-white p-5 shadow-sm dark:border-neutral-800 dark:bg-neutral-900">
      <div className="mb-4 flex items-center justify-between gap-2">
        <div className="flex items-center gap-2.5">
          <span className="flex h-7 w-7 items-center justify-center rounded-full bg-neutral-900 text-xs font-bold text-white dark:bg-white dark:text-neutral-900">
            1
          </span>
          <div>
            <h2 className="text-sm font-semibold text-neutral-900 dark:text-white">Candidate Resume</h2>
            <p className="text-xs text-neutral-500 dark:text-neutral-400">Upload PDF, DOCX, TXT or paste text</p>
          </div>
        </div>

        <div className="flex rounded-lg border border-neutral-200 bg-neutral-100 p-0.5 text-xs dark:border-neutral-800 dark:bg-neutral-950">
          <button
            type="button"
            onClick={() => setInputMode('file')}
            className={`rounded-md px-2.5 py-1 font-medium transition ${
              inputMode === 'file'
                ? 'bg-white text-neutral-900 shadow-2xs dark:bg-neutral-800 dark:text-white'
                : 'text-neutral-500 hover:text-neutral-900 dark:text-neutral-400 dark:hover:text-neutral-200'
            }`}
          >
            File Upload
          </button>
          <button
            type="button"
            onClick={() => setInputMode('paste')}
            className={`rounded-md px-2.5 py-1 font-medium transition ${
              inputMode === 'paste'
                ? 'bg-white text-neutral-900 shadow-2xs dark:bg-neutral-800 dark:text-white'
                : 'text-neutral-500 hover:text-neutral-900 dark:text-neutral-400 dark:hover:text-neutral-200'
            }`}
          >
            Paste Text
          </button>
        </div>
      </div>

      {inputMode === 'file' ? (
        <div
          onDragOver={(e) => {
            e.preventDefault();
            setDragging(true);
          }}
          onDragLeave={() => setDragging(false)}
          onDrop={handleDrop}
          onClick={() => fileInputRef.current?.click()}
          className={`flex cursor-pointer flex-col items-center justify-center rounded-xl border-2 border-dashed px-4 py-8 text-center transition ${
            dragging
              ? 'border-neutral-900 bg-neutral-100 dark:border-white dark:bg-neutral-800'
              : 'border-neutral-300 bg-neutral-50 hover:border-neutral-500 hover:bg-neutral-100/70 dark:border-neutral-700 dark:bg-neutral-950/60 dark:hover:border-neutral-500 dark:hover:bg-neutral-950'
          }`}
        >
          <input
            ref={fileInputRef}
            type="file"
            accept=".pdf,.docx,.txt"
            onChange={handleFileSelect}
            className="hidden"
          />
          {loading ? (
            <>
              <Loader2 className="mb-2.5 h-8 w-8 animate-spin text-neutral-900 dark:text-white" />
              <p className="text-sm font-medium text-neutral-800 dark:text-neutral-200">
                Extracting structured candidate profile...
              </p>
            </>
          ) : (
            <>
              <div className="mb-3 flex h-12 w-12 items-center justify-center rounded-full bg-neutral-200/80 text-neutral-800 dark:bg-neutral-800 dark:text-neutral-200">
                <UploadCloud className="h-6 w-6" />
              </div>
              <p className="text-sm font-medium text-neutral-800 dark:text-neutral-200">
                Drop resume here or <span className="font-semibold underline">browse file</span>
              </p>
              <p className="mt-1 text-xs text-neutral-500 dark:text-neutral-400">
                Supports PDF, DOCX, and TXT (max 5 MB)
              </p>
            </>
          )}
        </div>
      ) : (
        <div className="space-y-2.5">
          <textarea
            value={pastedText}
            onChange={(e) => setPastedText(e.target.value)}
            rows={7}
            placeholder="Paste full resume text here (contact info, summary, skills, experience, education)..."
            className="w-full rounded-xl border border-neutral-300 bg-white p-3 text-xs leading-relaxed text-neutral-900 placeholder-neutral-400 focus:border-neutral-900 focus:outline-none dark:border-neutral-700 dark:bg-neutral-950 dark:text-neutral-100 dark:placeholder-neutral-500 dark:focus:border-neutral-300"
          />
          <button
            type="button"
            disabled={loading || pastedText.trim().length < 30}
            onClick={() => onParseText(pastedText, 'pasted_resume.txt')}
            className="inline-flex w-full items-center justify-center gap-2 rounded-xl bg-neutral-900 px-4 py-2 text-xs font-semibold text-white transition hover:bg-neutral-800 disabled:cursor-not-allowed disabled:opacity-40 dark:bg-white dark:text-neutral-900 dark:hover:bg-neutral-200"
          >
            {loading ? (
              <Loader2 className="h-3.5 w-3.5 animate-spin" />
            ) : (
              <ClipboardPaste className="h-3.5 w-3.5" />
            )}
            Extract Resume Information
          </button>
        </div>
      )}

      {error && (
        <div className="mt-3 rounded-xl border border-rose-200 bg-rose-50 px-3 py-2 text-xs text-rose-700 dark:border-rose-800 dark:bg-rose-950/60 dark:text-rose-200">
          {error}
        </div>
      )}

      {parsedResume && (
        <div className="mt-4 rounded-xl border border-emerald-200 bg-emerald-50/70 p-3.5 dark:border-emerald-800/70 dark:bg-emerald-950/30">
          <div className="flex items-start justify-between gap-2">
            <div className="flex items-center gap-2">
              <CheckCircle2 className="h-4 w-4 shrink-0 text-emerald-600 dark:text-emerald-400" />
              <div>
                <p className="text-xs font-semibold text-neutral-900 dark:text-white">
                  {parsedResume.contact.name}
                </p>
                <p className="text-[11px] text-neutral-600 dark:text-neutral-400">
                  {parsedResume.headline || parsedResume.seniority_level} •{' '}
                  {parsedResume.total_experience_years} yrs exp •{' '}
                  {parsedResume.skills.length} skills extracted
                </p>
              </div>
            </div>
            <span className="inline-flex items-center gap-1 rounded-md border border-neutral-200 bg-white px-2 py-0.5 text-[10px] font-medium text-neutral-700 dark:border-neutral-700 dark:bg-neutral-900 dark:text-neutral-300">
              <FileText className="h-3 w-3 text-neutral-600 dark:text-neutral-400" />
              {parsedResume.filename}
            </span>
          </div>

          {parsedResume.skills.length > 0 && (
            <div className="mt-2.5 flex flex-wrap gap-1">
              {parsedResume.skills.slice(0, 8).map((skill) => (
                <span
                  key={skill}
                  className="rounded-md border border-neutral-200 bg-white px-2 py-0.5 text-[10px] font-medium text-neutral-700 dark:border-neutral-700 dark:bg-neutral-900 dark:text-neutral-300"
                >
                  {skill}
                </span>
              ))}
              {parsedResume.skills.length > 8 && (
                <span className="inline-flex items-center gap-0.5 rounded-md bg-neutral-900 px-2 py-0.5 text-[10px] font-medium text-white dark:bg-white dark:text-neutral-900">
                  <UserCheck className="h-2.5 w-2.5" />+
                  {parsedResume.skills.length - 8} more
                </span>
              )}
            </div>
          )}

          {onOpenSuggestions && (
            <div className="mt-3 flex items-center justify-between gap-2 border-t border-emerald-200 pt-2.5 dark:border-emerald-800/60">
              <span className="text-[11px] text-neutral-600 dark:text-neutral-400">
                Want instant feedback without a job description?
              </span>
              <button
                type="button"
                onClick={onOpenSuggestions}
                className="inline-flex items-center gap-1.5 rounded-lg bg-neutral-900 px-3 py-1 text-[11px] font-semibold text-white transition hover:bg-neutral-800 dark:bg-white dark:text-neutral-900 dark:hover:bg-neutral-200"
              >
                <Sparkles className="h-3 w-3" />
                Get AI Resume Suggestions
              </button>
            </div>
          )}
        </div>
      )}
    </section>
  );
};
