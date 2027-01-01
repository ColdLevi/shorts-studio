// SafeZones.ts: YouTube Shorts / Reels / TikTok UI overlay areas (2026 specs).
// All values are fractions of canvas (0-1). Multiply by width/height for pixels.
// Use: import { safeZone, centerSafe, captionSafe, hookSafe, ctaSafe } from './SafeZones';

export type Zone = { x: number; y: number; w: number; h: number }; // fractions of canvas
export type Box = { x: number; y: number; w: number; h: number }; // pixel coordinates

/** Main UI overlay zones for Shorts (vertical 9:16). Scaled proportionally for other aspects. */
const SHORTS_UI: Record<string, Zone> = {
  // Bottom: caption area + handle + caption button + remix button
  bottomBar: { x: 0, y: 0.78, w: 1, h: 0.22 },
  // Right side: Like / Share / Comment / Remix / Save (vertical stack)
  rightStack: { x: 0.82, y: 0.12, w: 0.18, h: 0.66 },
  // Top: Close button (left) + topic tag (right)
  topBar: { x: 0, y: 0, w: 1, h: 0.08 },
  // Center: "Add sound" / "Remix" floating buttons (appear on hover/tap)
  centerFloat: { x: 0.35, y: 0.35, w: 0.3, h: 0.3 },
};

const REELS_UI: Record<string, Zone> = {
  bottomBar: { x: 0, y: 0.75, w: 1, h: 0.25 },
  rightStack: { x: 0.85, y: 0.15, w: 0.15, h: 0.6 },
  topBar: { x: 0, y: 0, w: 1, h: 0.07 },
  centerFloat: { x: 0.35, y: 0.35, w: 0.3, h: 0.3 },
};

const TIKTOK_UI: Record<string, Zone> = {
  bottomBar: { x: 0, y: 0.72, w: 1, h: 0.28 },
  rightStack: { x: 0.8, y: 0.1, w: 0.2, h: 0.7 },
  topBar: { x: 0, y: 0, w: 1, h: 0.1 },
  centerFloat: { x: 0.3, y: 0.3, w: 0.4, h: 0.4 },
};

/** Union of all platform UI zones (worst-case coverage). */
export const PLATFORM_UI_ZONES = {
  Shorts: SHORTS_UI,
  Reels: REELS_UI,
  TikTok: TIKTOK_UI,
};

/** The guaranteed-visible center area (intersection of all platform safe zones). */
export const CENTER_SAFE: Zone = {
  x: 0.15,
  y: 0.10,
  w: 0.70,
  h: 0.70,
};

/** Caption-safe: above bottom bar, inset from sides. Returns pixel Box. */
export function captionSafe(L: { w: number; h: number }, platform = 'Shorts'): Box {
  const ui = PLATFORM_UI_ZONES[platform as keyof typeof PLATFORM_UI_ZONES] || SHORTS_UI;
  const padX = 0.06 * L.w;
  const bottom = ui.bottomBar.y * L.h;
  const top = 0.55 * L.h;
  return {
    x: padX, y: top, w: L.w - 2 * padX, h: bottom - top,
  };
}

/** Hook text safe: top area, above top bar, centered horizontally. Returns pixel Box. */
export function hookSafe(L: { w: number; h: number }, platform = 'Shorts'): Box {
  const ui = PLATFORM_UI_ZONES[platform as keyof typeof PLATFORM_UI_ZONES] || SHORTS_UI;
  const padX = 0.1 * L.w;
  const top = ui.topBar.h * L.h + 0.02 * L.h;
  return {
    x: padX, y: top, w: L.w - 2 * padX, h: 0.25 * L.h,
  };
}

/** CTA / button safe: right side, avoiding the button stack. Returns pixel Box. */
export function ctaSafe(L: { w: number; h: number }, platform = 'Shorts'): Box {
  const ui = PLATFORM_UI_ZONES[platform as keyof typeof PLATFORM_UI_ZONES] || SHORTS_UI;
  const right = ui.rightStack.x * L.w;
  return {
    x: 0.05 * L.w, y: 0.2 * L.h, w: right - 0.05 * L.w, h: 0.5 * L.h,
  };
}

/** Key visual safe: center area where faces/subjects should stay. Returns pixel Box. */
export function subjectSafe(L: { w: number; h: number }): Box {
  return {
    x: CENTER_SAFE.x * L.w, y: CENTER_SAFE.y * L.h,
    w: CENTER_SAFE.w * L.w, h: CENTER_SAFE.h * L.h,
  };
}

/** Check if a box (in canvas pixels) overlaps any UI zone. */
export function overlapsUI(box: { x: number; y: number; w: number; h: number }, L: { w: number; h: number }, platform = 'Shorts'): boolean {
  const ui = PLATFORM_UI_ZONES[platform as keyof typeof PLATFORM_UI_ZONES] || SHORTS_UI;
  for (const zone of Object.values(ui)) {
    const zx = zone.x * L.w, zy = zone.y * L.h, zw = zone.w * L.w, zh = zone.h * L.h;
    if (!(box.x + box.w < zx || box.x > zx + zw || box.y + box.h < zy || box.y > zy + zh)) {
      return true;
    }
  }
  return false;
}

/** Clamp a box to stay within center-safe (for critical content). */
export function clampToCenterSafe(box: { x: number; y: number; w: number; h: number }, L: { w: number; h: number }): { x: number; y: number; w: number; h: number } {
  const cs = { x: CENTER_SAFE.x * L.w, y: CENTER_SAFE.y * L.h, w: CENTER_SAFE.w * L.w, h: CENTER_SAFE.h * L.h };
  let x = Math.max(cs.x, Math.min(box.x, cs.x + cs.w - box.w));
  let y = Math.max(cs.y, Math.min(box.y, cs.y + cs.h - box.h));
  return { x, y, w: box.w, h: box.h };
}

/** Get all unsafe zones as pixel rectangles for debugging overlay. */
export function getUnsafeRects(L: { w: number; h: number }, platform = 'Shorts'): Array<{ x: number; y: number; w: number; h: number; label: string }> {
  const ui = PLATFORM_UI_ZONES[platform as keyof typeof PLATFORM_UI_ZONES] || SHORTS_UI;
  return Object.entries(ui).map(([label, zone]) => ({
    x: zone.x * L.w,
    y: zone.y * L.h,
    w: zone.w * L.w,
    h: zone.h * L.h,
    label,
  }));
}