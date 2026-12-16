/**
 * Dall'indirizzo scritto dall'utente agli URL da provare, in ordine.
 *
 * Il server YTProxy parla HTTP semplice sulla porta 8090: per un IP di casa
 * (192.168.x.x, localhost, nome.local) lo schema giusto è http://. Chi lo
 * espone dietro un reverse proxy o un tunnel con un dominio vero usa invece
 * https:// sulla porta standard. Se lo schema manca si prova prima quello più
 * probabile e poi l'altro, così funziona in entrambi i casi senza doverlo
 * scrivere; se l'utente lo scrive, si usa solo quello.
 */
const PORTA_DEFAULT = "8090";
const HOST_LOCALE = /^(localhost|127\.|10\.|192\.168\.|172\.(1[6-9]|2\d|3[01])\.|\[|[^.]+$|.+\.local$)/i;

// http:// senza porta → :8090 (il server di default); https:// resta com'è.
function completaUrl(url) {
  try {
    const u = new URL(url);
    if (u.protocol === "http:" && !u.port) u.port = PORTA_DEFAULT;
    return u.toString().replace(/\/+$/, "");
  } catch {
    return null;
  }
}

export function candidatiServer(raw) {
  const testo = raw.trim().replace(/\/+$/, "");
  if (/^https?:\/\//i.test(testo)) return [completaUrl(testo)].filter(Boolean);
  const host = testo.split(/[/:]/)[0];
  const schemi = HOST_LOCALE.test(host) ? ["http://", "https://"] : ["https://", "http://"];
  return schemi.map(s => completaUrl(s + testo)).filter(Boolean);
}

// Primo candidato che risponde, oppure null.
export async function trovaServer(raw, raggiungibile) {
  for (const url of candidatiServer(raw)) {
    if (await raggiungibile(url)) return url;
  }
  return null;
}
