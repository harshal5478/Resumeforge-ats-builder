import React, { useState } from 'react';
import { RefreshCw, Plus, X, Loader2, Check, Copy, Download, FileCheck2, Award, BarChart3 } from 'lucide-react';
import type { ATSReport, ResumeData } from '../types';

interface ResumeEditorPreviewProps {
  resume: ResumeData;
  onChange: (updated: ResumeData) => void;
  onRescore: () => void;
  rescoring: boolean;
  tailoredText: string;
  honestGapNotes?: string[];
  tailoredReport: ATSReport;
  originalScore: number;
  onExport: (format: 'pdf' | 'docx') => void;
  exporting: 'pdf' | 'docx' | null;
  onOpenScoreTab: () => void;
  scoreStale?: boolean;
}

export const ResumeEditorPreview: React.FC<ResumeEditorPreviewProps> = ({
  resume,
  onChange,
  onRescore,
  rescoring,
  tailoredText,
  honestGapNotes = [],
  tailoredReport,
  originalScore,
  onExport,
  exporting,
  onOpenScoreTab,
  scoreStale = false,
}) => {
  const [newSkill, setNewSkill] = useState('');
  const [copied, setCopied] = useState(false);

  const addSkill = () => {
    const trimmed = newSkill.trim();
    if (!trimmed) return;
    if (!resume.skills.some((s) => s.toLowerCase() === trimmed.toLowerCase())) {
      onChange({ ...resume, skills: [...resume.skills, trimmed] });
    }
    setNewSkill('');
  };

  const removeSkill = (skill: string) => {
    onChange({ ...resume, skills: resume.skills.filter((s) => s !== skill) });
  };

  const updateBullet = (expIdx: number, bulletIdx: number, value: string) => {
    const nextExp = resume.experience.map((exp, i) => {
      if (i !== expIdx) return exp;
      const bullets = exp.bullets.map((b, j) => (j === bulletIdx ? value : b));
      return { ...exp, bullets };
    });
    onChange({ ...resume, experience: nextExp });
  };

  const updateProjectBullet = (projIdx: number, bulletIdx: number, value: string) => {
    const nextProj = resume.projects.map((proj, i) => {
      if (i !== projIdx) return proj;
      const bullets = proj.bullets.map((b, j) => (j === bulletIdx ? value : b));
      return { ...proj, bullets };
    });
    onChange({ ...resume, projects: nextProj });
  };

  const handleCopy = async () => {
    await navigator.clipboard.writeText(tailoredText);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  return (
    <div className="grid grid-cols-1 xl:grid-cols-2 gap-5">
      {/* Left: Interactive Editor */}
      <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-5 space-y-4">
        <div className="flex items-center justify-between gap-3">
          <div>
            <h3 className="font-semibold text-slate-100">Edit Tailored Resume</h3>
            <p className="text-xs text-slate-400">Refine any wording or add verified skills, then re-run ATS tests</p>
          </div>
          <button
            type="button"
            onClick={onRescore}
            disabled={rescoring}
            className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-indigo-600 hover:bg-indigo-500 text-white text-xs font-semibold transition disabled:opacity-50"
          >
            {rescoring ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <RefreshCw className="w-3.5 h-3.5" />}
            Re-Test ATS Score
          </button>
        </div>

        {honestGapNotes.length > 0 && (
          <div className="rounded-xl border border-amber-500/30 bg-amber-500/10 p-3 space-y-1">
            <div className="text-[11px] font-semibold text-amber-300 uppercase tracking-wider">
              Review Notes Before Exporting
            </div>
            {honestGapNotes.map((note, idx) => (
              <p key={idx} className="text-xs text-amber-100/90 leading-relaxed">
                • {note}
              </p>
            ))}
          </div>
        )}

        {/* Contact Info */}
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
          <div className="space-y-1">
            <label className="text-xs font-medium text-slate-400">Full Name</label>
            <input
              type="text"
              value={resume.contact.name}
              onChange={(e) => onChange({ ...resume, contact: { ...resume.contact, name: e.target.value } })}
              className="w-full rounded-xl bg-slate-950 border border-slate-800 px-3 py-1.5 text-xs text-slate-100 focus:outline-none focus:ring-2 focus:ring-indigo-500/50"
            />
          </div>
          <div className="space-y-1">
            <label className="text-xs font-medium text-slate-400">Email</label>
            <input
              type="text"
              value={resume.contact.email}
              onChange={(e) => onChange({ ...resume, contact: { ...resume.contact, email: e.target.value } })}
              className="w-full rounded-xl bg-slate-950 border border-slate-800 px-3 py-1.5 text-xs text-slate-100 focus:outline-none focus:ring-2 focus:ring-indigo-500/50"
            />
          </div>
          <div className="space-y-1">
            <label className="text-xs font-medium text-slate-400">Phone</label>
            <input
              type="text"
              value={resume.contact.phone}
              onChange={(e) => onChange({ ...resume, contact: { ...resume.contact, phone: e.target.value } })}
              className="w-full rounded-xl bg-slate-950 border border-slate-800 px-3 py-1.5 text-xs text-slate-100 focus:outline-none focus:ring-2 focus:ring-indigo-500/50"
            />
          </div>
          <div className="space-y-1">
            <label className="text-xs font-medium text-slate-400">LinkedIn / GitHub URL</label>
            <input
              type="text"
              placeholder="linkedin.com/in/yourname"
              value={resume.contact.linkedin || resume.contact.github}
              onChange={(e) => onChange({ ...resume, contact: { ...resume.contact, linkedin: e.target.value } })}
              className="w-full rounded-xl bg-slate-950 border border-slate-800 px-3 py-1.5 text-xs text-slate-100 focus:outline-none focus:ring-2 focus:ring-indigo-500/50"
            />
          </div>
        </div>

        {/* Headline */}
        <div className="space-y-1">
          <label className="text-xs font-medium text-slate-400">Target Headline</label>
          <input
            type="text"
            value={resume.headline}
            onChange={(e) => onChange({ ...resume, headline: e.target.value })}
            className="w-full rounded-xl bg-slate-950 border border-slate-800 px-3 py-2 text-sm text-slate-100 focus:outline-none focus:ring-2 focus:ring-indigo-500/50"
          />
        </div>

        {/* Summary */}
        <div className="space-y-1">
          <label className="text-xs font-medium text-slate-400">Professional Summary</label>
          <textarea
            rows={4}
            value={resume.summary}
            onChange={(e) => onChange({ ...resume, summary: e.target.value })}
            className="w-full rounded-xl bg-slate-950 border border-slate-800 px-3 py-2 text-sm text-slate-100 focus:outline-none focus:ring-2 focus:ring-indigo-500/50 leading-relaxed"
          />
        </div>

        {/* Skills */}
        <div className="space-y-2">
          <label className="text-xs font-medium text-slate-400">Technical Skills</label>
          <div className="flex flex-wrap gap-1.5">
            {resume.skills.map((sk) => (
              <span
                key={sk}
                className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg text-xs bg-slate-800 text-slate-200 border border-slate-700"
              >
                {sk}
                <button
                  type="button"
                  onClick={() => removeSkill(sk)}
                  className="text-slate-400 hover:text-rose-400"
                  aria-label={`Remove ${sk}`}
                >
                  <X className="w-3 h-3" />
                </button>
              </span>
            ))}
          </div>
          <div className="flex gap-2">
            <input
              type="text"
              value={newSkill}
              onChange={(e) => setNewSkill(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === 'Enter') {
                  e.preventDefault();
                  addSkill();
                }
              }}
              placeholder="Add a verified skill (e.g. Redis, Kubernetes)..."
              className="flex-1 rounded-xl bg-slate-950 border border-slate-800 px-3 py-1.5 text-xs text-slate-100 focus:outline-none focus:ring-2 focus:ring-indigo-500/50"
            />
            <button
              type="button"
              onClick={addSkill}
              className="inline-flex items-center gap-1 px-3 py-1.5 rounded-xl bg-slate-800 hover:bg-slate-700 text-xs text-slate-200 font-medium"
            >
              <Plus className="w-3.5 h-3.5" /> Add
            </button>
          </div>
        </div>

        {/* Experience Bullets */}
        {resume.experience.length > 0 && (
          <div className="space-y-3">
            <label className="text-xs font-medium text-slate-400">Work Experience & Internship Bullets</label>
            {resume.experience.map((exp, expIdx) => (
              <div key={expIdx} className="rounded-xl border border-slate-800 bg-slate-950/60 p-3 space-y-2">
                <div className="text-xs font-semibold text-slate-200">
                  {exp.role} {exp.company ? `— ${exp.company}` : ''} {exp.dates ? `(${exp.dates})` : ''}
                </div>
                {exp.bullets.map((b, bIdx) => (
                  <textarea
                    key={bIdx}
                    rows={2}
                    value={b}
                    onChange={(e) => updateBullet(expIdx, bIdx, e.target.value)}
                    className="w-full rounded-lg bg-slate-900 border border-slate-800 px-2.5 py-1.5 text-xs text-slate-200 focus:outline-none focus:ring-1 focus:ring-indigo-500/50"
                  />
                ))}
              </div>
            ))}
          </div>
        )}

        {/* Project Bullets */}
        {resume.projects.length > 0 && (
          <div className="space-y-3">
            <label className="text-xs font-medium text-slate-400">Project Bullets</label>
            {resume.projects.map((proj, pIdx) => (
              <div key={pIdx} className="rounded-xl border border-slate-800 bg-slate-950/60 p-3 space-y-2">
                <div className="text-xs font-semibold text-slate-200">
                  {proj.name} {proj.tech_stack ? `| ${proj.tech_stack}` : ''}
                </div>
                {proj.bullets.map((b, bIdx) => (
                  <textarea
                    key={bIdx}
                    rows={2}
                    value={b}
                    onChange={(e) => updateProjectBullet(pIdx, bIdx, e.target.value)}
                    className="w-full rounded-lg bg-slate-900 border border-slate-800 px-2.5 py-1.5 text-xs text-slate-200 focus:outline-none focus:ring-1 focus:ring-indigo-500/50"
                  />
                ))}
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Right: Clean ATS Paper Preview + New Resume Score & Download */}
      <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-5 space-y-3">
        <div className="rounded-xl border border-emerald-500/30 bg-emerald-500/10 p-3.5 flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-3">
            <div className="p-2 rounded-lg bg-emerald-500/20 text-emerald-300">
              <Award className="w-5 h-5" />
            </div>
            <div>
              <div className="text-[11px] font-semibold uppercase tracking-wider text-emerald-300">
                New Resume ATS Score {scoreStale ? '(Edited — click Re-Test or Download to refresh)' : ''}
              </div>
              <div className="flex items-baseline gap-2">
                <span className="text-2xl font-extrabold text-white">{tailoredReport.overall_score}/100</span>
                <span className="text-xs font-semibold text-emerald-300">Grade {tailoredReport.grade}</span>
                <span className="text-xs text-slate-300">
                  (vs {originalScore}/100 old •{' '}
                  {tailoredReport.online_tests.filter((t) => t.status === 'PASS').length}/
                  {tailoredReport.online_tests.length} online tests passed)
                </span>
              </div>
            </div>
          </div>
          <button
            type="button"
            onClick={onOpenScoreTab}
            className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-slate-900/80 hover:bg-slate-800 border border-slate-700 text-xs font-medium text-indigo-300 transition"
          >
            <BarChart3 className="w-3.5 h-3.5" />
            View Full Score Report
          </button>
        </div>

        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            <h3 className="font-semibold text-slate-100 text-sm">New Tailored Resume</h3>
            <span className="px-2 py-0.5 rounded-md bg-indigo-500/15 border border-indigo-500/30 text-[11px] font-medium text-indigo-300">
              1-Page Professional Format
            </span>
          </div>
          <div className="flex flex-wrap items-center gap-2">
            <button
              type="button"
              onClick={handleCopy}
              className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-xs text-slate-200"
            >
              {copied ? <Check className="w-3.5 h-3.5 text-emerald-400" /> : <Copy className="w-3.5 h-3.5" />}
              {copied ? 'Copied!' : 'Copy Text'}
            </button>
            <button
              type="button"
              disabled={exporting !== null}
              onClick={() => onExport('docx')}
              className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-sky-600 hover:bg-sky-500 text-xs font-semibold text-white transition disabled:opacity-50"
            >
              <FileCheck2 className="w-3.5 h-3.5" />
              {exporting === 'docx' ? 'Exporting...' : 'Download Word (.DOCX)'}
            </button>
            <button
              type="button"
              disabled={exporting !== null}
              onClick={() => onExport('pdf')}
              className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-xs font-semibold text-white transition disabled:opacity-50"
            >
              <Download className="w-3.5 h-3.5" />
              {exporting === 'pdf' ? 'Exporting...' : 'Download PDF'}
            </button>
          </div>
        </div>

        <div className="rounded-xl bg-white text-slate-900 px-7 py-6 shadow-inner space-y-3 text-[12.5px] leading-snug max-h-[820px] overflow-auto">
          <div className="text-center border-b border-slate-300 pb-2.5 space-y-0.5">
            <h2 className="text-xl font-bold tracking-tight text-slate-950">{resume.contact.name || 'Candidate Name'}</h2>
            {resume.headline && <p className="text-xs font-bold text-blue-900">{resume.headline}</p>}
            <p className="text-[11px] text-slate-600">
              {[
                resume.contact.email,
                resume.contact.phone,
                resume.contact.location,
                resume.contact.linkedin,
                resume.contact.github,
              ]
                .filter(Boolean)
                .join('  •  ')}
            </p>
          </div>

          {resume.summary && (
            <div>
              <h4 className="text-[11px] font-bold uppercase tracking-wider text-blue-900 border-b border-blue-900 pb-0.5 mb-1">
                Professional Summary
              </h4>
              <p className="text-[11.5px] text-slate-800 leading-relaxed">{resume.summary}</p>
            </div>
          )}

          {resume.skills.length > 0 && (
            <div>
              <h4 className="text-[11px] font-bold uppercase tracking-wider text-blue-900 border-b border-blue-900 pb-0.5 mb-1">
                Technical Skills
              </h4>
              <p className="text-[11.5px] text-slate-800">
                <strong className="text-slate-900">Core Stack &amp; Competencies: </strong>
                {resume.skills.join(', ')}
              </p>
            </div>
          )}

          {resume.experience.length > 0 && (
            <div>
              <h4 className="text-[11px] font-bold uppercase tracking-wider text-blue-900 border-b border-blue-900 pb-0.5 mb-1.5">
                Work Experience
              </h4>
              <div className="space-y-2.5">
                {resume.experience.map((exp, idx) => (
                  <div key={idx}>
                    <div className="flex flex-wrap justify-between items-baseline text-[11.5px] text-slate-900">
                      <span>
                        <strong className="font-bold">{exp.role}</strong>
                        {exp.company ? <span className="text-slate-700"> — {exp.company}</span> : ''}
                      </span>
                      <span className="text-[11px] italic text-slate-600">{exp.dates}</span>
                    </div>
                    <ul className="list-disc pl-4 mt-0.5 space-y-0.5 text-[11.5px] text-slate-800">
                      {exp.bullets.map((b, bi) => (
                        <li key={bi}>{b}</li>
                      ))}
                    </ul>
                  </div>
                ))}
              </div>
            </div>
          )}

          {resume.projects.length > 0 && (
            <div>
              <h4 className="text-[11px] font-bold uppercase tracking-wider text-blue-900 border-b border-blue-900 pb-0.5 mb-1.5">
                Key Projects
              </h4>
              <div className="space-y-2">
                {resume.projects.map((proj, idx) => (
                  <div key={idx}>
                    <div className="flex flex-wrap justify-between items-baseline text-[11.5px] text-slate-900">
                      <span>
                        <strong className="font-bold">{proj.name}</strong>
                        {proj.tech_stack ? <span className="text-slate-700"> — {proj.tech_stack}</span> : ''}
                      </span>
                      {proj.dates && <span className="text-[11px] italic text-slate-600">{proj.dates}</span>}
                    </div>
                    <ul className="list-disc pl-4 mt-0.5 space-y-0.5 text-[11.5px] text-slate-800">
                      {proj.bullets.map((b, bi) => (
                        <li key={bi}>{b}</li>
                      ))}
                    </ul>
                  </div>
                ))}
              </div>
            </div>
          )}

          {resume.education.length > 0 && (
            <div>
              <h4 className="text-[11px] font-bold uppercase tracking-wider text-blue-900 border-b border-blue-900 pb-0.5 mb-1">
                Education
              </h4>
              <div className="space-y-1">
                {resume.education.map((edu, idx) => (
                  <div key={idx} className="flex flex-wrap justify-between items-baseline text-[11.5px] text-slate-800">
                    <span>
                      <strong className="font-bold text-slate-900">{edu.degree}</strong>
                      {[edu.institution, edu.details].filter(Boolean).length > 0
                        ? ` — ${[edu.institution, edu.details].filter(Boolean).join(' | ')}`
                        : ''}
                    </span>
                    {edu.dates && <span className="text-[11px] italic text-slate-600">{edu.dates}</span>}
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
