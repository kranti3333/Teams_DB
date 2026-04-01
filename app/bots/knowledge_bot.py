from app.bots.base_bot import BaseBot
from app.services.rag_service import RAGService


class KnowledgeBot(BaseBot):

    name = "knowledge"

    async def handle(self, message: str):

        rag = RAGService()

        return await rag.ask_knowledge(message)