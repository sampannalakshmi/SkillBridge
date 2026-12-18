import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { AlertCircle, ArrowLeft, CheckCircle2, Mic, Send, ShieldCheck } from 'lucide-react';
import Layout from '../components/Layout';
import Badge from '../components/Badge';
import VoiceRecorder from '../components/VoiceRecorder';
import { api } from '../services/api';

const VOICE_CATEGORIES = [
  'All',
  'Self Introduction',
  'Interview Practice',
  'Technical Speaking',
  'Workplace Communication',
];

export default function VoiceAssessmentPage() {
  const [questions, setQuestions] = useState([]);
  const [categoryFilter, setCategoryFilter] = useState('All');
  const [aiMode, setAiMode] = useState('demo');
  const [selectedQ, setSelectedQ] = useState(null);

  const [transcript, setTranscript] = useState('');
  const [durationSeconds, setDurationSeconds] = useState(0);
  const [source, setSource] = useState('browser_speech_api');
  const [consent, setConsent] = useState(true);

  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    async function load() {
      setLoading(true);
      setError('');
      try {
        const data = await api.getVoiceQuestions(categoryFilter === 'All' ? 'all' : categoryFilter);
        const list = data.questions || [];
        setQuestions(list);
        setAiMode(data.ai_evaluation_mode || 'demo');
        if (list.length && !selectedQ) {
          setSelectedQ(list[0]);
        }
      } catch (err) {
        setError(err.message || 'Unable to load voice prompts.');
      } finally {
        setLoading(false);
      }
    }
    load();
  }, [categoryFilter]);

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!selectedQ) return;
    if (!consent) {
      setError('Please confirm consent to evaluate and save your spoken transcript.');
      return;
    }
    if (transcript.trim().length < 5) {
      setError('Please record an answer or enter your spoken transcript before submitting.');
      return;
    }
    setSubmitting(true);
    setError('');
    try {
      const res = await api.submitVoiceTranscript({
        question_id: selectedQ.id,
        transcript: transcript.trim(),
        duration_seconds: durationSeconds,
        transcription_source: source,
        consent_to_evaluate: consent,
      });
      setResult(res);
    } catch (err) {
      setError(err.message || 'Voice transcript evaluation failed.');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <Layout
      title="Voice-Based Communication Assessment"
      subtitle="Practice speaking clearly for interviews, technical explanations, and workplace updates"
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

      {/* Privacy & Ethical Evaluation Banner */}
      <div className="mb-5 rounded-xl bg-indigo-50/70 border border-indigo-200 px-4 py-3 text-xs text-indigo-950 flex items-start gap-2.5">
        <ShieldCheck className="w-4 h-4 text-indigo-600 shrink-0 mt-0.5" />
        <span>
          <strong>Privacy & Fair Evaluation:</strong> Audio playback stays locally in your browser and is NOT uploaded.
          Only the transcript you review and consent to submit is evaluated—strictly on intelligibility, relevance, organization,
          grammar, and clarity (never accent, dialect, or personality).
        </span>
      </div>

      {error && (
        <div className="mb-4 rounded-lg bg-red-50 border border-red-200 p-3 text-sm text-red-700 flex items-center gap-2">
          <AlertCircle className="w-4 h-4 shrink-0" />
          {error}
        </div>
      )}

      <div className="flex flex-wrap gap-2 mb-6">
        {VOICE_CATEGORIES.map((cat) => (
          <button
            key={cat}
            type="button"
            onClick={() => {
              setCategoryFilter(cat);
              setSelectedQ(null);
              setResult(null);
            }}
            className={`px-3.5 py-2 rounded-lg text-xs font-semibold transition-colors ${
              categoryFilter === cat
                ? 'bg-navy-700 text-white'
                : 'bg-white border border-slate-200 text-slate-600 hover:bg-slate-50'
            }`}
          >
            {cat}
          </button>
        ))}
      </div>

      {loading ? (
        <div className="card-surface p-8 text-sm text-slate-500">Loading voice prompts...</div>
      ) : (
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
          {/* Prompt List */}
          <div className="lg:col-span-4 space-y-2.5">
            {questions.map((q) => (
              <button
                key={q.id}
                type="button"
                onClick={() => {
                  setSelectedQ(q);
                  setTranscript('');
                  setDurationSeconds(0);
                  setResult(null);
                  setError('');
                }}
                className={`w-full text-left card-surface p-4 transition-all ${
                  selectedQ?.id === q.id ? 'ring-2 ring-indigo-600 border-indigo-200' : 'hover:border-slate-300'
                }`}
              >
                <div className="flex items-center justify-between gap-2 mb-1">
                  <span className="text-[11px] font-bold uppercase text-indigo-600">{q.category}</span>
                  <Badge variant={q.difficulty}>{q.difficulty}</Badge>
                </div>
                <div className="font-semibold text-sm text-slate-900">{q.title}</div>
                <div className="text-xs text-slate-500 mt-1">Est. {q.estimated_minutes} mins</div>
              </button>
            ))}
          </div>

          {/* Recorder + Feedback */}
          <div className="lg:col-span-8 space-y-6">
            {selectedQ && (
              <form onSubmit={handleSubmit} className="card-surface p-6 space-y-5">
                <div className="flex flex-wrap items-start justify-between gap-2">
                  <div>
                    <span className="text-xs font-bold uppercase text-indigo-600">{selectedQ.category}</span>
                    <h2 className="text-xl font-bold text-slate-900 mt-0.5">{selectedQ.title}</h2>
                  </div>
                  <Badge variant={selectedQ.difficulty}>{selectedQ.difficulty}</Badge>
                </div>

                <div className="rounded-lg bg-slate-50 border border-slate-200 p-3.5 text-xs text-slate-600">
                  <strong>Instructions:</strong> {selectedQ.instructions}
                </div>

                <div className="rounded-xl bg-navy-50/50 border border-navy-100 p-4">
                  <div className="text-xs font-bold uppercase tracking-wider text-navy-700 mb-1 flex items-center gap-1.5">
                    <Mic className="w-3.5 h-3.5" />
                    Speaking Prompt
                  </div>
                  <p className="text-sm font-medium text-slate-900">{selectedQ.prompt}</p>
                </div>

                <VoiceRecorder
                  transcript={transcript}
                  onTranscriptChange={setTranscript}
                  durationSeconds={durationSeconds}
                  onDurationChange={setDurationSeconds}
                  onSourceChange={setSource}
                />

                <label className="flex items-start gap-2.5 text-xs text-slate-700 cursor-pointer">
                  <input
                    type="checkbox"
                    checked={consent}
                    onChange={(e) => setConsent(e.target.checked)}
                    className="mt-0.5 rounded border-slate-300 text-indigo-600"
                  />
                  <span>
                    I consent to submit this reviewed transcript for SkillBridge communication evaluation and save the score in my assessment history (I can delete it later from Unified Results).
                  </span>
                </label>

                <div className="flex justify-end">
                  <button type="submit" disabled={submitting} className="btn-primary">
                    <Send className="w-4 h-4" />
                    {submitting ? 'Evaluating Transcript...' : 'Submit Transcript for Feedback'}
                  </button>
                </div>
              </form>
            )}

            {result && (
              <div className="card-surface p-6 space-y-5">
                <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-100 pb-4">
                  <div>
                    <span className="text-xs font-bold uppercase text-emerald-700">Voice Assessment Complete</span>
                    <h3 className="text-2xl font-bold text-slate-900 mt-0.5">
                      Communication Score: {result.overall_score}%
                    </h3>
                    <p className="text-xs text-slate-500 mt-1">{result.summary}</p>
                  </div>
                  <CheckCircle2 className="w-8 h-8 text-emerald-600" />
                </div>

                <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                  {Object.entries(result.criteria_scores || {}).map(([crit, val]) => (
                    <div key={crit} className="rounded-lg border border-slate-200 bg-slate-50 p-3">
                      <div className="flex justify-between text-xs font-semibold text-slate-800 mb-1">
                        <span>{crit}</span>
                        <span className="text-indigo-700">{val}%</span>
                      </div>
                      <div className="w-full bg-slate-200 rounded-full h-1.5">
                        <div className="bg-cyan-600 h-1.5 rounded-full" style={{ width: `${val}%` }} />
                      </div>
                    </div>
                  ))}
                </div>

                <div className="rounded-lg bg-slate-50 border border-slate-200 p-4 text-xs">
                  <div className="font-bold text-slate-800 mb-1">Submitted Transcript</div>
                  <p className="text-slate-700 leading-relaxed">{result.transcript}</p>
                </div>

                <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-xs">
                  <div className="rounded-lg bg-emerald-50/50 border border-emerald-200 p-4">
                    <div className="font-bold text-emerald-900 mb-1.5">Strengths</div>
                    <ul className="list-disc list-inside space-y-1 text-emerald-900">
                      {(result.strengths || []).map((s, i) => <li key={i}>{s}</li>)}
                    </ul>
                  </div>
                  <div className="rounded-lg bg-amber-50/50 border border-amber-200 p-4">
                    <div className="font-bold text-amber-900 mb-1.5">Improvement Suggestions</div>
                    <ul className="list-disc list-inside space-y-1 text-amber-900">
                      {(result.improvements || []).map((imp, i) => <li key={i}>{imp}</li>)}
                    </ul>
                  </div>
                </div>

                {result.improved_example && (
                  <div className="rounded-lg bg-slate-50 border border-slate-200 p-4 text-xs space-y-1">
                    <div className="font-bold text-slate-900">Example Improved Answer</div>
                    <p className="text-slate-700 leading-relaxed">{result.improved_example}</p>
                  </div>
                )}

                {result.next_practice_question && (
                  <div className="rounded-lg bg-indigo-50 border border-indigo-200 p-3.5 text-xs text-indigo-950">
                    <strong>Suggested Next Practice Question:</strong> {result.next_practice_question}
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
