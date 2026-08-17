import { appendFileSync, readFileSync, existsSync, mkdirSync, readdirSync } from "fs";
import { join } from "path";
import { config } from "./config.js";

if (!existsSync(config.dataDir)) mkdirSync(config.dataDir, { recursive: true });

function groupFile(groupName) {
  const safe = groupName.replace(/[^a-zA-Z0-9_-]/g, "_");
  return join(config.dataDir, `${safe}.jsonl`);
}

export function saveMessage(msg) {
  const line = JSON.stringify(msg);
  appendFileSync(groupFile(msg.group), line + "\n");
}

export function getMessages(groupName, { limit, since } = {}) {
  const file = groupFile(groupName);
  if (!existsSync(file)) return [];

  let messages = readFileSync(file, "utf-8")
    .split("\n")
    .filter(Boolean)
    .map((l) => JSON.parse(l));

  if (since) {
    const cutoff = new Date(since).getTime();
    messages = messages.filter((m) => new Date(m.timestamp).getTime() >= cutoff);
  }

  if (limit) {
    messages = messages.slice(-limit);
  }

  return messages;
}

export function getAllGroups() {
  if (!existsSync(config.dataDir)) return [];
  return readdirSync(config.dataDir)
    .filter((f) => f.endsWith(".jsonl"))
    .map((f) => f.replace(".jsonl", "").replace(/_/g, " "));
}

export function formatMessagesForContext(messages) {
  return messages
    .map((m) => `[${m.timestamp}] ${m.sender}: ${m.text}`)
    .join("\n");
}

export function messagesToCsv(messages) {
  const header = "Timestamp,Sender,Message,Type";
  const rows = messages.map((m) => {
    const text = m.text.replace(/"/g, '""').replace(/\n/g, " ");
    return `"${m.timestamp}","${m.sender}","${text}","${m.type || "chat"}"`;
  });
  return [header, ...rows].join("\n");
}
