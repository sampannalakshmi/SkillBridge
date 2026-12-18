import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { AlertCircle, ArrowLeft, CheckCircle2, MessageSquare, Send } from 'lucide-react';
import Layout from '../components/Layout';
import Badge from '../components/Badge';
import { api } from '../services/api';

const TYPE_LABELS = {
  all: 'All Tasks',
  written: 'Written Communication',
  situational: 'Situational Communication',
  technical_explanation: 'Technical Explanation',
};

export default function CommunicationAssessmentPage() {
  const [questions, setQuestions] = useState([]);
  const [filterType, setFilterType] = useState('all');
  const [aiMode, setAiMode] = useState('demo');
  const [selectedQ, setSelectedQ] = useState(null);
  const [responseText, setResponseText] = useState('');
  const [result, setResult] = useState(null);

  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    async function load() {
      setLoading(true);
      setError('');
      try {
        const data = await api.getCommunicationQuestions(filterType);
        const list = data.questions || [];
        setQuestions(list);
        setAiMode(data.ai_evaluation_mode || 'demo');
        if (list.length && !selectedQ) {
          setSelectedQ(list[0]);
        }
      } catch (err) {
        setError(err.message || 'Unable to load communication tasks.');
      } finally {
        setLoading(false);
      }
    }
    load();
  }, [filterType]);

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!selectedQ || responseText.trim().length < 10) {
      setError('Please write at least 10 characters before submitting.');
      return;
    }
    setSubmitting(true);
    setError('');
    try {
      const res = await api.submitCommunicationResponse({
        question_id: selectedQ.id,
        response_text: responseText,
      });
      setResult(res);
    } catch (err) {
      setError(err.message || 'Failed to evaluate written response.');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <Layout
      title="Communication Assessment"
      subtitle="Evaluate written communication, workplace situational responses, and technical explanations"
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
        <Badge variant={aiMode}>{aiMode === 'live' ? 'Live AI Rubric Grading' : 'Demo Rubric Evaluation (Simulated)'}</Badge>
      </div>

      {error && (
        <div className="mb-4 rounded-lg bg-red-50 border border-red-200 p-3 text-sm text-red-700 flex items-center gap-2">
          <AlertCircle className="w-4 h-4 shrink-0" />
          {error}
        </div>
      )}

      <div className="flex flex-wrap gap-2 mb-6">
        {Object.entries(TYPE_LABELS).map(([k, label]) => (
          <button
            key={k}
            type="button"
            onClick={() => {
              setFilterType(k);
              setSelectedQ(null);
              setResult(null);
            }}
            className={`px-3.5 py-2 rounded-lg text-xs font-semibold transition-colors ${
              filterType === k
                ? 'bg-navy-700 text-white'
                : 'bg-white border border-slate-200 text-slate-600 hover:bg-slate-50'
            }`}
          >
            {label}
          </button>
        ))}
      </div>

      {loading ? (
        <div className="card-surface p-8 text-sm text-slate-500">Loading communication tasks...</div>
      ) : (
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
          {/* Task List */}
          <div className="lg:col-span-4 space-y-2.5">
            {questions.map((q) => (
              <button
                key={q.id}
                type="button"
                onClick={() => {
                  setSelectedQ(q);
                  setResponseText('');
                  setResult(null);
                  setError('');
                }}
                className={`w-full text-left card-surface p-4 transition-all ${
                  selectedQ?.id === q.id ? 'ring-2 ring-indigo-600 border-indigo-200' : 'hover:border-slate-300'
                }`}
              >
                <div className="flex items-center justify-between gap-2 mb-1">
                  <span className="text-[11px] font-bold uppercase text-indigo-600">
                    {q.assessment_type.replace('_', ' ')}
                  </span>
                  <Badge variant={q.difficulty}>{q.difficulty}</Badge>
                </div>
                <div className="font-semibold text-sm text-slate-900">{q.title}</div>
                <div className="text-xs text-slate-500 mt-1">Est. {q.estimated_minutes} mins</div>
              </button>
            ))}
          </div>

          {/* Workspace + Feedback */}
          <div className="lg:col-span-8 space-y-6">
            {selectedQ && (
              <form onSubmit={handleSubmit} className="card-surface p-6 space-y-4">
                <div className="flex flex-wrap items-start justify-between gap-2">
                  <div>
                    <span className="text-xs font-bold uppercase text-indigo-600">
                      {TYPE_LABELS[selectedQ.assessment_type] || selectedQ.assessment_type}
                    </span>
                    <h2 className="text-xl font-bold text-slate-900 mt-0.5">{selectedQ.title}</h2>
                  </div>
                  <Badge variant={selectedQ.difficulty}>{selectedQ.difficulty}</Badge>
                </div>

                {selectedQ.scenario_context && (
                  <div className="rounded-lg bg-slate-50 border border-slate-200 p-3 text-xs text-slate-600">
                    <strong>Context:</strong> {selectedQ.scenario_context}
                  </div>
                )}

                <p className="text-sm text-slate-800 leading-relaxed">{selectedQ.prompt}</p>

                <div>
                  <div className="flex justify-between text-xs text-slate-500 mb-1.5">
                    <span>Write your response clearly and professionally</span>
                    <span>{responseText.trim() ? responseText.trim().split(/\s+/).length : 0} words</span>
                  </div>
                  <textarea
                    rows={7}
                    required
                    className="input-field"
                    placeholder="Draft your email, situational reply, or technical explanation here..."
                    value={responseText}
                    onChange={(e) => setResponseText(e.target.value)}
                  />
                </div>

                <div className="flex items-center justify-between gap-3">
                  <span className="text-xs text-slate-500">
                    Evaluated on Clarity, Grammar, Vocabulary, Structure, Relevance, Tone & Technical Explanation.
                  </span>
                  <button type="submit" disabled={submitting} className="btn-primary shrink-0">
                    <Send className="w-4 h-4" />
                    {submitting ? 'Evaluating...' : 'Submit Response'}
                  </button>
                </div>
              </form>
            )}

            {result && (
              <div className="card-surface p-6 space-y-5">
                <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-100 pb-4">
                  <div>
                    <span className="text-xs font-bold uppercase text-emerald-700">Evaluation Complete</span>
                    <h3 className="text-2xl font-bold text-slate-900 mt-0.5">
                      Overall Score: {result.overall_score}%
                    </h3>
                    <p className="text-xs text-slate-500 mt-1">{result.summary}</p>
                  </div>
                  <CheckCircle2 className="w-8 h-8 text-emerald-600" />
                </div>

                {/* Criteria Breakdown */}
                <div>
                  <h4 className="text-xs font-bold uppercase tracking-wider text-slate-500 mb-3">
                    Category-Wise Criteria Scores
                  </h4>
                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                    {Object.entries(result.criteria_scores || {}).map(([crit, val]) => (
                      <div key={crit} className="rounded-lg border border-slate-200 bg-slate-50 p-3">
                        <div className="flex justify-between text-xs font-semibold text-slate-800 mb-1">
                          <span>{crit}</span>
                          <span className="text-indigo-700">{val}%</span>
                        </div>
                        <div className="w-full bg-slate-200 rounded-full h-1.5">
                          <div className="bg-indigo-600 h-1.5 rounded-full" style={{ width: `${val}%` }} />
                        </div>
                      </div>
                    ))}
                  </div>
                </div>

                <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-xs">
                  <div className="rounded-lg bg-emerald-50/50 border border-emerald-200 p-4">
                    <div className="font-bold text-emerald-900 mb-1.5">Positive Feedback</div>
                    <ul className="list-disc list-inside space-y-1 text-emerald-900">
                      {(result.strengths || []).map((s, i) => <li key={i}>{s}</li>)}
                    </ul>
                  </div>
                  <div className="rounded-lg bg-amber-50/50 border border-amber-200 p-4">
                    <div className="font-bold text-amber-900 mb-1.5">Areas to Improve</div>
                    <ul className="list-disc list-inside space-y-1 text-amber-900">
                      {(result.improvements || []).map((imp, i) => <li key={i}>{imp}</li>)}
                    </ul>
                  </div>
                </div>

                {result.improved_example && (
                  <div className="rounded-lg bg-slate-50 border border-slate-200 p-4 text-xs space-y-1.5">
                    <div className="font-bold text-slate-900 flex items-center gap-1.5">
                      <MessageSquare className="w-3.5 h-3.5 text-indigo-600" />
                      Improved Example Response
                    </div>
                    <pre className="whitespace-pre-wrap font-sans text-slate-700 leading-relaxed">{result.improved_example}</pre>
                  </div>
                )}

                {result.recommended_exercises?.length > 0 && (
                  <div className="text-xs">
                    <div className="font-bold text-slate-800 mb-1">Recommended Practice Exercises</div>
                    <ul className="list-disc list-inside text-slate-600 space-y-1">
                      {result.recommended_exercises.map((ex, i) => <li key={i}>{ex}</li>)}
                    </ul>
                  </div>
                )}
              </div>
            )}
          </div>
        </div>
      )}
    </Layout>
  );
}
