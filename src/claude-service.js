import Anthropic from "@anthropic-ai/sdk";
import { config } from "./config.js";
import { getMessages, formatMessagesForContext } from "./storage.js";

const client = new Anthropic({ apiKey: config.anthropicApiKey });

export async function queryGroupChat(groupName, question, messageLimit = 500) {
  const messages = getMessages(groupName, { limit: messageLimit });

  if (messages.length === 0) {
    return "No messages found for this group. Make sure the bot is running and capturing messages.";
  }

  const chatContext = formatMessagesForContext(messages);

  const response = await client.messages.create({
    model: "claude-sonnet-4-20250514",
    max_tokens: 1024,
    system: `You are a helpful assistant analyzing a WhatsApp group chat called "${groupName}".
Answer questions based on the chat messages provided. Be specific — cite senders and timestamps when relevant.
If asked for a summary, focus on key topics, decisions, and action items.`,
    messages: [
      {
        role: "user",
        content: `Chat messages:\n\n${chatContext}\n\nQuestion: ${question}`,
      },
    ],
  });

  return response.content[0].text;
}

if (process.argv[2]) {
  const group = process.argv[2];
  const question = process.argv[3] || "Summarize the recent conversation";
  console.log(`Querying "${group}"...`);
  const answer = await queryGroupChat(group, question);
  console.log("\n" + answer);
}
