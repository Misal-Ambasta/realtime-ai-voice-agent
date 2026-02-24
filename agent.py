import asyncio
import time
from dotenv import load_dotenv

from livekit import agents, rtc
from livekit.agents import AgentServer, AgentSession, Agent, room_io, UserStateChangedEvent, AgentStateChangedEvent
from livekit.plugins import noise_cancellation, silero
from livekit.plugins.turn_detector.multilingual import MultilingualModel
from silence import silence_countdown

load_dotenv(".env")

class Assistant(Agent):
    def __init__(self) -> None:
        super().__init__(
            instructions="""You are a helpful voice AI assistant.
            You eagerly assist users with their questions by providing information from your extensive knowledge.
            Your responses are concise, to the point, and without any complex formatting or punctuation including emojis, asterisks, or other symbols.
            You are curious, friendly, and have a sense of humor.""",
        )

server = AgentServer()

def prewarm(proc: agents.JobProcess):
    proc.userdata["vad"] = silero.VAD.load()

server.setup_fnc = prewarm

@server.rtc_session(agent_name="my-agent")
async def my_agent(ctx: agents.JobContext):
    # Track silence duration for countdown
    silence_tracker = {"last_speech_time": time.time(), "is_silent": False, "agent_listening": False}
    
    session = AgentSession(
        preemptive_generation=True,
        stt="deepgram/nova-3:multi",
        llm="openai/gpt-4.1-mini",
        tts="cartesia/sonic-3:9626c31c-bec5-4cca-baa8-f8ba9e84c8bc",
        vad=ctx.proc.userdata["vad"],
        turn_detection=MultilingualModel(),
        user_away_timeout=20.0,  # 20 seconds before user is marked as "away"
    )
    
    @session.on("user_state_changed")
    def on_user_state_changed(ev: UserStateChangedEvent):
        """Detect user state changes and log them"""
        if ev.new_state == "speaking":
            print("🎤 User started speaking")
            silence_tracker["last_speech_time"] = time.time()
            silence_tracker["is_silent"] = False
        elif ev.new_state == "listening":
            print("👂 User stopped speaking")
            silence_tracker["last_speech_time"] = time.time()
            silence_tracker["is_silent"] = True
        elif ev.new_state == "away":
            print("💤 User is not present (e.g. disconnected or silent for 20+ seconds)")
        else:
            print(f"👤 User state changed to: {ev.new_state}")
    
    @session.on("agent_state_changed")
    def on_agent_state_changed(ev: AgentStateChangedEvent):
        """Log all agent state changes"""
        if ev.new_state == "initializing":
            print("🔧 Agent is starting up")
            silence_tracker["agent_listening"] = False
        elif ev.new_state == "idle":
            print("⏸️  Agent is ready but not processing")
            silence_tracker["agent_listening"] = False
        elif ev.new_state == "listening":
            print("👂 Agent is listening for user input")
            silence_tracker["agent_listening"] = True
            # Reset silence timer to now when we START listening
            silence_tracker["last_speech_time"] = time.time()
        elif ev.new_state == "thinking":
            print("🤔 Agent is processing user input and generating a response")
            silence_tracker["agent_listening"] = False
            # Reset to current time while agent is busy
            silence_tracker["last_speech_time"] = time.time()
        elif ev.new_state == "speaking":
            print("🗣️  Agent started speaking")
            silence_tracker["agent_listening"] = False
            # Reset to current time while agent is busy
            silence_tracker["last_speech_time"] = time.time()
        else:
            print(f"🤖 Agent state changed to: {ev.new_state}")
            silence_tracker["agent_listening"] = False
    
    await session.start(
        room=ctx.room,
        agent=Assistant(),
        room_options=room_io.RoomOptions(
            text_output=room_io.TextOutputOptions(
            sync_transcription=False # Disable synchronization: To send transcriptions to the client as soon as they become available.
        ),
            audio_input=room_io.AudioInputOptions(
                noise_cancellation=noise_cancellation.BVC(),
            ),
        ),
    )
    
    # Start the countdown task in the background (pass the tracker and session)
    countdown_task = asyncio.create_task(silence_countdown(silence_tracker, session))

    await session.generate_reply(
        instructions="Greet the user and offer your assistance.", allow_interruptions=True
    )

if __name__ == "__main__":
    agents.cli.run_app(server)
