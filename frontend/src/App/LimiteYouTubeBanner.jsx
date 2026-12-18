import { LIMITE_TEXT } from "./useLimiteYouTube";

// Stessa barra dell'avviso cookie (stile .cookie-banner in App.css): le due
// non compaiono mai insieme, vedi AppLayout.
export default function LimiteYouTubeBanner({ reason, onCookie, onDismiss }) {
  const testo = LIMITE_TEXT[reason] || LIMITE_TEXT["limite-youtube"];
  return (
    <div className="cookie-banner" role="status">
      <span className="material-symbols-outlined" aria-hidden="true">hourglass_top</span>
      <span className="cookie-banner-text" title={testo}>{testo}</span>
      <button className="action-btn cookie-banner-btn" onClick={onCookie}>Cookie</button>
      <button className="cookie-banner-close" onClick={onDismiss} title="Nascondi questo avviso" aria-label="Nascondi questo avviso">
        ✕
      </button>
    </div>
  );
}
