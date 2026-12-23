export interface ContactInfo {
  name: string;
  email: string;
  phone: string;
  location: string;
  linkedin: string;
  github: string;
  portfolio: string;
}

export interface ExperienceItem {
  role: string;
  company: string;
  location: string;
  dates: string;
  bullets: string[];
}

export interface ProjectItem {
  name: string;
  tech_stack: string;
  dates: string;
  bullets: string[];
}

export interface EducationItem {
  degree: string;
  institution: string;
  dates: string;
  details: string;
}

export interface ResumeData {
  contact: ContactInfo;
  headline: string;
  summary: string;
  skills: string[];
  experience: ExperienceItem[];
  projects: ProjectItem[];
  education: EducationItem[];
  certifications: string[];
  raw_text: string;
}

export interface JDAnalysis {
  target_role: string;
  company: string;
  seniority: string;
  required_skills: string[];
  preferred_skills: string[];
  soft_skills: string[];
  action_keywords: string[];
  domain_phrases: string[];
  responsibilities: string[];
}

export interface CheckResult {
  id: string;
  name: string;
  category: 'ATS Parsing' | 'Keyword Match' | 'Impact & Verbs' | 'Formatting & Readability';
  status: 'pass' | 'warn' | 'fail';
  score: number;
  max_score: number;
  message: string;
  recommendation: string;
}

export interface OnlineTestSimulation {
  platform: string;
  description: string;
  status: 'PASS' | 'BORDERLINE' | 'FAIL';
  score: number;
  threshold: number;
  details: string;
}

export interface CategoryScore {
  category: string;
  score: number;
  max_score: number;
  percentage: number;
}

export interface ATSReport {
  overall_score: number;
  grade: string;
  pass_probability: number;
  passed_all_online_tests: boolean;
  category_scores: CategoryScore[];
  checks: CheckResult[];
  online_tests: OnlineTestSimulation[];
  matched_skills: string[];
  missing_required_skills: string[];
  missing_preferred_skills: string[];
  matched_keywords: string[];
  missing_keywords: string[];
  word_count: number;
  quantified_bullet_ratio: number;
  action_verb_ratio: number;
  top_recommendations: string[];
}

export interface SectionChange {
  section: string;
  before: string;
  after: string;
  reason: string;
}

export interface TailorResponse {
  engine_used: string;
  jd_analysis: JDAnalysis;
  original_resume: ResumeData;
  tailored_resume: ResumeData;
  original_text: string;
  tailored_text: string;
  original_report: ATSReport;
  tailored_report: ATSReport;
  score_delta: number;
  changes: SectionChange[];
  honest_gap_notes: string[];
}

export interface AnalyzeResponse {
  jd_analysis: JDAnalysis;
  parsed_resume: ResumeData;
  report: ATSReport;
}

export type AIProvider = 'auto' | 'offline' | 'gemini' | 'openai';
