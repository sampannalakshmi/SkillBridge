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
    '/assessment/skill-test',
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

test('DiscoveryPage generates claimed skills with direct skill verification test buttons', () => {
  const discSrc = readSrc('pages/DiscoveryPage.jsx');
  assert.ok(discSrc.includes('Identified Claimed Skills (Verification Required)'));
  assert.ok(discSrc.includes('/assessment/skill-test?skill='));
  assert.ok(discSrc.includes('Take ${name} Assessment'));
});

test('SkillVerificationTestPage, SkillsPage, and CareerRolesPage implement standardized 15-question 75% verification flow without proficiency selector', () => {
  const svSrc = readSrc('pages/SkillVerificationTestPage.jsx');
  assert.ok(!svSrc.includes('Your Stated Proficiency'));
  assert.ok(!svSrc.includes('statedProficiency'));
  assert.ok(svSrc.includes('Standardized Skill Verification Test'));
  assert.ok(svSrc.includes('Every student attempts the same assessment standard.'));
  assert.ok(svSrc.includes('15 questions total.'));
  assert.ok(svSrc.includes('5 Basic questions.'));
  assert.ok(svSrc.includes('5 Intermediate questions.'));
  assert.ok(svSrc.includes('5 Advanced questions.'));
  assert.ok(svSrc.includes('75% minimum passing score.'));
  assert.ok(svSrc.includes('AI-generated unique questions.'));
  assert.ok(svSrc.includes('Retake'));

  const skSrc = readSrc('pages/SkillsPage.jsx');
  assert.ok(skSrc.includes('Claimed Skills — Pending Verification'));
  assert.ok(skSrc.includes('Verification Status') || skSrc.includes('Verified (75%+ Test Pass)'));

  const crSrc = readSrc('pages/CareerRolesPage.jsx');
  assert.ok(crSrc.includes('Claimed but Unverified'));
  assert.ok(crSrc.includes('Verified Skills'));
});

test('DashboardPage renders two strictly independent streak cards without any Overall/Combined streak', () => {
  const dashSrc = readSrc('pages/DashboardPage.jsx');
  assert.ok(dashSrc.includes('Skill Assessment Streak'));
  assert.ok(dashSrc.includes('Current Assessment Streak'));
  assert.ok(dashSrc.includes('Longest Assessment Streak'));
  assert.ok(dashSrc.includes('Weekly Assessment Activity Calendar'));

  assert.ok(dashSrc.includes('Project Submission Streak'));
  assert.ok(dashSrc.includes('Current Project Streak'));
  assert.ok(dashSrc.includes('Longest Project Streak'));
  assert.ok(dashSrc.includes('Weekly Project Activity Calendar'));

  assert.ok(!dashSrc.toLowerCase().includes('overall learning streak'));
  assert.ok(!dashSrc.toLowerCase().includes('combined streak'));
});
