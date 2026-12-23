import React from 'react';
import { GitCompare, ArrowRight } from 'lucide-react';
import type { SectionChange } from '../types';

interface ResumeDiffViewProps {
  changes: SectionChange[];
  originalText: string;
  tailoredText: string;
}

export const ResumeDiffView: React.FC<ResumeDiffViewProps> = ({
  changes,
  originalText,
  tailoredText,
}) => {
  return (
    <div className="space-y-5">
      <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-5 space-y-4">
        <div className="flex items-center gap-2.5">
          <div className="p-2 rounded-lg bg-indigo-500/15 text-indigo-400">
            <GitCompare className="w-5 h-5" />
          </div>
          <div>
            <h3 className="font-semibold text-slate-100">Section-by-Section Tailoring Changes</h3>
            <p className="text-xs text-slate-400">
              Every update made to align your older resume with the new job description
            </p>
          </div>
        </div>

        {changes.length === 0 ? (
          <p className="text-sm text-slate-400">
            Your original resume was already closely aligned with this job description.
          </p>
        ) : (
          <div className="space-y-3.5">
            {changes.map((chg, idx) => (
              <div
                key={idx}
                className="rounded-xl border border-slate-800 bg-slate-950/70 p-4 space-y-3"
              >
                <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-1">
                  <span className="text-sm font-semibold text-indigo-300">{chg.section}</span>
                  <span className="text-xs text-slate-400">{chg.reason}</span>
                </div>
                <div className="grid grid-cols-1 lg:grid-cols-2 gap-3">
                  <div className="rounded-lg border border-rose-500/20 bg-rose-950/20 p-3">
                    <div className="text-[11px] font-semibold uppercase tracking-wider text-rose-400 mb-1.5">
                      Before (Original)
                    </div>
                    <pre className="text-xs text-slate-300 whitespace-pre-wrap font-sans leading-relaxed">
                      {chg.before}
                    </pre>
                  </div>
                  <div className="rounded-lg border border-emerald-500/20 bg-emerald-950/20 p-3">
                    <div className="text-[11px] font-semibold uppercase tracking-wider text-emerald-400 mb-1.5 flex items-center gap-1">
                      <ArrowRight className="w-3 h-3" /> After (Tailored)
                    </div>
                    <pre className="text-xs text-slate-100 whitespace-pre-wrap font-sans leading-relaxed">
                      {chg.after}
                    </pre>
                  </div>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Full Side-by-Side Plain Text Comparison */}
      <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-5 space-y-3">
        <h3 className="font-semibold text-slate-100 text-sm">Full Side-by-Side Resume Comparison</h3>
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
          <div className="space-y-1.5">
            <div className="text-xs font-semibold text-slate-400">Original Resume</div>
            <pre className="rounded-xl border border-slate-800 bg-slate-950 p-4 text-xs text-slate-400 whitespace-pre-wrap font-mono leading-relaxed max-h-[520px] overflow-auto">
              {originalText}
            </pre>
          </div>
          <div className="space-y-1.5">
            <div className="text-xs font-semibold text-emerald-400">Tailored ATS-Ready Resume</div>
            <pre className="rounded-xl border border-emerald-500/30 bg-slate-950 p-4 text-xs text-slate-200 whitespace-pre-wrap font-mono leading-relaxed max-h-[520px] overflow-auto">
              {tailoredText}
            </pre>
          </div>
        </div>
      </div>
    </div>
  );
};
