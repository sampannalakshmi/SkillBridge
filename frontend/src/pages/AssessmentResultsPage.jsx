import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  AlertCircle,
  ArrowLeft,
  ArrowRight,
  Award,
  Code2,
  Compass,
  Info,
  MessageSquare,
  Mic,
  Trash2,
  TrendingUp,
} from 'lucide-react';
import {
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import Layout from '../components/Layout';
import Badge from '../components/Badge';
import EmptyState from '../components/EmptyState';
import { api } from '../services/api';

export default function AssessmentResultsPage() {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const load = async () => {
    setLoading(true);
    setError('');
    try {
      const res = await api.getUnifiedResults();
      setData(res);
    } catch (err) {
      setError(err.message || 'Unable to load unified assessment results.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const handleDeleteAttempt = async (id) => {
    try {
      await api.deleteAssessmentAttempt(id);
      await load();
    } catch (err) {
      setError(err.message || 'Unable to delete assessment attempt.');
    }
  };

  return (
    <Layout
      title="Unified Assessment Results"
      subtitle="Separate scores across Real-World Coding, Written Communication, and Voice Communication"
    >
      <div className="mb-5 flex flex-wrap items-center justify-between gap-3">
        <Link to="/assessment" className="btn-secondary py-1.5 px-3 text-xs">
          <ArrowLeft className="w-3.5 h-3.5" />
          Back to Assessment Dashboard
        </Link>
        <div className="flex gap-2">
          <Link to="/skills" className="btn-secondary py-1.5 px-3 text-xs">Updated Skill Profile</Link>
          <Link to="/career-roles" className="btn-primary py-1.5 px-3 text-xs">
            <Compass className="w-3.5 h-3.5" />
            View Career Recommendations
          </Link>
        </div>
      </div>

      {error && (
        <div className="mb-4 rounded-lg bg-red-50 border border-red-200 p-3 text-sm text-red-700 flex items-center gap-2">
          <AlertCircle className="w-4 h-4 shrink-0" />
          {error}
        </div>
      )}

      {loading || !data ? (
        <div className="card-surface p-8 text-sm text-slate-500">Loading unified assessment results...</div>
      ) : (
        <div className="space-y-6">
          <div className="rounded-xl bg-indigo-50/70 border border-indigo-200 px-4 py-3 text-xs text-indigo-950 flex items-start gap-2">
            <Info className="w-4 h-4 text-indigo-600 shrink-0 mt-0.5" />
            <span>{data.score_policy_note}</span>
          </div>

          {/* Three Separate Category Score Cards */}
          <div className="grid grid-cols-1 md:grid-cols-3 gap-5">
            <div className="card-surface p-6">
              <div className="flex items-center justify-between mb-3">
                <span className="text-xs font-bold uppercase tracking-wider text-slate-500">Coding Skills Score</span>
                <Code2 className="w-5 h-5 text-indigo-600" />
              </div>
              <div className="text-3xl font-extrabold text-slate-900">
                {data.coding_score.latest_score != null ? `${data.coding_score.latest_score}%` : '—'}
              </div>
              <div className="text-xs text-slate-500 mt-1">
                {data.coding_score.attempts} attempt(s) · Avg:{' '}
                {data.coding_score.average_score != null ? `${data.coding_score.average_score}%` : 'N/A'}
              </div>
              <Link to="/assessment/coding" className="inline-flex items-center gap-1 text-xs font-semibold text-indigo-600 hover:underline mt-3">
                Practice Coding <ArrowRight className="w-3 h-3" />
              </Link>
            </div>

            <div className="card-surface p-6">
              <div className="flex items-center justify-between mb-3">
                <span className="text-xs font-bold uppercase tracking-wider text-slate-500">Written Communication Score</span>
                <MessageSquare className="w-5 h-5 text-cyan-600" />
              </div>
              <div className="text-3xl font-extrabold text-slate-900">
                {data.written_communication_score.latest_score != null ? `${data.written_communication_score.latest_score}%` : '—'}
              </div>
              <div className="text-xs text-slate-500 mt-1">
                {data.written_communication_score.attempts} attempt(s) · Avg:{' '}
                {data.written_communication_score.average_score != null ? `${data.written_communication_score.average_score}%` : 'N/A'}
              </div>
              <Link to="/assessment/communication" className="inline-flex items-center gap-1 text-xs font-semibold text-indigo-600 hover:underline mt-3">
                Take Written Task <ArrowRight className="w-3 h-3" />
              </Link>
            </div>

            <div className="card-surface p-6">
              <div className="flex items-center justify-between mb-3">
                <span className="text-xs font-bold uppercase tracking-wider text-slate-500">Voice Communication Score</span>
                <Mic className="w-5 h-5 text-navy-700" />
              </div>
              <div className="text-3xl font-extrabold text-slate-900">
                {data.voice_communication_score.latest_score != null ? `${data.voice_communication_score.latest_score}%` : '—'}
              </div>
              <div className="text-xs text-slate-500 mt-1">
                {data.voice_communication_score.attempts} attempt(s) · Avg:{' '}
                {data.voice_communication_score.average_score != null ? `${data.voice_communication_score.average_score}%` : 'N/A'}
              </div>
              <Link to="/assessment/voice" className="inline-flex items-center gap-1 text-xs font-semibold text-indigo-600 hover:underline mt-3">
                Record Voice Answer <ArrowRight className="w-3 h-3" />
              </Link>
            </div>
          </div>

          {/* Score Trends + Recommended Next */}
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
            <div className="lg:col-span-7 card-surface p-6">
              <h2 className="text-base font-bold text-slate-900 mb-1">Score Trends</h2>
              <p className="text-xs text-slate-500 mb-4">Chronological assessment performance across attempts</p>
              {data.score_trends?.length ? (
                <div className="h-64">
                  <ResponsiveContainer width="100%" height="100%">
                    <LineChart data={data.score_trends}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                      <XAxis dataKey="title" tick={{ fontSize: 10, fill: '#475569' }} />
                      <YAxis domain={[0, 100]} tick={{ fontSize: 11, fill: '#475569' }} />
                      <Tooltip />
                      <Line type="monotone" dataKey="score" name="Score %" stroke="#4f46e5" strokeWidth={2.5} dot={{ r: 4 }} />
                    </LineChart>
                  </ResponsiveContainer>
                </div>
              ) : (
                <EmptyState
                  icon={TrendingUp}
                  title="No attempts recorded yet"
                  description="Complete a coding challenge, written communication task, or voice prompt to see trends here."
                />
              )}
            </div>

            <div className="lg:col-span-5 card-surface p-6 space-y-4">
              <h2 className="text-base font-bold text-slate-900">Strong Areas & Focus Skills</h2>

              <div>
                <div className="text-xs font-semibold text-emerald-800 mb-1.5">Strong Areas (&gt;= 75%)</div>
                {data.strong_areas?.length ? (
                  <div className="flex flex-wrap gap-1.5">
                    {data.strong_areas.map((s) => (
                      <Badge key={`${s.skill_name}-${s.category}`} variant="Assessment-validated">
                        {s.skill_name} ({s.score}%)
                      </Badge>
                    ))}
                  </div>
                ) : (
                  <p className="text-xs text-slate-500">Score 75%+ on any skill assessment to highlight strong areas.</p>
                )}
              </div>

              <div>
                <div className="text-xs font-semibold text-amber-800 mb-1.5">Skills Needing Improvement (&lt; 75%)</div>
                {data.skills_needing_improvement?.length ? (
                  <div className="flex flex-wrap gap-1.5">
                    {data.skills_needing_improvement.map((s) => (
                      <Badge key={`${s.skill_name}-${s.category}`} variant="Self-reported">
                        {s.skill_name} ({s.score}%)
                      </Badge>
                    ))}
                  </div>
                ) : (
                  <p className="text-xs text-slate-500">None flagged below 75%.</p>
                )}
              </div>

              {data.recommended_next?.length > 0 && (
                <div className="pt-3 border-t border-slate-100">
                  <div className="text-xs font-bold uppercase tracking-wider text-slate-500 mb-2">
                    Recommended Next Assessments
                  </div>
                  <div className="space-y-2">
                    {data.recommended_next.map((rec, i) => (
                      <Link
                        key={i}
                        to={rec.route}
                        className="block rounded-lg border border-slate-200 bg-slate-50 px-3 py-2 text-xs font-medium text-navy-700 hover:border-indigo-300"
                      >
                        {rec.title} →
                      </Link>
                    ))}
                  </div>
                </div>
              )}
            </div>
          </div>

          {/* Skills Evaluated & Assessment History */}
          <div className="card-surface overflow-hidden">
            <div className="px-6 py-4 bg-slate-50 border-b border-slate-200 flex items-center justify-between">
              <div className="flex items-center gap-2">
                <Award className="w-4 h-4 text-indigo-600" />
                <h3 className="text-sm font-bold text-slate-900">Assessment History ({data.attempts.length})</h3>
              </div>
              <span className="text-xs text-slate-500">Tracks: {data.overall_progress.completed_tracks} / 3</span>
            </div>
            {data.attempts.length === 0 ? (
              <div className="p-6 text-sm text-slate-500">No assessment history yet.</div>
            ) : (
              <div className="divide-y divide-slate-100">
                {data.attempts.map((att) => (
                  <div key={att.id} className="p-4 sm:px-6 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
                    <div>
                      <div className="flex flex-wrap items-center gap-2">
                        <span className="font-semibold text-sm text-slate-900">{att.title}</span>
                        <Badge variant="neutral">{att.category.replace('_', ' ')}</Badge>
                        <Badge variant={att.difficulty}>{att.difficulty}</Badge>
                      </div>
                      <div className="text-xs text-slate-500 mt-0.5">
                        Mode: {att.execution_mode} · Completed: {new Date(att.completed_at).toLocaleString()}
                      </div>
                    </div>
                    <div className="flex items-center gap-3 shrink-0">
                      <span className="text-base font-bold text-indigo-700">{att.percentage}%</span>
                      <button
                        type="button"
                        onClick={() => handleDeleteAttempt(att.id)}
                        className="p-1.5 rounded-lg border border-slate-200 text-red-600 hover:bg-red-50"
                        title="Delete record / transcript"
                      >
                        <Trash2 className="w-4 h-4" />
                      </button>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      )}
    </Layout>
  );
}
