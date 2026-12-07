import React from 'react';
import type {
  AIProvider,
  AISettings,
  HealthStatus,
  ProviderModelOption,
} from '../types';

interface AIModelSelectorProps {
  health: HealthStatus | null;
  aiSettings: AISettings;
  onAiSettingsChange: (next: AISettings) => void;
}

const FALLBACK_PROVIDERS: Array<{
  id: AIProvider;
  label: string;
  models: ProviderModelOption[];
}> = [
  {
    id: 'gemini',
    label: 'Google Gemini',
    models: [
      { id: 'gemini-2.5-flash', label: 'Gemini 2.5 Flash' },
      { id: 'gemini-2.5-pro', label: 'Gemini 2.5 Pro' },
      { id: 'gemini-2.5-flash-lite', label: 'Gemini 2.5 Flash-Lite' },
      { id: 'gemini-2.0-flash', label: 'Gemini 2.0 Flash' },
    ],
  },
  {
    id: 'openai',
    label: 'OpenAI',
    models: [
      { id: 'gpt-4o-mini', label: 'GPT-4o mini' },
      { id: 'gpt-4o', label: 'GPT-4o' },
      { id: 'gpt-4.1-mini', label: 'GPT-4.1 mini' },
      { id: 'gpt-4.1', label: 'GPT-4.1' },
      { id: 'o3-mini', label: 'o3-mini' },
    ],
  },
  {
    id: 'anthropic',
    label: 'Anthropic Claude',
    models: [
      { id: 'claude-sonnet-4-20250514', label: 'Claude Sonnet 4' },
      { id: 'claude-3-7-sonnet-latest', label: 'Claude 3.7 Sonnet' },
      { id: 'claude-3-5-haiku-latest', label: 'Claude 3.5 Haiku' },
    ],
  },
  {
    id: 'ollama',
    label: 'Ollama',
    models: [
      { id: 'llama3.2', label: 'Llama 3.2' },
      { id: 'qwen2.5:14b', label: 'Qwen 2.5' },
      { id: 'mistral', label: 'Mistral' },
      { id: 'gemma3', label: 'Gemma 3' },
    ],
  },
];

export const AIModelSelector: React.FC<AIModelSelectorProps> = ({
  health,
  aiSettings,
  onAiSettingsChange,
}) => {
  const providerGroups = FALLBACK_PROVIDERS.map((group) => {
    const serverModels = health?.providers?.[group.id]?.models;
    return {
      ...group,
      models: serverModels?.length ? serverModels : group.models,
    };
  });

  const currentValue =
    aiSettings.engineMode === 'local_nlp'
      ? 'local_nlp'
      : `${aiSettings.provider}::${aiSettings.model}`;

  const handleSelectChange = (value: string) => {
    if (value === 'local_nlp') {
      onAiSettingsChange({
        ...aiSettings,
        engineMode: 'local_nlp',
      });
      return;
    }
    const [provider, ...modelParts] = value.split('::');
    const model = modelParts.join('::');
    onAiSettingsChange({
      engineMode: 'auto',
      provider: provider as AIProvider,
      model,
    });
  };

  return (
    <div className="mt-3 flex items-center gap-3 rounded-xl border border-neutral-200 bg-neutral-50 px-3 py-2.5 dark:border-neutral-800 dark:bg-neutral-950">
      <label
        htmlFor="ai-model-select"
        className="shrink-0 text-[11px] font-semibold uppercase tracking-wider text-neutral-600 dark:text-neutral-400"
      >
        AI Model
      </label>
      <select
        id="ai-model-select"
        aria-label="AI Model"
        value={currentValue}
        onChange={(e) => handleSelectChange(e.target.value)}
        className="w-full rounded-lg border border-neutral-300 bg-white px-2.5 py-1.5 text-xs text-neutral-900 focus:border-neutral-900 focus:outline-none dark:border-neutral-700 dark:bg-neutral-900 dark:text-neutral-100 dark:focus:border-neutral-300"
      >
        <optgroup label="Built-in">
          <option value="local_nlp">Local NLP Engine</option>
        </optgroup>
        {providerGroups.map((group) => (
          <optgroup key={group.id} label={group.label}>
            {group.models.map((m) => (
              <option key={`${group.id}::${m.id}`} value={`${group.id}::${m.id}`}>
                {group.label} — {m.label}
              </option>
            ))}
          </optgroup>
        ))}
      </select>
    </div>
  );
};
