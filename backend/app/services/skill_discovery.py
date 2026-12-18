import re
from typing import Any, Dict, List, Tuple

from pydantic import BaseModel

from app.schemas.chat import DiscoveredSkillItem, DiscoveryProfileOutput
from app.services.ai_service import ai_service

# All 11 required discovery domains
DISCOVERY_DOMAINS = [
    ("programming_languages", "Programming Languages"),
    ("frontend", "Frontend Technologies"),
    ("backend", "Backend Technologies"),
    ("frameworks", "Frameworks & Libraries"),
    ("databases", "Databases"),
    ("tools", "Development Tools"),
    ("cs_fundamentals", "Computer Science Fundamentals"),
    ("projects", "Projects & Practical Experience"),
    ("problem_solving", "Problem-Solving Ability"),
    ("soft_skills", "Soft Skills"),
    ("interests_goals", "Interests & Career Goals"),
]

SKILL_PATTERNS = [
    ("Python", "Programming", [r"\bpython\b", r"\bpy\b"]),
    ("JavaScript", "Programming", [r"\bjavascript\b", r"\bjs\b"]),
    ("TypeScript", "Programming", [r"\btypescript\b", r"\bts\b"]),
    ("Java", "Programming", [r"\bjava\b"]),
    ("C++", "Programming", [r"\bc\+\+\b", r"\bcpp\b"]),
    ("HTML & CSS", "Frontend", [r"\bhtml\b", r"\bcss\b", r"\bflexbox\b", r"\bgrid\b"]),
    ("React", "Frontend", [r"\breact\b", r"\breactjs\b", r"\bjsx\b"]),
    ("Tailwind CSS", "Frontend", [r"\btailwind\b"]),
    ("FastAPI", "Backend", [r"\bfastapi\b"]),
    ("Node.js", "Backend", [r"\bnode\.?js\b", r"\bexpress\b"]),
    ("REST APIs", "Backend", [r"\brest\s*api\b", r"\bapis?\b", r"\bhttp\b", r"\bendpoint"]),
    ("SQL", "Databases", [r"\bsql\b", r"\bmysql\b", r"\bsqlite\b"]),
    ("PostgreSQL", "Databases", [r"\bpostgres(?:ql)?\b", r"\bsupabase\b"]),
    ("Git & GitHub", "Tools", [r"\bgit\b", r"\bgithub\b"]),
    ("Docker", "Tools", [r"\bdocker\b", r"\bcontainer"]),
    ("Data Structures & Algorithms", "Computer Science", [r"\bdsa\b", r"\bdata structures?\b", r"\balgorithms?\b", r"\barrays?\b", r"\btrees?\b", r"\bgraphs?\b", r"\blinked lists?\b"]),
    ("Object-Oriented Programming", "Computer Science", [r"\boop\b", r"\bobject[- ]oriented\b", r"\bclasses\b", r"\binheritance\b"]),
    ("Operating Systems & Networking", "Computer Science", [r"\boperating systems?\b", r"\bnetworking\b", r"\btcp\b", r"\bdns\b"]),
    ("Machine Learning", "Computer Science", [r"\bmachine learning\b", r"\bml\b", r"\bscikit\b", r"\bpandas\b", r"\bnumpy\b"]),
    ("Problem Solving & Communication", "Soft Skills", [r"\bteamwork\b", r"\bcommunication\b", r"\bpresentation\b", r"\bleadership\b", r"\bdebugging\b"]),
]

CONCEPT_KEYWORDS = [
    "variables", "loops", "functions", "lists", "dictionaries", "tuples", "sets",
    "classes", "inheritance", "polymorphism", "oop", "recursion", "arrays", "hash maps",
    "trees", "graphs", "sorting", "components", "hooks", "usestate", "useeffect",
    "flexbox", "grid", "joins", "group by", "indexes", "queries", "routes",
    "authentication", "pydantic", "async", "branching", "pull requests", "conditionals",
]

PROJECT_HINTS = [
    "calculator", "website", "portfolio", "chatbot", "weather", "todo", "task",
    "management system", "api", "dashboard", "app", "game", "clone", "project", "built", "created",
]


class _LiveTurnSchema(BaseModel):
    reply: str
    newly_covered_topics: List[str] = []


def detect_topics_from_text(text: str) -> List[str]:
    low = text.lower()
    found = set()
    if any(k in low for k in ["python", "java", "c++", "javascript", "typescript", "programming language", "coding language"]):
        found.add("programming_languages")
    if any(k in low for k in ["html", "css", "react", "frontend", "ui", "tailwind", "dom"]):
        found.add("frontend")
    if any(k in low for k in ["backend", "fastapi", "node", "django", "flask", "express", "server", "api"]):
        found.add("backend")
    if any(k in low for k in ["react", "fastapi", "django", "flask", "tailwind", "express", "library", "framework", "pandas", "numpy"]):
        found.add("frameworks")
    if any(k in low for k in ["sql", "postgres", "mysql", "sqlite", "mongodb", "database", "supabase"]):
        found.add("databases")
    if any(k in low for k in ["git", "github", "docker", "vscode", "linux", "terminal", "postman", "tool"]):
        found.add("tools")
    if any(k in low for k in ["dsa", "data structure", "algorithm", "oop", "operating system", "network", "complexity", "big o", "variables", "loops", "functions"]):
        found.add("cs_fundamentals")
    if any(k in low for k in PROJECT_HINTS):
        found.add("projects")
    if any(k in low for k in ["debug", "problem", "leetcode", "hackerrank", "solve", "approach", "error", "challenge"]):
        found.add("problem_solving")
    if any(k in low for k in ["team", "communicate", "present", "collaborat", "mentor", "soft skill", "lead"]):
        found.add("soft_skills")
    if any(k in low for k in ["goal", "career", "interest", "want to become", "role", "developer", "engineer", "analyst", "ai", "full stack", "backend", "frontend"]):
        found.add("interests_goals")
    return list(found)


def _extract_skills_from_messages(messages: List[Dict[str, Any]]) -> DiscoveryProfileOutput:
    student_msgs = [m["content"] for m in messages if m.get("sender") == "student"]
    combined = "\n".join(student_msgs)
    low = combined.lower()

    discovered: List[DiscoveredSkillItem] = []
    seen_skills = set()

    # Check whether student explicitly denied knowing a topic in isolation
    for skill_name, category, patterns in SKILL_PATTERNS:
        matched = any(re.search(pat, low) for pat in patterns)
        if not matched:
            continue

        # Avoid counting a skill if user only said "I don't know X" or "haven't learned X"
        negation_hit = False
        for pat in patterns:
            neg_re = re.compile(rf"(?:don'?t|do not|haven'?t|have not|never|no experience (?:in|with))\s+(?:know|learned|used|studied)?\s*{pat}", re.IGNORECASE)
            if neg_re.search(low):
                negation_hit = True
        if negation_hit:
            # Check if there's also a positive mention
            pos_re = re.compile(rf"(?:know|use|used|learned|built|studied|comfortable with|familiar with)\s+[^.\n]*{patterns[0]}", re.IGNORECASE)
            if not pos_re.search(low):
                continue

        if skill_name in seen_skills:
            continue
        seen_skills.add(skill_name)

        # Find concepts mentioned around/in student messages
        concepts = [c.title() if c not in ("oop", "usestate", "useeffect") else c for c in CONCEPT_KEYWORDS if c in low]
        # Filter concepts relevantly if general
        skill_concepts = concepts[:5]

        # Detect project mentions in student messages
        projects_found = []
        for msg in student_msgs:
            msg_low = msg.lower()
            if any(h in msg_low for h in ["built", "project", "created", "made", "developed", "app", "calculator", "website", "api", "chatbot", "dashboard"]):
                projects_found.append(msg.strip()[:140])

        has_project = bool(projects_found)
        # Estimate proficiency conservatively without inflating
        proficiency = "Beginner"
        if any(w in low for w in ["advanced", "production", "deployed", "architecture", "asyncio", "optimization"]):
            proficiency = "Advanced"
        elif has_project and len(skill_concepts) >= 3:
            proficiency = "Intermediate"
        elif any(w in low for w in ["intermediate", "several projects", "comfortable", "experience"]):
            proficiency = "Intermediate"

        validation_status = "Project-supported" if has_project else ("Student-confirmed" if len(skill_concepts) >= 2 else "Self-reported")

        discovered.append(
            DiscoveredSkillItem(
                skill_name=skill_name,
                category=category,  # type: ignore[arg-type]
                proficiency=proficiency,  # type: ignore[arg-type]
                concepts_known=skill_concepts,
                practical_experience="Discussed hands-on usage during skill discovery chat." if has_project else "Discussed conceptual familiarity during discovery chat.",
                projects_evidence="; ".join(projects_found[:2]) if projects_found else "",
                validation_status=validation_status,  # type: ignore[arg-type]
            )
        )

    interests = []
    interest_map = [
        ("Backend Development", ["backend", "api", "server", "fastapi", "node"]),
        ("Frontend Development", ["frontend", "react", "ui", "css", "web design"]),
        ("Full Stack Development", ["full stack", "fullstack"]),
        ("AI & Machine Learning", ["ai", "machine learning", "ml", "chatbot", "llm"]),
        ("Data & Analytics", ["data", "sql", "analytics", "analyst"]),
    ]
    for label, kws in interest_map:
        if any(k in low for k in kws):
            interests.append(label)

    career_goals = ""
    for msg in reversed(student_msgs):
        if any(k in msg.lower() for k in ["goal", "want to", "become", "career", "role", "developer", "engineer", "analyst", "internship"]):
            career_goals = msg.strip()[:260]
            break

    summary = (
        f"Discovered {len(discovered)} skill(s) from {len(student_msgs)} student responses. "
        "Note: Skills discovered here are marked Self-reported, Student-confirmed, or Project-supported — "
        "complete skill assessments to mark them Assessment-validated."
    )

    return DiscoveryProfileOutput(
        summary=summary,
        interests=interests,
        career_goals=career_goals,
        skills=discovered,
    )


def generate_adaptive_reply(
    messages: List[Dict[str, Any]],
    covered_topics: List[str],
    student: Dict[str, Any],
) -> Tuple[str, List[str], str]:
    """Generates an adaptive contextual follow-up response across the 11 discovery domains.
    Returns (reply_text, updated_covered_topics, mode).
    """
    latest_student_msg = ""
    for m in reversed(messages):
        if m.get("sender") == "student":
            latest_student_msg = m.get("content", "")
            break

    # Update topic coverage from conversation
    updated_topics = list(dict.fromkeys(covered_topics + detect_topics_from_text(latest_student_msg)))

    # Try live LLM first if configured
    if ai_service.is_live:
        domain_labels = [label for _, label in DISCOVERY_DOMAINS]
        covered_labels = [label for key, label in DISCOVERY_DOMAINS if key in updated_topics]
        remaining_labels = [label for key, label in DISCOVERY_DOMAINS if key not in updated_topics]

        system_prompt = (
            "You are SkillBridge's AI Skill Discovery Assistant. Your mission is to uncover a student's real technical "
            "and soft skills through natural, encouraging, adaptive conversation — NEVER ask for a resume.\n"
            f"Student context: {student.get('full_name')}, {student.get('education_level')} in {student.get('course_branch')}.\n"
            f"11 target areas: {', '.join(domain_labels)}.\n"
            f"Covered so far: {', '.join(covered_labels) or 'None yet'}.\n"
            f"Remaining areas to explore: {', '.join(remaining_labels) or 'All covered — summarize and invite profile generation'}.\n"
            "Rules:\n"
            "1. Directly reference what the student just said and ask a relevant follow-up question (concepts known, how they used it, or projects built) before moving to an uncovered domain.\n"
            "2. Keep your reply concise (2-4 sentences) and ask ONE clear question at a time.\n"
            "3. Never claim a skill is verified without assessment.\n"
            "Return strict JSON: {\"reply\": \"...\", \"newly_covered_topics\": [\"...\"]} where newly_covered_topics uses keys from: "
            + ", ".join(k for k, _ in DISCOVERY_DOMAINS)
        )
        llm_messages = [
            {"role": "assistant" if m["sender"] == "ai" else "user", "content": m["content"]}
            for m in messages[-12:]
        ]
        result, mode = ai_service.chat_json(system_prompt, llm_messages, _LiveTurnSchema, temperature=0.5)
        if result is not None:
            valid_keys = {k for k, _ in DISCOVERY_DOMAINS}
            for t in result.newly_covered_topics:
                if t in valid_keys and t not in updated_topics:
                    updated_topics.append(t)
            return result.reply, updated_topics, mode

    # Context-aware Demo Mode adaptive engine (analyzes actual student text + conversation context)
    low = latest_student_msg.lower()
    prev_ai_msg = ""
    for m in reversed(messages[:-1]):
        if m.get("sender") == "ai":
            prev_ai_msg = m.get("content", "").lower()
            break

    # 1. Contextual follow-ups based on what the student just answered
    if "python" in low and "concepts" not in prev_ai_msg and not any(c in low for c in ["variables", "loops", "functions", "oop", "classes", "lists"]):
        return (
            "Great, Python is a very versatile foundation! Which Python concepts have you studied or used so far — for example variables, loops, functions, lists/dictionaries, or object-oriented programming (classes)?",
            updated_topics,
            "demo",
        )

    if ("javascript" in low or "react" in low) and "concepts" not in prev_ai_msg and not any(c in low for c in ["hooks", "usestate", "components", "dom", "async", "api"]):
        return (
            "Nice! In JavaScript/React, which concepts are you comfortable with — such as DOM manipulation, async/fetch calls, React components, or hooks like `useState` and `useEffect`?",
            updated_topics,
            "demo",
        )

    # If student listed concepts (e.g. variables, loops, functions, lists) and hasn't talked about a project for it yet
    if any(c in low for c in ["variables", "loops", "functions", "lists", "hooks", "components", "classes", "queries", "joins"]) and "project" not in prev_ai_msg and "projects" not in updated_topics:
        return (
            "That's a solid start with those core concepts! Have you built any projects or mini-apps using them yet (even small ones like a calculator, to-do list, or class assignment)?",
            updated_topics,
            "demo",
        )

    # If student mentions building a project (e.g. calculator, website, app) and we haven't asked implementation details
    if any(p in low for p in ["calculator", "website", "todo", "app", "chatbot", "weather", "system", "dashboard", "game"]) and "functionality" not in prev_ai_msg and "how did you" not in prev_ai_msg:
        if "projects" not in updated_topics:
            updated_topics.append("projects")
        return (
            "Building something hands-on is the best way to learn! What functionality did you implement in that project — for instance, did you structure it with functions/conditionals, handle invalid inputs, or connect it to an API or database?",
            updated_topics,
            "demo",
        )

    # Next domain selection from uncovered areas (adapts dynamically to what's missing)
    next_prompts = {
        "frontend": "Have you worked with any frontend web technologies like HTML, CSS, Tailwind CSS, JavaScript, or React? If not yet, just let me know!",
        "backend": "On the server side, have you explored backend technologies or frameworks like FastAPI, Node.js/Express, Django, or building REST APIs?",
        "databases": "What about databases? Have you written SQL queries or worked with PostgreSQL, MySQL, SQLite, or Supabase?",
        "tools": "Which development tools do you use regularly — for example Git & GitHub for version control, VS Code, or Docker?",
        "cs_fundamentals": "How comfortable are you with Computer Science fundamentals like Data Structures & Algorithms (arrays, hash maps, trees), OOP, or networking/HTTP basics?",
        "projects": "Are there any other projects, lab assignments, or practical coding experiences you've worked on that you'd like counted in your skill profile?",
        "problem_solving": "When you get stuck on a tricky bug or coding problem, how do you usually debug and solve it? Do you practice problem-solving on platforms or through projects?",
        "soft_skills": "Technical skills pair closely with soft skills — have you collaborated on team projects, led a group task, or written documentation/presentations?",
        "interests_goals": "Finally, what kind of technical work excites you most, and what career role are you aiming for next (e.g., Python Developer, Frontend, Full Stack, Data Analyst, or AI Engineer)?",
    }

    for key, _ in DISCOVERY_DOMAINS:
        if key not in updated_topics and key in next_prompts:
            # Mark the topic we're about to ask if it wasn't asked yet, only once answered; keep prompt clear
            ack = "Got it, thanks for sharing that! "
            if any(neg in low for neg in ["no", "haven't", "don't", "not yet", "none"]):
                ack = "No problem at all — knowing what you haven't learned yet is exactly what SkillBridge helps map out! "
            return ack + next_prompts[key], updated_topics, "demo"

    return (
        "Thank you! We've explored your programming background, tools, CS fundamentals, projects, soft skills, and career goals. "
        "Click **Generate Skill Profile** whenever you're ready to review and save your structured skill profile (you can also keep chatting if you'd like to add more details).",
        updated_topics,
        "demo",
    )


def generate_skill_profile_from_conversation(
    messages: List[Dict[str, Any]],
    student: Dict[str, Any],
) -> Tuple[DiscoveryProfileOutput, str]:
    """Extracts a structured skill profile from the full discovery conversation."""
    if ai_service.is_live:
        system_prompt = (
            "Extract a truthful, structured skill profile from this SkillBridge discovery conversation. "
            "Rules:\n"
            "- Only include skills the student explicitly discussed.\n"
            "- NEVER mark any skill as 'Assessment-validated' (assessments happen separately). Use only 'Self-reported', 'Student-confirmed', or 'Project-supported'.\n"
            "- Categories must be one of: Programming, Frontend, Backend, Databases, Tools, Computer Science, Soft Skills.\n"
            "- Proficiency must be one of: Beginner, Intermediate, Advanced.\n"
            "Return strict JSON matching: "
            "{\"summary\": \"...\", \"interests\": [\"...\"], \"career_goals\": \"...\", \"skills\": [{\"skill_name\": \"...\", \"category\": \"...\", \"proficiency\": \"...\", \"concepts_known\": [\"...\"], \"practical_experience\": \"...\", \"projects_evidence\": \"...\", \"validation_status\": \"...\"}]}"
        )
        llm_messages = [
            {"role": "assistant" if m["sender"] == "ai" else "user", "content": m["content"]}
            for m in messages
        ]
        result, mode = ai_service.chat_json(system_prompt, llm_messages, DiscoveryProfileOutput, temperature=0.2)
        if result is not None:
            # Enforce safety guard: discovery can never produce Assessment-validated directly
            for sk in result.skills:
                if sk.validation_status == "Assessment-validated":
                    sk.validation_status = "Project-supported" if sk.projects_evidence else "Student-confirmed"
            return result, mode

    return _extract_skills_from_messages(messages), "demo"
