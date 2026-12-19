import React, { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { AlertCircle, ArrowRight, CheckCircle2, Compass, Info } from 'lucide-react';
import Layout from '../components/Layout';
import Badge from '../components/Badge';
import { api } from '../services/api';

export default function CareerRolesPage() {
  const navigate = useNavigate();
  const [roles, setRoles] = useState([]);
  const [selectedRoleId, setSelectedRoleId] = useState(null);
  const [loading, setLoading] = useState(true);
  const [selectingId, setSelectingId] = useState('');
  const [error, setError] = useState('');

  const load = async () => {
    setLoading(true);
    setError('');
    try {
      const data = await api.getCareerRecommendations();
      setRoles(data.recommendations || []);
      setSelectedRoleId(data.selected_role_id || null);
    } catch (err) {
      setError(err.message || 'Unable to load career role recommendations.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const handleSelectAndRoadmap = async (roleId) => {
    setSelectingId(roleId);
    setError('');
    try {
      await api.selectCareerRole(roleId);
      setSelectedRoleId(roleId);
      await api.generateRoadmap(roleId);
      navigate('/roadmap');
    } catch (err) {
      setError(err.message || 'Failed to select career role.');
    } finally {
      setSelectingId('');
    }
  };

  return (
    <Layout
      title="AI Job-Role Recommendations"
      subtitle="Skill-overlap analysis comparing your profile against curated industry role requirements"
    >
      <div className="mb-6 rounded-xl bg-indigo-50/80 border border-indigo-200 px-4 py-3 text-xs sm:text-sm text-indigo-950 flex items-start gap-2.5">
        <Info className="w-4 h-4 text-indigo-600 shrink-0 mt-0.5" />
        <span>
          <strong>How overlap scores work:</strong> Scores are computed deterministically by comparing your discovered and
          assessment-validated skills against curated role requirements.{' '}
          <strong>This score reflects skill overlap, not hiring probability.</strong>
        </span>
      </div>

      {error && (
        <div className="mb-4 rounded-lg bg-red-50 border border-red-200 p-3 text-sm text-red-700 flex items-center gap-2">
          <AlertCircle className="w-4 h-4 shrink-0" />
          {error}
        </div>
      )}

      {loading ? (
        <div className="card-surface p-8 text-sm text-slate-500">Analyzing your skill overlap across career roles...</div>
      ) : (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          {roles.map((role) => {
            const isSelected = selectedRoleId === role.role_id;
            return (
              <div
                key={role.role_id}
                className={`card-surface p-6 flex flex-col justify-between transition-all ${
                  isSelected ? 'ring-2 ring-indigo-600 border-indigo-300' : ''
                }`}
              >
                <div className="space-y-4">
                  <div className="flex items-start justify-between gap-3">
                    <div>
                      <div className="flex items-center gap-2">
                        <h2 className="text-lg font-bold text-slate-900">{role.title}</h2>
                        {isSelected && (
                          <span className="inline-flex items-center gap-1 rounded-full bg-indigo-600 px-2.5 py-0.5 text-[11px] font-semibold text-white">
                            <CheckCircle2 className="w-3 h-3" /> Selected
                          </span>
                        )}
                      </div>
                      <p className="text-xs text-slate-500 mt-0.5">
                        {role.experience_level} · Est. {role.avg_learning_weeks} weeks roadmap
                      </p>
                    </div>

                    <div className="text-right shrink-0">
                      <div className="text-xl font-extrabold text-navy-700">{role.skill_overlap_score}%</div>
                      <div className="text-[11px] text-slate-500">Skill Overlap</div>
                    </div>
                  </div>

                  <div className="w-full bg-slate-100 rounded-full h-2">
                    <div
                      className="bg-indigo-600 h-2 rounded-full transition-all"
                      style={{ width: `${role.skill_overlap_score}%` }}
                    />
                  </div>

                  <p className="text-sm text-slate-600">{role.description}</p>

                  <div className="rounded-lg bg-slate-50 border border-slate-200 p-3 text-xs text-slate-700">
                    <span className="font-semibold text-slate-900">Why this role may suit you: </span>
                    {role.why_suitable}
                  </div>

                  {/* Skill Breakdown */}
                  <div className="space-y-2.5 text-xs">
                    <div>
                      <span className="font-semibold text-emerald-800">
                        Verified Skills ({role.verified_skills?.length ?? role.matching_skills.length}):{' '}
                      </span>
                      {(role.verified_skills?.length ?? role.matching_skills.length) > 0 ? (
                        <div className="mt-1 flex flex-wrap gap-1.5">
                          {(role.verified_skills || role.matching_skills).map((m) => (
                            <Badge key={m.skill_name} variant="Verified">
                              ✓ {m.skill_name} ({m.proficiency || m.current_level})
                              {m.validated_score != null ? ` · ${m.validated_score}%` : ''}
                            </Badge>
                          ))}
                        </div>
                      ) : (
                        <span className="text-slate-400">No verified skills for this role yet (0% readiness).</span>
                      )}
                    </div>

                    {role.claimed_unverified_skills?.length > 0 && (
                      <div>
                        <span className="font-semibold text-amber-800">
                          Claimed but Unverified ({role.claimed_unverified_skills.length} · 0% progress until verified):{' '}
                        </span>
                        <div className="mt-1 flex flex-wrap gap-1.5">
                          {role.claimed_unverified_skills.map((cs) => (
                            <button
                              key={cs.skill_name}
                              type="button"
                              onClick={() =>
                                navigate(
                                  `/assessment/skill-test?skill=${encodeURIComponent(cs.skill_name)}`
                                )
                              }
                              className="inline-flex items-center gap-1 rounded-full bg-amber-50 border border-amber-200 px-2.5 py-0.5 text-amber-900 hover:bg-amber-100"
                            >
                              {cs.skill_name} ({cs.verification_status}
                              {cs.latest_score != null ? ` · ${cs.latest_score}%` : ''}) — Take Test →
                            </button>
                          ))}
                        </div>
                      </div>
                    )}

                    {role.underdeveloped_skills.length > 0 && (
                      <div>
                        <span className="font-semibold text-indigo-800">
                          Level Upgrade Needed ({role.underdeveloped_skills.length}):{' '}
                        </span>
                        <div className="mt-1 flex flex-wrap gap-1.5">
                          {role.underdeveloped_skills.map((u) => (
                            <span
                              key={u.skill_name}
                              className="rounded-full bg-indigo-50 border border-indigo-200 px-2.5 py-0.5 text-indigo-800"
                            >
                              {u.skill_name} ({u.current_level} → {u.required_level})
                            </span>
                          ))}
                        </div>
                      </div>
                    )}

                    {role.missing_skills.length > 0 && (
                      <div>
                        <span className="font-semibold text-slate-700">Missing Skills ({role.missing_skills.length}): </span>
                        <div className="mt-1 flex flex-wrap gap-1.5">
                          {role.missing_skills.map((ms) => (
                            <span
                              key={ms.skill_name}
                              className="rounded-full bg-slate-100 border border-slate-200 px-2.5 py-0.5 text-slate-600"
                            >
                              {ms.skill_name} ({ms.required_level})
                            </span>
                          ))}
                        </div>
                      </div>
                    )}
                  </div>
                </div>

                <div className="mt-6 pt-4 border-t border-slate-100 flex items-center justify-between gap-3">
                  <span className="text-[11px] text-slate-400">
                    Required: {role.required_skills.length} curated skills
                  </span>
                  <button
                    type="button"
                    disabled={selectingId === role.role_id}
                    onClick={() => handleSelectAndRoadmap(role.role_id)}
                    className="btn-primary text-xs py-2"
                  >
                    <Compass className="w-4 h-4" />
                    {selectingId === role.role_id
                      ? 'Building Roadmap...'
                      : isSelected
                      ? 'Regenerate & View Roadmap'
                      : 'Select Role & Build Roadmap'}
                    <ArrowRight className="w-3.5 h-3.5" />
                  </button>
                </div>
              </div>
            );
          })}
        </div>
      )}
    </Layout>
  );
}
