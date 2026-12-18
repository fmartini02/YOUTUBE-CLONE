import { Section } from "./settingsShared";

/**
 * Receiver personalizzato del Chromecast. È un'operazione da fare una volta
 * sul server (App ID in frontend/.env e nuova build), non dal telefono: qui
 * resta solo cosa cambia e dove sono i passi, nel README (issue #38).
 */
export default function ChromecastGuideSection() {
  return (
    <Section title="Schermata sulla TV" icon="cast">
      <p style={{ fontSize: 14, color: "var(--text2)", lineHeight: 1.6 }}>
        Il Chromecast funziona già con il ricevitore generico di Google. Chi gestisce il server può
        registrare un ricevitore YTProxy, così la TV mostra la schermata dell'app: i passi sono nel
        README del progetto, alla sezione <strong>Chromecast</strong>.
      </p>
    </Section>
  );
}
