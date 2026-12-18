// Wall mode, for an always-on tablet: open the app with ?wall. It hides the controls and drifts the camera from town to town
// in a tilted, slowly turning view. Touch the screen and the tour pauses for a minute (the controls come back) so you can
// play; it carries on by itself afterwards. The page reloads every few hours to stay light on an old tablet's memory.
const HOLD = 22000;        // ms on each town
const FLY = 12000;         // ms to glide to the next
const PAUSE = 60000;       // ms the tour waits after a touch
const RELOAD = 6 * 3600e3; // ms

export function initWall(ctx) {
  const { map, munis } = ctx;
  document.body.classList.add('wall');
  let timer = 0, resume = 0, paused = false;

  const pick = () => munis[Math.floor(Math.random() * munis.length)];
  function next() {
    clearTimeout(timer);
    if (paused) return;
    const m = pick();
    map.flyTo({
      center: m.pt, zoom: 10.8 + Math.random() * 1.4, pitch: 50 + Math.random() * 15,
      bearing: Math.random() * 360, duration: FLY, essential: true, curve: 1.2,
    });
    map.once('moveend', () => {
      if (paused) return;
      map.easeTo({ bearing: map.getBearing() + 40, duration: HOLD, easing: (t) => t, essential: true });
      timer = setTimeout(next, HOLD);
    });
  }

  function pause() {
    paused = true;
    document.body.classList.remove('wall-run');
    clearTimeout(timer);
    clearTimeout(resume);
    resume = setTimeout(() => { paused = false; document.body.classList.add('wall-run'); next(); }, PAUSE);
  }
  const canvas = map.getCanvasContainer();
  canvas.addEventListener('pointerdown', pause);
  document.getElementById('tabs').addEventListener('pointerdown', pause);

  // First touch: fullscreen (hides the tablet's bars), and keep the screen on where the browser allows it.
  const lock = async () => {
    try { if ('wakeLock' in navigator) await navigator.wakeLock.request('screen'); } catch (e) { /* not supported */ }
  };
  document.addEventListener('visibilitychange', () => { if (document.visibilityState === 'visible') lock(); });
  document.addEventListener('click', () => {
    const el = document.documentElement;
    const req = el.requestFullscreen || el.webkitRequestFullscreen;
    if (req && !document.fullscreenElement && !document.webkitFullscreenElement) { try { req.call(el); } catch (e) { /* ignore */ } }
    lock();
  }, { once: true });
  lock();

  setTimeout(() => location.reload(), RELOAD);
  document.body.classList.add('wall-run');
  next();
}
