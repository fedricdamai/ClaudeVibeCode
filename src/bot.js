import pkg from "whatsapp-web.js";
const { Client, LocalAuth } = pkg;
import qrcode from "qrcode-terminal";
import { config } from "./config.js";
import { saveMessage, getMessages, formatMessagesForContext } from "./storage.js";
import { queryGroupChat } from "./claude-service.js";
import { exportToSheets } from "./sheets-export.js";

const PREFIX = config.botPrefix;

const client = new Client({
  authStrategy: new LocalAuth(),
  puppeteer: { headless: true, args: ["--no-sandbox", "--disable-setuid-sandbox"] },
});

client.on("qr", (qr) => {
  console.log("\nScan this QR code with WhatsApp:\n");
  qrcode.generate(qr, { small: true });
  console.log("\nOpen WhatsApp > Settings > Linked Devices > Link a Device\n");
});

client.on("ready", async () => {
  console.log("Bot is live and connected to WhatsApp.");
  const chats = await client.getChats();
  const groups = chats.filter((c) => c.isGroup);
  console.log(`Found ${groups.length} group(s):`);
  for (const g of groups) {
    const tag = config.groupName && g.name === config.groupName ? " ← MONITORING" : "";
    console.log(`  - ${g.name}${tag}`);
  }
  if (config.groupName) {
    console.log(`\nFiltering to: "${config.groupName}"`);
  } else {
    console.log("\nCapturing ALL groups. Set WHATSAPP_GROUP_NAME to filter.");
  }
  console.log(`\nBot commands in any group (prefix: "${PREFIX}"):`);
  console.log(`  ${PREFIX} ask <question>   — Ask Claude about the chat`);
  console.log(`  ${PREFIX} summary          — Get a summary of recent messages`);
  console.log(`  ${PREFIX} export           — Export chat to Google Sheets`);
  console.log(`  ${PREFIX} status           — Show bot status`);
});

client.on("message", async (msg) => {
  const chat = await msg.getChat();
  if (!chat.isGroup) return;
  if (config.groupName && chat.name !== config.groupName) return;

  const contact = await msg.getContact();
  const sender = contact.pushname || contact.number || "Unknown";

  const record = {
    group: chat.name,
    sender,
    text: msg.body,
    timestamp: new Date(msg.timestamp * 1000).toISOString(),
    type: msg.type,
  };
  saveMessage(record);

  if (!msg.body.startsWith(PREFIX)) return;

  const args = msg.body.slice(PREFIX.length).trim();
  const [command, ...rest] = args.split(" ");
  const input = rest.join(" ");

  try {
    switch (command) {
      case "ask": {
        if (!input) {
          await chat.sendMessage(`Usage: ${PREFIX} ask <your question>\n\nExample: ${PREFIX} ask What did we decide about the deadline?`);
          return;
        }
        await chat.sendMessage("Thinking...");
        const answer = await queryGroupChat(chat.name, input);
        await chat.sendMessage(answer);
        break;
      }

      case "summary": {
        await chat.sendMessage("Generating summary...");
        const answer = await queryGroupChat(
          chat.name,
          "Give a concise summary of the recent conversation. Highlight key topics, decisions, and any action items.",
          200
        );
        await chat.sendMessage(answer);
        break;
      }

      case "export": {
        await chat.sendMessage("Exporting to Google Sheets...");
        const result = await exportToSheets(chat.name);
        if (result.success) {
          await chat.sendMessage(
            `Exported ${result.messagesExported} messages to Google Sheets.\n\n` +
            `Sheet: "${result.sheetTitle}"\n${result.url}`
          );
        } else {
          await chat.sendMessage(`Export failed: ${result.error}`);
        }
        break;
      }

      case "status": {
        const msgs = getMessages(chat.name);
        const uniqueSenders = new Set(msgs.map((m) => m.sender)).size;
        await chat.sendMessage(
          `*Bot Status*\n\n` +
          `Group: ${chat.name}\n` +
          `Messages captured: ${msgs.length}\n` +
          `Unique participants: ${uniqueSenders}\n` +
          `Since: ${msgs[0]?.timestamp || "N/A"}\n` +
          `Last: ${msgs[msgs.length - 1]?.timestamp || "N/A"}`
        );
        break;
      }

      default:
        await chat.sendMessage(
          `*Commands:*\n\n` +
          `${PREFIX} ask <question> — Ask about the chat\n` +
          `${PREFIX} summary — Recent summary\n` +
          `${PREFIX} export — Export to Google Sheets\n` +
          `${PREFIX} status — Bot stats`
        );
    }
  } catch (err) {
    console.error(`Command error (${command}):`, err.message);
    await chat.sendMessage(`Error: ${err.message}`);
  }
});

client.on("auth_failure", (msg) => console.error("Auth failed:", msg));
client.on("disconnected", (reason) => console.log("Disconnected:", reason));

console.log("Starting WhatsApp bot...");
client.initialize();
