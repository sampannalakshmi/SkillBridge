const API_BASE = (import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000').replace(/\/$/, '');

const TOKEN_KEY = 'skillbridge_token';

export function getStoredToken() {
  return localStorage.getItem(TOKEN_KEY);
}

export function setStoredToken(token) {
  if (token) {
    localStorage.setItem(TOKEN_KEY, token);
  } else {
    localStorage.removeItem(TOKEN_KEY);
  }
}

async function request(path, options = {}) {
  const token = getStoredToken();
  const headers = {
    'Content-Type': 'application/json',
    ...(options.headers || {}),
  };
  if (token) {
    headers.Authorization = `Bearer ${token}`;
  }

  const res = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers,
  });

  const text = await res.text();
  let data = null;
  try {
    data = text ? JSON.parse(text) : null;
  } catch {
    data = { detail: text };
  }

  if (!res.ok) {
    const err = new Error(data?.detail || `Request failed (${res.status})`);
    err.status = res.status;
    throw err;
  }
  return data;
}

export const api = {
  health: () => request('/api/health'),

  // Auth
  register: (payload) => request('/api/auth/register', { method: 'POST', body: JSON.stringify(payload) }),
  login: (payload) => request('/api/auth/login', { method: 'POST', body: JSON.stringify(payload) }),
  me: () => request('/api/auth/me'),
  updateMe: (payload) => request('/api/auth/me', { method: 'PUT', body: JSON.stringify(payload) }),

  // AI Skill Discovery Chat
  chatStart: (title) => request('/api/chat/start', { method: 'POST', body: JSON.stringify({ title }) }),
  chatMessage: (conversation_id, message) =>
    request('/api/chat/message', { method: 'POST', body: JSON.stringify({ conversation_id, message }) }),
  chatHistory: (conversation_id) =>
    request(`/api/chat/history${conversation_id ? `?conversation_id=${encodeURIComponent(conversation_id)}` : ''}`),
  generateSkillProfile: (conversation_id, save_to_profile = true) =>
    request('/api/chat/generate-profile', { method: 'POST', body: JSON.stringify({ conversation_id, save_to_profile }) }),

  // Skills
  getSkillCatalog: () => request('/api/skills/catalog'),
  getSkillProfile: () => request('/api/skills/profile'),
  getClaimedSkills: () => request('/api/skills/claimed'),
  claimSkill: (payload) => request('/api/skills/claim', { method: 'POST', body: JSON.stringify(payload) }),
  deleteClaimedSkill: (id) => request(`/api/skills/claimed/${id}`, { method: 'DELETE' }),
  addSkill: (payload) => request('/api/skills', { method: 'POST', body: JSON.stringify(payload) }),
  updateSkill: (id, payload) => request(`/api/skills/${id}`, { method: 'PUT', body: JSON.stringify(payload) }),
  deleteSkill: (id) => request(`/api/skills/${id}`, { method: 'DELETE' }),

  // 15-Question Adaptive Skill Verification Tests
  startSkillVerificationTest: (payload) =>
    request('/api/assessments/skill-test/start', { method: 'POST', body: JSON.stringify(payload) }),
  submitSkillVerificationTest: (payload) =>
    request('/api/assessments/skill-test/submit', { method: 'POST', body: JSON.stringify(payload) }),
  listSkillVerificationAttempts: (skillName) =>
    request(`/api/assessments/skill-test/attempts${skillName ? `?skill_name=${encodeURIComponent(skillName)}` : ''}`),
  getSkillVerificationAttempt: (attemptId) =>
    request(`/api/assessments/skill-test/attempts/${attemptId}`),

  // Assessments (Legacy Quiz + Upgraded Coding / Communication / Voice / Unified Results)
  getAvailableAssessments: () => request('/api/assessments/available'),
  startAssessment: (payload) => request('/api/assessments/start', { method: 'POST', body: JSON.stringify(payload) }),
  submitAssessment: (payload) => request('/api/assessments/submit', { method: 'POST', body: JSON.stringify(payload) }),
  getAssessmentHistory: () => request('/api/assessments/history'),

  getAssessmentCategories: () => request('/api/assessments/categories'),
  getCodingQuestions: (filters = {}) => {
    const params = new URLSearchParams();
    Object.entries(filters).forEach(([k, v]) => {
      if (v && v !== 'All') params.set(k, v);
    });
    const qs = params.toString();
    return request(`/api/assessments/coding/questions${qs ? `?${qs}` : ''}`);
  },
  getCodingQuestionDetail: (id) => request(`/api/assessments/coding/questions/${id}`),
  runCodingSample: (payload) => request('/api/assessments/coding/run', { method: 'POST', body: JSON.stringify(payload) }),
  submitCodingSolution: (payload) => request('/api/assessments/coding/submit', { method: 'POST', body: JSON.stringify(payload) }),
  getCodingResult: (id) => request(`/api/assessments/coding/results/${id}`),

  getCommunicationQuestions: (assessmentType) =>
    request(`/api/assessments/communication/questions${assessmentType && assessmentType !== 'all' ? `?assessment_type=${encodeURIComponent(assessmentType)}` : ''}`),
  submitCommunicationResponse: (payload) =>
    request('/api/assessments/communication/submit', { method: 'POST', body: JSON.stringify(payload) }),

  getVoiceQuestions: (category) =>
    request(`/api/assessments/voice/questions${category && category !== 'all' ? `?category=${encodeURIComponent(category)}` : ''}`),
  submitVoiceTranscript: (payload) =>
    request('/api/assessments/voice/submit', { method: 'POST', body: JSON.stringify(payload) }),
  deleteAssessmentAttempt: (id) => request(`/api/assessments/attempts/${id}`, { method: 'DELETE' }),

  getUnifiedResults: () => request('/api/assessments/unified-results'),
  getSkillPerformance: () => request('/api/assessments/skill-performance'),

  // Career Roles
  getCareerRecommendations: () => request('/api/careers/recommendations'),
  selectCareerRole: (role_id) => request('/api/careers/select', { method: 'POST', body: JSON.stringify({ role_id }) }),

  // Roadmaps
  generateRoadmap: (role_id) => request('/api/roadmaps/generate', { method: 'POST', body: JSON.stringify({ role_id }) }),
  getCurrentRoadmap: () => request('/api/roadmaps/current'),
  updateRoadmapProgress: (module_id, is_completed) =>
    request('/api/roadmaps/progress', { method: 'PUT', body: JSON.stringify({ module_id, is_completed }) }),

  // Projects
  getProjects: () => request('/api/projects'),
  completeProject: (payload) => request('/api/projects/complete', { method: 'POST', body: JSON.stringify(payload) }),

  // Progress & Dashboard
  getProgress: () => {
    const tzOffsetMinutes = -new Date().getTimezoneOffset();
    return request(`/api/progress?tz_offset=${encodeURIComponent(tzOffsetMinutes)}`);
  },

  // Opportunities
  getOpportunities: (filters = {}) => {
    const params = new URLSearchParams();
    Object.entries(filters).forEach(([k, v]) => {
      if (v && v !== 'All') params.set(k, v);
    });
    const qs = params.toString();
    return request(`/api/opportunities${qs ? `?${qs}` : ''}`);
  },

  // Admin
  adminOverview: () => request('/api/admin/overview'),
  adminAssessmentStats: () => request('/api/admin/assessment-stats'),
  adminCreateSkill: (payload) => request('/api/admin/skills', { method: 'POST', body: JSON.stringify(payload) }),
  adminDeleteSkill: (id) => request(`/api/admin/skills/${id}`, { method: 'DELETE' }),
  adminCreateRole: (payload) => request('/api/admin/roles', { method: 'POST', body: JSON.stringify(payload) }),
  adminDeleteRole: (id) => request(`/api/admin/roles/${id}`, { method: 'DELETE' }),
  adminUpsertRoleSkill: (payload) => request('/api/admin/role-skills', { method: 'POST', body: JSON.stringify(payload) }),
  adminDeleteRoleSkill: (id) => request(`/api/admin/role-skills/${id}`, { method: 'DELETE' }),
  adminCreateQuestion: (payload) => request('/api/admin/questions', { method: 'POST', body: JSON.stringify(payload) }),
  adminDeleteQuestion: (id) => request(`/api/admin/questions/${id}`, { method: 'DELETE' }),
  adminCreateCodingQuestion: (payload) => request('/api/admin/coding-questions', { method: 'POST', body: JSON.stringify(payload) }),
  adminUpdateCodingQuestion: (id, payload) => request(`/api/admin/coding-questions/${id}`, { method: 'PUT', body: JSON.stringify(payload) }),
  adminDeleteCodingQuestion: (id) => request(`/api/admin/coding-questions/${id}`, { method: 'DELETE' }),
  adminAddCodingTestCase: (qId, payload) => request(`/api/admin/coding-questions/${qId}/test-cases`, { method: 'POST', body: JSON.stringify(qId ? payload : payload) }),
  adminDeleteCodingTestCase: (tcId) => request(`/api/admin/coding-test-cases/${tcId}`, { method: 'DELETE' }),
  adminCreateCommunicationQuestion: (payload) => request('/api/admin/communication-questions', { method: 'POST', body: JSON.stringify(payload) }),
  adminDeleteCommunicationQuestion: (id) => request(`/api/admin/communication-questions/${id}`, { method: 'DELETE' }),
  adminCreateVoiceQuestion: (payload) => request('/api/admin/voice-questions', { method: 'POST', body: JSON.stringify(payload) }),
  adminDeleteVoiceQuestion: (id) => request(`/api/admin/voice-questions/${id}`, { method: 'DELETE' }),
  adminCreateResource: (payload) => request('/api/admin/resources', { method: 'POST', body: JSON.stringify(payload) }),
  adminDeleteResource: (id) => request(`/api/admin/resources/${id}`, { method: 'DELETE' }),
  adminCreateProject: (payload) => request('/api/admin/projects', { method: 'POST', body: JSON.stringify(payload) }),
  adminDeleteProject: (id) => request(`/api/admin/projects/${id}`, { method: 'DELETE' }),
  adminCreateOpportunity: (payload) => request('/api/admin/opportunities', { method: 'POST', body: JSON.stringify(payload) }),
  adminDeleteOpportunity: (id) => request(`/api/admin/opportunities/${id}`, { method: 'DELETE' }),
  adminTriggerJobSync: () => request('/api/admin/opportunities/sync', { method: 'POST' }),
  adminGetJobSyncLogs: () => request('/api/admin/opportunities/sync-logs'),
};
