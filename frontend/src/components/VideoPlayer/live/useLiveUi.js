// useLiveUi.js — gli hook del LivePlayer (live/index.jsx), qui perché il
// componente resti solo markup (vedi la norma 5/25/5 in CLAUDE.md).
import { useState, useEffect, useRef, useCallback } from "react";
import { api } from "../../../api";
import { useHls } from "./useHls";
import { useLivePlayback } from "./useLivePlayback";

// I comandi spariscono 3 s dopo l'ultimo movimento, solo a video in corso
// (come nel player dei video normali).
export function useComandiVisibili(videoRef) {
  const [visibili, setVisibili] = useState(true);
  const timer = useRef(null);
  const mostra = useCallback(() => {
    setVisibili(true);
    clearTimeout(timer.current);
    timer.current = setTimeout(() => { if (!videoRef.current?.paused) setVisibili(false); }, 3000);
  }, [videoRef]);
  useEffect(() => () => clearTimeout(timer.current), []);
  return [visibili, mostra, setVisibili];
}

export function useSchermoIntero(wrapRef) {
  const [attivo, setAttivo] = useState(false);
  useEffect(() => {
    const aggiorna = () => setAttivo(document.fullscreenElement === wrapRef.current);
    document.addEventListener("fullscreenchange", aggiorna);
    return () => document.removeEventListener("fullscreenchange", aggiorna);
  }, [wrapRef]);
  const toggle = useCallback(() => {
    if (document.fullscreenElement) document.exitFullscreen();
    else wrapRef.current?.requestFullscreen().catch(() => {});
  }, [wrapRef]);
  return [attivo, toggle];
}

/**
 * Tutto lo stato del LivePlayer: hls.js sul <video>, posizione e comandi,
 * comandi a scomparsa, schermo intero, e `fine` ("terminata", "errore",
 * "non-supportato") quando la diretta non si può più guardare.
 */
export function useLivePlayer({ videoId, quality, autoplay = true, onError }) {
  const wrapRef = useRef(null);
  const videoRef = useRef(null);
  const [fine, setFine] = useState(null);
  const [visibili, mostraComandi, setVisibili] = useComandiVisibili(videoRef);
  const [fullscreen, toggleFullscreen] = useSchermoIntero(wrapRef);
  useEffect(() => setFine(null), [videoId]);
  const hlsRef = useHls(videoRef, api.liveUrl(videoId), {
    quality, autoplay,
    onFine: (motivo) => { setFine(motivo); if (motivo !== "terminata") onError?.(motivo); },
    onAutoplayFallito: () => stato.spegniBuffering(),
  });
  const stato = useLivePlayback(videoRef, hlsRef);
  // Col dito il primo tocco mostra i comandi, il secondo mette in pausa.
  const tocco = () => { if (!visibili) mostraComandi(); else stato.comandi.togglePlay(); };
  return { wrapRef, videoRef, fine, visibili, mostraComandi, setVisibili, fullscreen, toggleFullscreen, stato, tocco };
}
