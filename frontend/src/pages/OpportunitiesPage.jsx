import React, { useEffect, useState } from 'react';
import { AlertCircle, Briefcase, ExternalLink, Info, MapPin, Search } from 'lucide-react';
import Layout from '../components/Layout';
import EmptyState from '../components/EmptyState';
import { api } from '../services/api';

export default function OpportunitiesPage() {
  const [opportunities, setOpportunities] = useState([]);
  const [notice, setNotice] = useState('');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const [filters, setFilters] = useState({
    q: '',
    opportunity_type: 'All',
    role: 'All',
    skill: '',
    location: '',
  });

  const loadOpportunities = async (activeFilters = filters) => {
    setLoading(true);
    setError('');
    try {
      const data = await api.getOpportunities(activeFilters);
      setOpportunities(data.opportunities || []);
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
    const clean = { q: '', opportunity_type: 'All', role: 'All', skill: '', location: '' };
    setFilters(clean);
    loadOpportunities(clean);
  };

  return (
    <Layout
      title="Jobs & Internships"
      subtitle="Explore internships and entry-level roles matched against your skills"
    >
      {notice && (
        <div className="mb-5 rounded-xl bg-amber-50 border border-amber-200 px-4 py-3 text-xs sm:text-sm text-amber-900 flex items-start gap-2.5">
          <Info className="w-4 h-4 text-amber-700 shrink-0 mt-0.5" />
          <span>{notice}</span>
        </div>
      )}

      {/* Search & Filter Bar */}
      <form onSubmit={handleSearch} className="card-surface p-4 sm:p-5 mb-6 grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-6 gap-3">
        <div className="lg:col-span-2 relative">
          <Search className="w-4 h-4 text-slate-400 absolute left-3 top-3" />
          <input
            type="text"
            className="input-field pl-9"
            placeholder="Search title, skill, or keyword..."
            value={filters.q}
            onChange={(e) => setFilters((p) => ({ ...p, q: e.target.value }))}
          />
        </div>

        <select
          className="input-field"
          value={filters.opportunity_type}
          onChange={(e) => setFilters((p) => ({ ...p, opportunity_type: e.target.value }))}
        >
          <option value="All">All Types</option>
          <option value="Internship">Internship</option>
          <option value="Full-Time">Full-Time</option>
          <option value="Part-Time">Part-Time</option>
          <option value="Apprenticeship">Apprenticeship</option>
        </select>

        <select
          className="input-field"
          value={filters.role}
          onChange={(e) => setFilters((p) => ({ ...p, role: e.target.value }))}
        >
          <option value="All">All Roles</option>
          <option value="Python Developer">Python Developer</option>
          <option value="Frontend Developer">Frontend Developer</option>
          <option value="Backend Developer">Backend Developer</option>
          <option value="Full Stack Developer">Full Stack Developer</option>
          <option value="AI Engineer">AI Engineer</option>
          <option value="Data Analyst">Data Analyst</option>
          <option value="Machine Learning Engineer">Machine Learning Engineer</option>
          <option value="Software Developer">Software Developer</option>
        </select>

        <input
          type="text"
          className="input-field"
          placeholder="Skill (e.g., Python)"
          value={filters.skill}
          onChange={(e) => setFilters((p) => ({ ...p, skill: e.target.value }))}
        />

        <div className="flex gap-2">
          <input
            type="text"
            className="input-field"
            placeholder="Location"
            value={filters.location}
            onChange={(e) => setFilters((p) => ({ ...p, location: e.target.value }))}
          />
          <button type="submit" className="btn-primary px-3 shrink-0">Filter</button>
        </div>
      </form>

      {error && (
        <div className="mb-4 rounded-lg bg-red-50 border border-red-200 p-3 text-sm text-red-700 flex items-center gap-2">
          <AlertCircle className="w-4 h-4 shrink-0" />
          {error}
        </div>
      )}

      {loading ? (
        <div className="card-surface p-8 text-sm text-slate-500">Searching opportunities...</div>
      ) : opportunities.length === 0 ? (
        <EmptyState
          icon={Briefcase}
          title="No opportunities match your filters"
          description="Try clearing your search or widening your skill, role, or location filters."
          action={<button type="button" onClick={resetFilters} className="btn-secondary">Reset Filters</button>}
        />
      ) : (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
          {opportunities.map((opp) => (
            <div key={opp.id} className="card-surface p-6 flex flex-col justify-between">
              <div className="space-y-3">
                <div className="flex items-start justify-between gap-3">
                  <div>
                    <h2 className="text-lg font-bold text-slate-900">{opp.title}</h2>
                    <div className="text-sm font-medium text-indigo-700">{opp.company}</div>
                  </div>
                  <span className="rounded-full bg-navy-50 border border-navy-100 px-2.5 py-0.5 text-xs font-semibold text-navy-700 shrink-0">
                    {opp.opportunity_type}
                  </span>
                </div>

                <div className="flex flex-wrap items-center gap-3 text-xs text-slate-500">
                  <span className="inline-flex items-center gap-1">
                    <MapPin className="w-3.5 h-3.5" />
                    {opp.location}
                  </span>
                  <span>·</span>
                  <span>Role: {opp.role_category}</span>
                  <span>·</span>
                  <span>Checked: {opp.last_checked_at}</span>
                </div>

                <p className="text-sm text-slate-600">{opp.description}</p>

                <div className="text-xs text-slate-700 bg-slate-50 border border-slate-200 rounded-lg p-3">
                  <strong>Eligibility:</strong> {opp.eligibility}
                </div>

                <div>
                  <div className="text-xs font-semibold text-slate-700 mb-1.5">Required Skills</div>
                  <div className="flex flex-wrap gap-1.5">
                    {(opp.required_skills || []).map((sk) => {
                      const matches = (opp.matching_student_skills || []).includes(sk);
                      return (
                        <span
                          key={sk}
                          className={`rounded-full px-2.5 py-0.5 text-xs border ${
                            matches
                              ? 'bg-emerald-50 border-emerald-200 text-emerald-800 font-medium'
                              : 'bg-slate-100 border-slate-200 text-slate-600'
                          }`}
                        >
                          {sk} {matches ? '✓' : ''}
                        </span>
                      );
                    })}
                  </div>
                </div>
              </div>

              <div className="mt-5 pt-4 border-t border-slate-100 flex flex-wrap items-center justify-between gap-2 text-xs">
                <span className="text-slate-500 font-medium">{opp.source_label}</span>
                {opp.application_url ? (
                  <a
                    href={opp.application_url}
                    target="_blank"
                    rel="noreferrer"
                    className="btn-primary py-1.5 px-3 text-xs"
                  >
                    Apply <ExternalLink className="w-3.5 h-3.5" />
                  </a>
                ) : (
                  <span className="rounded-lg bg-amber-50 border border-amber-200 px-3 py-1.5 text-amber-800 font-medium">
                    Sample MVP Listing (No External Link)
                  </span>
                )}
              </div>
            </div>
          ))}
        </div>
      )}
    </Layout>
  );
}
