import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  AlertCircle,
  BookOpen,
  CheckCircle2,
  Circle,
  Compass,
  ExternalLink,
  FolderGit2,
  Map,
  RefreshCw,
  Video,
} from 'lucide-react';
import Layout from '../components/Layout';
import EmptyState from '../components/EmptyState';
import { api } from '../services/api';

export default function RoadmapPage() {
  const [roadmap, setRoadmap] = useState(null);
  const [loading, setLoading] = useState(true);
  const [regenerating, setRegenerating] = useState(false);
  const [error, setError] = useState('');

  const loadRoadmap = async () => {
    setLoading(true);
    setError('');
    try {
      const data = await api.getCurrentRoadmap();
      setRoadmap(data.roadmap || null);
    } catch (err) {
      setError(err.message || 'Unable to load learning roadmap.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadRoadmap();
  }, []);

  const handleToggleModule = async (mod) => {
    try {
      const res = await api.updateRoadmapProgress(mod.id, !mod.is_completed);
      setRoadmap(res.roadmap);
    } catch (err) {
      setError(err.message || 'Failed to update module progress.');
    }
  };

  const handleRegenerate = async () => {
    if (!roadmap) return;
    setRegenerating(true);
    setError('');
    try {
      const res = await api.generateRoadmap(roadmap.role_id);
      setRoadmap(res.roadmap);
    } catch (err) {
      setError(err.message || 'Could not regenerate roadmap.');
    } finally {
      setRegenerating(false);
    }
  };

  const modules = roadmap?.modules || [];
  const completedCount = modules.filter((m) => m.is_completed).length;
  const pct = modules.length ? Math.round((completedCount / modules.length) * 100) : 0;

  return (
    <Layout
      title="Personalized Learning Roadmap"
      subtitle="Ordered modules closing the gap between your current skills and your target career role"
    >
      {error && (
        <div className="mb-4 rounded-lg bg-red-50 border border-red-200 p-3 text-sm text-red-700 flex items-center gap-2">
          <AlertCircle className="w-4 h-4 shrink-0" />
          {error}
        </div>
      )}

      {loading ? (
        <div className="card-surface p-8 text-sm text-slate-500">Loading your personalized roadmap...</div>
      ) : !roadmap ? (
        <EmptyState
          icon={Map}
          title="No learning roadmap generated yet"
          description="Choose a target job role on the Career Roles page to automatically generate an ordered learning plan."
          action={
            <Link to="/career-roles" className="btn-primary">
              <Compass className="w-4 h-4" />
              Select Career Role
            </Link>
          }
        />
      ) : (
        <div className="space-y-6">
          {/* Summary Banner */}
          <div className="card-surface p-6 space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-4">
              <div>
                <span className="text-xs font-bold uppercase tracking-wider text-indigo-600">Target Career Path</span>
                <h2 className="text-2xl font-bold text-slate-900 mt-0.5">{roadmap.role_title} Roadmap</h2>
                <p className="text-sm text-slate-600 mt-1">{roadmap.summary}</p>
              </div>
              <div className="flex items-center gap-2">
                <button
                  type="button"
                  disabled={regenerating}
                  onClick={handleRegenerate}
                  className="btn-secondary text-xs py-2"
                >
                  <RefreshCw className={`w-3.5 h-3.5 ${regenerating ? 'animate-spin' : ''}`} />
                  Refresh from Current Skills
                </button>
                <Link to="/career-roles" className="btn-secondary text-xs py-2">Change Role</Link>
              </div>
            </div>

            <div>
              <div className="flex justify-between text-xs font-semibold text-slate-600 mb-1.5">
                <span>{completedCount} of {modules.length} modules completed</span>
                <span className="text-indigo-700">{pct}%</span>
              </div>
              <div className="w-full bg-slate-100 rounded-full h-2.5">
                <div className="bg-cyan-600 h-2.5 rounded-full transition-all" style={{ width: `${pct}%` }} />
              </div>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-3 gap-4 pt-2 text-xs">
              <div className="p-3.5 rounded-lg bg-emerald-50 border border-emerald-200">
                <div className="font-bold text-emerald-900 mb-1">Existing Validated Skills</div>
                <div className="text-emerald-800">
                  {roadmap.existing_skills?.length ? roadmap.existing_skills.join(', ') : 'None validated at target level yet'}
                </div>
              </div>
              <div className="p-3.5 rounded-lg bg-amber-50 border border-amber-200">
                <div className="font-bold text-amber-900 mb-1">Skills Needing Improvement / Validation</div>
                <div className="text-amber-800">
                  {roadmap.improvement_skills?.length ? roadmap.improvement_skills.join(', ') : 'None'}
                </div>
              </div>
              <div className="p-3.5 rounded-lg bg-slate-100 border border-slate-200">
                <div className="font-bold text-slate-900 mb-1">Missing Skills to Learn</div>
                <div className="text-slate-700">
                  {roadmap.missing_skills?.length ? roadmap.missing_skills.join(', ') : 'None'}
                </div>
              </div>
            </div>
          </div>

          {/* Modules List */}
          <div className="space-y-4">
            {modules.map((mod) => (
              <div
                key={mod.id}
                className={`card-surface p-6 transition-colors ${
                  mod.is_completed ? 'bg-emerald-50/30 border-emerald-200' : ''
                }`}
              >
                <div className="flex flex-col sm:flex-row sm:items-start justify-between gap-4">
                  <div className="space-y-3 flex-1">
                    <div className="flex flex-wrap items-center gap-2.5">
                      <button
                        type="button"
                        onClick={() => handleToggleModule(mod)}
                        className="text-indigo-600 hover:text-indigo-800 focus:outline-none"
                        aria-label={mod.is_completed ? 'Mark incomplete' : 'Mark complete'}
                      >
                        {mod.is_completed ? (
                          <CheckCircle2 className="w-6 h-6 text-emerald-600" />
                        ) : (
                          <Circle className="w-6 h-6 text-slate-300 hover:text-indigo-500" />
                        )}
                      </button>
                      <h3 className={`text-lg font-bold ${mod.is_completed ? 'text-emerald-900 line-through' : 'text-slate-900'}`}>
                        {mod.title}
                      </h3>
                      <span className="rounded-full bg-indigo-50 border border-indigo-200 px-2.5 py-0.5 text-xs font-medium text-indigo-700">
                        {mod.target_skill}
                      </span>
                    </div>

                    <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-xs sm:text-sm">
                      <div>
                        <div className="font-semibold text-slate-800 mb-1">Learning Objectives</div>
                        <ul className="list-disc list-inside space-y-1 text-slate-600">
                          {(mod.learning_objectives || []).map((obj, idx) => (
                            <li key={idx}>{obj}</li>
                          ))}
                        </ul>
                      </div>
                      <div>
                        <div className="font-semibold text-slate-800 mb-1">Topics & Practice</div>
                        <div className="flex flex-wrap gap-1.5 mb-2">
                          {(mod.topics || []).map((t) => (
                            <span key={t} className="bg-slate-100 text-slate-700 px-2 py-0.5 rounded text-xs">{t}</span>
                          ))}
                        </div>
                        <ul className="list-disc list-inside space-y-0.5 text-xs text-slate-600">
                          {(mod.practice_exercises || []).map((ex, idx) => (
                            <li key={idx}>{ex}</li>
                          ))}
                        </ul>
                      </div>
                    </div>

                    {/* Resources & Practical Project */}
                    <div className="pt-2 flex flex-wrap items-center gap-3 text-xs">
                      {(mod.doc_links || []).map((doc) => (
                        <a
                          key={doc.url}
                          href={doc.url}
                          target="_blank"
                          rel="noreferrer"
                          className="inline-flex items-center gap-1.5 rounded-lg bg-white border border-slate-200 px-3 py-1.5 font-medium text-navy-700 hover:border-indigo-300"
                        >
                          <BookOpen className="w-3.5 h-3.5 text-indigo-600" />
                          {doc.title}
                          <ExternalLink className="w-3 h-3 text-slate-400" />
                        </a>
                      ))}
                      {(mod.video_links || []).map((vid) => (
                        <a
                          key={vid.url}
                          href={vid.url}
                          target="_blank"
                          rel="noreferrer"
                          className="inline-flex items-center gap-1.5 rounded-lg bg-white border border-slate-200 px-3 py-1.5 font-medium text-navy-700 hover:border-indigo-300"
                        >
                          <Video className="w-3.5 h-3.5 text-cyan-600" />
                          {vid.title}
                          <ExternalLink className="w-3 h-3 text-slate-400" />
                        </a>
                      ))}
                      {mod.practical_project && (
                        <Link
                          to="/projects"
                          className="inline-flex items-center gap-1.5 rounded-lg bg-indigo-50 border border-indigo-200 px-3 py-1.5 font-medium text-indigo-800 hover:bg-indigo-100"
                        >
                          <FolderGit2 className="w-3.5 h-3.5" />
                          Project: {mod.practical_project}
                        </Link>
                      )}
                    </div>
                  </div>

                  <button
                    type="button"
                    onClick={() => handleToggleModule(mod)}
                    className={mod.is_completed ? 'btn-secondary text-xs py-2 shrink-0' : 'btn-primary text-xs py-2 shrink-0'}
                  >
                    {mod.is_completed ? 'Completed' : 'Mark Complete'}
                  </button>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </Layout>
  );
}
