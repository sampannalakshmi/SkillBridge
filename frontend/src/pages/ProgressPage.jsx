import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { AlertCircle, ArrowUpRight, CheckCircle2, RotateCcw, TrendingUp } from 'lucide-react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import Layout from '../components/Layout';
import EmptyState from '../components/EmptyState';
import { api } from '../services/api';

export default function ProgressPage() {
  const [progress, setProgress] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    async function load() {
      setLoading(true);
      try {
        const data = await api.getProgress();
        setProgress(data);
      } catch (err) {
        setError(err.message || 'Unable to load progress data.');
      } finally {
        setLoading(false);
      }
    }
    load();
  }, []);

  const comparisonChartData = (progress?.skill_comparisons || []).map((c) => ({
    skill: c.skill_name,
    Initial: c.initial_score,
    Latest: c.latest_score,
  }));

  return (
    <Layout
      title="Reassessment & Learning Progress"
      subtitle="Compare baseline and latest assessment scores alongside roadmap and project milestones"
    >
      {error && (
        <div className="mb-4 rounded-lg bg-red-50 border border-red-200 p-3 text-sm text-red-700 flex items-center gap-2">
          <AlertCircle className="w-4 h-4 shrink-0" />
          {error}
        </div>
      )}

      {loading ? (
        <div className="card-surface p-8 text-sm text-slate-500">Loading your progress analytics...</div>
      ) : (
        <div className="space-y-6">
          {/* Overall Learning Progress Cards */}
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
            <div className="card-surface p-5">
              <div className="text-xs font-semibold uppercase tracking-wider text-slate-500">
                Roadmap Modules Completed
              </div>
              <div className="mt-2 text-2xl font-bold text-slate-900">
                {progress?.roadmap_summary?.completed_modules || 0} / {progress?.roadmap_summary?.total_modules || 0}
              </div>
              <div className="text-xs text-slate-500 mt-1">
                {progress?.roadmap_summary?.progress_percent || 0}% overall roadmap progress
              </div>
            </div>

            <div className="card-surface p-5">
              <div className="text-xs font-semibold uppercase tracking-wider text-slate-500">
                Completed Projects
              </div>
              <div className="mt-2 text-2xl font-bold text-slate-900">
                {progress?.completed_projects_count || 0}
              </div>
              <div className="text-xs text-slate-500 mt-1">
                <Link to="/projects" className="text-indigo-600 hover:underline">Log another project →</Link>
              </div>
            </div>

            <div className="card-surface p-5">
              <div className="text-xs font-semibold uppercase tracking-wider text-slate-500">
                Total Assessments Taken
              </div>
              <div className="mt-2 text-2xl font-bold text-slate-900">
                {progress?.assessment_history?.length || 0}
              </div>
              <div className="text-xs text-slate-500 mt-1">
                <Link to="/assessment" className="text-indigo-600 hover:underline">Take a reassessment →</Link>
              </div>
            </div>
          </div>

          {/* Initial vs Latest Score Comparison Chart */}
          <div className="card-surface p-6">
            <div className="flex flex-wrap items-center justify-between gap-3 mb-4">
              <div>
                <h2 className="text-base font-bold text-slate-900">Baseline vs. Latest Assessment Scores</h2>
                <p className="text-xs text-slate-500">
                  Shows real recorded assessment results only. Retake an assessment on the same skill to measure growth.
                </p>
              </div>
              <Link to="/assessment" className="btn-primary text-xs py-2">
                <RotateCcw className="w-3.5 h-3.5" />
                Retake Assessment
              </Link>
            </div>

            {comparisonChartData.length === 0 ? (
              <EmptyState
                icon={TrendingUp}
                title="No assessment baseline recorded yet"
                description="Complete your first skill assessment to establish a baseline score, then reassess later to track improvement."
                action={<Link to="/assessment" className="btn-primary text-xs">Start First Assessment</Link>}
              />
            ) : (
              <div className="h-72">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={comparisonChartData}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                    <XAxis dataKey="skill" tick={{ fontSize: 12, fill: '#475569' }} />
                    <YAxis domain={[0, 100]} tick={{ fontSize: 12, fill: '#475569' }} />
                    <Tooltip />
                    <Legend />
                    <Bar dataKey="Initial" name="Initial Score %" fill="#94a3b8" radius={[6, 6, 0, 0]} />
                    <Bar dataKey="Latest" name="Latest Score %" fill="#4f46e5" radius={[6, 6, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            )}
          </div>

          {/* Skill-wise Improvement Table */}
          {progress?.skill_comparisons?.length > 0 && (
            <div className="card-surface overflow-hidden">
              <div className="px-6 py-4 border-b border-slate-200 bg-slate-50">
                <h3 className="text-sm font-bold text-slate-900">Skill-Wise Assessment Comparison</h3>
              </div>
              <div className="overflow-x-auto">
                <table className="w-full text-left text-sm">
                  <thead className="bg-slate-50 text-xs uppercase text-slate-500 border-b border-slate-200">
                    <tr>
                      <th className="px-6 py-3">Skill</th>
                      <th className="px-6 py-3">Attempts</th>
                      <th className="px-6 py-3">Initial Score</th>
                      <th className="px-6 py-3">Latest Score</th>
                      <th className="px-6 py-3">Change</th>
                      <th className="px-6 py-3">Action</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {progress.skill_comparisons.map((row) => (
                      <tr key={row.skill_name}>
                        <td className="px-6 py-3.5 font-semibold text-slate-900">{row.skill_name}</td>
                        <td className="px-6 py-3.5 text-slate-600">{row.attempts}</td>
                        <td className="px-6 py-3.5 text-slate-700">
                          {row.initial_score}% <span className="text-xs text-slate-400">({row.initial_difficulty})</span>
                        </td>
                        <td className="px-6 py-3.5 font-semibold text-slate-900">
                          {row.latest_score}% <span className="text-xs text-slate-400">({row.latest_difficulty})</span>
                        </td>
                        <td className="px-6 py-3.5">
                          {row.improvement_delta === null ? (
                            <span className="text-xs text-slate-400">Baseline only (1 attempt)</span>
                          ) : (
                            <span
                              className={`inline-flex items-center gap-1 text-xs font-semibold ${
                                row.improvement_delta >= 0 ? 'text-emerald-700' : 'text-amber-700'
                              }`}
                            >
                              {row.improvement_delta >= 0 ? `+${row.improvement_delta}%` : `${row.improvement_delta}%`}
                              {!row.comparable_difficulty && (
                                <span className="text-slate-400 font-normal">(diff. level changed)</span>
                              )}
                            </span>
                          )}
                        </td>
                        <td className="px-6 py-3.5">
                          <Link
                            to={`/assessment?skill=${encodeURIComponent(row.skill_name)}`}
                            className="inline-flex items-center gap-1 text-xs font-semibold text-indigo-600 hover:underline"
                          >
                            Reassess <ArrowUpRight className="w-3.5 h-3.5" />
                          </Link>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}

          {/* Completed Projects List */}
          {progress?.completed_projects?.length > 0 && (
            <div className="card-surface p-6">
              <h3 className="text-sm font-bold text-slate-900 mb-3">Completed Practical Projects</h3>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                {progress.completed_projects.map((cp) => (
                  <div key={cp.id} className="p-3.5 rounded-lg bg-emerald-50/50 border border-emerald-200 flex items-start gap-2.5">
                    <CheckCircle2 className="w-4 h-4 text-emerald-600 shrink-0 mt-0.5" />
                    <div>
                      <div className="font-semibold text-sm text-slate-900">{cp.title}</div>
                      <div className="text-xs text-slate-600 mt-0.5">{cp.evidence_notes || 'Completed'}</div>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      )}
    </Layout>
  );
}
