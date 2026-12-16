import { EMPTY_MESSAGES } from "./homeMessages";

function EmptyHomeReason({ emptyReason, navigate }) {
  const msg = EMPTY_MESSAGES[emptyReason] || EMPTY_MESSAGES["feed-vuoto"];
  return (
    <>
      <div style={{ fontWeight: 600, color: "var(--text)", marginBottom: 8 }}>{msg.title}</div>
      <div style={{ maxWidth: 460, margin: "0 auto 18px", lineHeight: 1.5 }}>{msg.body}</div>
      <button className="chip" onClick={() => navigate("settings")}>Apri Impostazioni</button>
    </>
  );
}

export default function EmptyHome({ emptyReason, navigate }) {
  return (
    <div style={{ textAlign: "center", padding: 60, color: "var(--text2)" }}>
      <span className="material-symbols-outlined" style={{ fontSize: 48, marginBottom: 12 }}>{emptyReason ? "lock" : "search_off"}</span>
      {emptyReason ? <EmptyHomeReason emptyReason={emptyReason} navigate={navigate} /> : <div>Nessun video trovato.</div>}
    </div>
  );
}

// Primo avvio senza cookie: la griglia mostra le tendenze (vedi
// ripiegoSenzaCookie in useHomeFeed.js) e l'invito resta qui sopra.
export function InvitoCookie({ navigate }) {
  const msg = EMPTY_MESSAGES["no-cookies"];
  return (
    <div className="home-invito-cookie">
      <span className="material-symbols-outlined" aria-hidden="true">cookie</span>
      <span><strong>Stai vedendo le tendenze.</strong> {msg.body}</span>
      <button className="chip" onClick={() => navigate("settings")}>Impostazioni</button>
    </div>
  );
}
