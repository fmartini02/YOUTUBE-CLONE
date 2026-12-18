import DeviceCodeBox from "./DeviceCodeBox";

const INPUT_STYLE = {
  background: "var(--bg3)", border: "1px solid var(--border)", borderRadius: 8,
  padding: "10px 14px", fontSize: 14, width: "100%",
};

function ClientCredentialsForm({ clientId, setClientId, clientSecret, setClientSecret, onStart }) {
  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
      <input
        className="search-input" style={INPUT_STYLE}
        placeholder="Client ID  (es. 123456789-abc.apps.googleusercontent.com)"
        value={clientId} onChange={e => setClientId(e.target.value)}
      />
      <input
        className="search-input" style={INPUT_STYLE} type="password"
        placeholder="Client Secret  (es. GOCSPX-...)"
        value={clientSecret} onChange={e => setClientSecret(e.target.value)}
      />
      <button className="action-btn primary" onClick={onStart} style={{ alignSelf: "flex-start" }}>
        <span className="material-symbols-outlined" aria-hidden="true">login</span> Accedi con Google
      </button>
    </div>
  );
}

// I passi sulla console di Google sono per chi installa il server, non per
// chi usa l'app: restano a portata di mano ma chiusi (issue #38).
function OAuthSetupIntro() {
  return (
    <div style={{ fontSize: 14, color: "var(--text2)", marginBottom: 16, lineHeight: 1.6 }}>
      Collega un account Google per sincronizzare le iscrizioni. Servono il <strong>Client ID</strong> e
      il <strong>Client Secret</strong> di chi gestisce il server.
      <details style={{ marginTop: 8 }}>
        <summary style={{ cursor: "pointer", fontSize: 13 }}>Come ottenerli</summary>
        <OAuthSetupPassi />
      </details>
    </div>
  );
}

function OAuthSetupPassi() {
  return (
    <p style={{ fontSize: 13, marginTop: 6 }}>
      <a href="https://console.cloud.google.com" target="_blank" style={{ color: "var(--accent)" }}>
        console.cloud.google.com
      </a>
      {" "}→ Crea progetto → abilita <em>YouTube Data API v3</em> → Credenziali → ID client OAuth →
      tipo <strong>“TV e dispositivi con input limitato”</strong>.
      <br />
      <span style={{ fontSize: 13, color: "var(--text3)" }}>
        Quel tipo non chiede nessun URI di reindirizzamento: il login funziona anche quando il
        server gira su un'altra macchina della rete (Raspberry, NAS).
      </span>
    </p>
  );
}

export default function UnauthenticatedAccount({
  clientId, setClientId, clientSecret, setClientSecret, oauthStep, device, startOAuth, addToast,
}) {
  return (
    <div>
      <OAuthSetupIntro />
      <ClientCredentialsForm
        clientId={clientId} setClientId={setClientId}
        clientSecret={clientSecret} setClientSecret={setClientSecret} onStart={startOAuth}
      />
      {oauthStep === "waiting" && device && (
        <DeviceCodeBox device={device} onCopy={() => { navigator.clipboard?.writeText(device.user_code); addToast("Codice copiato"); }} />
      )}
    </div>
  );
}
