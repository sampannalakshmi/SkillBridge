import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  Activity,
  ArrowRight,
  Award,
  Briefcase,
  CheckCircle2,
  Compass,
  Flame,
  FolderGit2,
  Map,
  MessageSquareText,
  TrendingUp,
  UserCheck,
} from 'lucide-react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import Layout from '../components/Layout';
import Badge from '../components/Badge';
import EmptyState from '../components/EmptyState';
import { useAuth } from '../context/AuthContext';
import { api } from '../services/api';

const QUICK_ACTIONS = [
  {
    to: '/discovery',
    title: 'Discover My Skills',
    desc: 'Chat with AI assistant to map what you know.',
    icon: MessageSquareText,
    color: 'bg-indigo-50 text-indigo-600',
  },
  {
    to: '/assessment',
    title: 'Take Assessment',
    desc: 'Validate skills with quizzes & rubric grading.',
    icon: UserCheck,
    color: 'bg-cyan-50 text-cyan-700',
  },
  {
    to: '/career-roles',
    title: 'Explore Career Roles',
    desc: 'Check role overlap & choose your target.',
    icon: Compass,
    color: 'bg-navy-50 text-navy-700',
  },
  {
    to: '/roadmap',
    title: 'View My Roadmap',
    desc: 'Follow your personalized learning modules.',
    icon: Map,
    color: 'bg-emerald-50 text-emerald-700',
  },
  {
    to: '/opportunities',
    title: 'Explore Opportunities',
    desc: 'Filter sample internships and entry roles.',
    icon: Briefcase,
    color: 'bg-amber-50 text-amber-700',
  },
];

export default function DashboardPage() {
  const { user, systemStatus } = useAuth();
  const [progress, setProgress] = useState(null);
  const [recommendations, setRecommendations] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    let active = true;
    async function load() {
      setLoading(true);
      setError('');
      try {
        const [progData, recData] = await Promise.all([
          api.getProgress(),
          api.getCareerRecommendations(),
        ]);
        if (!active) return;
        setProgress(progData);
        setRecommendations(recData.recommendations?.slice(0, 3) || []);
      } catch (err) {
        if (active) setError(err.message || 'Unable to load dashboard data.');
      } finally {
        if (active) setLoading(false);
      }
    }
    load();
    return () => {
      active = false;
    };
  }, []);

  const assessmentChartData = (progress?.assessment_history || []).map((r, idx) => ({
    name: `${r.skill_name} #${idx + 1}`,
    score: r.percentage,
  }));

  return (
    <Layout
      title={`Welcome back, ${user?.full_name?.split(' ')[0] || 'Student'}`}
      subtitle="Your skill discovery, validation, and career readiness overview"
    >
      {loading ? (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 animate-pulse">
          {[1, 2, 3, 4].map((i) => (
            <div key={i} className="card-surface h-28 bg-slate-100" />
          ))}
        </div>
      ) : error ? (
        <div className="card-surface p-6 text-red-700 bg-red-50 border-red-200">{error}</div>
      ) : (
        <div className="space-y-6">
          {systemStatus?.database_mode !== 'supabase' && (
            <div className="rounded-xl bg-amber-50/80 border border-amber-200 px-4 py-3 text-xs sm:text-sm text-amber-900 flex flex-wrap items-center justify-between gap-2">
              <span>
                <strong>Local Demo Storage Active:</strong> Data persists locally in SQLite. Connect Supabase in{' '}
                <code className="bg-amber-100 px-1.5 py-0.5 rounded">.env</code> for cloud PostgreSQL + Auth.
              </span>
              <Badge variant="demo">Demo Mode</Badge>
            </div>
          )}

          {/* Top Summary Metrics */}
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
            <div className="card-surface p-5">
              <div className="flex items-center justify-between">
                <span className="text-xs font-semibold uppercase tracking-wider text-slate-500">Verified Skills</span>
                <Award className="w-5 h-5 text-indigo-600" />
              </div>
              <div className="mt-2 text-2xl font-bold text-slate-900">{progress?.validated_skills_count || 0}</div>
              <div className="mt-1 text-xs text-slate-500">
                {progress?.claimed_skills_count || 0} claimed awaiting verification
              </div>
            </div>

            <div className="card-surface p-5">
              <div className="flex items-center justify-between">
                <span className="text-xs font-semibold uppercase tracking-wider text-slate-500">Target Role</span>
                <Compass className="w-5 h-5 text-navy-700" />
              </div>
              <div className="mt-2 text-lg font-bold text-slate-900 truncate">
                {progress?.selected_role?.title || 'Not Selected'}
              </div>
              <div className="mt-1 text-xs text-slate-500">
                {progress?.selected_role ? (
                  <Link to="/roadmap" className="text-indigo-600 hover:underline">View personalized roadmap →</Link>
                ) : (
                  <Link to="/career-roles" className="text-indigo-600 hover:underline">Select a target role →</Link>
                )}
              </div>
            </div>

            <div className="card-surface p-5">
              <div className="flex items-center justify-between">
                <span className="text-xs font-semibold uppercase tracking-wider text-slate-500">Roadmap Progress</span>
                <Map className="w-5 h-5 text-cyan-600" />
              </div>
              <div className="mt-2 text-2xl font-bold text-slate-900">
                {progress?.roadmap_summary?.progress_percent || 0}%
              </div>
              <div className="mt-2 w-full bg-slate-100 rounded-full h-1.5">
                <div
                  className="bg-cyan-600 h-1.5 rounded-full transition-all"
                  style={{ width: `${progress?.roadmap_summary?.progress_percent || 0}%` }}
                />
              </div>
            </div>

            <div className="card-surface p-5">
              <div className="flex items-center justify-between">
                <span className="text-xs font-semibold uppercase tracking-wider text-slate-500">Completed Projects</span>
                <FolderGit2 className="w-5 h-5 text-emerald-600" />
              </div>
              <div className="mt-2 text-2xl font-bold text-slate-900">{progress?.completed_projects_count || 0}</div>
              <div className="mt-1 text-xs text-slate-500">
                <Link to="/projects" className="text-indigo-600 hover:underline">Browse recommended projects →</Link>
              </div>
            </div>
          </div>

          {/* Two Strictly Independent Streak Cards */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            {/* Card 1: Skill Assessment Streak */}
            <div className="card-surface p-6 space-y-4">
              <div className="flex items-center justify-between gap-3">
                <div className="flex items-center gap-3">
                  <div className="w-10 h-10 rounded-xl bg-amber-50 text-amber-600 flex items-center justify-center">
                    <Flame className="w-5 h-5" />
                  </div>
                  <div>
                    <h3 className="font-bold text-slate-900">Skill Assessment Streak</h3>
                    <p className="text-xs text-slate-500">Consecutive days with a submitted skill assessment</p>
                  </div>
                </div>
                <span className="text-xs font-medium text-slate-500">
                  Active days: <strong>{progress?.assessment_streak?.total_active_days || 0}</strong>
                </span>
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div className="rounded-xl bg-slate-50 border border-slate-200 p-3.5">
                  <div className="text-[11px] font-semibold uppercase tracking-wider text-slate-500">
                    Current Assessment Streak
                  </div>
                  <div className="mt-1 text-2xl font-extrabold text-amber-600">
                    {progress?.assessment_streak?.current_streak || 0} day
                    {(progress?.assessment_streak?.current_streak || 0) === 1 ? '' : 's'}
                  </div>
                </div>
                <div className="rounded-xl bg-slate-50 border border-slate-200 p-3.5">
                  <div className="text-[11px] font-semibold uppercase tracking-wider text-slate-500">
                    Longest Assessment Streak
                  </div>
                  <div className="mt-1 text-2xl font-extrabold text-slate-900">
                    {progress?.assessment_streak?.longest_streak || 0} day
                    {(progress?.assessment_streak?.longest_streak || 0) === 1 ? '' : 's'}
                  </div>
                </div>
              </div>

              <div>
                <div className="text-xs font-semibold text-slate-600 mb-2">Weekly Assessment Activity Calendar</div>
                <div className="grid grid-cols-7 gap-1.5">
                  {(progress?.assessment_streak?.weekly_calendar || []).map((day) => (
                    <div
                      key={day.date}
                      title={`${day.date}${day.active ? ' — Assessment submitted' : ' — No assessment'}`}
                      className={`rounded-lg py-2 px-1 text-center border text-xs ${
                        day.active
                          ? 'bg-amber-100 border-amber-300 text-amber-900 font-bold'
                          : 'bg-slate-50 border-slate-200 text-slate-400'
                      }`}
                    >
                      <div>{day.day_label}</div>
                      <div className="mt-1 flex justify-center">
                        <span
                          className={`w-2 h-2 rounded-full ${
                            day.active ? 'bg-amber-600' : 'bg-slate-300'
                          }`}
                        />
                      </div>
                    </div>
                  ))}
                </div>
              </div>

              <div className="pt-2 border-t border-slate-100 flex flex-wrap items-center justify-between gap-2 text-xs">
                <div className="flex flex-wrap items-center gap-1.5">
                  <span className="font-semibold text-slate-600 mr-1">Milestones:</span>
                  {(progress?.assessment_streak?.milestones || []).map((m) => (
                    <span
                      key={m.days}
                      className={`rounded-full px-2 py-0.5 border text-[11px] font-semibold ${
                        m.earned
                          ? 'bg-emerald-50 border-emerald-200 text-emerald-700'
                          : 'bg-slate-50 border-slate-200 text-slate-400'
                      }`}
                    >
                      {m.days}d {m.earned ? '✓' : ''}
                    </span>
                  ))}
                </div>
                <Link to="/assessment/skill-test" className="font-semibold text-indigo-600 hover:underline">
                  Submit Assessment →
                </Link>
              </div>
            </div>

            {/* Card 2: Project Submission Streak */}
            <div className="card-surface p-6 space-y-4">
              <div className="flex items-center justify-between gap-3">
                <div className="flex items-center gap-3">
                  <div className="w-10 h-10 rounded-xl bg-emerald-50 text-emerald-700 flex items-center justify-center">
                    <FolderGit2 className="w-5 h-5" />
                  </div>
                  <div>
                    <h3 className="font-bold text-slate-900">Project Submission Streak</h3>
                    <p className="text-xs text-slate-500">Consecutive days with a submitted practical project</p>
                  </div>
                </div>
                <span className="text-xs font-medium text-slate-500">
                  Active days: <strong>{progress?.project_streak?.total_active_days || 0}</strong>
                </span>
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div className="rounded-xl bg-slate-50 border border-slate-200 p-3.5">
                  <div className="text-[11px] font-semibold uppercase tracking-wider text-slate-500">
                    Current Project Streak
                  </div>
                  <div className="mt-1 text-2xl font-extrabold text-emerald-700">
                    {progress?.project_streak?.current_streak || 0} day
                    {(progress?.project_streak?.current_streak || 0) === 1 ? '' : 's'}
                  </div>
                </div>
                <div className="rounded-xl bg-slate-50 border border-slate-200 p-3.5">
                  <div className="text-[11px] font-semibold uppercase tracking-wider text-slate-500">
                    Longest Project Streak
                  </div>
                  <div className="mt-1 text-2xl font-extrabold text-slate-900">
                    {progress?.project_streak?.longest_streak || 0} day
                    {(progress?.project_streak?.longest_streak || 0) === 1 ? '' : 's'}
                  </div>
                </div>
              </div>

              <div>
                <div className="text-xs font-semibold text-slate-600 mb-2">Weekly Project Activity Calendar</div>
                <div className="grid grid-cols-7 gap-1.5">
                  {(progress?.project_streak?.weekly_calendar || []).map((day) => (
                    <div
                      key={day.date}
                      title={`${day.date}${day.active ? ' — Project submitted' : ' — No project submission'}`}
                      className={`rounded-lg py-2 px-1 text-center border text-xs ${
                        day.active
                          ? 'bg-emerald-100 border-emerald-300 text-emerald-900 font-bold'
                          : 'bg-slate-50 border-slate-200 text-slate-400'
                      }`}
                    >
                      <div>{day.day_label}</div>
                      <div className="mt-1 flex justify-center">
                        <span
                          className={`w-2 h-2 rounded-full ${
                            day.active ? 'bg-emerald-600' : 'bg-slate-300'
                          }`}
                        />
                      </div>
                    </div>
                  ))}
                </div>
              </div>

              <div className="pt-2 border-t border-slate-100 flex flex-wrap items-center justify-between gap-2 text-xs">
                <div className="flex flex-wrap items-center gap-1.5">
                  <span className="font-semibold text-slate-600 mr-1">Milestones:</span>
                  {(progress?.project_streak?.milestones || []).map((m) => (
                    <span
                      key={m.days}
                      className={`rounded-full px-2 py-0.5 border text-[11px] font-semibold ${
                        m.earned
                          ? 'bg-indigo-50 border-indigo-200 text-indigo-700'
                          : 'bg-slate-50 border-slate-200 text-slate-400'
                      }`}
                    >
                      {m.days}d {m.earned ? '✓' : ''}
                    </span>
                  ))}
                </div>
                <Link to="/projects" className="font-semibold text-indigo-600 hover:underline">
                  Submit Project →
                </Link>
              </div>
            </div>
          </div>

          {/* Quick Actions */}
          <div>
            <h2 className="text-sm font-semibold uppercase tracking-wider text-slate-500 mb-3">Quick Actions</h2>
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-3">
              {QUICK_ACTIONS.map((act) => {
                const Icon = act.icon;
                return (
                  <Link
                    key={act.to}
                    to={act.to}
                    className="card-surface p-4 hover:border-indigo-300 hover:shadow-md transition-all group"
                  >
                    <div className={`w-9 h-9 rounded-lg flex items-center justify-center mb-3 ${act.color}`}>
                      <Icon className="w-4 h-4" />
                    </div>
                    <div className="font-semibold text-sm text-slate-900 group-hover:text-indigo-700 flex items-center justify-between">
                      <span>{act.title}</span>
                      <ArrowRight className="w-3.5 h-3.5 opacity-0 group-hover:opacity-100 transition-opacity" />
                    </div>
                    <p className="text-xs text-slate-500 mt-1">{act.desc}</p>
                  </Link>
                );
              })}
            </div>
          </div>

          {/* Charts Row */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <div className="card-surface p-6">
              <div className="flex items-center justify-between mb-4">
                <div>
                  <h3 className="font-semibold text-slate-900">Skill Distribution by Category</h3>
                  <p className="text-xs text-slate-500">Based on your saved SkillBridge profile</p>
                </div>
                <Link to="/skills" className="text-xs font-semibold text-indigo-600 hover:underline">
                  Manage Skills
                </Link>
              </div>
              {progress?.category_distribution?.length ? (
                <div className="h-64">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={progress.category_distribution}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                      <XAxis dataKey="category" tick={{ fontSize: 11, fill: '#475569' }} />
                      <YAxis allowDecimals={false} tick={{ fontSize: 11, fill: '#475569' }} />
                      <Tooltip />
                      <Bar dataKey="count" name="Skills" fill="#4f46e5" radius={[6, 6, 0, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              ) : (
                <EmptyState
                  icon={MessageSquareText}
                  title="No skills recorded yet"
                  description="Start an AI Skill Discovery chat to map your existing skills."
                  action={<Link to="/discovery" className="btn-primary text-xs">Discover My Skills</Link>}
                />
              )}
            </div>

            <div className="card-surface p-6">
              <div className="flex items-center justify-between mb-4">
                <div>
                  <h3 className="font-semibold text-slate-900">Assessment Score History</h3>
                  <p className="text-xs text-slate-500">Recorded baseline and reassessment results</p>
                </div>
                <Link to="/progress" className="text-xs font-semibold text-indigo-600 hover:underline">
                  Detailed Progress
                </Link>
              </div>
              {assessmentChartData.length ? (
                <div className="h-64">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={assessmentChartData}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                      <XAxis dataKey="name" tick={{ fontSize: 11, fill: '#475569' }} />
                      <YAxis domain={[0, 100]} tick={{ fontSize: 11, fill: '#475569' }} />
                      <Tooltip />
                      <Bar dataKey="score" name="Score %" fill="#06b6d4" radius={[6, 6, 0, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              ) : (
                <EmptyState
                  icon={TrendingUp}
                  title="No assessments completed yet"
                  description="Take your first skill assessment to validate your knowledge and establish a baseline."
                  action={<Link to="/assessment" className="btn-primary text-xs">Take Assessment</Link>}
                />
              )}
            </div>
          </div>

          {/* Bottom Row: Profile + Top Recommended Roles + Recent Activity */}
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
            {/* Student Profile Summary */}
            <div className="card-surface p-6">
              <h3 className="font-semibold text-slate-900 mb-3">Student Profile</h3>
              <dl className="space-y-2.5 text-sm">
                <div className="flex justify-between gap-2">
                  <dt className="text-slate-500">Name</dt>
                  <dd className="font-medium text-slate-900 text-right">{user?.full_name}</dd>
                </div>
                <div className="flex justify-between gap-2">
                  <dt className="text-slate-500">Education</dt>
                  <dd className="font-medium text-slate-900 text-right">{user?.education_level}</dd>
                </div>
                <div className="flex justify-between gap-2">
                  <dt className="text-slate-500">Branch</dt>
                  <dd className="font-medium text-slate-900 text-right">{user?.course_branch}</dd>
                </div>
                {user?.college && (
                  <div className="flex justify-between gap-2">
                    <dt className="text-slate-500">Institution</dt>
                    <dd className="font-medium text-slate-900 text-right">{user.college}</dd>
                  </div>
                )}
              </dl>
              <div className="mt-4 pt-4 border-t border-slate-100">
                <div className="text-xs font-semibold text-slate-500 mb-2">Validation Breakdown</div>
                <div className="flex flex-wrap gap-1.5">
                  {Object.entries(progress?.validation_breakdown || {}).map(([status, count]) => (
                    <Badge key={status} variant={status}>
                      {status}: {count}
                    </Badge>
                  ))}
                </div>
              </div>
            </div>

            {/* Top Recommended Career Roles */}
            <div className="card-surface p-6">
              <div className="flex items-center justify-between mb-3">
                <h3 className="font-semibold text-slate-900">Top Role Overlap</h3>
                <Link to="/career-roles" className="text-xs font-semibold text-indigo-600 hover:underline">
                  See all
                </Link>
              </div>
              <div className="space-y-3">
                {recommendations.map((rec) => (
                  <div key={rec.role_id} className="p-3 rounded-lg bg-slate-50 border border-slate-200">
                    <div className="flex items-center justify-between">
                      <span className="font-semibold text-sm text-slate-900">{rec.title}</span>
                      <span className="text-xs font-bold text-indigo-700 bg-indigo-50 px-2 py-0.5 rounded-full">
                        {rec.skill_overlap_score}% overlap
                      </span>
                    </div>
                    <p className="text-xs text-slate-500 mt-1 line-clamp-2">{rec.why_suitable}</p>
                  </div>
                ))}
              </div>
            </div>

            {/* Recent Activity */}
            <div className="card-surface p-6">
              <div className="flex items-center gap-2 mb-3">
                <Activity className="w-4 h-4 text-slate-500" />
                <h3 className="font-semibold text-slate-900">Recent Activity</h3>
              </div>
              {progress?.recent_activity?.length ? (
                <div className="space-y-3">
                  {progress.recent_activity.map((act, i) => (
                    <div key={i} className="flex items-start gap-2.5 text-sm">
                      <CheckCircle2 className="w-4 h-4 text-emerald-600 shrink-0 mt-0.5" />
                      <div className="min-w-0">
                        <div className="font-medium text-slate-900 truncate">{act.title}</div>
                        <div className="text-xs text-slate-500 truncate">{act.detail}</div>
                      </div>
                    </div>
                  ))}
                </div>
              ) : (
                <p className="text-sm text-slate-500">
                  No recorded assessments, modules, or projects yet. Start with AI Skill Discovery!
                </p>
              )}
            </div>
          </div>
        </div>
      )}
    </Layout>
  );
}
