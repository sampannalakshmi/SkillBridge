import React, { useEffect, useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { AlertCircle, ArrowLeft, Clock, Code2, History, Play, Send } from 'lucide-react';
import Layout from '../components/Layout';
import Badge from '../components/Badge';
import CodingEditor from '../components/CodingEditor';
import CodingResults from '../components/CodingResults';
import { api } from '../services/api';

const CATEGORIES = [
  'All',
  'Basic programming',
  'Arrays and strings',
  'Searching and sorting',
  'Data structures',
  'Algorithms',
  'Object-oriented programming',
  'Database and SQL',
  'Debugging',
  'API development',
];

export default function CodingAssessmentPage() {
  const [searchParams] = useSearchParams();
  const initialQId = searchParams.get('questionId');

  const [questions, setQuestions] = useState([]);
  const [languageFilter, setLanguageFilter] = useState('All');
  const [categoryFilter, setCategoryFilter] = useState('All');
  const [difficultyFilter, setDifficultyFilter] = useState('All');
  const [sandboxMode, setSandboxMode] = useState('preview_demo');

  const [activeDetail, setActiveDetail] = useState(null);
  const [language, setLanguage] = useState('Python');
  const [code, setCode] = useState('');
  const [evalResult, setEvalResult] = useState(null);

  const [loading, setLoading] = useState(true);
  const [running, setRunning] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState('');

  const loadQuestions = async () => {
    setLoading(true);
    setError('');
    try {
      const data = await api.getCodingQuestions({
        language: languageFilter,
        category: categoryFilter,
        difficulty: difficultyFilter,
      });
      setQuestions(data.questions || []);
      setSandboxMode(data.sandbox_mode || 'preview_demo');
      if (initialQId && !activeDetail) {
        await openQuestion(initialQId);
      }
    } catch (err) {
      setError(err.message || 'Unable to load coding challenges.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadQuestions();
  }, [languageFilter, categoryFilter, difficultyFilter]);

  const openQuestion = async (qId) => {
    setError('');
    setEvalResult(null);
    try {
      const detail = await api.getCodingQuestionDetail(qId);
      setActiveDetail(detail);
      const tags = detail.question.language_tags || ['Python'];
      const defaultLang = tags.includes('Python') ? 'Python' : tags[0];
      setLanguage(defaultLang);
      setCode((detail.question.starter_code || {})[defaultLang] || '');
    } catch (err) {
      setError(err.message || 'Unable to open coding challenge.');
    }
  };

  const handleLanguageChange = (nextLang) => {
    setLanguage(nextLang);
    const starters = activeDetail?.question?.starter_code || {};
    if (starters[nextLang]) {
      setCode(starters[nextLang]);
    }
  };

  const handleRun = async () => {
    if (!activeDetail) return;
    setRunning(true);
    setError('');
    try {
      const res = await api.runCodingSample({
        question_id: activeDetail.question.id,
        language,
        source_code: code,
      });
      setEvalResult(res);
    } catch (err) {
      setError(err.message || 'Sample test run failed.');
    } finally {
      setRunning(false);
    }
  };

  const handleSubmit = async () => {
    if (!activeDetail) return;
    setSubmitting(true);
    setError('');
    try {
      const res = await api.submitCodingSolution({
        question_id: activeDetail.question.id,
        language,
        source_code: code,
      });
      setEvalResult(res);
      const refreshed = await api.getCodingQuestionDetail(activeDetail.question.id);
      setActiveDetail(refreshed);
    } catch (err) {
      setError(err.message || 'Submission failed.');
    } finally {
      setSubmitting(false);
    }
  };

  const q = activeDetail?.question;

  return (
    <Layout
      title="Real-World Coding Assessment"
      subtitle="Solve practical engineering problems with visible and hidden test cases"
    >
      <div className="mb-5 flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-2">
          <Link to="/assessment" className="btn-secondary py-1.5 px-3 text-xs">
            <ArrowLeft className="w-3.5 h-3.5" />
            Assessment Dashboard
          </Link>
          <Link to="/assessment/results" className="btn-secondary py-1.5 px-3 text-xs">
            Unified Results
          </Link>
        </div>
        <Badge variant={sandboxMode === 'isolated_sandbox' ? 'live' : 'demo'}>
          {sandboxMode === 'isolated_sandbox'
            ? 'Isolated Code Execution Sandbox'
            : 'Demo Mode (No Execution Sandbox — Static Review Only)'}
        </Badge>
      </div>

      {error && (
        <div className="mb-4 rounded-lg bg-red-50 border border-red-200 p-3 text-sm text-red-700 flex items-center gap-2">
          <AlertCircle className="w-4 h-4 shrink-0" />
          {error}
        </div>
      )}

      {!q ? (
        <div className="space-y-5">
          {/* Filters */}
          <div className="card-surface p-4 grid grid-cols-1 sm:grid-cols-3 gap-3">
            <select className="input-field" value={languageFilter} onChange={(e) => setLanguageFilter(e.target.value)}>
              <option value="All">All Languages</option>
              <option value="Python">Python</option>
              <option value="JavaScript">JavaScript</option>
              <option value="Java">Java</option>
              <option value="C">C</option>
              <option value="C++">C++</option>
              <option value="SQL">SQL</option>
            </select>
            <select className="input-field" value={categoryFilter} onChange={(e) => setCategoryFilter(e.target.value)}>
              {CATEGORIES.map((c) => (
                <option key={c} value={c}>{c === 'All' ? 'All Categories' : c}</option>
              ))}
            </select>
            <select className="input-field" value={difficultyFilter} onChange={(e) => setDifficultyFilter(e.target.value)}>
              <option value="All">All Difficulties</option>
              <option value="Beginner">Beginner</option>
              <option value="Intermediate">Intermediate</option>
              <option value="Advanced">Advanced</option>
            </select>
          </div>

          {loading ? (
            <div className="card-surface p-8 text-sm text-slate-500">Loading coding challenges...</div>
          ) : (
            <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
              {questions.map((item) => (
                <div key={item.id} className="card-surface p-6 flex flex-col justify-between">
                  <div className="space-y-3">
                    <div className="flex items-start justify-between gap-2">
                      <div>
                        <span className="text-xs font-semibold text-indigo-600">{item.category}</span>
                        <h2 className="text-lg font-bold text-slate-900 mt-0.5">{item.title}</h2>
                      </div>
                      <Badge variant={item.difficulty}>{item.difficulty}</Badge>
                    </div>
                    <p className="text-sm text-slate-600">{item.problem_statement}</p>
                    <div className="flex flex-wrap gap-1.5">
                      {(item.language_tags || []).map((lang) => (
                        <span key={lang} className="rounded-md bg-slate-100 px-2 py-0.5 text-xs font-medium text-slate-700">
                          {lang}
                        </span>
                      ))}
                    </div>
                  </div>

                  <div className="mt-5 pt-4 border-t border-slate-100 flex items-center justify-between">
                    <div className="text-xs text-slate-500">
                      {item.best_score != null ? (
                        <span className="font-semibold text-emerald-700">Best Score: {item.best_score}%</span>
                      ) : (
                        <span>Not attempted yet</span>
                      )}
                    </div>
                    <button type="button" onClick={() => openQuestion(item.id)} className="btn-primary text-xs py-2">
                      <Code2 className="w-4 h-4" />
                      Solve Challenge
                    </button>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      ) : (
        <div className="space-y-6">
          <div className="flex items-center justify-between">
            <button type="button" onClick={() => setActiveDetail(null)} className="btn-secondary text-xs py-1.5">
              <ArrowLeft className="w-3.5 h-3.5" />
              Back to Challenges
            </button>
            <div className="flex items-center gap-2 text-xs text-slate-500">
              <Clock className="w-3.5 h-3.5" />
              Time Limit: {q.time_limit_seconds}s · {activeDetail.visible_test_cases.length} sample + {activeDetail.hidden_test_cases_count} hidden test(s)
            </div>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
            {/* Problem Statement Panel */}
            <div className="lg:col-span-5 card-surface p-6 space-y-4 h-fit">
              <div className="flex items-start justify-between gap-2">
                <div>
                  <span className="text-xs font-bold uppercase text-indigo-600">{q.category}</span>
                  <h2 className="text-xl font-bold text-slate-900 mt-0.5">{q.title}</h2>
                </div>
                <Badge variant={q.difficulty}>{q.difficulty}</Badge>
              </div>

              <div className="text-sm text-slate-700 leading-relaxed">{q.problem_statement}</div>

              {q.scenario && (
                <div className="rounded-lg bg-indigo-50/60 border border-indigo-100 p-3 text-xs text-indigo-950">
                  <strong>Scenario:</strong> {q.scenario}
                </div>
              )}

              {q.requirements && (
                <div className="rounded-lg bg-slate-50 border border-slate-200 p-3 text-xs text-slate-700">
                  <strong>Requirements:</strong> {q.requirements}
                </div>
              )}

              <div className="space-y-2 text-xs">
                <div>
                  <strong className="text-slate-800">Input Format:</strong>{' '}
                  <span className="text-slate-600">{q.input_format}</span>
                </div>
                <div>
                  <strong className="text-slate-800">Output Format:</strong>{' '}
                  <span className="text-slate-600">{q.output_format}</span>
                </div>
                <div>
                  <strong className="text-slate-800">Constraints:</strong>{' '}
                  <span className="text-slate-600">{q.constraints}</span>
                </div>
              </div>

              {q.expected_concepts?.length > 0 && (
                <div>
                  <div className="text-xs font-semibold text-slate-700 mb-1.5">Expected Concepts</div>
                  <div className="flex flex-wrap gap-1.5">
                    {q.expected_concepts.map((c) => (
                      <span key={c} className="rounded-full bg-slate-100 px-2.5 py-0.5 text-xs text-slate-700">
                        {c}
                      </span>
                    ))}
                  </div>
                </div>
              )}

              {/* Sample Test Cases */}
              <div className="space-y-2 pt-2 border-t border-slate-100">
                <div className="text-xs font-bold uppercase tracking-wider text-slate-500">Sample Test Cases</div>
                {activeDetail.visible_test_cases.map((tc, idx) => (
                  <div key={tc.id} className="rounded-lg bg-slate-50 border border-slate-200 p-3 text-xs space-y-1">
                    <div className="font-semibold text-slate-800">Sample #{idx + 1}</div>
                    <div>
                      <strong>Input:</strong> <pre className="inline whitespace-pre-wrap text-slate-700">{tc.input_data}</pre>
                    </div>
                    <div>
                      <strong>Expected:</strong> <pre className="inline whitespace-pre-wrap text-slate-700">{tc.expected_output}</pre>
                    </div>
                    {tc.explanation && <div className="text-slate-500">{tc.explanation}</div>}
                  </div>
                ))}
              </div>
            </div>

            {/* Monaco Editor & Submissions */}
            <div className="lg:col-span-7 space-y-4">
              <div className="card-surface p-4 space-y-3">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex items-center gap-2">
                    <label className="text-xs font-semibold text-slate-700">Language:</label>
                    <select
                      className="input-field py-1.5 px-3 w-auto text-xs font-semibold"
                      value={language}
                      onChange={(e) => handleLanguageChange(e.target.value)}
                    >
                      {(q.language_tags || ['Python']).map((lang) => (
                        <option key={lang} value={lang}>{lang}</option>
                      ))}
                    </select>
                  </div>

                  <div className="flex items-center gap-2">
                    <button type="button" disabled={running || submitting} onClick={handleRun} className="btn-secondary py-2 text-xs">
                      <Play className="w-3.5 h-3.5 text-indigo-600" />
                      {running ? 'Running...' : 'Run Code'}
                    </button>
                    <button type="button" disabled={running || submitting} onClick={handleSubmit} className="btn-primary py-2 text-xs">
                      <Send className="w-3.5 h-3.5 text-cyan-300" />
                      {submitting ? 'Submitting...' : 'Submit Solution'}
                    </button>
                  </div>
                </div>

                <CodingEditor language={language} value={code} onChange={setCode} height="420px" />
              </div>

              {evalResult && <CodingResults result={evalResult} onSelectChallenge={openQuestion} />}

              {/* Submission History */}
              {activeDetail.submissions?.length > 0 && (
                <div className="card-surface p-5">
                  <div className="flex items-center gap-2 mb-3">
                    <History className="w-4 h-4 text-slate-500" />
                    <h3 className="text-sm font-bold text-slate-900">Submission History</h3>
                  </div>
                  <div className="space-y-2 max-h-56 overflow-y-auto">
                    {activeDetail.submissions.map((sub) => (
                      <div key={sub.id} className="p-3 rounded-lg bg-slate-50 border border-slate-200 flex items-center justify-between text-xs">
                        <div>
                          <span className="font-semibold text-slate-900">
                            {sub.language} · {sub.is_final_submit ? 'Submit' : 'Sample Run'}
                          </span>
                          <div className="text-slate-500">
                            {sub.passed_count}/{sub.total_count} passed · {sub.execution_mode} ·{' '}
                            {new Date(sub.created_at).toLocaleString()}
                          </div>
                        </div>
                        <span className="font-bold text-indigo-700 text-sm">{sub.score}%</span>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </div>
          </div>
        </div>
      )}
    </Layout>
  );
}
