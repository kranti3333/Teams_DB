from app.bots.assistant_bot import AssistantBot
from app.bots.knowledge_bot import KnowledgeBot
from app.bots.document_bot import DocumentBot
from app.bots.summary_bot import SummaryBot
from app.bots.meeting_bot import MeetingBot
from app.bots.smart_reply_bot import SmartReplyBot
from app.bots.leave_bot import LeaveBot
from app.bots.expense_bot import ExpenseBot
from app.bots.hr_bot import HRBot
from app.bots.it_support_bot import ITSupportBot
from app.bots.standup_bot import StandupBot
from app.bots.reminder_bot import ReminderBot
from app.bots.translation_bot import TranslationBot
from app.bots.sentiment_bot import SentimentBot
from app.bots.survey_bot import SurveyBot


class BotManager:

    bots = {
        "assistant": AssistantBot(),
        "knowledge": KnowledgeBot(),
        "document": DocumentBot(),
        "summary": SummaryBot(),
        "meeting": MeetingBot(),
        "smart_reply": SmartReplyBot(),
        "leave": LeaveBot(),
        "expense": ExpenseBot(),
        "hr": HRBot(),
        "it_support": ITSupportBot(),
        "standup": StandupBot(),
        "reminder": ReminderBot(),
        "translation": TranslationBot(),
        "sentiment": SentimentBot(),
        "survey": SurveyBot(),
    }

    async def execute(self, bot_name: str, message: str):

        bot = self.bots.get(bot_name)

        if not bot:
            raise Exception("Bot not found")

        return await bot.handle(message)
    
# Remove-Item Env:OPENAI_API_KEY