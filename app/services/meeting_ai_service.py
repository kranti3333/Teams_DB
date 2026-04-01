from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.core.ai_client import generate_ai_response
from app.models.meeting_transcript import MeetingTranscript
from app.models.meeting_task import MeetingTask


# =====================================================
# CLASS VERSION (used by meeting_bot)
# =====================================================

class MeetingAIService:

    async def generate_meeting_notes(self, transcript: str):

        prompt = f"""
        Analyze the following meeting transcript.

        Transcript:
        {transcript}

        Provide:
        1. Meeting Summary
        2. Action Items
        """

        return await generate_ai_response(prompt)


    async def extract_action_items(self, transcript: str):

        prompt = f"""
        Extract action items from the meeting transcript.

        Transcript:
        {transcript}

        Format:
        - task
        """

        return await generate_ai_response(prompt)


    async def extract_questions(self, transcript: str):

        prompt = f"""
        Extract important questions discussed in this meeting.

        Transcript:
        {transcript}

        Format:
        - question
        """

        return await generate_ai_response(prompt)


    async def analyze_sentiment(self, transcript: str):

        prompt = f"""
        Analyze the overall sentiment of this meeting.

        Transcript:
        {transcript}

        Return only one word:
        Positive
        Neutral
        Negative
        """

        return await generate_ai_response(prompt)


# =====================================================
# FUNCTION VERSION (used by meeting_ai_router)
# =====================================================

async def generate_live_notes(db: AsyncSession, meeting_id: str):

    result = await db.execute(
        select(MeetingTranscript.text)
        .where(MeetingTranscript.meeting_id == meeting_id)
        .order_by(MeetingTranscript.created_at.desc())
        .limit(20)
    )

    transcripts = result.scalars().all()

    transcript_text = "\n".join(transcripts)

    prompt = f"""
    Create short bullet meeting notes from this transcript.

    Transcript:
    {transcript_text}
    """

    notes = await generate_ai_response(prompt)

    return notes


async def extract_meeting_tasks(db: AsyncSession, meeting_id: str):

    result = await db.execute(
        select(MeetingTranscript.text)
        .where(MeetingTranscript.meeting_id == meeting_id)
    )

    transcripts = result.scalars().all()

    transcript_text = "\n".join(transcripts)

    prompt = f"""
    Extract action items from this meeting transcript.

    Transcript:
    {transcript_text}

    Format:
    - task
    """

    response = await generate_ai_response(prompt)

    tasks = []

    for line in response.split("\n"):

        if line.strip():

            task = MeetingTask(
                meeting_id=meeting_id,
                task=line.replace("-", "").strip()
            )

            db.add(task)

            tasks.append(task.task)

    await db.commit()

    return tasks