from sqlalchemy.ext.asyncio import AsyncSession
from app.models.document import Document


class DocumentService:

    async def save_document(self, db: AsyncSession, name: str, content: str):

        doc = Document(name=name, content=content)

        db.add(doc)
        await db.commit()
        await db.refresh(doc)

        return doc