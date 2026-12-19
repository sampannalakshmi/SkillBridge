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

            # Generate structured skill profile -> records CLAIMED skills only (NOT added to Verified My Skills)
            gen_prof = await client.post(
                "/api/chat/generate-profile",
                json={"conversation_id": conv_id, "save_to_profile": True},
                headers=headers,
            )
            assert gen_prof.status_code == 200
            assert gen_prof.json()["saved_skills"] == []
            claimed_skills = gen_prof.json()["claimed_skills"]
            assert len(claimed_skills) >= 1
            assert any(s["skill_name"] == "Python" for s in claimed_skills)
            for sk in claimed_skills:
                assert sk["verification_status"] == "Claimed"

            # 4. Manual claimed skill CRUD (never self-marks Verified)
            add_sk = await client.post(
                "/api/skills/claim",
                json={
                    "skill_name": "SQL",
                    "category": "Databases",
                    "stated_proficiency": "Beginner",
                    "concepts_known": ["SELECT", "WHERE"],
                    "practical_experience": "Course lab queries",
                    "projects_evidence": "",
                },
                headers=headers,
            )
            assert add_sk.status_code == 201
            assert add_sk.json()["claimed_skill"]["verification_status"] == "Claimed"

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


def test_ai_discovery_claimed_skills_15q_verification_retakes_and_career_progress(monkeypatch):
    from app.db_repo import repo
    from app.services import skill_verification_service
    from app.services.ai_service import ai_service

    # Unit check: normalized deduplication & semantic near-duplicate rejection
    seen = [
        {
            "prompt": "Which SQL clause filters groups after GROUP BY has been applied?",
            "code_snippet": "",
            "concept": "GROUP BY",
            "normalized_prompt": skill_verification_service.normalize_prompt_for_dedup(
                "Which SQL clause filters groups after GROUP BY has been applied?"
            ),
            "question_hash": skill_verification_service.compute_question_hash(
                "Which SQL clause filters groups after GROUP BY has been applied?", "", "GROUP BY"
            ),
        }
    ]
    assert skill_verification_service.is_near_duplicate(
        {"prompt": "Which SQL clause filters rows after GROUP BY has been applied?", "concept": "GROUP BY"},
        seen,
    )
    assert not skill_verification_service.is_near_duplicate(
        {"prompt": "Explain Python generator memory efficiency using yield.", "concept": "Generators"},
        seen,
    )

    async def run():
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
            # Register two isolated students A and B
            email_a = f"verify_a_{uuid.uuid4().hex[:8]}@example.edu"
            reg_a = await client.post(
                "/api/auth/register",
                json={"full_name": "Ananya Verma", "email": email_a, "password": "Password123!"},
            )
            assert reg_a.status_code == 201
            headers_a = {"Authorization": f"Bearer {reg_a.json()['access_token']}"}

            email_b = f"verify_b_{uuid.uuid4().hex[:8]}@example.edu"
            reg_b = await client.post(
                "/api/auth/register",
                json={"full_name": "Bharat Rao", "email": email_b, "password": "Password123!"},
            )
            assert reg_b.status_code == 201
            headers_b = {"Authorization": f"Bearer {reg_b.json()['access_token']}"}

            # 1. Student A says: "I know Python and SQL basics."
            ch = await client.post("/api/chat/start", json={"title": "Discovery"}, headers=headers_a)
            conv_id = ch.json()["conversation"]["id"]
            msg = await client.post(
                "/api/chat/message",
                json={"conversation_id": conv_id, "message": "I know Python and SQL basics."},
                headers=headers_a,
            )
            assert msg.status_code == 200

            gen = await client.post(
                "/api/chat/generate-profile",
                json={"conversation_id": conv_id, "save_to_profile": True},
                headers=headers_a,
            )
            assert gen.status_code == 200
            gen_body = gen.json()
            assert gen_body["saved_skills"] == []
            claimed_names = {c["skill_name"] for c in gen_body["claimed_skills"]}
            assert {"Python", "SQL"}.issubset(claimed_names)
            for c in gen_body["claimed_skills"]:
                assert c["verification_status"] == "Claimed"
                assert "/assessment/skill-test?skill=" in c["assessment_route"]

            # 2. Verify Claimed Skills are NOT in Verified My Skills and give 0% Career Readiness
            sk_prof = (await client.get("/api/skills/profile", headers=headers_a)).json()
            assert sk_prof["skills"] == []
            assert len(sk_prof["claimed_skills"]) >= 2

            recs0 = (await client.get("/api/careers/recommendations", headers=headers_a)).json()["recommendations"]
            py_dev_0 = next(r for r in recs0 if r["title"] == "Python Developer")
            assert py_dev_0["skill_overlap_score"] == 0.0
            assert len(py_dev_0["verified_skills"]) == 0
            assert {c["skill_name"] for c in py_dev_0["claimed_unverified_skills"]}.issuperset({"Python", "SQL"})

            # 3. Student cannot self-verify or forge score via frontend/API endpoints
            tamper_post = await client.post(
                "/api/skills",
                json={
                    "skill_name": "Python",
                    "category": "Programming",
                    "proficiency": "Advanced",
                    "evidence_source": "Self-reported",
                },
                headers=headers_a,
            )
            assert tamper_post.status_code == 201
            assert (await client.get("/api/skills/profile", headers=headers_a)).json()["skills"] == []

            # 4. Standardized Skill Verification Test rejects client-supplied proficiency/difficulty overrides
            rejected_override = await client.post(
                "/api/assessments/skill-test/start",
                json={"skill_name": "Python", "stated_proficiency": "Beginner"},
                headers=headers_a,
            )
            assert rejected_override.status_code == 422

            # Start standardized 15-Question Python Verification Test (same blueprint for every student)
            py_start = await client.post(
                "/api/assessments/skill-test/start",
                json={"skill_name": "Python"},
                headers=headers_a,
            )
            assert py_start.status_code == 200
            py_att = py_start.json()["attempt"]
            assert py_att["assessment_standard"] == "Standardized (5 Basic, 5 Intermediate, 5 Advanced)"
            py_qs = py_start.json()["questions"]
            assert len(py_qs) == 15
            # Verify 5 Basic / 5 Intermediate / 5 Advanced breakdown
            assert sum(1 for q in py_qs if q["difficulty"] == "Basic") == 5
            assert sum(1 for q in py_qs if q["difficulty"] == "Intermediate") == 5
            assert sum(1 for q in py_qs if q["difficulty"] == "Advanced") == 5
            # Student B (regardless of background) receives the exact same 5/5/5 standardized blueprint
            py_start_b = await client.post("/api/assessments/skill-test/start", json={"skill_name": "Python"}, headers=headers_b)
            assert py_start_b.status_code == 200
            py_qs_b = py_start_b.json()["questions"]
            assert sum(1 for q in py_qs_b if q["difficulty"] == "Basic") == 5
            assert sum(1 for q in py_qs_b if q["difficulty"] == "Intermediate") == 5
            assert sum(1 for q in py_qs_b if q["difficulty"] == "Advanced") == 5
            # Verify all 7 question types present across the 15 questions
            qtypes_present = {q["question_type"] for q in py_qs}
            assert {"mcq", "coding", "fill_in_blank", "missing_code", "predict_output", "debugging", "conceptual"}.issubset(qtypes_present)
            # Verify correct answers and explanations are NEVER leaked before submission
            for q in py_qs:
                assert "correct_answer" not in q
                assert "accepted_answers" not in q
                assert "explanation" not in q

            # 5. Verify Student B data isolation: Student B cannot inspect or submit Student A's attempt
            iso_get = await client.get(f"/api/assessments/skill-test/attempts/{py_att['id']}", headers=headers_b)
            assert iso_get.status_code == 404
            iso_sub = await client.post(
                "/api/assessments/skill-test/submit",
                json={"attempt_id": py_att["id"], "answers": [{"question_id": py_qs[0]["id"], "answer_text": "test"}]},
                headers=headers_b,
            )
            assert iso_sub.status_code == 404

            # 6. Answer >= 12/15 (e.g. 13/15 -> 86.7% PASSED) using stored server snapshot answers
            server_py_att = repo.get_verification_attempt(py_att["id"], reg_a.json()["user"]["id"])
            assert server_py_att is not None
            py_answers = []
            for idx, sq in enumerate(server_py_att["questions_snapshot"]):
                ans_val = sq["correct_answer"] if idx < 13 else "wrong_answer"
                py_answers.append({"question_id": sq["id"], "answer_text": ans_val})

            py_sub = await client.post(
                "/api/assessments/skill-test/submit",
                json={"attempt_id": py_att["id"], "answers": py_answers},
                headers=headers_a,
            )
            assert py_sub.status_code == 200
            py_res = py_sub.json()
            assert py_res["total_questions"] == 15
            assert py_res["correct_answers"] >= 12
            assert py_res["score_percentage"] >= 75.0
            assert py_res["passed"] is True
            assert py_res["pass_status"] == "PASSED"
            assert py_res["verification_status"] == "Verified"
            assert py_res["my_skills_updated"] is True
            assert len(py_res["question_results"]) == 15

            # Python now appears in Verified My Skills with attempt metadata, SQL does not
            prof_after_py = (await client.get("/api/skills/profile", headers=headers_a)).json()
            assert len(prof_after_py["skills"]) == 1
            ver_py = prof_after_py["skills"][0]
            assert ver_py["skill_name"] == "Python"
            assert ver_py["test_attempt_id"] == py_att["id"]
            assert ver_py["correct_answers"] >= 12
            assert ver_py["total_questions"] == 15
            assert ver_py["validated_score"] == py_res["score_percentage"]

            # Career recommendations progress increased strictly from Verified Python (SQL still excluded)
            recs1 = (await client.get("/api/careers/recommendations", headers=headers_a)).json()["recommendations"]
            py_dev_1 = next(r for r in recs1 if r["title"] == "Python Developer")
            assert py_dev_1["skill_overlap_score"] > 0.0
            assert any(v["skill_name"] == "Python" for v in py_dev_1["verified_skills"])
            assert any(c["skill_name"] == "SQL" for c in py_dev_1["claimed_unverified_skills"])

            # 7. Student takes SQL test and FAILS (< 75%, 9/15 = 60.0%)
            sql_start_1 = await client.post(
                "/api/assessments/skill-test/start",
                json={"skill_name": "SQL"},
                headers=headers_a,
            )
            assert sql_start_1.status_code == 200
            sql_att_1 = sql_start_1.json()["attempt"]
            sql_qs_1 = sql_start_1.json()["questions"]
            assert len(sql_qs_1) == 15
            sql_prompts_1 = {q["prompt"] for q in sql_qs_1}

            server_sql_1 = repo.get_verification_attempt(sql_att_1["id"], reg_a.json()["user"]["id"])
            sql_ans_1 = [
                {"question_id": sq["id"], "answer_text": sq["correct_answer"] if idx < 9 else "incorrect"}
                for idx, sq in enumerate(server_sql_1["questions_snapshot"])
            ]
            sql_sub_1 = await client.post(
                "/api/assessments/skill-test/submit",
                json={"attempt_id": sql_att_1["id"], "answers": sql_ans_1},
                headers=headers_a,
            )
            assert sql_sub_1.status_code == 200
            sql_res_1 = sql_sub_1.json()
            assert sql_res_1["score_percentage"] < 75.0
            assert sql_res_1["passed"] is False
            assert sql_res_1["pass_status"] == "FAILED"
            assert sql_res_1["verification_status"] == "Not Verified"
            assert sql_res_1["my_skills_updated"] is False

            # Failed SQL must NOT enter Verified My Skills and must NOT increase Career progress
            prof_after_sql_fail = (await client.get("/api/skills/profile", headers=headers_a)).json()["skills"]
            assert [s["skill_name"] for s in prof_after_sql_fail] == ["Python"]
            recs2 = (await client.get("/api/careers/recommendations", headers=headers_a)).json()["recommendations"]
            py_dev_2 = next(r for r in recs2 if r["title"] == "Python Developer")
            assert py_dev_2["skill_overlap_score"] == py_dev_1["skill_overlap_score"]

            # 8. Retake SQL -> Must receive 15 COMPLETELY NEW unseen non-duplicate questions with SAME 5/5/5 distribution & preserve attempt #1
            sql_start_2 = await client.post(
                "/api/assessments/skill-test/start",
                json={"skill_name": "SQL"},
                headers=headers_a,
            )
            assert sql_start_2.status_code == 200
            sql_att_2 = sql_start_2.json()["attempt"]
            sql_qs_2 = sql_start_2.json()["questions"]
            assert sql_att_2["attempt_number"] == 2
            assert len(sql_qs_2) == 15
            assert sum(1 for q in sql_qs_2 if q["difficulty"] == "Basic") == 5
            assert sum(1 for q in sql_qs_2 if q["difficulty"] == "Intermediate") == 5
            assert sum(1 for q in sql_qs_2 if q["difficulty"] == "Advanced") == 5
            assert sql_att_2["adaptive_focus"]["excluded_previous_questions"] == 15
            sql_prompts_2 = {q["prompt"] for q in sql_qs_2}
            assert sql_prompts_1.isdisjoint(sql_prompts_2), "Retake must not repeat questions from attempt #1!"

            # Pass retake on SQL (13/15 -> 86.7%)
            server_sql_2 = repo.get_verification_attempt(sql_att_2["id"], reg_a.json()["user"]["id"])
            sql_ans_2 = [
                {"question_id": sq["id"], "answer_text": sq["correct_answer"] if idx < 13 else "wrong"}
                for idx, sq in enumerate(server_sql_2["questions_snapshot"])
            ]
            sql_sub_2 = await client.post(
                "/api/assessments/skill-test/submit",
                json={"attempt_id": sql_att_2["id"], "answers": sql_ans_2},
                headers=headers_a,
            )
            assert sql_sub_2.status_code == 200
            assert sql_sub_2.json()["verification_status"] == "Verified"
            assert sql_sub_2.json()["my_skills_updated"] is True

            # Verify historical attempts preserved (2 SQL attempts recorded) & Career Recommendations increased
            sql_hist = (await client.get("/api/assessments/skill-test/attempts?skill_name=SQL", headers=headers_a)).json()["attempts"]
            assert len(sql_hist) == 2
            prof_after_sql_pass = (await client.get("/api/skills/profile", headers=headers_a)).json()["skills"]
            assert sorted(s["skill_name"] for s in prof_after_sql_pass) == ["Python", "SQL"]

            recs3 = (await client.get("/api/careers/recommendations", headers=headers_a)).json()["recommendations"]
            py_dev_3 = next(r for r in recs3 if r["title"] == "Python Developer")
            assert py_dev_3["skill_overlap_score"] > py_dev_1["skill_overlap_score"]

            # 9. Retaking Python does NOT create duplicate entry in My Skills
            py_start_2 = await client.post(
                "/api/assessments/skill-test/start",
                json={"skill_name": "Python"},
                headers=headers_a,
            )
            assert py_start_2.status_code == 200
            server_py_2 = repo.get_verification_attempt(py_start_2.json()["attempt"]["id"], reg_a.json()["user"]["id"])
            py_ans_2 = [{"question_id": sq["id"], "answer_text": sq["correct_answer"]} for sq in server_py_2["questions_snapshot"]]
            py_sub_2 = await client.post(
                "/api/assessments/skill-test/submit",
                json={"attempt_id": py_start_2.json()["attempt"]["id"], "answers": py_ans_2},
                headers=headers_a,
            )
            assert py_sub_2.status_code == 200
            final_skills = (await client.get("/api/skills/profile", headers=headers_a)).json()["skills"]
            assert [s["skill_name"] for s in final_skills].count("Python") == 1

            # 10. Verify live LLM duplicate-rejection loop works cleanly when AI is active
            from app.config import settings
            monkeypatch.setattr(settings, "AI_API_KEY", "mock-key-for-test")
            monkeypatch.setattr(
                skill_verification_service,
                "_request_llm_questions",
                lambda *args, **kwargs: [
                    {
                        "question_type": "mcq",
                        "difficulty": "Basic",
                        "concept": "GROUP BY",
                        "prompt": "Which SQL clause filters groups after GROUP BY has been applied?",
                        "code_snippet": "",
                        "options": ["WHERE", "HAVING", "ORDER BY", "DISTINCT"],
                        "correct_answer": "HAVING",
                        "accepted_answers": ["HAVING"],
                        "rubric_keywords": [],
                        "explanation": "HAVING filters groups.",
                        "language": "SQL",
                        "starter_code": "",
                        "test_cases": [],
                        "ast_rules": {},
                    }
                ],
            )
            dedup_gen = skill_verification_service.generate_adaptive_15_question_test(
                skill_name="SQL", prior_history=seen, completed_attempts=[]
            )
            assert dedup_gen["adaptive_focus"]["rejected_duplicates"] >= 1
            assert len(dedup_gen["questions"]) == 15

    asyncio.run(run())


def test_two_independent_streak_systems():
    from datetime import date
    from app.db_repo import repo
    from app.services.streak_service import (
        compute_independent_streak_metrics,
        get_independent_streak,
        record_assessment_activity,
        record_project_activity,
    )

    # 1. Pure unit tests on calendar-day deduplication, longest streak, breaks, and timezone boundaries
    acts = [
        {"id": "1", "related_record_id": "a1", "occurred_at": "2026-12-01T10:00:00+00:00"},
        {"id": "2", "related_record_id": "a2", "occurred_at": "2026-12-01T21:00:00+00:00"},  # Same day -> counts once
        {"id": "3", "related_record_id": "a3", "occurred_at": "2026-12-02T14:00:00+00:00"},
        {"id": "4", "related_record_id": "a4", "occurred_at": "2026-12-03T18:00:00+00:00"},
        # Missed Dec 4 -> breaks Dec 1-3 run of 3 days
        {"id": "5", "related_record_id": "a5", "occurred_at": "2026-12-05T09:00:00+00:00"},
        {"id": "6", "related_record_id": "a6", "occurred_at": "2026-12-06T09:00:00+00:00"},
    ]
    summary = compute_independent_streak_metrics(
        acts,
        [{"milestone_days": 3, "awarded_at": "2026-12-03T18:00:00+00:00"}],
        streak_type="assessment",
        tz_offset_minutes=0,
        reference_date=date(2026, 12, 6),
    )
    assert summary["total_active_days"] == 5
    assert summary["current_streak"] == 2
    assert summary["longest_streak"] == 3
    assert len(summary["weekly_calendar"]) == 7
    assert any(m["days"] == 3 and m["earned"] is True for m in summary["milestones"])
    assert any(m["days"] == 7 and m["earned"] is False for m in summary["milestones"])

    # Timezone boundary check: 2026-12-06T20:00:00Z +330 mins (+05:30 IST) becomes 2026-12-07
    tz_summary = compute_independent_streak_metrics(
        [{"id": "t1", "related_record_id": "tz1", "occurred_at": "2026-12-06T20:00:00+00:00"}],
        [],
        streak_type="project",
        tz_offset_minutes=330,
        reference_date=date(2026, 12, 7),
    )
    assert tz_summary["active_today"] is True
    assert tz_summary["current_streak"] == 1

    async def run():
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
            email = f"streak_{uuid.uuid4().hex[:8]}@example.edu"
            reg = await client.post(
                "/api/auth/register",
                json={"full_name": "Kavya Menon", "email": email, "password": "Password123!"},
            )
            assert reg.status_code == 201
            student_id = reg.json()["user"]["id"]
            headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}

            # 2. Starting an assessment does NOT increment assessment streak
            st = await client.post("/api/assessments/skill-test/start", json={"skill_name": "Python"}, headers=headers)
            assert st.status_code == 200
            att_id = st.json()["attempt"]["id"]

            p0 = (await client.get("/api/progress", headers=headers)).json()
            assert "overall_streak" not in p0
            assert "combined_streak" not in p0
            assert p0["assessment_streak"]["current_streak"] == 0
            assert p0["project_streak"]["current_streak"] == 0

            # 3. Submitting a FAILED assessment (< 75%) DOES increment assessment streak, NOT project streak
            srv_att = repo.get_verification_attempt(att_id, student_id)
            fail_ans = [{"question_id": sq["id"], "answer_text": "wrong"} for sq in srv_att["questions_snapshot"]]
            sub_fail = await client.post(
                "/api/assessments/skill-test/submit",
                json={"attempt_id": att_id, "answers": fail_ans},
                headers=headers,
            )
            assert sub_fail.status_code == 200
            assert sub_fail.json()["passed"] is False

            p1 = (await client.get("/api/progress", headers=headers)).json()
            assert p1["assessment_streak"]["current_streak"] == 1
            assert p1["assessment_streak"]["total_active_days"] == 1
            assert p1["project_streak"]["current_streak"] == 0
            assert p1["project_streak"]["total_active_days"] == 0

            # 4. Submitting a SECOND assessment same day keeps assessment total_active_days == 1
            st2 = await client.post("/api/assessments/skill-test/start", json={"skill_name": "SQL"}, headers=headers)
            att2_id = st2.json()["attempt"]["id"]
            srv2 = repo.get_verification_attempt(att2_id, student_id)
            sub2 = await client.post(
                "/api/assessments/skill-test/submit",
                json={
                    "attempt_id": att2_id,
                    "answers": [{"question_id": sq["id"], "answer_text": sq["correct_answer"]} for sq in srv2["questions_snapshot"]],
                },
                headers=headers,
            )
            assert sub2.status_code == 200
            p2 = (await client.get("/api/progress", headers=headers)).json()
            assert p2["assessment_streak"]["current_streak"] == 1
            assert p2["assessment_streak"]["total_active_days"] == 1
            assert p2["project_streak"]["current_streak"] == 0

            # 5. Saving a project as DRAFT does NOT increment project streak or assessment streak
            projs = (await client.get("/api/projects", headers=headers)).json()["projects"]
            proj1_id = projs[0]["id"]
            proj2_id = projs[1]["id"]
            draft_res = await client.post(
                "/api/projects/complete",
                json={"project_id": proj1_id, "status": "draft", "evidence_notes": "WIP draft"},
                headers=headers,
            )
            assert draft_res.status_code == 200
            p3 = (await client.get("/api/progress", headers=headers)).json()
            assert p3["project_streak"]["current_streak"] == 0
            assert p3["assessment_streak"]["current_streak"] == 1

            # 6. Submitting a project ('submitted' awaiting review, or 'completed') updates ONLY project streak
            sub_proj = await client.post(
                "/api/projects/complete",
                json={"project_id": proj1_id, "status": "submitted", "evidence_notes": "Ready for review"},
                headers=headers,
            )
            assert sub_proj.status_code == 200
            # Second project submission on same day still counts as 1 active day
            comp_proj = await client.post(
                "/api/projects/complete",
                json={"project_id": proj2_id, "status": "completed", "evidence_notes": "Done"},
                headers=headers,
            )
            assert comp_proj.status_code == 200

            p4 = (await client.get("/api/progress", headers=headers)).json()
            assert p4["project_streak"]["current_streak"] == 1
            assert p4["project_streak"]["total_active_days"] == 1
            assert p4["assessment_streak"]["current_streak"] == 1

            # 7. Independent multi-day progression & milestone awarding (preserve milestones when streak breaks)
            # Simulate a 3-day assessment run on a fresh student for clean milestone + break verification
            reg2 = await client.post(
                "/api/auth/register",
                json={"full_name": "Rohan Das", "email": f"streak2_{uuid.uuid4().hex[:8]}@example.edu", "password": "Password123!"},
            )
            sid2 = reg2.json()["user"]["id"]
            for idx, day_iso in enumerate(
                ["2026-12-01T12:00:00+00:00", "2026-12-02T12:00:00+00:00", "2026-12-03T12:00:00+00:00"], start=1
            ):
                record_assessment_activity(sid2, f"assess-{idx}", occurred_at=day_iso)

            # On Dec 3: assessment streak == 3, 3d milestone earned; project streak == 0 with zero milestones
            a_st_dec3 = get_independent_streak(sid2, "assessment", reference_date=date(2026, 12, 3))
            p_st_dec3 = get_independent_streak(sid2, "project", reference_date=date(2026, 12, 3))
            assert a_st_dec3["current_streak"] == 3
            assert a_st_dec3["longest_streak"] == 3
            assert [m["days"] for m in a_st_dec3["earned_milestones"]] == [3]
            assert p_st_dec3["current_streak"] == 0
            assert p_st_dec3["earned_milestones"] == []

            # Simulate project activity on Dec 4 & Dec 5 ONLY (missing assessment breaks assessment current_streak on Dec 5)
            record_project_activity(sid2, "proj-1", occurred_at="2026-12-04T12:00:00+00:00")
            record_project_activity(sid2, "proj-2", occurred_at="2026-12-05T12:00:00+00:00")

            a_st_dec5 = get_independent_streak(sid2, "assessment", reference_date=date(2026, 12, 5))
            p_st_dec5 = get_independent_streak(sid2, "project", reference_date=date(2026, 12, 5))
            assert a_st_dec5["current_streak"] == 0  # broken by missed Dec 4 & 5
            assert a_st_dec5["longest_streak"] == 3
            assert [m["days"] for m in a_st_dec5["earned_milestones"]] == [3]  # milestone preserved!
            assert p_st_dec5["current_streak"] == 2
            assert p_st_dec5["longest_streak"] == 2
            assert p_st_dec5["earned_milestones"] == []

    asyncio.run(run())


def test_supabase_catalog_seeder_and_role_skill_upsert(monkeypatch):
    from app.config import settings
    from app.services import supabase_seed
    from app.db_repo import repo

    store = {
        "skills": [],
        "job_roles": [],
        "role_skills": [],
        "assessment_questions": [],
        "resources": [],
        "projects": [],
        "opportunities": [],
        "coding_questions": [],
        "coding_test_cases": [],
        "communication_questions": [],
        "voice_questions": [],
    }

    class FakeSupabase:
        def select(self, table, filters=None, order=None):
            rows = list(store.get(table, []))
            if filters:
                for k, expr in filters.items():
                    if expr.startswith("eq."):
                        val = expr[3:]
                        rows = [r for r in rows if str(r.get(k)) == val]
                    elif expr.startswith("ilike."):
                        val = expr[6:].lower()
                        rows = [r for r in rows if str(r.get(k, "")).lower() == val]
            return rows

        def insert(self, table, payload):
            row = {"id": str(uuid.uuid4()), **payload}
            store.setdefault(table, []).append(row)
            return row

        def update(self, table, filters, payload):
            rows = self.select(table, filters)
            for r in rows:
                r.update(payload)
            return rows

    fake_sb = FakeSupabase()
    monkeypatch.setattr(settings, "SUPABASE_URL", "https://example.supabase.co")
    monkeypatch.setattr(settings, "SUPABASE_SERVICE_ROLE_KEY", "service-role-secret-mock")
    monkeypatch.setattr(supabase_seed, "supabase_client", fake_sb)
    monkeypatch.setattr("app.db_repo.supabase_client", fake_sb)

    # First run populates every catalogue table
    first = supabase_seed.ensure_supabase_catalog_seeded()
    assert first["skipped"] is False
    assert first["seeded_counts"]["skills"] >= 20
    assert first["seeded_counts"]["job_roles"] >= 8
    assert first["seeded_counts"]["role_skills"] >= 40
    assert first["seeded_counts"]["coding_questions"] >= 5
    assert len(store["coding_test_cases"]) >= 10

    # Second run is completely idempotent (no duplicate inserts)
    prev_roles_count = len(store["job_roles"])
    second = supabase_seed.ensure_supabase_catalog_seeded()
    assert second["seeded_counts"] == {}
    assert len(store["job_roles"]) == prev_roles_count

    # Upserting an existing role_skill updates instead of inserting a duplicate
    py_role_id = next(r["id"] for r in store["job_roles"] if r["title"] == "Python Developer")
    before_rs = len(store["role_skills"])
    updated_rs = repo.upsert_role_skill(
        {"role_id": py_role_id, "skill_name": "Python", "required_level": "Advanced", "weight": 3, "is_core": True}
    )
    assert len(store["role_skills"]) == before_rs
    assert updated_rs["required_level"] == "Advanced"
