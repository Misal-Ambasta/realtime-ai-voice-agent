import asyncio
import time


async def silence_countdown(silence_tracker: dict, session=None):
    """Background task to show silence countdown - only when agent is listening
    """
    last_printed_interval = 0
    last_triggered_interval = 0
    try:
        while True:
            await asyncio.sleep(1)  # Check every second

            # Only count silence when user is silent AND agent is listening
            if silence_tracker["is_silent"] and silence_tracker["agent_listening"]:
                elapsed = int(time.time() - silence_tracker["last_speech_time"])

                # Print every 5 seconds
                if elapsed > 0 and elapsed % 5 == 0 and elapsed != last_printed_interval:
                    last_printed_interval = elapsed
                    if elapsed < 20:
                        print(f"⏱️  Silence: {elapsed}s / 20s (Agent listening)")
                    elif elapsed == 20:
                        print(f"⏱️  Silence: {elapsed}s - User marked as away")
                    else:
                        print(f"⏱️  Silence: {elapsed}s - User still away")
                
                # Trigger "Are you there?" every 20 seconds of silence
                if elapsed > 0 and elapsed % 20 == 0 and elapsed != last_triggered_interval:
                    last_triggered_interval = elapsed
                    if session:
                        print(f"🤔 Agent is asking 'Are you there?' due to {elapsed}s silence")
                        session.generate_reply(
                            instructions="Ask if the user is still there in a brief, friendly way."
                        )
            else:
                last_printed_interval = 0
                # Reset when user is speaking or agent is not listening
                last_triggered_interval = 0
    except asyncio.CancelledError:
        pass
