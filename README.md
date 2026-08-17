# Claude + WhatsApp Group Chat Integration

Connect Claude with WhatsApp to read, parse, and query group chat messages.

## Three Ways to Use

### 1. Parse Exported Chat (No API needed)

Export a WhatsApp group chat as `.txt` and analyze it:

```bash
# In WhatsApp: Group > ⋮ Menu > More > Export Chat > Without Media
npm run parse -- path/to/exported-chat.txt
```

### 2. Live Message Listener

Capture group messages in real-time via WhatsApp Web:

```bash
# Listen to a specific group
WHATSAPP_GROUP_NAME="My Group" npm run listen

# Listen to all groups
npm run listen
```

A QR code appears in the terminal — scan it with your phone (WhatsApp > Settings > Linked Devices). Messages are saved as JSONL files in `data/`.

### 3. Query Chat with Claude

Ask questions about your captured/exported chat using Claude's API:

```bash
export ANTHROPIC_API_KEY=sk-ant-...

# Query captured live messages
npm run query -- "What topics were discussed today?"

# Query a specific group log
npm run query -- "Summarize the main decisions" data/MyGroup.jsonl

# Query an exported chat file
npm run query -- "Who is most active?" exported-chat.txt
```

## Setup

```bash
npm install
```

**Requirements:**
- Node.js 18+
- `ANTHROPIC_API_KEY` environment variable (for querying with Claude)
- A phone with WhatsApp (for the live listener)

## How It Works

```
WhatsApp Group Chat
        │
        ├── Export as .txt ──► chat-parser.js ──► Parsed Messages
        │                                              │
        └── whatsapp-web.js ──► whatsapp-listener.js   │
                  │                    │               │
                  │              data/*.jsonl           │
                  │                    │               │
                  │                    └───────┬───────┘
                  │                            │
                  │                     query-chat.js
                  │                       + Claude API
                  │                            │
                  │                      ▼ Answers ▼
```

## Project Structure

```
src/
  index.js              # Entry point with usage instructions
  chat-parser.js        # Parse WhatsApp .txt exports
  whatsapp-listener.js  # Real-time group message capture
  query-chat.js         # Query messages using Claude API
data/                   # Captured message logs (gitignored)
```
