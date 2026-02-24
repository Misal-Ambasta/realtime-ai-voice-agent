# Realtime Voice AI Agent

A high-performance voice assistant built with LiveKit Agents, leveraging state-of-the-art AI models for Speech-to-Text (STT), Large Language Models (LLM), and Text-to-Speech (TTS).

## Architecture

```mermaid
graph TD
    User((User))
    
    subgraph LiveKit_Cloud [LiveKit Cloud]
        Room[LiveKit Room]
        SFU[Realtime Media Transport]
    end

    subgraph Agent_Process [Python Voice AI Agent]
        Server[AgentServer]
        Prewarm[Prewarm Function]
        Session[AgentSession]
        Assistant[Assistant Agent]
        
        subgraph Pipeline [STT-LLM-TTS Pipeline]
            STT[Deepgram Nova-3 Multi]
            LLM[OpenAI GPT-4o mini]
            TTS[Cartesia Sonic-3]
        end
        
        NC[Noise Cancellation]
        VAD[Silero VAD]
        TD[Multilingual Turn Detection]
        SilenceLogic[Silence Logic & Countdown]
    end
    
    subgraph Inference [LiveKit Inference]
        Models[Hosted Models]
    end

    User <-->|Audio/Video| Room
    Room <-->|Job Dispatch| Server
    Server -->|Setup| Prewarm
    Prewarm -->|Load| VAD
    Server --> Session
    Session --> Assistant
    
    Assistant --> Pipeline
    Assistant --> NC
    Assistant --> VAD
    Assistant --> TD
    Assistant --> SilenceLogic
    
    Pipeline <-->|API Calls| Inference

    style LiveKit_Cloud fill:#f9f,stroke:#333,stroke-width:2px
    style Agent_Process fill:#bbf,stroke:#333,stroke-width:2px
    style Pipeline fill:#dfd,stroke:#333,stroke-width:1px
    style Inference fill:#ddd,stroke:#333,stroke-width:1px
```

## Features

- **Low Latency**: Built on LiveKit's real-time media transport.
- **Noise Cancellation**: Uses the \`livekit-plugins-noise-cancellation\` for clear audio quality.
- **Multilingual Turn Detection**: Advanced turn-taking capabilities for natural conversation.
- **Modern Pipeline**:
    - **STT**: Deepgram Nova-3 (Multilingual)
    - **LLM**: OpenAI GPT-4o mini
    - **TTS**: Cartesia Sonic-3
    - **VAD**: Silero Voice Activity Detection

## Advanced Behaviors

This agent implements sophisticated real-time conversation management to ensure natural interactions:

### A. No Overlap – Never Speak While User is Speaking

The agent uses multiple layers to prevent speaking over the user:

#### 1. Voice Activity Detection (VAD)
- **Implementation**: Silero VAD (\`silero.VAD.load()\`)
- **Function**: Continuously monitors incoming audio to detect when the user is speaking
- **Behavior**: The VAD identifies speech segments in real-time, distinguishing speech from silence and background noise

#### 2. Multilingual Turn Detection
- **Implementation**: \`MultilingualModel()\` from \`livekit.plugins.turn_detector\`
- **Function**: Determines when it's appropriate to switch speakers (end-of-turn detection)
- **Behavior**: 
  - Analyzes speech patterns, pauses, and prosody
  - Detects natural conversational boundaries
  - Supports multiple languages for global use cases
  - Only allows agent to speak when a complete user turn is detected

#### 3. Interrupt Handling
- **Mechanism**: Built into \`AgentSession\` with turn detection
- **Behavior**:
  - If the user starts speaking while the agent is speaking, the agent **immediately stops**
  - The VAD detects the interruption
  - The turn detector switches control to the user
  - Agent speech is cancelled and the system listens to the user
  - No audio overlap occurs

**Technical Implementation:**
```

## Features

- **Low Latency**: Built on LiveKit's real-time media transport.
- **Noise Cancellation**: Uses the \`livekit-plugins-noise-cancellation\` for clear audio quality.
- **Multilingual Turn Detection**: Advanced turn-taking capabilities for natural conversation.
- **Modern Pipeline**:
    - **STT**: Deepgram Nova-3 (Multilingual)
    - **LLM**: OpenAI GPT-4o mini
    - **TTS**: Cartesia Sonic-3
    - **VAD**: Silero Voice Activity Detection

## Advanced Behaviors

This agent implements sophisticated real-time conversation management to ensure natural interactions:

### A. No Overlap – Never Speak While User is Speaking

The agent uses multiple layers to prevent speaking over the user:

#### 1. Voice Activity Detection (VAD)
- **Implementation**: Silero VAD (\`silero.VAD.load()\`)
- **Function**: Continuously monitors incoming audio to detect when the user is speaking
- **Behavior**: The VAD identifies speech segments in real-time, distinguishing speech from silence and background noise

#### 2. Multilingual Turn Detection
- **Implementation**: \`MultilingualModel()\` from \`livekit.plugins.turn_detector\`
- **Function**: Determines when it's appropriate to switch speakers (end-of-turn detection)
- **Behavior**: 
  - Analyzes speech patterns, pauses, and prosody
  - Detects natural conversational boundaries
  - Supports multiple languages for global use cases
  - Only allows agent to speak when a complete user turn is detected

#### 3. Interrupt Handling
- **Mechanism**: Built into \`AgentSession\` with turn detection
- **Behavior**:
  - If the user starts speaking while the agent is speaking, the agent **immediately stops**
  - The VAD detects the interruption
  - The turn detector switches control to the user
  - Agent speech is cancelled and the system listens to the user
  - No audio overlap occurs

**Technical Implementation:**
```python
session = AgentSession(
    vad=silero.VAD.load(),              # Detects when user is speaking
    turn_detection=MultilingualModel(), # Manages turn-taking
    # ...
)
```

### B. Silence Handling – Remind User Every 20 Seconds

The agent monitors user activity and sends friendly reminders during prolonged silence to maintain engagement:

#### Implementation
- **Interval**: 20 seconds
- **Mechanism**: A background `silence_countdown` task monitors the user's silence duration relative to the agent's last activity.
- **Behavior**:
  1. Once the agent is in a "listening" state (finished its own response), it starts monitoring silence.
  2. Every 20 seconds of continuous silence (20s, 40s, 60s, etc.), the agent triggers an "Are you there?" prompt.
  3. The silence timer **only** runs while the agent is idle and listening; it resets if the agent starts thinking or speaking.
  4. When the user resumes speaking, the loop resets completely and the timer starts fresh from the next silence period.

**Technical Implementation:**
```python
# silence.py
async def silence_countdown(silence_tracker: dict, session=None):
    while True:
        elapsed = int(time.time() - silence_tracker["last_speech_time"])
        # Trigger "Are you there?" every 20 seconds of silence
        if elapsed > 0 and elapsed % 20 == 0 and elapsed != last_triggered_interval:
            last_triggered_interval = elapsed
            session.generate_reply(instructions="Ask if the user is still there...")
```

### State Management

The agent transitions between three primary states:
- **listening**: Waiting for user input (VAD and silence timer are active)
- **thinking**: Processing user input (Silence timer is paused/reset)
- **speaking**: Delivering response (Silence timer is paused/reset)

These states are managed automatically by `AgentSession` with custom hooks to ensure the silence reminder doesn't interrupt the agent's own responses.

## Getting Started

### Prerequisites

- Python 3.10+
- LiveKit Cloud Account and API Keys
- OpenAI, Deepgram, and Cartesia API Keys (Optional if using LiveKit Inference)

### Installation

1. Create a `.env` file with your credentials:
    ```env
    LIVEKIT_URL=<your-url>
    LIVEKIT_API_KEY=<your-key>
    LIVEKIT_API_SECRET=<your-secret>
    ```

2. Install dependencies:
    ```bash
    uv sync
    ```

## Provider API Keys

- LiveKit Inference: LiveKit Cloud can proxy model requests to supported providers (Deepgram, Cartesia, OpenAI, etc.). No separate provider API keys are needed if using descriptors like `deepgram/nova-3:multi`.
- Provider plugins: If you instantiate provider plugin classes directly, you must supply the corresponding provider API keys in your environment.

### Running the Agent

1. Download model files:
   ```bash
   uv run agent.py download-files
   ```

2. Start the agent in development mode:
    ```bash
    uv run agent.py console
    ```

3. Connect to the [LiveKit Agents Playground](https://agents-playground.livekit.io/):
    ```bash
    uv run agent.py dev
    ```

## SDK and External Services

### SDK Used
- **LiveKit Agents Python SDK** (v1.4+)
- **livekit-plugins-noise-cancellation** (v0.2+)
- **livekit-plugins-silero** (VAD)
- **livekit-plugins-turn-detector** (Multilingual turn detection)

### External Services
This agent uses **LiveKit Inference**:
- **Deepgram Nova-3**: Speech-to-Text (STT)
- **OpenAI GPT-4o mini**: Large Language Model (LLM)
- **Cartesia Sonic-3**: Text-to-Speech (TTS)

## Known Limitations

1. **Network Latency**: Response time depends on internet quality.
2. **Silence Detection Accuracy**: The 20-second loop depends on the background task's precision (±1 second).
3. **Language Support**: STT and turn detection are multilingual, but LLM is optimized for English.
4. **Environment**: Best used with `uv` and Python 3.12.

## Assignment Requirements Coverage

### ✅ Basic Implementation
- **STT → Response → TTS**: Fully implemented with Deepgram, OpenAI, and Cartesia via LiveKit Inference.

### ✅ Advanced Behavior - A. No Overlap
- **VAD**: Silero VAD monitors user speech.
- **Turn Detection**: MultilingualModel manages natural transitions.
- **Interrupts**: Agent stops immediately when user speaks.

### ✅ Advanced Behavior - B. Silence Handling  
- **20-second repeated loop**: Agent asks "Are you there?" every 20 seconds during continuous silence.
- **Finished-Speaking Guard**: Reminders only trigger after the agent has completed its own response.
