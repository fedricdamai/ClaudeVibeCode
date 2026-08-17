import pkg from "whatsapp-web.js";
const { Client, LocalAuth } = pkg;
import qrcode from "qrcode-terminal";
import { appendFileSync, existsSync, mkdirSync } from "fs";
import { join, dirname } from "path";
import { fileURLToPath } from "url";

const __dirname = dirname(fileURLToPath(import.meta.url));
const DATA_DIR = join(__dirname, "..", "data");

if (!existsSync(DATA_DIR)) mkdirSync(DATA_DIR, { recursive: true });

const TARGET_GROUP = process.env.WHATSAPP_GROUP_NAME || null;

const client = new Client({
  authStrategy: new LocalAuth(),
  puppeteer: { headless: true, args: ["--no-sandbox"] },
});

client.on("qr", (qr) => {
  console.log("Scan this QR code with WhatsApp on your phone:\n");
  qrcode.generate(qr, { small: true });
});

client.on("ready", () => {
  console.log("WhatsApp client connected.");
  if (TARGET_GROUP) {
    console.log(`Listening for messages in group: ${TARGET_GROUP}`);
  } else {
    console.log("Listening for messages in ALL groups. Set WHATSAPP_GROUP_NAME to filter.");
  }
});

client.on("message", async (msg) => {
  const chat = await msg.getChat();

  if (!chat.isGroup) return;
  if (TARGET_GROUP && chat.name !== TARGET_GROUP) return;

  const contact = await msg.getContact();
  const sender = contact.pushname || contact.number;
  const timestamp = new Date(msg.timestamp * 1000).toISOString();

  const entry = JSON.stringify({
    group: chat.name,
    sender,
    text: msg.body,
    timestamp,
    type: msg.type,
  });

  const safeGroupName = chat.name.replace(/[^a-zA-Z0-9_-]/g, "_");
  const logFile = join(DATA_DIR, `${safeGroupName}.jsonl`);
  appendFileSync(logFile, entry + "\n");

  console.log(`[${chat.name}] ${sender}: ${msg.body.substring(0, 100)}`);
});

client.on("auth_failure", (msg) => {
  console.error("Authentication failed:", msg);
});

client.on("disconnected", (reason) => {
  console.log("Client disconnected:", reason);
});

console.log("Initializing WhatsApp Web client...");
client.initialize();
