import React, { useEffect, useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import Editor from '@monaco-editor/react';
import {
  AlertCircle,
  ArrowLeft,
  ArrowRight,
  Award,
  CheckCircle2,
  ClipboardCheck,
  Compass,
  History,
  Info,
  RotateCcw,
  ShieldCheck,
  Sparkles,
  XCircle,
} from 'lucide-react';
import Layout from '../components/Layout';
import Badge from '../components/Badge';
import { api } from '../services/api';

const QUESTION_TYPE_LABELS = {
  mcq: 'Multiple Choice',
  coding: 'Coding Challenge',
  fill_in_blank: 'Fill in the Blank',
  missing_code: 'Missing Code Section',
  predict_output: 'Predict the Output',
  debugging: 'Debugging',
  conceptual: 'Conceptual Application',
};

const MONACO_LANG = {
  Python: 'python',
  SQL: 'sql',
  JavaScript: 'javascript',
  Java: 'java',
  'C++': 'cpp',
  C: 'c',
};

export default function SkillVerificationTestPage() {
  const [searchParams] = useSearchParams();
  const paramSkill = searchParams.get('skill') || '';

  const [catalog, setCatalog] = useState([]);
  const [claimedSkills, setClaimedSkills] = useState([]);
  const [selectedSkill, setSelectedSkill] = useState(paramSkill || 'Python');

  const [attemptMeta, setAttemptMeta] = useState(null);
  const [questions, setQuestions] = useState([]);
  const [currentIdx, setCurrentIdx] = useState(0);
  const [answers, setAnswers] = useState({});
  const [result, setResult] = useState(null);
  const [history, setHistory] = useState([]);

  const [loadingInit, setLoadingInit] = useState(true);
  const [starting, setStarting] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState('');

  const loadContext = async (skillForHist = selectedSkill) => {
    setLoadingInit(true);
    try {
      const [catRes, claimRes, histRes] = await Promise.all([
        api.getSkillCatalog(),
        api.getClaimedSkills(),
        api.listSkillVerificationAttempts(skillForHist),
      ]);
      setCatalog(catRes.skills || []);
      setClaimedSkills(claimRes.claimed_skills || []);
      setHistory(histRes.attempts || []);
    } catch (err) {
      setError(err.message || 'Unable to load skill verification context.');
    } finally {
      setLoadingInit(false);
    }
  };

  useEffect(() => {
    const initialSk = paramSkill || 'Python';
    setSelectedSkill(initialSk);
    loadContext(initialSk);
  }, [paramSkill]);

  const handleSkillChange = async (newSkill) => {
    setSelectedSkill(newSkill);
    try {
      const histRes = await api.listSkillVerificationAttempts(newSkill);
      setHistory(histRes.attempts || []);
    } catch {
      // ignore non-critical history fetch error
    }
  };

  const startTest = async (skillOverride = null) => {
    const targetSkill = skillOverride || selectedSkill;
    setError('');
    setResult(null);
    setStarting(true);
    try {
      const data = await api.startSkillVerificationTest({
        skill_name: targetSkill,
      });
      setAttemptMeta(data.attempt);
      const qs = data.questions || [];
      setQuestions(qs);
      const initialAnswers = {};
      qs.forEach((q) => {
        initialAnswers[q.id] = q.question_type === 'coding' ? q.starter_code || '' : '';
      });
      setAnswers(initialAnswers);
      setCurrentIdx(0);
    } catch (err) {
      setError(err.message || 'Unable to generate 15-question verification test.');
    } finally {
      setStarting(false);
    }
  };

  const handleSubmitTest = async () => {
    if (!attemptMeta || submitting) return;
    setError('');
    setSubmitting(true);
    try {
      const formatted = questions.map((q) => ({
        question_id: q.id,
        answer_text: answers[q.id] || '',
      }));
      const res = await api.submitSkillVerificationTest({
        attempt_id: attemptMeta.id,
        answers: formatted,
      });
      setResult(res);
      setAttemptMeta(null);
      setQuestions([]);
      await loadContext(res.skill_name);
    } catch (err) {
      setError(err.message || 'Failed to submit verification test.');
    } finally {
      setSubmitting(false);
    }
  };

  const handleViewPastAttempt = async (attId) => {
    setError('');
    try {
      const res = await api.getSkillVerificationAttempt(attId);
      if (res.attempt?.status === 'completed') {
        setResult(res.attempt);
        setAttemptMeta(null);
        setQuestions([]);
      }
    } catch (err) {
      setError(err.message || 'Could not load attempt details.');
    }
  };

  const currentQ = questions[currentIdx];
  const answeredCount = questions.filter((q) => (answers[q.id] || '').trim().length > 0).length;

  const skillChoices = Array.from(
    new Set([
      ...(claimedSkills || []).map((c) => c.skill_name),
      ...(catalog || []).map((s) => s.name),
      selectedSkill,
    ])
  ).filter(Boolean);

  return (
    <Layout
      title="Skill Verification Assessment"
      subtitle="15-question adaptive verification across Basic, Intermediate, and Advanced levels (75% minimum to verify)"
    >
      <div className="mb-5 flex flex-wrap items-center justify-between gap-3">
        <div className="flex flex-wrap gap-2">
          <Link to="/discovery" className="btn-secondary py-1.5 px-3 text-xs">
            <ArrowLeft className="w-3.5 h-3.5" />
            AI Discovery
          </Link>
          <Link to="/skills" className="btn-secondary py-1.5 px-3 text-xs">
            My Skills
          </Link>
          <Link to="/career-roles" className="btn-secondary py-1.5 px-3 text-xs">
            Career Recommendations
          </Link>
        </div>

        <div className="text-xs font-medium text-slate-600 bg-slate-100 border border-slate-200 px-3 py-1.5 rounded-lg">
          Passing Criteria: <strong>75% (12 / 15 correct)</strong> · Verified skills update My Skills &amp; Career Readiness
        </div>
      </div>

      {error && (
        <div className="mb-5 rounded-lg bg-red-50 border border-red-200 p-3 text-sm text-red-700 flex items-center gap-2">
          <AlertCircle className="w-4 h-4 shrink-0" />
          {error}
        </div>
      )}

      {/* ACTIVE 15-QUESTION TEST SESSION */}
      {attemptMeta && currentQ ? (
        <div className="space-y-5">
          {/* Session Meta Banner */}
          <div className="card-surface p-4 flex flex-wrap items-center justify-between gap-3 bg-slate-50/70">
            <div className="space-y-0.5">
              <div className="flex flex-wrap items-center gap-2">
                <span className="font-bold text-slate-900">{attemptMeta.skill_name} Standardized Verification Test</span>
                <Badge variant="neutral">Standardized Blueprint</Badge>
                <Badge variant={attemptMeta.generation_mode === 'live_ai' ? 'live' : 'demo'}>
                  {attemptMeta.generation_mode === 'live_ai' ? 'Live AI Generated' : 'Demo Mode (Standardized Pool)'}
                </Badge>
                <span className="text-xs font-medium text-indigo-700">Attempt #{attemptMeta.attempt_number}</span>
              </div>
              <p className="text-xs text-slate-500">{attemptMeta.mode_notice}</p>
              {attemptMeta.adaptive_focus?.excluded_previous_questions > 0 && (
                <p className="text-xs text-indigo-700">
                  Excluded {attemptMeta.adaptive_focus.excluded_previous_questions} previously attempted question(s) — same 5 Basic / 5 Intermediate / 5 Advanced standard preserved.
                </p>
              )}
            </div>

            <div className="text-right text-xs text-slate-600">
              <div>Answered: <strong>{answeredCount} / {questions.length}</strong></div>
              <div className="text-slate-400">Distribution: 5 Basic · 5 Int · 5 Adv</div>
            </div>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
            {/* Left Question Navigator */}
            <div className="lg:col-span-3 card-surface p-4 h-fit">
              <div className="text-xs font-bold uppercase tracking-wider text-slate-500 mb-3">
                Questions (15)
              </div>
              <div className="grid grid-cols-5 gap-2">
                {questions.map((q, idx) => {
                  const hasAns = (answers[q.id] || '').trim().length > 0;
                  const active = idx === currentIdx;
                  return (
                    <button
                      key={q.id}
                      type="button"
                      onClick={() => setCurrentIdx(idx)}
                      className={`h-9 rounded-lg text-xs font-semibold border transition-colors ${
                        active
                          ? 'bg-navy-700 text-white border-navy-700'
                          : hasAns
                          ? 'bg-emerald-50 text-emerald-800 border-emerald-200'
                          : 'bg-white text-slate-600 border-slate-200 hover:bg-slate-50'
                      }`}
                    >
                      {idx + 1}
                    </button>
                  );
                })}
              </div>
              <div className="mt-4 pt-3 border-t border-slate-100 text-[11px] text-slate-500 space-y-1">
                <div>1–5: Basic</div>
                <div>6–10: Intermediate</div>
                <div>11–15: Advanced</div>
              </div>
            </div>

            {/* Right Active Question Card */}
            <div className="lg:col-span-9 card-surface p-6 space-y-5">
              <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-100 pb-4">
                <div>
                  <span className="text-xs font-bold uppercase tracking-wider text-indigo-600">
                    Question {currentIdx + 1} of {questions.length}
                  </span>
                  {currentQ.concept && (
                    <div className="text-xs text-slate-500 mt-0.5">Topic: {currentQ.concept}</div>
                  )}
                </div>
                <div className="flex items-center gap-2">
                  <Badge variant={currentQ.difficulty}>{currentQ.difficulty}</Badge>
                  <Badge variant="neutral">
                    {QUESTION_TYPE_LABELS[currentQ.question_type] || currentQ.question_type}
                  </Badge>
                </div>
              </div>

              <div className="w-full bg-slate-100 rounded-full h-1.5">
                <div
                  className="bg-indigo-600 h-1.5 rounded-full transition-all"
                  style={{ width: `${((currentIdx + 1) / questions.length) * 100}%` }}
                />
              </div>

              <p className="text-base font-medium text-slate-900 leading-relaxed">{currentQ.prompt}</p>

              {currentQ.code_snippet && (
                <pre className="rounded-xl bg-slate-900 text-slate-100 p-4 text-xs sm:text-sm overflow-x-auto font-mono leading-relaxed">
                  <code>{currentQ.code_snippet}</code>
                </pre>
              )}

              {/* Answer Controls by Question Type */}
              {currentQ.question_type === 'mcq' && currentQ.options?.length > 0 ? (
                <div className="space-y-2.5">
                  {currentQ.options.map((opt) => {
                    const selected = answers[currentQ.id] === opt;
                    return (
                      <button
                        key={opt}
                        type="button"
                        onClick={() => setAnswers((prev) => ({ ...prev, [currentQ.id]: opt }))}
                        className={`w-full text-left px-4 py-3 rounded-xl border text-sm transition-colors ${
                          selected
                            ? 'border-indigo-600 bg-indigo-50 text-indigo-950 font-medium'
                            : 'border-slate-200 hover:bg-slate-50 text-slate-700'
                        }`}
                      >
                        {opt}
                      </button>
                    );
                  })}
                </div>
              ) : currentQ.question_type === 'coding' ? (
                <div className="space-y-2">
                  <div className="flex items-center justify-between text-xs text-slate-500">
                    <span>Language: <strong>{currentQ.language || 'Python'}</strong></span>
                    <span>Evaluated safely on submit (never executed unsafely on server)</span>
                  </div>
                  <div className="rounded-xl overflow-hidden border border-slate-300">
                    <Editor
                      height="240px"
                      language={MONACO_LANG[currentQ.language] || 'python'}
                      theme="vs-dark"
                      value={answers[currentQ.id] || ''}
                      onChange={(val) => setAnswers((prev) => ({ ...prev, [currentQ.id]: val || '' }))}
                      options={{
                        minimap: { enabled: false },
                        fontSize: 13,
                        scrollBeyondLastLine: false,
                        automaticLayout: true,
                      }}
                    />
                  </div>
                </div>
              ) : currentQ.question_type === 'conceptual' ? (
                <div>
                  <label className="block text-xs font-semibold uppercase tracking-wider text-slate-500 mb-2">
                    Your Technical Explanation
                  </label>
                  <textarea
                    rows={4}
                    className="input-field"
                    placeholder="Explain clearly in your own words with concrete technical reasoning..."
                    value={answers[currentQ.id] || ''}
                    onChange={(e) => setAnswers((prev) => ({ ...prev, [currentQ.id]: e.target.value }))}
                  />
                </div>
              ) : (
                <div>
                  <label className="block text-xs font-semibold uppercase tracking-wider text-slate-500 mb-2">
                    Your Answer ({QUESTION_TYPE_LABELS[currentQ.question_type]})
                  </label>
                  <input
                    type="text"
                    className="input-field font-mono text-sm"
                    placeholder="Enter exact keyword, expression, output, or fix..."
                    value={answers[currentQ.id] || ''}
                    onChange={(e) => setAnswers((prev) => ({ ...prev, [currentQ.id]: e.target.value }))}
                  />
                </div>
              )}

              <div className="pt-4 border-t border-slate-100 flex flex-wrap items-center justify-between gap-3">
                <button
                  type="button"
                  disabled={currentIdx === 0}
                  onClick={() => setCurrentIdx((i) => Math.max(0, i - 1))}
                  className="btn-secondary"
                >
                  <ArrowLeft className="w-4 h-4" />
                  Previous
                </button>

                <div className="flex items-center gap-2">
                  {currentIdx < questions.length - 1 && (
                    <button
                      type="button"
                      onClick={() => setCurrentIdx((i) => Math.min(questions.length - 1, i + 1))}
                      className="btn-primary"
                    >
                      Next
                      <ArrowRight className="w-4 h-4" />
                    </button>
                  )}
                  <button
                    type="button"
                    disabled={submitting}
                    onClick={handleSubmitTest}
                    className="btn-primary bg-emerald-700 hover:bg-emerald-800"
                  >
                    <CheckCircle2 className="w-4 h-4" />
                    {submitting ? 'Grading 15 Questions...' : 'Submit Verification Test'}
                  </button>
                </div>
              </div>
            </div>
          </div>
        </div>
      ) : result ? (
        /* TEST RESULTS VIEW */
        <div className="space-y-6">
          <div className="card-surface p-6">
            <div className="flex flex-wrap items-start justify-between gap-4 border-b border-slate-100 pb-5">
              <div>
                <div className="flex flex-wrap items-center gap-2 mb-1">
                  <Badge variant={result.pass_status}>{result.pass_status}</Badge>
                  <Badge variant={result.verification_status}>{result.verification_status}</Badge>
                  {result.validated_proficiency && (
                    <Badge variant={result.validated_proficiency}>Level: {result.validated_proficiency}</Badge>
                  )}
                </div>
                <h2 className="text-2xl font-extrabold text-slate-900">
                  {result.skill_name} Verification Result: {result.score_percentage}%
                </h2>
                <p className="text-sm text-slate-600 mt-1">
                  {result.passed
                    ? `${result.skill_name} is now VERIFIED and added to your My Skills profile and Career Recommendations!`
                    : `Minimum passing score is ${result.passing_threshold}% (12 / 15 correct). ${result.skill_name} remains NOT VERIFIED until you pass a retake.`}
                </p>
              </div>

              <div className="flex flex-wrap gap-2">
                {!result.passed && (
                  <button
                    type="button"
                    onClick={() => startTest(result.skill_name)}
                    className="btn-primary"
                  >
                    <RotateCcw className="w-4 h-4" />
                    Retake {result.skill_name} Assessment
                  </button>
                )}
                {result.passed && (
                  <Link to="/career-roles" className="btn-primary">
                    <Compass className="w-4 h-4" />
                    View Career Recommendations
                  </Link>
                )}
                <Link to="/skills" className="btn-secondary">
                  View My Skills
                </Link>
                <button
                  type="button"
                  onClick={() => startTest(result.skill_name)}
                  className="btn-secondary"
                >
                  <RotateCcw className="w-4 h-4" />
                  New Unique Retake
                </button>
              </div>
            </div>

            {/* Required Metrics Grid */}
            <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3 mt-5">
              <div className="rounded-xl bg-slate-50 border border-slate-200 p-3.5">
                <div className="text-[11px] font-semibold uppercase text-slate-500">Total Questions</div>
                <div className="text-xl font-bold text-slate-900 mt-1">{result.total_questions}</div>
              </div>
              <div className="rounded-xl bg-emerald-50 border border-emerald-200 p-3.5">
                <div className="text-[11px] font-semibold uppercase text-emerald-700">Correct Answers</div>
                <div className="text-xl font-bold text-emerald-800 mt-1">{result.correct_answers}</div>
              </div>
              <div className="rounded-xl bg-red-50 border border-red-200 p-3.5">
                <div className="text-[11px] font-semibold uppercase text-red-700">Incorrect Answers</div>
                <div className="text-xl font-bold text-red-800 mt-1">{result.incorrect_answers}</div>
              </div>
              <div className="rounded-xl bg-indigo-50 border border-indigo-200 p-3.5">
                <div className="text-[11px] font-semibold uppercase text-indigo-700">Score Percentage</div>
                <div className="text-xl font-bold text-indigo-900 mt-1">{result.score_percentage}%</div>
              </div>
              <div className="rounded-xl bg-slate-50 border border-slate-200 p-3.5">
                <div className="text-[11px] font-semibold uppercase text-slate-500">Pass / Fail</div>
                <div className="text-lg font-bold text-slate-900 mt-1">{result.pass_status}</div>
              </div>
              <div className="rounded-xl bg-slate-50 border border-slate-200 p-3.5">
                <div className="text-[11px] font-semibold uppercase text-slate-500">Skill Status</div>
                <div className="text-lg font-bold text-slate-900 mt-1">{result.verification_status}</div>
              </div>
            </div>

            {result.level_breakdown && (
              <div className="mt-4 flex flex-wrap gap-3 text-xs">
                {Object.entries(result.level_breakdown).map(([lvl, st]) => (
                  <span key={lvl} className="rounded-lg bg-slate-100 border border-slate-200 px-3 py-1.5 font-medium text-slate-700">
                    {lvl}: <strong>{st.correct} / {st.total}</strong>
                  </span>
                ))}
                {result.weak_concepts_identified?.length > 0 && (
                  <span className="rounded-lg bg-amber-50 border border-amber-200 px-3 py-1.5 text-amber-800">
                    Concepts to strengthen: <strong>{result.weak_concepts_identified.join(', ')}</strong>
                  </span>
                )}
              </div>
            )}
          </div>

          {/* Post-Submission Question Breakdown (Answers Revealed Only After Submission) */}
          <div className="card-surface p-6 space-y-3">
            <h3 className="text-base font-bold text-slate-900">Detailed Question Review</h3>
            {(result.question_results || []).map((qr, idx) => (
              <div key={qr.question_id || idx} className="p-4 rounded-xl border border-slate-200 bg-slate-50/70 space-y-1.5">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex items-center gap-2 text-xs">
                    <span className="font-bold text-slate-700">Q{qr.order_index || idx + 1}</span>
                    {qr.difficulty && <Badge variant={qr.difficulty}>{qr.difficulty}</Badge>}
                    <Badge variant="neutral">{QUESTION_TYPE_LABELS[qr.question_type] || qr.question_type}</Badge>
                    {qr.concept && <span className="text-slate-500">· {qr.concept}</span>}
                  </div>
                  <span className={`inline-flex items-center gap-1 text-xs font-bold ${qr.is_correct ? 'text-emerald-700' : 'text-red-700'}`}>
                    {qr.is_correct ? <CheckCircle2 className="w-4 h-4" /> : <XCircle className="w-4 h-4" />}
                    {qr.is_correct ? 'Correct' : 'Incorrect'}
                  </span>
                </div>
                <p className="text-sm font-medium text-slate-900">{qr.prompt}</p>
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-2 text-xs pt-1">
                  <div className="bg-white border border-slate-200 rounded-lg p-2.5">
                    <span className="font-semibold text-slate-500">Your Answer:</span>{' '}
                    <span className="font-mono text-slate-800">{qr.student_answer || '(blank)'}</span>
                  </div>
                  <div className="bg-white border border-slate-200 rounded-lg p-2.5">
                    <span className="font-semibold text-slate-500">Expected Answer:</span>{' '}
                    <span className="font-mono text-emerald-800">{qr.correct_answer}</span>
                  </div>
                </div>
                {qr.explanation && (
                  <p className="text-xs text-slate-600 pt-1">
                    <strong>Explanation:</strong> {qr.explanation}
                  </p>
                )}
              </div>
            ))}
          </div>
        </div>
      ) : (
        /* LAUNCH & CLAIMED SKILLS SELECTION */
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
          <div className="lg:col-span-5 space-y-5">
            <div className="card-surface p-6 space-y-4">
              <div className="flex items-center gap-2.5">
                <ShieldCheck className="w-5 h-5 text-indigo-600" />
                <h2 className="text-base font-bold text-slate-900">Standardized Skill Verification Test</h2>
              </div>

              <div>
                <label className="block text-sm font-medium text-slate-700 mb-1">Skill to Verify</label>
                <select
                  className="input-field"
                  value={selectedSkill}
                  onChange={(e) => handleSkillChange(e.target.value)}
                >
                  {skillChoices.map((sk) => (
                    <option key={sk} value={sk}>{sk}</option>
                  ))}
                </select>
              </div>

              <div className="rounded-xl bg-indigo-50/70 border border-indigo-200 p-4 text-xs text-indigo-950 space-y-2">
                <div className="font-semibold flex items-center gap-1.5 text-slate-900">
                  <Info className="w-4 h-4 text-indigo-600 shrink-0" />
                  Every student attempts the same assessment standard.
                </div>
                <ul className="space-y-1 text-slate-700 list-disc list-inside">
                  <li>15 questions total.</li>
                  <li>5 Basic questions.</li>
                  <li>5 Intermediate questions.</li>
                  <li>5 Advanced questions.</li>
                  <li>75% minimum passing score.</li>
                  <li>AI-generated unique questions.</li>
                </ul>
              </div>

              <button
                type="button"
                disabled={starting || loadingInit}
                onClick={() => startTest()}
                className="btn-primary w-full"
              >
                <Sparkles className="w-4 h-4 text-cyan-300" />
                {starting ? 'Generating 15 Unique Questions...' : `Take ${selectedSkill} Assessment`}
                <ArrowRight className="w-4 h-4" />
              </button>
            </div>

            {claimedSkills.length > 0 && (
              <div className="card-surface p-6 space-y-3">
                <h3 className="text-sm font-bold text-slate-900">Your Discovered Claimed Skills</h3>
                <div className="space-y-2">
                  {claimedSkills.map((cs) => (
                    <div
                      key={cs.id}
                      className="p-3 rounded-lg bg-slate-50 border border-slate-200 flex items-center justify-between gap-2 text-xs"
                    >
                      <div>
                        <div className="font-semibold text-slate-900">{cs.skill_name}</div>
                        <div className="flex items-center gap-1.5 mt-1">
                          <Badge variant={cs.verification_status}>{cs.verification_status}</Badge>
                          {cs.latest_score != null && (
                            <span className="text-slate-600">{cs.latest_score}%</span>
                          )}
                        </div>
                      </div>
                      <button
                        type="button"
                        onClick={() => {
                          setSelectedSkill(cs.skill_name);
                          startTest(cs.skill_name);
                        }}
                        className="btn-secondary py-1.5 px-2.5 text-xs"
                      >
                        {cs.verification_status === 'Not Verified' ? 'Retake' : cs.verification_status === 'Verified' ? 'Re-test' : 'Take Test'}
                      </button>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>

          {/* Right Panel: Verification Rules + Attempt History */}
          <div className="lg:col-span-7 space-y-5">
            <div className="card-surface p-6 space-y-3">
              <div className="flex items-center gap-2">
                <ClipboardCheck className="w-5 h-5 text-indigo-600" />
                <h3 className="text-base font-bold text-slate-900">How Verification Works</h3>
              </div>
              <ul className="text-sm text-slate-600 space-y-2 list-disc list-inside">
                <li>Skills extracted during AI Skill Discovery start as <strong>Claimed</strong> and do not increase Career Readiness bars.</li>
                <li>Every test contains <strong>15 questions</strong> (5 Basic, 5 Intermediate, 5 Advanced) tailored to your skill.</li>
                <li>Score <strong>75% or higher (12+ correct)</strong> to verify the skill in <strong>My Skills</strong> and update <strong>Career Recommendations</strong>.</li>
                <li>Retakes automatically exclude all previously seen questions and target concepts where you struggled.</li>
                <li>All historical attempts are preserved for progress tracking.</li>
              </ul>
            </div>

            <div className="card-surface p-6">
              <div className="flex items-center justify-between mb-3">
                <div className="flex items-center gap-2">
                  <History className="w-4 h-4 text-indigo-600" />
                  <h3 className="text-sm font-bold text-slate-900">Attempt History for {selectedSkill}</h3>
                </div>
                <span className="text-xs text-slate-500">{history.length} attempt(s)</span>
              </div>
              {history.length === 0 ? (
                <p className="text-xs text-slate-500">No verification attempts recorded yet for {selectedSkill}.</p>
              ) : (
                <div className="space-y-2.5">
                  {history.map((att, idx) => (
                    <div key={att.id} className="p-3.5 rounded-xl bg-slate-50 border border-slate-200 flex flex-wrap items-center justify-between gap-2 text-xs">
                      <div>
                        <div className="flex items-center gap-2">
                          <span className="font-bold text-slate-900">Attempt #{history.length - idx}</span>
                          <Badge variant={att.verification_status}>{att.verification_status}</Badge>
                          <span className="text-slate-500">{att.correct_answers} / {att.total_questions} correct</span>
                        </div>
                        <div className="text-[11px] text-slate-400 mt-0.5">
                          {new Date(att.completed_at || att.started_at).toLocaleString()}
                        </div>
                      </div>
                      <div className="flex items-center gap-2.5">
                        <span className="text-sm font-extrabold text-indigo-700">{att.score_percentage}%</span>
                        {att.status === 'completed' && (
                          <button
                            type="button"
                            onClick={() => handleViewPastAttempt(att.id)}
                            className="btn-secondary py-1 px-2.5 text-xs"
                          >
                            Review
                          </button>
                        )}
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>
        </div>
      )}
    </Layout>
  );
}
