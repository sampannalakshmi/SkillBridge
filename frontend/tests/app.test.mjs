import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const srcDir = path.resolve(__dirname, '../src');

function readSrc(relPath) {
  return fs.readFileSync(path.join(srcDir, relPath), 'utf-8');
}

test('App.jsx declares all student and dedicated admin routes with role protection', () => {
  const appSource = readSrc('App.jsx');
  const expectedRoutes = [
    '/dashboard',
    '/discovery',
    '/skills',
    '/assessment',
    '/assessment/coding',
    '/assessment/communication',
    '/assessment/voice',
    '/assessment/results',
    '/career-roles',
    '/roadmap',
    '/projects',
    '/progress',
    '/opportunities',
    '/admin/dashboard',
    '/admin/students',
    '/admin/skills',
    '/admin/coding-questions',
    '/admin/communication-questions',
    '/admin/voice-questions',
    '/admin/analytics',
    '/admin/roles',
    '/admin/resources',
    '/admin/projects',
    '/admin/opportunities',
  ];
  for (const route of expectedRoutes) {
    assert.ok(appSource.includes(`path="${route}"`), `Missing route ${route} in App.jsx`);
  }
  assert.ok(appSource.includes("allowedRoles={['student']}"));
  assert.ok(appSource.includes("allowedRoles={['admin']}"));
});

test('Layout.jsx separates ADMIN_NAV and STUDENT_NAV completely', () => {
  const layoutSrc = readSrc('components/Layout.jsx');
  assert.ok(layoutSrc.includes('const STUDENT_NAV'));
  assert.ok(layoutSrc.includes('const ADMIN_NAV'));
  assert.ok(layoutSrc.includes('const navItems = isAdmin ? ADMIN_NAV : STUDENT_NAV;'));
  assert.ok(!layoutSrc.includes('[...STUDENT_NAV'));
});

test('LoginPage.jsx redirects admins to /admin/dashboard and students to /dashboard', () => {
  const loginSrc = readSrc('pages/LoginPage.jsx');
  assert.ok(loginSrc.includes("'/admin/dashboard'"));
  assert.ok(loginSrc.includes("'/dashboard'"));
});

test('api.js exposes all required assessment and admin methods', () => {
  const apiSource = readSrc('services/api.js');
  const requiredMethods = [
    'getAssessmentCategories',
    'getCodingQuestions',
    'getCodingQuestionDetail',
    'runCodingSample',
    'submitCodingSolution',
    'getCodingResult',
    'getCommunicationQuestions',
    'submitCommunicationResponse',
    'getVoiceQuestions',
    'submitVoiceTranscript',
    'deleteAssessmentAttempt',
    'getUnifiedResults',
    'getSkillPerformance',
    'adminAssessmentStats',
    'adminCreateCodingQuestion',
    'adminUpdateCodingQuestion',
    'adminDeleteCodingQuestion',
    'adminCreateCommunicationQuestion',
    'adminCreateVoiceQuestion',
  ];
  for (const fn of requiredMethods) {
    assert.ok(apiSource.includes(`${fn}:`), `Missing api.${fn}`);
  }
});

test('CodingEditor integrates @monaco-editor/react and supports required languages', () => {
  const editorSrc = readSrc('components/CodingEditor.jsx');
  assert.ok(editorSrc.includes("@monaco-editor/react"));
  for (const lang of ['Python', 'JavaScript', 'Java', 'C', 'C++']) {
    assert.ok(editorSrc.includes(lang), `Missing language ${lang}`);
  }
});

test('VoiceRecorder handles MediaRecorder, SpeechRecognition fallback, and recording deletion', () => {
  const vrSrc = readSrc('components/VoiceRecorder.jsx');
  assert.ok(vrSrc.includes('MediaRecorder'));
  assert.ok(vrSrc.includes('SpeechRecognition'));
  assert.ok(vrSrc.includes('Manual Transcript Fallback Active'));
  assert.ok(vrSrc.includes('Delete Recording & Transcript'));
});

test('AssessmentResultsPage keeps category scores separate and enforces non-hiring disclaimer', () => {
  const resSrc = readSrc('pages/AssessmentResultsPage.jsx');
  assert.ok(resSrc.includes('Coding Skills Score'));
  assert.ok(resSrc.includes('Written Communication Score'));
  assert.ok(resSrc.includes('Voice Communication Score'));
  assert.ok(resSrc.includes('score_policy_note'));
});

test('CodingResults keeps hidden test cases private and shows Demo Mode honestly', () => {
  const crSrc = readSrc('components/CodingResults.jsx');
  assert.ok(crSrc.includes('Hidden test case details are kept private.'));
  assert.ok(crSrc.includes('Demo Mode — Execution Sandbox Not Configured'));
  assert.ok(crSrc.includes('Suggested Concepts to Learn'));
});

test('OpportunitiesPage renders Live Job Vacancies, DB statistics, evidence badges, and safe Apply Now link', () => {
  const oppSrc = readSrc('pages/OpportunitiesPage.jsx');
  assert.ok(oppSrc.includes('title="Jobs & Internships"'));
  assert.ok(oppSrc.includes('Discover real job opportunities matched to your skills and career goals.'));
  assert.ok(oppSrc.includes('Total Active Vacancies'));
  assert.ok(oppSrc.includes('Matching Your Roles'));
  assert.ok(oppSrc.includes('Internships'));
  assert.ok(oppSrc.includes('Full-Time Roles'));
  assert.ok(oppSrc.includes('rel="noopener noreferrer"'));
  assert.ok(oppSrc.includes('Apply Now'));
  assert.ok(oppSrc.includes('✓ Validated'));
});

test('AdminPage exposes Live Job Providers & manual synchronization controls', () => {
  const adminSrc = readSrc('pages/AdminPage.jsx');
  assert.ok(adminSrc.includes('Live Job Providers & Daily Synchronization'));
  assert.ok(adminSrc.includes('Sync Live Vacancies Now'));
});
