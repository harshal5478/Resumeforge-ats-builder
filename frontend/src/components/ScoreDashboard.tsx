import React from 'react';
import {
  TrendingUp,
  CheckCircle2,
  AlertTriangle,
  XCircle,
  Target,
  AlertCircle,
  Award,
} from 'lucide-react';
import type { ATSReport, JDAnalysis } from '../types';
import { OnlineTestsPanel } from './OnlineTestsPanel';

interface ScoreDashboardProps {
  tailoredReport: ATSReport;
  originalReport?: ATSReport | null;
  jdAnalysis: JDAnalysis;
  honestGapNotes?: string[];
  engineUsed?: string;
}

const scoreColor = (score: number) => {
  if (score >= 82) return 'text-emerald-400';
  if (score >= 68) return 'text-amber-400';
  return 'text-rose-400';
};

const barColor = (pct: number) => {
  if (pct >= 80) return 'bg-emerald-500';
  if (pct >= 60) return 'bg-amber-500';
  return 'bg-rose-500';
};

export const ScoreDashboard: React.FC<ScoreDashboardProps> = ({
  tailoredReport,
  originalReport,
  jdAnalysis,
  honestGapNotes = [],
  engineUsed,
}) => {
  const scoreDelta = originalReport ? tailoredReport.overall_score - originalReport.overall_score : 0;

  return (
    <div className="space-y-5">
      {/* Hero Score Banner */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        {/* Overall Score Card */}
        <div className="rounded-2xl border border-slate-800 bg-gradient-to-br from-slate-900 to-slate-950 p-5 flex items-center justify-between gap-4">
          <div className="space-y-1.5">
            <div className="flex items-center gap-2">
              <Award className="w-4 h-4 text-indigo-400" />
              <span className="text-xs font-medium uppercase tracking-wider text-slate-400">
                {originalReport ? 'Tailored ATS Score' : 'Current ATS Score'}
              </span>
            </div>
            <div className="flex items-baseline gap-2.5">
              <span className={`text-5xl font-extrabold tracking-tight ${scoreColor(tailoredReport.overall_score)}`}>
                {tailoredReport.overall_score}
              </span>
              <span className="text-slate-500 text-lg font-medium">/ 100</span>
              <span className="px-2.5 py-0.5 rounded-lg bg-indigo-500/15 border border-indigo-500/30 text-indigo-300 text-sm font-bold">
                Grade {tailoredReport.grade}
              </span>
            </div>

            {originalReport && (
              <div className="flex items-center gap-2 text-xs">
                <span className="text-slate-400">
                  Original: <strong className="text-slate-200">{originalReport.overall_score}/100</strong>
                </span>
                <span
                  className={`inline-flex items-center gap-1 px-2 py-0.5 rounded-full font-semibold ${
                    scoreDelta >= 0
                      ? 'bg-emerald-500/15 text-emerald-300'
                      : 'bg-rose-500/15 text-rose-300'
                  }`}
                >
                  <TrendingUp className="w-3 h-3" />
                  {scoreDelta >= 0 ? `+${scoreDelta}` : scoreDelta} pts
                </span>
              </div>
            )}

            {engineUsed && (
              <div className="text-xs text-slate-500 pt-1">
                Engine: <span className="text-slate-300">{engineUsed}</span>
              </div>
            )}
          </div>

          <div className="text-right space-y-2 shrink-0">
            <div className="rounded-xl bg-slate-900 border border-slate-800 px-3.5 py-2.5">
              <div className="text-[11px] text-slate-400">ATS Pass Odds</div>
              <div className="text-2xl font-bold text-emerald-400">{tailoredReport.pass_probability}%</div>
            </div>
            <div className="text-[11px] text-slate-400">
              {tailoredReport.word_count} words • {Math.round(tailoredReport.quantified_bullet_ratio * 100)}% metrics
            </div>
          </div>
        </div>

        {/* Category Breakdown */}
        <div className="lg:col-span-2 rounded-2xl border border-slate-800 bg-slate-900/70 p-5 space-y-3.5">
          <div className="flex items-center justify-between">
            <h3 className="font-semibold text-slate-100 text-sm">Category Score Breakdown</h3>
            <span className="text-xs text-slate-400">
              Target: <strong className="text-slate-200">{jdAnalysis.target_role}</strong> ({jdAnalysis.seniority})
            </span>
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3.5">
            {tailoredReport.category_scores.map((cat) => {
              const origCat = originalReport?.category_scores.find((c) => c.category === cat.category);
              const pctDelta = origCat ? cat.percentage - origCat.percentage : 0;
              return (
                <div key={cat.category} className="rounded-xl bg-slate-950/70 border border-slate-800/80 p-3 space-y-2">
                  <div className="flex items-center justify-between text-xs">
                    <span className="font-medium text-slate-200">{cat.category}</span>
                    <div className="flex items-center gap-2">
                      {origCat && pctDelta !== 0 && (
                        <span className={pctDelta > 0 ? 'text-emerald-400' : 'text-rose-400'}>
                          {pctDelta > 0 ? `+${pctDelta}%` : `${pctDelta}%`}
                        </span>
                      )}
                      <span className="font-semibold text-slate-100">
                        {cat.score}/{cat.max_score} ({cat.percentage}%)
                      </span>
                    </div>
                  </div>
                  <div className="h-2 rounded-full bg-slate-800 overflow-hidden">
                    <div
                      className={`h-full rounded-full transition-all duration-500 ${barColor(cat.percentage)}`}
                      style={{ width: `${cat.percentage}%` }}
                    />
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      </div>

      {/* 5 Simulated Online Resume Tests */}
      <OnlineTestsPanel tailoredReport={tailoredReport} originalReport={originalReport} />

      {/* Skills Match & Honest Gap Notes */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-5 space-y-4">
          <div className="flex items-center gap-2">
            <Target className="w-4 h-4 text-indigo-400" />
            <h3 className="font-semibold text-slate-100 text-sm">Job Description Skill Alignment</h3>
          </div>

          <div className="space-y-2">
            <div className="text-xs font-medium text-emerald-400">
              Matched Skills ({tailoredReport.matched_skills.length})
            </div>
            <div className="flex flex-wrap gap-1.5">
              {tailoredReport.matched_skills.length > 0 ? (
                tailoredReport.matched_skills.map((s) => (
                  <span
                    key={s}
                    className="px-2.5 py-1 rounded-lg text-xs font-medium bg-emerald-500/15 text-emerald-300 border border-emerald-500/30"
                  >
                    ✓ {s}
                  </span>
                ))
              ) : (
                <span className="text-xs text-slate-500">No direct JD skills matched yet.</span>
              )}
            </div>
          </div>

          {tailoredReport.missing_required_skills.length > 0 && (
            <div className="space-y-2">
              <div className="text-xs font-medium text-rose-400">
                Missing Required Skills ({tailoredReport.missing_required_skills.length})
              </div>
              <div className="flex flex-wrap gap-1.5">
                {tailoredReport.missing_required_skills.map((s) => (
                  <span
                    key={s}
                    className="px-2.5 py-1 rounded-lg text-xs font-medium bg-rose-500/15 text-rose-300 border border-rose-500/30"
                  >
                    ✕ {s}
                  </span>
                ))}
              </div>
            </div>
          )}

          {tailoredReport.missing_preferred_skills.length > 0 && (
            <div className="space-y-2">
              <div className="text-xs font-medium text-amber-400">
                Missing Preferred Skills ({tailoredReport.missing_preferred_skills.length})
              </div>
              <div className="flex flex-wrap gap-1.5">
                {tailoredReport.missing_preferred_skills.map((s) => (
                  <span
                    key={s}
                    className="px-2.5 py-1 rounded-lg text-xs font-medium bg-amber-500/15 text-amber-300 border border-amber-500/30"
                  >
                    ○ {s}
                  </span>
                ))}
              </div>
            </div>
          )}
        </div>

        {/* Honest Gap Warnings & Top Recommendations */}
        <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-5 space-y-4">
          <div className="flex items-center gap-2">
            <AlertCircle className="w-4 h-4 text-amber-400" />
            <h3 className="font-semibold text-slate-100 text-sm">Truthfulness Guardrails & Actionable Tips</h3>
          </div>

          {honestGapNotes.length > 0 ? (
            <ul className="space-y-2">
              {honestGapNotes.map((note, idx) => (
                <li
                  key={idx}
                  className="text-xs text-amber-200/90 bg-amber-500/10 border border-amber-500/25 rounded-xl px-3.5 py-2.5 leading-relaxed"
                >
                  {note}
                </li>
              ))}
            </ul>
          ) : (
            <div className="text-xs text-emerald-300 bg-emerald-500/10 border border-emerald-500/25 rounded-xl px-3.5 py-2.5">
              Zero skill gaps detected — all required JD skills were backed by your original resume.
            </div>
          )}

          {tailoredReport.top_recommendations.length > 0 && (
            <div className="space-y-1.5">
              <div className="text-xs font-medium text-slate-400">Next Quick Wins:</div>
              <ul className="space-y-1">
                {tailoredReport.top_recommendations.map((rec, i) => (
                  <li key={i} className="text-xs text-slate-300 flex items-start gap-2">
                    <span className="text-indigo-400 mt-0.5">•</span>
                    <span>{rec}</span>
                  </li>
                ))}
              </ul>
            </div>
          )}
        </div>
      </div>

      {/* Granular 14-Point ATS Diagnostic Checks */}
      <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-5 space-y-3">
        <h3 className="font-semibold text-slate-100 text-sm">Detailed 14-Point ATS Diagnostic Audit</h3>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-2.5">
          {tailoredReport.checks.map((chk) => (
            <div
              key={chk.id}
              className="rounded-xl border border-slate-800/80 bg-slate-950/60 p-3 flex items-start gap-3"
            >
              <div className="mt-0.5 shrink-0">
                {chk.status === 'pass' ? (
                  <CheckCircle2 className="w-4 h-4 text-emerald-400" />
                ) : chk.status === 'warn' ? (
                  <AlertTriangle className="w-4 h-4 text-amber-400" />
                ) : (
                  <XCircle className="w-4 h-4 text-rose-400" />
                )}
              </div>
              <div className="flex-1 min-w-0 space-y-1">
                <div className="flex items-center justify-between gap-2">
                  <span className="text-xs font-semibold text-slate-200">{chk.name}</span>
                  <span className="text-xs font-mono text-slate-400">
                    {chk.score}/{chk.max_score}
                  </span>
                </div>
                <p className="text-xs text-slate-400">{chk.message}</p>
                {chk.recommendation && chk.status !== 'pass' && (
                  <p className="text-xs text-indigo-300">Tip: {chk.recommendation}</p>
                )}
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
};
