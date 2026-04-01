from pydantic import BaseModel


class MeetingSummaryRequest(BaseModel):
    transcript: str


class TranscriptChunk(BaseModel):

    text: str
    speaker_id: str | None = None


class MeetingNotesResponse(BaseModel):

    notes: str


class MeetingTasksResponse(BaseModel):

    tasks: list[str]