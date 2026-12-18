import React, { useEffect, useState } from 'react';
import { AlertCircle, CheckCircle2, ExternalLink, FolderGit2, X } from 'lucide-react';
import Layout from '../components/Layout';
import Badge from '../components/Badge';
import { api } from '../services/api';

export default function ProjectsPage() {
  const [projects, setProjects] = useState([]);
  const [selectedRoleTitle, setSelectedRoleTitle] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const [activeProject, setActiveProject] = useState(null);
  const [evidenceNotes, setEvidenceNotes] = useState('');
  const [repoUrl, setRepoUrl] = useState('');
  const [saving, setSaving] = useState(false);

  const load = async () => {
    setLoading(true);
    setError('');
    try {
      const data = await api.getProjects();
      setProjects(data.projects || []);
      setSelectedRoleTitle(data.selected_role_title || null);
    } catch (err) {
      setError(err.message || 'Unable to load recommended projects.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const openCompleteModal = (proj) => {
    setActiveProject(proj);
    setEvidenceNotes(proj.evidence_notes || '');
    setRepoUrl(proj.repo_or_demo_url || '');
  };

  const handleSaveCompletion = async (e) => {
    e.preventDefault();
    if (!activeProject) return;
    setSaving(true);
    setError('');
    try {
      await api.completeProject({
        project_id: activeProject.id,
        status: 'completed',
        evidence_notes: evidenceNotes,
        repo_or_demo_url: repoUrl,
      });
      setActiveProject(null);
      await load();
    } catch (err) {
      setError(err.message || 'Failed to record project completion.');
    } finally {
      setSaving(false);
    }
  };

  return (
    <Layout
      title="Practical Project Recommendations"
      subtitle={
        selectedRoleTitle
          ? `Tailored to your target role (${selectedRoleTitle}), current skills, and roadmap gaps`
          : 'Build practical portfolio projects to turn theoretical concepts into Project-supported skills'
      }
    >
      {error && (
        <div className="mb-4 rounded-lg bg-red-50 border border-red-200 p-3 text-sm text-red-700 flex items-center gap-2">
          <AlertCircle className="w-4 h-4 shrink-0" />
          {error}
        </div>
      )}

      {loading ? (
        <div className="card-surface p-8 text-sm text-slate-500">Loading recommended projects...</div>
      ) : (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          {projects.map((proj) => {
            const isCompleted = proj.completion_status === 'completed';
            return (
              <div
                key={proj.id}
                className={`card-surface p-6 flex flex-col justify-between ${
                  isCompleted ? 'border-emerald-300 bg-emerald-50/20' : ''
                }`}
              >
                <div className="space-y-4">
                  <div className="flex items-start justify-between gap-3">
                    <div>
                      <div className="flex flex-wrap items-center gap-2">
                        <h2 className="text-lg font-bold text-slate-900">{proj.title}</h2>
                        <Badge variant={proj.difficulty}>{proj.difficulty}</Badge>
                        {proj.matches_selected_role && (
                          <span className="rounded-full bg-indigo-50 border border-indigo-200 px-2.5 py-0.5 text-[11px] font-semibold text-indigo-700">
                            Matches Target Role
                          </span>
                        )}
                      </div>
                    </div>
                    {isCompleted && (
                      <span className="inline-flex items-center gap-1 rounded-full bg-emerald-100 px-2.5 py-1 text-xs font-semibold text-emerald-800 shrink-0">
                        <CheckCircle2 className="w-3.5 h-3.5" />
                        Completed
                      </span>
                    )}
                  </div>

                  <p className="text-sm text-slate-600">{proj.description}</p>

                  <div>
                    <div className="text-xs font-semibold text-slate-700 mb-1.5">Skills Covered</div>
                    <div className="flex flex-wrap gap-1.5">
                      {(proj.skills_covered || []).map((sk) => (
                        <span key={sk} className="rounded-full bg-slate-100 border border-slate-200 px-2.5 py-0.5 text-xs text-slate-700">
                          {sk}
                        </span>
                      ))}
                    </div>
                  </div>

                  {proj.gaps_addressed?.length > 0 && (
                    <div className="text-xs text-cyan-800 bg-cyan-50 border border-cyan-200 rounded-lg px-3 py-2">
                      <strong>Closes Roadmap Gap:</strong> {proj.gaps_addressed.join(', ')}
                    </div>
                  )}

                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 text-xs">
                    <div>
                      <div className="font-semibold text-slate-800 mb-1">Learning Outcomes</div>
                      <ul className="list-disc list-inside space-y-1 text-slate-600">
                        {(proj.learning_outcomes || []).map((o, i) => (
                          <li key={i}>{o}</li>
                        ))}
                      </ul>
                    </div>
                    <div>
                      <div className="font-semibold text-slate-800 mb-1">Suggested Features</div>
                      <ul className="list-disc list-inside space-y-1 text-slate-600">
                        {(proj.suggested_features || []).map((f, i) => (
                          <li key={i}>{f}</li>
                        ))}
                      </ul>
                    </div>
                  </div>

                  {isCompleted && proj.evidence_notes && (
                    <div className="rounded-lg bg-white border border-emerald-200 p-3 text-xs text-slate-700">
                      <div className="font-semibold text-emerald-900">Your Completion Evidence</div>
                      <p className="mt-0.5">{proj.evidence_notes}</p>
                      {proj.repo_or_demo_url && (
                        <a
                          href={proj.repo_or_demo_url}
                          target="_blank"
                          rel="noreferrer"
                          className="inline-flex items-center gap-1 text-indigo-600 hover:underline mt-1"
                        >
                          View Repository / Demo <ExternalLink className="w-3 h-3" />
                        </a>
                      )}
                    </div>
                  )}
                </div>

                <div className="mt-6 pt-4 border-t border-slate-100 flex items-center justify-between">
                  <span className="text-xs text-slate-400">
                    Roles: {(proj.target_roles || []).slice(0, 2).join(', ')}
                  </span>
                  <button
                    type="button"
                    onClick={() => openCompleteModal(proj)}
                    className={isCompleted ? 'btn-secondary text-xs py-2' : 'btn-primary text-xs py-2'}
                  >
                    <FolderGit2 className="w-4 h-4" />
                    {isCompleted ? 'Update Evidence' : 'Record Completion'}
                  </button>
                </div>
              </div>
            );
          })}
        </div>
      )}

      {/* Completion Evidence Modal */}
      {activeProject && (
        <div className="fixed inset-0 z-50 bg-slate-900/50 flex items-center justify-center p-4">
          <div className="card-surface w-full max-w-md p-6">
            <div className="flex items-center justify-between mb-4">
              <h3 className="text-lg font-bold text-slate-900">Complete: {activeProject.title}</h3>
              <button type="button" onClick={() => setActiveProject(null)} className="p-1 text-slate-500">
                <X className="w-5 h-5" />
              </button>
            </div>
            <form onSubmit={handleSaveCompletion} className="space-y-4">
              <div>
                <label className="block text-sm font-medium text-slate-700 mb-1">
                  What did you build & learn? *
                </label>
                <textarea
                  required
                  rows={3}
                  className="input-field"
                  placeholder="Describe the features you implemented and challenges solved..."
                  value={evidenceNotes}
                  onChange={(e) => setEvidenceNotes(e.target.value)}
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-slate-700 mb-1">
                  Repository or Demo URL (Optional)
                </label>
                <input
                  type="url"
                  className="input-field"
                  placeholder="https://github.com/username/project"
                  value={repoUrl}
                  onChange={(e) => setRepoUrl(e.target.value)}
                />
              </div>
              <p className="text-xs text-slate-500">
                Recording completion marks covered skills as <strong>Project-supported</strong> (unless already Assessment-validated).
              </p>
              <div className="flex justify-end gap-2">
                <button type="button" onClick={() => setActiveProject(null)} className="btn-secondary">Cancel</button>
                <button type="submit" disabled={saving} className="btn-primary">
                  {saving ? 'Saving...' : 'Save Project Completion'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </Layout>
  );
}
