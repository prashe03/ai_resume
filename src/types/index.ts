export type EngineMode = 'auto' | 'ai' | 'gemini' | 'local_nlp';

export type AIProvider = 'gemini' | 'openai' | 'anthropic' | 'ollama';

export interface AISettings {
  engineMode: EngineMode;
  provider: AIProvider;
  model: string;
}

export interface ProviderModelOption {
  id: string;
  label: string;
}

export interface ProviderStatus {
  label: string;
  configured: boolean;
  requires_api_key: boolean;
  supports_base_url: boolean;
  default_base_url?: string;
  default_model: string;
  models: ProviderModelOption[];
}

export interface ContactInfo {
  name: string;
  email?: string | null;
  phone?: string | null;
  location?: string | null;
  linkedin?: string | null;
  github?: string | null;
  portfolio?: string | null;
}

export interface ExperienceItem {
  title: string;
  company: string;
  location?: string | null;
  start_date?: string | null;
  end_date?: string | null;
  duration_text?: string | null;
  years: number;
  highlights: string[];
  technologies: string[];
}

export interface EducationItem {
  degree: string;
  field_of_study?: string | null;
  institution: string;
  graduation_year?: string | null;
  gpa?: string | null;
}

export interface ProjectItem {
  name: string;
  description: string;
  technologies: string[];
  url?: string | null;
}

export interface CategorizedSkills {
  languages: string[];
  frameworks: string[];
  cloud_devops: string[];
  databases: string[];
  ai_data: string[];
  tools: string[];
  soft_skills: string[];
}

export interface ParsedResume {
  id: string;
  filename: string;
  raw_text: string;
  contact: ContactInfo;
  headline: string;
  summary: string;
  skills: string[];
  categorized_skills: CategorizedSkills;
  experience: ExperienceItem[];
  education: EducationItem[];
  projects: ProjectItem[];
  certifications: string[];
  languages: string[];
  total_experience_years: number;
  seniority_level: string;
  parser_mode: string;
  model_used?: string | null;
  created_at: string;
}

export interface ParsedJobDescription {
  title: string;
  company: string;
  seniority_level: string;
  min_experience_years?: number | null;
  required_skills: string[];
  preferred_skills: string[];
  responsibilities: string[];
  education_requirements: string[];
  domain_keywords: string[];
  summary: string;
  raw_text: string;
  parser_mode: string;
  model_used?: string | null;
}

export interface ScoreBreakdown {
  overall_score: number;
  skills_score: number;
  semantic_score: number;
  experience_score: number;
  qualification_score: number;
  fit_tier: 'Strong Match' | 'Good Fit' | 'Partial Fit' | 'Needs Upskilling';
  summary_verdict: string;
}

export interface SkillGapAnalysis {
  matched_required: string[];
  matched_preferred: string[];
  missing_required: string[];
  missing_preferred: string[];
  extra_candidate_skills: string[];
  required_coverage_pct: number;
  preferred_coverage_pct: number;
}

export interface SkillLearningSuggestion {
  skill: string;
  category: string;
  priority: 'Critical' | 'High' | 'Medium';
  is_required_by_jd: boolean;
  estimated_score_boost: number;
  estimated_weeks: number;
  why_it_matters: string;
  learning_topics: string[];
  project_idea: string;
}

export interface ResumeOptimizationTip {
  area: string;
  impact: 'High' | 'Medium';
  suggestion: string;
}

export interface MatchAnalysisResult {
  id: string;
  resume_id: string;
  candidate_name: string;
  job_title: string;
  company: string;
  parsed_jd: ParsedJobDescription;
  scores: ScoreBreakdown;
  skill_gap: SkillGapAnalysis;
  learning_roadmap: SkillLearningSuggestion[];
  resume_tips: ResumeOptimizationTip[];
  engine_mode: string;
  model_used?: string | null;
  created_at: string;
}

export interface UserProfile {
  id: string;
  name: string;
  email: string;
  role_title?: string | null;
  avatar_url?: string | null;
  google_email?: string | null;
  auth_provider?: string;
  created_at: string;
}

export interface AuthResponse {
  token: string;
  user: UserProfile;
}

export interface AuthConfig {
  google_enabled: boolean;
  google_client_id: string;
}

export interface HealthStatus {
  status: string;
  gemini_configured: boolean;
  gemini_model: string;
  ai_configured?: boolean;
  active_provider?: AIProvider;
  active_model?: string;
  default_engine: string;
  providers?: Record<AIProvider, ProviderStatus>;
}

export interface StrategyPillar {
  title: string;
  priority: 'Critical' | 'High' | 'Medium';
  timeline: string;
  expected_impact: string;
  concrete_actions: string[];
}

export interface OutreachTemplate {
  channel: string;
  audience: string;
  subject: string;
  message: string;
}

export interface WeeklyActionItem {
  week: string;
  focus: string;
  tasks: string[];
}

export interface JobLandingStrategy {
  readiness_verdict: string;
  win_probability_note: string;
  key_differentiators: string[];
  execution_pillars: StrategyPillar[];
  weekly_action_plan: WeeklyActionItem[];
  outreach_templates: OutreachTemplate[];
}

export interface InterviewQuestionItem {
  id: string;
  category: 'Technical' | 'Behavioral (STAR)' | 'Gap & Deep-Dive' | 'Role-Specific';
  difficulty: 'Core' | 'Advanced';
  question: string;
  why_asked: string;
  model_answer: string;
  key_talking_points: string[];
}

export interface TailoredExperienceItem {
  title: string;
  company: string;
  duration_text: string;
  tailored_bullets: string[];
  highlighted_skills: string[];
}

export interface TailoredResumeDocument {
  target_role: string;
  target_company: string;
  full_name: string;
  contact_line: string;
  tailored_headline: string;
  tailored_summary: string;
  prioritized_skills: string[];
  tailored_experience: TailoredExperienceItem[];
  education: EducationItem[];
  projects: ProjectItem[];
  certifications: string[];
  ats_keywords_integrated: string[];
  unclaimed_missing_skills: string[];
  estimated_new_score: number;
  integrity_note: string;
  markdown_text: string;
}

export interface CareerCopilotBundle {
  match_id: string;
  resume_id: string;
  job_title: string;
  company: string;
  job_landing_strategy: JobLandingStrategy;
  interview_questions: InterviewQuestionItem[];
  tailored_resume: TailoredResumeDocument;
  engine_mode: string;
  model_used?: string | null;
  created_at: string;
}

export interface UserProfile {
  id: string;
  name: string;
  email: string;
  role_title?: string | null;
  avatar_url?: string | null;
  google_email?: string | null;
  auth_provider?: string;
  created_at: string;
}

export interface AuthResponse {
  token: string;
  user: UserProfile;
}

export interface AuthConfig {
  google_enabled: boolean;
  google_client_id: string;
}

export interface ResumeSectionFeedback {
  section: string;
  status: 'Strong' | 'Needs Polish' | 'Missing';
  feedback: string;
  action_items: string[];
}

export interface BulletRewriteSuggestion {
  experience_title: string;
  company: string;
  original_bullet: string;
  suggested_bullet: string;
  reason: string;
  impact_tag: 'Quantify Impact' | 'Action Verb' | 'Clarity' | 'ATS Keywords';
}

export interface SuggestedTargetRole {
  role_title: string;
  fit_reason: string;
  matching_strengths: string[];
}

export interface ResumeSuggestionReport {
  resume_id: string;
  candidate_name: string;
  overall_ats_score: number;
  overall_grade: 'Excellent' | 'Strong' | 'Good' | 'Needs Work';
  executive_summary: string;
  top_strengths: string[];
  critical_improvements: string[];
  suggested_headline: string;
  suggested_summary: string;
  section_feedback: ResumeSectionFeedback[];
  bullet_rewrites: BulletRewriteSuggestion[];
  missing_resume_sections: string[];
  skills_to_highlight_or_add: string[];
  suggested_target_roles: SuggestedTargetRole[];
  engine_mode: string;
  model_used?: string | null;
  created_at: string;
}

export interface UserProfile {
  id: string;
  name: string;
  email: string;
  role_title?: string | null;
  avatar_url?: string | null;
  google_email?: string | null;
  auth_provider?: string;
  created_at: string;
}

export interface AuthResponse {
  token: string;
  user: UserProfile;
}

export interface AuthConfig {
  google_enabled: boolean;
  google_client_id: string;
}
