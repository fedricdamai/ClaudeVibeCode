import { readFileSync } from "fs";

const WHATSAPP_LINE_REGEX =
  /^\[?(\d{1,2}\/\d{1,2}\/\d{2,4}),?\s+(\d{1,2}:\d{2}(?::\d{2})?(?:\s*[APap][Mm])?)\]?\s*-?\s*(.+?):\s(.+)$/;

export function parseWhatsAppExport(filePath) {
  const raw = readFileSync(filePath, "utf-8");
  const lines = raw.split("\n");
  const messages = [];
  let current = null;

  for (const line of lines) {
    const match = line.match(WHATSAPP_LINE_REGEX);
    if (match) {
      if (current) messages.push(current);
      current = {
        date: match[1],
        time: match[2],
        sender: match[3].trim(),
        text: match[4].trim(),
      };
    } else if (current && line.trim()) {
      current.text += "\n" + line.trim();
    }
  }
  if (current) messages.push(current);

  return messages;
}

export function getGroupStats(messages) {
  const senders = {};
  for (const msg of messages) {
    senders[msg.sender] = (senders[msg.sender] || 0) + 1;
  }

  return {
    totalMessages: messages.length,
    participants: Object.keys(senders).length,
    messagesByParticipant: Object.entries(senders)
      .sort((a, b) => b[1] - a[1])
      .map(([name, count]) => ({ name, count })),
    dateRange: messages.length
      ? { from: messages[0].date, to: messages[messages.length - 1].date }
      : null,
  };
}

const filePath = process.argv[2];
if (filePath) {
  const messages = parseWhatsAppExport(filePath);
  const stats = getGroupStats(messages);
  console.log(`Parsed ${stats.totalMessages} messages from ${stats.participants} participants`);
  console.log(`Date range: ${stats.dateRange?.from} - ${stats.dateRange?.to}`);
  console.log("\nMessages by participant:");
  for (const p of stats.messagesByParticipant) {
    console.log(`  ${p.name}: ${p.count}`);
  }
}
