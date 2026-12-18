export default function EmptySubscriptions({ navigate }) {
  return (
    <div style={{ textAlign: "center", padding: 60, color: "var(--text2)" }}>
      <span className="material-symbols-outlined stato-vuoto-icona" aria-hidden="true">subscriptions</span>
      <div style={{ fontSize: 18, fontWeight: 600, marginBottom: 8 }}>Nessuna iscrizione</div>
      <div style={{ fontSize: 14, marginBottom: 20 }}>
        Carica i cookie di YouTube per il feed delle iscrizioni, oppure collega
        l'account Google per l'elenco dei canali.
      </div>
      {/* .action-btn è flex (occupa la riga): margin auto lo centra come il resto. */}
      <button className="action-btn primary" style={{ margin: "0 auto" }} onClick={() => navigate("settings")}>
        <span className="material-symbols-outlined" aria-hidden="true">settings</span> Vai alle impostazioni
      </button>
    </div>
  );
}
