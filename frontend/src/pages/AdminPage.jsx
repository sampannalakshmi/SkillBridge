import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  AlertCircle,
  ArrowRight,
  Award,
  BarChart3,
  BookOpen,
  Briefcase,
  Code2,
  Compass,
  FolderGit2,
  MessageSquare,
  Mic,
  Plus,
  RefreshCw,
  Search,
  ShieldCheck,
  Trash2,
  Users,
} from 'lucide-react';
import Layout from '../components/Layout';
import AdminQuestionManagement from '../components/AdminQuestionManagement';
import { api } from '../services/api';

const SECTION_META = {
  dashboard: {
    title: 'Admin Dashboard',
    subtitle: 'Platform-wide overview of students, skills, assessments, roles, resources, and listings',
  },
  students: {
    title: 'Student Management',
    subtitle: 'View and search registered student and admin accounts with their roles and academic profiles',
  },
  skills: {
    title: 'Skill Management',
    subtitle: 'Create, organize, and remove catalogue skills available across discovery and assessments',
  },
  'coding-questions': {
    title: 'Coding Question Management',
    subtitle: 'Manage real-world coding challenges, language tags, difficulty levels, and visible/hidden test cases',
  },
  'communication-questions': {
    title: 'Communication Question Management',
    subtitle: 'Manage written, situational, and technical explanation prompts and rubrics',
  },
  'voice-questions': {
    title: 'Voice Assessment Management',
    subtitle: 'Manage spoken communication prompts, instructions, rubrics, and sample responses',
  },
  analytics: {
    title: 'Assessment Analytics & Topic Quizzes',
    subtitle: 'Review category averages, question performance, and manage topic validation quizzes',
  },
  roles: {
    title: 'Job Role Management',
    subtitle: 'Manage career roles and assign required skills, proficiency levels, and weights',
  },
  resources: {
    title: 'Learning Resource Management',
    subtitle: 'Curate verified documentation, courses, videos, and practice links for student roadmaps',
  },
  projects: {
    title: 'Project Management',
    subtitle: 'Manage practical portfolio projects recommended to students',
  },
  opportunities: {
    title: 'Job & Internship Management',
    subtitle: 'Manage sample MVP job and internship listings displayed to students',
  },
};

const QUICK_ADMIN_CARDS = [
  { to: '/admin/students', title: 'Student Management', desc: 'Inspect registered accounts & roles', icon: Users },
  { to: '/admin/skills', title: 'Skill Management', desc: 'Manage technical & soft skill catalog', icon: Award },
  { to: '/admin/coding-questions', title: 'Coding Questions', desc: 'Add/edit challenges & test cases', icon: Code2 },
  { to: '/admin/communication-questions', title: 'Communication Tasks', desc: 'Written & situational prompts', icon: MessageSquare },
  { to: '/admin/voice-questions', title: 'Voice Assessments', desc: 'Spoken prompts & rubrics', icon: Mic },
  { to: '/admin/analytics', title: 'Assessment Analytics', desc: 'Scores, attempts & topic quizzes', icon: BarChart3 },
  { to: '/admin/roles', title: 'Job Roles', desc: 'Role catalog & skill requirements', icon: Compass },
  { to: '/admin/resources', title: 'Learning Resources', desc: 'Official docs & course links', icon: BookOpen },
  { to: '/admin/projects', title: 'Project Management', desc: 'Hands-on student projects', icon: FolderGit2 },
  { to: '/admin/opportunities', title: 'Jobs & Internships', desc: 'Manage opportunity listings', icon: Briefcase },
];

export default function AdminPage({ section = 'dashboard' }) {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [studentSearch, setStudentSearch] = useState('');

  const [skillForm, setSkillForm] = useState({ name: '', category: 'Programming', description: '' });
  const [roleForm, setRoleForm] = useState({ title: '', description: '', experience_level: 'Entry-Level / Intern', avg_learning_weeks: 12 });
  const [roleSkillForm, setRoleSkillForm] = useState({ role_id: '', skill_name: '', required_level: 'Intermediate', weight: 2, is_core: true });
  const [qForm, setQForm] = useState({
    skill_name: 'Python',
    difficulty: 'Beginner',
    question_type: 'short_written',
    prompt: '',
    options_text: '',
    correct_answer: '',
    rubric: '',
    explanation: '',
    max_points: 10,
  });
  const [resForm, setResForm] = useState({ skill_name: 'Python', title: '', resource_type: 'documentation', url: '', provider: '' });
  const [projForm, setProjForm] = useState({ title: '', description: '', difficulty: 'Beginner', skills_text: '' });
  const [oppForm, setOppForm] = useState({
    title: '',
    company: '',
    opportunity_type: 'Internship',
    role_category: 'Python Developer',
    description: '',
    skills_text: '',
    location: 'Remote',
    eligibility: '',
    application_url: '',
  });
  const [syncInfo, setSyncInfo] = useState({ provider_statuses: [], sync_logs: [] });
  const [syncingJobs, setSyncingJobs] = useState(false);

  const load = async () => {
    setLoading(true);
    setError('');
    try {
      const ov = await api.adminOverview();
      setData(ov);
      if (ov.job_roles?.length && !roleSkillForm.role_id) {
        setRoleSkillForm((p) => ({ ...p, role_id: ov.job_roles[0].id }));
      }
      if (section === 'opportunities') {
        const sData = await api.adminGetJobSyncLogs();
        setSyncInfo(sData);
      }
    } catch (err) {
      setError(err.message || 'Unable to load admin console.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, [section]);

  const runAction = async (fn) => {
    setError('');
    try {
      await fn();
      await load();
    } catch (err) {
      setError(err.message || 'Admin action failed.');
    }
  };

  const meta = SECTION_META[section] || SECTION_META.dashboard;
  const filteredStudents = (data?.students || []).filter((st) => {
    if (!studentSearch.trim()) return true;
    const q = studentSearch.toLowerCase();
    return (
      st.full_name?.toLowerCase().includes(q) ||
      st.email?.toLowerCase().includes(q) ||
      st.course_branch?.toLowerCase().includes(q) ||
      st.role?.toLowerCase().includes(q)
    );
  });

  return (
    <Layout title={meta.title} subtitle={meta.subtitle}>
      <div className="mb-6 rounded-xl bg-navy-50 border border-navy-100 px-4 py-3 text-xs text-navy-800 flex items-center gap-2">
        <ShieldCheck className="w-4 h-4 text-navy-700 shrink-0" />
        <span>
          <strong>Admin Access Control Active:</strong> All admin actions are verified by backend{' '}
          <code className="bg-white/70 px-1 rounded">require_admin</code> authorization and database RLS policies.
        </span>
      </div>

      {error && (
        <div className="mb-4 rounded-lg bg-red-50 border border-red-200 p-3 text-sm text-red-700 flex items-center gap-2">
          <AlertCircle className="w-4 h-4 shrink-0" />
          {error}
        </div>
      )}

      {loading || !data ? (
        <div className="card-surface p-8 text-sm text-slate-500">Loading admin workspace...</div>
      ) : (
        <div className="space-y-6">
          {/* 1. Admin Dashboard */}
          {section === 'dashboard' && (
            <>
              <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-4 gap-4">
                {Object.entries(data.counts).map(([k, v]) => (
                  <div key={k} className="card-surface p-4">
                    <div className="text-xs font-semibold uppercase text-slate-500">{k.replace(/_/g, ' ')}</div>
                    <div className="text-2xl font-bold text-slate-900 mt-1">{v}</div>
                  </div>
                ))}
              </div>

              <div>
                <h2 className="text-sm font-semibold uppercase tracking-wider text-slate-500 mb-3">
                  Admin Management Modules
                </h2>
                <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-5 gap-3">
                  {QUICK_ADMIN_CARDS.map((card) => {
                    const Icon = card.icon;
                    return (
                      <Link
                        key={card.to}
                        to={card.to}
                        className="card-surface p-4 hover:border-indigo-300 hover:shadow-md transition-all group"
                      >
                        <div className="w-9 h-9 rounded-lg bg-navy-50 text-navy-700 flex items-center justify-center mb-3">
                          <Icon className="w-4 h-4" />
                        </div>
                        <div className="font-semibold text-sm text-slate-900 group-hover:text-indigo-700 flex items-center justify-between gap-1">
                          <span>{card.title}</span>
                          <ArrowRight className="w-3.5 h-3.5 opacity-0 group-hover:opacity-100 shrink-0" />
                        </div>
                        <p className="text-xs text-slate-500 mt-1">{card.desc}</p>
                      </Link>
                    );
                  })}
                </div>
              </div>
            </>
          )}

          {/* 2. Student Management */}
          {section === 'students' && (
            <div className="space-y-4">
              <div className="card-surface p-4 flex flex-wrap items-center justify-between gap-3">
                <div className="relative flex-1 min-w-[220px]">
                  <Search className="w-4 h-4 text-slate-400 absolute left-3 top-3" />
                  <input
                    type="text"
                    className="input-field pl-9"
                    placeholder="Search students by name, email, branch, or role..."
                    value={studentSearch}
                    onChange={(e) => setStudentSearch(e.target.value)}
                  />
                </div>
                <span className="text-xs font-semibold text-slate-500">
                  Showing {filteredStudents.length} of {data.students.length} accounts
                </span>
              </div>

              <div className="card-surface overflow-hidden">
                <div className="overflow-x-auto">
                  <table className="w-full text-left text-xs sm:text-sm">
                    <thead className="bg-slate-50 text-xs uppercase text-slate-500 border-b border-slate-200">
                      <tr>
                        <th className="px-5 py-3">Name</th>
                        <th className="px-5 py-3">Email</th>
                        <th className="px-5 py-3">Role</th>
                        <th className="px-5 py-3">Education / Branch</th>
                        <th className="px-5 py-3">Institution</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-100">
                      {filteredStudents.map((st) => (
                        <tr key={st.id}>
                          <td className="px-5 py-3 font-medium text-slate-900">{st.full_name}</td>
                          <td className="px-5 py-3 text-slate-600">{st.email}</td>
                          <td className="px-5 py-3">
                            <span
                              className={`inline-flex rounded-full px-2.5 py-0.5 text-xs font-semibold capitalize ${
                                st.role === 'admin'
                                  ? 'bg-navy-700 text-white'
                                  : 'bg-indigo-50 text-indigo-700'
                              }`}
                            >
                              {st.role}
                            </span>
                          </td>
                          <td className="px-5 py-3 text-slate-500">
                            {st.education_level} · {st.course_branch}
                          </td>
                          <td className="px-5 py-3 text-slate-500">{st.college || '—'}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            </div>
          )}

          {/* 3. Skill Management */}
          {section === 'skills' && (
            <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
              <form
                onSubmit={(e) => {
                  e.preventDefault();
                  runAction(async () => {
                    await api.adminCreateSkill(skillForm);
                    setSkillForm({ name: '', category: 'Programming', description: '' });
                  });
                }}
                className="card-surface p-5 space-y-3 h-fit"
              >
                <h3 className="font-bold text-sm text-slate-900">Add Catalogue Skill</h3>
                <input required className="input-field" placeholder="Skill Name" value={skillForm.name} onChange={(e) => setSkillForm((p) => ({ ...p, name: e.target.value }))} />
                <select className="input-field" value={skillForm.category} onChange={(e) => setSkillForm((p) => ({ ...p, category: e.target.value }))}>
                  {['Programming', 'Frontend', 'Backend', 'Databases', 'Tools', 'Computer Science', 'Soft Skills'].map((c) => (
                    <option key={c} value={c}>{c}</option>
                  ))}
                </select>
                <textarea rows={2} className="input-field" placeholder="Description" value={skillForm.description} onChange={(e) => setSkillForm((p) => ({ ...p, description: e.target.value }))} />
                <button type="submit" className="btn-primary w-full text-xs"><Plus className="w-4 h-4" />Add Skill</button>
              </form>

              <div className="lg:col-span-2 card-surface divide-y divide-slate-100">
                {data.skills.map((s) => (
                  <div key={s.id} className="p-4 flex items-center justify-between gap-3">
                    <div>
                      <div className="font-semibold text-sm text-slate-900">
                        {s.name} <span className="text-xs text-indigo-600">({s.category})</span>
                      </div>
                      <div className="text-xs text-slate-500">{s.description}</div>
                    </div>
                    <button type="button" onClick={() => runAction(() => api.adminDeleteSkill(s.id))} className="p-2 text-red-600 hover:bg-red-50 rounded-lg">
                      <Trash2 className="w-4 h-4" />
                    </button>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* 4, 5, 6. Dedicated Coding / Communication / Voice Management */}
          {section === 'coding-questions' && <AdminQuestionManagement forcedSection="coding" onChanged={load} />}
          {section === 'communication-questions' && <AdminQuestionManagement forcedSection="communication" onChanged={load} />}
          {section === 'voice-questions' && <AdminQuestionManagement forcedSection="voice" onChanged={load} />}

          {/* 7. Assessment Analytics + Topic Validation Quizzes */}
          {section === 'analytics' && (
            <div className="space-y-8">
              <AdminQuestionManagement forcedSection="stats" onChanged={load} />

              <div className="pt-4 border-t border-slate-200">
                <h2 className="text-base font-bold text-slate-900 mb-4">
                  Topic Validation Quiz Question Bank ({data.questions.length})
                </h2>
                <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
                  <form
                    onSubmit={(e) => {
                      e.preventDefault();
                      runAction(async () => {
                        await api.adminCreateQuestion({
                          skill_name: qForm.skill_name,
                          difficulty: qForm.difficulty,
                          question_type: qForm.question_type,
                          prompt: qForm.prompt,
                          options: qForm.options_text ? qForm.options_text.split(',').map((s) => s.trim()).filter(Boolean) : [],
                          correct_answer: qForm.correct_answer,
                          rubric: qForm.rubric,
                          explanation: qForm.explanation,
                          max_points: Number(qForm.max_points),
                        });
                        setQForm((p) => ({ ...p, prompt: '', correct_answer: '', rubric: '', explanation: '', options_text: '' }));
                      });
                    }}
                    className="card-surface p-5 space-y-3 h-fit"
                  >
                    <h3 className="font-bold text-sm text-slate-900">Add Topic Quiz Question / Rubric</h3>
                    <input required className="input-field" placeholder="Skill Name" value={qForm.skill_name} onChange={(e) => setQForm((p) => ({ ...p, skill_name: e.target.value }))} />
                    <div className="grid grid-cols-2 gap-2">
                      <select className="input-field" value={qForm.difficulty} onChange={(e) => setQForm((p) => ({ ...p, difficulty: e.target.value }))}>
                        <option value="Beginner">Beginner</option>
                        <option value="Intermediate">Intermediate</option>
                        <option value="Advanced">Advanced</option>
                      </select>
                      <select className="input-field" value={qForm.question_type} onChange={(e) => setQForm((p) => ({ ...p, question_type: e.target.value }))}>
                        <option value="mcq">MCQ</option>
                        <option value="true_false">True / False</option>
                        <option value="short_written">Short Written</option>
                        <option value="coding_concept">Coding Concept</option>
                      </select>
                    </div>
                    <textarea required rows={2} className="input-field" placeholder="Question prompt" value={qForm.prompt} onChange={(e) => setQForm((p) => ({ ...p, prompt: e.target.value }))} />
                    <input className="input-field" placeholder="Options (comma separated, if MCQ)" value={qForm.options_text} onChange={(e) => setQForm((p) => ({ ...p, options_text: e.target.value }))} />
                    <input className="input-field" placeholder="Expected answer" value={qForm.correct_answer} onChange={(e) => setQForm((p) => ({ ...p, correct_answer: e.target.value }))} />
                    <textarea rows={2} className="input-field" placeholder="Evaluation rubric (for written answers)" value={qForm.rubric} onChange={(e) => setQForm((p) => ({ ...p, rubric: e.target.value }))} />
                    <button type="submit" className="btn-primary w-full text-xs"><Plus className="w-4 h-4" />Save Question</button>
                  </form>

                  <div className="lg:col-span-2 card-surface divide-y divide-slate-100 max-h-[560px] overflow-y-auto">
                    {data.questions.map((q) => (
                      <div key={q.id} className="p-4 flex items-start justify-between gap-3">
                        <div className="space-y-1">
                          <div className="text-xs font-bold text-indigo-700">{q.skill_name} · {q.difficulty} · {q.question_type}</div>
                          <div className="text-sm font-medium text-slate-900">{q.prompt}</div>
                          {q.rubric && <div className="text-xs text-slate-500">Rubric: {q.rubric}</div>}
                        </div>
                        <button type="button" onClick={() => runAction(() => api.adminDeleteQuestion(q.id))} className="p-1.5 text-red-600 hover:bg-red-50 rounded-lg">
                          <Trash2 className="w-4 h-4" />
                        </button>
                      </div>
                    ))}
                  </div>
                </div>
              </div>
            </div>
          )}

          {/* 8. Job Role Management */}
          {section === 'roles' && (
            <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
              <div className="space-y-4">
                <form
                  onSubmit={(e) => {
                    e.preventDefault();
                    runAction(async () => {
                      await api.adminCreateRole({ ...roleForm, avg_learning_weeks: Number(roleForm.avg_learning_weeks) });
                      setRoleForm({ title: '', description: '', experience_level: 'Entry-Level / Intern', avg_learning_weeks: 12 });
                    });
                  }}
                  className="card-surface p-5 space-y-3"
                >
                  <h3 className="font-bold text-sm text-slate-900">Add Job Role</h3>
                  <input required className="input-field" placeholder="Role Title" value={roleForm.title} onChange={(e) => setRoleForm((p) => ({ ...p, title: e.target.value }))} />
                  <textarea required rows={2} className="input-field" placeholder="Role Description" value={roleForm.description} onChange={(e) => setRoleForm((p) => ({ ...p, description: e.target.value }))} />
                  <button type="submit" className="btn-primary w-full text-xs"><Plus className="w-4 h-4" />Create Role</button>
                </form>

                <form
                  onSubmit={(e) => {
                    e.preventDefault();
                    runAction(async () => {
                      await api.adminUpsertRoleSkill({ ...roleSkillForm, weight: Number(roleSkillForm.weight) });
                      setRoleSkillForm((p) => ({ ...p, skill_name: '' }));
                    });
                  }}
                  className="card-surface p-5 space-y-3"
                >
                  <h3 className="font-bold text-sm text-slate-900">Assign Required Skill to Role</h3>
                  <select className="input-field" value={roleSkillForm.role_id} onChange={(e) => setRoleSkillForm((p) => ({ ...p, role_id: e.target.value }))}>
                    {data.job_roles.map((r) => (
                      <option key={r.id} value={r.id}>{r.title}</option>
                    ))}
                  </select>
                  <input required className="input-field" placeholder="Skill Name (e.g., Python)" value={roleSkillForm.skill_name} onChange={(e) => setRoleSkillForm((p) => ({ ...p, skill_name: e.target.value }))} />
                  <select className="input-field" value={roleSkillForm.required_level} onChange={(e) => setRoleSkillForm((p) => ({ ...p, required_level: e.target.value }))}>
                    <option value="Beginner">Beginner</option>
                    <option value="Intermediate">Intermediate</option>
                    <option value="Advanced">Advanced</option>
                  </select>
                  <button type="submit" className="btn-secondary w-full text-xs"><Plus className="w-4 h-4" />Assign Requirement</button>
                </form>
              </div>

              <div className="lg:col-span-2 space-y-4">
                {data.job_roles.map((r) => {
                  const reqs = data.role_skills.filter((rs) => rs.role_id === r.id);
                  return (
                    <div key={r.id} className="card-surface p-5">
                      <div className="flex items-start justify-between gap-2">
                        <div>
                          <div className="font-bold text-slate-900">{r.title}</div>
                          <div className="text-xs text-slate-500">{r.description}</div>
                        </div>
                        <button type="button" onClick={() => runAction(() => api.adminDeleteRole(r.id))} className="p-1.5 text-red-600 hover:bg-red-50 rounded-lg">
                          <Trash2 className="w-4 h-4" />
                        </button>
                      </div>
                      <div className="mt-3 flex flex-wrap gap-1.5">
                        {reqs.map((rs) => (
                          <span key={rs.id} className="inline-flex items-center gap-1 rounded-full bg-slate-100 px-2.5 py-0.5 text-xs text-slate-700">
                            {rs.skill_name} ({rs.required_level})
                            <button type="button" onClick={() => runAction(() => api.adminDeleteRoleSkill(rs.id))} className="text-red-500 hover:text-red-700 ml-1">×</button>
                          </span>
                        ))}
                      </div>
                    </div>
                  );
                })}
              </div>
            </div>
          )}

          {/* 9. Learning Resource Management */}
          {section === 'resources' && (
            <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
              <form
                onSubmit={(e) => {
                  e.preventDefault();
                  runAction(async () => {
                    await api.adminCreateResource(resForm);
                    setResForm({ skill_name: 'Python', title: '', resource_type: 'documentation', url: '', provider: '' });
                  });
                }}
                className="card-surface p-5 space-y-3 h-fit"
              >
                <h3 className="font-bold text-sm text-slate-900">Add Learning Resource</h3>
                <input required className="input-field" placeholder="Skill Name" value={resForm.skill_name} onChange={(e) => setResForm((p) => ({ ...p, skill_name: e.target.value }))} />
                <input required className="input-field" placeholder="Resource Title" value={resForm.title} onChange={(e) => setResForm((p) => ({ ...p, title: e.target.value }))} />
                <select className="input-field" value={resForm.resource_type} onChange={(e) => setResForm((p) => ({ ...p, resource_type: e.target.value }))}>
                  <option value="documentation">Documentation</option>
                  <option value="course">Course</option>
                  <option value="video">Video</option>
                  <option value="practice">Practice</option>
                </select>
                <input required type="url" className="input-field" placeholder="https://..." value={resForm.url} onChange={(e) => setResForm((p) => ({ ...p, url: e.target.value }))} />
                <input className="input-field" placeholder="Provider (e.g., MDN, FastAPI)" value={resForm.provider} onChange={(e) => setResForm((p) => ({ ...p, provider: e.target.value }))} />
                <button type="submit" className="btn-primary w-full text-xs"><Plus className="w-4 h-4" />Add Resource</button>
              </form>

              <div className="lg:col-span-2 card-surface divide-y divide-slate-100">
                {data.resources.map((r) => (
                  <div key={r.id} className="p-4 flex items-center justify-between gap-3">
                    <div className="min-w-0">
                      <div className="text-sm font-semibold text-slate-900">{r.title}</div>
                      <div className="text-xs text-slate-500 truncate">{r.skill_name} · {r.resource_type} · {r.url}</div>
                    </div>
                    <button type="button" onClick={() => runAction(() => api.adminDeleteResource(r.id))} className="p-1.5 text-red-600 hover:bg-red-50 rounded-lg">
                      <Trash2 className="w-4 h-4" />
                    </button>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* 10. Project Management */}
          {section === 'projects' && (
            <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
              <form
                onSubmit={(e) => {
                  e.preventDefault();
                  runAction(async () => {
                    await api.adminCreateProject({
                      title: projForm.title,
                      description: projForm.description,
                      difficulty: projForm.difficulty,
                      skills_covered: projForm.skills_text.split(',').map((s) => s.trim()).filter(Boolean),
                      target_roles: [],
                      learning_outcomes: [],
                      suggested_features: [],
                    });
                    setProjForm({ title: '', description: '', difficulty: 'Beginner', skills_text: '' });
                  });
                }}
                className="card-surface p-5 space-y-3 h-fit"
              >
                <h3 className="font-bold text-sm text-slate-900">Add Project</h3>
                <input required className="input-field" placeholder="Project Title" value={projForm.title} onChange={(e) => setProjForm((p) => ({ ...p, title: e.target.value }))} />
                <select className="input-field" value={projForm.difficulty} onChange={(e) => setProjForm((p) => ({ ...p, difficulty: e.target.value }))}>
                  <option value="Beginner">Beginner</option>
                  <option value="Intermediate">Intermediate</option>
                  <option value="Advanced">Advanced</option>
                </select>
                <input className="input-field" placeholder="Skills (comma separated)" value={projForm.skills_text} onChange={(e) => setProjForm((p) => ({ ...p, skills_text: e.target.value }))} />
                <textarea required rows={2} className="input-field" placeholder="Description" value={projForm.description} onChange={(e) => setProjForm((p) => ({ ...p, description: e.target.value }))} />
                <button type="submit" className="btn-primary w-full text-xs"><Plus className="w-4 h-4" />Add Project</button>
              </form>

              <div className="lg:col-span-2 card-surface divide-y divide-slate-100">
                {data.projects.map((p) => (
                  <div key={p.id} className="p-4 flex items-center justify-between gap-3">
                    <div>
                      <div className="font-semibold text-sm text-slate-900">{p.title} <span className="text-xs text-slate-500">({p.difficulty})</span></div>
                      <div className="text-xs text-slate-500">{p.description}</div>
                    </div>
                    <button type="button" onClick={() => runAction(() => api.adminDeleteProject(p.id))} className="p-1.5 text-red-600 hover:bg-red-50 rounded-lg">
                      <Trash2 className="w-4 h-4" />
                    </button>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* 11. Job & Internship Management */}
          {section === 'opportunities' && (
            <div className="space-y-6">
              {/* Live Job Providers & Sync Panel */}
              <div className="card-surface p-5 space-y-4">
                <div className="flex flex-wrap items-center justify-between gap-3">
                  <div>
                    <h3 className="font-bold text-sm text-slate-900">Live Job Providers & Daily Synchronization</h3>
                    <p className="text-xs text-slate-500">
                      Synchronizes authorized public providers (Remotive & Arbeitnow) daily; LinkedIn activates only when official Talent Partner credentials are configured.
                    </p>
                  </div>
                  <button
                    type="button"
                    disabled={syncingJobs}
                    onClick={async () => {
                      setSyncingJobs(true);
                      setError('');
                      try {
                        await api.adminTriggerJobSync();
                        await load();
                      } catch (err) {
                        setError(err.message || 'Job sync failed.');
                      } finally {
                        setSyncingJobs(false);
                      }
                    }}
                    className="btn-primary text-xs py-2"
                  >
                    <RefreshCw className={`w-3.5 h-3.5 ${syncingJobs ? 'animate-spin' : ''}`} />
                    {syncingJobs ? 'Syncing Providers...' : 'Sync Live Vacancies Now'}
                  </button>
                </div>

                <div className="flex flex-wrap gap-2">
                  {(syncInfo.provider_statuses || []).map((ps) => (
                    <div
                      key={ps.provider}
                      className={`rounded-lg border px-3 py-2 text-xs ${
                        ps.configured ? 'bg-emerald-50 border-emerald-200 text-emerald-900' : 'bg-slate-50 border-slate-200 text-slate-600'
                      }`}
                    >
                      <div className="font-semibold">{ps.provider}</div>
                      <div className="text-[11px]">{ps.configured ? 'Active & Ready' : ps.note}</div>
                    </div>
                  ))}
                </div>

                {syncInfo.sync_logs?.length > 0 && (
                  <div className="overflow-x-auto border-t border-slate-100 pt-3">
                    <div className="text-xs font-semibold text-slate-700 mb-2">Recent Synchronization Logs</div>
                    <table className="w-full text-left text-xs">
                      <thead className="text-slate-500 border-b border-slate-200">
                        <tr>
                          <th className="py-2 pr-3">Trigger</th>
                          <th className="py-2 pr-3">Status</th>
                          <th className="py-2 pr-3">Providers</th>
                          <th className="py-2 pr-3">Fetched / New / Updated</th>
                          <th className="py-2">Completed</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-slate-100">
                        {syncInfo.sync_logs.slice(0, 5).map((log) => (
                          <tr key={log.id}>
                            <td className="py-2 pr-3 capitalize">{log.trigger_type}</td>
                            <td className="py-2 pr-3 font-semibold">{log.status}</td>
                            <td className="py-2 pr-3">{(log.providers_attempted || []).join(', ') || 'None'}</td>
                            <td className="py-2 pr-3">
                              {log.jobs_fetched} / +{log.jobs_inserted} / ~{log.jobs_updated}
                            </td>
                            <td className="py-2 text-slate-500">{new Date(log.completed_at).toLocaleString()}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                )}
              </div>

              <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
              <form
                onSubmit={(e) => {
                  e.preventDefault();
                  runAction(async () => {
                    await api.adminCreateOpportunity({
                      title: oppForm.title,
                      company: oppForm.company,
                      opportunity_type: oppForm.opportunity_type,
                      role_category: oppForm.role_category,
                      description: oppForm.description,
                      required_skills: oppForm.skills_text.split(',').map((s) => s.trim()).filter(Boolean),
                      location: oppForm.location,
                      eligibility: oppForm.eligibility,
                      application_url: oppForm.application_url,
                      source_label: oppForm.application_url ? 'Verified Admin Listing' : 'Sample MVP Listing — Admin Added',
                      is_sample: !oppForm.application_url,
                    });
                    setOppForm({
                      title: '',
                      company: '',
                      opportunity_type: 'Internship',
                      role_category: 'Python Developer',
                      description: '',
                      skills_text: '',
                      location: 'Remote',
                      eligibility: '',
                      application_url: '',
                    });
                  });
                }}
                className="card-surface p-5 space-y-3 h-fit"
              >
                <h3 className="font-bold text-sm text-slate-900">Add Opportunity Listing</h3>
                <input required className="input-field" placeholder="Opportunity Title" value={oppForm.title} onChange={(e) => setOppForm((p) => ({ ...p, title: e.target.value }))} />
                <input required className="input-field" placeholder="Company / Organization" value={oppForm.company} onChange={(e) => setOppForm((p) => ({ ...p, company: e.target.value }))} />
                <div className="grid grid-cols-2 gap-2">
                  <select className="input-field" value={oppForm.opportunity_type} onChange={(e) => setOppForm((p) => ({ ...p, opportunity_type: e.target.value }))}>
                    <option value="Internship">Internship</option>
                    <option value="Full-Time">Full-Time</option>
                    <option value="Part-Time">Part-Time</option>
                    <option value="Apprenticeship">Apprenticeship</option>
                  </select>
                  <input required className="input-field" placeholder="Location" value={oppForm.location} onChange={(e) => setOppForm((p) => ({ ...p, location: e.target.value }))} />
                </div>
                <input required className="input-field" placeholder="Role Category" value={oppForm.role_category} onChange={(e) => setOppForm((p) => ({ ...p, role_category: e.target.value }))} />
                <input className="input-field" placeholder="Required skills (comma separated)" value={oppForm.skills_text} onChange={(e) => setOppForm((p) => ({ ...p, skills_text: e.target.value }))} />
                <input required className="input-field" placeholder="Eligibility" value={oppForm.eligibility} onChange={(e) => setOppForm((p) => ({ ...p, eligibility: e.target.value }))} />
                <input type="url" className="input-field" placeholder="Original Application URL (https://...)" value={oppForm.application_url} onChange={(e) => setOppForm((p) => ({ ...p, application_url: e.target.value }))} />
                <textarea required rows={2} className="input-field" placeholder="Description" value={oppForm.description} onChange={(e) => setOppForm((p) => ({ ...p, description: e.target.value }))} />
                <button type="submit" className="btn-primary w-full text-xs"><Plus className="w-4 h-4" />Add Listing</button>
              </form>

              <div className="lg:col-span-2 card-surface divide-y divide-slate-100 max-h-[650px] overflow-y-auto">
                {data.opportunities.map((o) => (
                  <div key={o.id} className="p-4 flex items-center justify-between gap-3">
                    <div>
                      <div className="font-semibold text-sm text-slate-900">
                        {o.title} · <span className="text-indigo-700">{o.company}</span>
                      </div>
                      <div className="text-xs text-slate-500">
                        {o.employment_type || o.opportunity_type} · {o.work_mode || 'Not specified'} · {o.location} · {o.provider_name || o.source_label} · {o.job_status || 'Active'}
                      </div>
                    </div>
                    <button type="button" onClick={() => runAction(() => api.adminDeleteOpportunity(o.id))} className="p-1.5 text-red-600 hover:bg-red-50 rounded-lg">
                      <Trash2 className="w-4 h-4" />
                    </button>
                  </div>
                ))}
              </div>
              </div>
            </div>
          )}
        </div>
      )}
    </Layout>
  );
}
