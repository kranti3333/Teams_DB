from app.services.vector_service import search_vectors
from app.core.ai_client import generate_ai_response


class RAGService:

    async def ask_knowledge(self, question: str):

        docs = await search_vectors(question)

        context = "\n".join(docs)

        prompt = f"""
        Use company knowledge below to answer.

        {context}

        Question:
        {question}
        """

        return await generate_ai_response(prompt)