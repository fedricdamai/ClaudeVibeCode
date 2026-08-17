import { dirname, join, resolve } from "path";
import { fileURLToPath } from "url";

const __dirname = dirname(fileURLToPath(import.meta.url));
const ROOT = join(__dirname, "..");

export const config = {
  anthropicApiKey: process.env.ANTHROPIC_API_KEY || "",
  groupName: process.env.WHATSAPP_GROUP_NAME || null,
  sheetsId: process.env.GOOGLE_SHEETS_ID || "",
  serviceAccountKey: resolve(
    ROOT,
    process.env.GOOGLE_SERVICE_ACCOUNT_KEY || "./credentials/service-account.json"
  ),
  dataDir: join(ROOT, "data"),
  botPrefix: "!claude",
};
