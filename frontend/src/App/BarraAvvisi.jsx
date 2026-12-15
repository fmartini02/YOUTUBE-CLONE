import CookieWarningBanner from "./CookieWarningBanner";
import LimiteYouTubeBanner from "./LimiteYouTubeBanner";
import { useCookieWarning } from "./useCookieWarning";
import { useLimiteYouTube, vaiAiCookie } from "./useLimiteYouTube";

/**
 * Gli avvisi della barra sotto l'header: cookie da aggiornare e limite di
 * YouTube. Ce n'è posto per uno solo; il limite ha la precedenza, perché
 * spiega perché in questo momento non funziona niente.
 */
export function useAvvisi(auth) {
  const cookie = useCookieWarning(auth.authStatus);
  const limite = useLimiteYouTube(auth.serverReady);
  return { cookie, limite, visibile: !!limite.limite || cookie.cookieWarning };
}

export default function BarraAvvisi({ avvisi, navigate }) {
  const { cookie, limite } = avvisi;
  if (limite.limite) {
    return <LimiteYouTubeBanner reason={limite.limite.reason} onCookie={() => vaiAiCookie(navigate)} onDismiss={limite.chiudi} />;
  }
  if (cookie.cookieWarning) {
    return <CookieWarningBanner cookieReason={cookie.cookieReason} onUpdate={() => navigate("settings")} onDismiss={cookie.dismiss} />;
  }
  return null;
}
