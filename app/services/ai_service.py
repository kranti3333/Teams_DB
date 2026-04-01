from app.bot_engine.bot_manager import BotManager

manager = BotManager()


# ==========================================
# GENERAL AI
# ==========================================

async def assistant_chat(message: str):
    return await manager.execute("assistant", message)


async def smart_reply(message: str):
    return await manager.execute("smart_reply", message)


async def sentiment_analysis(text: str):
    return await manager.execute("sentiment", text)


async def document_analysis(text: str):
    return await manager.execute("document", text)


async def summarize_text(text: str):
    return await manager.execute("summary", text)


async def translate_text(data: dict):
    return await manager.execute("translation", data)


# ==========================================
# KNOWLEDGE + HR
# ==========================================

async def knowledge_bot(question: str):
    return await manager.execute("knowledge", question)


async def hr_bot(question: str):
    return await manager.execute("hr", question)


# ==========================================
# WORKSPACE AUTOMATION
# ==========================================

async def create_reminder_ai(message: str):
    return await manager.execute("reminder", message)


async def request_leave_ai(message: str):
    return await manager.execute("leave", message)


async def submit_expense_ai(message: str):
    return await manager.execute("expense", message)


async def create_ticket_ai(issue: str):
    return await manager.execute("it_support", issue)


# ==========================================
# MEETING AI
# ==========================================

async def generate_meeting_summary(transcript: str):
    return await manager.execute("meeting", transcript)