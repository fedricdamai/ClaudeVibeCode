import { google } from "googleapis";
import { readFileSync } from "fs";
import { config } from "./config.js";
import { getMessages } from "./storage.js";

async function getAuthClient() {
  const keyData = JSON.parse(readFileSync(config.serviceAccountKey, "utf-8"));

  const auth = new google.auth.GoogleAuth({
    credentials: keyData,
    scopes: ["https://www.googleapis.com/auth/spreadsheets"],
  });

  return auth.getClient();
}

export async function exportToSheets(groupName, { since, limit } = {}) {
  const messages = getMessages(groupName, { since, limit });

  if (messages.length === 0) {
    return { success: false, error: "No messages to export" };
  }

  const authClient = await getAuthClient();
  const sheets = google.sheets({ version: "v4", auth: authClient });

  const sheetTitle = `${groupName} - ${new Date().toISOString().split("T")[0]}`;

  try {
    await sheets.spreadsheets.batchUpdate({
      spreadsheetId: config.sheetsId,
      requestBody: {
        requests: [
          {
            addSheet: {
              properties: { title: sheetTitle },
            },
          },
        ],
      },
    });
  } catch (err) {
    if (!err.message?.includes("already exists")) throw err;
  }

  const header = ["Timestamp", "Sender", "Message", "Type"];
  const rows = messages.map((m) => [
    m.timestamp,
    m.sender,
    m.text,
    m.type || "chat",
  ]);

  await sheets.spreadsheets.values.update({
    spreadsheetId: config.sheetsId,
    range: `'${sheetTitle}'!A1`,
    valueInputOption: "USER_ENTERED",
    requestBody: {
      values: [header, ...rows],
    },
  });

  await sheets.spreadsheets.batchUpdate({
    spreadsheetId: config.sheetsId,
    requestBody: {
      requests: [
        {
          repeatCell: {
            range: {
              sheetId: (
                await sheets.spreadsheets.get({
                  spreadsheetId: config.sheetsId,
                })
              ).data.sheets.find((s) => s.properties.title === sheetTitle)
                ?.properties.sheetId,
              startRowIndex: 0,
              endRowIndex: 1,
            },
            cell: {
              userEnteredFormat: { textFormat: { bold: true } },
            },
            fields: "userEnteredFormat.textFormat.bold",
          },
        },
        {
          autoResizeDimensions: {
            dimensions: {
              sheetId: (
                await sheets.spreadsheets.get({
                  spreadsheetId: config.sheetsId,
                })
              ).data.sheets.find((s) => s.properties.title === sheetTitle)
                ?.properties.sheetId,
              dimension: "COLUMNS",
              startIndex: 0,
              endIndex: 4,
            },
          },
        },
      ],
    },
  });

  const url = `https://docs.google.com/spreadsheets/d/${config.sheetsId}`;
  return {
    success: true,
    messagesExported: messages.length,
    sheetTitle,
    url,
  };
}

if (process.argv[2]) {
  const group = process.argv[2];
  console.log(`Exporting "${group}" to Google Sheets...`);
  const result = await exportToSheets(group);
  if (result.success) {
    console.log(`Exported ${result.messagesExported} messages to: ${result.url}`);
    console.log(`Sheet tab: "${result.sheetTitle}"`);
  } else {
    console.error("Export failed:", result.error);
  }
}
