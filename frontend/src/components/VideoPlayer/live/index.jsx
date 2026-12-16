import { useLivePlayer } from "./useLiveUi";
import LiveBar from "./LiveBar";
import MiniPlayerOverlay from "../MiniPlayerOverlay";

const MESSAGGI_FINE = {
  terminata: "La diretta è terminata.",
  errore: "Impossibile riprodurre la diretta. Riprova tra poco.",
  "non-supportato": "Questo dispositivo non riesce a riprodurre le dirette.",
};

// Spinner, messaggio di fine (diretta terminata o errore) e il grande tasto play.
function LiveOverlays({ stato, fine }) {
  if (fine) return <div className="player-live-fine">{MESSAGGI_FINE[fine] || MESSAGGI_FINE.errore}</div>;
  if (stato.buffering) return <div className="player-spinner" />;
  if (stato.playing) return null;
  return (
    <button className="player-big-play" onClick={stato.comandi.play} aria-label="Riproduci">
      <span className="material-symbols-outlined">play_arrow</span>
    </button>
  );
}

/**
 * Player delle dirette (`live_status: "is_live"`). È un componente separato
 * da VideoPlayer apposta: quello è costruito attorno a /api/mux (durata
 * nota, salti riaprendo il flusso, MSE, vedi il suo docstring) e i video
 * normali — comprese le dirette concluse — non devono cambiare percorso.
 * Qui il flusso è HLS (useHls.js), la barra copre la finestra a cui si può
 * tornare e il badge LIVE riporta in diretta. Nessuna ripresa da dove si era
 * rimasti né cronologia di avanzamento: in una diretta non avrebbero senso.
 */
export default function LivePlayer(props) {
  const { spettatori, mini, onExpand, onClose } = props;
  const { wrapRef, videoRef, fine, visibili, mostraComandi, setVisibili, fullscreen, toggleFullscreen, stato, tocco } = useLivePlayer(props);
  return (
    <div
      className={`player-wrap player-live${visibili ? "" : " hide-controls"}`} ref={wrapRef}
      onPointerMove={(e) => { if (e.pointerType === "mouse") mostraComandi(); }}
    >
      <video
        ref={videoRef} playsInline preload="auto" onClick={tocco} onDoubleClick={toggleFullscreen}
        {...stato.eventi}
        onPause={() => { stato.eventi.onPause(); setVisibili(true); }}
      />
      <LiveOverlays stato={stato} fine={fine} />
      <LiveBar {...props} stato={stato} spettatori={spettatori} fullscreen={fullscreen}
        toggleFullscreen={toggleFullscreen} onAttivita={mostraComandi} />
      {mini && (
        <MiniPlayerOverlay inRiproduzione={stato.playing} onPlay={stato.comandi.play}
          onPause={stato.comandi.pause} onClose={onClose} onExpand={onExpand} pct={100} />
      )}
    </div>
  );
}
