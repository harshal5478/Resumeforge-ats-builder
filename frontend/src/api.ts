import type { AIProvider, AnalyzeResponse, ATSReport, ResumeData, TailorResponse } from './types';

const API_BASE = import.meta.env.VITE_API_BASE || '/api';

async function handleJson<T>(res: Response): Promise<T> {
  if (!res.ok) {
    let detail = `Request failed (${res.status})`;
    try {
      const err = await res.json();
      detail = err.detail || detail;
    } catch {
      // ignore json parse error
    }
    throw new Error(detail);
  }
  return res.json() as Promise<T>;
}

export async function fetchSamples(): Promise<{ resume_text: string; job_description: string }> {
  const res = await fetch(`${API_BASE}/samples`);
  return handleJson(res);
}

export async function uploadResumeFile(file: File): Promise<{ filename: string; resume_text: string }> {
  const form = new FormData();
  form.append('file', file);
  const res = await fetch(`${API_BASE}/parse-file`, {
    method: 'POST',
    body: form,
  });
  return handleJson(res);
}

export async function analyzeResume(resume_text: string, job_description: string): Promise<AnalyzeResponse> {
  const res = await fetch(`${API_BASE}/analyze`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ resume_text, job_description }),
  });
  return handleJson(res);
}

export async function tailorResume(params: {
  resume_text: string;
  job_description: string;
  provider: AIProvider;
  api_key?: string;
  allow_skill_suggestions: boolean;
}): Promise<TailorResponse> {
  const res = await fetch(`${API_BASE}/tailor`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(params),
  });
  return handleJson(res);
}

export async function rescoreResume(
  resume: ResumeData,
  job_description: string
): Promise<{ tailored_text: string; report: ATSReport }> {
  const res = await fetch(`${API_BASE}/rescore`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ resume, job_description }),
  });
  return handleJson(res);
}

export async function downloadExport(
  format: 'pdf' | 'docx',
  resume: ResumeData,
  filenamePrefix: string
): Promise<void> {
  const res = await fetch(`${API_BASE}/export/${format}`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ resume, filename_prefix: filenamePrefix }),
  });
  if (!res.ok) {
    throw new Error(`Export failed (${res.status})`);
  }
  const blob = await res.blob();
  const url = window.URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = `${filenamePrefix}.${format}`;
  document.body.appendChild(a);
  a.click();
  a.remove();
  window.URL.revokeObjectURL(url);
}
