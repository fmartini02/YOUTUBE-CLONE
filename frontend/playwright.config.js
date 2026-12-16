import { defineConfig } from "@playwright/test";
import { fileURLToPath } from "node:url";

// Test della riproduzione nel browser vero (Chromium), contro il server
// vero avviato senza YouTube (server/tests/server_finto.py): video finti di
// lampi e bip, SponsorBlock finto. Usano frontend/dist: prima `npm run build`.
// Lancio: `npm run test:e2e` (serve il .venv del server, vedi CLAUDE.md).
const PORTA = 8098;
// Percorso assoluto: con "../.venv" Python avvisa che sys.prefix non torna.
const RADICE = fileURLToPath(new URL("..", import.meta.url));

export default defineConfig({
  testDir: "./e2e",
  // Ogni scenario guarda decine di secondi di video in tempo reale.
  timeout: 180_000,
  // In parallelo i video si contenderebbero CPU e decoder: i tempi misurati
  // (blocchi, sincronia) non sarebbero più quelli del player da solo.
  workers: 1,
  reporter: [["list"]],
  use: {
    baseURL: `http://127.0.0.1:${PORTA}`,
    // Telefono: i tocchi sullo schermo (doppio tocco, tieni premuto) esistono
    // solo col puntatore "coarse", e l'APK è il caso d'uso principale.
    viewport: { width: 412, height: 915 },
    hasTouch: true,
    isMobile: true,
    launchOptions: { args: ["--autoplay-policy=no-user-gesture-required"] },
    trace: "retain-on-failure",
  },
  webServer: {
    command: `${RADICE}.venv/bin/python ${RADICE}server/tests/server_finto.py`,
    env: { YTPROXY_PORT: String(PORTA) },
    url: `http://127.0.0.1:${PORTA}/api/prefs`,
    reuseExistingServer: true,
    timeout: 60_000,
  },
});
