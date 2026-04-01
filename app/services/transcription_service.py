import whisper
from app.models.meeting_recording import MeetingRecording

model = whisper.load_model("base")


def transcribe_audio(file_path):

    result = model.transcribe(file_path)

    return result["text"]