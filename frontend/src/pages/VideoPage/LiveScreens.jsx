import { proxyImg } from "../../api";
import LivePlayer from "../../components/VideoPlayer/live";

// "sabato 20 dicembre alle 21:00", o solo l'ora se è oggi.
function orarioInizio(ts) {
  const d = new Date(ts * 1000);
  const ora = d.toLocaleTimeString("it-IT", { hour: "2-digit", minute: "2-digit" });
  if (d.toDateString() === new Date().toDateString()) return `oggi alle ${ora}`;
  const giorno = d.toLocaleDateString("it-IT", { weekday: "long", day: "numeric", month: "long" });
  return `${giorno} alle ${ora}`;
}

/**
 * Diretta o prima visione programmata (`live_status: "is_upcoming"`): non
 * c'è niente da riprodurre, quindi al posto del player la copertina e
 * l'orario d'inizio (`release_timestamp`). Passato l'orario, YouTube può
 * ancora non essere partito: si invita a ricaricare.
 */
function UpcomingScreen({ info }) {
  const ts = info.release_timestamp;
  const passato = ts && ts * 1000 < Date.now();
  return (
    <div className="player-wrap player-upcoming">
      {info.thumbnail && <img src={proxyImg(info.thumbnail)} alt="" />}
      <div className="player-upcoming-testo">
        <span className="material-symbols-outlined">schedule</span>
        <div className="player-upcoming-titolo">{passato ? "Sta per iniziare" : "In programma"}</div>
        {ts && !passato && <div>Inizia {orarioInizio(ts)}</div>}
        {passato && <button className="chip" onClick={() => window.location.reload()}>Ricarica</button>}
      </div>
    </div>
  );
}

/**
 * Player per le dirette in corso e schermata per quelle programmate; null
 * per tutto il resto (video normali e dirette concluse, `was_live`, che
 * restano sul VideoPlayer di sempre). Riceve gli stessi `player` e `cast`
 * di PlayerOrCasting in VideoMainPlayer.jsx.
 */
export default function SchermoDiretta({ info, cast, player }) {
  if (info?.live_status === "is_upcoming") return <UpcomingScreen info={info} />;
  if (info?.live_status !== "is_live") return null;
  return (
    <LivePlayer
      videoId={player.videoId} quality={player.quality} spettatori={info.concurrent_view_count}
      theater={player.theater} onToggleTheater={player.toggleTheater} autoplay={player.autoplay}
      onError={() => player.addToast("Errore nella diretta — riprova tra poco")} onNotice={player.addToast}
      cast={cast} castMedia={player.castMedia}
      mini={player.widget?.mini} onExpand={player.widget?.onExpand} onClose={player.widget?.onClose}
    />
  );
}
