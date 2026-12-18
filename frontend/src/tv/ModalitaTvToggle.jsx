import { useEffect, useState } from "react";
import { PrefToggle } from "../pages/SettingsPage/settingsShared";
import { EVENTO_MODALITA_TV, modalitaTvAttiva, salvaSceltaTv, tvDaUserAgent } from "./rileva";

/**
 * Interruttore della modalità TV in Impostazioni. Vale solo per questo
 * dispositivo (vedi rileva.js); scegliere lo stesso valore che darebbe lo
 * user agent torna al rilevamento automatico.
 */
export default function ModalitaTvToggle() {
  const [attiva, setAttiva] = useState(modalitaTvAttiva);
  useEffect(() => {
    const aggiorna = () => setAttiva(modalitaTvAttiva());
    window.addEventListener(EVENTO_MODALITA_TV, aggiorna);
    return () => window.removeEventListener(EVENTO_MODALITA_TV, aggiorna);
  }, []);
  return (
    <PrefToggle
      label="Modalità TV"
      sublabel={`Navigazione col telecomando (frecce, OK, Indietro), schede e testi più grandi. Solo su questo dispositivo${tvDaUserAgent() ? "; rilevata da sola su questa TV" : ""}`}
      value={attiva} onChange={(v) => salvaSceltaTv(v === tvDaUserAgent() ? null : v)}
    />
  );
}
