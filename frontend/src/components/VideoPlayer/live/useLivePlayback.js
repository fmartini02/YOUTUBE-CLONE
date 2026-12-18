// useLivePlayback.js — stato e comandi del player delle dirette (LivePlayer).
//
// Una diretta non ha durata: la barra rappresenta la finestra a cui si può
// tornare (gli ultimi ~30 minuti, vedi FINESTRA_SEGMENTI in
// server/dirette/playlist.py), cioè `video.seekable`, e il punto "in
// diretta" è il bordo che hls.js insegue (`liveSyncPosition`, 15 s dietro
// l'ultimo segmento).
import { useState, useEffect, useCallback } from "react";

// Oltre questa distanza dal bordo si è "indietro": il badge LIVE diventa
// grigio e compare il tasto per tornare in diretta. Un segmento (5 s) più
// il margine di un aggiornamento lento della playlist.
const SOGLIA_INDIETRO_S = 10;

// Finestra cercabile, posizione e bordo della diretta, letti dal <video>.
function leggiPosizione(video, hls) {
  const s = video.seekable;
  if (!s?.length) return { inizio: 0, fine: 0, attuale: video.currentTime, bordo: video.currentTime };
  const inizio = s.start(0), fine = s.end(s.length - 1);
  const bordo = Math.min(fine, hls?.liveSyncPosition ?? fine - 15);
  return { inizio, fine, attuale: video.currentTime, bordo };
}

// Comandi: sempre sul <video> e su hls.js correnti (ref), mai su uno stato stantio.
function creaComandi(videoRef, hlsRef) {
  const video = () => videoRef.current;
  return {
    togglePlay: () => { const v = video(); if (!v) return; if (v.paused) v.play().catch(() => {}); else v.pause(); },
    play: () => video()?.play().catch(() => {}),
    pause: () => video()?.pause(),
    vaiA: (t) => { const v = video(); if (v) v.currentTime = t; },
    tornaAlLive: () => {
      const v = video();
      if (!v) return;
      const p = leggiPosizione(v, hlsRef.current);
      if (p.fine) v.currentTime = p.bordo;
      v.play().catch(() => {});
    },
    toggleMute: () => { const v = video(); if (v) v.muted = !v.muted; },
    cambiaVolume: (x) => { const v = video(); if (v) { v.volume = x; v.muted = x === 0; } },
  };
}

/** Stato (posizione, play, buffering, volume) e comandi del LivePlayer. */
export function useLivePlayback(videoRef, hlsRef) {
  const [pos, setPos] = useState({ inizio: 0, fine: 0, attuale: 0, bordo: 0 });
  const [playing, setPlaying] = useState(false);
  const [buffering, setBuffering] = useState(true);
  const [audio, setAudio] = useState({ volume: 1, muted: false });

  // La finestra avanza anche col video in pausa: si rilegge ogni secondo,
  // non solo su `timeupdate` (che a video fermo non arriva).
  useEffect(() => {
    const id = setInterval(() => { if (videoRef.current) setPos(leggiPosizione(videoRef.current, hlsRef.current)); }, 1000);
    return () => clearInterval(id);
  }, [videoRef, hlsRef]);

  const eventi = {
    onPlay: () => setPlaying(true),
    onPause: () => setPlaying(false),
    onWaiting: () => setBuffering(true),
    onPlaying: () => setBuffering(false),
    onCanPlay: () => setBuffering(false),
    onTimeUpdate: () => { if (videoRef.current) setPos(leggiPosizione(videoRef.current, hlsRef.current)); },
    onVolumeChange: () => { const v = videoRef.current; if (v) setAudio({ volume: v.volume, muted: v.muted }); },
  };
  const comandi = creaComandi(videoRef, hlsRef);
  const indietro = pos.fine > 0 && pos.bordo - pos.attuale > SOGLIA_INDIETRO_S;
  const spegniBuffering = useCallback(() => setBuffering(false), []);
  return { pos, playing, buffering, audio, indietro, eventi, comandi, spegniBuffering };
}
