import { useRef, useState } from 'react';
import {
  Sparkles,
  Download,
  FileCheck2,
  GitCompare,
  Edit3,
  BarChart3,
  Wand2,
  AlertTriangle,
  TrendingUp,
  CheckCircle2,
} from 'lucide-react';
import {
  analyzeResume,
  downloadExport,
  fetchSamples,
  rescoreResume,
  tailorResume,
} from './api';
import { UploadPanel } from './components/UploadPanel';
import { ScoreDashboard } from './components/ScoreDashboard';
import { ResumeDiffView } from './components/ResumeDiffView';
import { ResumeEditorPreview } from './components/ResumeEditorPreview';
import type { AIProvider, AnalyzeResponse, ResumeData, TailorResponse } from './types';

type ActiveTab = 'score' | 'diff' | 'editor';

export function App() {
  const [resumeText, setResumeText] = useState('');
  const [jobDescription, setJobDescription] = useState('');
  const [uploadedFilename, setUploadedFilename] = useState('');
  const [provider, setProvider] = useState<AIProvider>('auto');
  const [apiKey, setApiKey] = useState('');
  const [allowSkillSuggestions, setAllowSkillSuggestions] = useState(true);
  const resultsRef = useRef<HTMLElement>(null);

  const [loading, setLoading] = useState(false);
  const [rescoring, setRescoring] = useState(false);
  const [exporting, setExporting] = useState<'pdf' | 'docx' | null>(null);
  const [error, setError] = useState('');

  const [tailorResult, setTailorResult] = useState<TailorResponse | null>(null);
  const [analyzeResult, setAnalyzeResult] = useState<AnalyzeResponse | null>(null);
  const [editedResume, setEditedResume] = useState<ResumeData | null>(null);
  const [scoreStale, setScoreStale] = useState(false);
  const [activeTab, setActiveTab] = useState<ActiveTab>('score');

  const handleLoadSample = async () => {
    setError('');
    try {
      const sample = await fetchSamples();
      setResumeText(sample.resume_text);
      setJobDescription(sample.job_description);
      setUploadedFilename('sample_resume.txt');
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load sample data.');
    }
  };

  const handleTailor = async () => {
    setError('');
    setLoading(true);
    setAnalyzeResult(null);
    try {
      const res = await tailorResume({
        resume_text: resumeText,
        job_description: jobDescription,
        provider,
        api_key: apiKey.trim() || undefined,
        allow_skill_suggestions: allowSkillSuggestions,
      });
      setTailorResult(res);
      setEditedResume(res.tailored_resume);
      setScoreStale(false);
      setActiveTab('editor');
      setTimeout(() => {
        resultsRef.current?.scrollIntoView({ behavior: 'smooth', block: 'start' });
      }, 100);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Tailoring failed.');
    } finally {
      setLoading(false);
    }
  };

  const handleAnalyzeOnly = async () => {
    setError('');
    setLoading(true);
    setTailorResult(null);
    setEditedResume(null);
    try {
      const res = await analyzeResume(resumeText, jobDescription);
      setAnalyzeResult(res);
      setActiveTab('score');
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Analysis failed.');
    } finally {
      setLoading(false);
    }
  };

  const handleRescore = async () => {
    if (!editedResume || !tailorResult) return;
    setRescoring(true);
    setError('');
    try {
      const res = await rescoreResume(editedResume, jobDescription);
      setTailorResult({
        ...tailorResult,
        tailored_resume: editedResume,
        tailored_text: res.tailored_text,
        tailored_report: res.report,
        score_delta: res.report.overall_score - tailorResult.original_report.overall_score,
      });
      setScoreStale(false);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to re-score resume.');
    } finally {
      setRescoring(false);
    }
  };

  const handleExport = async (format: 'pdf' | 'docx') => {
    const targetResume = editedResume || tailorResult?.tailored_resume || analyzeResult?.parsed_resume;
    if (!targetResume) return;
    setExporting(format);
    setError('');
    try {
      // Auto-refresh ATS score on export if the user edited the resume inline
      if (scoreStale && editedResume && tailorResult) {
        const res = await rescoreResume(editedResume, jobDescription);
        setTailorResult({
          ...tailorResult,
          tailored_resume: editedResume,
          tailored_text: res.tailored_text,
          tailored_report: res.report,
          score_delta: res.report.overall_score - tailorResult.original_report.overall_score,
        });
        setScoreStale(false);
      }
      const roleSlug = (tailorResult?.jd_analysis.target_role || analyzeResult?.jd_analysis.target_role || 'tailored')
        .toLowerCase()
        .replace(/[^a-z0-9]+/g, '_')
        .slice(0, 32);
      await downloadExport(format, targetResume, `resume_${roleSlug}`);
    } catch (err) {
      setError(err instanceof Error ? err.message : `Failed to export ${format.toUpperCase()}.`);
    } finally {
      setExporting(null);
    }
  };

  const hasResults = Boolean(tailorResult || analyzeResult);

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100">
      {/* Top Navbar */}
      <header className="sticky top-0 z-30 border-b border-slate-800/80 bg-slate-950/90 backdrop-blur-md">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 py-3.5 flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-3">
            <div className="w-9 h-9 rounded-xl bg-gradient-to-br from-indigo-500 to-violet-600 flex items-center justify-center shadow-lg shadow-indigo-500/25">
              <Sparkles className="w-5 h-5 text-white" />
            </div>
            <div>
              <h1 className="font-bold text-base sm:text-lg tracking-tight text-slate-50">
                ResumeForge AI
              </h1>
              <p className="text-[11px] text-slate-400">
                Automatic JD Resume Tailoring & Online ATS Testing Suite
              </p>
            </div>
          </div>

          <div className="flex items-center gap-2.5">
            <button
              type="button"
              onClick={handleLoadSample}
              className="inline-flex items-center gap-1.5 px-3.5 py-1.5 rounded-xl border border-slate-700 bg-slate-900 hover:bg-slate-800 text-xs font-medium text-slate-200 transition"
            >
              <Wand2 className="w-3.5 h-3.5 text-indigo-400" />
              Load Sample Resume & JD
            </button>
          </div>
        </div>
      </header>

      <main className="max-w-7xl mx-auto px-4 sm:px-6 py-6 space-y-6">
        {error && (
          <div className="rounded-xl border border-rose-500/40 bg-rose-500/10 px-4 py-3 text-sm text-rose-200 flex items-center gap-2.5">
            <AlertTriangle className="w-4 h-4 text-rose-400 shrink-0" />
            <span>{error}</span>
          </div>
        )}

        {/* Input Section */}
        <UploadPanel
          resumeText={resumeText}
          setResumeText={setResumeText}
          jobDescription={jobDescription}
          setJobDescription={setJobDescription}
          provider={provider}
          setProvider={setProvider}
          apiKey={apiKey}
          setApiKey={setApiKey}
          allowSkillSuggestions={allowSkillSuggestions}
          setAllowSkillSuggestions={setAllowSkillSuggestions}
          uploadedFilename={uploadedFilename}
          setUploadedFilename={setUploadedFilename}
          loading={loading}
          onTailor={handleTailor}
          onAnalyzeOnly={handleAnalyzeOnly}
        />

        {/* Results Studio */}
        {hasResults && (
          <section ref={resultsRef} className="space-y-4 pt-2">
            {/* Instant Score Lift & Target Role Strip */}
            {tailorResult && (
              <div className="rounded-2xl border border-indigo-500/30 bg-gradient-to-r from-indigo-950/60 via-slate-900 to-emerald-950/40 px-5 py-3.5 flex flex-wrap items-center justify-between gap-4">
                <div className="flex flex-wrap items-center gap-4">
                  <div className="flex items-center gap-2.5">
                    <span className="text-xs uppercase tracking-wider text-slate-400 font-semibold">Target Role:</span>
                    <span className="px-2.5 py-1 rounded-lg bg-indigo-500/20 border border-indigo-500/30 text-indigo-200 text-xs font-semibold">
                      {tailorResult.jd_analysis.target_role}
                    </span>
                  </div>
                  <div className="flex items-center gap-2 text-sm">
                    <span className="text-slate-400">ATS Score:</span>
                    <span className="text-slate-300 font-semibold">{tailorResult.original_report.overall_score}</span>
                    <span className="text-slate-500">→</span>
                    <span className="text-emerald-400 font-extrabold text-lg">
                      {tailorResult.tailored_report.overall_score}/100
                    </span>
                    <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-xs font-semibold bg-emerald-500/15 text-emerald-300">
                      <TrendingUp className="w-3 h-3" />
                      {tailorResult.score_delta >= 0 ? `+${tailorResult.score_delta}` : tailorResult.score_delta} pts
                    </span>
                  </div>
                  <div className="inline-flex items-center gap-1.5 text-xs font-medium text-emerald-300">
                    <CheckCircle2 className="w-4 h-4" />
                    {tailorResult.tailored_report.online_tests.filter((t) => t.status === 'PASS').length}/
                    {tailorResult.tailored_report.online_tests.length} Online Tests Passed
                  </div>
                </div>
                <span className="text-xs text-slate-400">
                  Engine: <strong className="text-slate-200">{tailorResult.engine_used}</strong>
                </span>
              </div>
            )}

            {/* Results Toolbar: Tabs + Export Buttons */}
            <div className="rounded-2xl border border-slate-800 bg-slate-900/90 p-3 flex flex-col md:flex-row md:items-center justify-between gap-3">
              <div className="flex flex-wrap items-center gap-2">
                {tailorResult && (
                  <button
                    type="button"
                    onClick={() => setActiveTab('editor')}
                    className={`inline-flex items-center gap-2 px-4 py-2 rounded-xl text-xs font-semibold transition ${
                      activeTab === 'editor'
                        ? 'bg-indigo-600 text-white shadow'
                        : 'text-slate-300 hover:bg-slate-800'
                    }`}
                  >
                    <Edit3 className="w-4 h-4" />
                    New Tailored Resume (Edit & Preview)
                  </button>
                )}

                <button
                  type="button"
                  onClick={() => setActiveTab('score')}
                  className={`inline-flex items-center gap-2 px-4 py-2 rounded-xl text-xs font-semibold transition ${
                    activeTab === 'score'
                      ? 'bg-indigo-600 text-white shadow'
                      : 'text-slate-300 hover:bg-slate-800'
                  }`}
                >
                  <BarChart3 className="w-4 h-4" />
                  ATS Score & Online Tests
                </button>

                {tailorResult && (
                  <button
                    type="button"
                    onClick={() => setActiveTab('diff')}
                    className={`inline-flex items-center gap-2 px-4 py-2 rounded-xl text-xs font-semibold transition ${
                      activeTab === 'diff'
                        ? 'bg-indigo-600 text-white shadow'
                        : 'text-slate-300 hover:bg-slate-800'
                    }`}
                  >
                    <GitCompare className="w-4 h-4" />
                    Before vs. After Diff ({tailorResult.changes.length})
                  </button>
                )}
              </div>

              <div className="flex flex-wrap items-center gap-2">
                <button
                  type="button"
                  disabled={exporting !== null}
                  onClick={() => handleExport('docx')}
                  className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-slate-800 hover:bg-slate-700 border border-slate-700 text-xs font-semibold text-slate-100 transition disabled:opacity-50"
                >
                  <FileCheck2 className="w-4 h-4 text-sky-400" />
                  {exporting === 'docx' ? 'Exporting...' : 'Download ATS .DOCX'}
                </button>
                <button
                  type="button"
                  disabled={exporting !== null}
                  onClick={() => handleExport('pdf')}
                  className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-emerald-600 hover:bg-emerald-500 text-xs font-semibold text-white transition disabled:opacity-50"
                >
                  <Download className="w-4 h-4" />
                  {exporting === 'pdf' ? 'Exporting...' : 'Download ATS .PDF'}
                </button>
              </div>
            </div>

            {/* Active Tab Content */}
            {activeTab === 'score' && tailorResult && (
              <ScoreDashboard
                tailoredReport={tailorResult.tailored_report}
                originalReport={tailorResult.original_report}
                jdAnalysis={tailorResult.jd_analysis}
                honestGapNotes={tailorResult.honest_gap_notes}
                engineUsed={tailorResult.engine_used}
              />
            )}

            {activeTab === 'score' && analyzeResult && !tailorResult && (
              <ScoreDashboard
                tailoredReport={analyzeResult.report}
                originalReport={null}
                jdAnalysis={analyzeResult.jd_analysis}
              />
            )}

            {activeTab === 'diff' && tailorResult && (
              <ResumeDiffView
                changes={tailorResult.changes}
                originalText={tailorResult.original_text}
                tailoredText={tailorResult.tailored_text}
              />
            )}

            {activeTab === 'editor' && tailorResult && editedResume && (
              <ResumeEditorPreview
                resume={editedResume}
                onChange={(updated) => {
                  setEditedResume(updated);
                  setScoreStale(true);
                }}
                onRescore={handleRescore}
                rescoring={rescoring}
                tailoredText={tailorResult.tailored_text}
                honestGapNotes={tailorResult.honest_gap_notes}
                tailoredReport={tailorResult.tailored_report}
                originalScore={tailorResult.original_report.overall_score}
                onExport={handleExport}
                exporting={exporting}
                onOpenScoreTab={() => setActiveTab('score')}
                scoreStale={scoreStale}
              />
            )}
          </section>
        )}
      </main>
    </div>
  );
}

export default App;
