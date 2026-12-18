import React from 'react';
import { AlertTriangle, ArrowRight, CheckCircle2, Code2, Cpu, Info, XCircle } from 'lucide-react';
import Badge from './Badge';

export default function CodingResults({ result, onSelectChallenge }) {
  if (!result) return null;

  const isSandbox = result.execution_mode === 'isolated_sandbox' && result.tests_executed;
  const aiFeedback = result.ai_feedback || {};

  return (
    <div className="card-surface p-6 space-y-5">
      <div className="flex flex-wrap items-start justify-between gap-3 border-b border-slate-100 pb-4">
        <div>
          <div className="flex flex-wrap items-center gap-2">
            <span className="text-xs font-bold uppercase tracking-wider text-indigo-600">
              {result.submission?.is_final_submit ? 'Submission Evaluation' : 'Sample Run Evaluation'}
            </span>
            <Badge variant={isSandbox ? 'live' : 'demo'}>
              {isSandbox ? 'Isolated Sandbox Execution' : 'Demo Mode — Execution Sandbox Not Configured'}
            </Badge>
          </div>
          {isSandbox ? (
            <h3 className="text-xl font-bold text-slate-900 mt-1">
              Total Score: {result.score}% · {result.passed_count} Passed / {result.failed_count ?? (result.total_count - result.passed_count)} Failed ({result.pass_percentage}% Correctness)
            </h3>
          ) : (
            <h3 className="text-xl font-bold text-slate-900 mt-1">
              Demo Static Review Only · Code Quality Score: {aiFeedback.code_quality_score ?? 0}%
            </h3>
          )}
        </div>

        <span
          className={`inline-flex items-center gap-1.5 rounded-full px-3 py-1 text-xs font-semibold ${
            result.status === 'passed'
              ? 'bg-emerald-50 text-emerald-700 border border-emerald-200'
              : result.status === 'demo_not_executed'
              ? 'bg-amber-50 text-amber-800 border border-amber-200'
              : 'bg-red-50 text-red-700 border border-red-200'
          }`}
        >
          {result.status === 'passed' ? <CheckCircle2 className="w-4 h-4" /> : <AlertTriangle className="w-4 h-4" />}
          {result.status === 'passed'
            ? 'Passed'
            : result.status === 'demo_not_executed'
            ? 'Not Executed (Demo Mode)'
            : 'Needs Improvement'}
        </span>
      </div>

      {result.execution_notice && (
        <div
          className={`rounded-lg px-4 py-2.5 text-xs border flex items-start gap-2 ${
            isSandbox
              ? 'bg-emerald-50 border-emerald-200 text-emerald-900'
              : 'bg-amber-50 border-amber-200 text-amber-900'
          }`}
        >
          <Info className="w-4 h-4 shrink-0 mt-0.5" />
          <span>{result.execution_notice}</span>
        </div>
      )}

      {/* Key Metrics Grid */}
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-xs">
        <div className="rounded-lg bg-slate-50 border border-slate-200 p-3">
          <div className="text-slate-500">Total Score</div>
          <div className="text-lg font-bold text-slate-900 mt-0.5">{isSandbox ? `${result.score}%` : 'N/A (Demo)'}</div>
        </div>
        <div className="rounded-lg bg-emerald-50/50 border border-emerald-200 p-3">
          <div className="text-emerald-700">Test Cases Passed</div>
          <div className="text-lg font-bold text-emerald-800 mt-0.5">{isSandbox ? result.passed_count : '0 (Not Run)'}</div>
        </div>
        <div className="rounded-lg bg-red-50/50 border border-red-200 p-3">
          <div className="text-red-700">Test Cases Failed</div>
          <div className="text-lg font-bold text-red-800 mt-0.5">
            {isSandbox ? (result.failed_count ?? (result.total_count - result.passed_count)) : '0 (Not Run)'}
          </div>
        </div>
        <div className="rounded-lg bg-indigo-50/50 border border-indigo-200 p-3">
          <div className="text-indigo-700">Correctness</div>
          <div className="text-lg font-bold text-indigo-800 mt-0.5">
            {isSandbox && result.pass_percentage != null ? `${result.pass_percentage}%` : 'Unverified'}
          </div>
        </div>
      </div>

      {/* Test Cases Breakdown (NEVER reveals hidden test inputs or expected outputs) */}
      <div className="space-y-2.5">
        <h4 className="text-xs font-bold uppercase tracking-wider text-slate-500">
          Test Case Breakdown ({result.total_count} total)
        </h4>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
          {(result.test_results || []).map((tc) => (
            <div
              key={tc.index}
              className={`rounded-lg border p-3.5 text-xs space-y-1.5 ${
                tc.passed === true
                  ? 'bg-emerald-50/40 border-emerald-200'
                  : tc.passed === false
                  ? 'bg-red-50/40 border-red-200'
                  : 'bg-slate-50 border-slate-200'
              }`}
            >
              <div className="flex items-center justify-between">
                <span className="font-bold text-slate-800">
                  Test #{tc.index} {tc.is_hidden ? '(Hidden)' : '(Sample)'}
                </span>
                {tc.passed === true ? (
                  <span className="inline-flex items-center gap-1 font-semibold text-emerald-700">
                    <CheckCircle2 className="w-3.5 h-3.5" /> Passed
                  </span>
                ) : tc.passed === false ? (
                  <span className="inline-flex items-center gap-1 font-semibold text-red-700">
                    <XCircle className="w-3.5 h-3.5" /> Failed
                  </span>
                ) : (
                  <span className="inline-flex items-center gap-1 font-semibold text-amber-700">
                    Not Executed (Demo)
                  </span>
                )}
              </div>

              {tc.is_hidden ? (
                <div className="text-slate-500 italic">Hidden test case details are kept private.</div>
              ) : (
                <>
                  <div className="text-slate-600">
                    <strong>Input:</strong> <code className="bg-white px-1 rounded">{tc.input_preview}</code>
                  </div>
                  <div className="text-slate-600">
                    <strong>Expected:</strong> <code className="bg-white px-1 rounded">{tc.expected_preview}</code>
                  </div>
                  {tc.actual_output && (
                    <div className="text-slate-600">
                      <strong>Output:</strong> <code className="bg-white px-1 rounded">{tc.actual_output}</code>
                    </div>
                  )}
                </>
              )}
              {tc.error && <div className="text-red-700 font-medium">{tc.error}</div>}
            </div>
          ))}
        </div>
      </div>

      {/* Skills Updated */}
      {result.skills_demonstrated?.length > 0 && (
        <div>
          <h4 className="text-xs font-bold uppercase tracking-wider text-slate-500 mb-2">Skill Profile Impact</h4>
          <div className="flex flex-wrap gap-2">
            {result.skills_demonstrated.map((sk) => (
              <Badge key={sk.skill_name} variant={sk.validated ? 'Assessment-validated' : 'Student-confirmed'}>
                {sk.skill_name} · {sk.proficiency} {sk.validated ? '(Assessment-validated)' : '(Not Yet Validated)'}
              </Badge>
            ))}
          </div>
        </div>
      )}

      {/* AI / Qualitative Code & Problem-Solving Feedback */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-xs">
        <div className="rounded-lg bg-slate-50 border border-slate-200 p-4 space-y-2">
          <div className="font-bold text-slate-900 flex items-center gap-1.5">
            <Cpu className="w-3.5 h-3.5 text-indigo-600" />
            Problem-Solving & Code Quality Feedback
          </div>
          <p className="text-slate-700">{aiFeedback.problem_solving_feedback}</p>
          <p className="text-slate-600">{aiFeedback.code_quality_feedback}</p>
          {aiFeedback.readability_notes && (
            <p className="text-slate-600"><strong>Readability:</strong> {aiFeedback.readability_notes}</p>
          )}
          {aiFeedback.time_complexity && (
            <p className="text-indigo-700 font-medium">
              <strong>Time:</strong> {aiFeedback.time_complexity} · <strong>Space:</strong> {aiFeedback.space_complexity}
            </p>
          )}
          {aiFeedback.edge_case_handling && (
            <p className="text-slate-600"><strong>Edge Cases:</strong> {aiFeedback.edge_case_handling}</p>
          )}
        </div>

        <div className="rounded-lg bg-slate-50 border border-slate-200 p-4 space-y-3">
          <div>
            <div className="font-bold text-emerald-900 mb-1">Strengths</div>
            <ul className="list-disc list-inside text-slate-700 space-y-1">
              {(aiFeedback.strengths || []).map((s, i) => (
                <li key={i}>{s}</li>
              ))}
            </ul>
          </div>
          <div>
            <div className="font-bold text-amber-900 mb-1">Areas to Improve</div>
            {aiFeedback.improvements?.length ? (
              <ul className="list-disc list-inside text-slate-700 space-y-1">
                {aiFeedback.improvements.map((imp, i) => (
                  <li key={i}>{imp}</li>
                ))}
              </ul>
            ) : (
              <p className="text-slate-600">Clean implementation; consider testing additional boundary inputs.</p>
            )}
          </div>
        </div>
      </div>

      {aiFeedback.suggested_concepts?.length > 0 && (
        <div>
          <h4 className="text-xs font-bold uppercase tracking-wider text-slate-500 mb-2">Suggested Concepts to Learn</h4>
          <div className="flex flex-wrap gap-1.5">
            {aiFeedback.suggested_concepts.map((c) => (
              <span key={c} className="rounded-full bg-indigo-50 border border-indigo-200 px-2.5 py-0.5 text-xs text-indigo-800">
                {c}
              </span>
            ))}
          </div>
        </div>
      )}

      {result.suggested_next_challenges?.length > 0 && onSelectChallenge && (
        <div className="pt-2 border-t border-slate-100">
          <h4 className="text-xs font-bold uppercase tracking-wider text-slate-500 mb-2">Recommended Next Coding Challenge</h4>
          <div className="flex flex-wrap gap-2">
            {result.suggested_next_challenges.map((ch) => (
              <button
                key={ch.id}
                type="button"
                onClick={() => onSelectChallenge(ch.id)}
                className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-xs font-medium text-navy-700 hover:border-indigo-300"
              >
                <Code2 className="w-3.5 h-3.5 text-indigo-600" />
                {ch.title} ({ch.difficulty})
                <ArrowRight className="w-3 h-3" />
              </button>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
