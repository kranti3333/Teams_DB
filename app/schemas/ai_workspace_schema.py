from pydantic import BaseModel


class ReminderRequest(BaseModel):
    message: str


class LeaveRequest(BaseModel):
    message: str


class ExpenseRequest(BaseModel):
    message: str


class TicketRequest(BaseModel):
    issue: str