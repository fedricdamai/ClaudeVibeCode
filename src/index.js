console.log(`
╔══════════════════════════════════════════════════════╗
║     Claude + WhatsApp Group Chat Integration         ║
╚══════════════════════════════════════════════════════╝

Available commands:

  1. PARSE an exported WhatsApp chat:
     npm run parse -- path/to/chat.txt

  2. LISTEN to live group messages (requires QR auth):
     WHATSAPP_GROUP_NAME="My Group" npm run listen

  3. QUERY your chat history with Claude:
     ANTHROPIC_API_KEY=sk-... npm run query -- "What was discussed?"

Setup:
  1. npm install
  2. Set your ANTHROPIC_API_KEY environment variable
  3. Choose one of the methods above

For the WhatsApp listener:
  - A QR code will appear in the terminal
  - Scan it with your phone's WhatsApp (Settings > Linked Devices)
  - Messages are saved to data/<group-name>.jsonl

For chat export parsing:
  - Open a WhatsApp group > ⋮ Menu > More > Export Chat > Without Media
  - Save the .txt file and pass it to the parser
`);
