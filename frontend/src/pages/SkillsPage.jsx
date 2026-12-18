import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { AlertCircle, CheckCircle2, Edit3, Plus, Trash2, UserCheck, X } from 'lucide-react';
import Layout from '../components/Layout';
import Badge from '../components/Badge';
import EmptyState from '../components/EmptyState';
import { api } from '../services/api';

const CATEGORIES = [
  'Programming',
  'Frontend',
  'Backend',
  'Databases',
  'Tools',
  'Computer Science',
  'Soft Skills',
];

const EMPTY_FORM = {
  skill_name: '',
  category: 'Programming',
  proficiency: 'Beginner',
  concepts_known_text: '',
  practical_experience: '',
  projects_evidence: '',
  evidence_source: 'Self-reported',
};

export default function SkillsPage() {
  const [skills, setSkills] = useState([]);
  const [catalog, setCatalog] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [modalOpen, setModalOpen] = useState(false);
  const [editingSkill, setEditingSkill] = useState(null);
  const [form, setForm] = useState(EMPTY_FORM);
  const [saving, setSaving] = useState(false);

  const loadSkills = async () => {
    setLoading(true);
    setError('');
    try {
      const [prof, cat] = await Promise.all([api.getSkillProfile(), api.getSkillCatalog()]);
      setSkills(prof.skills || []);
      setCatalog(cat.skills || []);
    } catch (err) {
      setError(err.message || 'Unable to load skills.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadSkills();
  }, []);

  const openAdd = () => {
    setEditingSkill(null);
    setForm(EMPTY_FORM);
    setModalOpen(true);
  };

  const openEdit = (sk) => {
    setEditingSkill(sk);
    setForm({
      skill_name: sk.skill_name,
      category: sk.category,
      proficiency: sk.proficiency,
      concepts_known_text: (sk.concepts_known || []).join(', '),
      practical_experience: sk.practical_experience || '',
      projects_evidence: sk.projects_evidence || '',
      evidence_source:
        sk.evidence_source === 'Assessment-validated' ? 'Student-confirmed' : sk.evidence_source || 'Self-reported',
    });
    setModalOpen(true);
  };

  const handleSave = async (e) => {
    e.preventDefault();
    setSaving(true);
    setError('');
    const concepts = form.concepts_known_text
      .split(',')
      .map((s) => s.trim())
      .filter(Boolean);

    try {
      if (editingSkill) {
        await api.updateSkill(editingSkill.id, {
          category: form.category,
          proficiency: form.proficiency,
          concepts_known: concepts,
          practical_experience: form.practical_experience,
          projects_evidence: form.projects_evidence,
          ...(editingSkill.validation_status !== 'Assessment-validated'
            ? { evidence_source: form.evidence_source }
            : {}),
        });
      } else {
        await api.addSkill({
          skill_name: form.skill_name,
          category: form.category,
          proficiency: form.proficiency,
          concepts_known: concepts,
          practical_experience: form.practical_experience,
          projects_evidence: form.projects_evidence,
          evidence_source: form.evidence_source,
        });
      }
      setModalOpen(false);
      await loadSkills();
    } catch (err) {
      setError(err.message || 'Failed to save skill.');
    } finally {
      setSaving(false);
    }
  };

  const handleDelete = async (id) => {
    try {
      await api.deleteSkill(id);
      setSkills((prev) => prev.filter((s) => s.id !== id));
    } catch (err) {
      setError(err.message || 'Unable to delete skill.');
    }
  };

  const grouped = CATEGORIES.map((cat) => ({
    category: cat,
    items: skills.filter((s) => s.category === cat),
  })).filter((g) => g.items.length > 0);

  return (
    <Layout
      title="Student Skill Profile"
      subtitle="View, organize, edit, and validate your discovered technical and soft skills"
    >
      <div className="flex flex-wrap items-center justify-between gap-3 mb-6">
        <div className="flex flex-wrap gap-2 text-xs">
          <Badge variant="Self-reported">Self-reported</Badge>
          <Badge variant="Student-confirmed">Student-confirmed</Badge>
          <Badge variant="Project-supported">Project-supported</Badge>
          <Badge variant="Assessment-validated">Assessment-validated</Badge>
        </div>

        <div className="flex items-center gap-2.5">
          <button type="button" onClick={openAdd} className="btn-secondary">
            <Plus className="w-4 h-4" />
            Add Skill
          </button>
          <Link to="/assessment" className="btn-primary">
            <UserCheck className="w-4 h-4" />
            Validate My Skills
          </Link>
        </div>
      </div>

      {error && (
        <div className="mb-4 rounded-lg bg-red-50 border border-red-200 p-3 text-sm text-red-700 flex items-center gap-2">
          <AlertCircle className="w-4 h-4 shrink-0" />
          {error}
        </div>
      )}

      {loading ? (
        <div className="card-surface p-8 text-sm text-slate-500">Loading your skill profile...</div>
      ) : skills.length === 0 ? (
        <EmptyState
          icon={CheckCircle2}
          title="Your skill profile is empty"
          description="Use the AI Skill Discovery Assistant or click 'Add Skill' to build your skill profile."
          action={
            <div className="flex gap-2">
              <Link to="/discovery" className="btn-primary">Start AI Discovery</Link>
              <button type="button" onClick={openAdd} className="btn-secondary">Add Manually</button>
            </div>
          }
        />
      ) : (
        <div className="space-y-6">
          {grouped.map((group) => (
            <section key={group.category} className="card-surface overflow-hidden">
              <div className="px-6 py-3.5 bg-slate-50 border-b border-slate-200 flex items-center justify-between">
                <h2 className="text-sm font-bold text-slate-900">{group.category}</h2>
                <span className="text-xs font-medium text-slate-500">{group.items.length} skill(s)</span>
              </div>
              <div className="divide-y divide-slate-100">
                {group.items.map((sk) => (
                  <div key={sk.id} className="p-5 flex flex-col md:flex-row md:items-center justify-between gap-4">
                    <div className="space-y-1.5 min-w-0">
                      <div className="flex flex-wrap items-center gap-2">
                        <span className="font-semibold text-slate-900">{sk.skill_name}</span>
                        <Badge variant={sk.proficiency}>{sk.proficiency}</Badge>
                        <Badge variant={sk.validation_status}>{sk.validation_status}</Badge>
                        {sk.validated_score != null && (
                          <span className="text-xs font-semibold text-emerald-700">
                            Score: {sk.validated_score}%
                          </span>
                        )}
                      </div>
                      {sk.concepts_known?.length > 0 && (
                        <p className="text-xs text-slate-600">
                          <span className="font-medium">Concepts:</span> {sk.concepts_known.join(', ')}
                        </p>
                      )}
                      {sk.practical_experience && (
                        <p className="text-xs text-slate-500">{sk.practical_experience}</p>
                      )}
                      {sk.projects_evidence && (
                        <p className="text-xs text-indigo-700">
                          <span className="font-medium">Project evidence:</span> {sk.projects_evidence}
                        </p>
                      )}
                      <div className="text-[11px] text-slate-400">
                        Source: {sk.evidence_source} · Last updated:{' '}
                        {sk.last_updated ? new Date(sk.last_updated).toLocaleDateString() : 'Today'}
                      </div>
                    </div>

                    <div className="flex items-center gap-2 shrink-0">
                      <Link
                        to={`/assessment?skill=${encodeURIComponent(sk.skill_name)}`}
                        className="btn-secondary py-1.5 px-3 text-xs"
                      >
                        Assess
                      </Link>
                      <button
                        type="button"
                        onClick={() => openEdit(sk)}
                        className="p-2 rounded-lg border border-slate-200 text-slate-600 hover:bg-slate-50"
                        title="Edit skill"
                      >
                        <Edit3 className="w-4 h-4" />
                      </button>
                      <button
                        type="button"
                        onClick={() => handleDelete(sk.id)}
                        className="p-2 rounded-lg border border-slate-200 text-red-600 hover:bg-red-50"
                        title="Remove skill"
                      >
                        <Trash2 className="w-4 h-4" />
                      </button>
                    </div>
                  </div>
                ))}
              </div>
            </section>
          ))}
        </div>
      )}

      {/* Add / Edit Modal */}
      {modalOpen && (
        <div className="fixed inset-0 z-50 bg-slate-900/50 flex items-center justify-center p-4">
          <div className="card-surface w-full max-w-lg p-6 max-h-[90vh] overflow-y-auto">
            <div className="flex items-center justify-between mb-4">
              <h3 className="text-lg font-bold text-slate-900">
                {editingSkill ? `Edit ${editingSkill.skill_name}` : 'Add Skill Entry'}
              </h3>
              <button type="button" onClick={() => setModalOpen(false)} className="p-1 text-slate-500 hover:text-slate-700">
                <X className="w-5 h-5" />
              </button>
            </div>

            <form onSubmit={handleSave} className="space-y-4">
              {!editingSkill && (
                <div>
                  <label className="block text-sm font-medium text-slate-700 mb-1">Skill Name *</label>
                  <input
                    type="text"
                    required
                    list="skillbridge-catalog-list"
                    className="input-field"
                    placeholder="e.g., Python, React, SQL"
                    value={form.skill_name}
                    onChange={(e) => {
                      const val = e.target.value;
                      const match = catalog.find((c) => c.name.toLowerCase() === val.toLowerCase());
                      setForm((prev) => ({
                        ...prev,
                        skill_name: val,
                        category: match ? match.category : prev.category,
                      }));
                    }}
                  />
                  <datalist id="skillbridge-catalog-list">
                    {catalog.map((c) => (
                      <option key={c.id} value={c.name} />
                    ))}
                  </datalist>
                </div>
              )}

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <div>
                  <label className="block text-sm font-medium text-slate-700 mb-1">Category</label>
                  <select
                    className="input-field"
                    value={form.category}
                    onChange={(e) => setForm((p) => ({ ...p, category: e.target.value }))}
                  >
                    {CATEGORIES.map((c) => (
                      <option key={c} value={c}>{c}</option>
                    ))}
                  </select>
                </div>
                <div>
                  <label className="block text-sm font-medium text-slate-700 mb-1">Proficiency</label>
                  <select
                    className="input-field"
                    value={form.proficiency}
                    onChange={(e) => setForm((p) => ({ ...p, proficiency: e.target.value }))}
                  >
                    <option value="Beginner">Beginner</option>
                    <option value="Intermediate">Intermediate</option>
                    <option value="Advanced">Advanced</option>
                  </select>
                </div>
              </div>

              <div>
                <label className="block text-sm font-medium text-slate-700 mb-1">Concepts Known (comma separated)</label>
                <input
                  type="text"
                  className="input-field"
                  placeholder="e.g., Variables, Loops, Functions, OOP"
                  value={form.concepts_known_text}
                  onChange={(e) => setForm((p) => ({ ...p, concepts_known_text: e.target.value }))}
                />
              </div>

              <div>
                <label className="block text-sm font-medium text-slate-700 mb-1">Practical Experience</label>
                <textarea
                  rows={2}
                  className="input-field"
                  placeholder="Briefly describe coursework, labs, or hands-on practice"
                  value={form.practical_experience}
                  onChange={(e) => setForm((p) => ({ ...p, practical_experience: e.target.value }))}
                />
              </div>

              <div>
                <label className="block text-sm font-medium text-slate-700 mb-1">Projects or Evidence</label>
                <input
                  type="text"
                  className="input-field"
                  placeholder="e.g., CLI Calculator, Personal Portfolio"
                  value={form.projects_evidence}
                  onChange={(e) => setForm((p) => ({ ...p, projects_evidence: e.target.value }))}
                />
              </div>

              <div className="flex justify-end gap-2 pt-2">
                <button type="button" onClick={() => setModalOpen(false)} className="btn-secondary">Cancel</button>
                <button type="submit" disabled={saving} className="btn-primary">
                  {saving ? 'Saving...' : 'Save Skill'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </Layout>
  );
}
