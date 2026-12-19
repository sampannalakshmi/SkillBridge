import React, { useEffect, useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import {
  AlertCircle,
  ArrowLeft,
  ArrowRight,
  BarChart3,
  CheckCircle2,
  ClipboardCheck,
  Clock,
  Code2,
  MessageSquare,
  Mic,
  RotateCcw,
  ShieldAlert,
} from 'lucide-react';
import Layout from '../components/Layout';
import Badge from '../components/Badge';
import { api } from '../services/api';

const CATEGORY_ICONS = {
  coding: Code2,
  written_communication: MessageSquare,
  voice_communication: Mic,
};

export default function AssessmentPage() {
  const [searchParams] = useSearchParams();
  const initialSkill = searchParams.get('skill') || '';

  const [viewTab, setViewTab] = useState(initialSkill ? 'skill_quiz' : 'dashboard');
  const [categories, setCategories] = useState([]);
  const [perfSummary, setPerfSummary] = useState(null);

  // Preserved Skill-Validation Quiz State
  const [available, setAvailable] = useState([]);
  const [aiMode, setAiMode] = useState('demo');
  const [selectedSkill, setSelectedSkill] = useState(initialSkill || 'Python');
  const [difficulty, setDifficulty] = useState('Beginner');
  const [isReassessment, setIsReassessment] = useState(false);

  const [assessment, setAssessment] = useState(null);
  const [questions, setQuestions] = useState([]);
  const [currentIndex, setCurrentIndex] = useState(0);
  const [answers, setAnswers] = useState({});
  const [submissionResult, setSubmissionResult] = useState(null);
  const [history, setHistory] = useState([]);

  const [loading, setLoading] = useState(true);
  const [starting, setStarting] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    async function load() {
      setLoading(true);
      try {
        const [catData, avail, hist] = await Promise.all([
          api.getAssessmentCategories(),
          api.getAvailableAssessments(),
          api.getAssessmentHistory(),
        ]);
        setCategories(catData.categories || []);
        setPerfSummary(catData.performance_summary || null);
        const list = avail.available_skills || [];
        setAvailable(list);
        setAiMode(avail.ai_evaluation_mode || 'demo');
        setHistory(hist.results || []);
        if (list.length && initialSkill && !list.some((s) => s.skill_name.toLowerCase() === initialSkill.toLowerCase())) {
          setSelectedSkill(list[0].skill_name);
        } else if (list.length && !initialSkill) {
          setSelectedSkill(list[0].skill_name);
        }
      } catch (err) {
        setError(err.message || 'Unable to load assessments.');
      } finally {
        setLoading(false);
      }
    }
    load();
  }, [initialSkill]);

  const handleStart = async () => {
    setError('');
    setSubmissionResult(null);
    setStarting(true);
    try {
      const data = await api.startAssessment({
        skill_name: selectedSkill,
        difficulty,
        is_reassessment: isReassessment,
      });
      setAssessment(data.assessment);
      setQuestions(data.questions || []);
      setCurrentIndex(0);
      setAnswers({});
      setAiMode(data.ai_evaluation_mode || 'demo');
    } catch (err) {
      setError(err.message || 'Could not start assessment.');
    } finally {
      setStarting(false);
    }
  };

  const handleSubmit = async () => {
    if (!assessment) return;
    setError('');
    setSubmitting(true);
    try {
      const formatted = questions.map((q) => ({
        question_id: q.id,
        answer_text: answers[q.id] || '',
      }));
      const res = await api.submitAssessment({
        assessment_id: assessment.id,
        answers: formatted,
      });
      setSubmissionResult(res);
      setAssessment(null);
      const hist = await api.getAssessmentHistory();
      setHistory(hist.results || []);
    } catch (err) {
      setError(err.message || 'Failed to submit assessment.');
    } finally {
      setSubmitting(false);
    }
  };

  const currentQuestion = questions[currentIndex];

  return (
    <Layout
      title="Skill Assessment Platform"
      subtitle="Evaluate real-world coding, written communication, spoken communication, and topic knowledge"
    >
      {error && (
        <div className="mb-5 rounded-lg bg-red-50 border border-red-200 p-3 text-sm text-red-700 flex items-center gap-2">
          <AlertCircle className="w-4 h-4 shrink-0" />
          {error}
        </div>
      )}

      {/* Top Mode Navigation Tabs */}
      <div className="flex flex-wrap items-center justify-between gap-3 mb-6">
        <div className="flex flex-wrap gap-2">
          <button
            type="button"
            onClick={() => setViewTab('dashboard')}
            className={`px-4 py-2 rounded-lg text-xs sm:text-sm font-semibold transition-colors ${
              viewTab === 'dashboard'
                ? 'bg-navy-700 text-white'
                : 'bg-white border border-slate-200 text-slate-600 hover:bg-slate-50'
            }`}
          >
            Assessment Categories
          </button>
          <button
            type="button"
            onClick={() => setViewTab('skill_quiz')}
            className={`px-4 py-2 rounded-lg text-xs sm:text-sm font-semibold transition-colors ${
              viewTab === 'skill_quiz'
                ? 'bg-navy-700 text-white'
                : 'bg-white border border-slate-200 text-slate-600 hover:bg-slate-50'
            }`}
          >
            Topic Validation Quizzes
          </button>
        </div>

        <Link to="/assessment/results" className="btn-secondary py-2 px-3.5 text-xs sm:text-sm">
          <BarChart3 className="w-4 h-4 text-indigo-600" />
          Unified Assessment Results
        </Link>
      </div>

      {/* Prominent 15-Question Adaptive Skill Verification CTA */}
      <div className="mb-6 card-surface p-5 border-indigo-200 bg-indigo-50/50 flex flex-wrap items-center justify-between gap-4">
        <div className="space-y-1">
          <div className="flex items-center gap-2">
            <ClipboardCheck className="w-5 h-5 text-indigo-600" />
            <h2 className="text-base font-bold text-slate-900">15-Question Adaptive Skill Verification Tests</h2>
          </div>
          <p className="text-xs sm:text-sm text-slate-600">
            Verify claimed skills (Python, SQL, JavaScript, React, Java, DSA &amp; more) with 15 unique questions
            (5 Basic · 5 Intermediate · 5 Advanced). Score <strong>75%+</strong> to unlock Verified My Skills &amp; Career Readiness.
          </p>
        </div>
        <Link to={initialSkill ? `/assessment/skill-test?skill=${encodeURIComponent(initialSkill)}` : '/assessment/skill-test'} className="btn-primary text-xs sm:text-sm">
          Open 15-Question Skill Verification
          <ArrowRight className="w-4 h-4" />
        </Link>
      </div>

      {viewTab === 'dashboard' ? (
        <div className="space-y-6">
          {/* Overall Assessment Performance Dashboard */}
          {perfSummary && (
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
              <div className="card-surface p-5">
                <div className="text-xs font-semibold uppercase tracking-wider text-slate-500">Categories Completed</div>
                <div className="mt-2 text-2xl font-bold text-slate-900">
                  {perfSummary.completed_categories} / {perfSummary.total_categories}
                </div>
                <div className="text-xs text-slate-500 mt-1">{perfSummary.total_attempts} total assessment(s)</div>
              </div>
              <div className="card-surface p-5">
                <div className="text-xs font-semibold uppercase tracking-wider text-slate-500">Latest Coding Score</div>
                <div className="mt-2 text-2xl font-bold text-indigo-700">
                  {perfSummary.coding_score != null ? `${perfSummary.coding_score}%` : '—'}
                </div>
                <div className="text-xs text-slate-500 mt-1">Evaluated independently</div>
              </div>
              <div className="card-surface p-5">
                <div className="text-xs font-semibold uppercase tracking-wider text-slate-500">Written Communication</div>
                <div className="mt-2 text-2xl font-bold text-cyan-700">
                  {perfSummary.written_communication_score != null ? `${perfSummary.written_communication_score}%` : '—'}
                </div>
                <div className="text-xs text-slate-500 mt-1">Evaluated independently</div>
              </div>
              <div className="card-surface p-5">
                <div className="text-xs font-semibold uppercase tracking-wider text-slate-500">Voice Communication</div>
                <div className="mt-2 text-2xl font-bold text-navy-700">
                  {perfSummary.voice_communication_score != null ? `${perfSummary.voice_communication_score}%` : '—'}
                </div>
                <div className="text-xs text-slate-500 mt-1">Evaluated independently</div>
              </div>
            </div>
          )}

          {/* Three Category Cards */}
          {loading ? (
            <div className="card-surface p-8 text-sm text-slate-500">Loading assessment categories...</div>
          ) : (
            <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
              {categories.map((cat) => {
                const Icon = CATEGORY_ICONS[cat.key] || ClipboardCheck;
                const isDone = cat.completion_status === 'Completed';
                return (
                  <div key={cat.key} className="card-surface p-6 flex flex-col justify-between hover:border-indigo-300 transition-colors">
                    <div className="space-y-4">
                      <div className="flex items-start justify-between gap-2">
                        <div className="w-11 h-11 rounded-xl bg-navy-50 text-navy-700 flex items-center justify-center">
                          <Icon className="w-5 h-5" />
                        </div>
                        <Badge variant={isDone ? 'Assessment-validated' : 'neutral'}>
                          {cat.completion_status}
                        </Badge>
                      </div>

                      <div>
                        <h2 className="text-lg font-bold text-slate-900">{cat.title}</h2>
                        <p className="text-sm text-slate-600 mt-1.5 leading-relaxed">{cat.description}</p>
                      </div>

                      <div>
                        <div className="text-xs font-semibold text-slate-700 mb-1.5">Skills Evaluated</div>
                        <div className="flex flex-wrap gap-1.5">
                          {(cat.skills_evaluated || []).map((sk) => (
                            <span key={sk} className="rounded-full bg-slate-100 border border-slate-200 px-2.5 py-0.5 text-xs text-slate-700">
                              {sk}
                            </span>
                          ))}
                        </div>
                      </div>

                      <div className="grid grid-cols-2 gap-2 text-xs text-slate-600 bg-slate-50 border border-slate-200 rounded-lg p-3">
                        <div>
                          <div className="text-slate-400">Difficulty</div>
                          <div className="font-semibold text-slate-800">{(cat.difficulty_levels || []).join(', ')}</div>
                        </div>
                        <div>
                          <div className="text-slate-400">Est. Duration</div>
                          <div className="font-semibold text-slate-800 inline-flex items-center gap-1">
                            <Clock className="w-3 h-3" />
                            {cat.estimated_duration}
                          </div>
                        </div>
                      </div>

                      <div className="flex items-center justify-between text-xs pt-1">
                        <span className="text-slate-500">Previous Score:</span>
                        <span className="font-bold text-indigo-700">
                          {cat.previous_score != null ? `${cat.previous_score}% (${cat.attempts_count} attempt${cat.attempts_count > 1 ? 's' : ''})` : 'No attempts yet'}
                        </span>
                      </div>
                    </div>

                    <div className="mt-5 pt-4 border-t border-slate-100 space-y-2">
                      <div className="text-[11px] text-slate-400">Mode: {cat.mode_label} · {cat.available_count} tasks</div>
                      <Link to={cat.route} className="btn-primary w-full text-xs sm:text-sm">
                        {isDone ? 'Continue / Retake Assessment' : 'Start Assessment'}
                        <ArrowRight className="w-4 h-4" />
                      </Link>
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </div>
      ) : (
        /* Preserved Topic-Level Skill Validation Quiz Experience */
        <>
          <div className="mb-6 rounded-xl bg-slate-100 border border-slate-200 px-4 py-3 text-xs text-slate-700 flex flex-wrap items-center justify-between gap-2">
            <div className="flex items-center gap-2">
              <ShieldAlert className="w-4 h-4 text-indigo-600 shrink-0" />
              <span>
                Multiple-choice and True/False items are graded objectively in Python. Written & conceptual coding prompts use{' '}
                <strong>{aiMode === 'live' ? 'Live AI Rubric Grading' : 'Transparent Demo Rubric Evaluation (Simulated)'}</strong>.
              </span>
            </div>
            <Badge variant={aiMode}>{aiMode === 'live' ? 'Live AI Grading' : 'Demo Rubric Mode'}</Badge>
          </div>

          {assessment && currentQuestion ? (
            <div className="card-surface p-6 sm:p-8 max-w-3xl mx-auto">
              <div className="flex items-center justify-between border-b border-slate-100 pb-4 mb-6">
                <div>
                  <span className="text-xs font-semibold uppercase tracking-wider text-indigo-600">
                    {assessment.skill_name} · {assessment.difficulty}
                  </span>
                  <h2 className="text-lg font-bold text-slate-900 mt-0.5">
                    Question {currentIndex + 1} of {questions.length}
                  </h2>
                </div>
                <Badge variant="neutral">{currentQuestion.question_type.replace('_', ' ')}</Badge>
              </div>

              <div className="w-full bg-slate-100 rounded-full h-1.5 mb-6">
                <div
                  className="bg-indigo-600 h-1.5 rounded-full transition-all"
                  style={{ width: `${((currentIndex + 1) / questions.length) * 100}%` }}
                />
              </div>

              <p className="text-base font-medium text-slate-900 mb-5 leading-relaxed">{currentQuestion.prompt}</p>

              {currentQuestion.options && currentQuestion.options.length > 0 ? (
                <div className="space-y-2.5">
                  {currentQuestion.options.map((opt) => {
                    const selected = answers[currentQuestion.id] === opt;
                    return (
                      <button
                        key={opt}
                        type="button"
                        onClick={() => setAnswers((prev) => ({ ...prev, [currentQuestion.id]: opt }))}
                        className={`w-full text-left px-4 py-3 rounded-xl border text-sm transition-colors ${
                          selected
                            ? 'border-indigo-600 bg-indigo-50 text-indigo-900 font-medium'
                            : 'border-slate-200 hover:bg-slate-50 text-slate-700'
                        }`}
                      >
                        {opt}
                      </button>
                    );
                  })}
                </div>
              ) : (
                <div>
                  <label className="block text-xs font-semibold uppercase tracking-wider text-slate-500 mb-2">
                    Your Answer ({currentQuestion.max_points} points)
                  </label>
                  <textarea
                    rows={4}
                    className="input-field"
                    placeholder="Write a clear, concise explanation..."
                    value={answers[currentQuestion.id] || ''}
                    onChange={(e) => setAnswers((prev) => ({ ...prev, [currentQuestion.id]: e.target.value }))}
                  />
                </div>
              )}

              <div className="mt-8 pt-4 border-t border-slate-100 flex items-center justify-between">
                <button
                  type="button"
                  disabled={currentIndex === 0}
                  onClick={() => setCurrentIndex((i) => Math.max(0, i - 1))}
                  className="btn-secondary"
                >
                  <ArrowLeft className="w-4 h-4" />
                  Previous
                </button>

                {currentIndex < questions.length - 1 ? (
                  <button
                    type="button"
                    onClick={() => setCurrentIndex((i) => Math.min(questions.length - 1, i + 1))}
                    className="btn-primary"
                  >
                    Next
                    <ArrowRight className="w-4 h-4" />
                  </button>
                ) : (
                  <button
                    type="button"
                    disabled={submitting}
                    onClick={handleSubmit}
                    className="btn-primary bg-emerald-700 hover:bg-emerald-800"
                  >
                    <CheckCircle2 className="w-4 h-4" />
                    {submitting ? 'Evaluating...' : 'Submit Assessment'}
                  </button>
                )}
              </div>
            </div>
          ) : (
            <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
              <div className="lg:col-span-5 space-y-6">
                <div className="card-surface p-6 space-y-4">
                  <div className="flex items-center gap-2.5">
                    <ClipboardCheck className="w-5 h-5 text-indigo-600" />
                    <h2 className="text-base font-bold text-slate-900">Start Skill Validation Quiz</h2>
                  </div>

                  {loading ? (
                    <div className="text-sm text-slate-500">Loading available skills...</div>
                  ) : (
                    <>
                      <div>
                        <label className="block text-sm font-medium text-slate-700 mb-1">Select Skill</label>
                        <select
                          className="input-field"
                          value={selectedSkill}
                          onChange={(e) => setSelectedSkill(e.target.value)}
                        >
                          {available.map((item) => (
                            <option key={item.skill_name} value={item.skill_name}>
                              {item.skill_name} ({item.total_questions} questions)
                            </option>
                          ))}
                        </select>
                      </div>

                      <div>
                        <label className="block text-sm font-medium text-slate-700 mb-1">Difficulty</label>
                        <div className="grid grid-cols-3 gap-2">
                          {['Beginner', 'Intermediate', 'Advanced'].map((d) => (
                            <button
                              key={d}
                              type="button"
                              onClick={() => setDifficulty(d)}
                              className={`py-2 px-3 rounded-lg border text-xs font-semibold transition-colors ${
                                difficulty === d
                                  ? 'bg-navy-700 text-white border-navy-700'
                                  : 'bg-white text-slate-700 border-slate-200 hover:bg-slate-50'
                              }`}
                            >
                              {d}
                            </button>
                          ))}
                        </div>
                      </div>

                      <label className="flex items-center gap-2 text-xs text-slate-600 cursor-pointer">
                        <input
                          type="checkbox"
                          checked={isReassessment}
                          onChange={(e) => setIsReassessment(e.target.checked)}
                          className="rounded border-slate-300 text-indigo-600"
                        />
                        Mark as Reassessment (compares against baseline in Progress)
                      </label>

                      <button type="button" disabled={starting} onClick={handleStart} className="btn-primary w-full">
                        {starting ? 'Starting...' : 'Start Quiz'}
                        <ArrowRight className="w-4 h-4" />
                      </button>
                    </>
                  )}
                </div>

                <div className="card-surface p-6">
                  <h3 className="font-semibold text-slate-900 mb-3 text-sm">Recent Quiz Results</h3>
                  {history.length === 0 ? (
                    <p className="text-xs text-slate-500">No topic quizzes taken yet.</p>
                  ) : (
                    <div className="space-y-2.5 max-h-64 overflow-y-auto">
                      {[...history].reverse().map((r) => (
                        <div key={r.id} className="p-3 rounded-lg bg-slate-50 border border-slate-200 flex items-center justify-between text-xs">
                          <div>
                            <div className="font-semibold text-slate-900">{r.skill_name}</div>
                            <div className="text-slate-500">{r.difficulty} · {r.evaluation_mode}</div>
                          </div>
                          <span className="font-bold text-indigo-700 text-sm">{r.percentage}%</span>
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              </div>

              <div className="lg:col-span-7">
                {submissionResult ? (
                  <div className="card-surface p-6 space-y-5">
                    <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-100 pb-4">
                      <div>
                        <span className="text-xs font-semibold uppercase tracking-wider text-emerald-700">
                          Quiz Completed
                        </span>
                        <h3 className="text-xl font-bold text-slate-900 mt-0.5">
                          {submissionResult.result.skill_name}: {submissionResult.result.percentage}%
                        </h3>
                        <p className="text-xs text-slate-500 mt-1">{submissionResult.result.feedback_summary}</p>
                      </div>
                      <div className="text-right">
                        <Badge variant="Assessment-validated">{submissionResult.updated_skill_status}</Badge>
                        <div className="text-xs text-slate-600 mt-1">
                          Validated Level: <strong>{submissionResult.validated_proficiency}</strong>
                        </div>
                      </div>
                    </div>

                    <div className="space-y-3">
                      {submissionResult.answers.map((ans, idx) => (
                        <div key={ans.id} className="p-4 rounded-xl border border-slate-200 bg-slate-50/70 space-y-1.5">
                          <div className="flex items-center justify-between gap-2">
                            <span className="text-xs font-bold text-slate-500">Question {idx + 1}</span>
                            <span className={`text-xs font-semibold ${ans.is_correct ? 'text-emerald-700' : 'text-amber-700'}`}>
                              {ans.points_awarded} / {ans.max_points} pts
                            </span>
                          </div>
                          <p className="text-sm font-medium text-slate-900">{ans.prompt}</p>
                          <p className="text-xs text-slate-600">
                            <span className="font-medium">Your answer:</span> {ans.answer_text || '(blank)'}
                          </p>
                          <p className="text-xs text-slate-700 bg-white border border-slate-200 rounded-lg p-2.5">
                            {ans.feedback}
                          </p>
                        </div>
                      ))}
                    </div>

                    <div className="flex flex-wrap gap-3 pt-2">
                      <Link to="/career-roles" className="btn-primary">Explore Career Recommendations</Link>
                      <Link to="/progress" className="btn-secondary">View Progress</Link>
                      <button
                        type="button"
                        onClick={() => {
                          setIsReassessment(true);
                          setSubmissionResult(null);
                        }}
                        className="btn-secondary"
                      >
                        <RotateCcw className="w-4 h-4" />
                        Take Another
                      </button>
                    </div>
                  </div>
                ) : (
                  <div className="card-surface p-8 text-center">
                    <ClipboardCheck className="w-10 h-10 text-indigo-600 mx-auto mb-3" />
                    <h3 className="text-base font-bold text-slate-900">Topic-Specific Skill Validation</h3>
                    <p className="text-sm text-slate-500 max-w-md mx-auto mt-1">
                      Validate individual skills like Python, React, SQL, or FastAPI, or switch back to{' '}
                      <button type="button" onClick={() => setViewTab('dashboard')} className="text-indigo-600 font-semibold hover:underline">
                        Assessment Categories
                      </button>{' '}
                      for Coding, Written Communication, and Voice Assessments.
                    </p>
                  </div>
                )}
              </div>
            </div>
          )}
        </>
      )}
    </Layout>
  );
}
