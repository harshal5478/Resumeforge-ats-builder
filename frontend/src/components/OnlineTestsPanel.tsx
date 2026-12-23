import React from 'react';
import { CheckCircle2, AlertTriangle, XCircle, ShieldCheck } from 'lucide-react';
import type { ATSReport, OnlineTestSimulation } from '../types';

interface OnlineTestsPanelProps {
  tailoredReport: ATSReport;
  originalReport?: ATSReport | null;
}

const statusBadge = (status: OnlineTestSimulation['status']) => {
  if (status === 'PASS') {
    return (
      <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-xs font-semibold bg-emerald-500/15 text-emerald-300 border border-emerald-500/30">
        <CheckCircle2 className="w-3.5 h-3.5" />
        PASS
      </span>
    );
  }
  if (status === 'BORDERLINE') {
    return (
      <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-xs font-semibold bg-amber-500/15 text-amber-300 border border-amber-500/30">
        <AlertTriangle className="w-3.5 h-3.5" />
        BORDERLINE
      </span>
    );
  }
  return (
    <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-xs font-semibold bg-rose-500/15 text-rose-300 border border-rose-500/30">
      <XCircle className="w-3.5 h-3.5" />
      FAIL
    </span>
  );
};

export const OnlineTestsPanel: React.FC<OnlineTestsPanelProps> = ({ tailoredReport, originalReport }) => {
  const passedCount = tailoredReport.online_tests.filter((t) => t.status === 'PASS').length;
  const totalCount = tailoredReport.online_tests.length;

  return (
    <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-5 space-y-4">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
        <div className="flex items-center gap-2.5">
          <div className="p-2 rounded-lg bg-emerald-500/15 text-emerald-400">
            <ShieldCheck className="w-5 h-5" />
          </div>
          <div>
            <h3 className="font-semibold text-slate-100">Online Resume & ATS Testing Suite</h3>
            <p className="text-xs text-slate-400">
              Simulated pass/fail benchmarks across major enterprise ATS & online resume checkers
            </p>
          </div>
        </div>
        <div
          className={`px-3 py-1.5 rounded-xl text-xs font-semibold border ${
            tailoredReport.passed_all_online_tests
              ? 'bg-emerald-500/15 text-emerald-300 border-emerald-500/30'
              : 'bg-amber-500/15 text-amber-300 border-amber-500/30'
          }`}
        >
          {passedCount}/{totalCount} Online Tests Passed
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-3.5">
        {tailoredReport.online_tests.map((test, idx) => {
          const origTest = originalReport?.online_tests[idx];
          const delta = origTest ? test.score - origTest.score : 0;
          return (
            <div
              key={test.platform}
              className="rounded-xl border border-slate-800 bg-slate-950/70 p-4 flex flex-col justify-between gap-3"
            >
              <div className="space-y-1.5">
                <div className="flex items-start justify-between gap-2">
                  <h4 className="font-medium text-sm text-slate-100">{test.platform}</h4>
                  {statusBadge(test.status)}
                </div>
                <p className="text-xs text-slate-400 leading-relaxed">{test.description}</p>
              </div>

              <div className="space-y-2">
                <div className="flex items-center justify-between text-xs">
                  <span className="text-slate-400">
                    Score:{' '}
                    <span className="font-semibold text-slate-100">{test.score}%</span>{' '}
                    <span className="text-slate-500">(pass ≥ {test.threshold}%)</span>
                  </span>
                  {origTest && delta !== 0 && (
                    <span className={delta > 0 ? 'text-emerald-400 font-medium' : 'text-rose-400 font-medium'}>
                      {delta > 0 ? `+${delta}%` : `${delta}%`} vs old
                    </span>
                  )}
                </div>
                <div className="h-2 rounded-full bg-slate-800 overflow-hidden relative">
                  <div
                    className={`h-full rounded-full transition-all duration-500 ${
                      test.status === 'PASS'
                        ? 'bg-emerald-500'
                        : test.status === 'BORDERLINE'
                        ? 'bg-amber-500'
                        : 'bg-rose-500'
                    }`}
                    style={{ width: `${Math.min(100, Math.max(4, test.score))}%` }}
                  />
                </div>
                <p className="text-xs text-slate-300">{test.details}</p>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
};
