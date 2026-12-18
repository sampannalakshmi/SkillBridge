from typing import Any, Dict, List

LEVEL_RANK = {"Beginner": 1, "Intermediate": 2, "Advanced": 3}

MODULE_TOPIC_BLUEPRINTS = {
    "Python": {
        "title": "Python Fundamentals & Core Syntax",
        "objectives": ["Write clean functions, loops, and data structures", "Handle exceptions and file I/O safely"],
        "topics": ["Variables & Data Types", "Control Flow & Functions", "Lists, Dicts, Sets", "Modules & Exceptions"],
        "exercises": ["Build a CLI unit converter with input validation", "Write 5 list/dict comprehension exercises"],
        "project": "Calculator",
    },
    "Object-Oriented Programming": {
        "title": "Object-Oriented Programming & Design",
        "objectives": ["Model entities with classes and inheritance", "Apply encapsulation and polymorphism"],
        "topics": ["Classes & Objects", "Inheritance & Composition", "Encapsulation", "SOLID Principles"],
        "exercises": ["Model a BankAccount class with deposit/withdraw rules", "Refactor procedural script into OOP classes"],
        "project": "Student Management System",
    },
    "Data Structures & Algorithms": {
        "title": "Data Structures & Algorithms",
        "objectives": ["Choose optimal data structures for time/space trade-offs", "Solve interview-style problems systematically"],
        "topics": ["Arrays & Hash Maps", "Stacks & Queues", "Recursion & Trees", "Sorting & Big-O Analysis"],
        "exercises": ["Implement a stack-based bracket validator", "Solve 5 two-pointer and hash-map problems"],
        "project": "Algorithmic Problem Notebook",
    },
    "SQL": {
        "title": "SQL & Relational Modeling",
        "objectives": ["Write multi-table JOIN and GROUP BY queries", "Design normalized tables with foreign keys"],
        "topics": ["SELECT, WHERE, ORDER BY", "JOINs & Aggregations", "GROUP BY & HAVING", "Keys & Constraints"],
        "exercises": ["Write queries computing top students by course", "Normalize a flat spreadsheet into 3 tables"],
        "project": "SQL Analytics Dashboard",
    },
    "PostgreSQL": {
        "title": "PostgreSQL & Production Data Persistence",
        "objectives": ["Use PostgreSQL indexes, constraints, and transactions", "Connect Python/API apps to PostgreSQL"],
        "topics": ["Schemas & Indexes", "Transactions & ACID", "JSONB Columns", "Row Level Security Basics"],
        "exercises": ["Create a schema migration script with foreign keys", "Optimize a slow filter query with an index"],
        "project": "Student Management System",
    },
    "FastAPI": {
        "title": "FastAPI & Validated REST APIs",
        "objectives": ["Build typed REST endpoints with Pydantic validation", "Implement dependency injection and auth guards"],
        "topics": ["Path & Query Parameters", "Pydantic Models", "Depends() Injection", "Error Handling & OpenAPI"],
        "exercises": ["Build CRUD endpoints for a Books API", "Add role-based dependency protection"],
        "project": "REST API Project",
    },
    "REST APIs": {
        "title": "REST API Architecture & HTTP",
        "objectives": ["Apply proper HTTP methods and status codes", "Handle auth tokens and JSON payloads cleanly"],
        "topics": ["HTTP Methods (GET/POST/PUT/DELETE)", "Status Codes (200/201/401/403/404)", "JWT Bearer Auth", "Pagination & Filtering"],
        "exercises": ["Design an OpenAPI spec for a task tracker", "Test endpoints with curl or Swagger UI"],
        "project": "REST API Project",
    },
    "Git & GitHub": {
        "title": "Git & GitHub Collaborative Workflow",
        "objectives": ["Use branching, commits, and pull requests confidently", "Resolve merge conflicts cleanly"],
        "topics": ["Staging & Committing", "Branching & Merging", "Pull Requests & Code Review", ".gitignore & Secrets Safety"],
        "exercises": ["Create a feature branch and open a PR", "Practice resolving a simulated merge conflict"],
        "project": "Portfolio Website",
    },
    "HTML & CSS": {
        "title": "Semantic HTML & Responsive CSS",
        "objectives": ["Structure accessible semantic pages", "Build responsive layouts with Flexbox and Grid"],
        "topics": ["Semantic Tags", "Box Model", "Flexbox & CSS Grid", "Media Queries & Accessibility"],
        "exercises": ["Build a responsive pricing card grid", "Audit a page for keyboard accessibility"],
        "project": "Portfolio Website",
    },
    "JavaScript": {
        "title": "Modern JavaScript (ES6+)",
        "objectives": ["Master array methods, closures, and async/await", "Handle DOM events and fetch JSON APIs"],
        "topics": ["let/const & Scope", "Array map/filter/reduce", "Promises & async/await", "Fetch API & Error Handling"],
        "exercises": ["Fetch and render public JSON data with loading states", "Refactor callbacks into async/await"],
        "project": "Weather Application",
    },
    "React": {
        "title": "React Components, State & Routing",
        "objectives": ["Build reusable components with hooks", "Manage forms, API state, and React Router navigation"],
        "topics": ["JSX & Props", "useState & useEffect", "Lists, Keys & Forms", "React Router"],
        "exercises": ["Build a filterable task list component", "Connect a React form to a FastAPI endpoint"],
        "project": "Task Management System",
    },
    "Tailwind CSS": {
        "title": "Tailwind CSS Rapid UI Styling",
        "objectives": ["Compose clean utility-first responsive interfaces", "Maintain consistent spacing and design tokens"],
        "topics": ["Utility Classes", "Responsive Prefixes", "Cards, Grids & Flex", "Focus & Hover States"],
        "exercises": ["Style a SaaS dashboard card layout", "Build a responsive mobile navbar"],
        "project": "Portfolio Website",
    },
    "Docker": {
        "title": "Docker & Containerized Environments",
        "objectives": ["Package backend apps into reproducible containers", "Run multi-service local stacks"],
        "topics": ["Images vs Containers", "Writing a Dockerfile", "Environment Variables", "Docker Compose Basics"],
        "exercises": ["Containerize a FastAPI app with a Dockerfile", "Run and test container healthcheck"],
        "project": "REST API Project",
    },
    "Machine Learning": {
        "title": "Applied Machine Learning Foundations",
        "objectives": ["Split train/test datasets properly", "Train and evaluate baseline models honestly"],
        "topics": ["Supervised vs Unsupervised", "Train/Validation/Test Split", "Classification & Regression Metrics", "Overfitting & Regularization"],
        "exercises": ["Train a baseline classifier with scikit-learn", "Compare precision, recall, and F1 on test data"],
        "project": "AI Chatbot",
    },
}


def build_personalized_roadmap(
    role: Dict[str, Any],
    role_skills: List[Dict[str, Any]],
    student_skills: List[Dict[str, Any]],
    all_resources: List[Dict[str, Any]],
) -> Dict[str, Any]:
    """Compares existing vs required skills and constructs an ordered learning roadmap."""
    st_map = {s["skill_name"].lower(): s for s in student_skills}
    res_by_skill: Dict[str, List[Dict[str, Any]]] = {}
    for r in all_resources:
        res_by_skill.setdefault(r["skill_name"].lower(), []).append(r)

    existing_skills: List[str] = []
    missing_skills: List[str] = []
    improvement_skills: List[str] = []
    ordered_targets: List[Dict[str, Any]] = []

    for req in role_skills:
        sk_name = req["skill_name"]
        req_level = req["required_level"]
        st = st_map.get(sk_name.lower())

        if not st:
            missing_skills.append(sk_name)
            ordered_targets.append({"skill_name": sk_name, "priority": 1, "reason": "Missing skill"})
        else:
            st_rank = LEVEL_RANK.get(st.get("proficiency", "Beginner"), 1)
            req_rank = LEVEL_RANK.get(req_level, 2)
            is_validated = st.get("validation_status") == "Assessment-validated"
            if st_rank >= req_rank and is_validated:
                existing_skills.append(sk_name)
            else:
                improvement_skills.append(sk_name)
                ordered_targets.append(
                    {
                        "skill_name": sk_name,
                        "priority": 2,
                        "reason": "Needs validation or proficiency upgrade" if st_rank >= req_rank else f"Upgrade from {st.get('proficiency')} to {req_level}",
                    }
                )

    # Sort missing core skills first, then improvement skills
    ordered_targets.sort(key=lambda item: item["priority"])

    # If the student already satisfies everything, still provide reinforcement + final reassessment module
    modules: List[Dict[str, Any]] = []
    order_idx = 1

    # Always ensure foundational skills appear before framework skills when both are present
    priority_order = [
        "Python", "HTML & CSS", "JavaScript", "TypeScript", "Object-Oriented Programming",
        "Data Structures & Algorithms", "SQL", "PostgreSQL", "REST APIs", "FastAPI",
        "React", "Tailwind CSS", "Git & GitHub", "Docker", "Machine Learning",
        "Operating Systems & Networking", "Problem Solving & Communication",
    ]
    order_lookup = {name.lower(): idx for idx, name in enumerate(priority_order)}
    ordered_targets.sort(key=lambda item: (item["priority"], order_lookup.get(item["skill_name"].lower(), 99)))

    for target in ordered_targets:
        sk_name = target["skill_name"]
        bp = MODULE_TOPIC_BLUEPRINTS.get(
            sk_name,
            {
                "title": f"{sk_name} Foundations & Practice",
                "objectives": [f"Understand core {sk_name} concepts", f"Apply {sk_name} in a practical exercise"],
                "topics": [f"{sk_name} Core Concepts", "Best Practices", "Hands-on Debugging"],
                "exercises": [f"Complete a guided {sk_name} practice exercise"],
                "project": f"{role['title']} Mini Project",
            },
        )
        sk_resources = res_by_skill.get(sk_name.lower(), [])
        doc_links = [
            {"title": r["title"], "url": r["url"], "provider": r.get("provider", "")}
            for r in sk_resources
            if r["resource_type"] in ("documentation", "practice")
        ]
        video_links = [
            {"title": r["title"], "url": r["url"], "provider": r.get("provider", "")}
            for r in sk_resources
            if r["resource_type"] in ("video", "course")
        ]
        all_res_items = [
            {"title": r["title"], "url": r["url"], "type": r["resource_type"], "provider": r.get("provider", "")}
            for r in sk_resources
        ]

        modules.append(
            {
                "module_order": order_idx,
                "title": f"Module {order_idx}: {bp['title']}",
                "target_skill": sk_name,
                "learning_objectives": bp["objectives"],
                "topics": bp["topics"],
                "resources": all_res_items,
                "video_links": video_links,
                "doc_links": doc_links,
                "practice_exercises": bp["exercises"],
                "practical_project": bp["project"],
                "is_completed": False,
            }
        )
        order_idx += 1

    # Add capstone Reassessment & Portfolio Preparation module
    modules.append(
        {
            "module_order": order_idx,
            "title": f"Module {order_idx}: Reassessment & {role['title']} Portfolio Preparation",
            "target_skill": role_skills[0]["skill_name"] if role_skills else "Python",
            "learning_objectives": [
                "Retake skill assessments to convert skills to Assessment-validated",
                "Document completed projects with clear problem/solution notes",
            ],
            "topics": ["Skill Reassessment", "Project Documentation", "Technical Interview Readiness"],
            "resources": [
                {
                    "title": "GitHub Skills Interactive Courses",
                    "url": "https://skills.github.com/",
                    "type": "practice",
                    "provider": "GitHub",
                }
            ],
            "video_links": [],
            "doc_links": [
                {
                    "title": "GitHub Skills Interactive Courses",
                    "url": "https://skills.github.com/",
                    "provider": "GitHub",
                }
            ],
            "practice_exercises": [
                "Complete at least one reassessment in SkillBridge Progress & Assessment",
                "Record a completed practical project on the Projects page",
            ],
            "practical_project": f"{role['title']} Capstone Project",
            "is_completed": False,
        }
    )

    summary = (
        f"Personalized {role['title']} roadmap: {len(existing_skills)} validated matching skill(s), "
        f"{len(improvement_skills)} skill(s) to strengthen/validate, and {len(missing_skills)} missing skill(s) to learn."
    )

    return {
        "role_id": role["id"],
        "role_title": role["title"],
        "existing_skills": existing_skills,
        "missing_skills": missing_skills,
        "improvement_skills": improvement_skills,
        "summary": summary,
        "modules": modules,
    }
