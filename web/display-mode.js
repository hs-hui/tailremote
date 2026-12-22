import { api } from './api.js';
import { applyDomI18n, t } from './i18n.js';

const size = (width, height) => width + ' × ' + height;
let displayModeVersion = 0;

export function getDisplayModeVersion() {
  return displayModeVersion;
}

function bumpDisplayModeVersion() {
  displayModeVersion++;
}

function screenOrientation(scr, win) {
  const type = scr?.orientation?.type;
  if (typeof type === 'string') {
    if (type.startsWith('landscape')) return 'landscape';
    if (type.startsWith('portrait')) return 'portrait';
  }
  if (typeof win?.orientation === 'number' && Number.isFinite(win.orientation)) {
    const angle = Math.abs(win.orientation) % 180;
    if (angle === 90) return 'landscape';
    if (angle === 0) return 'portrait';
  }
  return null;
}

export function viewerScreenSize() {
  const doc = typeof document !== 'undefined' ? document : null;
  const fsEl = doc?.fullscreenElement || null;
  const win = typeof window !== 'undefined' ? window : null;
  const nav = win?.navigator ?? (typeof navigator !== 'undefined' ? navigator : null);
  const matches = (query) =>
    typeof win?.matchMedia === 'function' && Boolean(win.matchMedia(query)?.matches);
  const isFullscreen =
    Boolean(fsEl) ||
    (matches('(display-mode: fullscreen)') &&
      win.outerHeight > 0 &&
      Math.abs(win.outerHeight - win.innerHeight) <= 2);
  const isTouchStandalone =
    Boolean(nav?.standalone) ||
    (matches('(display-mode: standalone)') && matches('(pointer: coarse)'));
  if (isFullscreen || isTouchStandalone) {
    const stageRect = doc?.getElementById('stage')?.getBoundingClientRect?.();
    const rect = stageRect?.width > 0 && stageRect?.height > 0 ? stageRect : fsEl?.getBoundingClientRect?.();
    if (rect?.width > 0 && rect?.height > 0) {
      return { width: Math.round(rect.width), height: Math.round(rect.height) };
    }
    if (win?.innerWidth > 0 && win?.innerHeight > 0) {
      return { width: Math.round(win.innerWidth), height: Math.round(win.innerHeight) };
    }
  }
  const scr = typeof screen !== 'undefined' ? screen : null;
  let width = Math.round(scr?.width || 0);
  let height = Math.round(scr?.height || 0);
  const orientation = screenOrientation(scr, win);
  if ((orientation === 'landscape' && width < height) || (orientation === 'portrait' && width > height)) {
    [width, height] = [height, width];
  }
  return { width, height };
}

// Host displays are Windows, so Match Screen asks for the viewer's physical pixels.
export function viewerMatchTarget() {
  const { width, height } = viewerScreenSize();
  const dpr = Math.max(1, (typeof window !== 'undefined' ? window.devicePixelRatio : 1) || 1);
  return { width: Math.round(width * dpr), height: Math.round(height * dpr), hiDPI: false };
}

export function resolveOfferMaxSize(touchViewer, display = null, dataSaver = false) {
  if (touchViewer) {
    const longCap = dataSaver ? 1920 : 3840;
    const shortCap = dataSaver ? 1080 : 2160;
    const hostW = Number(display?.pixelWidth ?? display?.width) || 0;
    const hostH = Number(display?.pixelHeight ?? display?.height) || 0;
    const hostPortrait = hostW > 0 && hostH > 0 && hostH > hostW;
    return hostPortrait
      ? { maxWidth: shortCap, maxHeight: longCap }
      : { maxWidth: longCap, maxHeight: shortCap };
  }
  const scr = typeof screen !== 'undefined' ? screen : null;
  const win = typeof window !== 'undefined' ? window : null;
  const dpr = win?.devicePixelRatio || 1;
  const cssW = Math.max(scr?.width || 0, win?.innerWidth || 0);
  const cssH = Math.max(scr?.height || 0, win?.innerHeight || 0);
  const rawW = Math.floor(Math.round(cssW * dpr) / 2) * 2;
  const rawH = Math.floor(Math.round(cssH * dpr) / 2) * 2;
  return Number.isFinite(rawW) && Number.isFinite(rawH) && rawW >= 320 && rawH >= 320
    ? { maxWidth: rawW, maxHeight: rawH }
    : null;
}

export function sameOfferMaxSize(a, b) {
  if (!a && !b) return true;
  if (!a || !b) return false;
  return a.maxWidth === b.maxWidth && a.maxHeight === b.maxHeight;
}

export function displayModeControls(content, display, onChange, sessionID) {
  const box = document.getElementById('displayMode').content.firstElementChild.cloneNode(true);
  applyDomI18n(box);
  const field = box.querySelector('.field');
  const select = document.createElement('select');
  select.setAttribute('aria-label', t('mode.hostResolution'));
  const label = document.createElement('span');
  label.textContent = t('mode.hostResolution');
  field.replaceChildren(label, select);
  const match = box.querySelector('[data-match]');
  const restore = box.querySelector('[data-restore]');
  const modeActions = box.querySelector('.modeActions');
  const message = box.querySelector('[data-message]');
  const base = '/api/displays/' + encodeURIComponent(display.id);
  const sizeKey = (w,h) => w + ' × ' + h;
  const target = () => {
    const { width, height } = viewerMatchTarget();
    return [width, height];
  };
  const controller = new AbortController();
  const active = () => !controller.signal.aborted && box.isConnected;
  const winModesCache = displayModeControls._cache || (displayModeControls._cache = new Map());
  let busy = false;
  let availableModes = Array.isArray(display.modes)
    ? display.modes
    : (winModesCache.get(display.id) ?? null);
  function render() {
    const [w,h] = target();
    const matched = w === display.pixelWidth && h === display.pixelHeight;
    const modes = Array.isArray(display.modes) ? display.modes : availableModes;
    match.hidden = !matched && (!Array.isArray(modes) || !modes.some((m) => m.width === w && m.height === h));
    match.textContent = matched
      ? t('mode.matchedSize', { size: sizeKey(w, h) })
      : t('mode.matchSize', { size: sizeKey(w, h) });
    match.disabled = matched;
    restore.hidden = !display.canRestore;
    if (modeActions) modeActions.hidden = match.hidden && restore.hidden;
    select.value = sizeKey(display.pixelWidth,display.pixelHeight);
  }
  async function apply(body) {
    if (!active() || busy) return;
    bumpDisplayModeVersion();
    busy = box.disabled = true;
    message.hidden = true;
    try {
      display = await api(base + '/mode','POST',{...body,sessionID:sessionID()});
      bumpDisplayModeVersion();
      if (active()) render();
      await onChange(display,true);
    } catch (err) {
      if (!active()) return;
      render();
      message.textContent = err.message;
      message.hidden = false;
    } finally { busy = box.disabled = false; }
  }
  match.onclick = () => {
    const [width,height] = target();
    apply({width,height});
  };
  restore.onclick = () => apply({restore:true});
  select.onchange = () => {
    const option = select.selectedOptions[0];
    if (!option) return;
    apply({width:Number(option.dataset.width),height:Number(option.dataset.height)});
  };
  const populateOptions = (modes) => {
    const list = Array.isArray(modes) ? modes.slice() : [];
    if (!list.some((m) => m.width === display.pixelWidth && m.height === display.pixelHeight)) {
      list.unshift({ width: display.pixelWidth, height: display.pixelHeight });
    }
    const options = list.map(({width,height}) => {
      const option = new Option(sizeKey(width,height));
      Object.assign(option.dataset,{width,height});
      return option;
    });
    if (options.length) select.replaceChildren(...options);
  };
  if (Array.isArray(availableModes) && availableModes.length) {
    populateOptions(availableModes);
  } else {
    const currentOption = new Option(sizeKey(display.pixelWidth, display.pixelHeight));
    Object.assign(currentOption.dataset, { width: display.pixelWidth, height: display.pixelHeight });
    select.append(currentOption);
  }
  content.append(box);
  render();
  api(base + '/modes').then(modes => {
    if (!active()) return;
    if (Array.isArray(modes)) {
      availableModes = modes;
      winModesCache.set(display.id, modes);
      populateOptions(modes);
    }
    render();
  }).catch(err => { if (!active()) return; message.textContent=err.message; message.hidden=false;});
  window.addEventListener('resize', render, {signal:controller.signal});
  screen?.orientation?.addEventListener?.('change', render, {signal:controller.signal});
  document.addEventListener('fullscreenchange', render, {signal:controller.signal});
  return () => controller.abort();
}
