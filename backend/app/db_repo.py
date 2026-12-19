"""Unified database repository supporting both LocalSQLiteStore (Demo Mode) and SupabaseRestClient."""

import json
import uuid
from typing import Any, Dict, List, Optional

from app.config import settings
from app.database import local_store, supabase_client, utc_now_iso


def _is_supabase() -> bool:
    return settings.is_supabase_configured and supabase_client is not None


class Repo:
    # --- Students ---
    def get_student_by_email(self, email: str) -> Optional[Dict[str, Any]]:
        if _is_supabase():
            rows = supabase_client.select("students", {"email": f"eq.{email.lower()}"})  # type: ignore[union-attr]
            return rows[0] if rows else None
        return local_store.fetch_one(
            "SELECT * FROM students WHERE lower(email) = lower(?)",
            (email,),
            json_fields=["interests"],
        )

    def get_student_by_id(self, student_id: str) -> Optional[Dict[str, Any]]:
        if _is_supabase():
            rows = supabase_client.select("students", {"id": f"eq.{student_id}"})  # type: ignore[union-attr]
            return rows[0] if rows else None
        return local_store.fetch_one(
            "SELECT id, full_name, email, role, college, education_level, course_branch, selected_role_id, interests, career_goals, created_at, updated_at FROM students WHERE id = ?",
            (student_id,),
            json_fields=["interests"],
        )

    def create_student(self, data: Dict[str, Any]) -> Dict[str, Any]:
        now = utc_now_iso()
        if _is_supabase():
            payload = {
                "auth_user_id": data["auth_user_id"],
                "full_name": data["full_name"],
                "email": data["email"].lower(),
                "role": "student",
                "college": data.get("college", ""),
                "education_level": data.get("education_level", "Undergraduate"),
                "course_branch": data.get("course_branch", "Computer Science"),
                "interests": data.get("interests", []),
                "career_goals": data.get("career_goals", ""),
            }
            return supabase_client.insert("students", payload)  # type: ignore[union-attr]

        sid = str(uuid.uuid4())
        local_store.execute(
            """
            INSERT INTO students
            (id, full_name, email, password_hash, role, college, education_level, course_branch, interests, career_goals, created_at, updated_at)
            VALUES (?, ?, ?, ?, 'student', ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                sid,
                data["full_name"],
                data["email"].lower(),
                data["password_hash"],
                data.get("college", ""),
                data.get("education_level", "Undergraduate"),
                data.get("course_branch", "Computer Science"),
                json.dumps(data.get("interests", [])),
                data.get("career_goals", ""),
                now,
                now,
            ),
        )
        return self.get_student_by_id(sid)  # type: ignore[return-value]

    def update_student(self, student_id: str, updates: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        now = utc_now_iso()
        if _is_supabase():
            payload = {**updates, "updated_at": now}
            rows = supabase_client.update("students", {"id": f"eq.{student_id}"}, payload)  # type: ignore[union-attr]
            return rows[0] if rows else None

        allowed = ["full_name", "college", "education_level", "course_branch", "selected_role_id", "interests", "career_goals"]
        sets = []
        vals = []
        for k in allowed:
            if k in updates and updates[k] is not None:
                sets.append(f"{k} = ?")
                vals.append(json.dumps(updates[k]) if k == "interests" else updates[k])
        if not sets:
            return self.get_student_by_id(student_id)
        sets.append("updated_at = ?")
        vals.extend([now, student_id])
        local_store.execute(f"UPDATE students SET {', '.join(sets)} WHERE id = ?", tuple(vals))
        return self.get_student_by_id(student_id)

    def list_students(self) -> List[Dict[str, Any]]:
        if _is_supabase():
            return supabase_client.select("students", order="created_at.desc")  # type: ignore[union-attr]
        return local_store.fetch_all(
            "SELECT id, full_name, email, role, college, education_level, course_branch, selected_role_id, interests, career_goals, created_at FROM students ORDER BY created_at DESC",
            json_fields=["interests"],
        )

    # --- Conversations & Messages ---
    def list_conversations(self, student_id: str) -> List[Dict[str, Any]]:
        if _is_supabase():
            return supabase_client.select("conversations", {"student_id": f"eq.{student_id}"}, order="updated_at.desc")  # type: ignore[union-attr]
        return local_store.fetch_all(
            "SELECT * FROM conversations WHERE student_id = ? ORDER BY updated_at DESC",
            (student_id,),
            json_fields=["covered_topics"],
        )

    def get_conversation(self, conversation_id: str, student_id: str) -> Optional[Dict[str, Any]]:
        if _is_supabase():
            rows = supabase_client.select("conversations", {"id": f"eq.{conversation_id}", "student_id": f"eq.{student_id}"})  # type: ignore[union-attr]
            return rows[0] if rows else None
        return local_store.fetch_one(
            "SELECT * FROM conversations WHERE id = ? AND student_id = ?",
            (conversation_id, student_id),
            json_fields=["covered_topics"],
        )

    def create_conversation(self, student_id: str, title: str) -> Dict[str, Any]:
        now = utc_now_iso()
        if _is_supabase():
            return supabase_client.insert(  # type: ignore[union-attr]
                "conversations",
                {"student_id": student_id, "title": title, "status": "active", "covered_topics": [], "turn_count": 0},
            )
        cid = str(uuid.uuid4())
        local_store.execute(
            "INSERT INTO conversations (id, student_id, title, status, covered_topics, turn_count, created_at, updated_at) VALUES (?, ?, ?, 'active', '[]', 0, ?, ?)",
            (cid, student_id, title, now, now),
        )
        return self.get_conversation(cid, student_id)  # type: ignore[return-value]

    def update_conversation(self, conversation_id: str, covered_topics: List[str], turn_count: int, status: str = "active") -> None:
        now = utc_now_iso()
        if _is_supabase():
            supabase_client.update(  # type: ignore[union-attr]
                "conversations",
                {"id": f"eq.{conversation_id}"},
                {"covered_topics": covered_topics, "turn_count": turn_count, "status": status, "updated_at": now},
            )
            return
        local_store.execute(
            "UPDATE conversations SET covered_topics = ?, turn_count = ?, status = ?, updated_at = ? WHERE id = ?",
            (json.dumps(covered_topics), turn_count, status, now, conversation_id),
        )

    def list_messages(self, conversation_id: str) -> List[Dict[str, Any]]:
        if _is_supabase():
            return supabase_client.select("messages", {"conversation_id": f"eq.{conversation_id}"}, order="created_at.asc")  # type: ignore[union-attr]
        return local_store.fetch_all(
            "SELECT * FROM messages WHERE conversation_id = ? ORDER BY created_at ASC",
            (conversation_id,),
            json_fields=["metadata"],
        )

    def add_message(self, conversation_id: str, student_id: str, sender: str, content: str, metadata: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        now = utc_now_iso()
        meta = metadata or {}
        if _is_supabase():
            return supabase_client.insert(  # type: ignore[union-attr]
                "messages",
                {"conversation_id": conversation_id, "student_id": student_id, "sender": sender, "content": content, "metadata": meta},
            )
        mid = str(uuid.uuid4())
        local_store.execute(
            "INSERT INTO messages (id, conversation_id, student_id, sender, content, metadata, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (mid, conversation_id, student_id, sender, content, json.dumps(meta), now),
        )
        return local_store.fetch_one("SELECT * FROM messages WHERE id = ?", (mid,), json_fields=["metadata"])  # type: ignore[return-value]

    # --- Skills & Student Skills ---
    def list_catalog_skills(self) -> List[Dict[str, Any]]:
        if _is_supabase():
            return supabase_client.select("skills", order="category.asc,name.asc")  # type: ignore[union-attr]
        return local_store.fetch_all("SELECT * FROM skills ORDER BY category ASC, name ASC")

    def create_catalog_skill(self, data: Dict[str, Any]) -> Dict[str, Any]:
        now = utc_now_iso()
        if _is_supabase():
            return supabase_client.insert("skills", data)  # type: ignore[union-attr]
        sid = str(uuid.uuid4())
        local_store.execute(
            "INSERT INTO skills (id, name, category, description, created_at) VALUES (?, ?, ?, ?, ?)",
            (sid, data["name"], data["category"], data.get("description", ""), now),
        )
        return local_store.fetch_one("SELECT * FROM skills WHERE id = ?", (sid,))  # type: ignore[return-value]

    def delete_catalog_skill(self, skill_id: str) -> None:
        if _is_supabase():
            supabase_client.delete("skills", {"id": f"eq.{skill_id}"})  # type: ignore[union-attr]
            return
        local_store.execute("DELETE FROM skills WHERE id = ?", (skill_id,))

    def list_student_skills(self, student_id: str) -> List[Dict[str, Any]]:
        if _is_supabase():
            return supabase_client.select("student_skills", {"student_id": f"eq.{student_id}"}, order="last_updated.desc")  # type: ignore[union-attr]
        return local_store.fetch_all(
            "SELECT * FROM student_skills WHERE student_id = ? ORDER BY last_updated DESC",
            (student_id,),
            json_fields=["concepts_known"],
        )

    def upsert_student_skill(self, student_id: str, data: Dict[str, Any]) -> Dict[str, Any]:
        now = utc_now_iso()
        skill_name = data["skill_name"].strip()
        skill_id = data.get("skill_id")
        if not skill_id:
            cat_match = next((c for c in self.list_catalog_skills() if c["name"].lower() == skill_name.lower()), None)
            skill_id = cat_match["id"] if cat_match else None

        existing = self.get_student_skill_by_name(student_id, skill_name)
        if existing:
            # Never downgrade an Assessment-validated skill back to Self-reported automatically
            new_status = data.get("validation_status", existing["validation_status"])
            if existing["validation_status"] == "Assessment-validated" and new_status != "Assessment-validated":
                new_status = "Assessment-validated"
            updates = {
                "skill_id": skill_id or existing.get("skill_id"),
                "category": data.get("category", existing["category"]),
                "proficiency": data.get("proficiency", existing["proficiency"]),
                "concepts_known": data.get("concepts_known", existing["concepts_known"]),
                "practical_experience": data.get("practical_experience", existing["practical_experience"]),
                "projects_evidence": data.get("projects_evidence", existing["projects_evidence"]),
                "evidence_source": data.get("evidence_source", new_status),
                "validation_status": new_status,
                "validated_score": data.get("validated_score", existing.get("validated_score")),
                "test_attempt_id": data.get("test_attempt_id", existing.get("test_attempt_id")),
                "correct_answers": data.get("correct_answers", existing.get("correct_answers")),
                "total_questions": data.get("total_questions", existing.get("total_questions")),
                "assessment_date": data.get("assessment_date", existing.get("assessment_date")),
                "last_updated": now,
            }
            return self.update_student_skill(existing["id"], student_id, updates)  # type: ignore[return-value]

        if _is_supabase():
            payload = {
                "student_id": student_id,
                "skill_id": skill_id,
                "skill_name": skill_name,
                "category": data.get("category", "Programming"),
                "proficiency": data.get("proficiency", "Beginner"),
                "concepts_known": data.get("concepts_known", []),
                "practical_experience": data.get("practical_experience", ""),
                "projects_evidence": data.get("projects_evidence", ""),
                "evidence_source": data.get("evidence_source", "Self-reported"),
                "validation_status": data.get("validation_status", "Self-reported"),
                "validated_score": data.get("validated_score"),
                "test_attempt_id": data.get("test_attempt_id"),
                "correct_answers": data.get("correct_answers"),
                "total_questions": data.get("total_questions"),
                "assessment_date": data.get("assessment_date"),
                "last_updated": now,
            }
            return supabase_client.insert("student_skills", payload)  # type: ignore[union-attr]

        ssid = str(uuid.uuid4())
        local_store.execute(
            """
            INSERT INTO student_skills
            (id, student_id, skill_id, skill_name, category, proficiency, concepts_known, practical_experience, projects_evidence, evidence_source, validation_status, validated_score, test_attempt_id, correct_answers, total_questions, assessment_date, last_updated)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                ssid,
                student_id,
                skill_id,
                skill_name,
                data.get("category", "Programming"),
                data.get("proficiency", "Beginner"),
                json.dumps(data.get("concepts_known", [])),
                data.get("practical_experience", ""),
                data.get("projects_evidence", ""),
                data.get("evidence_source", "Self-reported"),
                data.get("validation_status", "Self-reported"),
                data.get("validated_score"),
                data.get("test_attempt_id"),
                data.get("correct_answers"),
                data.get("total_questions"),
                data.get("assessment_date"),
                now,
            ),
        )
        return local_store.fetch_one("SELECT * FROM student_skills WHERE id = ?", (ssid,), json_fields=["concepts_known"])  # type: ignore[return-value]

    def get_student_skill_by_name(self, student_id: str, skill_name: str) -> Optional[Dict[str, Any]]:
        if _is_supabase():
            rows = supabase_client.select("student_skills", {"student_id": f"eq.{student_id}", "skill_name": f"ilike.{skill_name}"})  # type: ignore[union-attr]
            return rows[0] if rows else None
        return local_store.fetch_one(
            "SELECT * FROM student_skills WHERE student_id = ? AND lower(skill_name) = lower(?)",
            (student_id, skill_name),
            json_fields=["concepts_known"],
        )

    def update_student_skill(self, skill_row_id: str, student_id: str, updates: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        now = utc_now_iso()
        if _is_supabase():
            rows = supabase_client.update(  # type: ignore[union-attr]
                "student_skills",
                {"id": f"eq.{skill_row_id}", "student_id": f"eq.{student_id}"},
                {**updates, "last_updated": now},
            )
            return rows[0] if rows else None

        fields = [
            "skill_id",
            "category",
            "proficiency",
            "concepts_known",
            "practical_experience",
            "projects_evidence",
            "evidence_source",
            "validation_status",
            "validated_score",
            "test_attempt_id",
            "correct_answers",
            "total_questions",
            "assessment_date",
        ]
        sets, vals = [], []
        for f in fields:
            if f in updates and updates[f] is not None:
                sets.append(f"{f} = ?")
                vals.append(json.dumps(updates[f]) if f == "concepts_known" else updates[f])
        if not sets:
            return local_store.fetch_one("SELECT * FROM student_skills WHERE id = ? AND student_id = ?", (skill_row_id, student_id), json_fields=["concepts_known"])
        sets.append("last_updated = ?")
        vals.extend([now, skill_row_id, student_id])
        local_store.execute(f"UPDATE student_skills SET {', '.join(sets)} WHERE id = ? AND student_id = ?", tuple(vals))
        return local_store.fetch_one("SELECT * FROM student_skills WHERE id = ? AND student_id = ?", (skill_row_id, student_id), json_fields=["concepts_known"])

    def delete_student_skill(self, skill_row_id: str, student_id: str) -> int:
        if _is_supabase():
            supabase_client.delete("student_skills", {"id": f"eq.{skill_row_id}", "student_id": f"eq.{student_id}"})  # type: ignore[union-attr]
            return 1
        return local_store.execute("DELETE FROM student_skills WHERE id = ? AND student_id = ?", (skill_row_id, student_id))

    # --- Assessments & Questions ---
    def list_questions(self, skill_name: Optional[str] = None, difficulty: Optional[str] = None) -> List[Dict[str, Any]]:
        if _is_supabase():
            filters = {}
            if skill_name:
                filters["skill_name"] = f"ilike.{skill_name}"
            if difficulty:
                filters["difficulty"] = f"eq.{difficulty}"
            return supabase_client.select("assessment_questions", filters or None)  # type: ignore[union-attr]

        sql = "SELECT * FROM assessment_questions WHERE 1=1"
        params: List[Any] = []
        if skill_name:
            sql += " AND lower(skill_name) = lower(?)"
            params.append(skill_name)
        if difficulty:
            sql += " AND difficulty = ?"
            params.append(difficulty)
        return local_store.fetch_all(sql, tuple(params), json_fields=["options"])

    def create_question(self, data: Dict[str, Any]) -> Dict[str, Any]:
        now = utc_now_iso()
        if _is_supabase():
            return supabase_client.insert("assessment_questions", data)  # type: ignore[union-attr]
        qid = str(uuid.uuid4())
        local_store.execute(
            """
            INSERT INTO assessment_questions (id, skill_name, difficulty, question_type, prompt, options, correct_answer, rubric, explanation, max_points, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                qid,
                data["skill_name"],
                data["difficulty"],
                data["question_type"],
                data["prompt"],
                json.dumps(data.get("options", [])),
                data.get("correct_answer", ""),
                data.get("rubric", ""),
                data.get("explanation", ""),
                data.get("max_points", 10),
                now,
            ),
        )
        return local_store.fetch_one("SELECT * FROM assessment_questions WHERE id = ?", (qid,), json_fields=["options"])  # type: ignore[return-value]

    def delete_question(self, question_id: str) -> None:
        if _is_supabase():
            supabase_client.delete("assessment_questions", {"id": f"eq.{question_id}"})  # type: ignore[union-attr]
            return
        local_store.execute("DELETE FROM assessment_questions WHERE id = ?", (question_id,))

    def create_assessment(self, student_id: str, skill_name: str, difficulty: str, is_reassessment: bool) -> Dict[str, Any]:
        now = utc_now_iso()
        if _is_supabase():
            return supabase_client.insert(  # type: ignore[union-attr]
                "assessments",
                {"student_id": student_id, "skill_name": skill_name, "difficulty": difficulty, "status": "in_progress", "is_reassessment": is_reassessment},
            )
        aid = str(uuid.uuid4())
        local_store.execute(
            "INSERT INTO assessments (id, student_id, skill_name, difficulty, status, is_reassessment, started_at) VALUES (?, ?, ?, ?, 'in_progress', ?, ?)",
            (aid, student_id, skill_name, difficulty, 1 if is_reassessment else 0, now),
        )
        return local_store.fetch_one("SELECT * FROM assessments WHERE id = ?", (aid,), bool_fields=["is_reassessment"])  # type: ignore[return-value]

    def get_assessment(self, assessment_id: str, student_id: str) -> Optional[Dict[str, Any]]:
        if _is_supabase():
            rows = supabase_client.select("assessments", {"id": f"eq.{assessment_id}", "student_id": f"eq.{student_id}"})  # type: ignore[union-attr]
            return rows[0] if rows else None
        return local_store.fetch_one(
            "SELECT * FROM assessments WHERE id = ? AND student_id = ?",
            (assessment_id, student_id),
            bool_fields=["is_reassessment"],
        )

    def complete_assessment(self, assessment_id: str) -> None:
        now = utc_now_iso()
        if _is_supabase():
            supabase_client.update("assessments", {"id": f"eq.{assessment_id}"}, {"status": "completed", "completed_at": now})  # type: ignore[union-attr]
            return
        local_store.execute("UPDATE assessments SET status = 'completed', completed_at = ? WHERE id = ?", (now, assessment_id))

    def save_assessment_answer(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        now = utc_now_iso()
        if _is_supabase():
            return supabase_client.insert("assessment_answers", payload)  # type: ignore[union-attr]
        aid = str(uuid.uuid4())
        local_store.execute(
            """
            INSERT INTO assessment_answers (id, assessment_id, question_id, student_id, answer_text, is_correct, points_awarded, feedback, evaluation_mode, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                aid,
                payload["assessment_id"],
                payload["question_id"],
                payload["student_id"],
                payload["answer_text"],
                1 if payload["is_correct"] else 0,
                payload["points_awarded"],
                payload["feedback"],
                payload["evaluation_mode"],
                now,
            ),
        )
        return local_store.fetch_one("SELECT * FROM assessment_answers WHERE id = ?", (aid,), bool_fields=["is_correct"])  # type: ignore[return-value]

    def save_assessment_result(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        now = utc_now_iso()
        if _is_supabase():
            return supabase_client.insert("assessment_results", payload)  # type: ignore[union-attr]
        rid = str(uuid.uuid4())
        local_store.execute(
            """
            INSERT INTO assessment_results (id, assessment_id, student_id, skill_name, difficulty, total_score, max_score, percentage, feedback_summary, evaluation_mode, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                rid,
                payload["assessment_id"],
                payload["student_id"],
                payload["skill_name"],
                payload["difficulty"],
                payload["total_score"],
                payload["max_score"],
                payload["percentage"],
                payload["feedback_summary"],
                payload["evaluation_mode"],
                now,
            ),
        )
        return local_store.fetch_one("SELECT * FROM assessment_results WHERE id = ?", (rid,))  # type: ignore[return-value]

    def list_assessment_results(self, student_id: str) -> List[Dict[str, Any]]:
        if _is_supabase():
            return supabase_client.select("assessment_results", {"student_id": f"eq.{student_id}"}, order="created_at.asc")  # type: ignore[union-attr]
        return local_store.fetch_all(
            "SELECT * FROM assessment_results WHERE student_id = ? ORDER BY created_at ASC",
            (student_id,),
        )

    # --- Job Roles & Role Skills ---
    def list_job_roles(self) -> List[Dict[str, Any]]:
        if _is_supabase():
            return supabase_client.select("job_roles", order="title.asc")  # type: ignore[union-attr]
        return local_store.fetch_all("SELECT * FROM job_roles ORDER BY title ASC")

    def get_job_role(self, role_id: str) -> Optional[Dict[str, Any]]:
        if _is_supabase():
            rows = supabase_client.select("job_roles", {"id": f"eq.{role_id}"})  # type: ignore[union-attr]
            return rows[0] if rows else None
        return local_store.fetch_one("SELECT * FROM job_roles WHERE id = ?", (role_id,))

    def create_job_role(self, data: Dict[str, Any]) -> Dict[str, Any]:
        now = utc_now_iso()
        if _is_supabase():
            return supabase_client.insert("job_roles", data)  # type: ignore[union-attr]
        rid = str(uuid.uuid4())
        local_store.execute(
            "INSERT INTO job_roles (id, title, description, experience_level, avg_learning_weeks, created_at) VALUES (?, ?, ?, ?, ?, ?)",
            (rid, data["title"], data["description"], data["experience_level"], data["avg_learning_weeks"], now),
        )
        return self.get_job_role(rid)  # type: ignore[return-value]

    def delete_job_role(self, role_id: str) -> None:
        if _is_supabase():
            supabase_client.delete("job_roles", {"id": f"eq.{role_id}"})  # type: ignore[union-attr]
            return
        local_store.execute("DELETE FROM job_roles WHERE id = ?", (role_id,))

    def list_role_skills(self, role_id: Optional[str] = None) -> List[Dict[str, Any]]:
        if _is_supabase():
            filters = {"role_id": f"eq.{role_id}"} if role_id else None
            return supabase_client.select("role_skills", filters)  # type: ignore[union-attr]
        if role_id:
            return local_store.fetch_all("SELECT * FROM role_skills WHERE role_id = ?", (role_id,), bool_fields=["is_core"])
        return local_store.fetch_all("SELECT * FROM role_skills", bool_fields=["is_core"])

    def upsert_role_skill(self, data: Dict[str, Any]) -> Dict[str, Any]:
        if _is_supabase():
            existing_rows = supabase_client.select(  # type: ignore[union-attr]
                "role_skills",
                {"role_id": f"eq.{data['role_id']}", "skill_name": f"ilike.{data['skill_name']}"},
            )
            if existing_rows:
                updated = supabase_client.update(  # type: ignore[union-attr]
                    "role_skills",
                    {"id": f"eq.{existing_rows[0]['id']}"},
                    {
                        "required_level": data["required_level"],
                        "weight": data["weight"],
                        "is_core": data["is_core"],
                    },
                )
                return updated[0] if updated else existing_rows[0]
            return supabase_client.insert("role_skills", data)  # type: ignore[union-attr]
        existing = local_store.fetch_one(
            "SELECT * FROM role_skills WHERE role_id = ? AND lower(skill_name) = lower(?)",
            (data["role_id"], data["skill_name"]),
        )
        if existing:
            local_store.execute(
                "UPDATE role_skills SET required_level = ?, weight = ?, is_core = ? WHERE id = ?",
                (data["required_level"], data["weight"], 1 if data["is_core"] else 0, existing["id"]),
            )
            return local_store.fetch_one("SELECT * FROM role_skills WHERE id = ?", (existing["id"],), bool_fields=["is_core"])  # type: ignore[return-value]
        rsid = str(uuid.uuid4())
        local_store.execute(
            "INSERT INTO role_skills (id, role_id, skill_name, required_level, weight, is_core) VALUES (?, ?, ?, ?, ?, ?)",
            (rsid, data["role_id"], data["skill_name"], data["required_level"], data["weight"], 1 if data["is_core"] else 0),
        )
        return local_store.fetch_one("SELECT * FROM role_skills WHERE id = ?", (rsid,), bool_fields=["is_core"])  # type: ignore[return-value]

    def delete_role_skill(self, role_skill_id: str) -> None:
        if _is_supabase():
            supabase_client.delete("role_skills", {"id": f"eq.{role_skill_id}"})  # type: ignore[union-attr]
            return
        local_store.execute("DELETE FROM role_skills WHERE id = ?", (role_skill_id,))

    # --- Roadmaps & Resources ---
    def list_resources(self) -> List[Dict[str, Any]]:
        if _is_supabase():
            return supabase_client.select("resources", order="skill_name.asc")  # type: ignore[union-attr]
        return local_store.fetch_all("SELECT * FROM resources ORDER BY skill_name ASC")

    def create_resource(self, data: Dict[str, Any]) -> Dict[str, Any]:
        now = utc_now_iso()
        if _is_supabase():
            return supabase_client.insert("resources", data)  # type: ignore[union-attr]
        rid = str(uuid.uuid4())
        local_store.execute(
            "INSERT INTO resources (id, skill_name, title, resource_type, url, provider, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (rid, data["skill_name"], data["title"], data["resource_type"], data["url"], data.get("provider", ""), now),
        )
        return local_store.fetch_one("SELECT * FROM resources WHERE id = ?", (rid,))  # type: ignore[return-value]

    def delete_resource(self, resource_id: str) -> None:
        if _is_supabase():
            supabase_client.delete("resources", {"id": f"eq.{resource_id}"})  # type: ignore[union-attr]
            return
        local_store.execute("DELETE FROM resources WHERE id = ?", (resource_id,))

    def replace_student_roadmap(self, student_id: str, roadmap_data: Dict[str, Any]) -> Dict[str, Any]:
        now = utc_now_iso()
        if _is_supabase():
            supabase_client.delete("roadmaps", {"student_id": f"eq.{student_id}"})  # type: ignore[union-attr]
            rm = supabase_client.insert(  # type: ignore[union-attr]
                "roadmaps",
                {
                    "student_id": student_id,
                    "role_id": roadmap_data["role_id"],
                    "role_title": roadmap_data["role_title"],
                    "existing_skills": roadmap_data["existing_skills"],
                    "missing_skills": roadmap_data["missing_skills"],
                    "improvement_skills": roadmap_data["improvement_skills"],
                    "summary": roadmap_data["summary"],
                },
            )
            modules_out = []
            for mod in roadmap_data["modules"]:
                m_row = supabase_client.insert(  # type: ignore[union-attr]
                    "roadmap_modules",
                    {**mod, "roadmap_id": rm["id"], "student_id": student_id},
                )
                modules_out.append(m_row)
            return {**rm, "modules": modules_out}

        local_store.execute("DELETE FROM roadmaps WHERE student_id = ?", (student_id,))
        rm_id = str(uuid.uuid4())
        local_store.execute(
            """
            INSERT INTO roadmaps (id, student_id, role_id, role_title, existing_skills, missing_skills, improvement_skills, summary, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                rm_id,
                student_id,
                roadmap_data["role_id"],
                roadmap_data["role_title"],
                json.dumps(roadmap_data["existing_skills"]),
                json.dumps(roadmap_data["missing_skills"]),
                json.dumps(roadmap_data["improvement_skills"]),
                roadmap_data["summary"],
                now,
                now,
            ),
        )
        for mod in roadmap_data["modules"]:
            local_store.execute(
                """
                INSERT INTO roadmap_modules
                (id, roadmap_id, student_id, module_order, title, target_skill, learning_objectives, topics, resources, video_links, doc_links, practice_exercises, practical_project, is_completed)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0)
                """,
                (
                    str(uuid.uuid4()),
                    rm_id,
                    student_id,
                    mod["module_order"],
                    mod["title"],
                    mod["target_skill"],
                    json.dumps(mod["learning_objectives"]),
                    json.dumps(mod["topics"]),
                    json.dumps(mod["resources"]),
                    json.dumps(mod["video_links"]),
                    json.dumps(mod["doc_links"]),
                    json.dumps(mod["practice_exercises"]),
                    mod["practical_project"],
                ),
            )
        return self.get_current_roadmap(student_id)  # type: ignore[return-value]

    def get_current_roadmap(self, student_id: str) -> Optional[Dict[str, Any]]:
        if _is_supabase():
            rms = supabase_client.select("roadmaps", {"student_id": f"eq.{student_id}"}, order="created_at.desc")  # type: ignore[union-attr]
            if not rms:
                return None
            rm = rms[0]
            mods = supabase_client.select("roadmap_modules", {"roadmap_id": f"eq.{rm['id']}"}, order="module_order.asc")  # type: ignore[union-attr]
            return {**rm, "modules": mods}

        rm = local_store.fetch_one(
            "SELECT * FROM roadmaps WHERE student_id = ? ORDER BY created_at DESC LIMIT 1",
            (student_id,),
            json_fields=["existing_skills", "missing_skills", "improvement_skills"],
        )
        if not rm:
            return None
        mods = local_store.fetch_all(
            "SELECT * FROM roadmap_modules WHERE roadmap_id = ? ORDER BY module_order ASC",
            (rm["id"],),
            json_fields=["learning_objectives", "topics", "resources", "video_links", "doc_links", "practice_exercises"],
            bool_fields=["is_completed"],
        )
        return {**rm, "modules": mods}

    def update_module_progress(self, student_id: str, module_id: str, is_completed: bool) -> Optional[Dict[str, Any]]:
        completed_at = utc_now_iso() if is_completed else None
        if _is_supabase():
            rows = supabase_client.update(  # type: ignore[union-attr]
                "roadmap_modules",
                {"id": f"eq.{module_id}", "student_id": f"eq.{student_id}"},
                {"is_completed": is_completed, "completed_at": completed_at},
            )
            return rows[0] if rows else None

        local_store.execute(
            "UPDATE roadmap_modules SET is_completed = ?, completed_at = ? WHERE id = ? AND student_id = ?",
            (1 if is_completed else 0, completed_at, module_id, student_id),
        )
        return local_store.fetch_one(
            "SELECT * FROM roadmap_modules WHERE id = ? AND student_id = ?",
            (module_id, student_id),
            json_fields=["learning_objectives", "topics", "resources", "video_links", "doc_links", "practice_exercises"],
            bool_fields=["is_completed"],
        )

    # --- Projects ---
    def list_projects(self) -> List[Dict[str, Any]]:
        if _is_supabase():
            return supabase_client.select("projects", order="difficulty.asc,title.asc")  # type: ignore[union-attr]
        return local_store.fetch_all(
            "SELECT * FROM projects ORDER BY difficulty ASC, title ASC",
            json_fields=["skills_covered", "target_roles", "learning_outcomes", "suggested_features"],
        )

    def create_project(self, data: Dict[str, Any]) -> Dict[str, Any]:
        now = utc_now_iso()
        if _is_supabase():
            return supabase_client.insert("projects", data)  # type: ignore[union-attr]
        pid = str(uuid.uuid4())
        local_store.execute(
            """
            INSERT INTO projects (id, title, description, difficulty, skills_covered, target_roles, learning_outcomes, suggested_features, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                pid,
                data["title"],
                data["description"],
                data["difficulty"],
                json.dumps(data.get("skills_covered", [])),
                json.dumps(data.get("target_roles", [])),
                json.dumps(data.get("learning_outcomes", [])),
                json.dumps(data.get("suggested_features", [])),
                now,
            ),
        )
        return local_store.fetch_one(
            "SELECT * FROM projects WHERE id = ?",
            (pid,),
            json_fields=["skills_covered", "target_roles", "learning_outcomes", "suggested_features"],
        )  # type: ignore[return-value]

    def delete_project(self, project_id: str) -> None:
        if _is_supabase():
            supabase_client.delete("projects", {"id": f"eq.{project_id}"})  # type: ignore[union-attr]
            return
        local_store.execute("DELETE FROM projects WHERE id = ?", (project_id,))

    def list_student_projects(self, student_id: str) -> List[Dict[str, Any]]:
        if _is_supabase():
            return supabase_client.select("student_projects", {"student_id": f"eq.{student_id}"})  # type: ignore[union-attr]
        return local_store.fetch_all("SELECT * FROM student_projects WHERE student_id = ?", (student_id,))

    def upsert_student_project(self, student_id: str, project_id: str, status: str, evidence_notes: str, repo_or_demo_url: str) -> Dict[str, Any]:
        now = utc_now_iso()
        if _is_supabase():
            existing = supabase_client.select("student_projects", {"student_id": f"eq.{student_id}", "project_id": f"eq.{project_id}"})  # type: ignore[union-attr]
            if existing:
                rows = supabase_client.update(  # type: ignore[union-attr]
                    "student_projects",
                    {"id": f"eq.{existing[0]['id']}"},
                    {"status": status, "evidence_notes": evidence_notes, "repo_or_demo_url": repo_or_demo_url, "completed_at": now},
                )
                return rows[0]
            return supabase_client.insert(  # type: ignore[union-attr]
                "student_projects",
                {"student_id": student_id, "project_id": project_id, "status": status, "evidence_notes": evidence_notes, "repo_or_demo_url": repo_or_demo_url, "completed_at": now},
            )

        existing = local_store.fetch_one("SELECT * FROM student_projects WHERE student_id = ? AND project_id = ?", (student_id, project_id))
        if existing:
            local_store.execute(
                "UPDATE student_projects SET status = ?, evidence_notes = ?, repo_or_demo_url = ?, completed_at = ? WHERE id = ?",
                (status, evidence_notes, repo_or_demo_url, now, existing["id"]),
            )
            return local_store.fetch_one("SELECT * FROM student_projects WHERE id = ?", (existing["id"],))  # type: ignore[return-value]
        spid = str(uuid.uuid4())
        local_store.execute(
            "INSERT INTO student_projects (id, student_id, project_id, status, evidence_notes, repo_or_demo_url, completed_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
            (spid, student_id, project_id, status, evidence_notes, repo_or_demo_url, now),
        )
        return local_store.fetch_one("SELECT * FROM student_projects WHERE id = ?", (spid,))  # type: ignore[return-value]

    # --- Opportunities & Live Job Sync ---
    def list_opportunities(self) -> List[Dict[str, Any]]:
        if _is_supabase():
            return supabase_client.select("opportunities", order="created_at.desc")  # type: ignore[union-attr]
        return local_store.fetch_all(
            "SELECT * FROM opportunities ORDER BY is_sample ASC, last_verified_at DESC, created_at DESC",
            json_fields=["required_skills"],
            bool_fields=["is_sample"],
        )

    def create_opportunity(self, data: Dict[str, Any]) -> Dict[str, Any]:
        now = utc_now_iso()
        today = now[:10]
        if _is_supabase():
            return supabase_client.insert(  # type: ignore[union-attr]
                "opportunities",
                {
                    **data,
                    "last_checked_at": today,
                    "first_fetched_at": now,
                    "last_verified_at": now,
                    "last_updated_at": now,
                },
            )
        oid = str(uuid.uuid4())
        loc = data["location"]
        work_mode = data.get("work_mode") or (
            "Remote" if "remote" in loc.lower() else ("Hybrid" if "hybrid" in loc.lower() else "Onsite")
        )
        local_store.execute(
            """
            INSERT INTO opportunities
            (id, title, company, opportunity_type, role_category, description, required_skills, location, eligibility, application_url, source_label, is_sample, last_checked_at, provider_name, provider_job_id, company_logo_url, work_mode, employment_type, experience_level, posting_date, application_deadline, source_url, job_status, first_fetched_at, last_verified_at, last_updated_at, expiry_date, missing_sync_count, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0, ?)
            """,
            (
                oid,
                data["title"],
                data["company"],
                data["opportunity_type"],
                data["role_category"],
                data["description"],
                json.dumps(data.get("required_skills", [])),
                loc,
                data["eligibility"],
                data.get("application_url", ""),
                data.get("source_label", "Sample MVP Listing"),
                1 if data.get("is_sample", True) else 0,
                today,
                data.get("provider_name", "Sample MVP Listing"),
                data.get("provider_job_id", ""),
                data.get("company_logo_url", ""),
                work_mode,
                data.get("employment_type", data["opportunity_type"]),
                data.get("experience_level", "Not provided"),
                data.get("posting_date", today),
                data.get("application_deadline", ""),
                data.get("source_url", ""),
                data.get("job_status", "Active"),
                now,
                now,
                now,
                data.get("expiry_date", ""),
                now,
            ),
        )
        return local_store.fetch_one("SELECT * FROM opportunities WHERE id = ?", (oid,), json_fields=["required_skills"], bool_fields=["is_sample"])  # type: ignore[return-value]

    def upsert_synced_opportunity(self, data: Dict[str, Any]) -> str:
        """Idempotent upsert for synced provider jobs. Returns 'inserted' or 'updated'."""
        now = utc_now_iso()
        today = now[:10]
        provider_name = data["provider_name"]
        provider_job_id = data["provider_job_id"]

        existing = None
        if _is_supabase():
            rows = supabase_client.select(  # type: ignore[union-attr]
                "opportunities",
                {"provider_name": f"eq.{provider_name}", "provider_job_id": f"eq.{provider_job_id}"},
            )
            existing = rows[0] if rows else None
            if not existing and data.get("application_url"):
                rows2 = supabase_client.select("opportunities", {"application_url": f"eq.{data['application_url']}"})  # type: ignore[union-attr]
                existing = rows2[0] if rows2 else None
            if existing:
                supabase_client.update(  # type: ignore[union-attr]
                    "opportunities",
                    {"id": f"eq.{existing['id']}"},
                    {
                        **data,
                        "is_sample": False,
                        "last_checked_at": today,
                        "last_verified_at": now,
                        "last_updated_at": now,
                        "missing_sync_count": 0,
                    },
                )
                return "updated"
            supabase_client.insert(  # type: ignore[union-attr]
                "opportunities",
                {
                    **data,
                    "is_sample": False,
                    "last_checked_at": today,
                    "first_fetched_at": now,
                    "last_verified_at": now,
                    "last_updated_at": now,
                    "missing_sync_count": 0,
                },
            )
            return "inserted"

        existing = local_store.fetch_one(
            "SELECT id FROM opportunities WHERE provider_name = ? AND provider_job_id = ?",
            (provider_name, provider_job_id),
        )
        if not existing and data.get("application_url"):
            existing = local_store.fetch_one(
                "SELECT id FROM opportunities WHERE application_url = ? AND application_url <> ''",
                (data["application_url"],),
            )
        if not existing:
            existing = local_store.fetch_one(
                "SELECT id FROM opportunities WHERE lower(title) = lower(?) AND lower(company) = lower(?) AND lower(location) = lower(?)",
                (data["title"], data["company"], data["location"]),
            )

        if existing:
            local_store.execute(
                """
                UPDATE opportunities SET
                    title = ?, company = ?, opportunity_type = ?, role_category = ?, description = ?,
                    required_skills = ?, location = ?, eligibility = ?, application_url = ?, source_label = ?,
                    is_sample = 0, last_checked_at = ?, company_logo_url = ?, work_mode = ?, employment_type = ?,
                    experience_level = ?, posting_date = ?, application_deadline = ?, source_url = ?,
                    job_status = ?, last_verified_at = ?, last_updated_at = ?, expiry_date = ?, missing_sync_count = 0
                WHERE id = ?
                """,
                (
                    data["title"],
                    data["company"],
                    data["opportunity_type"],
                    data["role_category"],
                    data["description"],
                    json.dumps(data.get("required_skills", [])),
                    data["location"],
                    data["eligibility"],
                    data["application_url"],
                    data["source_label"],
                    today,
                    data.get("company_logo_url", ""),
                    data.get("work_mode", "Not specified"),
                    data.get("employment_type", data["opportunity_type"]),
                    data.get("experience_level", "Not provided"),
                    data.get("posting_date", ""),
                    data.get("application_deadline", ""),
                    data.get("source_url", ""),
                    data.get("job_status", "Active"),
                    now,
                    now,
                    data.get("expiry_date", ""),
                    existing["id"],
                ),
            )
            return "updated"

        oid = str(uuid.uuid4())
        local_store.execute(
            """
            INSERT INTO opportunities
            (id, title, company, opportunity_type, role_category, description, required_skills, location, eligibility, application_url, source_label, is_sample, last_checked_at, provider_name, provider_job_id, company_logo_url, work_mode, employment_type, experience_level, posting_date, application_deadline, source_url, job_status, first_fetched_at, last_verified_at, last_updated_at, expiry_date, missing_sync_count, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0, ?)
            """,
            (
                oid,
                data["title"],
                data["company"],
                data["opportunity_type"],
                data["role_category"],
                data["description"],
                json.dumps(data.get("required_skills", [])),
                data["location"],
                data["eligibility"],
                data["application_url"],
                data["source_label"],
                today,
                provider_name,
                provider_job_id,
                data.get("company_logo_url", ""),
                data.get("work_mode", "Not specified"),
                data.get("employment_type", data["opportunity_type"]),
                data.get("experience_level", "Not provided"),
                data.get("posting_date", ""),
                data.get("application_deadline", ""),
                data.get("source_url", ""),
                data.get("job_status", "Active"),
                now,
                now,
                now,
                data.get("expiry_date", ""),
                now,
            ),
        )
        return "inserted"

    def reconcile_missing_provider_jobs(self, provider_name: str, seen_provider_ids: List[str]) -> int:
        """Applies verification grace policy to jobs missing from a successful provider fetch.
        Missing once/twice -> Verification pending; missing >= 3 consecutive syncs -> Closed.
        """
        now = utc_now_iso()
        pending_count = 0
        seen_set = set(seen_provider_ids)

        if _is_supabase():
            rows = supabase_client.select("opportunities", {"provider_name": f"eq.{provider_name}"})  # type: ignore[union-attr]
            for r in rows:
                if r.get("provider_job_id") in seen_set:
                    continue
                misses = int(r.get("missing_sync_count", 0)) + 1
                new_status = "Closed" if misses >= 3 else "Verification pending"
                if new_status == "Verification pending":
                    pending_count += 1
                supabase_client.update(  # type: ignore[union-attr]
                    "opportunities",
                    {"id": f"eq.{r['id']}"},
                    {"missing_sync_count": misses, "job_status": new_status, "last_updated_at": now},
                )
            return pending_count

        rows = local_store.fetch_all(
            "SELECT id, provider_job_id, missing_sync_count, expiry_date FROM opportunities WHERE provider_name = ? AND is_sample = 0",
            (provider_name,),
        )
        for r in rows:
            if r.get("provider_job_id") in seen_set:
                continue
            misses = int(r.get("missing_sync_count") or 0) + 1
            new_status = "Closed" if misses >= 3 else "Verification pending"
            if new_status == "Verification pending":
                pending_count += 1
            local_store.execute(
                "UPDATE opportunities SET missing_sync_count = ?, job_status = ?, last_updated_at = ? WHERE id = ?",
                (misses, new_status, now, r["id"]),
            )
        return pending_count

    def create_job_sync_log(self, log_data: Dict[str, Any]) -> Dict[str, Any]:
        if _is_supabase():
            return supabase_client.insert("job_sync_logs", log_data)  # type: ignore[union-attr]
        lid = str(uuid.uuid4())
        local_store.execute(
            """
            INSERT INTO job_sync_logs
            (id, trigger_type, status, providers_attempted, jobs_fetched, jobs_inserted, jobs_updated, jobs_pending, error_logs, started_at, completed_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                lid,
                log_data["trigger_type"],
                log_data["status"],
                json.dumps(log_data.get("providers_attempted", [])),
                log_data.get("jobs_fetched", 0),
                log_data.get("jobs_inserted", 0),
                log_data.get("jobs_updated", 0),
                log_data.get("jobs_pending", 0),
                json.dumps(log_data.get("error_logs", [])),
                log_data["started_at"],
                log_data["completed_at"],
            ),
        )
        return local_store.fetch_one(
            "SELECT * FROM job_sync_logs WHERE id = ?",
            (lid,),
            json_fields=["providers_attempted", "error_logs"],
        )  # type: ignore[return-value]

    def list_job_sync_logs(self, limit: int = 15) -> List[Dict[str, Any]]:
        if _is_supabase():
            return supabase_client.select("job_sync_logs", order="started_at.desc")[:limit]  # type: ignore[union-attr]
        return local_store.fetch_all(
            "SELECT * FROM job_sync_logs ORDER BY started_at DESC LIMIT ?",
            (limit,),
            json_fields=["providers_attempted", "error_logs"],
        )

    def delete_opportunity(self, opp_id: str) -> None:
        if _is_supabase():
            supabase_client.delete("opportunities", {"id": f"eq.{opp_id}"})  # type: ignore[union-attr]
            return
        local_store.execute("DELETE FROM opportunities WHERE id = ?", (opp_id,))

    # --- Upgraded Assessment Tables ---
    def list_coding_questions(
        self,
        language: Optional[str] = None,
        category: Optional[str] = None,
        difficulty: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        if _is_supabase():
            rows = supabase_client.select("coding_questions", order="created_at.asc")  # type: ignore[union-attr]
        else:
            rows = local_store.fetch_all(
                "SELECT * FROM coding_questions ORDER BY created_at ASC",
                json_fields=[
                    "language_tags",
                    "sample_inputs",
                    "sample_outputs",
                    "expected_concepts",
                    "starter_code",
                    "reference_solutions",
                    "skills_evaluated",
                ],
            )
        filtered = []
        for r in rows:
            if language and language.lower() != "all":
                tags = [t.lower() for t in (r.get("language_tags") or [])]
                if language.lower() not in tags:
                    continue
            if category and category.lower() != "all":
                if category.lower() not in r.get("category", "").lower():
                    continue
            if difficulty and difficulty.lower() != "all":
                if r.get("difficulty", "").lower() != difficulty.lower():
                    continue
            filtered.append(r)
        return filtered

    def get_coding_question(self, question_id: str) -> Optional[Dict[str, Any]]:
        if _is_supabase():
            rows = supabase_client.select("coding_questions", {"id": f"eq.{question_id}"})  # type: ignore[union-attr]
            return rows[0] if rows else None
        return local_store.fetch_one(
            "SELECT * FROM coding_questions WHERE id = ?",
            (question_id,),
            json_fields=[
                "language_tags",
                "sample_inputs",
                "sample_outputs",
                "expected_concepts",
                "starter_code",
                "reference_solutions",
                "skills_evaluated",
            ],
        )

    def create_coding_question(self, data: Dict[str, Any]) -> Dict[str, Any]:
        now = utc_now_iso()
        test_cases = data.pop("test_cases", [])
        if _is_supabase():
            q = supabase_client.insert("coding_questions", data)  # type: ignore[union-attr]
            for tc in test_cases:
                supabase_client.insert("coding_test_cases", {**tc, "question_id": q["id"]})  # type: ignore[union-attr]
            return q

        qid = str(uuid.uuid4())
        local_store.execute(
            """
            INSERT INTO coding_questions
            (id, title, category, difficulty, language_tags, problem_statement, scenario, requirements, input_format, output_format, constraints, sample_inputs, sample_outputs, expected_concepts, scoring_criteria, starter_code, reference_solutions, admin_notes, time_limit_seconds, skills_evaluated, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                qid,
                data["title"],
                data["category"],
                data["difficulty"],
                json.dumps(data.get("language_tags", [])),
                data["problem_statement"],
                data.get("scenario", ""),
                data.get("requirements", ""),
                data.get("input_format", ""),
                data.get("output_format", ""),
                data.get("constraints", ""),
                json.dumps(data.get("sample_inputs", [])),
                json.dumps(data.get("sample_outputs", [])),
                json.dumps(data.get("expected_concepts", [])),
                data.get("scoring_criteria", ""),
                json.dumps(data.get("starter_code", {})),
                json.dumps(data.get("reference_solutions", {})),
                data.get("admin_notes", ""),
                data.get("time_limit_seconds", 5),
                json.dumps(data.get("skills_evaluated", [])),
                now,
            ),
        )
        for tc in test_cases:
            self.create_coding_test_case(qid, tc)
        return self.get_coding_question(qid)  # type: ignore[return-value]

    def update_coding_question(self, question_id: str, data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        data.pop("test_cases", None)
        if _is_supabase():
            rows = supabase_client.update("coding_questions", {"id": f"eq.{question_id}"}, data)  # type: ignore[union-attr]
            return rows[0] if rows else None

        json_cols = {
            "language_tags", "sample_inputs", "sample_outputs", "expected_concepts",
            "starter_code", "reference_solutions", "skills_evaluated",
        }
        allowed = [
            "title", "category", "difficulty", "language_tags", "problem_statement", "scenario",
            "requirements", "input_format", "output_format", "constraints", "sample_inputs", "sample_outputs",
            "expected_concepts", "scoring_criteria", "starter_code", "reference_solutions", "admin_notes",
            "time_limit_seconds", "skills_evaluated",
        ]
        sets, vals = [], []
        for k in allowed:
            if k in data and data[k] is not None:
                sets.append(f"{k} = ?")
                vals.append(json.dumps(data[k]) if k in json_cols else data[k])
        if sets:
            vals.append(question_id)
            local_store.execute(f"UPDATE coding_questions SET {', '.join(sets)} WHERE id = ?", tuple(vals))
        return self.get_coding_question(question_id)

    def delete_coding_question(self, question_id: str) -> None:
        if _is_supabase():
            supabase_client.delete("coding_questions", {"id": f"eq.{question_id}"})  # type: ignore[union-attr]
            return
        local_store.execute("DELETE FROM coding_questions WHERE id = ?", (question_id,))

    def list_coding_test_cases(self, question_id: str, include_hidden: bool = False) -> List[Dict[str, Any]]:
        if _is_supabase():
            filters = {"question_id": f"eq.{question_id}"}
            if not include_hidden:
                filters["is_hidden"] = "eq.false"
            return supabase_client.select("coding_test_cases", filters)  # type: ignore[union-attr]

        sql = "SELECT * FROM coding_test_cases WHERE question_id = ?"
        if not include_hidden:
            sql += " AND is_hidden = 0"
        return local_store.fetch_all(sql, (question_id,), bool_fields=["is_hidden"])

    def create_coding_test_case(self, question_id: str, tc: Dict[str, Any]) -> Dict[str, Any]:
        now = utc_now_iso()
        if _is_supabase():
            return supabase_client.insert("coding_test_cases", {**tc, "question_id": question_id})  # type: ignore[union-attr]
        tc_id = str(uuid.uuid4())
        local_store.execute(
            "INSERT INTO coding_test_cases (id, question_id, input_data, expected_output, is_hidden, explanation, weight, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (
                tc_id,
                question_id,
                tc.get("input_data", ""),
                tc.get("expected_output", ""),
                1 if tc.get("is_hidden") else 0,
                tc.get("explanation", ""),
                tc.get("weight", 1),
                now,
            ),
        )
        return local_store.fetch_one("SELECT * FROM coding_test_cases WHERE id = ?", (tc_id,), bool_fields=["is_hidden"])  # type: ignore[return-value]

    def delete_coding_test_case(self, tc_id: str) -> None:
        if _is_supabase():
            supabase_client.delete("coding_test_cases", {"id": f"eq.{tc_id}"})  # type: ignore[union-attr]
            return
        local_store.execute("DELETE FROM coding_test_cases WHERE id = ?", (tc_id,))

    def save_coding_submission(self, data: Dict[str, Any]) -> Dict[str, Any]:
        now = utc_now_iso()
        if _is_supabase():
            return supabase_client.insert("coding_submissions", data)  # type: ignore[union-attr]
        sid = str(uuid.uuid4())
        local_store.execute(
            """
            INSERT INTO coding_submissions
            (id, student_id, question_id, language, source_code, is_final_submit, execution_mode, passed_count, total_count, pass_percentage, score, status, test_results, ai_feedback, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                sid,
                data["student_id"],
                data["question_id"],
                data["language"],
                data["source_code"],
                1 if data.get("is_final_submit", True) else 0,
                data["execution_mode"],
                data["passed_count"],
                data["total_count"],
                data["pass_percentage"],
                data["score"],
                data["status"],
                json.dumps(data.get("test_results", [])),
                json.dumps(data.get("ai_feedback", {})),
                now,
            ),
        )
        return self.get_coding_submission(sid, data["student_id"])  # type: ignore[return-value]

    def get_coding_submission(self, submission_id: str, student_id: str) -> Optional[Dict[str, Any]]:
        if _is_supabase():
            rows = supabase_client.select("coding_submissions", {"id": f"eq.{submission_id}", "student_id": f"eq.{student_id}"})  # type: ignore[union-attr]
            return rows[0] if rows else None
        return local_store.fetch_one(
            "SELECT * FROM coding_submissions WHERE id = ? AND student_id = ?",
            (submission_id, student_id),
            json_fields=["test_results", "ai_feedback"],
            bool_fields=["is_final_submit"],
        )

    def list_coding_submissions(self, student_id: str, question_id: Optional[str] = None) -> List[Dict[str, Any]]:
        if _is_supabase():
            filters = {"student_id": f"eq.{student_id}"}
            if question_id:
                filters["question_id"] = f"eq.{question_id}"
            return supabase_client.select("coding_submissions", filters, order="created_at.desc")  # type: ignore[union-attr]

        sql = "SELECT * FROM coding_submissions WHERE student_id = ?"
        params: List[Any] = [student_id]
        if question_id:
            sql += " AND question_id = ?"
            params.append(question_id)
        sql += " ORDER BY created_at DESC"
        return local_store.fetch_all(sql, tuple(params), json_fields=["test_results", "ai_feedback"], bool_fields=["is_final_submit"])

    def list_communication_questions(self, assessment_type: Optional[str] = None) -> List[Dict[str, Any]]:
        if _is_supabase():
            filters = {"assessment_type": f"eq.{assessment_type}"} if assessment_type and assessment_type != "all" else None
            return supabase_client.select("communication_questions", filters, order="created_at.asc")  # type: ignore[union-attr]
        sql = "SELECT * FROM communication_questions WHERE 1=1"
        params: List[Any] = []
        if assessment_type and assessment_type.lower() != "all":
            sql += " AND assessment_type = ?"
            params.append(assessment_type)
        sql += " ORDER BY created_at ASC"
        return local_store.fetch_all(sql, tuple(params), json_fields=["skills_evaluated", "practice_exercises"])

    def get_communication_question(self, question_id: str) -> Optional[Dict[str, Any]]:
        if _is_supabase():
            rows = supabase_client.select("communication_questions", {"id": f"eq.{question_id}"})  # type: ignore[union-attr]
            return rows[0] if rows else None
        return local_store.fetch_one(
            "SELECT * FROM communication_questions WHERE id = ?",
            (question_id,),
            json_fields=["skills_evaluated", "practice_exercises"],
        )

    def create_communication_question(self, data: Dict[str, Any]) -> Dict[str, Any]:
        now = utc_now_iso()
        if _is_supabase():
            return supabase_client.insert("communication_questions", data)  # type: ignore[union-attr]
        qid = str(uuid.uuid4())
        local_store.execute(
            """
            INSERT INTO communication_questions
            (id, assessment_type, title, prompt, scenario_context, difficulty, estimated_minutes, skills_evaluated, rubric, sample_improved_response, practice_exercises, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                qid,
                data["assessment_type"],
                data["title"],
                data["prompt"],
                data.get("scenario_context", ""),
                data.get("difficulty", "Beginner"),
                data.get("estimated_minutes", 10),
                json.dumps(data.get("skills_evaluated", [])),
                data.get("rubric", ""),
                data.get("sample_improved_response", ""),
                json.dumps(data.get("practice_exercises", [])),
                now,
            ),
        )
        return self.get_communication_question(qid)  # type: ignore[return-value]

    def delete_communication_question(self, question_id: str) -> None:
        if _is_supabase():
            supabase_client.delete("communication_questions", {"id": f"eq.{question_id}"})  # type: ignore[union-attr]
            return
        local_store.execute("DELETE FROM communication_questions WHERE id = ?", (question_id,))

    def list_voice_questions(self, category: Optional[str] = None) -> List[Dict[str, Any]]:
        if _is_supabase():
            filters = {"category": f"eq.{category}"} if category and category != "all" else None
            return supabase_client.select("voice_questions", filters, order="created_at.asc")  # type: ignore[union-attr]
        sql = "SELECT * FROM voice_questions WHERE 1=1"
        params: List[Any] = []
        if category and category.lower() != "all":
            sql += " AND category = ?"
            params.append(category)
        sql += " ORDER BY created_at ASC"
        return local_store.fetch_all(sql, tuple(params), json_fields=["skills_evaluated"])

    def get_voice_question(self, question_id: str) -> Optional[Dict[str, Any]]:
        if _is_supabase():
            rows = supabase_client.select("voice_questions", {"id": f"eq.{question_id}"})  # type: ignore[union-attr]
            return rows[0] if rows else None
        return local_store.fetch_one(
            "SELECT * FROM voice_questions WHERE id = ?",
            (question_id,),
            json_fields=["skills_evaluated"],
        )

    def create_voice_question(self, data: Dict[str, Any]) -> Dict[str, Any]:
        now = utc_now_iso()
        if _is_supabase():
            return supabase_client.insert("voice_questions", data)  # type: ignore[union-attr]
        qid = str(uuid.uuid4())
        local_store.execute(
            """
            INSERT INTO voice_questions
            (id, category, title, prompt, instructions, difficulty, estimated_minutes, skills_evaluated, rubric, sample_improved_response, next_practice_prompt, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                qid,
                data["category"],
                data["title"],
                data["prompt"],
                data.get("instructions", ""),
                data.get("difficulty", "Beginner"),
                data.get("estimated_minutes", 5),
                json.dumps(data.get("skills_evaluated", [])),
                data.get("rubric", ""),
                data.get("sample_improved_response", ""),
                data.get("next_practice_prompt", ""),
                now,
            ),
        )
        return self.get_voice_question(qid)  # type: ignore[return-value]

    def delete_voice_question(self, question_id: str) -> None:
        if _is_supabase():
            supabase_client.delete("voice_questions", {"id": f"eq.{question_id}"})  # type: ignore[union-attr]
            return
        local_store.execute("DELETE FROM voice_questions WHERE id = ?", (question_id,))

    def save_unified_attempt(
        self,
        attempt_data: Dict[str, Any],
        eval_data: Dict[str, Any],
        feedback_data: Dict[str, Any],
        skill_evidences: List[Dict[str, Any]],
    ) -> Dict[str, Any]:
        now = utc_now_iso()
        if _is_supabase():
            att = supabase_client.insert("assessment_attempts", attempt_data)  # type: ignore[union-attr]
            ev = supabase_client.insert("assessment_evaluations", {**eval_data, "attempt_id": att["id"]})  # type: ignore[union-attr]
            fb = supabase_client.insert("assessment_feedback", {**feedback_data, "attempt_id": att["id"]})  # type: ignore[union-attr]
            evs = []
            for se in skill_evidences:
                evs.append(supabase_client.insert("assessment_skill_evidence", {**se, "attempt_id": att["id"]}))  # type: ignore[union-attr]
            return {"attempt": att, "evaluation": ev, "feedback": fb, "skill_evidence": evs}

        att_id = str(uuid.uuid4())
        local_store.execute(
            """
            INSERT INTO assessment_attempts
            (id, student_id, category, reference_id, title, difficulty, status, score, max_score, percentage, execution_mode, transcript_or_response, consent_given, started_at, completed_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                att_id,
                attempt_data["student_id"],
                attempt_data["category"],
                attempt_data.get("reference_id", ""),
                attempt_data["title"],
                attempt_data.get("difficulty", "Beginner"),
                attempt_data.get("status", "completed"),
                attempt_data["score"],
                attempt_data.get("max_score", 100),
                attempt_data["percentage"],
                attempt_data["execution_mode"],
                attempt_data.get("transcript_or_response", ""),
                1 if attempt_data.get("consent_given") else 0,
                now,
                now,
            ),
        )
        ev_id = str(uuid.uuid4())
        local_store.execute(
            "INSERT INTO assessment_evaluations (id, attempt_id, student_id, category, overall_score, criteria_scores, evaluation_mode, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (
                ev_id,
                att_id,
                eval_data["student_id"],
                eval_data["category"],
                eval_data["overall_score"],
                json.dumps(eval_data.get("criteria_scores", {})),
                eval_data["evaluation_mode"],
                now,
            ),
        )
        fb_id = str(uuid.uuid4())
        local_store.execute(
            """
            INSERT INTO assessment_feedback
            (id, attempt_id, student_id, strengths, improvements, improved_example, recommended_exercises, suggested_next, summary, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                fb_id,
                att_id,
                feedback_data["student_id"],
                json.dumps(feedback_data.get("strengths", [])),
                json.dumps(feedback_data.get("improvements", [])),
                feedback_data.get("improved_example", ""),
                json.dumps(feedback_data.get("recommended_exercises", [])),
                json.dumps(feedback_data.get("suggested_next", [])),
                feedback_data.get("summary", ""),
                now,
            ),
        )
        saved_evs = []
        for se in skill_evidences:
            se_id = str(uuid.uuid4())
            local_store.execute(
                """
                INSERT INTO assessment_skill_evidence
                (id, student_id, attempt_id, skill_name, assessment_category, proficiency_achieved, score_percentage, evidence_note, validated_skill, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    se_id,
                    se["student_id"],
                    att_id,
                    se["skill_name"],
                    se["assessment_category"],
                    se["proficiency_achieved"],
                    se["score_percentage"],
                    se.get("evidence_note", ""),
                    1 if se.get("validated_skill") else 0,
                    now,
                ),
            )
            saved_evs.append(
                local_store.fetch_one("SELECT * FROM assessment_skill_evidence WHERE id = ?", (se_id,), bool_fields=["validated_skill"])
            )

        att = local_store.fetch_one("SELECT * FROM assessment_attempts WHERE id = ?", (att_id,), bool_fields=["consent_given"])
        ev = local_store.fetch_one("SELECT * FROM assessment_evaluations WHERE id = ?", (ev_id,), json_fields=["criteria_scores"])
        fb = local_store.fetch_one(
            "SELECT * FROM assessment_feedback WHERE id = ?",
            (fb_id,),
            json_fields=["strengths", "improvements", "recommended_exercises", "suggested_next"],
        )
        return {"attempt": att, "evaluation": ev, "feedback": fb, "skill_evidence": saved_evs}

    def list_unified_attempts(self, student_id: Optional[str] = None) -> List[Dict[str, Any]]:
        if _is_supabase():
            filters = {"student_id": f"eq.{student_id}"} if student_id else None
            atts = supabase_client.select("assessment_attempts", filters, order="completed_at.desc")  # type: ignore[union-attr]
            evals = supabase_client.select("assessment_evaluations", filters)  # type: ignore[union-attr]
            fbs = supabase_client.select("assessment_feedback", filters)  # type: ignore[union-attr]
        else:
            if student_id:
                atts = local_store.fetch_all(
                    "SELECT * FROM assessment_attempts WHERE student_id = ? ORDER BY completed_at DESC",
                    (student_id,),
                    bool_fields=["consent_given"],
                )
                evals = local_store.fetch_all(
                    "SELECT * FROM assessment_evaluations WHERE student_id = ?",
                    (student_id,),
                    json_fields=["criteria_scores"],
                )
                fbs = local_store.fetch_all(
                    "SELECT * FROM assessment_feedback WHERE student_id = ?",
                    (student_id,),
                    json_fields=["strengths", "improvements", "recommended_exercises", "suggested_next"],
                )
            else:
                atts = local_store.fetch_all(
                    "SELECT * FROM assessment_attempts ORDER BY completed_at DESC",
                    bool_fields=["consent_given"],
                )
                evals = local_store.fetch_all(
                    "SELECT * FROM assessment_evaluations",
                    json_fields=["criteria_scores"],
                )
                fbs = local_store.fetch_all(
                    "SELECT * FROM assessment_feedback",
                    json_fields=["strengths", "improvements", "recommended_exercises", "suggested_next"],
                )

        ev_map = {e["attempt_id"]: e for e in evals}
        fb_map = {f["attempt_id"]: f for f in fbs}
        return [
            {
                **a,
                "evaluation": ev_map.get(a["id"]),
                "feedback": fb_map.get(a["id"]),
            }
            for a in atts
        ]

    def delete_unified_attempt(self, attempt_id: str, student_id: str) -> int:
        if _is_supabase():
            supabase_client.delete("assessment_attempts", {"id": f"eq.{attempt_id}", "student_id": f"eq.{student_id}"})  # type: ignore[union-attr]
            return 1
        return local_store.execute("DELETE FROM assessment_attempts WHERE id = ? AND student_id = ?", (attempt_id, student_id))

    def list_skill_evidence(self, student_id: str) -> List[Dict[str, Any]]:
        if _is_supabase():
            return supabase_client.select("assessment_skill_evidence", {"student_id": f"eq.{student_id}"}, order="created_at.desc")  # type: ignore[union-attr]
        return local_store.fetch_all(
            "SELECT * FROM assessment_skill_evidence WHERE student_id = ? ORDER BY created_at DESC",
            (student_id,),
            bool_fields=["validated_skill"],
        )

    # --- Claimed Skills & 15-Question Verification Attempts ---
    def list_claimed_skills(self, student_id: str) -> List[Dict[str, Any]]:
        if _is_supabase():
            return supabase_client.select("claimed_skills", {"student_id": f"eq.{student_id}"}, order="updated_at.desc")  # type: ignore[union-attr]
        return local_store.fetch_all(
            "SELECT * FROM claimed_skills WHERE student_id = ? ORDER BY updated_at DESC",
            (student_id,),
            json_fields=["concepts_known"],
        )

    def get_claimed_skill_by_name(self, student_id: str, skill_name: str) -> Optional[Dict[str, Any]]:
        if _is_supabase():
            rows = supabase_client.select("claimed_skills", {"student_id": f"eq.{student_id}", "skill_name": f"ilike.{skill_name}"})  # type: ignore[union-attr]
            return rows[0] if rows else None
        return local_store.fetch_one(
            "SELECT * FROM claimed_skills WHERE student_id = ? AND lower(skill_name) = lower(?)",
            (student_id, skill_name),
            json_fields=["concepts_known"],
        )

    def upsert_claimed_skill(self, student_id: str, data: Dict[str, Any], allow_status_update: bool = False) -> Dict[str, Any]:
        """Creates or updates a claimed skill without duplicate rows per (student_id, skill_name).
        By default never upgrades verification_status to 'Verified' unless allow_status_update=True (from backend grader).
        """
        now = utc_now_iso()
        skill_name = data["skill_name"].strip()
        skill_id = data.get("skill_id")
        if not skill_id:
            cat_match = next((c for c in self.list_catalog_skills() if c["name"].lower() == skill_name.lower()), None)
            skill_id = cat_match["id"] if cat_match else None

        existing = self.get_claimed_skill_by_name(student_id, skill_name)
        if existing:
            next_status = existing.get("verification_status", "Claimed")
            if allow_status_update and data.get("verification_status"):
                # Keep Verified if already verified and no new verification passed? Wait: on retake failure keep historical attempts,
                # update verification_status to Verified on pass or Not Verified if not previously Verified.
                if next_status == "Verified" and data["verification_status"] == "Not Verified":
                    next_status = "Verified"
                else:
                    next_status = data["verification_status"]

            merged_concepts = list(dict.fromkeys([*(existing.get("concepts_known") or []), *(data.get("concepts_known") or [])]))
            if _is_supabase():
                payload = {
                    "skill_id": skill_id or existing.get("skill_id"),
                    "conversation_id": data.get("conversation_id") or existing.get("conversation_id"),
                    "category": data.get("category", existing["category"]),
                    "stated_proficiency": data.get("stated_proficiency", existing["stated_proficiency"]),
                    "concepts_known": merged_concepts,
                    "practical_experience": data.get("practical_experience", existing.get("practical_experience", "")),
                    "projects_evidence": data.get("projects_evidence", existing.get("projects_evidence", "")),
                    "verification_status": next_status,
                    "latest_attempt_id": data.get("latest_attempt_id", existing.get("latest_attempt_id")),
                    "latest_score": data.get("latest_score", existing.get("latest_score")),
                    "correct_answers": data.get("correct_answers", existing.get("correct_answers")),
                    "total_questions": data.get("total_questions", existing.get("total_questions")),
                    "last_assessed_at": data.get("last_assessed_at", existing.get("last_assessed_at")),
                    "updated_at": now,
                }
                rows = supabase_client.update("claimed_skills", {"id": f"eq.{existing['id']}", "student_id": f"eq.{student_id}"}, payload)  # type: ignore[union-attr]
                return rows[0] if rows else existing

            local_store.execute(
                """
                UPDATE claimed_skills SET
                    skill_id = ?, conversation_id = ?, category = ?, stated_proficiency = ?, concepts_known = ?,
                    practical_experience = ?, projects_evidence = ?, verification_status = ?, latest_attempt_id = ?,
                    latest_score = ?, correct_answers = ?, total_questions = ?, last_assessed_at = ?, updated_at = ?
                WHERE id = ? AND student_id = ?
                """,
                (
                    skill_id or existing.get("skill_id"),
                    data.get("conversation_id") or existing.get("conversation_id"),
                    data.get("category", existing["category"]),
                    data.get("stated_proficiency", existing["stated_proficiency"]),
                    json.dumps(merged_concepts),
                    data.get("practical_experience", existing.get("practical_experience", "")),
                    data.get("projects_evidence", existing.get("projects_evidence", "")),
                    next_status,
                    data.get("latest_attempt_id", existing.get("latest_attempt_id")),
                    data.get("latest_score", existing.get("latest_score")),
                    data.get("correct_answers", existing.get("correct_answers")),
                    data.get("total_questions", existing.get("total_questions")),
                    data.get("last_assessed_at", existing.get("last_assessed_at")),
                    now,
                    existing["id"],
                    student_id,
                ),
            )
            return local_store.fetch_one("SELECT * FROM claimed_skills WHERE id = ?", (existing["id"],), json_fields=["concepts_known"])  # type: ignore[return-value]

        status_val = data.get("verification_status", "Claimed") if allow_status_update else "Claimed"
        if _is_supabase():
            return supabase_client.insert(  # type: ignore[union-attr]
                "claimed_skills",
                {
                    "student_id": student_id,
                    "conversation_id": data.get("conversation_id"),
                    "skill_id": skill_id,
                    "skill_name": skill_name,
                    "category": data.get("category", "Programming"),
                    "stated_proficiency": data.get("stated_proficiency", "Beginner"),
                    "concepts_known": data.get("concepts_known", []),
                    "practical_experience": data.get("practical_experience", ""),
                    "projects_evidence": data.get("projects_evidence", ""),
                    "verification_status": status_val,
                    "latest_attempt_id": data.get("latest_attempt_id"),
                    "latest_score": data.get("latest_score"),
                    "correct_answers": data.get("correct_answers"),
                    "total_questions": data.get("total_questions"),
                    "last_assessed_at": data.get("last_assessed_at"),
                },
            )

        csid = str(uuid.uuid4())
        local_store.execute(
            """
            INSERT INTO claimed_skills
            (id, student_id, conversation_id, skill_id, skill_name, category, stated_proficiency, concepts_known, practical_experience, projects_evidence, verification_status, latest_attempt_id, latest_score, correct_answers, total_questions, last_assessed_at, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                csid,
                student_id,
                data.get("conversation_id"),
                skill_id,
                skill_name,
                data.get("category", "Programming"),
                data.get("stated_proficiency", "Beginner"),
                json.dumps(data.get("concepts_known", [])),
                data.get("practical_experience", ""),
                data.get("projects_evidence", ""),
                status_val,
                data.get("latest_attempt_id"),
                data.get("latest_score"),
                data.get("correct_answers"),
                data.get("total_questions"),
                data.get("last_assessed_at"),
                now,
                now,
            ),
        )
        return local_store.fetch_one("SELECT * FROM claimed_skills WHERE id = ?", (csid,), json_fields=["concepts_known"])  # type: ignore[return-value]

    def delete_claimed_skill(self, claimed_id: str, student_id: str) -> int:
        if _is_supabase():
            supabase_client.delete("claimed_skills", {"id": f"eq.{claimed_id}", "student_id": f"eq.{student_id}"})  # type: ignore[union-attr]
            return 1
        return local_store.execute("DELETE FROM claimed_skills WHERE id = ? AND student_id = ?", (claimed_id, student_id))

    def create_verification_attempt(self, data: Dict[str, Any]) -> Dict[str, Any]:
        now = utc_now_iso()
        skill_name = data["skill_name"].strip()
        skill_id = data.get("skill_id")
        if not skill_id:
            cat_match = next((c for c in self.list_catalog_skills() if c["name"].lower() == skill_name.lower()), None)
            skill_id = cat_match["id"] if cat_match else None

        if _is_supabase():
            return supabase_client.insert(  # type: ignore[union-attr]
                "skill_verification_attempts",
                {
                    "student_id": data["student_id"],
                    "skill_id": skill_id,
                    "skill_name": skill_name,
                    "stated_proficiency": data.get("stated_proficiency", "Beginner"),
                    "difficulty": data.get("difficulty", "Beginner"),
                    "status": "in_progress",
                    "total_questions": data.get("total_questions", 15),
                    "evaluation_mode": data.get("evaluation_mode", "curated_adaptive"),
                    "questions_snapshot": data["questions_snapshot"],
                    "answers_snapshot": [],
                },
            )

        aid = str(uuid.uuid4())
        local_store.execute(
            """
            INSERT INTO skill_verification_attempts
            (id, student_id, skill_id, skill_name, stated_proficiency, difficulty, status, total_questions, correct_answers, incorrect_answers, score_percentage, passed, verification_status, evaluation_mode, questions_snapshot, answers_snapshot, started_at)
            VALUES (?, ?, ?, ?, ?, ?, 'in_progress', ?, 0, 0, 0, 0, 'In Progress', ?, ?, '[]', ?)
            """,
            (
                aid,
                data["student_id"],
                skill_id,
                skill_name,
                data.get("stated_proficiency", "Beginner"),
                data.get("difficulty", "Beginner"),
                data.get("total_questions", 15),
                data.get("evaluation_mode", "curated_adaptive"),
                json.dumps(data["questions_snapshot"]),
                now,
            ),
        )
        return local_store.fetch_one(
            "SELECT * FROM skill_verification_attempts WHERE id = ?",
            (aid,),
            json_fields=["questions_snapshot", "answers_snapshot"],
            bool_fields=["passed"],
        )  # type: ignore[return-value]

    def get_verification_attempt(self, attempt_id: str, student_id: str) -> Optional[Dict[str, Any]]:
        if _is_supabase():
            rows = supabase_client.select("skill_verification_attempts", {"id": f"eq.{attempt_id}", "student_id": f"eq.{student_id}"})  # type: ignore[union-attr]
            return rows[0] if rows else None
        return local_store.fetch_one(
            "SELECT * FROM skill_verification_attempts WHERE id = ? AND student_id = ?",
            (attempt_id, student_id),
            json_fields=["questions_snapshot", "answers_snapshot"],
            bool_fields=["passed"],
        )

    def complete_verification_attempt(self, attempt_id: str, student_id: str, results: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        now = utc_now_iso()
        if _is_supabase():
            rows = supabase_client.update(  # type: ignore[union-attr]
                "skill_verification_attempts",
                {"id": f"eq.{attempt_id}", "student_id": f"eq.{student_id}"},
                {
                    "status": "completed",
                    "correct_answers": results["correct_answers"],
                    "incorrect_answers": results["incorrect_answers"],
                    "score_percentage": results["score_percentage"],
                    "passed": results["passed"],
                    "verification_status": results["verification_status"],
                    "evaluation_mode": results["evaluation_mode"],
                    "answers_snapshot": results["question_results"],
                    "completed_at": now,
                },
            )
            return rows[0] if rows else None

        local_store.execute(
            """
            UPDATE skill_verification_attempts SET
                status = 'completed',
                correct_answers = ?,
                incorrect_answers = ?,
                score_percentage = ?,
                passed = ?,
                verification_status = ?,
                evaluation_mode = ?,
                answers_snapshot = ?,
                completed_at = ?
            WHERE id = ? AND student_id = ?
            """,
            (
                results["correct_answers"],
                results["incorrect_answers"],
                results["score_percentage"],
                1 if results["passed"] else 0,
                results["verification_status"],
                results["evaluation_mode"],
                json.dumps(results["question_results"]),
                now,
                attempt_id,
                student_id,
            ),
        )
        return self.get_verification_attempt(attempt_id, student_id)

    def list_verification_attempts(self, student_id: str, skill_name: Optional[str] = None) -> List[Dict[str, Any]]:
        if _is_supabase():
            filters: Dict[str, str] = {"student_id": f"eq.{student_id}"}
            if skill_name:
                filters["skill_name"] = f"ilike.{skill_name}"
            return supabase_client.select("skill_verification_attempts", filters, order="started_at.desc")  # type: ignore[union-attr]

        if skill_name:
            return local_store.fetch_all(
                "SELECT id, student_id, skill_id, skill_name, stated_proficiency, difficulty, status, total_questions, correct_answers, incorrect_answers, score_percentage, passed, verification_status, evaluation_mode, started_at, completed_at FROM skill_verification_attempts WHERE student_id = ? AND lower(skill_name) = lower(?) ORDER BY started_at DESC",
                (student_id, skill_name),
                bool_fields=["passed"],
            )
        return local_store.fetch_all(
            "SELECT id, student_id, skill_id, skill_name, stated_proficiency, difficulty, status, total_questions, correct_answers, incorrect_answers, score_percentage, passed, verification_status, evaluation_mode, started_at, completed_at FROM skill_verification_attempts WHERE student_id = ? ORDER BY started_at DESC",
            (student_id,),
            bool_fields=["passed"],
        )

    def list_completed_verification_attempts_with_answers(self, student_id: str, skill_name: str) -> List[Dict[str, Any]]:
        if _is_supabase():
            return supabase_client.select(  # type: ignore[union-attr]
                "skill_verification_attempts",
                {"student_id": f"eq.{student_id}", "skill_name": f"ilike.{skill_name}", "status": "eq.completed"},
                order="started_at.desc",
            )
        return local_store.fetch_all(
            "SELECT * FROM skill_verification_attempts WHERE student_id = ? AND lower(skill_name) = lower(?) AND status = 'completed' ORDER BY started_at DESC",
            (student_id, skill_name),
            json_fields=["questions_snapshot", "answers_snapshot"],
            bool_fields=["passed"],
        )

    def list_student_question_history(self, student_id: str, skill_name: str) -> List[Dict[str, Any]]:
        if _is_supabase():
            return supabase_client.select(  # type: ignore[union-attr]
                "student_question_history",
                {"student_id": f"eq.{student_id}", "skill_name": f"ilike.{skill_name}"},
                order="created_at.desc",
            )
        return local_store.fetch_all(
            "SELECT * FROM student_question_history WHERE student_id = ? AND lower(skill_name) = lower(?) ORDER BY created_at DESC",
            (student_id, skill_name),
        )

    def record_student_question_history(
        self,
        student_id: str,
        attempt_id: str,
        skill_name: str,
        entries: List[Dict[str, Any]],
    ) -> None:
        now = utc_now_iso()
        for e in entries:
            if _is_supabase():
                supabase_client.insert(  # type: ignore[union-attr]
                    "student_question_history",
                    {
                        "student_id": student_id,
                        "attempt_id": attempt_id,
                        "skill_name": skill_name,
                        "difficulty": e["difficulty"],
                        "question_type": e["question_type"],
                        "concept": e.get("concept", ""),
                        "question_hash": e["question_hash"],
                        "normalized_prompt": e["normalized_prompt"],
                        "prompt": e["prompt"],
                    },
                )
            else:
                local_store.execute(
                    """
                    INSERT INTO student_question_history
                    (id, student_id, attempt_id, skill_name, difficulty, question_type, concept, question_hash, normalized_prompt, prompt, created_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        str(uuid.uuid4()),
                        student_id,
                        attempt_id,
                        skill_name,
                        e["difficulty"],
                        e["question_type"],
                        e.get("concept", ""),
                        e["question_hash"],
                        e["normalized_prompt"],
                        e["prompt"],
                        now,
                    ),
                )

    # --- Independent Assessment & Project Streak Persistence ---
    def record_streak_activity(
        self,
        student_id: str,
        activity_type: str,
        related_record_id: str,
        activity_date: str,
        occurred_at: str,
    ) -> Optional[Dict[str, Any]]:
        if _is_supabase():
            existing = supabase_client.select(  # type: ignore[union-attr]
                "streak_activities",
                {
                    "student_id": f"eq.{student_id}",
                    "activity_type": f"eq.{activity_type}",
                    "related_record_id": f"eq.{related_record_id}",
                },
            )
            if existing:
                return existing[0]
            return supabase_client.insert(  # type: ignore[union-attr]
                "streak_activities",
                {
                    "student_id": student_id,
                    "activity_type": activity_type,
                    "related_record_id": related_record_id,
                    "activity_date": activity_date,
                    "occurred_at": occurred_at,
                },
            )

        existing = local_store.fetch_one(
            "SELECT * FROM streak_activities WHERE student_id = ? AND activity_type = ? AND related_record_id = ?",
            (student_id, activity_type, related_record_id),
        )
        if existing:
            return existing
        aid = str(uuid.uuid4())
        local_store.execute(
            """
            INSERT INTO streak_activities (id, student_id, activity_type, related_record_id, activity_date, occurred_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (aid, student_id, activity_type, related_record_id, activity_date, occurred_at),
        )
        return local_store.fetch_one("SELECT * FROM streak_activities WHERE id = ?", (aid,))

    def list_streak_activities(self, student_id: str, activity_type: str) -> List[Dict[str, Any]]:
        if _is_supabase():
            return supabase_client.select(  # type: ignore[union-attr]
                "streak_activities",
                {"student_id": f"eq.{student_id}", "activity_type": f"eq.{activity_type}"},
                order="occurred_at.desc",
            )
        return local_store.fetch_all(
            "SELECT * FROM streak_activities WHERE student_id = ? AND activity_type = ? ORDER BY occurred_at DESC",
            (student_id, activity_type),
        )

    def award_streak_milestone(
        self,
        student_id: str,
        streak_type: str,
        milestone_days: int,
    ) -> Optional[Dict[str, Any]]:
        now = utc_now_iso()
        if _is_supabase():
            existing = supabase_client.select(  # type: ignore[union-attr]
                "streak_milestones",
                {
                    "student_id": f"eq.{student_id}",
                    "streak_type": f"eq.{streak_type}",
                    "milestone_days": f"eq.{milestone_days}",
                },
            )
            if existing:
                return existing[0]
            return supabase_client.insert(  # type: ignore[union-attr]
                "streak_milestones",
                {"student_id": student_id, "streak_type": streak_type, "milestone_days": milestone_days, "awarded_at": now},
            )

        existing = local_store.fetch_one(
            "SELECT * FROM streak_milestones WHERE student_id = ? AND streak_type = ? AND milestone_days = ?",
            (student_id, streak_type, milestone_days),
        )
        if existing:
            return existing
        mid = str(uuid.uuid4())
        local_store.execute(
            "INSERT INTO streak_milestones (id, student_id, streak_type, milestone_days, awarded_at) VALUES (?, ?, ?, ?, ?)",
            (mid, student_id, streak_type, milestone_days, now),
        )
        return local_store.fetch_one("SELECT * FROM streak_milestones WHERE id = ?", (mid,))

    def list_streak_milestones(self, student_id: str, streak_type: str) -> List[Dict[str, Any]]:
        if _is_supabase():
            return supabase_client.select(  # type: ignore[union-attr]
                "streak_milestones",
                {"student_id": f"eq.{student_id}", "streak_type": f"eq.{streak_type}"},
                order="milestone_days.asc",
            )
        return local_store.fetch_all(
            "SELECT * FROM streak_milestones WHERE student_id = ? AND streak_type = ? ORDER BY milestone_days ASC",
            (student_id, streak_type),
        )


repo = Repo()
