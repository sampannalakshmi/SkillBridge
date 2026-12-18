import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import {
  ArrowRight,
  Award,
  Briefcase,
  CheckCircle2,
  Compass,
  FolderGit2,
  Map,
  Menu,
  MessageSquareText,
  ShieldCheck,
  Sparkles,
  TrendingUp,
  X,
} from 'lucide-react';
import { useAuth } from '../context/AuthContext';

const WORKFLOW_STEPS = [
  {
    step: '01',
    title: 'Discover Your Skills',
    desc: 'Chat naturally with our AI Skill Discovery Assistant. No resume needed — we uncover what you actually know through adaptive questions.',
    icon: MessageSquareText,
  },
  {
    step: '02',
    title: 'Validate Your Knowledge',
    desc: 'Take targeted skill assessments with objective and rubric-based grading so your profile reflects verified ability, not guesses.',
    icon: CheckCircle2,
  },
  {
    step: '03',
    title: 'Explore Career Opportunities',
    desc: 'Compare your validated skills against curated job role requirements with transparent skill-overlap breakdowns.',
    icon: Compass,
  },
  {
    step: '04',
    title: 'Follow Your Personalized Roadmap',
    desc: 'Get an ordered learning plan targeting your missing and underdeveloped skills using reviewed documentation and courses.',
    icon: Map,
  },
  {
    step: '05',
    title: 'Reassess Your Progress',
    desc: 'Build practical projects, retake assessments on the same skill, and track measurable growth over time.',
    icon: TrendingUp,
  },
];

const FEATURES = [
  {
    title: 'AI Skill Discovery Assistant',
    desc: 'Adaptive, context-aware conversations spanning programming languages, frontend, backend, databases, CS fundamentals, projects, and goals.',
    icon: MessageSquareText,
  },
  {
    title: 'Skill Assessment & Validation',
    desc: 'Separate Self-reported, Student-confirmed, Project-supported, and Assessment-validated skill statuses honestly.',
    icon: Award,
  },
  {
    title: 'AI Job-Role Recommendations',
    desc: 'Deterministic skill-overlap scoring across roles like Python, Frontend, Backend, Full Stack, Data Analyst, and AI Engineer.',
    icon: Compass,
  },
  {
    title: 'Personalized Learning Roadmaps',
    desc: 'Module-by-module learning plans with verified official documentation, practice exercises, and completion tracking.',
    icon: Map,
  },
  {
    title: 'Practical Project Recommendations',
    desc: 'Hands-on projects matched to your target role and skill gaps, complete with learning outcomes and evidence logging.',
    icon: FolderGit2,
  },
  {
    title: 'Job & Internship Matching',
    desc: 'Search and filter opportunities by role, skill, type, and location with transparent source and eligibility details.',
    icon: Briefcase,
  },
];

export default function LandingPage() {
  const { user } = useAuth();
  const [mobileMenu, setMobileMenu] = useState(false);

  return (
    <div className="min-h-screen bg-white text-slate-900">
      {/* Navigation */}
      <header className="sticky top-0 z-40 bg-white/95 backdrop-blur border-b border-slate-200">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-16 flex items-center justify-between">
          <Link to="/" className="flex items-center gap-2.5">
            <div className="w-9 h-9 rounded-lg bg-navy-700 text-white flex items-center justify-center">
              <Sparkles className="w-5 h-5 text-cyan-300" />
            </div>
            <div>
              <span className="text-lg font-bold text-slate-900 tracking-tight">SkillBridge</span>
              <span className="hidden sm:inline-block ml-2 text-xs font-medium text-indigo-600 bg-indigo-50 px-2 py-0.5 rounded-full">
                Find What You Don't Know
              </span>
            </div>
          </Link>

          <nav className="hidden md:flex items-center gap-7 text-sm font-medium text-slate-600">
            <a href="#home" className="hover:text-navy-700 transition-colors">Home</a>
            <a href="#how-it-works" className="hover:text-navy-700 transition-colors">How It Works</a>
            <a href="#features" className="hover:text-navy-700 transition-colors">Features</a>
            <a href="#about" className="hover:text-navy-700 transition-colors">About</a>
          </nav>

          <div className="hidden md:flex items-center gap-3">
            {user ? (
              <Link to={user.role === 'admin' ? '/admin/dashboard' : '/dashboard'} className="btn-primary">
                {user.role === 'admin' ? 'Go to Admin Dashboard' : 'Go to Dashboard'}
                <ArrowRight className="w-4 h-4" />
              </Link>
            ) : (
              <>
                <Link to="/login" className="btn-secondary">Login</Link>
                <Link to="/register" className="btn-primary">Get Started</Link>
              </>
            )}
          </div>

          <button
            type="button"
            onClick={() => setMobileMenu(!mobileMenu)}
            className="md:hidden p-2 rounded-lg border border-slate-200 text-slate-700"
            aria-label="Toggle menu"
          >
            {mobileMenu ? <X className="w-5 h-5" /> : <Menu className="w-5 h-5" />}
          </button>
        </div>

        {mobileMenu && (
          <div className="md:hidden border-t border-slate-200 bg-white px-4 py-4 space-y-3">
            <a href="#home" onClick={() => setMobileMenu(false)} className="block text-sm font-medium text-slate-700">Home</a>
            <a href="#how-it-works" onClick={() => setMobileMenu(false)} className="block text-sm font-medium text-slate-700">How It Works</a>
            <a href="#features" onClick={() => setMobileMenu(false)} className="block text-sm font-medium text-slate-700">Features</a>
            <a href="#about" onClick={() => setMobileMenu(false)} className="block text-sm font-medium text-slate-700">About</a>
            <div className="pt-2 flex gap-2">
              {user ? (
                <Link to={user.role === 'admin' ? '/admin/dashboard' : '/dashboard'} className="btn-primary w-full">
                  {user.role === 'admin' ? 'Go to Admin Dashboard' : 'Go to Dashboard'}
                </Link>
              ) : (
                <>
                  <Link to="/login" className="btn-secondary flex-1">Login</Link>
                  <Link to="/register" className="btn-primary flex-1">Get Started</Link>
                </>
              )}
            </div>
          </div>
        )}
      </header>

      {/* Hero Section */}
      <section id="home" className="bg-gradient-to-b from-slate-50 to-white border-b border-slate-100">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-16 sm:py-24">
          <div className="max-w-3xl mx-auto text-center">
            <div className="inline-flex items-center gap-2 rounded-full bg-indigo-50 border border-indigo-100 px-3.5 py-1.5 text-xs font-semibold text-indigo-700 mb-6">
              <Sparkles className="w-3.5 h-3.5 text-cyan-600" />
              Conversational Skill Discovery · No Resume Upload Required
            </div>
            <h1 className="text-4xl sm:text-5xl lg:text-6xl font-extrabold text-slate-900 tracking-tight leading-tight">
              Discover Your Skills. Find Your Career Path.
            </h1>
            <p className="mt-6 text-lg sm:text-xl text-slate-600 leading-relaxed">
              Your AI-powered career companion that discovers what you know, identifies what you need to learn, and helps you move towards your dream career.
            </p>
            <div className="mt-8 flex flex-col sm:flex-row items-center justify-center gap-4">
              <Link to={user ? '/discovery' : '/register'} className="btn-primary px-6 py-3 text-base w-full sm:w-auto">
                Discover My Skills
                <ArrowRight className="w-4 h-4" />
              </Link>
              <a href="#how-it-works" className="btn-secondary px-6 py-3 text-base w-full sm:w-auto">
                Explore How It Works
              </a>
            </div>
            <div className="mt-10 flex flex-wrap items-center justify-center gap-x-6 gap-y-2 text-xs font-medium text-slate-500">
              <span>DISCOVER</span>
              <span>→</span>
              <span>ASSESS</span>
              <span>→</span>
              <span>RECOMMEND</span>
              <span>→</span>
              <span>LEARN</span>
              <span>→</span>
              <span>REASSESS</span>
              <span>→</span>
              <span>CONNECT</span>
            </div>
          </div>
        </div>
      </section>

      {/* How It Works */}
      <section id="how-it-works" className="py-16 sm:py-20 bg-white">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="max-w-2xl">
            <span className="text-xs font-bold uppercase tracking-wider text-indigo-600">How It Works</span>
            <h2 className="mt-2 text-3xl font-bold text-slate-900">A structured path from curiosity to readiness</h2>
            <p className="mt-3 text-slate-600">
              Instead of guessing from a static resume, SkillBridge guides you through five honest, verifiable stages.
            </p>
          </div>

          <div className="mt-12 grid grid-cols-1 md:grid-cols-2 lg:grid-cols-5 gap-5">
            {WORKFLOW_STEPS.map((item) => {
              const Icon = item.icon;
              return (
                <div key={item.step} className="card-surface p-5 flex flex-col justify-between hover:border-indigo-200 transition-colors">
                  <div>
                    <div className="flex items-center justify-between mb-4">
                      <div className="w-10 h-10 rounded-lg bg-navy-50 text-navy-700 flex items-center justify-center">
                        <Icon className="w-5 h-5" />
                      </div>
                      <span className="text-xs font-bold text-slate-400">{item.step}</span>
                    </div>
                    <h3 className="font-semibold text-slate-900">{item.title}</h3>
                    <p className="mt-2 text-sm text-slate-600 leading-relaxed">{item.desc}</p>
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      </section>

      {/* Main Features */}
      <section id="features" className="py-16 sm:py-20 bg-slate-50 border-y border-slate-200/70">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="max-w-2xl">
            <span className="text-xs font-bold uppercase tracking-wider text-indigo-600">Core Platform Features</span>
            <h2 className="mt-2 text-3xl font-bold text-slate-900">Everything students need in one workspace</h2>
            <p className="mt-3 text-slate-600">
              Built with transparent validation states, real official documentation links, and measurable reassessment tracking.
            </p>
          </div>

          <div className="mt-12 grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
            {FEATURES.map((feat) => {
              const Icon = feat.icon;
              return (
                <div key={feat.title} className="card-surface p-6">
                  <div className="w-11 h-11 rounded-xl bg-indigo-50 text-indigo-600 flex items-center justify-center mb-4">
                    <Icon className="w-5 h-5" />
                  </div>
                  <h3 className="text-lg font-semibold text-slate-900">{feat.title}</h3>
                  <p className="mt-2 text-sm text-slate-600 leading-relaxed">{feat.desc}</p>
                </div>
              );
            })}
          </div>
        </div>
      </section>

      {/* Benefits & About */}
      <section id="about" className="py-16 sm:py-20 bg-white">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 grid grid-cols-1 lg:grid-cols-2 gap-12 items-center">
          <div>
            <span className="text-xs font-bold uppercase tracking-wider text-indigo-600">Why SkillBridge</span>
            <h2 className="mt-2 text-3xl font-bold text-slate-900">Built for students who don't yet have a polished resume</h2>
            <p className="mt-4 text-slate-600 leading-relaxed">
              Many students know far more — or have specific blind spots — than a one-page document can ever show.
              SkillBridge replaces resume parsing with interactive dialogue, honest skill validation, and actionable roadmaps.
            </p>
            <ul className="mt-6 space-y-3">
              {[
                'Never claims an untested skill is verified — clear status badges for every skill.',
                'Separates skill-overlap calculations from hiring probability.',
                'Links directly to official documentation and practical projects.',
                'Tracks baseline vs. reassessment scores honestly over time.',
              ].map((point) => (
                <li key={point} className="flex items-start gap-2.5 text-sm text-slate-700">
                  <CheckCircle2 className="w-5 h-5 text-cyan-600 shrink-0 mt-0.5" />
                  <span>{point}</span>
                </li>
              ))}
            </ul>
          </div>

          <div className="card-surface p-7 bg-slate-50/70">
            <div className="flex items-center gap-3 mb-4">
              <ShieldCheck className="w-6 h-6 text-navy-700" />
              <h3 className="text-lg font-semibold text-slate-900">Transparent Skill Integrity</h3>
            </div>
            <div className="space-y-3 text-sm">
              <div className="p-3.5 rounded-lg bg-white border border-slate-200 flex items-center justify-between">
                <span className="font-medium text-slate-800">Self-reported</span>
                <span className="text-xs text-amber-700 bg-amber-50 border border-amber-200 px-2.5 py-0.5 rounded-full">Mentioned in chat or added</span>
              </div>
              <div className="p-3.5 rounded-lg bg-white border border-slate-200 flex items-center justify-between">
                <span className="font-medium text-slate-800">Student-confirmed</span>
                <span className="text-xs text-cyan-700 bg-cyan-50 border border-cyan-200 px-2.5 py-0.5 rounded-full">Concepts discussed in detail</span>
              </div>
              <div className="p-3.5 rounded-lg bg-white border border-slate-200 flex items-center justify-between">
                <span className="font-medium text-slate-800">Project-supported</span>
                <span className="text-xs text-indigo-700 bg-indigo-50 border border-indigo-200 px-2.5 py-0.5 rounded-full">Backed by built project</span>
              </div>
              <div className="p-3.5 rounded-lg bg-white border border-slate-200 flex items-center justify-between">
                <span className="font-medium text-slate-800">Assessment-validated</span>
                <span className="text-xs text-emerald-700 bg-emerald-50 border border-emerald-200 px-2.5 py-0.5 rounded-full">Verified by scored test</span>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Final CTA */}
      <section className="py-16 bg-navy-800 text-white">
        <div className="max-w-4xl mx-auto px-4 sm:px-6 text-center">
          <h2 className="text-3xl font-bold">Ready to find what you know — and what to learn next?</h2>
          <p className="mt-3 text-slate-300">
            Start an interactive AI skill discovery session in under two minutes.
          </p>
          <div className="mt-7 flex flex-col sm:flex-row justify-center gap-3">
            <Link to={user ? '/discovery' : '/register'} className="inline-flex items-center justify-center gap-2 rounded-lg bg-cyan-500 px-6 py-3 text-sm font-semibold text-slate-950 hover:bg-cyan-400 transition-colors">
              Start Skill Discovery
              <ArrowRight className="w-4 h-4" />
            </Link>
            <Link to="/login" className="inline-flex items-center justify-center rounded-lg border border-slate-600 px-6 py-3 text-sm font-semibold text-white hover:bg-navy-700 transition-colors">
              Sign In
            </Link>
          </div>
        </div>
      </section>

      {/* Footer */}
      <footer className="bg-slate-900 text-slate-400 py-10 border-t border-slate-800">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 flex flex-col sm:flex-row items-center justify-between gap-4 text-sm">
          <div className="flex items-center gap-2">
            <Sparkles className="w-4 h-4 text-cyan-400" />
            <span className="font-semibold text-white">SkillBridge</span>
            <span>· Find What You Don't Know</span>
          </div>
          <div className="flex items-center gap-6">
            <a href="#how-it-works" className="hover:text-white">How It Works</a>
            <a href="#features" className="hover:text-white">Features</a>
            <Link to="/login" className="hover:text-white">Login</Link>
            <Link to="/register" className="hover:text-white">Register</Link>
          </div>
        </div>
      </footer>
    </div>
  );
}
