import asyncio
import os
import tempfile
import uuid

import httpx

# Point DEMO_SQLITE_PATH to a clean temporary file before importing app
_tmp_db = os.path.join(tempfile.gettempdir(), f"skillbridge_test_{uuid.uuid4().hex}.db")
os.environ["DEMO_SQLITE_PATH"] = _tmp_db
os.environ["SUPABASE_URL"] = ""
os.environ["SUPABASE_SERVICE_ROLE_KEY"] = ""
os.environ["AI_API_KEY"] = ""

from app.main import app  # noqa: E402


def test_health_check():
    async def run():
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
            resp = await client.get("/api/health")
            assert resp.status_code == 200
            body = resp.json()
            assert body["status"] == "ok"
            assert body["database_mode"] == "demo_sqlite"
            assert body["ai_mode"] == "demo"

    asyncio.run(run())


def test_end_to_end_student_journey_and_admin_restrictions():
    async def run():
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
            email = f"student_{uuid.uuid4().hex[:8]}@example.edu"
            # 1. Register student (attempting to pass role='admin' must still yield 'student')
            reg = await client.post(
                "/api/auth/register",
                json={
                    "full_name": "Priya Nair",
                    "email": email,
                    "password": "Password123!",
                    "college": "National Tech University",
                    "education_level": "Undergraduate",
                    "course_branch": "Computer Science",
                    "role": "admin",
                },
            )
            assert reg.status_code == 201
            reg_data = reg.json()
            assert reg_data["user"]["role"] == "student"
            token = reg_data["access_token"]
            headers = {"Authorization": f"Bearer {token}"}

            # 2. Verify student cannot access admin endpoints
            admin_attempt = await client.get("/api/admin/overview", headers=headers)
            assert admin_attempt.status_code == 403

            # 3. AI Skill Discovery adaptive flow
            start_chat = await client.post("/api/chat/start", json={"title": "My Discovery"}, headers=headers)
            assert start_chat.status_code == 200
            conv_id = start_chat.json()["conversation"]["id"]

            m1 = await client.post("/api/chat/message", json={"conversation_id": conv_id, "message": "I know Python"}, headers=headers)
            assert m1.status_code == 200
            assert "concepts" in m1.json()["ai_message"]["content"].lower()

            m2 = await client.post(
                "/api/chat/message",
                json={"conversation_id": conv_id, "message": "Variables, loops, functions and lists"},
                headers=headers,
            )
            assert m2.status_code == 200
            assert "project" in m2.json()["ai_message"]["content"].lower()

            m3 = await client.post(
                "/api/chat/message",
                json={"conversation_id": conv_id, "message": "Yes, I built a calculator using functions and conditionals, and I want to be a Python Developer."},
                headers=headers,
            )
            assert m3.status_code == 200

            # Generate structured skill profile
            gen_prof = await client.post(
                "/api/chat/generate-profile",
                json={"conversation_id": conv_id, "save_to_profile": True},
                headers=headers,
            )
            assert gen_prof.status_code == 200
            saved_skills = gen_prof.json()["saved_skills"]
            assert len(saved_skills) >= 1
            assert any(s["skill_name"] == "Python" for s in saved_skills)
            for sk in saved_skills:
                assert sk["validation_status"] != "Assessment-validated"

            # 4. Manual skill CRUD
            add_sk = await client.post(
                "/api/skills",
                json={
                    "skill_name": "SQL",
                    "category": "Databases",
                    "proficiency": "Beginner",
                    "concepts_known": ["SELECT", "WHERE"],
                    "practical_experience": "Course lab queries",
                    "projects_evidence": "",
                    "evidence_source": "Self-reported",
                },
                headers=headers,
            )
            assert add_sk.status_code == 201
            sql_id = add_sk.json()["skill"]["id"]

            upd_sk = await client.put(f"/api/skills/{sql_id}", json={"proficiency": "Intermediate"}, headers=headers)
            assert upd_sk.status_code == 200
            assert upd_sk.json()["skill"]["proficiency"] == "Intermediate"

            # 5. Assessment & Reassessment
            start_assess = await client.post(
                "/api/assessments/start",
                json={"skill_name": "Python", "difficulty": "Beginner"},
                headers=headers,
            )
            assert start_assess.status_code == 200
            a_data = start_assess.json()
            assess_id = a_data["assessment"]["id"]
            answers = []
            for q in a_data["questions"]:
                if q["question_type"] == "mcq":
                    answers.append({"question_id": q["id"], "answer_text": "set"})
                elif q["question_type"] == "true_false":
                    answers.append({"question_id": q["id"], "answer_text": "False"})
                else:
                    answers.append({"question_id": q["id"], "answer_text": "3 because sets remove duplicates and == checks value while is checks object identity in memory."})

            sub_assess = await client.post(
                "/api/assessments/submit",
                json={"assessment_id": assess_id, "answers": answers},
                headers=headers,
            )
            assert sub_assess.status_code == 200
            assert sub_assess.json()["updated_skill_status"] == "Assessment-validated"
            assert sub_assess.json()["result"]["percentage"] >= 70

            prof = (await client.get("/api/skills/profile", headers=headers)).json()["skills"]
            py_sk = next(s for s in prof if s["skill_name"] == "Python")
            assert py_sk["validation_status"] == "Assessment-validated"

            # 6. Career recommendations & select role
            recs = await client.get("/api/careers/recommendations", headers=headers)
            assert recs.status_code == 200
            rec_list = recs.json()["recommendations"]
            assert len(rec_list) >= 8
            py_role = next(r for r in rec_list if r["title"] == "Python Developer")

            sel = await client.post("/api/careers/select", json={"role_id": py_role["role_id"]}, headers=headers)
            assert sel.status_code == 200

            # 7. Generate personalized roadmap & toggle module completion
            rm = await client.post("/api/roadmaps/generate", json={"role_id": py_role["role_id"]}, headers=headers)
            assert rm.status_code == 200
            modules = rm.json()["roadmap"]["modules"]
            assert len(modules) >= 2
            mod_id = modules[0]["id"]

            prog_upd = await client.put("/api/roadmaps/progress", json={"module_id": mod_id, "is_completed": True}, headers=headers)
            assert prog_upd.status_code == 200
            assert prog_upd.json()["module"]["is_completed"] is True

            # 8. Projects recommendation & completion
            projs = await client.get("/api/projects", headers=headers)
            assert projs.status_code == 200
            first_proj = projs.json()["projects"][0]
            comp = await client.post(
                "/api/projects/complete",
                json={
                    "project_id": first_proj["id"],
                    "status": "completed",
                    "evidence_notes": "Built and tested locally.",
                    "repo_or_demo_url": "https://github.com/example/demo",
                },
                headers=headers,
            )
            assert comp.status_code == 200

            # 9. Reassessment on Python to verify baseline vs latest comparison
            re_assess = await client.post(
                "/api/assessments/start",
                json={"skill_name": "Python", "difficulty": "Beginner", "is_reassessment": True},
                headers=headers,
            )
            assert re_assess.status_code == 200
            re_data = re_assess.json()
            re_answers = []
            for q in re_data["questions"]:
                if q["question_type"] == "mcq":
                    re_answers.append({"question_id": q["id"], "answer_text": "set"})
                elif q["question_type"] == "true_false":
                    re_answers.append({"question_id": q["id"], "answer_text": "False"})
                else:
                    re_answers.append({"question_id": q["id"], "answer_text": "3 because sets remove duplicate items; == compares value equality while is compares object identity in memory."})
            re_sub = await client.post(
                "/api/assessments/submit",
                json={"assessment_id": re_data["assessment"]["id"], "answers": re_answers},
                headers=headers,
            )
            assert re_sub.status_code == 200

            # 10. Progress summary
            progress = await client.get("/api/progress", headers=headers)
            assert progress.status_code == 200
            p_data = progress.json()
            assert p_data["validated_skills_count"] >= 1
            assert p_data["completed_projects_count"] >= 1
            assert p_data["roadmap_summary"]["completed_modules"] >= 1
            py_comp = next(c for c in p_data["skill_comparisons"] if c["skill_name"] == "Python")
            assert py_comp["attempts"] == 2
            assert py_comp["improvement_delta"] is not None

            # 11. Opportunities filtering
            opps = await client.get("/api/opportunities?opportunity_type=Internship&skill=Python", headers=headers)
            assert opps.status_code == 200
            assert len(opps.json()["opportunities"]) >= 1
            assert all(o["is_sample"] is True for o in opps.json()["opportunities"])

            # 12. Demo Admin login & admin CRUD
            admin_login = await client.post(
                "/api/auth/login",
                json={"email": "admin@skillbridge.demo", "password": "AdminDemo123!"},
            )
            assert admin_login.status_code == 200
            admin_headers = {"Authorization": f"Bearer {admin_login.json()['access_token']}"}
            ov = await client.get("/api/admin/overview", headers=admin_headers)
            assert ov.status_code == 200
            assert ov.json()["counts"]["job_roles"] >= 8

            created_opp = await client.post(
                "/api/admin/opportunities",
                json={
                    "title": "Test Intern (Sample)",
                    "company": "Sample Org",
                    "opportunity_type": "Internship",
                    "role_category": "Python Developer",
                    "description": "Sample test internship listing.",
                    "required_skills": ["Python"],
                    "location": "Remote",
                    "eligibility": "CS students",
                    "is_sample": True,
                },
                headers=admin_headers,
            )
            assert created_opp.status_code == 200
            opp_id = created_opp.json()["opportunity"]["id"]
            del_opp = await client.delete(f"/api/admin/opportunities/{opp_id}", headers=admin_headers)
            assert del_opp.status_code == 200

    asyncio.run(run())


def test_upgraded_assessment_platform_and_admin_management():
    async def run():
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
            email = f"assess_{uuid.uuid4().hex[:8]}@example.edu"
            reg = await client.post(
                "/api/auth/register",
                json={
                    "full_name": "Kiran Patel",
                    "email": email,
                    "password": "Password123!",
                    "education_level": "Undergraduate",
                    "course_branch": "Computer Science",
                },
            )
            assert reg.status_code == 201
            headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}

            # 1. Assessment Categories Dashboard
            cats = await client.get("/api/assessments/categories", headers=headers)
            assert cats.status_code == 200
            cat_keys = [c["key"] for c in cats.json()["categories"]]
            assert set(cat_keys) == {"coding", "written_communication", "voice_communication"}

            # 2. Coding Assessment: list, inspect (no pre-written solution, no reference_solutions, no hidden test cases)
            cq_list = await client.get("/api/assessments/coding/questions?language=Python", headers=headers)
            assert cq_list.status_code == 200
            first_q = cq_list.json()["questions"][0]
            assert "reference_solutions" not in first_q
            assert "admin_notes" not in first_q
            assert "scoring_criteria" not in first_q
            assert "def find_duplicates" not in first_q["starter_code"]["Python"]

            detail = await client.get(f"/api/assessments/coding/questions/{first_q['id']}", headers=headers)
            assert detail.status_code == 200
            d_body = detail.json()
            assert "reference_solutions" not in d_body["question"]
            assert "admin_notes" not in d_body["question"]
            assert d_body["hidden_test_cases_count"] >= 1
            for tc in d_body["visible_test_cases"]:
                assert tc["is_hidden"] is False

            student_code = (
                "def find_duplicates(nums):\n"
                "    seen, dups = set(), set()\n"
                "    for n in nums:\n"
                "        if n in seen:\n"
                "            dups.add(n)\n"
                "        seen.add(n)\n"
                "    return sorted(dups)\n"
            )
            # In Demo Mode (no CODE_EXECUTION_API_URL), never fabricate passed tests
            run_res = await client.post(
                "/api/assessments/coding/run",
                json={"question_id": first_q["id"], "language": "Python", "source_code": student_code},
                headers=headers,
            )
            assert run_res.status_code == 200
            assert run_res.json()["tests_executed"] is False
            assert run_res.json()["passed_count"] == 0
            assert run_res.json()["total_count"] == len(d_body["visible_test_cases"])

            # Now test Isolated Sandbox Execution + AI Code Quality Evaluation
            from app.config import settings
            from app.schemas.assessments import CodingAIFeedbackOutput
            from app.services import coding_execution_service as ces
            from app.services.ai_service import ai_service

            orig_sandbox = settings.CODE_EXECUTION_API_URL
            orig_runner = ces._run_remote_piston
            orig_ai_key = settings.AI_API_KEY
            orig_chat_json = ai_service.chat_json
            try:
                settings.CODE_EXECUTION_API_URL = "https://sandbox.example.internal"
                settings.AI_API_KEY = "test-key"

                def fake_piston(lang, src, stdin_data, time_limit=5):
                    if "4 2 7 2 4 9" in stdin_data:
                        return "2 4", "", "ok"
                    if "1 2 3 4" in stdin_data:
                        return "NONE", "", "ok"
                    if "-3 -1 -3 -1 -1" in stdin_data:
                        return "-3 -1", "", "ok"
                    return "NONE", "", "ok"

                def fake_ai_json(system_prompt, messages, schema_cls, temperature=0.2):
                    if schema_cls is CodingAIFeedbackOutput:
                        return (
                            CodingAIFeedbackOutput(
                                code_quality_score=92.0,
                                problem_solving_feedback="Effective use of hash sets for O(n) duplicate detection.",
                                code_quality_feedback="Clean, idiomatic Python functions.",
                                readability_notes="Clear variable names.",
                                efficiency_notes="Avoids nested O(n^2) loops.",
                                time_complexity="O(n log n)",
                                space_complexity="O(n)",
                                edge_case_handling="Handles negative numbers and empty results.",
                                strengths=["Uses set lookup", "Clean function structure"],
                                improvements=["Add type hints and docstring"],
                                suggested_concepts=["Hash Set", "Sorting"],
                            ),
                            "live",
                        )
                    return None, "demo"

                ces._run_remote_piston = fake_piston
                ai_service.chat_json = fake_ai_json

                sub_res = await client.post(
                    "/api/assessments/coding/submit",
                    json={"question_id": first_q["id"], "language": "Python", "source_code": student_code},
                    headers=headers,
                )
                assert sub_res.status_code == 200
                sub_body = sub_res.json()
                assert sub_body["tests_executed"] is True
                assert sub_body["passed_count"] == d_body["total_test_cases_count"]
                assert sub_body["failed_count"] == 0
                assert sub_body["pass_percentage"] == 100.0
                assert sub_body["score"] >= 90.0
                assert sub_body["ai_feedback"]["feedback_mode"] == "live_ai"
                assert any(s["skill_name"] == "Python" and s["validated"] is True for s in sub_body["skills_demonstrated"])
                # Hidden test cases must NEVER leak expected output or input
                for tr in sub_body["test_results"]:
                    if tr["is_hidden"]:
                        assert tr["input_preview"] == "[Hidden Test Case]"
                        assert tr["expected_preview"] == "[Hidden]"
            finally:
                settings.CODE_EXECUTION_API_URL = orig_sandbox
                ces._run_remote_piston = orig_runner
                settings.AI_API_KEY = orig_ai_key
                ai_service.chat_json = orig_chat_json

            # Retrieve coding submission result (must still strip reference_solutions from question)
            saved_sub = await client.get(f"/api/assessments/coding/results/{sub_body['submission']['id']}", headers=headers)
            assert saved_sub.status_code == 200
            assert "reference_solutions" not in saved_sub.json()["question"]

            # 3. Written Communication Assessment
            comm_qs = await client.get("/api/assessments/communication/questions", headers=headers)
            assert comm_qs.status_code == 200
            comm_q = comm_qs.json()["questions"][0]

            comm_sub = await client.post(
                "/api/assessments/communication/submit",
                json={
                    "question_id": comm_q["id"],
                    "response_text": (
                        "Dear Recruiter, thank you for reaching out about the Python internship. "
                        "I am available Wednesday or Thursday afternoon for a 20-minute screening call. "
                        "The project I am most proud of is a FastAPI task manager with SQL validation and automated tests. "
                        "Best regards, Kiran Patel"
                    ),
                },
                headers=headers,
            )
            assert comm_sub.status_code == 200
            assert comm_sub.json()["overall_score"] >= 60.0
            assert "Clarity" in comm_sub.json()["criteria_scores"]

            # 4. Voice Communication Assessment (consent required)
            voice_qs = await client.get("/api/assessments/voice/questions", headers=headers)
            assert voice_qs.status_code == 200
            voice_q = voice_qs.json()["questions"][0]

            no_consent = await client.post(
                "/api/assessments/voice/submit",
                json={
                    "question_id": voice_q["id"],
                    "transcript": "Hello, I am Kiran.",
                    "duration_seconds": 10,
                    "transcription_source": "manual_fallback",
                    "consent_to_evaluate": False,
                },
                headers=headers,
            )
            assert no_consent.status_code == 400

            voice_sub = await client.post(
                "/api/assessments/voice/submit",
                json={
                    "question_id": voice_q["id"],
                    "transcript": (
                        "Hello, I am Kiran Patel, a third-year Computer Science student interested in backend engineering. "
                        "I have been learning Python, SQL, and REST APIs and built a calculator and task tracker project. "
                        "My career goal is to become a reliable Python Developer."
                    ),
                    "duration_seconds": 48,
                    "transcription_source": "browser_speech_api",
                    "consent_to_evaluate": True,
                },
                headers=headers,
            )
            assert voice_sub.status_code == 200
            assert voice_sub.json()["overall_score"] >= 60.0

            # 5. Verify Unified Results keep 3 separate category scores and only validated relevant skills
            unified = await client.get("/api/assessments/unified-results", headers=headers)
            assert unified.status_code == 200
            u_body = unified.json()
            assert u_body["coding_score"]["attempts"] == 1
            assert u_body["written_communication_score"]["attempts"] == 1
            assert u_body["voice_communication_score"]["attempts"] == 1
            assert u_body["overall_progress"]["completed_tracks"] == 3

            # Verify unrelated skills like Docker or React were NOT marked validated by communication/voice
            st_skills = (await client.get("/api/skills/profile", headers=headers)).json()["skills"]
            skill_names = {s["skill_name"] for s in st_skills}
            assert "Python" in skill_names
            assert "Problem Solving & Communication" in skill_names
            assert "Docker" not in skill_names
            assert "React" not in skill_names

            # 6. Admin Authorization & Assessment Management
            assert (await client.get("/api/admin/assessment-stats", headers=headers)).status_code == 403

            admin_login = await client.post(
                "/api/auth/login",
                json={"email": "admin@skillbridge.demo", "password": "AdminDemo123!"},
            )
            admin_headers = {"Authorization": f"Bearer {admin_login.json()['access_token']}"}

            stats = await client.get("/api/admin/assessment-stats", headers=admin_headers)
            assert stats.status_code == 200
            assert stats.json()["total_attempts"] >= 3

            # Admin creates, updates, adds test case, and deletes a coding question
            cq_create = await client.post(
                "/api/admin/coding-questions",
                json={
                    "title": "Sum Even Numbers",
                    "category": "Basic programming",
                    "difficulty": "Beginner",
                    "language_tags": ["Python"],
                    "problem_statement": "Compute the sum of even numbers in a list.",
                    "test_cases": [{"input_data": "1 2 3 4", "expected_output": "6", "is_hidden": False}],
                },
                headers=admin_headers,
            )
            assert cq_create.status_code == 200
            new_cq_id = cq_create.json()["coding_question"]["id"]

            cq_upd = await client.put(
                f"/api/admin/coding-questions/{new_cq_id}",
                json={
                    "title": "Sum Even Numbers (Updated)",
                    "category": "Basic programming",
                    "difficulty": "Intermediate",
                    "language_tags": ["Python", "JavaScript"],
                    "problem_statement": "Compute the sum of even numbers in an integer list.",
                },
                headers=admin_headers,
            )
            assert cq_upd.status_code == 200
            assert cq_upd.json()["coding_question"]["difficulty"] == "Intermediate"

            tc_add = await client.post(
                f"/api/admin/coding-questions/{new_cq_id}/test-cases",
                json={"input_data": "1 3 5", "expected_output": "0", "is_hidden": True},
                headers=admin_headers,
            )
            assert tc_add.status_code == 200
            assert (await client.delete(f"/api/admin/coding-questions/{new_cq_id}", headers=admin_headers)).status_code == 200

            # Admin creates & deletes communication + voice questions
            cm_add = await client.post(
                "/api/admin/communication-questions",
                json={
                    "assessment_type": "written",
                    "title": "Bug Report Summary",
                    "prompt": "Write a concise bug report with steps to reproduce.",
                    "difficulty": "Beginner",
                },
                headers=admin_headers,
            )
            assert cm_add.status_code == 200
            cm_id = cm_add.json()["communication_question"]["id"]
            assert (await client.delete(f"/api/admin/communication-questions/{cm_id}", headers=admin_headers)).status_code == 200

            vq_add = await client.post(
                "/api/admin/voice-questions",
                json={
                    "category": "Interview Practice",
                    "title": "Teamwork Example",
                    "prompt": "Describe a time you collaborated on a software task.",
                    "difficulty": "Beginner",
                },
                headers=admin_headers,
            )
            assert vq_add.status_code == 200
            vq_id = vq_add.json()["voice_question"]["id"]
            assert (await client.delete(f"/api/admin/voice-questions/{vq_id}", headers=admin_headers)).status_code == 200

    asyncio.run(run())


def test_role_based_access_control_admin_and_student_accounts():
    async def run():
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
            # 1. Login seeded demo student account and verify DB role
            st_login = await client.post(
                "/api/auth/login",
                json={"email": "student@skillbridge.demo", "password": "StudentDemo123!"},
            )
            assert st_login.status_code == 200
            st_body = st_login.json()
            assert st_body["user"]["role"] == "student"
            st_headers = {"Authorization": f"Bearer {st_body['access_token']}"}

            # Verify /api/auth/me returns student role
            st_me = await client.get("/api/auth/me", headers=st_headers)
            assert st_me.status_code == 200
            assert st_me.json()["role"] == "student"

            # Student can access student endpoints, CANNOT access admin endpoints
            assert (await client.get("/api/progress", headers=st_headers)).status_code == 200
            assert (await client.get("/api/admin/overview", headers=st_headers)).status_code == 403
            assert (await client.post("/api/admin/skills", json={"name": "Hack", "category": "Tools"}, headers=st_headers)).status_code == 403

            # 2. Login seeded demo admin account and verify DB role
            ad_login = await client.post(
                "/api/auth/login",
                json={"email": "admin@skillbridge.demo", "password": "AdminDemo123!"},
            )
            assert ad_login.status_code == 200
            ad_body = ad_login.json()
            assert ad_body["user"]["role"] == "admin"
            ad_headers = {"Authorization": f"Bearer {ad_body['access_token']}"}

            # Verify /api/auth/me returns admin role
            ad_me = await client.get("/api/auth/me", headers=ad_headers)
            assert ad_me.status_code == 200
            assert ad_me.json()["role"] == "admin"

            # Admin can access admin endpoints and CANNOT access student-only endpoints
            assert (await client.get("/api/admin/overview", headers=ad_headers)).status_code == 200
            assert (await client.get("/api/admin/assessment-stats", headers=ad_headers)).status_code == 200
            assert (await client.get("/api/progress", headers=ad_headers)).status_code == 403
            assert (await client.get("/api/skills/profile", headers=ad_headers)).status_code == 403
            assert (await client.post("/api/chat/start", json={"title": "Test"}, headers=ad_headers)).status_code == 403

            # Admin can manage skills, job roles, learning resources, and questions
            sk = await client.post("/api/admin/skills", json={"name": "GraphQL", "category": "Backend", "description": "API query language"}, headers=ad_headers)
            assert sk.status_code == 200
            sk_id = sk.json()["skill"]["id"]
            assert (await client.delete(f"/api/admin/skills/{sk_id}", headers=ad_headers)).status_code == 200

            res = await client.post(
                "/api/admin/resources",
                json={"skill_name": "Python", "title": "Python Docs", "resource_type": "documentation", "url": "https://docs.python.org/3/", "provider": "PSF"},
                headers=ad_headers,
            )
            assert res.status_code == 200
            res_id = res.json()["resource"]["id"]
            assert (await client.delete(f"/api/admin/resources/{res_id}", headers=ad_headers)).status_code == 200

    asyncio.run(run())


def test_live_job_vacancies_sync_security_and_personalized_matching(monkeypatch):
    from app.config import settings
    from app.services import job_sync_service
    from app.services.job_providers import validate_safe_http_url

    # 1. Strict HTTP/HTTPS URL validation
    assert validate_safe_http_url("https://remotive.com/remote-jobs/python-dev-123") == "https://remotive.com/remote-jobs/python-dev-123"
    assert validate_safe_http_url("http://boards.greenhouse.io/acme/jobs/42") == "http://boards.greenhouse.io/acme/jobs/42"
    assert validate_safe_http_url("javascript:alert(1)") == ""
    assert validate_safe_http_url("data:text/html,<script>alert(1)</script>") == ""
    assert validate_safe_http_url("vbscript:msgbox(1)") == ""
    assert validate_safe_http_url("/relative/path") == ""
    assert validate_safe_http_url("not-a-url") == ""

    # Prepare mock providers: one working (Remotive mock), one failing (Arbeitnow mock), one disabled (LinkedIn)
    remotive_batch = [
        {
            "provider_name": "Remotive",
            "provider_job_id": "rem-1001",
            "title": "Junior Python Backend Developer",
            "company": "OpenStack Labs",
            "company_logo_url": "",
            "opportunity_type": "Full-time",
            "employment_type": "Full-time",
            "work_mode": "Remote",
            "role_category": "Python Developer",
            "experience_level": "Entry Level",
            "description": "Build FastAPI services with Python, SQL, and REST APIs.",
            "required_skills": ["Python", "SQL", "FastAPI", "REST APIs"],
            "location": "Remote",
            "eligibility": "Open to early-career developers",
            "posting_date": "2026-04-01",
            "application_deadline": "",
            "application_url": "https://remotive.com/remote-jobs/python-backend-1001",
            "source_url": "https://remotive.com/remote-jobs/python-backend-1001",
            "source_label": "Remotive",
            "is_sample": False,
            "job_status": "Active",
            "expiry_date": "",
        },
        {
            "provider_name": "Remotive",
            "provider_job_id": "rem-1002",
            "title": "Software Engineering Intern (React & JS)",
            "company": "Frontend Studio",
            "company_logo_url": "",
            "opportunity_type": "Internship",
            "employment_type": "Internship",
            "work_mode": "Remote",
            "role_category": "Frontend Developer",
            "experience_level": "Internship / Student",
            "description": "Work on modern React and JavaScript web applications.",
            "required_skills": ["React", "JavaScript"],
            "location": "Remote",
            "eligibility": "Students and graduates",
            "posting_date": "2026-04-02",
            "application_deadline": "",
            "application_url": "https://remotive.com/remote-jobs/react-intern-1002",
            "source_url": "https://remotive.com/remote-jobs/react-intern-1002",
            "source_label": "Remotive",
            "is_sample": False,
            "job_status": "Active",
            "expiry_date": "",
        },
    ]

    class MockRemotive:
        name = "Remotive"
        def is_configured(self): return True
        def status_info(self): return {"provider": "Remotive", "configured": True, "mode": "live_public_api", "reason": "ok"}
        def fetch_jobs(self): return list(remotive_batch)

    class MockArbeitnowFailing:
        name = "Arbeitnow"
        def is_configured(self): return True
        def status_info(self): return {"provider": "Arbeitnow", "configured": True, "mode": "live_public_api", "reason": "ok"}
        def fetch_jobs(self): raise RuntimeError("Upstream timeout")

    class MockLinkedInDisabled:
        name = "LinkedIn"
        def is_configured(self): return False
        def status_info(self): return {"provider": "LinkedIn", "configured": False, "mode": "disabled", "reason": "Requires partner credentials."}
        def fetch_jobs(self): return []

    monkeypatch.setattr(job_sync_service, "get_registered_providers", lambda: [MockLinkedInDisabled(), MockRemotive(), MockArbeitnowFailing()])
    monkeypatch.setattr(settings, "JOB_SYNC_CRON_SECRET", "test-cron-secret-123")

    async def run():
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
            # 2. Seed student and admin tokens
            ad = await client.post("/api/auth/login", json={"email": "admin@skillbridge.demo", "password": "AdminDemo123!"})
            assert ad.status_code == 200
            ad_headers = {"Authorization": f"Bearer {ad.json()['access_token']}"}

            st = await client.post("/api/auth/login", json={"email": "student@skillbridge.demo", "password": "StudentDemo123!"})
            assert st.status_code == 200
            st_headers = {"Authorization": f"Bearer {st.json()['access_token']}"}

            # 3. Admin opportunity creation rejects unsafe javascript: URL
            bad_opp = await client.post(
                "/api/admin/opportunities",
                json={
                    "title": "Unsafe Job",
                    "company": "Test Co",
                    "opportunity_type": "Internship",
                    "role_category": "Python Developer",
                    "description": "Test desc",
                    "required_skills": ["Python"],
                    "location": "Remote",
                    "eligibility": "Students",
                    "application_url": "javascript:alert('xss')",
                },
                headers=ad_headers,
            )
            assert bad_opp.status_code == 400

            # 4. Protected cron endpoint rejects missing/wrong secret, accepts valid secret
            no_secret = await client.post("/api/opportunities/sync/cron")
            assert no_secret.status_code == 403
            bad_secret = await client.post("/api/opportunities/sync/cron", headers={"x-cron-secret": "wrong"})
            assert bad_secret.status_code == 403

            # 5. Admin triggers sync: Remotive inserts 2, Arbeitnow error logged without failing whole DB
            sync1 = await client.post("/api/admin/opportunities/sync", headers=ad_headers)
            assert sync1.status_code == 200
            log1 = sync1.json()["sync_log"]
            assert log1["status"] == "partial"
            assert log1["jobs_inserted"] == 2
            assert log1["jobs_updated"] == 0
            assert any(e["provider"] == "Arbeitnow" and e["level"] == "error" for e in log1["error_logs"])

            # 6. Second sync via cron endpoint is idempotent (updates 2, inserts 0 -> no duplicates)
            sync2 = await client.post("/api/opportunities/sync/cron", headers={"x-cron-secret": "test-cron-secret-123"})
            assert sync2.status_code == 200
            log2 = sync2.json()["sync_log"]
            assert log2["jobs_inserted"] == 0
            assert log2["jobs_updated"] == 2

            # 7. Grace-period reconciliation: remove rem-1002 and run sync -> Verification pending -> after 3 misses -> Closed
            remotive_batch.pop(1)
            sync3 = await client.post("/api/admin/opportunities/sync", headers=ad_headers)
            assert sync3.status_code == 200
            assert sync3.json()["sync_log"]["jobs_pending"] == 1
            await client.post("/api/admin/opportunities/sync", headers=ad_headers)
            await client.post("/api/admin/opportunities/sync", headers=ad_headers)

            # Verify sync logs endpoint
            logs_res = await client.get("/api/admin/opportunities/sync-logs", headers=ad_headers)
            assert logs_res.status_code == 200
            assert len(logs_res.json()["sync_logs"]) >= 5

            # 8. Student personalized job matching (Python + SQL skills, Python Developer selected)
            await client.post("/api/skills", json={"skill_name": "Python", "proficiency": "Intermediate", "concepts_known": ["Functions"]}, headers=st_headers)
            await client.post("/api/skills", json={"skill_name": "SQL", "proficiency": "Beginner", "concepts_known": ["SELECT"]}, headers=st_headers)
            recs = await client.get("/api/careers/recommendations", headers=st_headers)
            assert recs.status_code == 200
            py_role = next(r for r in recs.json()["recommendations"] if r["title"] == "Python Developer")
            await client.post("/api/careers/select", json={"role_id": py_role["role_id"]}, headers=st_headers)

            opps_res = await client.get("/api/opportunities", headers=st_headers)
            assert opps_res.status_code == 200
            body = opps_res.json()
            assert body["selected_role_title"] == "Python Developer"
            assert body["statistics"]["total_active_vacancies"] >= 1
            assert body["statistics"]["live_provider_count"] >= 1

            all_opps = body["opportunities"]
            rem_active = next(o for o in all_opps if o.get("provider_job_id") == "rem-1001")
            rem_closed = next(o for o in all_opps if o.get("provider_job_id") == "rem-1002")
            assert rem_closed["job_status"] == "Closed"
            assert rem_active["job_status"] == "Active"
            assert rem_active["application_url"] == "https://remotive.com/remote-jobs/python-backend-1001"
            assert rem_active["has_valid_application_url"] is True
            assert rem_active["matches_selected_role"] is True
            assert rem_active["relevance_score"] > 0
            assert "hiring probability" in rem_active["score_disclaimer"].lower()
            assert any(u["skill_name"] == "SQL" for u in rem_active["matching_unvalidated_skills"])

            # Filter by role=recommended returns matching Python Developer role
            rec_only = await client.get("/api/opportunities?role=recommended", headers=st_headers)
            assert rec_only.status_code == 200
            assert any(o.get("provider_job_id") == "rem-1001" for o in rec_only.json()["opportunities"])

    asyncio.run(run())
