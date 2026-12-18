// rileva.js — la modalità TV è accesa? Dallo user agent, oppure per scelta
// fatta in Impostazioni.
//
// La scelta sta nel localStorage del dispositivo e non nelle preferenze del
// server: quelle valgono per tutti i dispositivi della casa, e la modalità TV
// riguarda solo il televisore (il telefono deve restare com'è).

const CHIAVE = "ytproxy-modalita-tv";
// Evento sulla window quando la scelta cambia: useModalitaTv lo ascolta.
export const EVENTO_MODALITA_TV = "ytproxy-modalita-tv";

// Samsung (Tizen), LG (webOS/NetCast), Sony (BRAVIA), Philips (NETTV),
// Hisense (VIDAA), Panasonic (Viera), Android TV / Google TV, Fire TV (AFTx)
// e i browser HbbTV in genere.
const UA_TV = /SMART-?TV|SmartTV|Tizen|Web0S|webOS|NetCast|HbbTV|BRAVIA|NETTV|VIDAA|Viera|Android ?TV|GoogleTV|\bAFT[A-Z]/i;

export const tvDaUserAgent = () => UA_TV.test(navigator.userAgent);

// Copia in memoria: se il localStorage è negato la scelta vale almeno fino
// al ricaricamento della pagina.
let inMemoria;

// true / false se l'utente ha scelto, null = decide lo user agent.
export function sceltaTv() {
  let v = inMemoria;
  try { v = localStorage.getItem(CHIAVE) ?? inMemoria; } catch { /* negato */ }
  return v === "si" ? true : v === "no" ? false : null;
}

export const modalitaTvAttiva = () => sceltaTv() ?? tvDaUserAgent();

// Salva la scelta (null = torna al rilevamento automatico) e avvisa l'app.
export function salvaSceltaTv(valore) {
  inMemoria = valore === null ? undefined : valore ? "si" : "no";
  try {
    if (valore === null) localStorage.removeItem(CHIAVE);
    else localStorage.setItem(CHIAVE, inMemoria);
  } catch { /* negato: resta la copia in memoria */ }
  window.dispatchEvent(new Event(EVENTO_MODALITA_TV));
}
