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
  const [claimedSkills, setClaimedSkills] = useState([]);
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
      setClaimedSkills(prof.claimed_skills || []);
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
        await api.claimSkill({
          skill_name: form.skill_name,
          category: form.category,
          stated_proficiency: form.proficiency,
          concepts_known: concepts,
          practical_experience: form.practical_experience,
          projects_evidence: form.projects_evidence,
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

  const handleDeleteClaimed = async (id) => {
    try {
      await api.deleteClaimedSkill(id);
      setClaimedSkills((prev) => prev.filter((c) => c.id !== id));
    } catch (err) {
      setError(err.message || 'Unable to delete claimed skill.');
    }
  };

  const unverifiedClaims = claimedSkills.filter((c) => c.verification_status !== 'Verified');

  const grouped = CATEGORIES.map((cat) => ({
    category: cat,
    items: skills.filter((s) => s.category === cat),
  })).filter((g) => g.items.length > 0);

  return (
    <Layout
      title="My Skills — Verified & Claimed Profile"
      subtitle="Only skills verified with >= 75% on a 15-question assessment appear in Verified My Skills and Career Recommendations"
    >
      <div className="flex flex-wrap items-center justify-between gap-3 mb-6">
        <div className="flex flex-wrap gap-2 text-xs">
          <Badge variant="Verified">Verified (75%+ Test Pass)</Badge>
          <Badge variant="Claimed">Claimed (Needs Test)</Badge>
          <Badge variant="Not Verified">Not Verified (&lt;75%)</Badge>
        </div>

        <div className="flex items-center gap-2.5">
          <button type="button" onClick={openAdd} className="btn-secondary">
            <Plus className="w-4 h-4" />
            Claim Skill
          </button>
          <Link to="/assessment/skill-test" className="btn-primary">
            <UserCheck className="w-4 h-4" />
            Verify a Skill (15 Qs)
          </Link>
        </div>
      </div>

      {error && (
        <div className="mb-4 rounded-lg bg-red-50 border border-red-200 p-3 text-sm text-red-700 flex items-center gap-2">
          <AlertCircle className="w-4 h-4 shrink-0" />
          {error}
        </div>
      )}

      {/* Pending Claimed / Unverified Skills */}
      {!loading && unverifiedClaims.length > 0 && (
        <section className="card-surface overflow-hidden mb-6 border-amber-200">
          <div className="px-6 py-3.5 bg-amber-50/80 border-b border-amber-200 flex flex-wrap items-center justify-between gap-2">
            <div>
              <h2 className="text-sm font-bold text-amber-950">
                Claimed Skills — Pending Verification ({unverifiedClaims.length})
              </h2>
              <p className="text-xs text-amber-800">
                These skills are NOT counted as Verified Skills or in Career Recommendations until you score &gt;= 75% (12/15).
              </p>
            </div>
          </div>
          <div className="divide-y divide-slate-100">
            {unverifiedClaims.map((cs) => (
              <div key={cs.id} className="p-4 sm:px-6 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
                <div className="space-y-1">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="font-semibold text-slate-900">{cs.skill_name}</span>
                    <Badge variant={cs.verification_status}>{cs.verification_status}</Badge>
                    <Badge variant={cs.stated_proficiency}>Stated: {cs.stated_proficiency}</Badge>
                    {cs.latest_score != null && (
                      <span className="text-xs font-semibold text-red-700">
                        Last Attempt: {cs.latest_score}% ({cs.correct_answers}/{cs.total_questions})
                      </span>
                    )}
                  </div>
                  {cs.concepts_known?.length > 0 && (
                    <p className="text-xs text-slate-500">Concepts: {cs.concepts_known.join(', ')}</p>
                  )}
                </div>

                <div className="flex items-center gap-2 shrink-0">
                  <Link
                    to={`/assessment/skill-test?skill=${encodeURIComponent(cs.skill_name)}`}
                    className="btn-primary py-1.5 px-3 text-xs"
                  >
                    {cs.verification_status === 'Not Verified'
                      ? `Retake ${cs.skill_name} Assessment`
                      : `Take ${cs.skill_name} Assessment`}
                  </Link>
                  <button
                    type="button"
                    onClick={() => handleDeleteClaimed(cs.id)}
                    className="p-2 rounded-lg border border-slate-200 text-red-600 hover:bg-red-50"
                    title="Remove claimed skill"
                  >
                    <Trash2 className="w-4 h-4" />
                  </button>
                </div>
              </div>
            ))}
          </div>
        </section>
      )}

      {loading ? (
        <div className="card-surface p-8 text-sm text-slate-500">Loading your skill profile...</div>
      ) : skills.length === 0 ? (
        <EmptyState
          icon={CheckCircle2}
          title="No verified skills in My Skills yet"
          description="Discover your skills with the AI Assistant and pass each 15-question verification test (75%+) to add verified skills here."
          action={
            <div className="flex gap-2">
              <Link to="/discovery" className="btn-primary">Start AI Discovery</Link>
              <Link to="/assessment/skill-test" className="btn-secondary">Take Skill Verification Test</Link>
            </div>
          }
        />
      ) : (
        <div className="space-y-6">
          {grouped.map((group) => (
            <section key={group.category} className="card-surface overflow-hidden">
              <div className="px-6 py-3.5 bg-slate-50 border-b border-slate-200 flex items-center justify-between">
                <h2 className="text-sm font-bold text-slate-900">Verified — {group.category}</h2>
                <span className="text-xs font-medium text-slate-500">{group.items.length} verified skill(s)</span>
              </div>
              <div className="divide-y divide-slate-100">
                {group.items.map((sk) => (
                  <div key={sk.id} className="p-5 flex flex-col md:flex-row md:items-center justify-between gap-4">
                    <div className="space-y-1.5 min-w-0">
                      <div className="flex flex-wrap items-center gap-2">
                        <span className="font-semibold text-slate-900">{sk.skill_name}</span>
                        <Badge variant="Verified">Verified</Badge>
                        <Badge variant={sk.proficiency}>{sk.proficiency}</Badge>
                        {sk.validated_score != null && (
                          <span className="text-xs font-semibold text-emerald-700">
                            Score: {sk.validated_score}%
                            {sk.correct_answers != null && sk.total_questions
                              ? ` (${sk.correct_answers}/${sk.total_questions})`
                              : ''}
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
                      <div className="text-[11px] text-slate-400 flex flex-wrap gap-x-3 gap-y-0.5">
                        {sk.skill_id && <span>Skill ID: {sk.skill_id.slice(0, 8)}</span>}
                        {sk.test_attempt_id && <span>Attempt ID: {sk.test_attempt_id.slice(0, 8)}</span>}
                        <span>
                          Assessment Date:{' '}
                          {sk.assessment_date || sk.last_updated
                            ? new Date(sk.assessment_date || sk.last_updated).toLocaleDateString()
                            : 'Today'}
                        </span>
                      </div>
                    </div>

                    <div className="flex items-center gap-2 shrink-0">
                      <Link
                        to={`/assessment/skill-test?skill=${encodeURIComponent(sk.skill_name)}`}
                        className="btn-secondary py-1.5 px-3 text-xs"
                      >
                        Retake / Re-verify
                      </Link>
                      <button
                        type="button"
                        onClick={() => openEdit(sk)}
                        className="p-2 rounded-lg border border-slate-200 text-slate-600 hover:bg-slate-50"
                        title="Edit notes"
                      >
                        <Edit3 className="w-4 h-4" />
                      </button>
                      <button
                        type="button"
                        onClick={() => handleDelete(sk.id)}
                        className="p-2 rounded-lg border border-slate-200 text-red-600 hover:bg-red-50"
                        title="Remove verified skill"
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
