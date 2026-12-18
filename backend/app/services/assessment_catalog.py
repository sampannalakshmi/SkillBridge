"""Curated seed catalog for SkillBridge Assessment Platform:
- Real-world Coding Challenges with EMPTY student starter templates and admin-only reference_solutions
- Visible & Hidden Test Cases
- Written / Situational / Technical Explanation Communication Tasks
- Voice Communication Prompts
"""

EMPTY_STARTER_TEMPLATES = {
    "Python": "# Write your Python solution here\n",
    "JavaScript": "// Write your JavaScript solution here\n",
    "Java": "import java.util.*;\n\npublic class Main {\n    public static void main(String[] args) {\n        // Write your Java solution here\n    }\n}\n",
    "C": "#include <stdio.h>\n\nint main() {\n    // Write your C solution here\n    return 0;\n}\n",
    "C++": "#include <iostream>\nusing namespace std;\n\nint main() {\n    // Write your C++ solution here\n    return 0;\n}\n",
    "SQL": "-- Write your SQL query here\n",
}

CODING_QUESTIONS_CATALOG = [
    {
        "title": "Find Duplicate Values in a List",
        "category": "Arrays and strings",
        "difficulty": "Beginner",
        "language_tags": ["Python", "JavaScript", "Java", "C", "C++"],
        "problem_statement": "Given a list of integers, return a sorted list of all duplicate values that appear more than once (each duplicate listed once).",
        "scenario": "A college registration portal accidentally imported student roll numbers twice. Write a utility that identifies which roll numbers appeared more than once so admins can clean the dataset.",
        "requirements": "Read N and N integers from standard input. Output unique duplicates sorted ascending separated by spaces, or print NONE if all values are unique.",
        "input_format": "Line 1: N (number of elements). Line 2: N space-separated integers.",
        "output_format": "Space-separated sorted duplicate integers, or NONE if no duplicates exist.",
        "constraints": "1 <= N <= 10^5, -10^6 <= val <= 10^6",
        "sample_inputs": ["6\n4 2 7 2 4 9", "4\n1 2 3 4"],
        "sample_outputs": ["2 4", "NONE"],
        "expected_concepts": ["Hash Set / Dictionary", "Frequency Counting", "Sorting", "O(n) / O(n log n) Time"],
        "skills_evaluated": ["Data Structures & Algorithms", "Problem Solving & Communication"],
        "scoring_criteria": "Correctness on negative values, repeated duplicates (>2 times), single element edge case, and O(n) or O(n log n) efficiency.",
        "admin_notes": "Watch for O(n^2) nested loops or printing duplicate values multiple times.",
        "time_limit_seconds": 5,
        "starter_code": {k: EMPTY_STARTER_TEMPLATES[k] for k in ["Python", "JavaScript", "Java", "C", "C++"]},
        "reference_solutions": {
            "Python": "def find_duplicates(nums):\n    seen = set()\n    dups = set()\n    for n in nums:\n        if n in seen:\n            dups.add(n)\n        seen.add(n)\n    return sorted(dups)\n\nif __name__ == '__main__':\n    n = int(input().strip())\n    nums = list(map(int, input().split()))\n    res = find_duplicates(nums)\n    print(' '.join(map(str, res)) if res else 'NONE')\n",
            "JavaScript": "const fs = require('fs');\nconst lines = fs.readFileSync(0, 'utf-8').trim().split(/\\s+/).map(Number);\nconst nums = lines.slice(1);\nconst seen = new Set(), dups = new Set();\nfor (const x of nums) {\n  if (seen.has(x)) dups.add(x);\n  seen.add(x);\n}\nconst res = [...dups].sort((a, b) => a - b);\nconsole.log(res.length ? res.join(' ') : 'NONE');\n",
        },
        "test_cases": [
            {"input_data": "6\n4 2 7 2 4 9", "expected_output": "2 4", "is_hidden": False, "explanation": "2 and 4 appear twice; output sorted.", "weight": 1},
            {"input_data": "4\n1 2 3 4", "expected_output": "NONE", "is_hidden": False, "explanation": "All elements are unique.", "weight": 1},
            {"input_data": "5\n-3 -1 -3 -1 -1", "expected_output": "-3 -1", "is_hidden": True, "explanation": "Handles negative integers and >2 occurrences without repeating duplicates.", "weight": 2},
            {"input_data": "1\n42", "expected_output": "NONE", "is_hidden": True, "explanation": "Single-element edge case.", "weight": 1},
        ],
    },
    {
        "title": "Second-Largest Number in an Array",
        "category": "Searching and sorting",
        "difficulty": "Beginner",
        "language_tags": ["Python", "JavaScript", "Java", "C", "C++"],
        "problem_statement": "Given an array of integers, find the second-largest distinct integer. If no second-largest distinct value exists, output NONE.",
        "scenario": "A leaderboard service needs to award the runner-up badge to the second-highest distinct score even when multiple participants tie for first place.",
        "requirements": "Handle arrays where all values are equal, negative numbers, and single-element arrays without crashing.",
        "input_format": "Line 1: N. Line 2: N space-separated integers.",
        "output_format": "The second-largest distinct integer, or NONE.",
        "constraints": "1 <= N <= 10^5, integers may be negative or tied.",
        "sample_inputs": ["5\n10 20 20 8 15", "3\n7 7 7"],
        "sample_outputs": ["15", "NONE"],
        "expected_concepts": ["Single-pass tracking", "Edge cases with duplicates", "Negative value handling"],
        "skills_evaluated": ["Data Structures & Algorithms", "Problem Solving & Communication"],
        "scoring_criteria": "Must handle duplicate maximums, all-negative numbers, and single-element arrays in O(n) time.",
        "admin_notes": "Common mistake: sorting without deduplicating returns 20 instead of 15 for [10, 20, 20, 8, 15].",
        "time_limit_seconds": 5,
        "starter_code": {k: EMPTY_STARTER_TEMPLATES[k] for k in ["Python", "JavaScript", "Java", "C", "C++"]},
        "reference_solutions": {
            "Python": "def second_largest(nums):\n    first = second = None\n    for x in nums:\n        if first is None or x > first:\n            if x != first:\n                second = first\n            first = x\n        elif x != first and (second is None or x > second):\n            second = x\n    return second\n\nif __name__ == '__main__':\n    n = int(input().strip())\n    nums = list(map(int, input().split()))\n    ans = second_largest(nums)\n    print('NONE' if ans is None else ans)\n",
        },
        "test_cases": [
            {"input_data": "5\n10 20 20 8 15", "expected_output": "15", "is_hidden": False, "explanation": "20 is tied first; 15 is second distinct.", "weight": 1},
            {"input_data": "3\n7 7 7", "expected_output": "NONE", "is_hidden": False, "explanation": "All values equal.", "weight": 1},
            {"input_data": "4\n-10 -5 -2 -20", "expected_output": "-5", "is_hidden": True, "explanation": "Handles all-negative values.", "weight": 2},
            {"input_data": "1\n99", "expected_output": "NONE", "is_hidden": True, "explanation": "Single element array.", "weight": 1},
        ],
    },
    {
        "title": "Validate an Email Address",
        "category": "Basic programming",
        "difficulty": "Beginner",
        "language_tags": ["Python", "JavaScript", "Java", "C", "C++"],
        "problem_statement": "Write a validator that prints VALID if an input string meets email formatting rules, or INVALID otherwise.",
        "scenario": "Before saving student registrations, your backend must reject malformed email addresses without relying on external libraries.",
        "requirements": "Verify exactly one '@', zero whitespace characters, non-empty local part, domain has at least one '.' with non-empty segments and final TLD length >= 2.",
        "input_format": "A single line string (trimmed).",
        "output_format": "VALID or INVALID",
        "constraints": "Must contain exactly one '@', no spaces, non-empty local part, domain contains at least one '.' with non-empty segments and TLD >= 2 characters.",
        "sample_inputs": ["student@college.edu", "bad@@email.com"],
        "sample_outputs": ["VALID", "INVALID"],
        "expected_concepts": ["String parsing", "Validation rules", "Boundary conditions"],
        "skills_evaluated": ["Problem Solving & Communication"],
        "scoring_criteria": "Checks all malformed patterns including missing TLD, double dots, spaces, and multiple '@'.",
        "admin_notes": "Ensure empty domain labels like user@.com return INVALID.",
        "time_limit_seconds": 5,
        "starter_code": {k: EMPTY_STARTER_TEMPLATES[k] for k in ["Python", "JavaScript", "Java", "C", "C++"]},
        "reference_solutions": {
            "Python": "def is_valid_email(email: str) -> bool:\n    if ' ' in email or email.count('@') != 1:\n        return False\n    local, domain = email.split('@')\n    if not local or '.' not in domain:\n        return False\n    parts = domain.split('.')\n    if any(not p for p in parts) or len(parts[-1]) < 2:\n        return False\n    return True\n\nif __name__ == '__main__':\n    s = input().strip()\n    print('VALID' if is_valid_email(s) else 'INVALID')\n",
        },
        "test_cases": [
            {"input_data": "student@college.edu", "expected_output": "VALID", "is_hidden": False, "explanation": "Valid local, domain, and TLD.", "weight": 1},
            {"input_data": "bad@@email.com", "expected_output": "INVALID", "is_hidden": False, "explanation": "Multiple @ symbols.", "weight": 1},
            {"input_data": "user@domain", "expected_output": "INVALID", "is_hidden": True, "explanation": "Missing dot in domain.", "weight": 1},
            {"input_data": "user@.com", "expected_output": "INVALID", "is_hidden": True, "explanation": "Empty domain label before dot.", "weight": 2},
        ],
    },
    {
        "title": "Student Marks Management Program",
        "category": "Object-oriented programming",
        "difficulty": "Intermediate",
        "language_tags": ["Python", "JavaScript", "Java", "C++"],
        "problem_statement": "Given N students with their name and 3 subject marks, compute each student's average (rounded to 2 decimals), pass/fail status (pass if average >= 40 and no subject < 35), and identify the top scorer.",
        "scenario": "A university academic department needs a clean OOP script to summarize exam marks and flag failing subject scores.",
        "requirements": "Model each student cleanly using a class/struct with methods for average and pass/fail status, then print the formatted summary and top scorer.",
        "input_format": "Line 1: N. Next N lines: Name m1 m2 m3",
        "output_format": "For each student: Name AVG STATUS. Final line: TOP: Name",
        "constraints": "1 <= N <= 100, 0 <= m1, m2, m3 <= 100",
        "sample_inputs": ["2\nAsha 80 90 85\nRavi 70 30 60"],
        "sample_outputs": ["Asha 85.00 PASS\nRavi 53.33 FAIL\nTOP: Asha"],
        "expected_concepts": ["Classes & Objects", "Encapsulation", "Conditional logic", "Formatting"],
        "skills_evaluated": ["Object-Oriented Programming", "Problem Solving & Communication"],
        "scoring_criteria": "Uses OOP class design, enforces both average >= 40 AND min mark >= 35, and formats averages to 2 decimal places.",
        "admin_notes": "Check clean separation of StudentRecord class vs I/O loop.",
        "time_limit_seconds": 5,
        "starter_code": {k: EMPTY_STARTER_TEMPLATES[k] for k in ["Python", "JavaScript", "Java", "C++"]},
        "reference_solutions": {
            "Python": "class StudentRecord:\n    def __init__(self, name, marks):\n        self.name = name\n        self.marks = marks\n\n    def average(self):\n        return sum(self.marks) / len(self.marks)\n\n    def status(self):\n        return 'PASS' if self.average() >= 40 and min(self.marks) >= 35 else 'FAIL'\n\nif __name__ == '__main__':\n    n = int(input().strip())\n    records = []\n    for _ in range(n):\n        parts = input().split()\n        records.append(StudentRecord(parts[0], list(map(int, parts[1:4]))))\n    for r in records:\n        print(f\"{r.name} {r.average():.2f} {r.status()}\")\n    top = max(records, key=lambda r: r.average())\n    print(f\"TOP: {top.name}\")\n",
        },
        "test_cases": [
            {"input_data": "2\nAsha 80 90 85\nRavi 70 30 60", "expected_output": "Asha 85.00 PASS\nRavi 53.33 FAIL\nTOP: Asha", "is_hidden": False, "explanation": "Ravi fails because one subject (30) is below 35 despite avg >= 40.", "weight": 2},
            {"input_data": "2\nNeha 40 40 40\nKiran 39 40 40", "expected_output": "Neha 40.00 PASS\nKiran 39.67 FAIL\nTOP: Neha", "is_hidden": True, "explanation": "Boundary check at 40.00 vs 39.67.", "weight": 2},
        ],
    },
    {
        "title": "Checkout Discount & Tax Calculator",
        "category": "Debugging",
        "difficulty": "Beginner",
        "language_tags": ["Python", "JavaScript", "Java", "C++"],
        "problem_statement": "Write a checkout calculator that applies a percentage discount to the subtotal FIRST, then adds 10% tax to the discounted amount, and prints the payable total rounded to 2 decimal places.",
        "scenario": "Customers reported overbilling on checkout invoices because tax was applied before discount and fractional discounts were truncated. Implement the corrected calculation.",
        "requirements": "Read price and discount_percent, apply discount using floating-point arithmetic before adding 10% tax, and format to exactly 2 decimal places.",
        "input_format": "Two numbers: price discount_percent",
        "output_format": "Final payable amount formatted to 2 decimal places.",
        "constraints": "0 <= price <= 10^6, 0 <= discount_percent <= 100",
        "sample_inputs": ["1000 20"],
        "sample_outputs": ["880.00"],
        "expected_concepts": ["Order of operations", "Floating point precision", "Debugging"],
        "skills_evaluated": ["Problem Solving & Communication"],
        "scoring_criteria": "Applies discount before tax without integer truncation and formats output to 2 decimal places.",
        "admin_notes": "Verify 250 with 15% discount yields 233.75.",
        "time_limit_seconds": 5,
        "starter_code": {k: EMPTY_STARTER_TEMPLATES[k] for k in ["Python", "JavaScript", "Java", "C++"]},
        "reference_solutions": {
            "Python": "def calculate_total(price: float, discount_pct: float) -> float:\n    discounted = price * (1.0 - discount_pct / 100.0)\n    return round(discounted * 1.10, 2)\n\nif __name__ == '__main__':\n    p, d = map(float, input().split())\n    print(f\"{calculate_total(p, d):.2f}\")\n",
        },
        "test_cases": [
            {"input_data": "1000 20", "expected_output": "880.00", "is_hidden": False, "explanation": "1000 - 20% = 800; +10% tax = 880.00.", "weight": 1},
            {"input_data": "250 15", "expected_output": "233.75", "is_hidden": True, "explanation": "250 * 0.85 * 1.10 = 233.75 (tests non-integer division).", "weight": 2},
        ],
    },
    {
        "title": "Build a Simple REST API Request Router",
        "category": "API development",
        "difficulty": "Intermediate",
        "language_tags": ["Python", "JavaScript"],
        "problem_statement": "Simulate a stateless REST API dispatcher for `/items` supporting `GET /items`, `POST /items <name>`, and returning appropriate HTTP status codes (`200`, `201 Created: <name>`, `400 Bad Request`, `404 Not Found`, `405 Method Not Allowed`).",
        "scenario": "You are designing lightweight route validation logic before wiring it to FastAPI or Express.",
        "requirements": "Parse Q request lines, validate route path `/items`, handle GET and POST payloads, and emit accurate HTTP status responses.",
        "input_format": "Line 1: number of requests Q. Next Q lines: METHOD PATH [BODY]",
        "output_format": "For each request print: STATUS_CODE MESSAGE",
        "constraints": "1 <= Q <= 50",
        "sample_inputs": ["3\nGET /items\nPOST /items Book\nDELETE /items"],
        "sample_outputs": ["200 []\n201 Created: Book\n405 Method Not Allowed"],
        "expected_concepts": ["HTTP Methods", "Status Codes", "Input Validation", "REST Routing"],
        "skills_evaluated": ["REST APIs", "FastAPI"],
        "scoring_criteria": "Correctly distinguishes 404 unknown route, 405 unsupported method, 400 empty POST body, and 201 Created.",
        "admin_notes": "Check path check runs before method check.",
        "time_limit_seconds": 5,
        "starter_code": {k: EMPTY_STARTER_TEMPLATES[k] for k in ["Python", "JavaScript"]},
        "reference_solutions": {
            "Python": "def handle_requests(requests):\n    items = []\n    outputs = []\n    for req in requests:\n        parts = req.strip().split(maxsplit=2)\n        method, path = parts[0], parts[1]\n        body = parts[2] if len(parts) > 2 else ''\n        if path != '/items':\n            outputs.append('404 Not Found')\n        elif method == 'GET':\n            outputs.append(f'200 {items}')\n        elif method == 'POST':\n            if not body.strip():\n                outputs.append('400 Bad Request')\n            else:\n                items.append(body.strip())\n                outputs.append(f'201 Created: {body.strip()}')\n        else:\n            outputs.append('405 Method Not Allowed')\n    return outputs\n\nif __name__ == '__main__':\n    q = int(input().strip())\n    reqs = [input() for _ in range(q)]\n    for line in handle_requests(reqs):\n        print(line)\n",
        },
        "test_cases": [
            {"input_data": "3\nGET /items\nPOST /items Book\nDELETE /items", "expected_output": "200 []\n201 Created: Book\n405 Method Not Allowed", "is_hidden": False, "explanation": "Covers GET, POST 201, and 405.", "weight": 2},
            {"input_data": "2\nPOST /items\nGET /unknown", "expected_output": "400 Bad Request\n404 Not Found", "is_hidden": True, "explanation": "Empty POST body returns 400; unknown route returns 404.", "weight": 2},
        ],
    },
    {
        "title": "Design a SQL Query for Top Student Records",
        "category": "Database and SQL",
        "difficulty": "Intermediate",
        "language_tags": ["SQL", "Python"],
        "problem_statement": "Given tables `students(id, name, branch)` and `scores(student_id, subject, marks)`, write a SQL query returning each branch's average score for branches with average >= 75, ordered highest first.",
        "scenario": "Academic advisors want a branch-level summary query filtering only high-performing cohorts.",
        "requirements": "Join `students` and `scores`, group by `branch`, filter aggregated averages using `HAVING`, and sort descending.",
        "input_format": "SQL query operating on `students` and `scores` tables.",
        "output_format": "Columns: branch, avg_marks (rounded to 2 decimals) ordered DESC.",
        "constraints": "Must use INNER JOIN, GROUP BY, HAVING, and ORDER BY.",
        "sample_inputs": ["Tables: students(id, name, branch), scores(student_id, subject, marks)"],
        "sample_outputs": ["Columns: branch, avg_marks (only branches with AVG >= 75, ordered highest first)"],
        "expected_concepts": ["JOIN", "GROUP BY", "HAVING", "Aggregate Functions", "ORDER BY"],
        "skills_evaluated": ["SQL", "PostgreSQL"],
        "scoring_criteria": "Must use JOIN, GROUP BY, HAVING AVG(...) >= 75, and ORDER BY DESC (not WHERE for aggregate filtering).",
        "admin_notes": "Reject queries trying to filter AVG inside WHERE instead of HAVING.",
        "time_limit_seconds": 5,
        "starter_code": {k: EMPTY_STARTER_TEMPLATES[k] for k in ["SQL", "Python"]},
        "reference_solutions": {
            "SQL": "SELECT s.branch, ROUND(AVG(sc.marks), 2) AS avg_marks\nFROM students s\nJOIN scores sc ON s.id = sc.student_id\nGROUP BY s.branch\nHAVING AVG(sc.marks) >= 75\nORDER BY avg_marks DESC;\n",
        },
        "test_cases": [
            {"input_data": "SELECT + JOIN + GROUP BY + HAVING", "expected_output": "JOIN,GROUP BY,HAVING,ORDER BY", "is_hidden": False, "explanation": "Query joins students and scores and filters aggregated groups with HAVING.", "weight": 2},
            {"input_data": "Aggregate AVG", "expected_output": "AVG", "is_hidden": True, "explanation": "Computes AVG(marks) correctly.", "weight": 1},
        ],
    },
    {
        "title": "Two-Sum Pair Index Finder",
        "category": "Algorithms",
        "difficulty": "Intermediate",
        "language_tags": ["Python", "JavaScript", "Java", "C", "C++"],
        "problem_statement": "Given an array of integers and a target sum, find two distinct indices (0-based) whose elements add up to target. Print `i j` (smaller index first) or `NONE`.",
        "scenario": "Optimize transaction reconciliation by matching complementary amounts in O(n) time instead of O(n^2) nested loops.",
        "requirements": "Return two distinct 0-based indices summing to target; handle duplicate values cleanly without reusing the same index.",
        "input_format": "Line 1: N target. Line 2: N space-separated integers.",
        "output_format": "Two 0-based indices separated by space, or NONE.",
        "constraints": "2 <= N <= 10^5. Aim for O(n) time using a hash map.",
        "sample_inputs": ["4 9\n2 7 11 15", "3 10\n1 2 3"],
        "sample_outputs": ["0 1", "NONE"],
        "expected_concepts": ["Hash Map lookup", "O(n) time complexity", "Complement calculation"],
        "skills_evaluated": ["Data Structures & Algorithms"],
        "scoring_criteria": "O(n) hash map approach preferred; must handle duplicate target/2 values like [3, 2, 3] target 6 -> 0 2.",
        "admin_notes": "Check that index 0 is not paired with itself.",
        "time_limit_seconds": 5,
        "starter_code": {k: EMPTY_STARTER_TEMPLATES[k] for k in ["Python", "JavaScript", "Java", "C", "C++"]},
        "reference_solutions": {
            "Python": "def two_sum(nums, target):\n    seen = {}\n    for i, x in enumerate(nums):\n        need = target - x\n        if need in seen:\n            return (seen[need], i)\n        seen[x] = i\n    return None\n\nif __name__ == '__main__':\n    n, target = map(int, input().split())\n    nums = list(map(int, input().split()))\n    res = two_sum(nums, target)\n    print(f\"{res[0]} {res[1]}\" if res else \"NONE\")\n",
        },
        "test_cases": [
            {"input_data": "4 9\n2 7 11 15", "expected_output": "0 1", "is_hidden": False, "explanation": "2 + 7 = 9 at indices 0 and 1.", "weight": 1},
            {"input_data": "3 10\n1 2 3", "expected_output": "NONE", "is_hidden": False, "explanation": "No pair sums to 10.", "weight": 1},
            {"input_data": "3 6\n3 2 3", "expected_output": "0 2", "is_hidden": True, "explanation": "Handles duplicate value at different indices without reusing index 0.", "weight": 2},
        ],
    },
]

COMMUNICATION_QUESTIONS_CATALOG = [
    {
        "assessment_type": "written",
        "title": "Reply to an Internship Recruiter",
        "prompt": "You received an email from a recruiter asking for your availability for a 20-minute Python/Backend Internship screening call this week and asking what project you are most proud of. Write a concise, professional reply.",
        "scenario_context": "Email response to an early-stage internship recruiter.",
        "difficulty": "Beginner",
        "estimated_minutes": 8,
        "skills_evaluated": ["Problem Solving & Communication"],
        "rubric": "Must include a polite greeting, clear time-slot availability, a concise description of one technical project and its outcome, and a courteous sign-off.",
        "sample_improved_response": (
            "Subject: Re: Python Backend Internship Screening Call\n\n"
            "Dear Priya,\n\n"
            "Thank you for reaching out regarding the Python Backend Internship opportunity. I would be glad to connect for a 20-minute screening call.\n\n"
            "I am available this Wednesday or Thursday between 2:00 PM and 5:00 PM IST (and can adjust if another window works better for your team).\n\n"
            "The project I am most proud of is a FastAPI Task Management API I built using Python, SQL, and automated pytest checks, where I designed relational tables and input validation to prevent invalid updates.\n\n"
            "Looking forward to speaking with you.\n\nBest regards,\nAarav Sharma"
        ),
        "practice_exercises": [
            "Practice writing 120-word recruiter replies with 2 concrete availability windows.",
            "Summarize one technical project in 2 sentences focusing on problem, stack, and result.",
        ],
    },
    {
        "assessment_type": "written",
        "title": "Write a Clear Project Description",
        "prompt": "Write a professional README-style project summary (100-180 words) for an application you built or are building, explaining the problem it solves, technologies used, and key technical features.",
        "scenario_context": "Portfolio or GitHub repository overview for engineering reviewers.",
        "difficulty": "Beginner",
        "estimated_minutes": 10,
        "skills_evaluated": ["Problem Solving & Communication"],
        "rubric": "Must clearly state the problem solved, core technologies used, specific implemented features, and use structured, readable prose.",
        "sample_improved_response": (
            "Student Marks & Analytics Tracker is a Python and SQL web application designed to help university instructors manage exam scores and identify students needing early support. "
            "Built with FastAPI on the backend, PostgreSQL for relational storage, and React for the dashboard, the system validates incoming CSV/form marks with Pydantic schemas and flags subject-level failures automatically. "
            "Key features include role-based access for instructors and students, automated average calculations, and visual cohort charts."
        ),
        "practice_exercises": [
            "Rewrite one of your existing project descriptions using Problem → Architecture → Key Features.",
        ],
    },
    {
        "assessment_type": "situational",
        "title": "Explain a Technical Project to a Non-Technical Person",
        "prompt": "Imagine a non-technical community partner asks: 'What does your software project actually do, and why should someone use it?' Explain it clearly without overwhelming jargon.",
        "scenario_context": "Stakeholder / client demo conversation.",
        "difficulty": "Beginner",
        "estimated_minutes": 8,
        "skills_evaluated": ["Problem Solving & Communication"],
        "rubric": "Must avoid unexplained acronyms, use an everyday analogy or clear user benefit, explain the workflow simply, and remain respectful and concise.",
        "sample_improved_response": (
            "Think of our project as a smart study advisor for students who don't know where to start. "
            "Instead of asking them to upload a resume, it chats with them for a few minutes to map out what they already know, gives a short check-up quiz to confirm those skills, and then builds a step-by-step learning plan toward their target job role."
        ),
        "practice_exercises": [
            "Explain 'REST API' or 'Database' in 3 sentences using zero technical acronyms.",
        ],
    },
    {
        "assessment_type": "situational",
        "title": "Handle a Technical Disagreement in a Team",
        "prompt": "A teammate insists on skipping automated tests to finish a hackathon feature faster, while you believe basic tests are needed to prevent demo crashes. Write how you would respond constructively.",
        "scenario_context": "Peer collaboration under a tight deadline.",
        "difficulty": "Intermediate",
        "estimated_minutes": 10,
        "skills_evaluated": ["Problem Solving & Communication"],
        "rubric": "Must acknowledge deadline pressure constructively, avoid blame, propose a practical compromise (e.g., smoke tests on critical paths), and focus on shared team goals.",
        "sample_improved_response": (
            "I completely agree we need to move fast to hit our demo deadline. At the same time, if login or submission breaks during the live demo, we'll lose more time debugging under pressure. "
            "How about a quick compromise: instead of full unit coverage on every UI helper, I'll spend 15 minutes writing 3 automated smoke tests for our core endpoints while you finish the frontend flow? That keeps us fast and protects the demo."
        ),
        "practice_exercises": [
            "Practice 'Acknowledge → Shared Goal → Practical Compromise' framing for team conflicts.",
        ],
    },
    {
        "assessment_type": "technical_explanation",
        "title": "Explain How a REST API Works",
        "prompt": "Explain clearly to a junior developer how a REST API works when a React frontend fetches data from a Python FastAPI backend and PostgreSQL database.",
        "scenario_context": "Technical mentoring or interview explanation.",
        "difficulty": "Intermediate",
        "estimated_minutes": 10,
        "skills_evaluated": ["Problem Solving & Communication"],
        "rubric": "Must explain HTTP request/response cycle (GET/POST, URL, headers/JSON), backend validation/business logic, database query, and HTTP status codes in logical order.",
        "sample_improved_response": (
            "When a React component needs data, it sends an HTTP request (such as GET /api/skills) with an authorization header to the FastAPI server. "
            "FastAPI validates the user's token and parameters using Pydantic, queries PostgreSQL for that student's rows, and serializes the result as JSON with a 200 OK status code. "
            "If validation fails or authentication is missing, FastAPI returns a 4xx status code with a clear error message so React can display feedback."
        ),
        "practice_exercises": [
            "Draw and narrate the request-response lifecycle for POST /api/login.",
        ],
    },
    {
        "assessment_type": "technical_explanation",
        "title": "Explain a Relational Database Relationship",
        "prompt": "Explain the difference between a primary key and a foreign key using a Students and Assessments example, and explain why foreign keys matter.",
        "scenario_context": "Technical interview conceptual question.",
        "difficulty": "Beginner",
        "estimated_minutes": 8,
        "skills_evaluated": ["Problem Solving & Communication"],
        "rubric": "Must define primary key (unique row identifier), foreign key (reference to parent primary key), and referential integrity (preventing orphaned assessment records).",
        "sample_improved_response": (
            "In a database, a primary key uniquely identifies every row in a table—for example, `id` in the `students` table. "
            "A foreign key in the `assessments` table, such as `student_id`, points back to `students.id` to link each assessment to an existing student. "
            "This enforces referential integrity, ensuring the database never stores orphaned assessment results for a student that doesn't exist."
        ),
        "practice_exercises": [
            "Write out a 1-to-many schema example with primary and foreign keys.",
        ],
    },
]

VOICE_QUESTIONS_CATALOG = [
    {
        "category": "Self Introduction",
        "title": "Introduce Yourself, Education & Career Goals",
        "prompt": "Introduce yourself in 45-60 seconds: mention your name, current education/branch, technical areas you enjoy, and what career path you are working toward.",
        "instructions": "Speak naturally at a steady pace. Click Start Recording, answer the prompt, then review/edit your transcript before submitting.",
        "difficulty": "Beginner",
        "estimated_minutes": 5,
        "skills_evaluated": ["Problem Solving & Communication"],
        "rubric": "Look for clear structure (present background -> key skills/projects -> future learning/career goal), relevant details, clear phrasing, and professional tone.",
        "sample_improved_response": (
            "Hello, I'm Aarav Sharma, a third-year Computer Science undergraduate. Over the past year I have focused on Python, SQL, and building REST APIs using FastAPI. "
            "Recently I built a student task tracker that helped me understand database relationships and input validation. "
            "My goal is to join a backend engineering internship where I can strengthen my system design skills and contribute to production APIs."
        ),
        "next_practice_prompt": "Describe a project you completed and what you learned from it.",
    },
    {
        "category": "Interview Practice",
        "title": "Describe a Project You Completed",
        "prompt": "Walk an interviewer through a project you built: what problem did it solve, what technologies did you use, and what was one challenge you overcame?",
        "instructions": "Use a simple structure: Problem -> Tools Used -> Challenge & Solution -> Outcome.",
        "difficulty": "Beginner",
        "estimated_minutes": 5,
        "skills_evaluated": ["Problem Solving & Communication"],
        "rubric": "Must identify a concrete problem, tools/technologies, a specific challenge/fix, and organize the answer logically.",
        "sample_improved_response": (
            "I built a CLI and web calculator while learning Python and JavaScript. The goal was to support multi-step expressions while catching invalid inputs cleanly. "
            "A challenge I faced was handling division by zero and malformed input without crashing; I solved it by separating parsing from calculation functions and writing edge-case checks. "
            "That taught me how modular functions make debugging much easier."
        ),
        "next_practice_prompt": "How do you approach learning a new technology?",
    },
    {
        "category": "Interview Practice",
        "title": "Why Should a Team Consider Your Application?",
        "prompt": "Explain what strengths, learning habits, and practical foundations make you a reliable contributor for an internship or junior role.",
        "instructions": "Focus on concrete habits and examples rather than vague claims.",
        "difficulty": "Intermediate",
        "estimated_minutes": 5,
        "skills_evaluated": ["Problem Solving & Communication"],
        "rubric": "Must cite specific habits or evidence (debugging persistence, project ownership, willingness to learn, collaboration) without exaggerated claims.",
        "sample_improved_response": (
            "First, I learn quickly by building small working prototypes rather than only reading documentation. For example, when learning FastAPI, I built a validated REST API within a week. "
            "Second, I test edge cases carefully and document my setup clearly so teammates can run my code easily. I'm eager to take feedback and grow steadily."
        ),
        "next_practice_prompt": "Explain a programming concept clearly.",
    },
    {
        "category": "Technical Speaking",
        "title": "Explain a Programming Concept Out Loud",
        "prompt": "Choose one core concept (such as Functions, Loops, OOP Classes, or SQL JOINs) and explain what it is and why developers use it.",
        "instructions": "Aim for clarity so a beginner classmate could understand it in under one minute.",
        "difficulty": "Beginner",
        "estimated_minutes": 5,
        "skills_evaluated": ["Problem Solving & Communication"],
        "rubric": "Must define the concept accurately, explain why it is useful (e.g., reusability, avoiding repetition, combining tables), and give a brief example.",
        "sample_improved_response": (
            "A function is a reusable block of code designed to perform a specific task. Instead of copying and pasting the same calculation in ten places, you write it once inside a function that accepts inputs and returns an output. "
            "For example, a `calculate_average(marks)` function makes code shorter, easier to read, and much simpler to fix if a formula changes."
        ),
        "next_practice_prompt": "Explain a technical bug you encountered and how you solved it.",
    },
    {
        "category": "Technical Speaking",
        "title": "Explain a Technical Problem and Your Solution",
        "prompt": "Describe a bug or technical roadblock you ran into while coding, how you diagnosed the root cause, and how you fixed it.",
        "instructions": "Focus on your debugging process (reproducing, inspecting logs/inputs, fixing, verifying).",
        "difficulty": "Intermediate",
        "estimated_minutes": 6,
        "skills_evaluated": ["Problem Solving & Communication"],
        "rubric": "Must describe the symptom, diagnostic step (logs, print/debugger, checking assumptions), root cause, and fix/verification.",
        "sample_improved_response": (
            "While building a Python API, a POST endpoint kept returning a 422 validation error even though my payload looked right. "
            "I inspected the FastAPI error detail and realized one field was sent as a string instead of a list. "
            "I updated the frontend state serialization and added a quick test case to confirm the endpoint accepted valid payloads."
        ),
        "next_practice_prompt": "Describe how you would communicate a project delay.",
    },
    {
        "category": "Workplace Communication",
        "title": "Communicate a Project Delay Professionally",
        "prompt": "You realize a feature you promised for tomorrow's team demo will take an extra day due to an unexpected database bug. Explain how you would update your mentor or manager.",
        "instructions": "Be transparent, state the impact clearly, and propose a concrete next step.",
        "difficulty": "Intermediate",
        "estimated_minutes": 5,
        "skills_evaluated": ["Problem Solving & Communication"],
        "rubric": "Must communicate early and honestly, explain the reason concisely without excuses, state what IS ready for the demo, and give a realistic revised ETA.",
        "sample_improved_response": (
            "Hi team, I wanted to give an early heads-up on the export feature scheduled for tomorrow's demo. "
            "While testing edge cases today, I hit a query bug with empty datasets that needs an extra day to fix properly. "
            "The main dashboard and filtering are already tested and ready for tomorrow's demo, and I will have the export fix ready for review by Thursday noon."
        ),
        "next_practice_prompt": "Introduce yourself, education & career goals.",
    },
]
