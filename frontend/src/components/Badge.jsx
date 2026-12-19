import React from 'react';

const VARIANTS = {
  'Assessment-validated': 'bg-emerald-50 text-emerald-700 border-emerald-200',
  Verified: 'bg-emerald-50 text-emerald-700 border-emerald-200',
  PASSED: 'bg-emerald-50 text-emerald-700 border-emerald-200',
  'Not Verified': 'bg-red-50 text-red-700 border-red-200',
  FAILED: 'bg-red-50 text-red-700 border-red-200',
  Claimed: 'bg-amber-50 text-amber-800 border-amber-200',
  'Project-supported': 'bg-indigo-50 text-indigo-700 border-indigo-200',
  'Student-confirmed': 'bg-cyan-50 text-cyan-700 border-cyan-200',
  'Self-reported': 'bg-amber-50 text-amber-700 border-amber-200',
  Basic: 'bg-slate-100 text-slate-700 border-slate-200',
  Beginner: 'bg-slate-100 text-slate-700 border-slate-200',
  Intermediate: 'bg-indigo-50 text-indigo-700 border-indigo-200',
  Advanced: 'bg-navy-50 text-navy-700 border-navy-100',
  demo: 'bg-amber-50 text-amber-800 border-amber-200',
  live: 'bg-emerald-50 text-emerald-700 border-emerald-200',
  neutral: 'bg-slate-100 text-slate-700 border-slate-200',
};

export default function Badge({ children, variant, className = '' }) {
  const style = VARIANTS[variant || children] || VARIANTS.neutral;
  return (
    <span
      className={`inline-flex items-center gap-1 rounded-full border px-2.5 py-0.5 text-xs font-medium ${style} ${className}`}
    >
      {children}
    </span>
  );
}
