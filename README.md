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

### B. Silence Handling – Remind User After 20 Seconds

The agent monitors user activity and sends a friendly reminder after prolonged silence:

#### Implementation
- **Timeout**: 20 seconds (\`user_away_timeout=20.0\`)
- **Mechanism**: \`AgentSession\` tracks user state and emits \`user_state_changed\` events
- **Behavior**:
  1. When no speech is detected for 20 seconds, user state changes to \`"away"\`
  2. The \`user_state_changed\` event handler detects this state change
  3. Agent generates a brief, friendly reminder (e.g., "Are you still there?")
  4. Reminder is only sent **once per silence period** to avoid spam
  5. When user resumes speaking, the flag resets for the next silence period

**Technical Implementation:**
```python
session = AgentSession(
    user_away_timeout=20.0,  # 20 seconds before "away" state
    # ...
)

@session.on("user_state_changed")
def on_user_state_changed(state: str):
    if state == "away" and not reminder_sent["value"]:
        reminder_sent["value"] = True
        session.generate_reply(
            instructions="Ask if the user is still there in a brief, friendly way."
        )
    elif state != "away":
        reminder_sent["value"] = False
```

### State Management

The agent transitions between three primary states:
- **listening**: Waiting for user input (VAD is monitoring)
- **thinking**: Processing user input (STT → LLM)
- **speaking**: Delivering response (TTS → audio output)

These states are managed automatically by \`AgentSession\` and ensure proper turn-taking behavior.

## Getting Started

### Prerequisites

- Python 3.10+
- LiveKit Cloud Account and API Keys
- OpenAI, Deepgram, and Cartesia API Keys

### Installation

1. Create a `.env` file with your credentials. Note: if you use **LiveKit Inference** (recommended) you only need the LiveKit credentials — provider API keys are optional. Provider keys are required only when you configure provider plugins to call Deepgram, Cartesia, OpenAI, etc. directly.
    ```env
    # Required for LiveKit Inference
    LIVEKIT_URL=<your-url>
    LIVEKIT_API_KEY=<your-key>
    LIVEKIT_API_SECRET=<your-secret>
    ```

2. Install dependencies:
    ```bash
    # Using uv
    uv sync
    ```

## Provider API Keys

- LiveKit Inference: LiveKit Cloud can proxy model requests to supported providers (Deepgram, Cartesia, OpenAI, etc.). When you use model string descriptors like `deepgram/nova-3:multi` or `cartesia/sonic-3:...` in `AgentSession`, LiveKit handles provider access and you do not need separate provider API keys.
- Provider plugins: If you instead instantiate provider plugin classes (for example `deepgram.STT(...)` or `cartesia.TTS(...)`) your agent will call provider APIs directly and you must supply the corresponding provider API keys in your environment.

Example (LiveKit Inference — no provider keys required):
```python
session = AgentSession(
     stt="deepgram/nova-3:multi",
     llm="openai/gpt-4.1-mini",
     tts="cartesia/sonic-3:9626c31c-...",
)
```

Example (provider plugin — provider key required):
```python
from livekit.plugins import deepgram
session = AgentSession(
     stt=deepgram.STT(api_key=os.getenv("DEEPGRAM_API_KEY")),
)
```

### Running the Agent

1. Download model files:
   ```bash
        uv run agent.py download-files
   ```

2. Start the agent in development mode:
    ```bash
        uv run agent.py console
    ```

3. For connecting to the [LiveKit Agents Playground](https://agents-playground.livekit.io/) use command:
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
This agent uses **LiveKit Inference** which provides unified access to:
- **Deepgram Nova-3**: Speech-to-Text (STT)
- **OpenAI GPT-4o mini**: Large Language Model (LLM)
- **Cartesia Sonic-3**: Text-to-Speech (TTS)

All model inference is handled through LiveKit Cloud. No direct API keys to individual providers are required.

## Known Limitations

1. **Network Latency**: Response time depends on internet connection quality and LiveKit Cloud proximity
2. **Silence Detection Accuracy**: The 20-second timeout is approximate and may vary by ±1-2 seconds depending on VAD sensitivity
3. **Reminder Frequency**: Only one reminder is sent per silence period; if user doesn't respond after the reminder, no additional prompts are sent until they speak again
4. **Language Support**: While the STT and turn detection support multiple languages, the LLM responses are optimized for English
5. **Simultaneous Users**: The agent links to one participant at a time (first to join). Multi-user scenarios require additional configuration
6. **Model Availability**: This implementation depends on LiveKit Inference availability and the specific models configured

## Assignment Requirements Coverage

### ✅ Basic Implementation
- **STT → Response → TTS**: Fully implemented with Deepgram Nova-3, OpenAI GPT-4o mini, and Cartesia Sonic-3

### ✅ Advanced Behavior - A. No Overlap
- **VAD**: Silero VAD continuously monitors user speech
- **Turn Detection**: MultilingualModel manages turn-taking
- **Interrupts**: Agent immediately stops speaking when user interrupts

### ✅ Advanced Behavior - B. Silence Handling  
- **20-second timeout**: Implemented via `user_away_timeout=20.0`
- **Reminder**: Brief, friendly message sent once per silence period
- **No continuous audio**: Reminder sent only once, no loops
