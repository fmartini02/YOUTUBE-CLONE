// tv/ — modalità TV: navigazione col telecomando (frecce, OK, Indietro),
// schede e testi più grandi, fuoco ben visibile da lontano.
//
// Si accende da sola sulle Smart TV (user agent, vedi rileva.js) o da
// Impostazioni → Preferenze. Con la modalità spenta non cambia niente: né
// lo stile né i tasti (le scorciatoie del player sul desktop restano quelle).
import { useEffect, useState } from "react";
import { EVENTO_MODALITA_TV, modalitaTvAttiva } from "./rileva";
import { gestisciTasto } from "./tasti";

/** Applica la modalità TV all'app: classe `tv` su <html> e tasti del telecomando. */
export function useModalitaTv() {
  const [attiva, setAttiva] = useState(modalitaTvAttiva);
  useEffect(() => {
    const aggiorna = () => setAttiva(modalitaTvAttiva());
    window.addEventListener(EVENTO_MODALITA_TV, aggiorna);
    return () => window.removeEventListener(EVENTO_MODALITA_TV, aggiorna);
  }, []);
  useEffect(() => {
    document.documentElement.classList.toggle("tv", attiva);
    if (!attiva) return undefined;
    document.addEventListener("keydown", gestisciTasto, true);
    return () => document.removeEventListener("keydown", gestisciTasto, true);
  }, [attiva]);
  return attiva;
}
