from app.core.ai_client import generate_ai_response


class HRService:

    async def answer_hr_question(self, question: str):

        prompt = f"""
        You are an HR assistant.

        Answer the employee question clearly.

        Question:
        {question}
        """

        return await generate_ai_response(prompt)