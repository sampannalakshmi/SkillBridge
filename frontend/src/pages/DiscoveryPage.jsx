import React, { useEffect, useRef, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  AlertCircle,
  Bot,
  CheckCircle2,
  Plus,
  Save,
  Send,
  Sparkles,
  User,
} from 'lucide-react';
import Layout from '../components/Layout';
import Badge from '../components/Badge';
import { api } from '../services/api';

export default function DiscoveryPage() {
  const [conversations, setConversations] = useState([]);
  const [activeConv, setActiveConv] = useState(null);
  const [messages, setMessages] = useState([]);
  const [domains, setDomains] = useState([]);
  const [coveredTopics, setCoveredTopics] = useState([]);
  const [mode, setMode] = useState('demo');

  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(true);
  const [sending, setSending] = useState(false);
  const [generating, setGenerating] = useState(false);
  const [generatedProfile, setGeneratedProfile] = useState(null);
  const [error, setError] = useState('');
  const [statusNote, setStatusNote] = useState('');

  const bottomRef = useRef(null);

  const scrollToBottom = () => {
    setTimeout(() => bottomRef.current?.scrollIntoView({ behavior: 'smooth' }), 60);
  };

  const loadHistory = async (convId = null) => {
    setLoading(true);
    setError('');
    try {
      const data = await api.chatHistory(convId);
      setConversations(data.conversations || []);
      setDomains(data.domains || []);
      setMode(data.mode || 'demo');
      if (data.active_conversation) {
        setActiveConv(data.active_conversation);
        setMessages(data.messages || []);
        setCoveredTopics(data.active_conversation.covered_topics || []);
      } else {
        // Automatically start first conversation for seamless UX
        const started = await api.chatStart('Skill Discovery Session');
        setActiveConv(started.conversation);
        setConversations([started.conversation]);
        setMessages(started.messages || []);
        setCoveredTopics([]);
      }
    } catch (err) {
      setError(err.message || 'Unable to load discovery conversation.');
    } finally {
      setLoading(false);
      scrollToBottom();
    }
  };

  useEffect(() => {
    loadHistory();
  }, []);

  const handleNewConversation = async () => {
    setError('');
    setGeneratedProfile(null);
    setStatusNote('');
    try {
      const started = await api.chatStart(`Discovery Session #${conversations.length + 1}`);
      setActiveConv(started.conversation);
      setConversations((prev) => [started.conversation, ...prev]);
      setMessages(started.messages || []);
      setCoveredTopics([]);
      scrollToBottom();
    } catch (err) {
      setError(err.message || 'Failed to start new conversation.');
    }
  };

  const handleSelectConversation = async (convId) => {
    setGeneratedProfile(null);
    setStatusNote('');
    await loadHistory(convId);
  };

  const handleSend = async (e) => {
    e?.preventDefault();
    const trimmed = input.trim();
    if (!trimmed || !activeConv || sending) return;

    setError('');
    setStatusNote('');
    const optimisticMsg = {
      id: `temp-${Date.now()}`,
      sender: 'student',
      content: trimmed,
      created_at: new Date().toISOString(),
    };
    setMessages((prev) => [...prev, optimisticMsg]);
    setInput('');
    setSending(true);
    scrollToBottom();

    try {
      const res = await api.chatMessage(activeConv.id, trimmed);
      setMessages((prev) => [...prev, res.ai_message]);
      setCoveredTopics(res.covered_topics || []);
      setMode(res.mode || mode);
      scrollToBottom();
    } catch (err) {
      setError(err.message || 'Failed to send message.');
    } finally {
      setSending(false);
    }
  };

  const handleSaveProgress = () => {
    setStatusNote('Conversation progress is automatically saved in the database.');
  };

  const handleGenerateProfile = async () => {
    if (!activeConv || generating) return;
    setError('');
    setStatusNote('');
    setGenerating(true);
    try {
      const res = await api.generateSkillProfile(activeConv.id, true);
      setGeneratedProfile(res);
      setStatusNote(
        'Claimed skills identified! Complete each 15-question verification test (75% pass) to add them to My Skills & Career Recommendations.'
      );
    } catch (err) {
      setError(err.message || 'Could not generate skill profile yet.');
    } finally {
      setGenerating(false);
    }
  };

  const coveragePercent = domains.length ? Math.round((coveredTopics.length / domains.length) * 100) : 0;

  return (
    <Layout
      title="AI Skill Discovery Assistant"
      subtitle="Uncover your technical knowledge, projects, and career goals through adaptive conversation"
    >
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        {/* Left Panel: Domain Coverage & History */}
        <div className="lg:col-span-4 space-y-4">
          <div className="card-surface p-5">
            <div className="flex items-center justify-between mb-3">
              <h2 className="font-semibold text-slate-900 text-sm">Discovery Coverage</h2>
              <Badge variant={mode}>{mode === 'live' ? 'Live AI' : 'Demo AI (Simulated)'}</Badge>
            </div>
            <div className="flex items-center justify-between text-xs text-slate-600 mb-1.5">
              <span>{coveredTopics.length} of {domains.length} areas explored</span>
              <span className="font-semibold text-indigo-700">{coveragePercent}%</span>
            </div>
            <div className="w-full bg-slate-100 rounded-full h-2 mb-4">
              <div
                className="bg-indigo-600 h-2 rounded-full transition-all"
                style={{ width: `${coveragePercent}%` }}
              />
            </div>

            <div className="space-y-1.5">
              {domains.map((d) => {
                const done = coveredTopics.includes(d.key);
                return (
                  <div
                    key={d.key}
                    className={`flex items-center justify-between px-2.5 py-1.5 rounded-lg text-xs ${
                      done ? 'bg-emerald-50 text-emerald-800 font-medium' : 'bg-slate-50 text-slate-500'
                    }`}
                  >
                    <span>{d.label}</span>
                    {done && <CheckCircle2 className="w-3.5 h-3.5 text-emerald-600" />}
                  </div>
                );
              })}
            </div>
          </div>

          <div className="card-surface p-5">
            <div className="flex items-center justify-between mb-3">
              <h2 className="font-semibold text-slate-900 text-sm">Conversation History</h2>
              <button type="button" onClick={handleNewConversation} className="text-xs font-semibold text-indigo-600 hover:underline inline-flex items-center gap-1">
                <Plus className="w-3.5 h-3.5" />
                New Chat
              </button>
            </div>
            <div className="space-y-1.5 max-h-48 overflow-y-auto">
              {conversations.map((c) => (
                <button
                  key={c.id}
                  type="button"
                  onClick={() => handleSelectConversation(c.id)}
                  className={`w-full text-left px-3 py-2 rounded-lg text-xs transition-colors ${
                    activeConv?.id === c.id
                      ? 'bg-navy-50 text-navy-700 font-semibold border border-navy-100'
                      : 'hover:bg-slate-100 text-slate-600'
                  }`}
                >
                  <div className="truncate">{c.title}</div>
                  <div className="text-[11px] text-slate-400 mt-0.5">{c.turn_count || 0} replies · {c.status}</div>
                </button>
              ))}
            </div>
          </div>
        </div>

        {/* Right Panel: Interactive Chat + Generated Profile */}
        <div className="lg:col-span-8 space-y-5">
          <div className="card-surface flex flex-col h-[560px]">
            {/* Chat Header Actions */}
            <div className="px-5 py-3.5 border-b border-slate-200 flex flex-wrap items-center justify-between gap-2">
              <div className="flex items-center gap-2.5">
                <div className="w-8 h-8 rounded-lg bg-indigo-50 text-indigo-600 flex items-center justify-center">
                  <Bot className="w-4 h-4" />
                </div>
                <div>
                  <div className="text-sm font-semibold text-slate-900">SkillBridge Discovery Assistant</div>
                  <div className="text-xs text-slate-500">
                    {mode === 'live' ? 'Powered by live LLM API' : 'Demo Mode — Adaptive context-aware simulation'}
                  </div>
                </div>
              </div>

              <div className="flex items-center gap-2">
                <button type="button" onClick={handleSaveProgress} className="btn-secondary py-1.5 px-3 text-xs">
                  <Save className="w-3.5 h-3.5" />
                  Save Progress
                </button>
                <button
                  type="button"
                  onClick={handleGenerateProfile}
                  disabled={generating || messages.filter((m) => m.sender === 'student').length === 0}
                  className="btn-primary py-1.5 px-3 text-xs"
                >
                  <Sparkles className="w-3.5 h-3.5 text-cyan-300" />
                  {generating ? 'Generating...' : 'Generate Skill Profile'}
                </button>
              </div>
            </div>

            {error && (
              <div className="mx-5 mt-3 rounded-lg bg-red-50 border border-red-200 px-3 py-2 text-xs text-red-700 flex items-center gap-2">
                <AlertCircle className="w-4 h-4 shrink-0" />
                {error}
              </div>
            )}
            {statusNote && (
              <div className="mx-5 mt-3 rounded-lg bg-emerald-50 border border-emerald-200 px-3 py-2 text-xs text-emerald-800 flex items-center gap-2">
                <CheckCircle2 className="w-4 h-4 shrink-0" />
                {statusNote}
              </div>
            )}

            {/* Messages */}
            <div className="flex-1 overflow-y-auto p-5 space-y-4">
              {loading ? (
                <div className="text-sm text-slate-500">Loading conversation...</div>
              ) : (
                messages.map((msg) => {
                  const isAi = msg.sender === 'ai';
                  return (
                    <div key={msg.id} className={`flex gap-3 ${isAi ? 'justify-start' : 'justify-end'}`}>
                      {isAi && (
                        <div className="w-8 h-8 rounded-full bg-navy-700 text-white flex items-center justify-center shrink-0">
                          <Bot className="w-4 h-4 text-cyan-300" />
                        </div>
                      )}
                      <div
                        className={`max-w-[82%] rounded-2xl px-4 py-3 text-sm leading-relaxed ${
                          isAi
                            ? 'bg-slate-100 text-slate-800 rounded-tl-sm'
                            : 'bg-navy-700 text-white rounded-tr-sm'
                        }`}
                      >
                        {msg.content}
                      </div>
                      {!isAi && (
                        <div className="w-8 h-8 rounded-full bg-indigo-100 text-indigo-700 flex items-center justify-center shrink-0">
                          <User className="w-4 h-4" />
                        </div>
                      )}
                    </div>
                  );
                })
              )}

              {sending && (
                <div className="flex gap-3 items-center text-xs text-slate-500">
                  <div className="w-8 h-8 rounded-full bg-navy-700 text-white flex items-center justify-center">
                    <Bot className="w-4 h-4 text-cyan-300" />
                  </div>
                  <div className="bg-slate-100 rounded-xl px-4 py-2.5 flex items-center gap-1.5">
                    <span className="w-1.5 h-1.5 bg-slate-400 rounded-full animate-bounce" />
                    <span className="w-1.5 h-1.5 bg-slate-400 rounded-full animate-bounce [animation-delay:0.15s]" />
                    <span className="w-1.5 h-1.5 bg-slate-400 rounded-full animate-bounce [animation-delay:0.3s]" />
                  </div>
                </div>
              )}
              <div ref={bottomRef} />
            </div>

            {/* Sample quick starter chips if student hasn't replied yet */}
            {messages.filter((m) => m.sender === 'student').length === 0 && (
              <div className="px-5 pb-2 flex flex-wrap gap-2">
                {[
                  'I know Python and SQL basics',
                  'I built a weather app with React and JavaScript',
                  'I am a beginner learning HTML, CSS, and Git',
                ].map((sample) => (
                  <button
                    key={sample}
                    type="button"
                    onClick={() => setInput(sample)}
                    className="text-xs bg-slate-100 hover:bg-indigo-50 text-slate-700 hover:text-indigo-700 px-3 py-1.5 rounded-full border border-slate-200 transition-colors"
                  >
                    {sample}
                  </button>
                ))}
              </div>
            )}

            {/* Input Form */}
            <form onSubmit={handleSend} className="p-4 border-t border-slate-200 flex gap-2">
              <input
                type="text"
                className="input-field flex-1"
                placeholder="Tell me about languages, concepts, tools, or projects you've built..."
                value={input}
                onChange={(e) => setInput(e.target.value)}
                disabled={sending || loading}
              />
              <button type="submit" disabled={!input.trim() || sending} className="btn-primary px-4">
                <Send className="w-4 h-4" />
                <span className="hidden sm:inline">Send</span>
              </button>
            </form>
          </div>

          {/* Identified Claimed Skills (Pending Verification) */}
          {generatedProfile && (
            <div className="card-surface p-6 space-y-4">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div>
                  <h3 className="text-base font-bold text-slate-900">
                    Identified Claimed Skills (Verification Required)
                  </h3>
                  <p className="text-xs text-slate-600 mt-0.5">{generatedProfile.profile.summary}</p>
                </div>
                <div className="flex gap-2">
                  <Link to="/skills" className="btn-secondary text-xs py-2">View My Skills</Link>
                  <Link to="/career-roles" className="btn-secondary text-xs py-2">Career Readiness</Link>
                </div>
              </div>

              {(generatedProfile.claimed_skills || generatedProfile.profile.skills || []).length === 0 ? (
                <p className="text-sm text-slate-600">
                  No specific technical skills were detected yet. Try mentioning programming languages, SQL, tools, or projects in the chat.
                </p>
              ) : (
                <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                  {(generatedProfile.claimed_skills?.length
                    ? generatedProfile.claimed_skills
                    : generatedProfile.profile.skills
                  ).map((sk) => {
                    const name = sk.skill_name;
                    const prof = sk.stated_proficiency || sk.proficiency || 'Beginner';
                    const vStatus = sk.verification_status || 'Claimed';
                    const testHref =
                      sk.assessment_route ||
                      `/assessment/skill-test?skill=${encodeURIComponent(name)}`;
                    return (
                      <div key={name} className="p-4 rounded-xl border border-slate-200 bg-slate-50/70 flex flex-col justify-between gap-3">
                        <div>
                          <div className="flex items-center justify-between gap-2">
                            <span className="font-semibold text-slate-900">{name}</span>
                            <Badge variant={vStatus}>{vStatus}</Badge>
                          </div>
                          <div className="mt-1.5 flex items-center gap-2 text-xs text-slate-600">
                            <span>{sk.category}</span>
                            <span>·</span>
                            <Badge variant={prof}>Stated: {prof}</Badge>
                          </div>
                          {sk.concepts_known?.length > 0 && (
                            <div className="mt-2 text-xs text-slate-600">
                              <span className="font-medium">Concepts:</span> {sk.concepts_known.join(', ')}
                            </div>
                          )}
                          {sk.projects_evidence && (
                            <div className="mt-1 text-xs text-slate-600">
                              <span className="font-medium">Evidence:</span> {sk.projects_evidence}
                            </div>
                          )}
                        </div>

                        <Link to={testHref} className="btn-primary text-xs py-2 w-full justify-center">
                          {vStatus === 'Not Verified'
                            ? `Retake ${name} Assessment`
                            : vStatus === 'Verified'
                            ? `${name} Verified — Retake Test`
                            : `Take ${name} Assessment`}
                        </Link>
                      </div>
                    );
                  })}
                </div>
              )}
            </div>
          )}
        </div>
      </div>
    </Layout>
  );
}
