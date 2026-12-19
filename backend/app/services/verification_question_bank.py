"""Curated & Parameterized Multi-Attempt Question Pools for 15-Question Adaptive Skill Verification.
Strict Level Taxonomy: Basic (5), Intermediate (5), Advanced (5) = 15 questions per attempt.
Covers all 7 required formats:
  1. mcq              - Multiple Choice Questions
  2. coding           - Practical coding / SQL writing task
  3. fill_in_blank    - Fill in the blanks
  4. missing_code     - Missing code sections
  5. predict_output   - Predict the output
  6. debugging        - Debugging questions
  7. conceptual       - Conceptual application questions

Python & SQL each provide 30+ completely distinct questions (10 Basic + 10 Intermediate + 10 Advanced)
so retakes draw zero repeated or near-duplicate questions even when AI_API_KEY is unconfigured (Demo Mode).
"""

from typing import Any, Dict, List


def _q(
    qtype: str,
    diff: str,
    concept: str,
    prompt: str,
    correct: str,
    explanation: str,
    *,
    code: str = "",
    options: List[str] = None,  # type: ignore[assignment]
    accepted: List[str] = None,  # type: ignore[assignment]
    rubric_keywords: List[str] = None,  # type: ignore[assignment]
    language: str = "Python",
    starter_code: str = "",
    test_cases: List[Dict[str, str]] = None,  # type: ignore[assignment]
    ast_rules: Dict[str, Any] = None,  # type: ignore[assignment]
) -> Dict[str, Any]:
    return {
        "question_type": qtype,
        "difficulty": diff,
        "concept": concept,
        "prompt": prompt,
        "code_snippet": code,
        "options": options or [],
        "correct_answer": correct,
        "accepted_answers": accepted or [correct],
        "rubric_keywords": rubric_keywords or [],
        "explanation": explanation,
        "language": language,
        "starter_code": starter_code,
        "test_cases": test_cases or [],
        "ast_rules": ast_rules or {},
    }


# =====================================================================
# PYTHON: 10 Basic + 10 Intermediate + 10 Advanced = 30 Distinct Questions
# =====================================================================
PYTHON_BANK: List[Dict[str, Any]] = [
    # --- BASIC (10) ---
    _q("mcq", "Basic", "Variables & Data Types", "Which built-in Python type represents an ordered, immutable sequence such as coordinates `(10, 20)`?", "tuple", "Tuples use parentheses and cannot be modified in-place after creation.", options=["list", "tuple", "set", "dict"]),
    _q("mcq", "Basic", "Operators", "What does the floor division operator `17 // 5` evaluate to in Python 3?", "3", "`//` discards the fractional remainder and returns the integer quotient `3`.", options=["3.4", "3", "2", "4"]),
    _q("fill_in_blank", "Basic", "Conditions", "Fill in the Python keyword used for an alternate branch after `if` when checking a second condition: `___ score >= 60:`", "elif", "Python spells `else if` concisely as `elif`.", accepted=["elif"]),
    _q("fill_in_blank", "Basic", "Strings", "Fill in the built-in function that returns the number of characters in string `'SkillBridge'`: `___('SkillBridge')`", "len", "`len()` returns the character count of a string or element count of a collection.", accepted=["len"]),
    _q("missing_code", "Basic", "Conditions & Modulo", "Complete the line so numbers divisible by 2 are printed:", "if n % 2 == 0:", "`n % 2 == 0` checks whether remainder after dividing by 2 is zero.", code="for n in [1, 2, 3, 4]:\n    ___\n        print(n)", accepted=["if n % 2 == 0:", "if n % 2 == 0", "if not n % 2:"]),
    _q("missing_code", "Basic", "Type Conversion", "Convert user text input `'42'` into an integer before arithmetic:", "int(raw)", "`int()` parses a numeric string into an integer object.", code="raw = '42'\nage = ___ + 1", accepted=["int(raw)"]),
    _q("predict_output", "Basic", "Operators & Strings", "What exact output does `print('Py' * 2 + '3')` display?", "PyPy3", "String multiplication repeats `'Py'` twice and `+` concatenates `'3'`.", code="print('Py' * 2 + '3')", accepted=["PyPy3"]),
    _q("debugging", "Basic", "Comparison Operator Bug", "The condition fails with `SyntaxError` because a single `=` was written. Write the fixed condition.", "if x == 10:", "Comparison requires `==`, whereas `=` performs variable assignment.", code="x = 10\nif x = 10:\n    print('ten')", accepted=["if x == 10:", "x == 10", "=="]),
    _q("conceptual", "Basic", "Data Types & Mutability", "Explain the practical difference between a Python `list` and a `tuple`, including when you would choose a tuple.", "A list is mutable (can append/remove items) while a tuple is immutable; use tuples for fixed records or dict keys.", "Immutability protects fixed grouped data from accidental edits and allows tuples to be hashable keys.", rubric_keywords=["mutable", "immutable", "list", "tuple"]),
    _q("coding", "Basic", "Conditions & Arithmetic", "Write a Python function `grade_label(score)` returning `'Pass'` when `score >= 75` and `'Retry'` otherwise.", "def grade_label(score):\n    return 'Pass' if score >= 75 else 'Retry'", "Check `score >= 75` and return `'Pass'` or `'Retry'`.", starter_code="def grade_label(score):\n    pass\n", ast_rules={"language": "Python", "function_name": "grade_label", "must_contain_any": ["if ", "75"], "must_return": True}),

    # --- INTERMEDIATE (10) ---
    _q("mcq", "Intermediate", "Dictionaries", "Which dictionary method retrieves `key` with a default fallback `0` without raising `KeyError`?", "scores.get(key, 0)", "`dict.get(k, default)` returns `default` when `k` is absent.", options=["scores.fetch(key, 0)", "scores.get(key, 0)", "scores[key] ?? 0", "scores.pop(key, 0)"]),
    _q("mcq", "Intermediate", "Exception Handling", "Which clause runs ONLY when the `try` block finishes without raising any exception?", "else", "`try ... except ... else` runs `else` cleanly only on success, before `finally`.", options=["finally", "else", "catch", "always"]),
    _q("fill_in_blank", "Intermediate", "Dictionaries & Loops", "Fill in the dictionary method that yields `(key, value)` pairs during iteration: `for k, v in counts.___():`", "items", "`dict.items()` unpacks key and value per entry.", accepted=["items", "items()"]),
    _q("fill_in_blank", "Intermediate", "List Methods", "Fill in the list method that removes and returns the last element (or element at index): `last = stack.___()`", "pop", "`list.pop()` removes and returns the final item in O(1).", accepted=["pop", "pop()"]),
    _q("missing_code", "Intermediate", "List Comprehensions", "Complete the comprehension to extract uppercase names longer than 3 letters:", "[n.upper() for n in names if len(n) > 3]", "Comprehensions combine transformation, iteration, and `if` filtering concisely.", code="names = ['Al', 'Rohan', 'Mia', 'Priya']\nres = ___", accepted=["[n.upper() for n in names if len(n) > 3]", "[name.upper() for name in names if len(name) > 3]"]),
    _q("missing_code", "Intermediate", "Exception Handling", "Catch division by zero safely inside `safe_div`:", "except ZeroDivisionError:", "Catch specific `ZeroDivisionError` rather than a bare `except:`.", code="def safe_div(a, b):\n    try:\n        return a / b\n    ___\n        return None", accepted=["except ZeroDivisionError:", "except ZeroDivisionError as e:", "except ZeroDivisionError"]),
    _q("predict_output", "Intermediate", "Lists & Aliasing", "What exact output does this snippet print?", "[1, 2, 99]", "`y = x` aliases the same list reference; mutating `y` also updates `x`.", code="x = [1, 2]\ny = x\ny.append(99)\nprint(x)", accepted=["[1, 2, 99]", "[1,2,99]"]),
    _q("debugging", "Intermediate", "Mutable Default Bug", "Every call shares the same list when `items` is omitted. Replace the parameter default cleanly.", "items=None", "Use `items=None` and initialize `items = []` inside the function body.", code="def add_tag(tag, items=[]):\n    items.append(tag)\n    return items", accepted=["items=None", "items: Optional[list] = None", "if items is None: items = []"]),
    _q("conceptual", "Intermediate", "Functions & Exception Handling", "Explain why `except ValueError:` is preferred over a bare `except:` when parsing user input.", "Specific exception handling avoids hiding unrelated bugs like KeyboardInterrupt or NameError and clarifies recovery logic.", "Narrow `except` blocks prevent silently swallowing unexpected system/code errors.", rubric_keywords=["specific", "bug", "error", "swallow", "unexpected"]),
    _q("coding", "Intermediate", "Functions, Lists & Conditionals", "Write a Python function `count_above_average(nums)` that returns `0` for an empty list, or counts items strictly greater than the list mean.", "def count_above_average(nums):\n    if not nums:\n        return 0\n    avg = sum(nums) / len(nums)\n    return sum(1 for n in nums if n > avg)", "Guard empty input before dividing `sum(nums) / len(nums)`.", starter_code="def count_above_average(nums):\n    pass\n", ast_rules={"language": "Python", "function_name": "count_above_average", "must_contain_any": ["sum(", "len(", "for "], "must_return": True}),

    # --- ADVANCED (10) ---
    _q("mcq", "Advanced", "Generators", "Why can iterating over a large file with a generator expression `(line.strip() for line in f)` prevent out-of-memory crashes?", "Generators yield one item lazily on demand instead of allocating the full list in RAM", "Generators compute each value lazily per `next()` call in O(1) memory.", options=["Generators compile Python loops directly to C machine code", "Generators yield one item lazily on demand instead of allocating the full list in RAM", "Generators automatically split work across CPU cores", "Generators store elements compressed on disk"]),
    _q("mcq", "Advanced", "Decorators & Metadata", "Which `functools` decorator preserves the wrapped function's `__name__` and `__doc__` inside a custom decorator?", "@wraps(fn)", "`@functools.wraps(func)` copies wrapped function metadata onto the wrapper.", options=["@lru_cache", "@wraps(fn)", "@partial", "@singledispatch"]),
    _q("fill_in_blank", "Advanced", "OOP Magic Methods", "Fill in the dunder method defining how an object evaluates when passed to `len(obj)`: `def ___(self):`", "__len__", "Implementing `__len__` makes custom containers work with built-in `len()`.", accepted=["__len__", "__len__(self)"]),
    _q("fill_in_blank", "Advanced", "Context Managers", "Fill in the protocol keyword guaranteeing cleanup of files or DB locks even if an exception occurs: `___ open('data.txt') as f:`", "with", "`with` invokes `__enter__` and guarantees `__exit__` cleanup.", accepted=["with"]),
    _q("missing_code", "Advanced", "Decorators", "Complete the wrapper return statement so the decorator forwards positional and keyword arguments:", "return func(*args, **kwargs)", "Using `*args, **kwargs` keeps decorators compatible with any callable signature.", code="def trace(func):\n    def wrapper(*args, **kwargs):\n        ___\n    return wrapper", accepted=["return func(*args, **kwargs)", "return func(*args,**kwargs)"]),
    _q("missing_code", "Advanced", "OOP Inheritance", "Call the parent class constructor properly inside `AdminUser.__init__`:", "super().__init__(name)", "`super().__init__(...)` invokes the base class initializer cleanly following MRO.", code="class AdminUser(User):\n    def __init__(self, name, level):\n        ___\n        self.level = level", accepted=["super().__init__(name)", "super(AdminUser, self).__init__(name)"]),
    _q("predict_output", "Advanced", "Closures & Late Binding", "What does `print([f() for f in funcs])` output when closures capture loop variable `i` without a default argument?", "[2, 2, 2]", "All closures look up the same final cell value `i == 2` when called after loop completion.", code="funcs = [lambda: i for i in range(3)]\nprint([f() for f in funcs])", accepted=["[2, 2, 2]", "[2,2,2]"]),
    _q("debugging", "Advanced", "Generator Exhaustion", "After finding `max(nums_gen)`, calling `sum(nums_gen)` unexpectedly returns `0`. Why, and how do you convert it to support multiple passes?", "Convert generator to list/tuple first", "Generators exhaust after a single pass; materialize `data = list(nums_gen)` when multiple passes are needed.", code="nums_gen = (x * 2 for x in range(4))\ntop = max(nums_gen)\ntotal = sum(nums_gen)", accepted=["list(nums_gen)", "convert generator to list", "generators exhaust after one iteration"]),
    _q("conceptual", "Advanced", "OOP Polymorphism vs Inheritance", "Explain when composition ('has-a') is safer than deep class inheritance ('is-a') in backend Python services.", "Composition swaps collaborating components cleanly without fragile parent-class coupling or MRO diamond complexity.", "Favoring composition reduces tight coupling across hierarchies and simplifies unit testing with mocks.", rubric_keywords=["composition", "coupling", "inheritance", "flexible", "test"]),
    _q("coding", "Advanced", "Practical Code Analysis & Dictionaries", "Write a Python function `group_scores_by_role(records)` taking a list of `(role, score)` tuples and returning a dict mapping each role to a list of its scores.", "def group_scores_by_role(records):\n    grouped = {}\n    for role, score in records:\n        grouped.setdefault(role, []).append(score)\n    return grouped", "Iterate `(role, score)` pairs and group scores per role via `setdefault` or `defaultdict(list)`.", starter_code="def group_scores_by_role(records):\n    pass\n", ast_rules={"language": "Python", "function_name": "group_scores_by_role", "must_contain_any": ["for ", "setdefault", "defaultdict", "if "], "must_return": True}),
]


# =====================================================================
# SQL: 10 Basic + 10 Intermediate + 10 Advanced = 30 Distinct Questions
# =====================================================================
SQL_BANK: List[Dict[str, Any]] = [
    # --- BASIC (10) ---
    _q("mcq", "Basic", "SELECT & DISTINCT", "Which SQL keyword eliminates duplicate rows from a query result set?", "DISTINCT", "`SELECT DISTINCT col` keeps each distinct value only once.", language="SQL", options=["UNIQUE", "DISTINCT", "SINGLE", "DEDUP"]),
    _q("mcq", "Basic", "WHERE & Operators", "Which operator checks whether a value falls inclusively within `[60, 100]`?", "BETWEEN 60 AND 100", "`BETWEEN` is inclusive of both boundary endpoints.", language="SQL", options=["RANGE 60 TO 100", "IN (60, 100)", "BETWEEN 60 AND 100", "WITHIN 60..100"]),
    _q("fill_in_blank", "Basic", "ORDER BY", "Fill in the sorting keyword to return highest scores first: `SELECT name, score FROM students ORDER BY score ___;`", "DESC", "`DESC` orders rows descending (largest to smallest).", language="SQL", accepted=["DESC"]),
    _q("fill_in_blank", "Basic", "Pattern Filtering", "Fill in the operator for wildcard matching: `SELECT * FROM skills WHERE name ___ 'Py%';`", "LIKE", "`LIKE` filters text patterns using `%` and `_`.", language="SQL", accepted=["LIKE", "ILIKE"]),
    _q("missing_code", "Basic", "WHERE Filtering", "Complete the `WHERE` condition to fetch active students with score at least 75:", "WHERE status = 'active' AND score >= 75", "Combine predicates using `WHERE` and `AND`.", language="SQL", code="SELECT full_name, score\nFROM students\n___;", accepted=["WHERE status = 'active' AND score >= 75", "WHERE score >= 75 AND status = 'active'", "WHERE status='active' AND score>=75"]),
    _q("missing_code", "Basic", "LIMIT & Sorting", "Return only the top 5 rows after ordering by score descending:", "LIMIT 5", "`LIMIT 5` caps output rows after sorting.", language="SQL", code="SELECT name, score FROM students\nORDER BY score DESC\n___;", accepted=["LIMIT 5"]),
    _q("predict_output", "Basic", "ORDER BY & OFFSET", "Given `scores = [55, 75, 88, 92]`, what single score is returned by `SELECT score FROM scores ORDER BY score DESC LIMIT 1 OFFSET 1;`?", "88", "Descending order is `92, 88, 75, 55`; skipping 1 (`OFFSET 1`) leaves `88`.", language="SQL", code="SELECT score FROM scores ORDER BY score DESC LIMIT 1 OFFSET 1;", accepted=["88"]),
    _q("debugging", "Basic", "NULL Comparison Bug", "The query returns 0 rows even when students have `mentor_id` missing. Fix the `WHERE` check.", "WHERE mentor_id IS NULL", "`= NULL` evaluates to UNKNOWN in three-valued SQL logic; use `IS NULL`.", language="SQL", code="SELECT id, full_name FROM students WHERE mentor_id = NULL;", accepted=["WHERE mentor_id IS NULL", "mentor_id IS NULL", "IS NULL"]),
    _q("conceptual", "Basic", "Primary vs Foreign Keys", "Explain the role of a `FOREIGN KEY` constraint between `enrollments.student_id` and `students.id`.", "It enforces referential integrity so an enrollment cannot point to a non-existent student id.", "Foreign keys prevent orphan child records across related tables.", language="SQL", rubric_keywords=["referential", "integrity", "parent", "exist", "link"]),
    _q("coding", "Basic", "SELECT, WHERE & ORDER BY", "Write a SQL query selecting `title, company, location` from `opportunities` where `employment_type = 'Internship'` ordered alphabetically by `company`.", "SELECT title, company, location FROM opportunities WHERE employment_type = 'Internship' ORDER BY company ASC;", "Filter with `WHERE` and sort with `ORDER BY company`.", language="SQL", starter_code="-- Write SQL query\n", ast_rules={"language": "SQL", "must_contain_all": ["select", "from", "where", "order by"]}),

    # --- INTERMEDIATE (10) ---
    _q("mcq", "Intermediate", "JOINs", "Which JOIN keeps every row from the left table and fills right-side columns with `NULL` when no match exists?", "LEFT JOIN", "`LEFT JOIN` preserves unmatched rows from the left relation.", language="SQL", options=["INNER JOIN", "LEFT JOIN", "CROSS JOIN", "NATURAL JOIN"]),
    _q("mcq", "Intermediate", "Aggregate Functions", "How does `COUNT(email)` behave differently from `COUNT(*)`?", "`COUNT(email)` excludes rows where `email IS NULL`, while `COUNT(*)` counts all rows", "Column-specific aggregates skip NULLs cleanly.", language="SQL", options=["They always return identical counts", "`COUNT(email)` excludes rows where `email IS NULL`, while `COUNT(*)` counts all rows", "`COUNT(email)` throws an error on NULLs", "`COUNT(*)` sums numeric columns"]),
    _q("fill_in_blank", "Intermediate", "GROUP BY & HAVING", "Fill in the clause that filters aggregated groups: `SELECT course, COUNT(*) FROM students GROUP BY course ___ COUNT(*) > 5;`", "HAVING", "`HAVING` filters grouped aggregates after `GROUP BY` runs.", language="SQL", accepted=["HAVING"]),
    _q("fill_in_blank", "Intermediate", "Conditional Expressions", "Fill in the SQL branching expression inside `SELECT`: `SELECT score, ___ WHEN score >= 75 THEN 'Verified' ELSE 'Retry' END FROM attempts;`", "CASE", "`CASE WHEN ... THEN ... ELSE ... END` evaluates conditional values per row.", language="SQL", accepted=["CASE"]),
    _q("missing_code", "Intermediate", "INNER JOIN", "Complete the `ON` join condition linking `enrollments` (`e`) and `courses` (`c`):", "ON e.course_id = c.id", "Match the child foreign key `e.course_id` to parent primary key `c.id`.", language="SQL", code="SELECT e.student_id, c.title\nFROM enrollments e\nINNER JOIN courses c ___;", accepted=["ON e.course_id = c.id", "ON c.id = e.course_id", "ON enrollments.course_id = courses.id"]),
    _q("missing_code", "Intermediate", "Aggregations", "Compute the average score rounded or aliased as `avg_score` per skill:", "GROUP BY skill_name", "Non-aggregated select columns must be included in `GROUP BY`.", language="SQL", code="SELECT skill_name, AVG(score_percentage) AS avg_score\nFROM skill_verification_attempts\n___;", accepted=["GROUP BY skill_name"]),
    _q("predict_output", "Intermediate", "GROUP BY Sum", "Rows in `payments`: `(user=1, amt=20)`, `(user=1, amt=30)`, `(user=2, amt=50)`. What does `SUM(amt)` return for `user = 1`?", "50", "Grouping by `user` sums `20 + 30 = 50`.", language="SQL", code="SELECT user_id, SUM(amt) FROM payments GROUP BY user_id HAVING user_id = 1;", accepted=["50"]),
    _q("debugging", "Intermediate", "Missing GROUP BY Error", "This query raises a grouping error because `department` appears outside an aggregate function. Write the missing clause.", "GROUP BY department", "All non-aggregated SELECT expressions must appear in `GROUP BY`.", language="SQL", code="SELECT department, MAX(salary)\nFROM employees\nORDER BY MAX(salary) DESC;", accepted=["GROUP BY department"]),
    _q("conceptual", "Intermediate", "WHERE vs HAVING", "Explain why aggregate functions like `AVG(score) >= 75` belong in `HAVING` rather than `WHERE`.", "WHERE executes per row before grouping; HAVING executes after GROUP BY so group-level aggregates exist.", "Row filtering runs prior to group aggregation in SQL execution order.", language="SQL", rubric_keywords=["before", "after", "row", "group", "aggregate"]),
    _q("coding", "Intermediate", "JOIN & GROUP BY", "Write a SQL query joining `students s` and `results r` on `r.student_id = s.id` to return `s.full_name` and `AVG(r.score) AS avg_score` for averages >= 75.", "SELECT s.full_name, AVG(r.score) AS avg_score FROM students s JOIN results r ON r.student_id = s.id GROUP BY s.id, s.full_name HAVING AVG(r.score) >= 75;", "Combine `JOIN`, `GROUP BY`, `AVG`, and `HAVING`.", language="SQL", starter_code="-- Write JOIN + GROUP BY query\n", ast_rules={"language": "SQL", "must_contain_all": ["select", "from", "join", "group by", "avg"]}),

    # --- ADVANCED (10) ---
    _q("mcq", "Advanced", "Window Functions", "Unlike `GROUP BY`, what does a SQL window function (`ROW_NUMBER() OVER (...)`) preserve?", "All individual detail rows alongside the computed rank or aggregate value", "Window functions compute calculations over row partitions without collapsing rows.", language="SQL", options=["It drops rows with ties automatically", "All individual detail rows alongside the computed rank or aggregate value", "It deletes duplicate primary keys", "It converts NULL values to zeros"]),
    _q("mcq", "Advanced", "Query Optimization", "Why can applying a function like `WHERE LOWER(email) = 'a@b.com'` prevent Postgres/MySQL from using a normal B-tree index on `email`?", "Wrapping the indexed column in a function disables standard index range lookups unless a functional/expression index exists", "SARGable predicates keep the indexed column bare on one side of the comparison.", language="SQL", options=["B-tree indexes do not support text columns", "Wrapping the indexed column in a function disables standard index range lookups unless a functional/expression index exists", "LOWER triggers a cross join", "Indexes only optimize ORDER BY clauses"]),
    _q("fill_in_blank", "Advanced", "Common Table Expressions", "Fill in the keyword that begins a CTE (Common Table Expression): `___ ranked AS (SELECT ... FROM attempts) SELECT * FROM ranked;`", "WITH", "`WITH` defines named temporary result sets (CTEs) scoped to a single query.", language="SQL", accepted=["WITH"]),
    _q("fill_in_blank", "Advanced", "Window Partitioning", "Fill in the clause inside `OVER (...)` that groups rows separately per student without collapsing rows: `OVER (___ BY student_id ORDER BY score DESC)`", "PARTITION", "`PARTITION BY` creates independent window frames per group.", language="SQL", accepted=["PARTITION", "PARTITION BY"]),
    _q("missing_code", "Advanced", "Correlated Subquery / Scalar Subquery", "Complete the scalar subquery to retrieve attempts scoring above the overall mean:", "SELECT AVG(score_percentage) FROM skill_verification_attempts", "Scalar subqueries return one numeric summary value usable in `WHERE`.", language="SQL", code="SELECT student_id, skill_name, score_percentage\nFROM skill_verification_attempts\nWHERE score_percentage > (___);", accepted=["SELECT AVG(score_percentage) FROM skill_verification_attempts", "SELECT AVG(score_percentage) FROM attempts"]),
    _q("missing_code", "Advanced", "Upsert / Conflict Handling", "In PostgreSQL, handle unique conflicts on `(student_id, skill_name)` safely inside `INSERT INTO student_skills ...`:", "ON CONFLICT (student_id, skill_name) DO UPDATE", "`ON CONFLICT ... DO UPDATE` guarantees atomic idempotent upserts without duplicates.", language="SQL", code="INSERT INTO student_skills (student_id, skill_name, validated_score)\nVALUES ('1', 'SQL', 85)\n___\nSET validated_score = EXCLUDED.validated_score;", accepted=["ON CONFLICT (student_id, skill_name) DO UPDATE", "ON CONFLICT (student_id, skill_name)"]),
    _q("predict_output", "Advanced", "Window RANK vs DENSE_RANK", "Given descending scores `[95, 95, 80]`, what rank number does `DENSE_RANK()` assign to `80`?", "2", "`DENSE_RANK()` leaves no gaps after ties: `95 -> 1`, `95 -> 1`, `80 -> 2`.", language="SQL", code="SELECT score, DENSE_RANK() OVER (ORDER BY score DESC) FROM results;", accepted=["2"]),
    _q("debugging", "Advanced", "NOT IN with NULL Pitfall", "This `NOT IN (subquery)` returns ZERO rows whenever `blocked_users` contains even a single `NULL` `user_id`. Rewrite using `NOT EXISTS` or filter `IS NOT NULL`.", "WHERE user_id IS NOT NULL", "`x NOT IN (1, NULL)` evaluates to UNKNOWN; filter `IS NOT NULL` or use `NOT EXISTS`.", language="SQL", code="SELECT * FROM students\nWHERE id NOT IN (SELECT user_id FROM blocked_users);", accepted=["WHERE user_id IS NOT NULL", "NOT EXISTS", "user_id IS NOT NULL"]),
    _q("conceptual", "Advanced", "CTE vs Subquery & Indexing", "Explain how CTEs improve readability and what an `EXPLAIN ANALYZE` Seq Scan indicates on a multi-million row filtered table.", "CTEs break complex multi-step queries into readable named stages; a Seq Scan shows the planner scanned the entire table, often remedied by adding a targeted index.", "Understanding `EXPLAIN ANALYZE` prevents full table scans on hot filter columns.", language="SQL", rubric_keywords=["cte", "index", "scan", "readability", "explain"]),
    _q("coding", "Advanced", "CTE & Window Ranking", "Write a SQL query using a CTE (`WITH`) and `ROW_NUMBER() OVER (PARTITION BY skill_name ORDER BY score_percentage DESC)` to find each student's top attempt per skill.", "WITH ranked AS (\n  SELECT student_id, skill_name, score_percentage,\n         ROW_NUMBER() OVER (PARTITION BY skill_name ORDER BY score_percentage DESC) AS rn\n  FROM skill_verification_attempts\n)\nSELECT * FROM ranked WHERE rn = 1;", "Use `WITH`, `ROW_NUMBER() OVER (PARTITION BY ... ORDER BY ...)`, and filter `WHERE rn = 1`.", language="SQL", starter_code="-- Write CTE + window function query\n", ast_rules={"language": "SQL", "must_contain_all": ["with", "over", "partition by", "select"]}),
]


def _make_generic_3level_pool(skill_name: str) -> List[Dict[str, Any]]:
    """Builds 18+ distinct Basic/Intermediate/Advanced questions for any arbitrary skill so every student
    gets 5 Basic + 5 Intermediate + 5 Advanced questions covering all 7 types under one standardized blueprint."""
    sk = skill_name.strip()
    return [
        # Basic (6)
        _q("mcq", "Basic", f"{sk} Core Syntax", f"Which practice establishes reliable foundational mastery in {sk}?", "Practicing core constructs and verifying edge cases", f"Hands-on reasoning and boundary verification confirm practical {sk} basics.", options=["Memorizing docs blindly", "Practicing core constructs and verifying edge cases", "Skipping error checks", "Hardcoding expected outputs"]),
        _q("mcq", "Basic", f"{sk} Debugging Fundamentals", f"What is the best first action when a {sk} component fails unexpectedly?", "Reproduce with a minimal test input and read the exact error trace", "Minimal reproduction quickly isolates the root cause.", options=["Delete the file", "Reproduce with a minimal test input and read the exact error trace", "Disable all assertions", "Guess randomly"]),
        _q("fill_in_blank", "Basic", f"{sk} Testing Terminology", f"Fill in the standard term for automated tests verifying a single function or unit in {sk}: `___ test`.", "unit", "Unit tests verify single behaviors cleanly.", accepted=["unit"]),
        _q("missing_code", "Basic", f"{sk} Empty Input Guard", f"Complete the early-return guard when `items` is empty in a {sk} utility:", "if not items: return []", "Checking empty collections prevents downstream crashes.", code="def clean(items):\n    ___\n    return [x for x in items]", accepted=["if not items: return []", "if not items:", "if len(items) == 0: return []"]),
        _q("predict_output", "Basic", f"{sk} Threshold Check", "Trace this check: `score = 80`. What exact label prints when passing threshold is `75`?", "Verified", "`80 >= 75` evaluates True -> `'Verified'`.", code="score = 80\nprint('Verified' if score >= 75 else 'Not Verified')", accepted=["Verified"]),
        _q("debugging", "Basic", f"{sk} Zero Guard", "This calculation throws ZeroDivisionError when `total` is `0`. Write the guard condition.", "if total == 0: return 0", "Never divide by `total` before checking `total != 0`.", code="def pct(ok, total):\n    return (ok / total) * 100", accepted=["if total == 0: return 0", "if not total: return 0", "total == 0"]),
        # Intermediate (6)
        _q("mcq", "Intermediate", f"{sk} State & Lookups", f"Why should lookup maps or hash structures be used for repeated lookups in {sk}?", "Average O(1) lookup outperforms repeated O(n) linear scans", "Hash-based lookups scale much better as collections grow.", options=["Arrays never support searching", "Average O(1) lookup outperforms repeated O(n) linear scans", "Maps delete duplicates silently on read", "Loops cannot iterate strings"]),
        _q("fill_in_blank", "Intermediate", f"{sk} Input Validation", f"Fill in the security boundary term for rejecting malformed payloads in {sk} services: `input ___`.", "validation", "Strict schema/input validation guards APIs and databases.", accepted=["validation", "sanitization"]),
        _q("missing_code", "Intermediate", f"{sk} Safe Key Lookup", "Complete `.get` fallback so missing `'role'` returns `'student'`:", "get('role', 'student')", "`dict.get(key, default)` avoids runtime KeyErrors.", code="role = user.___", accepted=["get('role', 'student')", "get(\"role\", \"student\")", "get"]),
        _q("predict_output", "Intermediate", f"{sk} Pass Boundary", "Given `correct = 11` of `15` (`73.3%`), what verification status prints under a 75% threshold?", "Not Verified", "`73.3 < 75.0`, so verification requires >= 12/15 (`>= 75%`).", code="pct = round((11 / 15) * 100, 1)\nprint('Verified' if pct >= 75 else 'Not Verified')", accepted=["Not Verified"]),
        _q("conceptual", "Intermediate", f"{sk} Separation of Concerns", f"Why is separating data persistence, business rules, and UI formatting essential in {sk} engineering?", "It isolates side effects, prevents duplicated validation logic, and keeps modules independently testable.", "Clean boundaries simplify debugging, testing, and scaling.", rubric_keywords=["separate", "test", "logic", "modular", "maintain"]),
        _q("coding", "Intermediate", f"{sk} Data Filtering", f"Write a Python helper `filter_verified(records)` returning items from a list of dicts where `item.get('score', 0) >= 75`.", "def filter_verified(records):\n    return [r for r in records if r.get('score', 0) >= 75]", "Filter dicts checking `score >= 75` cleanly.", starter_code="def filter_verified(records):\n    pass\n", ast_rules={"language": "Python", "function_name": "filter_verified", "must_contain_any": ["75", "for "], "must_return": True}),
        # Advanced (6)
        _q("mcq", "Advanced", f"{sk} Idempotency & Concurrency", f"What makes an API or sync operation in {sk} genuinely idempotent?", "Running the same operation multiple times yields the same persisted state without duplicate side effects", "Idempotency prevents duplicate rows on retries or overlapping jobs.", options=["Running faster than 10ms", "Running the same operation multiple times yields the same persisted state without duplicate side effects", "Disabling database unique constraints", "Suppressing all HTTP error codes"]),
        _q("fill_in_blank", "Advanced", f"{sk} Complexity Analysis", f"Fill in the standard notation describing worst-case time/space scaling in {sk}: `Big-___`.", "O", "Big-O characterizes asymptotic growth.", accepted=["O", "o", "Big-O"]),
        _q("missing_code", "Advanced", f"{sk} Deduplication Set", "Complete the lookup check to keep only unseen normalized prompts:", "if norm not in seen:", "Tracking seen hashes/normalized signatures in a set avoids O(n^2) duplicate scans.", code="seen = set()\nfor q in candidates:\n    norm = q.strip().lower()\n    ___\n        seen.add(norm)", accepted=["if norm not in seen:", "if norm not in seen"]),
        _q("predict_output", "Advanced", f"{sk} Deduplication Count", "If `hashes = {'a', 'b'}` and you add `'a'` then `'c'`, what does `len(hashes)` print?", "3", "Sets ignore duplicates, leaving `{'a', 'b', 'c'}`.", accepted=["3"]),
        _q("debugging", "Advanced", f"{sk} Case-Sensitivity Bug", "Skill matching treats `'Python'` and `'python'` as duplicates in the database, causing unique constraint errors. How should comparison normalize both strings?", ".lower()", "Compare normalized `.strip().lower()` values consistently.", code="def same(a, b):\n    return a == b", accepted=[".lower()", "lower()", ".casefold()"]),
        _q("conceptual", "Advanced", f"{sk} Reliability & Security Design", f"Explain why verification scores and external sandbox execution in a {sk} assessment platform must live on the backend rather than the React frontend.", "Frontend state can be manipulated in DevTools; keeping grading keys, execution sandboxes, and DB writes server-side enforces integrity and student data isolation.", "Backend authorization and hidden answer keys prevent tampering.", rubric_keywords=["backend", "tamper", "security", "server", "client"]),
    ]


# Reuse deep specialized specs + level upgrade for JS/React/HTML/CSS/FastAPI from earlier or load cleanly
def get_curated_pool_for_skill(skill_name: str) -> List[Dict[str, Any]]:
    key = skill_name.strip().lower()
    if key == "python":
        return PYTHON_BANK
    if key in ("sql", "postgresql"):
        return SQL_BANK
    from app.services.verification_question_bank_extra import EXTRA_POOLS  # lazy import avoids clutter
    if key in EXTRA_POOLS:
        return EXTRA_POOLS[key]
    return _make_generic_3level_pool(skill_name)
