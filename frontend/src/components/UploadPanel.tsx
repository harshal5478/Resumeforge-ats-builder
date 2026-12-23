import React, { useRef, useState } from 'react';
import { FileUp, FileText, Briefcase, Sparkles, ShieldCheck, KeyRound, Loader2 } from 'lucide-react';
import { uploadResumeFile } from '../api';
import type { AIProvider } from '../types';

interface UploadPanelProps {
  resumeText: string;
  setResumeText: (val: string) => void;
  jobDescription: string;
  setJobDescription: (val: string) => void;
  provider: AIProvider;
  setProvider: (val: AIProvider) => void;
  apiKey: string;
  setApiKey: (val: string) => void;
  allowSkillSuggestions: boolean;
  setAllowSkillSuggestions: (val: boolean) => void;
  uploadedFilename: string;
  setUploadedFilename: (val: string) => void;
  loading: boolean;
  onTailor: () => void;
  onAnalyzeOnly: () => void;
}

export const UploadPanel: React.FC<UploadPanelProps> = ({
  resumeText,
  setResumeText,
  jobDescription,
  setJobDescription,
  provider,
  setProvider,
  apiKey,
  setApiKey,
  allowSkillSuggestions,
  setAllowSkillSuggestions,
  uploadedFilename,
  setUploadedFilename,
  loading,
  onTailor,
  onAnalyzeOnly,
}) => {
  const fileInputRef = useRef<HTMLInputElement>(null);
  const [dragging, setDragging] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [uploadError, setUploadError] = useState('');

  const handleFile = async (file: File) => {
    setUploadError('');
    setUploading(true);
    try {
      const res = await uploadResumeFile(file);
      setResumeText(res.resume_text);
      setUploadedFilename(res.filename);
    } catch (err) {
      setUploadError(err instanceof Error ? err.message : 'Failed to parse resume file.');
    } finally {
      setUploading(false);
    }
  };

  const onDrop = (e: React.DragEvent) => {
    e.preventDefault();
    setDragging(false);
    const file = e.dataTransfer.files?.[0];
    if (file) void handleFile(file);
  };

  const canSubmit = resumeText.trim().length > 20 && jobDescription.trim().length > 20 && !loading;

  return (
    <div className="space-y-5">
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        {/* Left: Resume Upload + Text */}
        <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-5 flex flex-col gap-3 shadow-xl">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2.5">
              <div className="p-2 rounded-lg bg-indigo-500/15 text-indigo-400">
                <FileText className="w-5 h-5" />
              </div>
              <div>
                <h2 className="font-semibold text-slate-100">1. Your Older Resume</h2>
                <p className="text-xs text-slate-400">Upload PDF, DOCX, TXT or paste directly</p>
              </div>
            </div>
            {uploadedFilename && (
              <span className="text-xs px-2.5 py-1 rounded-full bg-emerald-500/15 text-emerald-300 border border-emerald-500/30">
                {uploadedFilename}
              </span>
            )}
          </div>

          <div
            onDragOver={(e) => {
              e.preventDefault();
              setDragging(true);
            }}
            onDragLeave={() => setDragging(false)}
            onDrop={onDrop}
            onClick={() => fileInputRef.current?.click()}
            className={`cursor-pointer rounded-xl border-2 border-dashed p-4 text-center transition-all ${
              dragging
                ? 'border-indigo-400 bg-indigo-500/10'
                : 'border-slate-700 hover:border-indigo-500/60 hover:bg-slate-800/50'
            }`}
          >
            <input
              ref={fileInputRef}
              type="file"
              accept=".pdf,.docx,.txt,.md"
              className="hidden"
              onChange={(e) => {
                const file = e.target.files?.[0];
                if (file) void handleFile(file);
              }}
            />
            <div className="flex items-center justify-center gap-2 text-sm text-slate-300">
              {uploading ? (
                <>
                  <Loader2 className="w-4 h-4 animate-spin text-indigo-400" />
                  <span>Extracting text from resume...</span>
                </>
              ) : (
                <>
                  <FileUp className="w-4 h-4 text-indigo-400" />
                  <span>
                    <span className="font-medium text-indigo-300">Click to upload</span> or drag & drop (.PDF, .DOCX, .TXT)
                  </span>
                </>
              )}
            </div>
          </div>

          {uploadError && (
            <div className="text-xs text-rose-300 bg-rose-500/10 border border-rose-500/30 rounded-lg px-3 py-2">
              {uploadError}
            </div>
          )}

          <textarea
            value={resumeText}
            onChange={(e) => setResumeText(e.target.value)}
            placeholder="Paste your existing resume text here (or upload a file above)..."
            rows={12}
            className="w-full rounded-xl bg-slate-950/90 border border-slate-800 px-3.5 py-3 text-sm text-slate-200 placeholder-slate-500 focus:outline-none focus:ring-2 focus:ring-indigo-500/60 font-mono leading-relaxed"
          />
          <div className="flex justify-between text-xs text-slate-500">
            <span>{resumeText ? `${resumeText.trim().split(/\s+/).length} words` : '0 words'}</span>
            <span>Parsed automatically into ATS sections</span>
          </div>
        </div>

        {/* Right: Job Description */}
        <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-5 flex flex-col gap-3 shadow-xl">
          <div className="flex items-center gap-2.5">
            <div className="p-2 rounded-lg bg-violet-500/15 text-violet-400">
              <Briefcase className="w-5 h-5" />
            </div>
            <div>
              <h2 className="font-semibold text-slate-100">2. Target Job Description</h2>
              <p className="text-xs text-slate-400">Paste the full job posting (title, requirements, preferred skills)</p>
            </div>
          </div>

          <textarea
            value={jobDescription}
            onChange={(e) => setJobDescription(e.target.value)}
            placeholder="Paste the job title, responsibilities, and required/preferred qualifications here..."
            rows={15}
            className="w-full flex-1 rounded-xl bg-slate-950/90 border border-slate-800 px-3.5 py-3 text-sm text-slate-200 placeholder-slate-500 focus:outline-none focus:ring-2 focus:ring-violet-500/60 leading-relaxed"
          />
          <div className="flex justify-between text-xs text-slate-500">
            <span>{jobDescription ? `${jobDescription.trim().split(/\s+/).length} words` : '0 words'}</span>
            <span>Extracts hard skills, soft skills & ATS keywords</span>
          </div>
        </div>
      </div>

      {/* Engine Config + Action Bar */}
      <div className="rounded-2xl border border-slate-800 bg-slate-900/80 p-4 flex flex-col lg:flex-row items-stretch lg:items-center justify-between gap-4">
        <div className="flex flex-wrap items-center gap-3">
          <div className="flex items-center gap-2">
            <span className="text-xs font-medium text-slate-400 uppercase tracking-wider">Tailoring Engine:</span>
            <select
              value={provider}
              onChange={(e) => setProvider(e.target.value as AIProvider)}
              className="rounded-lg bg-slate-950 border border-slate-700 px-3 py-1.5 text-sm text-slate-200 focus:outline-none focus:ring-2 focus:ring-indigo-500/50"
            >
              <option value="auto">Hybrid Auto (AI if key provided, else Offline ATS)</option>
              <option value="offline">100% Offline ATS Engine (No API Key)</option>
              <option value="gemini">Google Gemini AI</option>
              <option value="openai">OpenAI GPT</option>
            </select>
          </div>

          {provider !== 'offline' && (
            <div className="flex items-center gap-2 bg-slate-950 border border-slate-800 rounded-lg px-3 py-1.5">
              <KeyRound className="w-3.5 h-3.5 text-slate-400" />
              <input
                type="password"
                value={apiKey}
                onChange={(e) => setApiKey(e.target.value)}
                placeholder={
                  provider === 'gemini'
                    ? 'Optional Gemini API Key (AIza...)'
                    : provider === 'openai'
                    ? 'Optional OpenAI API Key (sk-...)'
                    : 'Optional Gemini / OpenAI Key'
                }
                className="bg-transparent text-sm text-slate-200 placeholder-slate-500 focus:outline-none w-48"
              />
            </div>
          )}

          <select
            value={allowSkillSuggestions ? 'reframe' : 'strict'}
            onChange={(e) => setAllowSkillSuggestions(e.target.value === 'reframe')}
            title="Choose whether to reframe & include target JD keywords in the new resume draft"
            className="rounded-lg bg-slate-950 border border-slate-700 px-3 py-1.5 text-sm text-slate-200 focus:outline-none focus:ring-2 focus:ring-indigo-500/50"
          >
            <option value="reframe">Mode: Create JD-Tailored Draft (Recommended)</option>
            <option value="strict">Mode: Strict Existing-Skills Only</option>
          </select>
        </div>

        <div className="flex flex-wrap items-center gap-3">
          <button
            type="button"
            disabled={!canSubmit}
            onClick={onAnalyzeOnly}
            className="inline-flex items-center justify-center gap-2 px-4 py-2.5 rounded-xl border border-slate-700 bg-slate-800/80 hover:bg-slate-800 text-slate-200 text-sm font-medium transition disabled:opacity-40 disabled:cursor-not-allowed"
          >
            <ShieldCheck className="w-4 h-4 text-emerald-400" />
            Test Current Score Only
          </button>

          <button
            type="button"
            disabled={!canSubmit}
            onClick={onTailor}
            className="inline-flex items-center justify-center gap-2 px-5 py-2.5 rounded-xl bg-gradient-to-r from-indigo-600 to-violet-600 hover:from-indigo-500 hover:to-violet-500 text-white text-sm font-semibold shadow-lg shadow-indigo-500/20 transition disabled:opacity-40 disabled:cursor-not-allowed"
          >
            {loading ? (
              <>
                <Loader2 className="w-4 h-4 animate-spin" />
                Tailoring & Running ATS Tests...
              </>
            ) : (
              <>
                <Sparkles className="w-4 h-4" />
                Auto-Tailor Resume & Run All Tests
              </>
            )}
          </button>
        </div>
      </div>
    </div>
  );
};
