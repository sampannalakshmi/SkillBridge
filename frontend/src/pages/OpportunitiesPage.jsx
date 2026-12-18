import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  AlertCircle,
  Briefcase,
  Building2,
  Calendar,
  CheckCircle2,
  Clock,
  Compass,
  ExternalLink,
  Globe,
  Info,
  Layers,
  MapPin,
  Search,
  Sparkles,
  X,
} from 'lucide-react';
import Layout from '../components/Layout';
import Badge from '../components/Badge';
import EmptyState from '../components/EmptyState';
import { api } from '../services/api';

const STATUS_STYLE = {
  Active: 'bg-emerald-50 text-emerald-700 border-emerald-200',
  'Verification pending': 'bg-amber-50 text-amber-800 border-amber-200',
  Expired: 'bg-slate-100 text-slate-600 border-slate-200',
  Closed: 'bg-red-50 text-red-700 border-red-200',
};

export default function OpportunitiesPage() {
  const [opportunities, setOpportunities] = useState([]);
  const [stats, setStats] = useState({
    total_active_vacancies: 0,
    matching_recommended_roles: 0,
    internship_opportunities: 0,
    full_time_opportunities: 0,
    live_provider_count: 0,
    sample_count: 0,
  });
  const [selectedRoleTitle, setSelectedRoleTitle] = useState(null);
  const [recommendedRoles, setRecommendedRoles] = useState([]);
  const [onboardingGuidance, setOnboardingGuidance] = useState('');
  const [filterOptions, setFilterOptions] = useState({ companies: [], locations: [], providers: [] });
  const [providerStatuses, setProviderStatuses] = useState([]);
  const [lastSync, setLastSync] = useState(null);
  const [notice, setNotice] = useState('');

  const [selectedOpp, setSelectedOpp] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const [filters, setFilters] = useState({
    q: '',
    opportunity_type: 'All',
    role: 'All',
    work_mode: 'All',
    skill: '',
    location: '',
    company: 'All',
    provider: 'All',
  });

  const loadOpportunities = async (activeFilters = filters) => {
    setLoading(true);
    setError('');
    try {
      const data = await api.getOpportunities(activeFilters);
      setOpportunities(data.opportunities || []);
      if (data.statistics) setStats(data.statistics);
      setSelectedRoleTitle(data.selected_role_title || null);
      setRecommendedRoles(data.recommended_roles || []);
      setOnboardingGuidance(data.onboarding_guidance || '');
      if (data.filter_options) setFilterOptions(data.filter_options);
      setProviderStatuses(data.provider_statuses || []);
      setLastSync(data.last_sync || null);
      setNotice(data.notice || '');
    } catch (err) {
      setError(err.message || 'Unable to load opportunities.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadOpportunities();
  }, []);

  const handleSearch = (e) => {
    e.preventDefault();
    loadOpportunities(filters);
  };

  const resetFilters = () => {
    const clean = {
      q: '',
      opportunity_type: 'All',
      role: 'All',
      work_mode: 'All',
      skill: '',
      location: '',
      company: 'All',
      provider: 'All',
    };
    setFilters(clean);
    loadOpportunities(clean);
  };

  return (
    <Layout
      title="Jobs & Internships"
      subtitle="Discover real job opportunities matched to your skills and career goals."
    >
      {/* Statistics Section */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4 mb-6">
        <div className="card-surface p-5">
          <div className="flex items-center justify-between text-xs font-semibold uppercase tracking-wider text-slate-500">
            <span>Total Active Vacancies</span>
            <Briefcase className="w-4 h-4 text-indigo-600" />
          </div>
          <div className="mt-2 text-2xl font-bold text-slate-900">{stats.total_active_vacancies}</div>
          <div className="mt-1 text-xs text-slate-500">
            {stats.live_provider_count} live synced · {stats.sample_count} sample
          </div>
        </div>

        <div className="card-surface p-5">
          <div className="flex items-center justify-between text-xs font-semibold uppercase tracking-wider text-slate-500">
            <span>Matching Your Roles</span>
            <Sparkles className="w-4 h-4 text-cyan-600" />
          </div>
          <div className="mt-2 text-2xl font-bold text-indigo-700">{stats.matching_recommended_roles}</div>
          <div className="mt-1 text-xs text-slate-500 truncate">
            {selectedRoleTitle ? `Selected: ${selectedRoleTitle}` : 'Based on AI recommendations'}
          </div>
        </div>

        <div className="card-surface p-5">
          <div className="flex items-center justify-between text-xs font-semibold uppercase tracking-wider text-slate-500">
            <span>Internships</span>
            <Layers className="w-4 h-4 text-emerald-600" />
          </div>
          <div className="mt-2 text-2xl font-bold text-slate-900">{stats.internship_opportunities}</div>
          <div className="mt-1 text-xs text-slate-500">Active student & intern roles</div>
        </div>

        <div className="card-surface p-5">
          <div className="flex items-center justify-between text-xs font-semibold uppercase tracking-wider text-slate-500">
            <span>Full-Time Roles</span>
            <Building2 className="w-4 h-4 text-navy-700" />
          </div>
          <div className="mt-2 text-2xl font-bold text-slate-900">{stats.full_time_opportunities}</div>
          <div className="mt-1 text-xs text-slate-500">Entry & early-career openings</div>
        </div>
      </div>

      {/* Onboarding Guidance (non-blocking) */}
      {onboardingGuidance && (
        <div className="mb-5 rounded-xl bg-indigo-50/80 border border-indigo-200 px-4 py-3 text-xs sm:text-sm text-indigo-950 flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-start gap-2">
            <Compass className="w-4 h-4 text-indigo-600 shrink-0 mt-0.5" />
            <span>{onboardingGuidance}</span>
          </div>
          <div className="flex gap-2 shrink-0">
            <Link to="/discovery" className="btn-secondary py-1 px-3 text-xs">AI Discovery</Link>
            <Link to="/career-roles" className="btn-primary py-1 px-3 text-xs">Select Career Role</Link>
          </div>
        </div>
      )}

      {/* Provider Attribution & Sync Transparency */}
      <div className="mb-5 rounded-xl bg-white border border-slate-200 px-4 py-3 text-xs text-slate-600 flex flex-wrap items-center justify-between gap-3">
        <div className="flex flex-wrap items-center gap-2">
          <span className="font-semibold text-slate-800">Providers:</span>
          {providerStatuses.map((ps) => (
            <span
              key={ps.provider}
              title={ps.note || ps.source_url}
              className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-[11px] font-medium ${
                ps.configured
                  ? 'bg-emerald-50 border-emerald-200 text-emerald-800'
                  : 'bg-slate-100 border-slate-200 text-slate-600'
              }`}
            >
              <span className={`w-1.5 h-1.5 rounded-full ${ps.configured ? 'bg-emerald-500' : 'bg-slate-400'}`} />
              {ps.provider} ({ps.configured ? 'Active' : 'Credentials Required'})
            </span>
          ))}
        </div>
        <div className="text-[11px] text-slate-500">
          {lastSync
            ? `Last sync: ${new Date(lastSync.completed_at).toLocaleString()} (${lastSync.status})`
            : 'Daily auto-sync active (Admin can also trigger manual sync).'}
        </div>
      </div>

      {notice && (
        <div className="mb-5 rounded-xl bg-amber-50/70 border border-amber-200 px-4 py-2.5 text-xs text-amber-900 flex items-start gap-2">
          <Info className="w-4 h-4 text-amber-700 shrink-0 mt-0.5" />
          <span>{notice}</span>
        </div>
      )}

      {/* Search & Filter Bar */}
      <form onSubmit={handleSearch} className="card-surface p-4 sm:p-5 mb-6 space-y-3">
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
          <div className="lg:col-span-2 relative">
            <Search className="w-4 h-4 text-slate-400 absolute left-3 top-3" />
            <input
              type="text"
              className="input-field pl-9"
              placeholder="Search job title, company, skill, or keyword..."
              value={filters.q}
              onChange={(e) => setFilters((p) => ({ ...p, q: e.target.value }))}
            />
          </div>

          <select
            className="input-field"
            value={filters.role}
            onChange={(e) => setFilters((p) => ({ ...p, role: e.target.value }))}
          >
            <option value="All">All Career Roles</option>
            <option value="recommended">Recommended for Me ({stats.matching_recommended_roles})</option>
            {recommendedRoles.map((r) => (
              <option key={r.role_id} value={r.title}>
                {r.title} ({r.skill_overlap_score}% skill overlap)
              </option>
            ))}
          </select>

          <select
            className="input-field"
            value={filters.opportunity_type}
            onChange={(e) => setFilters((p) => ({ ...p, opportunity_type: e.target.value }))}
          >
            <option value="All">All Employment Types</option>
            <option value="Internship">Internship</option>
            <option value="Full-Time">Full-Time</option>
            <option value="Part-Time">Part-Time</option>
            <option value="Contract">Contract</option>
            <option value="Apprenticeship">Apprenticeship</option>
          </select>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-6 gap-3">
          <select
            className="input-field"
            value={filters.work_mode}
            onChange={(e) => setFilters((p) => ({ ...p, work_mode: e.target.value }))}
          >
            <option value="All">All Work Modes</option>
            <option value="Remote">Remote</option>
            <option value="Hybrid">Hybrid</option>
            <option value="Onsite">Onsite</option>
          </select>

          <input
            type="text"
            className="input-field"
            placeholder="Skill (e.g., Python, SQL)"
            value={filters.skill}
            onChange={(e) => setFilters((p) => ({ ...p, skill: e.target.value }))}
          />

          <input
            type="text"
            list="sb-locations-list"
            className="input-field"
            placeholder="Location"
            value={filters.location}
            onChange={(e) => setFilters((p) => ({ ...p, location: e.target.value }))}
          />
          <datalist id="sb-locations-list">
            {(filterOptions.locations || []).map((loc) => (
              <option key={loc} value={loc} />
            ))}
          </datalist>

          <select
            className="input-field"
            value={filters.company}
            onChange={(e) => setFilters((p) => ({ ...p, company: e.target.value }))}
          >
            <option value="All">All Companies</option>
            {(filterOptions.companies || []).map((c) => (
              <option key={c} value={c}>{c}</option>
            ))}
          </select>

          <select
            className="input-field"
            value={filters.provider}
            onChange={(e) => setFilters((p) => ({ ...p, provider: e.target.value }))}
          >
            <option value="All">All Providers</option>
            {(filterOptions.providers || []).map((pr) => (
              <option key={pr} value={pr}>{pr}</option>
            ))}
          </select>

          <div className="flex gap-2">
            <button type="submit" className="btn-primary flex-1 text-xs">Apply Filters</button>
            <button type="button" onClick={resetFilters} className="btn-secondary px-3 text-xs">Reset</button>
          </div>
        </div>
      </form>

      {error && (
        <div className="mb-4 rounded-lg bg-red-50 border border-red-200 p-3 text-sm text-red-700 flex items-center gap-2">
          <AlertCircle className="w-4 h-4 shrink-0" />
          {error}
        </div>
      )}

      {loading ? (
        <div className="card-surface p-8 text-sm text-slate-500">Matching live and curated opportunities to your profile...</div>
      ) : opportunities.length === 0 ? (
        <EmptyState
          icon={Briefcase}
          title="No opportunities match your filters"
          description="Try resetting your filters or broadening your role, company, or location search."
          action={<button type="button" onClick={resetFilters} className="btn-secondary">Reset Filters</button>}
        />
      ) : (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
          {opportunities.map((opp) => {
            const jobStatus = opp.job_status || 'Active';
            const canApply = Boolean(opp.has_valid_application_url && opp.application_url);
            return (
              <div key={opp.id} className="card-surface p-6 flex flex-col justify-between hover:border-indigo-200 transition-colors">
                <div className="space-y-3.5">
                  <div className="flex items-start justify-between gap-3">
                    <div className="flex items-start gap-3 min-w-0">
                      {opp.company_logo_url ? (
                        <img
                          src={opp.company_logo_url}
                          alt={`${opp.company} logo`}
                          className="w-10 h-10 rounded-lg border border-slate-200 object-contain bg-white shrink-0"
                        />
                      ) : (
                        <div className="w-10 h-10 rounded-lg bg-navy-50 text-navy-700 flex items-center justify-center shrink-0">
                          <Building2 className="w-5 h-5" />
                        </div>
                      )}
                      <div className="min-w-0">
                        <h2 className="text-base sm:text-lg font-bold text-slate-900 leading-snug">{opp.title}</h2>
                        <div className="text-sm font-medium text-indigo-700">{opp.company}</div>
                      </div>
                    </div>

                    <div className="flex flex-col items-end gap-1 shrink-0">
                      <span className="rounded-full bg-indigo-50 border border-indigo-200 px-2.5 py-0.5 text-xs font-bold text-indigo-800">
                        {opp.relevance_score ?? 0}% Match
                      </span>
                      <span className={`rounded-full border px-2 py-0.5 text-[11px] font-medium ${STATUS_STYLE[jobStatus] || STATUS_STYLE.Active}`}>
                        {jobStatus}
                      </span>
                    </div>
                  </div>

                  {/* Metadata Chips */}
                  <div className="flex flex-wrap items-center gap-x-3 gap-y-1.5 text-xs text-slate-600">
                    <span className="inline-flex items-center gap-1">
                      <MapPin className="w-3.5 h-3.5 text-slate-400" />
                      {opp.location}
                    </span>
                    <span className="rounded bg-slate-100 px-2 py-0.5 font-medium text-slate-700">
                      {opp.work_mode || 'Not specified'}
                    </span>
                    <span className="rounded bg-navy-50 px-2 py-0.5 font-medium text-navy-700">
                      {opp.employment_type || opp.opportunity_type}
                    </span>
                    <span>Exp: {opp.experience_level || 'Not provided'}</span>
                  </div>

                  <p className="text-sm text-slate-600 line-clamp-3">{opp.description}</p>

                  {/* Personalized AI Match Explanation */}
                  <div className="rounded-lg bg-slate-50 border border-slate-200 p-3 text-xs space-y-1.5">
                    <div className="font-semibold text-slate-900 flex items-center justify-between gap-2">
                      <span>Why This Matches Your Profile</span>
                      {opp.matches_selected_role && (
                        <span className="text-[11px] font-semibold text-emerald-700 bg-emerald-50 border border-emerald-200 px-2 py-0.5 rounded-full">
                          Matches Target Role
                        </span>
                      )}
                    </div>
                    <p className="text-slate-700">{opp.why_matches_role}</p>
                    {opp.improvement_suggestions?.length > 0 && (
                      <p className="text-amber-800">
                        <strong>Improve:</strong> {opp.improvement_suggestions[0]}
                      </p>
                    )}
                    <div className="text-[11px] text-slate-400">{opp.score_disclaimer}</div>
                  </div>

                  {/* Skills with Honest Evidence Distinction */}
                  <div>
                    <div className="text-xs font-semibold text-slate-700 mb-1.5">Required Skills</div>
                    {(opp.required_skills || []).length === 0 ? (
                      <span className="text-xs text-slate-400">Not explicitly tagged by provider</span>
                    ) : (
                      <div className="flex flex-wrap gap-1.5">
                        {opp.required_skills.map((sk) => {
                          const isValidated = (opp.matching_validated_skills || []).includes(sk);
                          const isMatchedUnval = (opp.matching_unvalidated_skills || []).some((u) => u.skill_name === sk);
                          return (
                            <span
                              key={sk}
                              title={
                                isValidated
                                  ? 'Assessment-validated skill'
                                  : isMatchedUnval
                                  ? 'Self-reported / not yet assessment-validated'
                                  : 'Missing skill'
                              }
                              className={`rounded-full px-2.5 py-0.5 text-xs border ${
                                isValidated
                                  ? 'bg-emerald-50 border-emerald-200 text-emerald-800 font-semibold'
                                  : isMatchedUnval
                                  ? 'bg-cyan-50 border-cyan-200 text-cyan-800 font-medium'
                                  : 'bg-slate-100 border-slate-200 text-slate-600'
                              }`}
                            >
                              {sk} {isValidated ? '✓ Validated' : isMatchedUnval ? '• Unvalidated' : ''}
                            </span>
                          );
                        })}
                      </div>
                    )}
                  </div>
                </div>

                {/* Footer & Apply Now */}
                <div className="mt-5 pt-4 border-t border-slate-100 flex flex-wrap items-center justify-between gap-2 text-xs">
                  <div className="space-y-0.5 text-slate-500">
                    <div className="font-semibold text-slate-700 inline-flex items-center gap-1">
                      <Globe className="w-3.5 h-3.5 text-indigo-600" />
                      {opp.provider_name || opp.source_label}
                    </div>
                    <div className="text-[11px]">
                      Posted: {opp.posting_date || 'Not provided'} · Verified:{' '}
                      {(opp.last_verified_at || opp.last_checked_at || '').slice(0, 10) || 'Not provided'}
                    </div>
                  </div>

                  <div className="flex items-center gap-2">
                    <button
                      type="button"
                      onClick={() => setSelectedOpp(opp)}
                      className="btn-secondary py-1.5 px-3 text-xs"
                    >
                      Details
                    </button>

                    {canApply ? (
                      <a
                        href={opp.application_url}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="btn-primary py-1.5 px-3.5 text-xs"
                      >
                        Apply Now
                        <ExternalLink className="w-3.5 h-3.5" />
                      </a>
                    ) : (
                      <button
                        type="button"
                        disabled
                        title="Original application URL not provided by source"
                        className="btn-secondary py-1.5 px-3 text-xs opacity-60 cursor-not-allowed"
                      >
                        Apply Unavailable
                      </button>
                    )}
                  </div>
                </div>
              </div>
            );
          })}
        </div>
      )}

      {/* Full Job Details Modal */}
      {selectedOpp && (
        <div className="fixed inset-0 z-50 bg-slate-900/50 flex items-center justify-center p-4">
          <div className="card-surface w-full max-w-2xl p-6 max-h-[90vh] overflow-y-auto space-y-4">
            <div className="flex items-start justify-between gap-3 border-b border-slate-100 pb-4">
              <div>
                <h3 className="text-xl font-bold text-slate-900">{selectedOpp.title}</h3>
                <div className="text-sm font-medium text-indigo-700 mt-0.5">{selectedOpp.company}</div>
              </div>
              <button type="button" onClick={() => setSelectedOpp(null)} className="p-1 text-slate-500 hover:text-slate-700">
                <X className="w-5 h-5" />
              </button>
            </div>

            <div className="grid grid-cols-2 sm:grid-cols-3 gap-3 text-xs bg-slate-50 border border-slate-200 rounded-xl p-4">
              <div><span className="text-slate-400">Location:</span> <div className="font-semibold text-slate-800">{selectedOpp.location || 'Not provided'}</div></div>
              <div><span className="text-slate-400">Work Mode:</span> <div className="font-semibold text-slate-800">{selectedOpp.work_mode || 'Not specified'}</div></div>
              <div><span className="text-slate-400">Employment Type:</span> <div className="font-semibold text-slate-800">{selectedOpp.employment_type || selectedOpp.opportunity_type}</div></div>
              <div><span className="text-slate-400">Experience Level:</span> <div className="font-semibold text-slate-800">{selectedOpp.experience_level || 'Not provided'}</div></div>
              <div><span className="text-slate-400">Posting Date:</span> <div className="font-semibold text-slate-800">{selectedOpp.posting_date || 'Not provided'}</div></div>
              <div><span className="text-slate-400">Deadline:</span> <div className="font-semibold text-slate-800">{selectedOpp.application_deadline || 'Not provided'}</div></div>
              <div><span className="text-slate-400">Source Provider:</span> <div className="font-semibold text-slate-800">{selectedOpp.provider_name || selectedOpp.source_label}</div></div>
              <div><span className="text-slate-400">First Fetched:</span> <div className="font-semibold text-slate-800">{(selectedOpp.first_fetched_at || '').slice(0, 10) || 'Not provided'}</div></div>
              <div><span className="text-slate-400">Last Verified:</span> <div className="font-semibold text-slate-800">{(selectedOpp.last_verified_at || selectedOpp.last_checked_at || '').slice(0, 10) || 'Not provided'}</div></div>
            </div>

            <div className="text-sm text-slate-700 leading-relaxed whitespace-pre-line">
              {selectedOpp.description}
            </div>

            <div className="rounded-lg bg-indigo-50/70 border border-indigo-200 p-4 text-xs space-y-1.5">
              <div className="font-bold text-indigo-950">SkillBridge Personalized Match Summary ({selectedOpp.relevance_score ?? 0}%)</div>
              <p className="text-indigo-900">{selectedOpp.why_matches_role}</p>
              {selectedOpp.missing_or_unvalidated_skills?.length > 0 && (
                <p className="text-amber-900">
                  <strong>Missing or Unvalidated Skills:</strong> {selectedOpp.missing_or_unvalidated_skills.join(', ')}
                </p>
              )}
              <p className="text-[11px] text-indigo-700">{selectedOpp.score_disclaimer}</p>
            </div>

            <div className="pt-3 border-t border-slate-100 flex flex-wrap items-center justify-between gap-3">
              <span className="text-xs text-slate-500">
                External application opens on the original provider/company site in a new tab.
              </span>
              {selectedOpp.has_valid_application_url && selectedOpp.application_url ? (
                <a
                  href={selectedOpp.application_url}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="btn-primary text-xs"
                >
                  Apply Now on {selectedOpp.provider_name || 'Original Site'}
                  <ExternalLink className="w-3.5 h-3.5" />
                </a>
              ) : (
                <span className="text-xs font-medium text-amber-800 bg-amber-50 border border-amber-200 px-3 py-1.5 rounded-lg">
                  Original application URL not provided — Apply Now disabled
                </span>
              )}
            </div>
          </div>
        </div>
      )}
    </Layout>
  );
}
