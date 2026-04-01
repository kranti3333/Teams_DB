from fastapi import FastAPI
from sqlalchemy import text

import app.models

from app.db.session import engine
from app.models.base import Base

# Core Routers
from app.routers import auth
from app.routers import superadmin
from app.routers import company_admin
from app.routers import team_router

# Messaging Routers
from app.routers import channels_router
from app.routers import members_router
from app.routers import messages_router
from app.routers import direct_message_router
from app.routers import reactions_router
from app.routers import attachments_router
from app.routers import message_reads_router
from app.routers import bookmarks_router
from app.routers import mentions_router
from app.routers import search_router

# Presence + Typing
from app.routers import presence_router
from app.routers import typing_router
from app.routers.meeting_router import router as meetings_router
from app.routers.meeting_ai_router import router as meeting_ai_router 
from app.routers.meeting_poll_router import router as poll_router
from app.routers.meeting_qa_router import router as qa_router
from app.routers.breakout_room_router import router as breakout_router
from app.routers.meeting_analytics_router import router as meet_analytics_router

# WebSocket Router
from app.routers import websocket
from app.websocket.redis_listener import redis_subscriber
from app.workers.message_worker import start_message_worker
from app.workers.meeting_worker import start_meeting_worker
from app.workers.meeting_pubsub_worker import start_meeting_pubsub_worker

import asyncio


app = FastAPI(title="Levitica Enterprise Collaboration Teams")


# -----------------------------
# DATABASE STARTUP
# -----------------------------
@app.on_event("startup")
async def startup():

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
        #await conn.execute(text("SELECT 1"))
    asyncio.create_task(redis_subscriber())
    asyncio.create_task(start_message_worker())
    asyncio.create_task(start_meeting_worker())
    asyncio.create_task(start_meeting_pubsub_worker())
# -----------------------------
# CORE SYSTEM ROUTERS
# -----------------------------
app.include_router(auth.router)
app.include_router(superadmin.router)
app.include_router(company_admin.router)
app.include_router(team_router.router)


# -----------------------------
# MESSAGING ROUTERS
# -----------------------------
app.include_router(channels_router.router)
app.include_router(members_router.router)
app.include_router(messages_router.router)
app.include_router(direct_message_router.router)
app.include_router(reactions_router.router)
app.include_router(attachments_router.router)
app.include_router(message_reads_router.router)
app.include_router(bookmarks_router.router)
app.include_router(mentions_router.router)
app.include_router(search_router.router)


# -----------------------------
# PRESENCE + TYPING
# -----------------------------
app.include_router(presence_router.router)
app.include_router(typing_router.router)


# -----------------------------
# Meetings
# -----------------------------
app.include_router(meetings_router)
app.include_router(meeting_ai_router)
# ------------------------------
# Advance Meeting
# ------------------------------
app.include_router(poll_router)
app.include_router(qa_router)
app.include_router(breakout_router)

app.include_router(meet_analytics_router)

# -----------------------------
# WEBSOCKET ROUTES
# -----------------------------
app.include_router(websocket.router)


# -----------------------------
# HEALTH CHECK
# -----------------------------
@app.get("/")
async def root():
    return {
        "status": "Levitica Enterprise Collaboration Service Running"
    }