from livekit import AccessToken
from app.core.config import settings
 
 
def generate_meeting_token(user_id: str, meeting_id: str):
 
    token = AccessToken(
        settings.LIVEKIT_API_KEY,
        settings.LIVEKIT_API_SECRET
    )
 
    token.with_identity(user_id)
 
    token.add_grant({
        "roomJoin": True,
        "room": meeting_id,
        "canPublish": True,
        "canSubscribe": True
    })
 
    return token.to_jwt()