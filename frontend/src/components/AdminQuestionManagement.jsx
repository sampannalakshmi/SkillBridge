import React, { useEffect, useState } from 'react';
import { AlertCircle, BarChart3, Code2, MessageSquare, Mic, Plus, Trash2 } from 'lucide-react';
import Badge from './Badge';
import { api } from '../services/api';

export default function AdminQuestionManagement({ onChanged, forcedSection = null }) {
  const [section, setSection] = useState(forcedSection || 'coding');
  const [stats, setStats] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    if (forcedSection) setSection(forcedSection);
  }, [forcedSection]);

  // Coding Question Form (create / edit)
  const [editingId, setEditingId] = useState(null);
  const [codingForm, setCodingForm] = useState({
    title: '',
    category: 'Basic programming',
    difficulty: 'Beginner',
    language_tags_text: 'Python, JavaScript, Java',
    problem_statement: '',
    scenario: '',
    requirements: '',
    input_format: '',
    output_format: '',
    constraints: '',
    expected_concepts_text: 'Loops, Conditionals',
    skills_evaluated_text: 'Problem Solving & Communication',
    scoring_criteria: '',
    reference_solution_python: '',
    admin_notes: '',
    sample_input: '',
    sample_output: '',
    hidden_input: '',
    hidden_output: '',
  });

  // Communication Question Form
  const [commForm, setCommForm] = useState({
    assessment_type: 'written',
    title: '',
    prompt: '',
    scenario_context: '',
    difficulty: 'Beginner',
    rubric: '',
    sample_improved_response: '',
  });

  // Voice Question Form
  const [voiceForm, setVoiceForm] = useState({
    category: 'Self Introduction',
    title: '',
    prompt: '',
    instructions: 'Speak clearly at a steady pace. Review and edit your transcript before submitting.',
    difficulty: 'Beginner',
    rubric: '',
    sample_improved_response: '',
    next_practice_prompt: '',
  });

  // Add extra test case to existing coding question
  const [tcForm, setTcForm] = useState({ question_id: '', input_data: '', expected_output: '', is_hidden: true, explanation: '' });

  const loadStats = async () => {
    setLoading(true);
    setError('');
    try {
      const data = await api.adminAssessmentStats();
      setStats(data);
      if (data.coding_questions?.length && !tcForm.question_id) {
        setTcForm((p) => ({ ...p, question_id: data.coding_questions[0].id }));
      }
    } catch (err) {
      setError(err.message || 'Unable to load assessment statistics.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadStats();
  }, []);

  const handleSaveCoding = async (e) => {
    e.preventDefault();
    setError('');
    const testCases = [];
    if (codingForm.sample_input || codingForm.sample_output) {
      testCases.push({
        input_data: codingForm.sample_input,
        expected_output: codingForm.sample_output,
        is_hidden: false,
        explanation: 'Visible sample test case',
        weight: 1,
      });
    }
    if (codingForm.hidden_input || codingForm.hidden_output) {
      testCases.push({
        input_data: codingForm.hidden_input,
        expected_output: codingForm.hidden_output,
        is_hidden: true,
        explanation: 'Hidden evaluation test case',
        weight: 2,
      });
    }

    const langTags = codingForm.language_tags_text.split(',').map((s) => s.trim()).filter(Boolean);
    const emptyStarters = {};
    for (const lang of langTags) {
      emptyStarters[lang] = lang === 'Python' ? '# Write your Python solution here\n' : `// Write your ${lang} solution here\n`;
    }

    const payload = {
      title: codingForm.title,
      category: codingForm.category,
      difficulty: codingForm.difficulty,
      language_tags: langTags,
      problem_statement: codingForm.problem_statement,
      scenario: codingForm.scenario,
      requirements: codingForm.requirements,
      input_format: codingForm.input_format,
      output_format: codingForm.output_format,
      constraints: codingForm.constraints,
      expected_concepts: codingForm.expected_concepts_text.split(',').map((s) => s.trim()).filter(Boolean),
      skills_evaluated: codingForm.skills_evaluated_text.split(',').map((s) => s.trim()).filter(Boolean),
      scoring_criteria: codingForm.scoring_criteria,
      sample_inputs: codingForm.sample_input ? [codingForm.sample_input] : [],
      sample_outputs: codingForm.sample_output ? [codingForm.sample_output] : [],
      starter_code: emptyStarters,
      reference_solutions: codingForm.reference_solution_python ? { Python: codingForm.reference_solution_python } : {},
      admin_notes: codingForm.admin_notes,
      test_cases: testCases,
    };

    try {
      if (editingId) {
        await api.adminUpdateCodingQuestion(editingId, payload);
      } else {
        await api.adminCreateCodingQuestion(payload);
      }
      setEditingId(null);
      setCodingForm({
        title: '',
        category: 'Basic programming',
        difficulty: 'Beginner',
        language_tags_text: 'Python, JavaScript, Java',
        problem_statement: '',
        scenario: '',
        requirements: '',
        input_format: '',
        output_format: '',
        constraints: '',
        expected_concepts_text: 'Loops, Conditionals',
        skills_evaluated_text: 'Problem Solving & Communication',
        scoring_criteria: '',
        reference_solution_python: '',
        admin_notes: '',
        sample_input: '',
        sample_output: '',
        hidden_input: '',
        hidden_output: '',
      });
      await loadStats();
      onChanged?.();
    } catch (err) {
      setError(err.message || 'Failed to save coding question.');
    }
  };

  const startEditCoding = (cq) => {
    setEditingId(cq.id);
    setCodingForm({
      title: cq.title,
      category: cq.category,
      difficulty: cq.difficulty,
      language_tags_text: (cq.language_tags || []).join(', '),
      problem_statement: cq.problem_statement,
      scenario: cq.scenario || '',
      requirements: cq.requirements || '',
      input_format: cq.input_format || '',
      output_format: cq.output_format || '',
      constraints: cq.constraints || '',
      expected_concepts_text: (cq.expected_concepts || []).join(', '),
      skills_evaluated_text: (cq.skills_evaluated || []).join(', '),
      scoring_criteria: cq.scoring_criteria || '',
      reference_solution_python: (cq.reference_solutions || {}).Python || '',
      admin_notes: cq.admin_notes || '',
      sample_input: (cq.sample_inputs || [])[0] || '',
      sample_output: (cq.sample_outputs || [])[0] || '',
      hidden_input: '',
      hidden_output: '',
    });
  };

  if (loading) {
    return <div className="card-surface p-8 text-sm text-slate-500">Loading assessment management...</div>;
  }

  return (
    <div className="space-y-6">
      {error && (
        <div className="rounded-lg bg-red-50 border border-red-200 p-3 text-sm text-red-700 flex items-center gap-2">
          <AlertCircle className="w-4 h-4 shrink-0" />
          {error}
        </div>
      )}

      {/* Sub-navigation (shown only when not locked to a dedicated route) */}
      {!forcedSection && (
        <div className="flex flex-wrap gap-2">
          {[
            { id: 'coding', label: 'Coding Challenges & Test Cases', icon: Code2 },
            { id: 'communication', label: 'Communication Prompts', icon: MessageSquare },
            { id: 'voice', label: 'Voice Prompts', icon: Mic },
            { id: 'stats', label: 'Assessment Statistics', icon: BarChart3 },
          ].map((item) => {
            const Icon = item.icon;
            return (
              <button
                key={item.id}
                type="button"
                onClick={() => setSection(item.id)}
                className={`inline-flex items-center gap-1.5 px-3 py-2 rounded-lg text-xs font-semibold ${
                  section === item.id
                    ? 'bg-indigo-600 text-white'
                    : 'bg-white border border-slate-200 text-slate-700 hover:bg-slate-50'
                }`}
              >
                <Icon className="w-3.5 h-3.5" />
                {item.label}
              </button>
            );
          })}
        </div>
      )}

      {section === 'coding' && (
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
          <div className="lg:col-span-5 space-y-4">
            <form onSubmit={handleSaveCoding} className="card-surface p-5 space-y-3">
              <div className="flex items-center justify-between">
                <h3 className="font-bold text-sm text-slate-900">
                  {editingId ? 'Edit Coding Challenge' : 'Add Coding Challenge'}
                </h3>
                {editingId && (
                  <button type="button" onClick={() => setEditingId(null)} className="text-xs text-slate-500 underline">
                    Cancel Edit
                  </button>
                )}
              </div>
              <input required className="input-field" placeholder="Challenge Title" value={codingForm.title} onChange={(e) => setCodingForm((p) => ({ ...p, title: e.target.value }))} />
              <div className="grid grid-cols-2 gap-2">
                <input required className="input-field" placeholder="Category" value={codingForm.category} onChange={(e) => setCodingForm((p) => ({ ...p, category: e.target.value }))} />
                <select className="input-field" value={codingForm.difficulty} onChange={(e) => setCodingForm((p) => ({ ...p, difficulty: e.target.value }))}>
                  <option value="Beginner">Beginner</option>
                  <option value="Intermediate">Intermediate</option>
                  <option value="Advanced">Advanced</option>
                </select>
              </div>
              <input className="input-field" placeholder="Language tags (comma separated)" value={codingForm.language_tags_text} onChange={(e) => setCodingForm((p) => ({ ...p, language_tags_text: e.target.value }))} />
              <textarea required rows={3} className="input-field" placeholder="Problem statement" value={codingForm.problem_statement} onChange={(e) => setCodingForm((p) => ({ ...p, problem_statement: e.target.value }))} />
              <input className="input-field" placeholder="Scenario" value={codingForm.scenario} onChange={(e) => setCodingForm((p) => ({ ...p, scenario: e.target.value }))} />
              <input className="input-field" placeholder="Requirements" value={codingForm.requirements} onChange={(e) => setCodingForm((p) => ({ ...p, requirements: e.target.value }))} />
              <input className="input-field" placeholder="Skills evaluated (comma separated)" value={codingForm.skills_evaluated_text} onChange={(e) => setCodingForm((p) => ({ ...p, skills_evaluated_text: e.target.value }))} />
              <textarea rows={2} className="input-field" placeholder="Scoring criteria (admin/AI only — never sent to students)" value={codingForm.scoring_criteria} onChange={(e) => setCodingForm((p) => ({ ...p, scoring_criteria: e.target.value }))} />
              <textarea rows={3} className="input-field font-mono text-xs" placeholder="Official Python reference solution (admin/backend only)" value={codingForm.reference_solution_python} onChange={(e) => setCodingForm((p) => ({ ...p, reference_solution_python: e.target.value }))} />
              <input className="input-field" placeholder="Admin evaluation notes (private)" value={codingForm.admin_notes} onChange={(e) => setCodingForm((p) => ({ ...p, admin_notes: e.target.value }))} />
              {!editingId && (
                <div className="grid grid-cols-2 gap-2">
                  <input className="input-field" placeholder="Sample input" value={codingForm.sample_input} onChange={(e) => setCodingForm((p) => ({ ...p, sample_input: e.target.value }))} />
                  <input className="input-field" placeholder="Sample output" value={codingForm.sample_output} onChange={(e) => setCodingForm((p) => ({ ...p, sample_output: e.target.value }))} />
                  <input className="input-field" placeholder="Hidden test input" value={codingForm.hidden_input} onChange={(e) => setCodingForm((p) => ({ ...p, hidden_input: e.target.value }))} />
                  <input className="input-field" placeholder="Hidden test output" value={codingForm.hidden_output} onChange={(e) => setCodingForm((p) => ({ ...p, hidden_output: e.target.value }))} />
                </div>
              )}
              <button type="submit" className="btn-primary w-full text-xs">
                <Plus className="w-4 h-4" />
                {editingId ? 'Update Coding Challenge' : 'Create Coding Challenge'}
              </button>
            </form>

            <form
              onSubmit={async (e) => {
                e.preventDefault();
                if (!tcForm.question_id) return;
                await api.adminAddCodingTestCase(tcForm.question_id, {
                  input_data: tcForm.input_data,
                  expected_output: tcForm.expected_output,
                  is_hidden: tcForm.is_hidden,
                  explanation: tcForm.explanation,
                  weight: 1,
                });
                setTcForm((p) => ({ ...p, input_data: '', expected_output: '', explanation: '' }));
                await loadStats();
              }}
              className="card-surface p-5 space-y-3"
            >
              <h3 className="font-bold text-sm text-slate-900">Add Test Case to Existing Challenge</h3>
              <select className="input-field" value={tcForm.question_id} onChange={(e) => setTcForm((p) => ({ ...p, question_id: e.target.value }))}>
                {(stats?.coding_questions || []).map((cq) => (
                  <option key={cq.id} value={cq.id}>{cq.title}</option>
                ))}
              </select>
              <input required className="input-field" placeholder="Input data" value={tcForm.input_data} onChange={(e) => setTcForm((p) => ({ ...p, input_data: e.target.value }))} />
              <input required className="input-field" placeholder="Expected output" value={tcForm.expected_output} onChange={(e) => setTcForm((p) => ({ ...p, expected_output: e.target.value }))} />
              <label className="flex items-center gap-2 text-xs text-slate-700">
                <input type="checkbox" checked={tcForm.is_hidden} onChange={(e) => setTcForm((p) => ({ ...p, is_hidden: e.target.checked }))} />
                Hidden test case (only used on final submission)
              </label>
              <button type="submit" className="btn-secondary w-full text-xs">
                <Plus className="w-4 h-4" />
                Add Test Case
              </button>
            </form>
          </div>

          <div className="lg:col-span-7 space-y-3">
            {(stats?.coding_questions || []).map((cq) => (
              <div key={cq.id} className="card-surface p-5 space-y-2.5">
                <div className="flex items-start justify-between gap-3">
                  <div>
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="font-bold text-slate-900">{cq.title}</span>
                      <Badge variant={cq.difficulty}>{cq.difficulty}</Badge>
                      <span className="text-xs text-indigo-600">{cq.category}</span>
                    </div>
                    <p className="text-xs text-slate-600 mt-1">{cq.problem_statement}</p>
                  </div>
                  <div className="flex gap-1.5 shrink-0">
                    <button type="button" onClick={() => startEditCoding(cq)} className="btn-secondary py-1 px-2.5 text-xs">
                      Edit
                    </button>
                    <button
                      type="button"
                      onClick={async () => {
                        await api.adminDeleteCodingQuestion(cq.id);
                        await loadStats();
                        onChanged?.();
                      }}
                      className="p-1.5 text-red-600 hover:bg-red-50 rounded-lg"
                    >
                      <Trash2 className="w-4 h-4" />
                    </button>
                  </div>
                </div>
                <div className="flex flex-wrap gap-1.5 text-xs">
                  {(cq.test_cases || []).map((tc, i) => (
                    <span key={tc.id} className="inline-flex items-center gap-1 rounded bg-slate-100 px-2 py-0.5 text-slate-700">
                      Test #{i + 1} ({tc.is_hidden ? 'Hidden' : 'Sample'})
                      <button
                        type="button"
                        onClick={async () => {
                          await api.adminDeleteCodingTestCase(tc.id);
                          await loadStats();
                        }}
                        className="text-red-500 ml-1"
                      >
                        ×
                      </button>
                    </span>
                  ))}
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {section === 'communication' && (
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
          <form
            onSubmit={async (e) => {
              e.preventDefault();
              await api.adminCreateCommunicationQuestion(commForm);
              setCommForm({
                assessment_type: 'written',
                title: '',
                prompt: '',
                scenario_context: '',
                difficulty: 'Beginner',
                rubric: '',
                sample_improved_response: '',
              });
              await loadStats();
              onChanged?.();
            }}
            className="lg:col-span-5 card-surface p-5 space-y-3 h-fit"
          >
            <h3 className="font-bold text-sm text-slate-900">Create Communication Question</h3>
            <div className="grid grid-cols-2 gap-2">
              <select className="input-field" value={commForm.assessment_type} onChange={(e) => setCommForm((p) => ({ ...p, assessment_type: e.target.value }))}>
                <option value="written">Written</option>
                <option value="situational">Situational</option>
                <option value="technical_explanation">Technical Explanation</option>
              </select>
              <select className="input-field" value={commForm.difficulty} onChange={(e) => setCommForm((p) => ({ ...p, difficulty: e.target.value }))}>
                <option value="Beginner">Beginner</option>
                <option value="Intermediate">Intermediate</option>
                <option value="Advanced">Advanced</option>
              </select>
            </div>
            <input required className="input-field" placeholder="Task Title" value={commForm.title} onChange={(e) => setCommForm((p) => ({ ...p, title: e.target.value }))} />
            <textarea required rows={3} className="input-field" placeholder="Prompt" value={commForm.prompt} onChange={(e) => setCommForm((p) => ({ ...p, prompt: e.target.value }))} />
            <textarea rows={2} className="input-field" placeholder="Evaluation Rubric" value={commForm.rubric} onChange={(e) => setCommForm((p) => ({ ...p, rubric: e.target.value }))} />
            <textarea rows={2} className="input-field" placeholder="Sample improved response" value={commForm.sample_improved_response} onChange={(e) => setCommForm((p) => ({ ...p, sample_improved_response: e.target.value }))} />
            <button type="submit" className="btn-primary w-full text-xs"><Plus className="w-4 h-4" />Add Communication Task</button>
          </form>

          <div className="lg:col-span-7 card-surface divide-y divide-slate-100">
            {(stats?.communication_questions || []).map((q) => (
              <div key={q.id} className="p-4 flex items-start justify-between gap-3">
                <div>
                  <div className="text-xs font-bold text-indigo-700 uppercase">{q.assessment_type.replace('_', ' ')} · {q.difficulty}</div>
                  <div className="font-semibold text-sm text-slate-900">{q.title}</div>
                  <div className="text-xs text-slate-600 mt-0.5">{q.prompt}</div>
                </div>
                <button
                  type="button"
                  onClick={async () => {
                    await api.adminDeleteCommunicationQuestion(q.id);
                    await loadStats();
                    onChanged?.();
                  }}
                  className="p-1.5 text-red-600 hover:bg-red-50 rounded-lg"
                >
                  <Trash2 className="w-4 h-4" />
                </button>
              </div>
            ))}
          </div>
        </div>
      )}

      {section === 'voice' && (
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
          <form
            onSubmit={async (e) => {
              e.preventDefault();
              await api.adminCreateVoiceQuestion(voiceForm);
              setVoiceForm({
                category: 'Self Introduction',
                title: '',
                prompt: '',
                instructions: 'Speak clearly at a steady pace. Review and edit your transcript before submitting.',
                difficulty: 'Beginner',
                rubric: '',
                sample_improved_response: '',
                next_practice_prompt: '',
              });
              await loadStats();
              onChanged?.();
            }}
            className="lg:col-span-5 card-surface p-5 space-y-3 h-fit"
          >
            <h3 className="font-bold text-sm text-slate-900">Create Voice Prompt</h3>
            <div className="grid grid-cols-2 gap-2">
              <select className="input-field" value={voiceForm.category} onChange={(e) => setVoiceForm((p) => ({ ...p, category: e.target.value }))}>
                <option value="Self Introduction">Self Introduction</option>
                <option value="Interview Practice">Interview Practice</option>
                <option value="Technical Speaking">Technical Speaking</option>
                <option value="Workplace Communication">Workplace Communication</option>
              </select>
              <select className="input-field" value={voiceForm.difficulty} onChange={(e) => setVoiceForm((p) => ({ ...p, difficulty: e.target.value }))}>
                <option value="Beginner">Beginner</option>
                <option value="Intermediate">Intermediate</option>
                <option value="Advanced">Advanced</option>
              </select>
            </div>
            <input required className="input-field" placeholder="Prompt Title" value={voiceForm.title} onChange={(e) => setVoiceForm((p) => ({ ...p, title: e.target.value }))} />
            <textarea required rows={3} className="input-field" placeholder="Speaking prompt" value={voiceForm.prompt} onChange={(e) => setVoiceForm((p) => ({ ...p, prompt: e.target.value }))} />
            <textarea rows={2} className="input-field" placeholder="Evaluation rubric" value={voiceForm.rubric} onChange={(e) => setVoiceForm((p) => ({ ...p, rubric: e.target.value }))} />
            <textarea rows={2} className="input-field" placeholder="Example improved answer" value={voiceForm.sample_improved_response} onChange={(e) => setVoiceForm((p) => ({ ...p, sample_improved_response: e.target.value }))} />
            <button type="submit" className="btn-primary w-full text-xs"><Plus className="w-4 h-4" />Add Voice Prompt</button>
          </form>

          <div className="lg:col-span-7 card-surface divide-y divide-slate-100">
            {(stats?.voice_questions || []).map((q) => (
              <div key={q.id} className="p-4 flex items-start justify-between gap-3">
                <div>
                  <div className="text-xs font-bold text-indigo-700 uppercase">{q.category} · {q.difficulty}</div>
                  <div className="font-semibold text-sm text-slate-900">{q.title}</div>
                  <div className="text-xs text-slate-600 mt-0.5">{q.prompt}</div>
                </div>
                <button
                  type="button"
                  onClick={async () => {
                    await api.adminDeleteVoiceQuestion(q.id);
                    await loadStats();
                    onChanged?.();
                  }}
                  className="p-1.5 text-red-600 hover:bg-red-50 rounded-lg"
                >
                  <Trash2 className="w-4 h-4" />
                </button>
              </div>
            ))}
          </div>
        </div>
      )}

      {section === 'stats' && (
        <div className="space-y-5">
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
            {(stats?.category_stats || []).map((cs) => (
              <div key={cs.category} className="card-surface p-5">
                <div className="text-xs font-bold uppercase text-slate-500">{cs.category.replace('_', ' ')}</div>
                <div className="mt-2 text-2xl font-bold text-slate-900">{cs.avg_score}% avg</div>
                <div className="text-xs text-slate-500 mt-1">{cs.attempts} student attempt(s)</div>
              </div>
            ))}
            {(!stats?.category_stats || stats.category_stats.length === 0) && (
              <div className="card-surface p-6 text-sm text-slate-500 sm:col-span-3">
                No student attempts recorded across Coding, Written Communication, or Voice assessments yet.
              </div>
            )}
          </div>

          {stats?.question_performance?.length > 0 && (
            <div className="card-surface overflow-hidden">
              <div className="px-5 py-3.5 bg-slate-50 border-b border-slate-200 font-bold text-sm text-slate-900">
                Question Performance Breakdown
              </div>
              <table className="w-full text-left text-xs sm:text-sm">
                <thead className="bg-slate-50 text-xs uppercase text-slate-500 border-b border-slate-200">
                  <tr>
                    <th className="px-5 py-3">Assessment Title</th>
                    <th className="px-5 py-3">Category</th>
                    <th className="px-5 py-3">Attempts</th>
                    <th className="px-5 py-3">Average Score</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {stats.question_performance.map((qp) => (
                    <tr key={`${qp.category}-${qp.title}`}>
                      <td className="px-5 py-3 font-medium text-slate-900">{qp.title}</td>
                      <td className="px-5 py-3 text-slate-600">{qp.category.replace('_', ' ')}</td>
                      <td className="px-5 py-3 text-slate-600">{qp.attempts}</td>
                      <td className="px-5 py-3 font-bold text-indigo-700">{qp.avg_score}%</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
