# Claude WhatsApp Bot

A live WhatsApp bot that sits in your group chat, captures every message, answers questions via Claude, and exports to Google Sheets on command.

## What It Does

The bot joins your WhatsApp group and:
- **Captures** every message to local storage in real time
- **Answers questions** about the chat when you type `!claude ask <question>`
- **Summarizes** the conversation with `!claude summary`
- **Exports** chat history to Google Sheets with `!claude export`

## Setup

### 1. Install

```bash
npm install
```

### 2. Environment Variables

Copy `.env.example` to `.env` and fill in:

```bash
cp .env.example .env
```

| Variable | Description |
|----------|-------------|
| `ANTHROPIC_API_KEY` | Your Claude API key from console.anthropic.com |
| `WHATSAPP_GROUP_NAME` | Exact name of the group to monitor (leave empty for all groups) |
| `GOOGLE_SHEETS_ID` | The spreadsheet ID from your Google Sheets URL |
| `GOOGLE_SERVICE_ACCOUNT_KEY` | Path to your service account JSON key file |

### 3. Google Sheets Setup

1. Go to [Google Cloud Console](https://console.cloud.google.com)
2. Create a project and enable the **Google Sheets API**
3. Create a **Service Account** and download the JSON key
4. Save the key to `credentials/service-account.json`
5. Create a Google Sheet and copy the ID from the URL:
   `https://docs.google.com/spreadsheets/d/THIS_IS_THE_ID/edit`
6. Share the spreadsheet with the service account email (found in the JSON key as `client_email`)

### 4. Start the Bot

```bash
npm run bot
```

A QR code appears in the terminal. Scan it with your phone:
**WhatsApp > Settings > Linked Devices > Link a Device**

## Bot Commands

Type these in the WhatsApp group:

| Command | Description |
|---------|-------------|
| `!claude ask <question>` | Ask Claude anything about the chat history |
| `!claude summary` | Get a summary of recent messages |
| `!claude export` | Export chat to a new tab in Google Sheets |
| `!claude status` | Show how many messages have been captured |

## Standalone Scripts

```bash
# Query from terminal
npm run query -- "Group Name" "What was discussed?"

# Export from terminal
npm run export -- "Group Name"
```

## Architecture

```
WhatsApp Group
      │
      ▼
  bot.js (whatsapp-web.js)
      │
      ├── Captures all messages ──► storage.js ──► data/*.jsonl
      │
      ├── !claude ask ──► claude-service.js ──► Claude API ──► Reply
      │
      └── !claude export ──► sheets-export.js ──► Google Sheets API
```

## Project Structure

```
src/
  bot.js              Main bot — message capture + command handling
  storage.js          JSONL-based message storage
  claude-service.js   Claude API integration for querying chat
  sheets-export.js    Google Sheets export via googleapis
  config.js           Environment configuration
credentials/          Google service account key (gitignored)
data/                 Captured messages (gitignored)
```
