from sqlalchemy.ext.asyncio import AsyncSession
from app.models.ticket import Ticket


class TicketService:

    async def create_ticket(self, db: AsyncSession, user_id, issue):

        ticket = Ticket(
            user_id=user_id,
            issue=issue
        )

        db.add(ticket)

        await db.commit()

        await db.refresh(ticket)

        return ticket