// misure.js — dai dati grezzi della sonda (sonda-pagina.js) alle grandezze
// che un utente percepisce, su una finestra di tempo (un "passo" di uno
// scenario): quanto ci mette a ripartire, se si blocca, a che velocità
// avanza, se audio e video restano insieme, dove è atterrato.

// Una pausa fra due fotogrammi oltre questa soglia è un blocco visibile:
// a 25 fps un fotogramma dura 40 ms, 250 ms sono 6 fotogrammi persi.
export const BLOCCO_MS = 250;
// Un bip che non arriva entro questa distanza dal suo lampo non c'è più
// (audio perso) — o è così spostato da non essere più il suo.
const RICERCA_BIP_MS = 300;

// Inizio di ogni lampo: primo fotogramma bianco dopo uno nero.
export function lampi(frame) {
  return frame.filter((f, i) => f[2] && !(i && frame[i - 1][2] && Math.abs(frame[i - 1][1] - f[1]) < 0.1))
    .map(f => ({ ora: f[0], t: f[1] }));
}

// Per ogni lampo: bip più vicino nel tempo di uscita, `scarto` = bip − lampo
// in ms (null se manca). Positivo: l'audio arriva dopo il video.
export function sincronia(frame, bip) {
  return lampi(frame).map(l => {
    const vicino = bip.reduce((m, b) => (Math.abs(b - l.ora) < Math.abs(m - l.ora) ? b : m), Infinity);
    return { t: l.t, scarto: Math.abs(vicino - l.ora) <= RICERCA_BIP_MS ? Math.round(vicino - l.ora) : null };
  });
}

// Finestra [da, a) in ms (performance.now della pagina). `atteso` (tempo del
// video in s) se il passo è un salto: la ripartenza è il primo fotogramma
// mostrato entro `margine` s da lì. Dalla ripartenza in poi: blocco più lungo,
// velocità effettiva, sincronia dei lampi.
export function analizza(dati, { da, a, atteso = null, margine = 0.6 }) {
  const frame = dati.frame.filter(f => f[0] >= da && f[0] < a);
  const iDopo = atteso == null ? 0 : frame.findIndex(f => Math.abs(f[1] - atteso) <= margine);
  const dopo = iDopo < 0 ? [] : frame.slice(iDopo);
  let blocco = 0;
  for (let i = 1; i < dopo.length; i++) blocco = Math.max(blocco, dopo[i][0] - dopo[i - 1][0]);
  if (dopo.length) blocco = Math.max(blocco, a - dopo[dopo.length - 1][0]);
  const primo = dopo[0], ultimo = dopo[dopo.length - 1];
  const durata = ultimo && ultimo[0] > primo[0] ? (ultimo[0] - primo[0]) / 1000 : 0;
  return {
    ripartenzaMs: primo ? Math.round(primo[0] - da) : null,
    bloccoMs: Math.round(blocco),
    velocita: durata > 1 ? +((ultimo[1] - primo[1]) / durata).toFixed(2) : null,
    finale: ultimo ? +ultimo[1].toFixed(2) : null,
    // Dopo un salto il primo fotogramma può contenere un lampo iniziato poco
    // PRIMA del punto d'arrivo: il video lo mostra (copre quell'istante),
    // l'audio riparte dal punto esatto e il suo bip è già passato. Non è
    // audio perso: è un evento tagliato dal salto, e non conta.
    sincronia: sincronia(dopo, dati.bip).filter(s => atteso == null || s.t >= primo[1] + 0.1),
    tempiMostrati: dopo.map(f => f[1]),
  };
}

// Mediana degli scarti validi: la base della sincronia, misurata a inizio
// video a velocità normale. Contiene la latenza d'uscita del browser (audio e
// video non escono con lo stesso ritardo): i passi si confrontano con lei.
export function mediana(scarti) {
  const v = scarti.filter(s => s != null).sort((x, y) => x - y);
  return v.length ? v[Math.floor(v.length / 2)] : null;
}
