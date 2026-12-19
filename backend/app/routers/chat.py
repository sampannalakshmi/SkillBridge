from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query

from app.db_repo import repo
from app.dependencies import get_current_user, require_student
from app.schemas.chat import ChatMessageRequest, ChatStartRequest, GenerateProfileRequest
from app.services.ai_service import ai_service
from app.services.skill_discovery import (
    DISCOVERY_DOMAINS,
    generate_adaptive_reply,
    generate_skill_profile_from_conversation,
)

router = APIRouter(prefix="/api/chat", tags=["AI Skill Discovery"], dependencies=[Depends(require_student)])


@router.post("/start")
def start_conversation(payload: ChatStartRequest, current_user: dict = Depends(get_current_user)):
    conv = repo.create_conversation(current_user["id"], payload.title or "Skill Discovery Session")
    greeting = (
        f"Hello {current_user['full_name'].split()[0]}! Welcome to SkillBridge. "
        "Instead of a resume, let's discover what you actually know through a quick conversation. "
        "To start off, which programming languages have you learned or tried so far?"
    )
    ai_msg = repo.add_message(
        conv["id"],
        current_user["id"],
        "ai",
        greeting,
        {"mode": ai_service.mode_label, "domain": "programming_languages"},
    )
    return {
        "conversation": conv,
        "messages": [ai_msg],
        "covered_topics": [],
        "coverage_percent": 0,
        "total_domains": len(DISCOVERY_DOMAINS),
        "mode": ai_service.mode_label,
    }


@router.post("/message")
def send_message(payload: ChatMessageRequest, current_user: dict = Depends(get_current_user)):
    conv = repo.get_conversation(payload.conversation_id, current_user["id"])
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found.")

    repo.add_message(conv["id"], current_user["id"], "student", payload.message.strip())
    all_messages = repo.list_messages(conv["id"])

    reply_text, updated_topics, mode = generate_adaptive_reply(
        all_messages, conv.get("covered_topics") or [], current_user
    )
    new_turn_count = int(conv.get("turn_count", 0)) + 1
    repo.update_conversation(conv["id"], updated_topics, new_turn_count, "active")

    ai_msg = repo.add_message(
        conv["id"],
        current_user["id"],
        "ai",
        reply_text,
        {"mode": mode, "covered_topics": updated_topics},
    )
    coverage_percent = round((len(updated_topics) / len(DISCOVERY_DOMAINS)) * 100)
    return {
        "conversation_id": conv["id"],
        "ai_message": ai_msg,
        "covered_topics": updated_topics,
        "coverage_percent": min(100, coverage_percent),
        "mode": mode,
        "ready_for_profile": new_turn_count >= 2,
    }


@router.get("/history")
def get_history(
    conversation_id: Optional[str] = Query(default=None),
    current_user: dict = Depends(get_current_user),
):
    conversations = repo.list_conversations(current_user["id"])
    active_conv = None
    messages = []
    if conversation_id:
        active_conv = repo.get_conversation(conversation_id, current_user["id"])
    elif conversations:
        active_conv = conversations[0]

    if active_conv:
        messages = repo.list_messages(active_conv["id"])

    return {
        "conversations": conversations,
        "active_conversation": active_conv,
        "messages": messages,
        "domains": [{"key": k, "label": lbl} for k, lbl in DISCOVERY_DOMAINS],
        "mode": ai_service.mode_label,
    }


@router.post("/generate-profile")
def generate_profile(payload: GenerateProfileRequest, current_user: dict = Depends(get_current_user)):
    from urllib.parse import quote

    conv = repo.get_conversation(payload.conversation_id, current_user["id"])
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found.")

    messages = repo.list_messages(conv["id"])
    student_msgs = [m for m in messages if m["sender"] == "student"]
    if not student_msgs:
        raise HTTPException(status_code=400, detail="Please share at least one response before generating your skill profile.")

    profile, mode = generate_skill_profile_from_conversation(messages, current_user)
    claimed_rows = []
    catalog_by_name = {c["name"].lower(): c for c in repo.list_catalog_skills()}

    if payload.save_to_profile:
        # IMPORTANT: Discovery records CLAIMED SKILLS only. Skills are NOT added to Verified My Skills
        # or Career Recommendations until the student passes each 15-question verification test (>= 75%).
        for sk in profile.skills:
            cat_match = catalog_by_name.get(sk.skill_name.lower())
            saved_claim = repo.upsert_claimed_skill(
                current_user["id"],
                {
                    "conversation_id": conv["id"],
                    "skill_id": cat_match["id"] if cat_match else None,
                    "skill_name": sk.skill_name,
                    "category": sk.category,
                    "stated_proficiency": sk.proficiency,
                    "concepts_known": sk.concepts_known,
                    "practical_experience": sk.practical_experience,
                    "projects_evidence": sk.projects_evidence,
                },
                allow_status_update=False,
            )
            claimed_rows.append(
                {
                    **saved_claim,
                    "assessment_route": f"/assessment/skill-test?skill={quote(saved_claim['skill_name'])}",
                }
            )

        if profile.interests or profile.career_goals:
            repo.update_student(
                current_user["id"],
                {
                    "interests": profile.interests or current_user.get("interests") or [],
                    "career_goals": profile.career_goals or current_user.get("career_goals") or "",
                },
            )
        repo.update_conversation(conv["id"], conv.get("covered_topics") or [], conv.get("turn_count", 0), "completed")

    profile_dict = profile.model_dump()
    profile_dict["summary"] = (
        f"Identified {len(profile.skills)} claimed skill(s) from {len(student_msgs)} student response(s). "
        "Claimed skills do NOT count toward Verified My Skills or Career Recommendations yet — "
        "pass each skill's 15-question verification test (>= 75%) to verify them."
    )

    return {
        "profile": profile_dict,
        "claimed_skills": claimed_rows,
        "saved_skills": [],  # Unverified claims are never automatically saved into Verified My Skills
        "mode": mode,
    }
