from pydantic import BaseModel


class AIMessageRequest(BaseModel):
    message: str


class AITextRequest(BaseModel):
    text: str


class AIQuestionRequest(BaseModel):
    question: str


class AITranslateRequest(BaseModel):
    text: str
    language: str


class AISummaryRequest(BaseModel):
    text: str