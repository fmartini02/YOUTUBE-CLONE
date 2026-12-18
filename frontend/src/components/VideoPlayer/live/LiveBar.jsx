import { useRef } from "react";
import { formatCompact } from "../../../api";
import { formatTime } from "../videoPlayerHelpers";
import { VolumeControl, TheaterButton } from "../PlayerButtonsBar";
import CastButton from "../../CastButton";

// Il badge è anche il tasto "torna al live": rosso quando si è in diretta,
// grigio (e cliccabile) quando si è rimasti indietro, come su YouTube.
function LiveBadge({ indietro, ritardo, onTornaAlLive }) {
  return (
    <button
      className={`player-live-badge${indietro ? " indietro" : ""}`}
      onClick={onTornaAlLive} disabled={!indietro}
      title={indietro ? "Torna alla diretta" : "In diretta"}
    >
      <span className="player-live-dot" />
      {indietro ? `LIVE · -${formatTime(ritardo)}` : "LIVE"}
    </button>
  );
}

// Barra senza durata: va da `inizio` (il punto più vecchio a cui si può
// tornare) al bordo della diretta. Tocco o trascinamento = salto lì.
function LiveProgress({ pos, onVaiA }) {
  const ref = useRef(null);
  const ampiezza = pos.bordo - pos.inizio;
  const pct = ampiezza > 0 ? Math.min(100, Math.max(0, ((pos.attuale - pos.inizio) / ampiezza) * 100)) : 100;
  const daPuntatore = (e) => {
    const r = ref.current?.getBoundingClientRect();
    if (!r || ampiezza <= 0) return;
    onVaiA(pos.inizio + Math.min(1, Math.max(0, (e.clientX - r.left) / r.width)) * ampiezza);
  };
  return (
    <div
      className="player-progress" ref={ref} role="slider" aria-label="Posizione nella diretta"
      aria-valuemin={0} aria-valuemax={100} aria-valuenow={Math.round(pct)}
      onPointerDown={(e) => { e.currentTarget.setPointerCapture?.(e.pointerId); daPuntatore(e); }}
      onPointerMove={(e) => { if (e.buttons) daPuntatore(e); }}
    >
      <div className="player-progress-track">
        <div className="player-progress-played" style={{ width: `${pct}%` }} />
        <div className="player-progress-handle" style={{ left: `${pct}%` }} />
      </div>
    </div>
  );
}

function RightButtons({ props }) {
  const { cast, castMedia, onNotice, theater, onToggleTheater, fullscreen, toggleFullscreen } = props;
  return (
    <div className="player-buttons-right">
      {cast && <CastButton cast={cast} media={castMedia} onNotice={onNotice} variant="player" />}
      <TheaterButton theater={theater} onToggleTheater={onToggleTheater} />
      <button className="player-btn" onClick={toggleFullscreen} title={fullscreen ? "Esci da schermo intero" : "Schermo intero"}>
        <span className="material-symbols-outlined">{fullscreen ? "fullscreen_exit" : "fullscreen"}</span>
      </button>
    </div>
  );
}

/**
 * Comandi del LivePlayer. Niente salti di 10 s, velocità o sottotitoli: una
 * diretta si guarda al suo ritmo (e yt-dlp non ne dà i sottotitoli).
 * Presentazionale: stato e comandi arrivano da useLivePlayback.
 */
export default function LiveBar(props) {
  const { stato, spettatori } = props;
  const { pos, playing, audio, indietro, comandi } = stato;
  return (
    <div className="player-bar" onPointerMove={props.onAttivita}>
      <LiveProgress pos={pos} onVaiA={comandi.vaiA} />
      <div className="player-buttons">
        <button className="player-btn" onClick={comandi.togglePlay} title={playing ? "Pausa" : "Riproduci"}>
          <span className="material-symbols-outlined">{playing ? "pause" : "play_arrow"}</span>
        </button>
        <VolumeControl muted={audio.muted} volume={audio.volume} toggleMute={comandi.toggleMute} changeVolume={comandi.cambiaVolume} />
        <LiveBadge indietro={indietro} ritardo={pos.bordo - pos.attuale} onTornaAlLive={comandi.tornaAlLive} />
        {spettatori > 0 && <span className="player-time">{formatCompact(spettatori)} spettatori</span>}
        <RightButtons props={props} />
      </div>
    </div>
  );
}
