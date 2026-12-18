import { usePrefs } from "../../hooks/usePrefs";
import { useToast } from "../../hooks/useToast";
import { useOAuthFlow } from "./useOAuthFlow";
import { useCookieManagement } from "./useCookieManagement";
import { Section } from "./settingsShared";
import CastDiagnostics from "./CastDiagnostics";
import ServerSection from "./ServerSection";
import ChromecastGuideSection from "./ChromecastGuideSection";
import AccountSection from "./AccountSection";
import CookiesSection from "./CookiesSection";
import PreferencesSection from "./PreferencesSection";
import CodecSection from "./CodecSection";
import SponsorBlockSection from "./SponsorBlockSection";
import HistorySection from "./HistorySection";

export default function SettingsPage({ navigate }) {
  const { prefs, salvaPrefs } = usePrefs();
  const { addToast, ToastContainer } = useToast();
  const oauth = useOAuthFlow(addToast);
  const cookies = useCookieManagement(oauth.loadStatus, addToast);

  // Prima le preferenze che si usano davvero, poi la configurazione della
  // sessione (cookie, account, server); i pannelli tecnici in fondo, in un
  // gruppo chiuso (issue #38).
  return (
    <div style={{ maxWidth: 700, margin: "0 auto" }}>
      <h1 style={{ fontSize: 22, fontWeight: 700, marginBottom: 24 }}>Impostazioni</h1>

      <PreferencesSection prefs={prefs} salvaPrefs={salvaPrefs} />
      <SponsorBlockSection prefs={prefs} salvaPrefs={salvaPrefs} />
      <HistorySection navigate={navigate} addToast={addToast} />
      <CookiesSection status={oauth.status} cookies={cookies} />
      <AccountSection oauth={oauth} addToast={addToast} />
      <ServerSection />

      <details className="impostazioni-avanzate">
        <summary>Avanzate</summary>
        <CodecSection />
        <ChromecastGuideSection />
        <Section title="Diagnostica Chromecast" icon="monitor_heart">
          <CastDiagnostics />
        </Section>
      </details>

      <ToastContainer />
    </div>
  );
}
