from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, delete

from app.db.session import get_db

from app.core.dependencies import require_company_user
from app.core.meeting_permissions import (
    ensure_same_company,
    ensure_meeting_participant,
    ensure_meeting_host
)

from app.models.meeting_question import MeetingQuestion

router = APIRouter(prefix="/api/v1/meeting-qa", tags=["Meeting Q&A"])


# ---------------------------------------------------------
# ASK QUESTION (participant)
# ---------------------------------------------------------
@router.post("/{meeting_id}")
async def ask_question(
    meeting_id: str,
    question: str,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_company_user)
):

    # RBAC: must be participant
    await ensure_meeting_participant(meeting_id, user, db)

    q = MeetingQuestion(
        meeting_id=meeting_id,
        user_id=user.id,
        question=question
    )

    db.add(q)
    await db.commit()

    return {
        "status": "question_added",
        "question": question
    }


# ---------------------------------------------------------
# LIST QUESTIONS (participant)
# ---------------------------------------------------------
@router.get("/{meeting_id}")
async def list_questions(
    meeting_id: str,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_company_user)
):

    await ensure_meeting_participant(meeting_id, user, db)

    query = select(MeetingQuestion).where(
        MeetingQuestion.meeting_id == meeting_id
    )

    result = await db.execute(query)

    questions = result.scalars().all()

    return questions


# ---------------------------------------------------------
# DELETE QUESTION (host / admin)
# ---------------------------------------------------------
@router.delete("/{question_id}")
async def delete_question(
    question_id: str,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_company_user)
):

    query = select(MeetingQuestion).where(
        MeetingQuestion.id == question_id
    )

    result = await db.execute(query)

    question = result.scalar_one_or_none()

    if not question:
        raise HTTPException(404, "Question not found")

    # RBAC → host/admin only
    await ensure_meeting_host(question.meeting_id, user, db)

    await db.delete(question)
    await db.commit()

    return {"status": "question_deleted"}

@router.post("/{question_id}/answer")
async def answer_question(
    question_id: str,
    answer: str,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_company_user)
):

    query = select(MeetingQuestion).where(
        MeetingQuestion.id == question_id
    )

    result = await db.execute(query)

    question = result.scalar_one_or_none()

    if not question:
        raise HTTPException(404, "Question not found")

    await ensure_meeting_host(question.meeting_id, user, db)

    question.answer = answer

    await db.commit()

    return {"status": "answered"}

@router.post("/{question_id}/upvote")
async def upvote_question(
    question_id: str,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_company_user)
):

    query = select(MeetingQuestion).where(
        MeetingQuestion.id == question_id
    )

    result = await db.execute(query)

    question = result.scalar_one_or_none()

    if not question:
        raise HTTPException(404, "Question not found")

    await ensure_meeting_participant(question.meeting_id, user, db)

    question.upvotes += 1

    await db.commit()

    return {"upvotes": question.upvotes}

@router.post("/{question_id}/pin")
async def pin_question(
    question_id: str,
    db: AsyncSession = Depends(get_db),
    user=Depends(require_company_user)
):

    query = select(MeetingQuestion).where(
        MeetingQuestion.id == question_id
    )

    result = await db.execute(query)

    question = result.scalar_one_or_none()

    if not question:
        raise HTTPException(404, "Question not found")

    await ensure_meeting_host(question.meeting_id, user, db)

    question.is_pinned = True

    await db.commit()

    return {"status": "question_pinned"}