import Anthropic from "@anthropic-ai/sdk";
import { readFileSync, existsSync, readdirSync } from "fs";
import { join, dirname } from "path";
import { fileURLToPath } from "url";
import { parseWhatsAppExport, getGroupStats } from "./chat-parser.js";

const __dirname = dirname(fileURLToPath(import.meta.url));
const DATA_DIR = join(__dirname, "..", "data");

function loadJsonlMessages(filePath) {
  return readFileSync(filePath, "utf-8")
    .split("\n")
    .filter(Boolean)
    .map((line) => JSON.parse(line));
}

function loadMessages(source) {
  if (source.endsWith(".jsonl")) {
    return loadJsonlMessages(source);
  }
  if (source.endsWith(".txt")) {
    return parseWhatsAppExport(source);
  }

  const jsonlFiles = readdirSync(DATA_DIR).filter((f) => f.endsWith(".jsonl"));
  if (jsonlFiles.length === 0) {
    console.error("No message files found in data/. Export a chat or run the listener first.");
    process.exit(1);
  }

  console.log(`Found ${jsonlFiles.length} group log(s): ${jsonlFiles.join(", ")}`);
  const all = [];
  for (const f of jsonlFiles) {
    all.push(...loadJsonlMessages(join(DATA_DIR, f)));
  }
  return all;
}

async function queryChat(question, source) {
  const messages = loadMessages(source);
  const recent = messages.slice(-500);

  const chatContext = recent
    .map((m) => {
      const time = m.timestamp || `${m.date} ${m.time}`;
      return `[${time}] ${m.sender}: ${m.text}`;
    })
    .join("\n");

  const client = new Anthropic();

  const response = await client.messages.create({
    model: "claude-sonnet-4-20250514",
    max_tokens: 1024,
    system:
      "You are analyzing a WhatsApp group chat. Answer questions based on the chat messages provided. Be specific, cite message senders and timestamps when relevant.",
    messages: [
      {
        role: "user",
        content: `Here are the recent messages from the WhatsApp group chat:\n\n${chatContext}\n\nQuestion: ${question}`,
      },
    ],
  });

  return response.content[0].text;
}

const question = process.argv[2];
const source = process.argv[3] || "";

if (!question) {
  console.log("Usage: node src/query-chat.js <question> [source-file]");
  console.log('  node src/query-chat.js "What topics were discussed today?"');
  console.log('  node src/query-chat.js "Summarize the chat" data/MyGroup.jsonl');
  console.log('  node src/query-chat.js "Who is most active?" exported-chat.txt');
  process.exit(0);
}

const answer = await queryChat(question, source);
console.log("\n" + answer);
