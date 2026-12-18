import { Section, PrefRow, PrefToggle } from "./settingsShared";
import ModalitaTvToggle from "../../tv/ModalitaTvToggle";

const QUALITY_OPTIONS = [
  { value: "best", label: "Migliore disponibile" },
  { value: "2160", label: "2160p (4K)" },
  { value: "1440", label: "1440p" },
  { value: "1080", label: "1080p" },
  { value: "720", label: "720p" },
  { value: "480", label: "480p" },
  { value: "360", label: "360p" },
];
const THEME_OPTIONS = [
  { value: "dark", label: "Scuro" },
  { value: "light", label: "Chiaro" },
  { value: "auto", label: "Come il sistema" },
];

/**
 * Le preferenze vivono nel context (usePrefs), non nello stato locale della
 * pagina: da lì le leggono anche il player (qualità, autoplay) e il tema.
 */
export default function PreferencesSection({ prefs, salvaPrefs }) {
  return (
    <Section title="Preferenze" icon="tune">
      <PrefRow label="Qualità video predefinita" value={prefs.quality || "best"} options={QUALITY_OPTIONS} onChange={v => salvaPrefs({ quality: v })} />
      <PrefToggle
        label="Adatta la qualità allo schermo"
        sublabel="Con «Migliore disponibile» non scarica più della risoluzione che lo schermo può mostrare"
        value={prefs.fitScreen !== false} onChange={v => salvaPrefs({ fitScreen: v })}
      />
      <PrefRow label="Tema" value={prefs.theme || "dark"} options={THEME_OPTIONS} onChange={v => salvaPrefs({ theme: v })} />
      <PrefToggle
        label="Autoplay video" sublabel="Fa partire da solo un video appena aperto"
        value={prefs.autoplay !== false} onChange={v => salvaPrefs({ autoplay: v })}
      />
      <PrefToggle
        label="Riprendi da dove eri rimasto"
        sublabel="Riapre i video dal punto in cui li avevi lasciati e mostra la barra rossa sulle miniature"
        value={prefs.resume !== false} onChange={v => salvaPrefs({ resume: v })}
      />
      <ModalitaTvToggle />
    </Section>
  );
}
