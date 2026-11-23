// 战斗动画、SVG 贝塞尔拖拽瞄准与四花色高能 VFX 模块（全合成器 transform/opacity + 减弱动态降级）
import type { CombatEvent } from '../engine/combat';
import { resolveCharAvatarArt } from './media';
import { SUIT_NAME } from '../engine/content';
import type { Suit } from '../engine/types';
import * as sfx from './sfx';

const SVG_NS = 'http://www.w3.org/2000/svg';

interface SuitVfxPalette {
  primary: string;
  bright: string;
  core: string;
  glow: string;
}

const SUIT_COLOR: Record<Suit, string> = {
  sword: '#6ad4ff',
  cup: '#63d8cb',
  wand: '#ff934f',
  coin: '#f2d590',
  none: '#ecd084',
};

const SUIT_VFX: Record<Suit, SuitVfxPalette> = {
  sword: { primary: '#6ad4ff', bright: '#c9f1ff', core: '#ffffff', glow: 'rgba(106, 212, 255, 0.36)' },
  cup: { primary: '#63d8cb', bright: '#c2fbf3', core: '#e9fffc', glow: 'rgba(99, 216, 203, 0.34)' },
  wand: { primary: '#ff934f', bright: '#ffd28e', core: '#fff5dc', glow: 'rgba(255, 147, 79, 0.38)' },
  coin: { primary: '#f2d590', bright: '#fff0bd', core: '#fffdf0', glow: 'rgba(242, 213, 144, 0.36)' },
  none: { primary: '#f2d590', bright: '#f7e5b7', core: '#ffffff', glow: 'rgba(242, 213, 144, 0.32)' },
};

const BRASS_DIM = '#d6b267';
const BRASS_BRIGHT = '#f2d590';
const CRIMSON_SEAL = '#9e3b38';
const CRIMSON_BRIGHT = '#e07b69';
const PLUM_SEAL = '#6e2d44';
const EMERALD_VITAL = '#5ce0a8';
const SLASH_ANGLES = [-32, 28, 6];

export interface CombatRectSnapshot {
  cards: Map<number, { rect: DOMRect; cloneHtml?: string; width?: number; height?: number }>;
  enemies: Map<number, DOMRect>;
  drawPile?: DOMRect;
  discardPile?: DOMRect;
  exhaustPile?: DOMRect;
  playerHud?: DOMRect;
  playerActor?: DOMRect;
  mainSpirit?: DOMRect;
}

export interface HandInteractionItem {
  slotEl: HTMLElement;
  cardEl: HTMLElement;
  uid: number;
  playable: boolean;
  needsTarget: boolean;
  suit: Suit;
}

interface CachedEnemyHitbox {
  uid: number;
  el: HTMLElement;
  hitRect: DOMRect;
  centerX: number;
  centerY: number;
}

interface ActiveAimState {
  item: HandInteractionItem;
  idx: number;
  startX: number;
  startY: number;
  pointerId: number;
  moved: boolean;
  activeAim: boolean;
  cardOriginX: number;
  cardOriginY: number;
  cachedEnemies: CachedEnemyHitbox[];
  centerPoint: { x: number; y: number };
  deckThreshold: number;
  lastClientX: number;
  lastClientY: number;
  aimRafId: number | null;
  activeTargetUid: number | null;
}

let vfxEpoch = 0;
let svgIdSeq = 0;
let suppressNextContextMenuUntil = 0;
const activeAnims = new Set<Animation>();
const activeTimers = new Set<number>();
const activeSleepResolvers = new Set<() => void>();
const handControllers = new WeakMap<HTMLElement, AbortController>();
const drawAnimMap = new WeakMap<HTMLElement, Animation>();

function isReducedMotion(): boolean {
  if (typeof window === 'undefined' || typeof window.matchMedia !== 'function') return false;
  return window.matchMedia('(prefers-reduced-motion: reduce)').matches;
}

function trackAnim(anim: Animation): Animation {
  activeAnims.add(anim);
  const drop = () => {
    activeAnims.delete(anim);
  };
  anim.addEventListener('finish', drop, { once: true });
  anim.addEventListener('cancel', drop, { once: true });
  return anim;
}

function scheduleTimer(fn: () => void, ms: number): number {
  const id = window.setTimeout(() => {
    activeTimers.delete(id);
    fn();
  }, ms);
  activeTimers.add(id);
  return id;
}

function waitMs(ms: number, epoch: number): Promise<void> {
  if (ms <= 0 || epoch !== vfxEpoch) return Promise.resolve();
  return new Promise((resolve) => {
    let done = false;
    const finish = () => {
      if (done) return;
      done = true;
      activeSleepResolvers.delete(finish);
      resolve();
    };
    activeSleepResolvers.add(finish);
    scheduleTimer(finish, ms);
  });
}

function finishAnimSafe(anim: Animation): Promise<void> {
  return anim.finished.then(
    () => undefined,
    () => undefined,
  );
}

function cancelAnimSafe(anim: Animation | null | undefined): void {
  if (!anim) return;
  try {
    anim.cancel();
  } catch {
    // ignore if already cancelled or detached
  }
}

function ensureVfxStyles(): void {
  if (typeof document === 'undefined') return;
  if (document.getElementById('vfx-runtime-styles')) return;

  const style = document.createElement('style');
  style.id = 'vfx-runtime-styles';
  style.textContent = `
    :where(.hand-slot) {
      position: relative;
    }
    :where(.hand-slot > .card.in-hand) {
      transform: translateX(var(--push-x, 0px)) translateY(calc(var(--fan-y, 0px) * 0.45 - 2px)) rotate(var(--fan-rot, 0deg)) scale(0.82);
      transform-origin: 50% 100%;
      transition: transform 190ms cubic-bezier(0.22, 1, 0.36, 1), border-color 160ms ease, box-shadow 160ms ease, opacity 120ms ease;
    }
    @media (min-width: 1800px) {
      :where(.hand[data-count="1"] > .hand-slot > .card.in-hand),
      :where(.hand[data-count="2"] > .hand-slot > .card.in-hand),
      :where(.hand[data-count="3"] > .hand-slot > .card.in-hand),
      :where(.hand[data-count="4"] > .hand-slot > .card.in-hand),
      :where(.hand[data-count="5"] > .hand-slot > .card.in-hand) {
        transform: translateX(var(--push-x, 0px)) translateY(calc(var(--fan-y, 0px) * 0.45 - 2px)) rotate(var(--fan-rot, 0deg)) scale(0.85);
      }
    }
    @media (max-width: 1799px) {
      :where(.hand-slot > .card.in-hand) {
        transform: translateX(var(--push-x, 0px)) translateY(calc(var(--fan-y, 0px) * 0.4 - 2px)) rotate(var(--fan-rot, 0deg)) scale(0.76);
      }
    }
    @media (max-width: 1399px), (max-height: 760px) {
      :where(.hand-slot > .card.in-hand) {
        transform: translateX(var(--push-x, 0px)) translateY(calc(var(--fan-y, 0px) * 0.3 + 2px)) rotate(var(--fan-rot, 0deg)) scale(0.68);
      }
    }
    :where(.hand-slot.is-raised) {
      z-index: 48;
    }
    :where(.hand-slot.is-aiming) {
      z-index: 60;
    }
    :where(.hand-slot.is-raised > .card.in-hand:not(.is-special-holo)) {
      transform: translateX(0px) translateY(-22px) rotate(0deg) scale(1.04);
      border-color: ${BRASS_BRIGHT};
      box-shadow: 0 18px 36px rgba(0, 0, 0, 0.78), 0 0 18px rgba(214, 178, 103, 0.24);
    }
    :where(.hand-slot.is-aiming > .card.in-hand:not(.is-special-holo)) {
      transform: translateX(0px) translateY(-22px) rotate(0deg) scale(1.04);
      border-color: ${BRASS_BRIGHT};
      box-shadow: 0 22px 42px rgba(0, 0, 0, 0.85), 0 0 24px rgba(242, 213, 144, 0.38);
    }
    :where([data-enemy-uid].is-targeted) {
      outline: 2px solid rgba(242, 213, 144, 0.85);
      outline-offset: 3px;
    }
    :where(.fool-actor-fx) {
      position: absolute;
      inset: 0;
      pointer-events: none;
      overflow: visible;
      z-index: 6;
    }

    @media (prefers-reduced-motion: no-preference) {
      .fool-actor-img {
        transform-origin: bottom center;
        animation: vfxFoolBreath 2.8s ease-in-out infinite;
      }
      .spirit-actor-img {
        transform-origin: center center;
        animation: vfxSpiritHover 3.4s ease-in-out infinite;
      }
      [data-player-actor="comp-0"] .spirit-actor-img {
        animation-delay: -1.1s;
      }
      [data-player-actor="comp-1"] .spirit-actor-img {
        animation-delay: -2.2s;
      }
      .enemy-entity.is-monster.tier-normal:not(.dead) .enemy-monster-img,
      .tier-normal:not(.dead) .enemy-monster-img {
        transform-origin: bottom center;
        animation-name: vfxMonsterIdleNormal;
        animation-duration: 3.4s;
        animation-timing-function: ease-in-out;
        animation-iteration-count: infinite;
      }
      .enemy-entity.is-monster.tier-elite:not(.dead) .enemy-monster-img,
      .tier-elite:not(.dead) .enemy-monster-img {
        transform-origin: bottom center;
        animation-name: vfxMonsterIdleElite;
        animation-duration: 3.9s;
        animation-timing-function: ease-in-out;
        animation-iteration-count: infinite;
      }
      .enemy-entity.is-monster.tier-boss:not(.dead) .enemy-monster-img,
      .tier-boss:not(.dead) .enemy-monster-img {
        transform-origin: bottom center;
        animation-name: vfxMonsterIdleBoss;
        animation-duration: 4.4s;
        animation-timing-function: ease-in-out;
        animation-iteration-count: infinite;
      }
      .enemy-entity.is-monster:nth-child(2):not(.dead) .enemy-monster-img {
        animation-delay: -1.3s;
      }
      .enemy-entity.is-monster:nth-child(3):not(.dead) .enemy-monster-img {
        animation-delay: -2.4s;
      }
    }
    @media (prefers-reduced-motion: reduce) {
      .fool-actor-img,
      .spirit-actor-img,
      .enemy-entity.is-monster .enemy-monster-img,
      .enemy-entity.is-monster.tier-normal .enemy-monster-img,
      .enemy-entity.is-monster.tier-elite .enemy-monster-img,
      .enemy-entity.is-monster.tier-boss .enemy-monster-img,
      .tier-normal .enemy-monster-img,
      .tier-elite .enemy-monster-img,
      .tier-boss .enemy-monster-img {
        animation: none;
      }
    }
    @keyframes vfxFoolBreath {
      0%, 100% { transform: translate3d(0px, 0px, 0px) scaleY(1) scaleX(1); }
      50% { transform: translate3d(0px, -2.5px, 0px) scaleY(1.018) scaleX(0.992); }
    }
    @keyframes vfxSpiritHover {
      0%, 100% { transform: translate3d(0px, 0px, 0px) scale(1); }
      50% { transform: translate3d(0px, -6px, 0px) scale(1.022); }
    }
    @keyframes vfxMonsterIdleNormal {
      0%, 100% { transform: translate3d(0px, 0px, 0px) rotate(0deg) scaleY(1); }
      50% { transform: translate3d(0px, -2px, 0px) rotate(-0.5deg) scaleY(1.01); }
    }
    @keyframes vfxMonsterIdleElite {
      0%, 100% { transform: translate3d(0px, 0px, 0px) rotate(0deg) scaleY(1); }
      50% { transform: translate3d(0px, -2.5px, 0px) rotate(0.7deg) scaleY(1.015); }
    }
    @keyframes vfxMonsterIdleBoss {
      0%, 100% { transform: translate3d(0px, 0px, 0px) rotate(0deg) scale(1, 1); }
      50% { transform: translate3d(0px, -3px, 0px) rotate(-0.8deg) scale(1.012, 1.02); }
    }

    #vfx-stage {
      position: fixed;
      inset: 0;
      pointer-events: none;
      z-index: 90;
      overflow: hidden;
    }

    #combat-aim-svg {
      position: fixed;
      inset: 0;
      width: 100vw;
      height: 100vh;
      pointer-events: none;
      z-index: 95;
      overflow: visible;
    }
    .vfx-aim-glow {
      fill: none;
      stroke-width: 10;
      stroke-linecap: round;
    }
    .vfx-aim-core {
      fill: none;
      stroke-width: 3.2;
      stroke-linecap: round;
      stroke-dasharray: 10 8;
    }
    @media (prefers-reduced-motion: no-preference) {
      .vfx-aim-core {
        animation: vfxAimFlow 680ms linear infinite;
      }
      .vfx-reticle-spin {
        transform-box: fill-box;
        transform-origin: center;
        animation: vfxReticleRotate 4.2s linear infinite;
      }
    }
    @keyframes vfxAimFlow {
      from { stroke-dashoffset: 36; }
      to { stroke-dashoffset: 0; }
    }
    @keyframes vfxReticleRotate {
      from { transform: rotate(0deg); }
      to { transform: rotate(360deg); }
    }

    #vfx-turn-banner {
      position: fixed;
      left: 50%;
      top: 19%;
      transform: translate(-50%, -50%);
      z-index: 96;
      pointer-events: none;
      min-width: min(460px, 84vw);
      padding: 12px 38px;
      border-top: 2px solid ${BRASS_BRIGHT};
      border-bottom: 2px solid ${BRASS_BRIGHT};
      border-left: 1px solid rgba(214, 178, 103, 0.38);
      border-right: 1px solid rgba(214, 178, 103, 0.38);
      background: linear-gradient(90deg, rgba(10, 9, 8, 0.08) 0%, rgba(18, 15, 11, 0.94) 18%, rgba(28, 22, 15, 0.96) 50%, rgba(18, 15, 11, 0.94) 82%, rgba(10, 9, 8, 0.08) 100%);
      box-shadow: 0 18px 46px rgba(0, 0, 0, 0.82);
      text-align: center;
      color: #f6e6be;
    }
    #vfx-turn-banner.is-enemy {
      border-top-color: ${CRIMSON_BRIGHT};
      border-bottom-color: ${CRIMSON_BRIGHT};
      background: linear-gradient(90deg, rgba(10, 8, 8, 0.08) 0%, rgba(26, 13, 13, 0.94) 18%, rgba(38, 16, 16, 0.96) 50%, rgba(26, 13, 13, 0.94) 82%, rgba(10, 8, 8, 0.08) 100%);
      color: #f5cdc3;
    }
    .vfx-turn-title {
      font-family: var(--font-serif, "Noto Serif SC", Georgia, serif);
      font-size: 24px;
      font-weight: 800;
      letter-spacing: 0.08em;
      line-height: 1.25;
      text-shadow: 0 2px 10px rgba(0, 0, 0, 0.9);
    }
    .vfx-turn-sub {
      margin-top: 3px;
      font-size: 13px;
      color: #d6c5a3;
      letter-spacing: 0.04em;
    }

    #vfx-cutin-layer {
      position: fixed;
      inset: 0;
      z-index: 98;
      pointer-events: none;
      display: flex;
      align-items: center;
      justify-content: center;
      overflow: hidden;
    }
    .vfx-cutin-scrim {
      position: absolute;
      inset: 0;
      background: radial-gradient(ellipse at center, rgba(16, 14, 11, 0.42) 0%, rgba(6, 5, 4, 0.76) 100%);
    }
    .vfx-cutin-ribbon {
      position: relative;
      width: min(1120px, 92vw);
      height: 186px;
      transform: skewX(-11deg);
      border-top: 2px solid ${BRASS_BRIGHT};
      border-bottom: 2px solid ${BRASS_BRIGHT};
      background: linear-gradient(90deg, rgba(11, 10, 9, 0.96) 0%, rgba(26, 22, 16, 0.97) 46%, rgba(13, 12, 10, 0.95) 100%);
      box-shadow: 0 24px 64px rgba(0, 0, 0, 0.88), inset 0 0 28px rgba(214, 178, 103, 0.16);
      display: flex;
      align-items: center;
      padding: 0 46px;
      gap: 30px;
      overflow: hidden;
    }
    .vfx-cutin-inner-rule {
      position: absolute;
      inset: 5px 0;
      border-top: 1px solid color-mix(in oklab, var(--vfx-suit, ${BRASS_DIM}) 52%, transparent);
      border-bottom: 1px solid color-mix(in oklab, var(--vfx-suit, ${BRASS_DIM}) 52%, transparent);
      pointer-events: none;
    }
    .vfx-cutin-portrait {
      position: relative;
      width: 152px;
      height: 164px;
      flex-shrink: 0;
      transform: skewX(11deg);
      border-radius: 10px;
      border: 1.5px solid ${BRASS_BRIGHT};
      background: radial-gradient(circle at 50% 35%, color-mix(in oklab, var(--vfx-suit, ${BRASS_DIM}) 24%, #0d0b09), #070605 86%);
      overflow: hidden;
      box-shadow: 0 12px 26px rgba(0, 0, 0, 0.78);
    }
    .vfx-cutin-portrait img {
      width: 100%;
      height: 100%;
      object-fit: cover;
      object-position: center 35%;
      display: block;
    }
    .vfx-cutin-copy {
      position: relative;
      z-index: 2;
      transform: skewX(11deg);
      display: flex;
      flex-direction: column;
      gap: 6px;
    }
    .vfx-cutin-kicker {
      font-size: 13px;
      font-weight: 700;
      letter-spacing: 0.16em;
      color: var(--vfx-suit, ${BRASS_BRIGHT});
    }
    .vfx-cutin-title {
      font-family: var(--font-serif, "Noto Serif SC", Georgia, serif);
      font-size: 36px;
      font-weight: 800;
      line-height: 1.15;
      color: #f6dc9c;
      text-shadow: 0 2px 10px rgba(0, 0, 0, 0.9);
    }
    .vfx-cutin-motes {
      position: absolute;
      inset: 0;
      width: 100%;
      height: 100%;
      pointer-events: none;
    }

    .vfx-flying-card {
      position: fixed;
      z-index: 90;
      pointer-events: none;
      margin: 0;
      transform-origin: center center;
    }
    .vfx-flying-card-fallback {
      border-radius: 9px;
      border: 1.5px solid ${BRASS_BRIGHT};
      background: linear-gradient(160deg, #1d1812 0%, #0b0908 100%);
      box-shadow: 0 14px 30px rgba(0, 0, 0, 0.78);
      display: flex;
      flex-direction: column;
      align-items: center;
      justify-content: center;
      gap: 6px;
      padding: 10px;
      color: #f3e4bd;
      font-weight: 700;
      font-size: 13px;
      text-align: center;
    }
    .vfx-exhaust-rim {
      position: absolute;
      inset: -3px;
      border-radius: 10px;
      border: 2px solid #ff934f;
      background: radial-gradient(circle at center, rgba(255, 147, 79, 0.16) 0%, rgba(158, 59, 56, 0.42) 100%);
      box-shadow: 0 0 18px rgba(255, 147, 79, 0.65);
      pointer-events: none;
      opacity: 0;
    }
    .vfx-card-back-ghost {
      position: fixed;
      z-index: 88;
      width: 42px;
      height: 60px;
      border-radius: 6px;
      border: 1.5px solid ${BRASS_DIM};
      background: linear-gradient(155deg, #211b13 0%, #0d0b09 100%);
      box-shadow: 0 8px 18px rgba(0, 0, 0, 0.72);
      pointer-events: none;
      display: flex;
      align-items: center;
      justify-content: center;
    }

    .vfx-fx-overlay {
      position: fixed;
      pointer-events: none;
      z-index: 92;
      overflow: visible;
    }
    .vfx-arena-wave {
      position: fixed;
      pointer-events: none;
      z-index: 91;
      overflow: hidden;
    }
    .vfx-slash-svg {
      position: absolute;
      inset: -24px;
      width: calc(100% + 48px);
      height: calc(100% + 48px);
      overflow: visible;
      pointer-events: none;
    }
    .vfx-crack-svg,
    .vfx-purify-shockwave,
    .vfx-kill-shatter-svg {
      position: absolute;
      left: 50%;
      top: 50%;
      width: 240px;
      height: 240px;
      transform: translate(-50%, -50%);
      overflow: visible;
      pointer-events: none;
    }
    .vfx-ward-svg {
      position: absolute;
      left: 50%;
      top: 50%;
      width: 128%;
      height: 150%;
      transform: translate(-50%, -50%);
      overflow: visible;
      pointer-events: none;
    }
    .vfx-ward-shimmer-wrap {
      position: absolute;
      inset: 0;
      overflow: hidden;
      border-radius: 12px;
      pointer-events: none;
    }
    .vfx-ward-shimmer {
      position: absolute;
      top: -20%;
      bottom: -20%;
      width: 42%;
      left: 0;
      background: linear-gradient(105deg, transparent 0%, rgba(99, 216, 203, 0.34) 45%, rgba(242, 213, 144, 0.45) 55%, transparent 100%);
      pointer-events: none;
    }
    .vfx-heal-glow {
      position: absolute;
      inset: -14px;
      border-radius: 18px;
      background: radial-gradient(circle at center, rgba(92, 224, 168, 0.34) 0%, rgba(242, 213, 144, 0.18) 48%, transparent 74%);
      pointer-events: none;
    }
    .vfx-vital-mote,
    .vfx-ash-spark,
    .vfx-stardust-mote {
      position: fixed;
      pointer-events: none;
      z-index: 94;
      overflow: visible;
    }
    .vfx-power-pillar {
      position: fixed;
      pointer-events: none;
      z-index: 93;
      overflow: visible;
      transform-origin: 50% 85%;
    }
    .vfx-shrine-aura {
      position: fixed;
      pointer-events: none;
      z-index: 92;
      border-radius: 12px;
    }
    .vfx-chain-ring-svg {
      position: absolute;
      inset: 0;
      width: 100%;
      height: 100%;
      overflow: visible;
      pointer-events: none;
    }
    #vfx-chain-edge-flash {
      position: fixed;
      inset: 0;
      pointer-events: none;
      z-index: 91;
    }
    .vfx-dmg-popup {
      position: absolute;
      left: 50%;
      top: 30%;
      transform: translate(-50%, 0);
      font-family: var(--font-serif, "Noto Serif SC", Georgia, serif);
      font-variant-numeric: tabular-nums;
      font-size: 26px;
      font-weight: 800;
      line-height: 1.1;
      color: #ffd57e;
      text-shadow: 0 2px 8px rgba(0, 0, 0, 0.96), 0 0 10px rgba(0, 0, 0, 0.8);
      white-space: nowrap;
      pointer-events: none;
      z-index: 3;
    }
    .vfx-dmg-popup.is-block {
      font-size: 18px;
      color: #7cd4ef;
    }
    .vfx-dmg-popup.is-heal {
      font-size: 20px;
      color: #63d8cb;
    }
    .vfx-dmg-popup.is-hp-loss {
      color: #f07b69;
    }
    .vfx-dmg-popup.is-crit {
      font-size: 31px;
      color: #ffe9a3;
      text-shadow: 0 2px 10px rgba(0, 0, 0, 0.98), 0 0 14px rgba(242, 213, 144, 0.48);
    }
    .vfx-dmg-popup.is-move-tag {
      font-size: 14px;
      color: #f0dec0;
      padding: 2px 10px;
      border-radius: 999px;
      border: 1px solid rgba(214, 178, 103, 0.45);
      background: rgba(16, 13, 10, 0.88);
    }
    .vfx-status-pill {
      position: fixed;
      transform: translate(-50%, 0);
      padding: 3px 10px;
      border-radius: 999px;
      border: 1px solid ${BRASS_DIM};
      background: rgba(11, 16, 15, 0.94);
      color: #f2ebe0;
      font-family: var(--font-serif, "Noto Serif SC", Georgia, serif);
      font-size: 12px;
      font-weight: 700;
      line-height: 1.3;
      letter-spacing: 0.03em;
      white-space: nowrap;
      pointer-events: none;
      box-shadow: 0 6px 16px rgba(0, 0, 0, 0.78);
      z-index: 95;
    }
    .vfx-relic-ring {
      position: fixed;
      border-radius: 999px;
      border: 2px solid ${BRASS_BRIGHT};
      box-shadow: 0 0 14px rgba(242, 213, 144, 0.42);
      pointer-events: none;
      z-index: 96;
    }
    .vfx-relic-ribbon {
      position: fixed;
      padding: 5px 14px;
      border: 1px solid ${BRASS_BRIGHT};
      clip-path: polygon(8px 0, calc(100% - 8px) 0, 100% 8px, 100% calc(100% - 8px), calc(100% - 8px) 100%, 8px 100%, 0 calc(100% - 8px), 0 8px);
      background: linear-gradient(90deg, rgba(16, 23, 21, 0.96) 0%, rgba(33, 26, 15, 0.96) 100%);
      color: ${BRASS_BRIGHT};
      font-family: var(--font-serif, "Noto Serif SC", Georgia, serif);
      font-size: 12.5px;
      font-weight: 700;
      line-height: 1.3;
      letter-spacing: 0.04em;
      white-space: nowrap;
      pointer-events: none;
      box-shadow: 0 10px 24px rgba(0, 0, 0, 0.78);
      z-index: 96;
    }
    #vfx-player-hit-edge {
      position: fixed;
      inset: 0;
      pointer-events: none;
      z-index: 91;
      background: radial-gradient(ellipse at center, transparent 58%, rgba(158, 59, 56, 0.36) 86%, rgba(224, 123, 105, 0.56) 100%);
      box-shadow: inset 0 0 84px rgba(158, 59, 56, 0.62);
    }
    .vfx-player-slash-svg,
    .vfx-ward-sparks-svg {
      position: absolute;
      inset: -18px;
      width: calc(100% + 36px);
      height: calc(100% + 36px);
      overflow: visible;
      pointer-events: none;
      z-index: 4;
    }
    .vfx-heavy-shockwave {
      position: absolute;
      left: 50%;
      top: 50%;
      width: 240px;
      height: 240px;
      transform: translate(-50%, -50%);
      overflow: visible;
      pointer-events: none;
    }
    .vfx-forge-overlay {
      z-index: 120;
    }
    .vfx-forge-rim {
      position: absolute;
      inset: -4px;
      border-radius: 11px;
      border: 2px solid ${BRASS_BRIGHT};
      box-shadow: inset 0 0 18px rgba(242, 213, 144, 0.36), 0 0 18px rgba(242, 213, 144, 0.42);
      pointer-events: none;
    }
    .vfx-forge-sweep {
      position: absolute;
      top: -22%;
      bottom: -22%;
      width: 56%;
      left: 0;
      background: linear-gradient(106deg, transparent 0%, rgba(214, 178, 103, 0.28) 32%, rgba(255, 248, 224, 0.78) 52%, rgba(242, 213, 144, 0.34) 72%, transparent 100%);
      pointer-events: none;
    }
    .vfx-forge-burst-svg {
      position: absolute;
      left: 50%;
      top: 48%;
      width: 220px;
      height: 220px;
      transform: translate(-50%, -50%);
      overflow: visible;
      pointer-events: none;
    }
    .vfx-forge-mote,
    .vfx-fate-dust {
      position: fixed;
      pointer-events: none;
      z-index: 121;
      overflow: visible;
    }
    .vfx-purify-badge {
      position: absolute;
      left: 50%;
      top: 22%;
      transform: translate(-50%, 0);
      padding: 4px 14px;
      border-radius: 999px;
      border: 1.5px solid ${BRASS_BRIGHT};
      background: linear-gradient(180deg, rgba(28, 23, 15, 0.96) 0%, rgba(12, 10, 8, 0.96) 100%);
      color: #f9e4ad;
      font-family: var(--font-serif, "Noto Serif SC", Georgia, serif);
      font-size: 16px;
      font-weight: 800;
      letter-spacing: 0.06em;
      white-space: nowrap;
      box-shadow: 0 8px 22px rgba(0, 0, 0, 0.8);
      pointer-events: none;
      z-index: 4;
    }
    .vfx-shield-ripple {
      position: absolute;
      inset: -4px;
      border-radius: 12px;
      border: 2px solid rgba(124, 212, 239, 0.85);
      box-shadow: inset 0 0 16px rgba(99, 216, 203, 0.25);
      pointer-events: none;
    }
    .vfx-crimson-flash {
      position: absolute;
      inset: -3px;
      border-radius: 12px;
      border: 2.5px solid ${CRIMSON_BRIGHT};
      background: radial-gradient(circle at center, rgba(196, 97, 79, 0.16) 0%, rgba(158, 59, 56, 0.34) 100%);
      pointer-events: none;
    }
    .vfx-celestial-toast {
      position: fixed;
      z-index: 94;
      pointer-events: none;
      padding: 4px 12px;
      border-radius: 999px;
      border: 1px solid ${BRASS_BRIGHT};
      background: rgba(15, 12, 9, 0.94);
      color: ${BRASS_BRIGHT};
      font-size: 12px;
      font-weight: 700;
      white-space: nowrap;
      box-shadow: 0 6px 18px rgba(0, 0, 0, 0.72);
    }
    .vfx-kinetic-trail {
      position: fixed;
      pointer-events: none;
      z-index: 93;
      overflow: visible;
    }
    .vfx-predatory-telegraph {
      position: absolute;
      inset: -6px;
      border-radius: 50%;
      border: 2px solid ${CRIMSON_BRIGHT};
      background: radial-gradient(circle at center, rgba(224, 123, 105, 0.26) 0%, rgba(158, 59, 56, 0.08) 56%, transparent 74%);
      pointer-events: none;
    }
    .vfx-heavy-speedlines {
      position: fixed;
      pointer-events: none;
      z-index: 93;
      overflow: visible;
    }
  `;
  document.head.appendChild(style);
}

function getDoc(root?: ParentNode): Document {
  if (root instanceof Document) return root;
  if (root && 'ownerDocument' in root && root.ownerDocument) return root.ownerDocument;
  return document;
}

function ensureVfxStage(): HTMLElement {
  ensureVfxStyles();
  const existing = document.getElementById('vfx-stage');
  if (existing instanceof HTMLElement) {
    if (!existing.isConnected) document.body.appendChild(existing);
    return existing;
  }
  const stage = document.createElement('div');
  stage.id = 'vfx-stage';
  stage.setAttribute('aria-hidden', 'true');
  document.body.appendChild(stage);
  return stage;
}

function getTopOverlayHost(el?: Element | null): HTMLElement {
  const dialog =
    (el?.closest?.('dialog[open]') as HTMLElement | null) ??
    (document.querySelector('dialog[open]') as HTMLElement | null);
  return dialog ?? ensureVfxStage();
}

function escapeAttrVal(value: string): string {
  if (typeof CSS !== 'undefined' && typeof CSS.escape === 'function') {
    return CSS.escape(value);
  }
  return value.replace(/["\\]/g, '\\$&');
}

function createSvgEl<K extends keyof SVGElementTagNameMap>(tag: K, attrs: Record<string, string | number> = {}): SVGElementTagNameMap[K] {
  const el = document.createElementNS(SVG_NS, tag);
  for (const [k, v] of Object.entries(attrs)) {
    el.setAttribute(k, String(v));
  }
  return el;
}

function rectCenter(r: DOMRect): { x: number; y: number } {
  return { x: r.left + r.width / 2, y: r.top + r.height / 2 };
}

function findEnemyEl(root: ParentNode, uid: number): HTMLElement | null {
  const el = root.querySelector(`[data-enemy-uid="${uid}"]`);
  return el instanceof HTMLElement ? el : null;
}

function findEnemyStageEl(enemyEl: HTMLElement): HTMLElement {
  const stage = enemyEl.querySelector('.enemy-monster-stage, .enemy-card-stage, .enemy-card-wrap, .en-face');
  return stage instanceof HTMLElement ? stage : enemyEl;
}

function getEnemyTargetRect(root: ParentNode, before: CombatRectSnapshot, uid?: number): DOMRect | null {
  if (uid != null) {
    const el = findEnemyEl(root, uid);
    if (el) {
      const stage = findEnemyStageEl(el);
      const r = stage.getBoundingClientRect();
      if (r.width > 0 && r.height > 0) return r;
    }
    const snap = before.enemies.get(uid);
    if (snap) return snap;
  }
  const stageFallback = root.querySelector('.enemies-arena, .enemies, .center');
  if (stageFallback instanceof HTMLElement) {
    const r = stageFallback.getBoundingClientRect();
    if (r.width > 0 && r.height > 0) return r;
  }
  return null;
}

function getArenaRect(root: ParentNode, before: CombatRectSnapshot): DOMRect {
  const arena = root.querySelector('.enemies-arena, .enemies');
  if (arena instanceof HTMLElement) {
    const r = arena.getBoundingClientRect();
    if (r.width > 0 && r.height > 0) return r;
  }
  const rects: DOMRect[] = [];
  for (const el of root.querySelectorAll('[data-enemy-uid]')) {
    if (el instanceof HTMLElement) {
      const r = findEnemyStageEl(el).getBoundingClientRect();
      if (r.width > 0 && r.height > 0) rects.push(r);
    }
  }
  if (!rects.length) {
    for (const r of before.enemies.values()) {
      if (r.width > 0 && r.height > 0) rects.push(r);
    }
  }
  if (rects.length) {
    const left = Math.min(...rects.map((r) => r.left));
    const top = Math.min(...rects.map((r) => r.top));
    const right = Math.max(...rects.map((r) => r.right));
    const bottom = Math.max(...rects.map((r) => r.bottom));
    return new DOMRect(left, top, right - left, bottom - top);
  }
  return new DOMRect(window.innerWidth * 0.28, window.innerHeight * 0.16, window.innerWidth * 0.44, window.innerHeight * 0.36);
}

function getPileRect(root: ParentNode, before: CombatRectSnapshot, pile: 'draw' | 'discard' | 'exhaust' | 'power'): DOMRect {
  if (pile === 'power') {
    const shrineEl = root.querySelector('.shrine-main-card, [data-pile="powers"], [data-player-hud]');
    if (shrineEl instanceof HTMLElement) {
      const r = shrineEl.getBoundingClientRect();
      if (r.width > 0 && r.height > 0) return r;
    }
    if (before.playerHud) return before.playerHud;
    return new DOMRect(window.innerWidth * 0.14, window.innerHeight * 0.28, 80, 80);
  }
  const el = root.querySelector(`[data-pile="${pile}"]`);
  if (el instanceof HTMLElement) {
    const r = el.getBoundingClientRect();
    if (r.width > 0 && r.height > 0) return r;
  }
  const fromSnap = pile === 'draw' ? before.drawPile : pile === 'discard' ? before.discardPile : before.exhaustPile;
  if (fromSnap) return fromSnap;
  const x = pile === 'draw' ? window.innerWidth * 0.1 : window.innerWidth * 0.88;
  return new DOMRect(x, window.innerHeight * 0.84, 60, 80);
}

function getShrineTarget(root: ParentNode, before: CombatRectSnapshot): { el: HTMLElement | null; rect: DOMRect } {
  const shrineEl = root.querySelector('.shrine-main-card');
  if (shrineEl instanceof HTMLElement) {
    const r = shrineEl.getBoundingClientRect();
    if (r.width > 0 && r.height > 0) return { el: shrineEl, rect: r };
  }
  const fallback = root.querySelector('[data-pile="powers"], [data-player-hud]');
  if (fallback instanceof HTMLElement) {
    const r = fallback.getBoundingClientRect();
    if (r.width > 0 && r.height > 0) return { el: fallback, rect: r };
  }
  return {
    el: null,
    rect: before.playerHud ?? new DOMRect(window.innerWidth * 0.08, window.innerHeight * 0.22, 180, 120),
  };
}

function getStardustTarget(root: ParentNode): { el: HTMLElement | null; rect: DOMRect } {
  const el = root.querySelector('.ephem-stardust');
  if (el instanceof HTMLElement) {
    const r = el.getBoundingClientRect();
    if (r.width > 0 && r.height > 0) return { el, rect: r };
  }
  return { el: null, rect: new DOMRect(window.innerWidth * 0.68, 16, 92, 24) };
}

function getPlayerHudEl(root: ParentNode): HTMLElement | null {
  const el = root.querySelector('[data-player-hud]');
  return el instanceof HTMLElement ? el : null;
}

function getHudRectOrFallback(root: ParentNode, before: CombatRectSnapshot): DOMRect {
  const hudEl = getPlayerHudEl(root);
  if (hudEl) {
    const r = hudEl.getBoundingClientRect();
    if (r.width > 0 && r.height > 0) return r;
  }
  return before.playerHud ?? new DOMRect(40, window.innerHeight * 0.55, 220, 96);
}

function getPlayerActorEl(root: ParentNode, role: 'fool' | 'main' | `comp-${number}` = 'fool'): HTMLElement | null {
  const el = root.querySelector(`[data-player-actor="${role}"]`);
  return el instanceof HTMLElement ? el : null;
}

function getActorRectOrFallback(root: ParentNode, before: CombatRectSnapshot, role: 'fool' | 'main'): DOMRect {
  const actorEl = getPlayerActorEl(root, role);
  if (actorEl) {
    const r = actorEl.getBoundingClientRect();
    if (r.width > 0 && r.height > 0) return r;
  }
  if (role === 'fool') {
    if (before.playerActor && before.playerActor.width > 0) return before.playerActor;
    return getHudRectOrFallback(root, before);
  }
  if (before.mainSpirit && before.mainSpirit.width > 0) return before.mainSpirit;
  return getShrineTarget(root, before).rect;
}

function spawnFoolFxOverlay(
  root: ParentNode,
  before: CombatRectSnapshot,
): { el: HTMLElement; actorEl: HTMLElement | null; rect: DOMRect; cleanup: () => void } {
  ensureVfxStyles();
  const actorEl = getPlayerActorEl(root, 'fool');
  const rect = getActorRectOrFallback(root, before, 'fool');
  const overlay = createOverlayForRect(rect);
  return { el: overlay, actorEl, rect, cleanup: () => overlay.remove() };
}

function ensureAimSvg(): SVGSVGElement {
  ensureVfxStyles();
  const existing = document.getElementById('combat-aim-svg');
  if (existing instanceof SVGSVGElement) {
    if (!existing.isConnected) document.body.appendChild(existing);
    return existing;
  }
  const svg = createSvgEl('svg', {
    id: 'combat-aim-svg',
    'aria-hidden': 'true',
  });
  document.body.appendChild(svg);
  return svg;
}

function clearAimSvg(): void {
  const existing = document.getElementById('combat-aim-svg');
  if (existing) {
    existing.replaceChildren();
    aimSvgRefs = null;
  }
}

function clearTargetedEnemies(doc: Document): void {
  doc.querySelectorAll('[data-enemy-uid].is-targeted').forEach((el) => {
    el.classList.remove('is-targeted');
  });
}

let aimSvgRefs: {
  svg: SVGSVGElement;
  markerPath: SVGPathElement;
  glowPath: SVGPathElement;
  corePath: SVGPathElement;
  reticleWrap: SVGGElement;
  outerCircle: SVGCircleElement;
  crossPath: SVGPathElement;
  centerDot: SVGCircleElement;
} | null = null;

function drawAimBezier(
  x1: number,
  y1: number,
  x2: number,
  y2: number,
  locked: boolean,
  suit: Suit,
): void {
  const svg = ensureAimSvg();
  const cx = (x1 + x2) / 2 + (x1 < x2 ? -36 : 36);
  const cy = Math.min(y1, y2) - Math.max(92, Math.abs(x2 - x1) * 0.22);
  const d = `M ${x1.toFixed(1)} ${y1.toFixed(1)} Q ${cx.toFixed(1)} ${cy.toFixed(1)} ${x2.toFixed(1)} ${y2.toFixed(1)}`;
  const color = locked ? BRASS_BRIGHT : SUIT_COLOR[suit] ?? BRASS_DIM;
  const glowColor = locked ? 'rgba(242, 213, 144, 0.34)' : `color-mix(in oklab, ${color} 30%, transparent)`;

  if (!aimSvgRefs || aimSvgRefs.svg !== svg || svg.childElementCount === 0) {
    const defs = createSvgEl('defs');
    const marker = createSvgEl('marker', {
      id: 'vfx-aim-arrowhead',
      markerWidth: 12,
      markerHeight: 12,
      refX: 7,
      refY: 6,
      orient: 'auto',
    });
    const markerPath = createSvgEl('path', { d: 'M 1 1 L 10 6 L 1 11 L 3.8 6 Z', fill: color });
    marker.appendChild(markerPath);
    defs.appendChild(marker);

    const glowPath = createSvgEl('path', { class: 'vfx-aim-glow' });
    const corePath = createSvgEl('path', {
      class: 'vfx-aim-core',
      'marker-end': 'url(#vfx-aim-arrowhead)',
    });

    const reticleWrap = createSvgEl('g');
    const spinner = createSvgEl('g', { class: 'vfx-reticle-spin' });
    const outerCircle = createSvgEl('circle', {
      fill: 'none',
      'stroke-dasharray': '5 5',
    });
    const crossPath = createSvgEl('path', {
      'stroke-width': 1.8,
      'stroke-linecap': 'round',
    });
    spinner.append(outerCircle, crossPath);
    const centerDot = createSvgEl('circle', { opacity: '0.95' });
    reticleWrap.append(spinner, centerDot);

    svg.replaceChildren(defs, glowPath, corePath, reticleWrap);
    aimSvgRefs = { svg, markerPath, glowPath, corePath, reticleWrap, outerCircle, crossPath, centerDot };
  }

  const refs = aimSvgRefs;
  refs.markerPath.setAttribute('fill', color);
  refs.glowPath.setAttribute('d', d);
  refs.glowPath.style.stroke = glowColor;
  refs.corePath.setAttribute('d', d);
  refs.corePath.style.stroke = color;
  refs.reticleWrap.setAttribute('transform', `translate(${x2.toFixed(1)} ${y2.toFixed(1)})`);
  refs.outerCircle.setAttribute('r', String(locked ? 24 : 18));
  refs.outerCircle.setAttribute('stroke', color);
  refs.outerCircle.setAttribute('stroke-width', String(locked ? 1.7 : 1.4));
  refs.outerCircle.setAttribute('opacity', locked ? '0.94' : '0.72');
  refs.crossPath.setAttribute(
    'd',
    locked ? 'M0 -30 V-18 M0 18 V30 M-30 0 H-18 M18 0 H30' : 'M0 -23 V-14 M0 14 V23 M-23 0 H-14 M14 0 H23',
  );
  refs.crossPath.setAttribute('stroke', color);
  refs.crossPath.setAttribute('opacity', locked ? '0.96' : '0.75');
  refs.centerDot.setAttribute('r', String(locked ? 5 : 3.8));
  refs.centerDot.setAttribute('fill', color);
}

function buildCachedEnemies(doc: Document): CachedEnemyHitbox[] {
  const result: CachedEnemyHitbox[] = [];
  for (const node of doc.querySelectorAll('[data-enemy-uid]:not(.dead)')) {
    if (!(node instanceof HTMLElement)) continue;
    const uid = Number(node.getAttribute('data-enemy-uid'));
    if (!Number.isFinite(uid)) continue;
    const hitRect = node.getBoundingClientRect();
    if (hitRect.width === 0 && hitRect.height === 0) continue;
    const stageRect = findEnemyStageEl(node).getBoundingClientRect();
    const center = rectCenter(stageRect.width > 0 ? stageRect : hitRect);
    result.push({ uid, el: node, hitRect, centerX: center.x, centerY: center.y });
  }
  return result;
}

function hitTestCachedEnemies(enemies: CachedEnemyHitbox[], x: number, y: number, pad = 24): CachedEnemyHitbox | null {
  let best: { enemy: CachedEnemyHitbox; dist: number } | null = null;
  for (const enemy of enemies) {
    const r = enemy.hitRect;
    if (x >= r.left - pad && x <= r.right + pad && y >= r.top - pad && y <= r.bottom + pad) {
      const c = rectCenter(r);
      const dist = Math.hypot(x - c.x, y - c.y);
      if (!best || dist < best.dist) {
        best = { enemy, dist };
      }
    }
  }
  return best ? best.enemy : null;
}

function getCenterTablePoint(doc: Document): { x: number; y: number } {
  const stage = doc.querySelector('.enemies-arena, .enemies, .center');
  if (stage instanceof HTMLElement) {
    const r = stage.getBoundingClientRect();
    if (r.width > 0 && r.height > 0) {
      return { x: r.left + r.width / 2, y: r.top + r.height * 0.45 };
    }
  }
  return { x: window.innerWidth * 0.5, y: window.innerHeight * 0.42 };
}

function createOverlayForRect(rect: DOMRect, extraClass = ''): HTMLDivElement {
  const stage = ensureVfxStage();
  const box = document.createElement('div');
  box.className = `vfx-fx-overlay vfx-transient ${extraClass}`.trim();
  box.style.left = `${rect.left}px`;
  box.style.top = `${rect.top}px`;
  box.style.width = `${rect.width}px`;
  box.style.height = `${rect.height}px`;
  stage.appendChild(box);
  return box;
}

function spawnEnemyFxMount(root: ParentNode, before: CombatRectSnapshot, enemyUid: number): {
  mount: HTMLElement;
  cleanup: () => void;
  stageEl: HTMLElement | null;
  stageRect: DOMRect;
} {
  ensureVfxStyles();
  const enemyEl = findEnemyEl(root, enemyUid);
  if (enemyEl) {
    const stageEl = findEnemyStageEl(enemyEl);
    const stageRect = stageEl.getBoundingClientRect();
    const resolvedRect = stageRect.width > 0 && stageRect.height > 0 ? stageRect : enemyEl.getBoundingClientRect();
    if (resolvedRect.width > 0 && resolvedRect.height > 0) {
      const overlay = createOverlayForRect(resolvedRect);
      return { mount: overlay, cleanup: () => overlay.remove(), stageEl, stageRect: resolvedRect };
    }
  }
  const snapRect = before.enemies.get(enemyUid) ?? new DOMRect(window.innerWidth * 0.5 - 100, window.innerHeight * 0.35, 200, 180);
  const overlay = createOverlayForRect(snapRect);
  return { mount: overlay, cleanup: () => overlay.remove(), stageEl: null, stageRect: snapRect };
}

function spawnFloatingPopup(
  mount: HTMLElement,
  text: string,
  cls: string,
  offsetX = 0,
  offsetY = 0,
  duration = 560,
): Promise<void> {
  const reduced = isReducedMotion();
  const isCrit = cls.includes('is-crit');
  const el = document.createElement('div');
  el.className = `vfx-dmg-popup vfx-transient ${cls}`.trim();
  el.textContent = text;
  if (offsetX !== 0) el.style.left = `calc(50% + ${offsetX}px)`;
  if (offsetY !== 0) el.style.top = `calc(30% + ${offsetY}px)`;
  mount.appendChild(el);

  const keyframes = reduced
    ? [{ opacity: 0 }, { opacity: 1, offset: 0.25 }, { opacity: 0 }]
    : isCrit
      ? [
          { transform: 'translate(-50%, 10px) scale(0.74)', opacity: 0 },
          { transform: 'translate(-50%, -18px) scale(1.32)', opacity: 1, offset: 0.24 },
          { transform: 'translate(-50%, -24px) scale(1.12)', opacity: 1, offset: 0.48 },
          { transform: 'translate(-50%, -44px) scale(1.0)', opacity: 0 },
        ]
      : [
          { transform: 'translate(-50%, 8px) scale(0.8)', opacity: 0 },
          { transform: 'translate(-50%, -12px) scale(1.12)', opacity: 1, offset: 0.25 },
          { transform: 'translate(-50%, -38px) scale(0.98)', opacity: 0 },
        ];

  const anim = trackAnim(
    el.animate(keyframes, {
      duration: reduced ? 155 : duration,
      easing: 'cubic-bezier(0.22, 1, 0.36, 1)',
      fill: 'forwards',
    }),
  );
  return finishAnimSafe(anim).then(() => {
    el.remove();
  });
}

function buildFlyingCardEl(
  ev: Extract<CombatEvent, { kind: 'card_play' }>,
  snap: { rect: DOMRect; cloneHtml?: string; width?: number; height?: number },
): { el: HTMLElement; startCenter: { x: number; y: number }; startScale: number } {
  ensureVfxStyles();
  const startCenter = rectCenter(snap.rect);
  let el: HTMLElement | null = null;
  if (snap.cloneHtml) {
    const tpl = document.createElement('template');
    tpl.innerHTML = snap.cloneHtml.trim();
    const first = tpl.content.firstElementChild;
    if (first instanceof HTMLElement) {
      el = first;
      el.removeAttribute('id');
      el.removeAttribute('tabindex');
      el.removeAttribute('aria-describedby');
      el.querySelectorAll('[id]').forEach((child) => child.removeAttribute('id'));
      el.classList.remove('in-hand', 'is-zoom-source', 'selected', 'unplayable', 'is-forbidden', 'is-tilting');
      el.style.transform = '';
      el.style.opacity = '1';
      el.style.transition = 'none';
    }
  }
  if (!el) {
    el = document.createElement('div');
    el.className = 'vfx-flying-card-fallback';
    el.style.borderColor = SUIT_COLOR[ev.suit] ?? BRASS_BRIGHT;
    const title = document.createElement('div');
    title.textContent = ev.name;
    const sub = document.createElement('div');
    sub.style.fontSize = '11px';
    sub.style.color = SUIT_COLOR[ev.suit] ?? BRASS_DIM;
    sub.textContent = SUIT_NAME[ev.suit];
    el.append(title, sub);
  }
  const w = snap.width || (snap.cloneHtml ? 150 : snap.rect.width) || 150;
  const h = snap.height || (snap.cloneHtml ? 214 : snap.rect.height) || 214;
  const startScale = snap.rect.height > 0 ? Math.max(0.75, Math.min(1.12, snap.rect.height / h)) : 1;

  el.classList.add('vfx-flying-card', 'vfx-transient');
  el.style.position = 'fixed';
  el.style.left = `${(startCenter.x - w / 2).toFixed(1)}px`;
  el.style.top = `${(startCenter.y - h / 2).toFixed(1)}px`;
  el.style.width = `${w}px`;
  el.style.height = `${h}px`;
  el.style.margin = '0';
  el.style.zIndex = '90';
  el.style.pointerEvents = 'none';
  ensureVfxStage().appendChild(el);
  return { el, startCenter, startScale };
}

function createStarPolygon(cx: number, cy: number, r: number, fill: string, opacity = '1'): SVGPolygonElement {
  const inner = r * 0.28;
  return createSvgEl('polygon', {
    points: `${cx},${cy - r} ${cx + inner},${cy - inner} ${cx + r},${cy} ${cx + inner},${cy + inner} ${cx},${cy + r} ${cx - inner},${cy + inner} ${cx - r},${cy} ${cx - inner},${cy - inner}`,
    fill,
    opacity,
  });
}

async function playTurnBanner(ev: Extract<CombatEvent, { kind: 'turn_banner' }>, epoch: number): Promise<void> {
  ensureVfxStyles();
  sfx.playTurnStart(ev.side);
  document.getElementById('vfx-turn-banner')?.remove();

  const banner = document.createElement('div');
  banner.id = 'vfx-turn-banner';
  if (ev.side === 'enemy') banner.className = 'is-enemy';

  const title = document.createElement('div');
  title.className = 'vfx-turn-title';
  title.textContent = ev.side === 'player' ? `第 ${ev.turn} 回合 · 你的回合` : '逆位敌方回合';
  banner.appendChild(title);

  if (ev.subtitle) {
    const sub = document.createElement('div');
    sub.className = 'vfx-turn-sub';
    sub.textContent = ev.subtitle;
    banner.appendChild(sub);
  }
  ensureVfxStage().appendChild(banner);

  const reduced = isReducedMotion();
  const animIn = trackAnim(
    banner.animate(
      reduced
        ? [{ opacity: 0 }, { opacity: 1 }]
        : [
            { transform: 'translate(-50%, -50%) scaleX(0.86)', opacity: 0 },
            { transform: 'translate(-50%, -50%) scaleX(1)', opacity: 1 },
          ],
      { duration: reduced ? 65 : 130, easing: 'cubic-bezier(0.22, 1, 0.36, 1)', fill: 'forwards' },
    ),
  );
  await finishAnimSafe(animIn);
  if (epoch !== vfxEpoch) {
    banner.remove();
    return;
  }

  await waitMs(reduced ? 35 : 160, epoch);
  if (epoch !== vfxEpoch) {
    banner.remove();
    return;
  }

  const animOut = trackAnim(
    banner.animate(
      reduced
        ? [{ opacity: 1 }, { opacity: 0 }]
        : [
            { transform: 'translate(-50%, -50%) scale(1)', opacity: 1 },
            { transform: 'translate(-50%, -62%) scale(0.98)', opacity: 0 },
          ],
      { duration: reduced ? 60 : 110, easing: 'ease-in', fill: 'forwards' },
    ),
  );
  await finishAnimSafe(animOut);
  banner.remove();
}

async function playReshuffle(before: CombatRectSnapshot, root: ParentNode, epoch: number): Promise<void> {
  ensureVfxStyles();
  const fromRect = getPileRect(root, before, 'discard');
  const toRect = getPileRect(root, before, 'draw');
  const fromCenter = rectCenter(fromRect);
  const toCenter = rectCenter(toRect);
  const reduced = isReducedMotion();

  if (reduced) {
    const drawEl = root.querySelector('[data-pile="draw"]');
    if (drawEl instanceof HTMLElement) {
      const pulse = trackAnim(
        drawEl.animate([{ opacity: 0.6 }, { opacity: 1 }], { duration: 140, easing: 'ease-out' }),
      );
      await finishAnimSafe(pulse);
    }
    return;
  }

  const dx = toCenter.x - fromCenter.x;
  const dy = toCenter.y - fromCenter.y;
  const flights = [0, 1, 2].map((idx) => {
    const ghost = document.createElement('div');
    ghost.className = 'vfx-card-back-ghost vfx-transient';
    ghost.style.left = `${fromCenter.x - 21}px`;
    ghost.style.top = `${fromCenter.y - 30}px`;
    const diamond = createSvgEl('svg', { viewBox: '0 0 24 32', width: 22, height: 30, 'aria-hidden': 'true' });
    diamond.appendChild(createSvgEl('polygon', { points: '12,3 20,16 12,29 4,16', fill: 'none', stroke: BRASS_BRIGHT, 'stroke-width': 1.4 }));
    diamond.appendChild(createSvgEl('circle', { cx: 12, cy: 16, r: 2.2, fill: BRASS_BRIGHT }));
    ghost.appendChild(diamond);
    ensureVfxStage().appendChild(ghost);

    const arcLift = -55 - idx * 14;
    const anim = trackAnim(
      ghost.animate(
        [
          { transform: 'translate(0px, 0px) rotate(-14deg) scale(0.85)', opacity: 0.9 },
          { transform: `translate(${(dx * 0.5).toFixed(1)}px, ${(dy * 0.5 + arcLift).toFixed(1)}px) rotate(6deg) scale(1)`, opacity: 1, offset: 0.5 },
          { transform: `translate(${dx.toFixed(1)}px, ${dy.toFixed(1)}px) rotate(16deg) scale(0.76)`, opacity: 0.15 },
        ],
        { duration: 260, delay: idx * 55, easing: 'cubic-bezier(0.22, 1, 0.36, 1)', fill: 'both' },
      ),
    );
    return finishAnimSafe(anim).then(() => ghost.remove());
  });

  await Promise.all(flights);
  if (epoch !== vfxEpoch) return;
}

async function playDrawBatch(
  batch: Extract<CombatEvent, { kind: 'draw_card' }>[],
  before: CombatRectSnapshot,
  root: ParentNode,
  epoch: number,
  fast = false,
): Promise<void> {
  if (!batch.length) return;
  const audioCount = Math.min(batch.length, 6);
  for (let i = 0; i < audioCount; i += 1) {
    sfx.playCardDraw();
  }
  const drawRect = getPileRect(root, before, 'draw');
  const drawCenter = rectCenter(drawRect);
  const reduced = isReducedMotion();
  const dur = reduced ? (fast ? 70 : 110) : (fast ? 120 : 210);
  const stagger = reduced ? 10 : (fast ? 15 : 28);

  const anims: { el: HTMLElement; anim: Animation }[] = [];
  const waits: Promise<void>[] = [];

  batch.forEach((ev, idx) => {
    const cardEl = root.querySelector(`[data-card-uid="${ev.uid}"]`);
    if (!(cardEl instanceof HTMLElement)) return;
    const r = cardEl.getBoundingClientRect();
    if (r.width === 0 && r.height === 0) return;

    const endTransform = window.getComputedStyle(cardEl).transform;
    const endT = endTransform && endTransform !== 'none' ? endTransform : 'translate3d(0px, 0px, 0px)';

    if (reduced) {
      const anim = trackAnim(
        cardEl.animate(
          [{ opacity: 0 }, { opacity: 1 }],
          { duration: dur, delay: idx * stagger, easing: 'ease-out', fill: 'both' },
        ),
      );
      drawAnimMap.set(cardEl, anim);
      anims.push({ el: cardEl, anim });
      waits.push(finishAnimSafe(anim));
      return;
    }

    const cardCenter = rectCenter(r);
    const dx = drawCenter.x - cardCenter.x;
    const dy = drawCenter.y - cardCenter.y;
    const anim = trackAnim(
      cardEl.animate(
        [
          { transform: `translate(${dx.toFixed(1)}px, ${dy.toFixed(1)}px) rotate(-24deg) scale(0.32)`, opacity: 0 },
          { transform: `translate(${(dx * 0.48).toFixed(1)}px, ${(dy * 0.45 - 110).toFixed(1)}px) rotate(-8deg) scale(0.76)`, opacity: 1, offset: 0.46 },
          { transform: endT, opacity: 1 },
        ],
        { duration: dur, delay: idx * stagger, easing: 'cubic-bezier(0.22, 1, 0.36, 1)', fill: 'both' },
      ),
    );
    drawAnimMap.set(cardEl, anim);
    anims.push({ el: cardEl, anim });
    waits.push(finishAnimSafe(anim));
  });

  await Promise.all(waits);
  for (const { el, anim } of anims) {
    if (drawAnimMap.get(el) === anim) drawAnimMap.delete(el);
    cancelAnimSafe(anim);
  }
  if (epoch !== vfxEpoch) return;
}

async function playStarSoulCutIn(ev: Extract<CombatEvent, { kind: 'card_play' }>, epoch: number): Promise<void> {
  ensureVfxStyles();
  document.getElementById('vfx-cutin-layer')?.remove();

  const suitColor = SUIT_COLOR[ev.suit] ?? BRASS_BRIGHT;
  const layer = document.createElement('div');
  layer.id = 'vfx-cutin-layer';
  layer.style.setProperty('--vfx-suit', suitColor);

  const scrim = document.createElement('div');
  scrim.className = 'vfx-cutin-scrim';

  const ribbon = document.createElement('div');
  ribbon.className = 'vfx-cutin-ribbon';
  const innerRule = document.createElement('div');
  innerRule.className = 'vfx-cutin-inner-rule';

  const portraitBox = document.createElement('div');
  portraitBox.className = 'vfx-cutin-portrait';
  const img = document.createElement('img');
  img.alt = ev.name;
  img.src = ev.owner ? resolveCharAvatarArt(ev.owner) : `./assets/cards/${ev.id}.webp`;
  img.addEventListener('error', () => {
    const fallback = `./assets/cards/${ev.id}.webp`;
    if (!img.src.endsWith(fallback.slice(1))) {
      img.src = fallback;
    } else {
      portraitBox.style.display = 'none';
    }
  }, { once: true });
  portraitBox.appendChild(img);

  const copy = document.createElement('div');
  copy.className = 'vfx-cutin-copy';
  const kicker = document.createElement('div');
  kicker.className = 'vfx-cutin-kicker';
  kicker.textContent = ev.owner ? '星魂共鸣' : '传说奥义';
  const title = document.createElement('div');
  title.className = 'vfx-cutin-title';
  title.textContent = ev.name;
  copy.append(kicker, title);

  const motes = createSvgEl('svg', {
    class: 'vfx-cutin-motes',
    viewBox: '0 0 1120 186',
    preserveAspectRatio: 'none',
    'aria-hidden': 'true',
  });
  const starPts = [
    { x: 360, y: 34, r: 9 },
    { x: 520, y: 146, r: 7 },
    { x: 710, y: 42, r: 10 },
    { x: 860, y: 132, r: 8 },
    { x: 990, y: 58, r: 11 },
  ];
  for (const p of starPts) {
    motes.appendChild(createStarPolygon(p.x, p.y, p.r, suitColor, '0.72'));
  }

  ribbon.append(innerRule, motes, portraitBox, copy);
  layer.append(scrim, ribbon);
  ensureVfxStage().appendChild(layer);

  const reduced = isReducedMotion();
  if (reduced) {
    const anim = trackAnim(
      layer.animate([{ opacity: 0 }, { opacity: 1, offset: 0.25 }, { opacity: 1, offset: 0.75 }, { opacity: 0 }], {
        duration: 155,
        easing: 'ease-out',
        fill: 'forwards',
      }),
    );
    await finishAnimSafe(anim);
    layer.remove();
    return;
  }

  const inAnim = trackAnim(
    ribbon.animate(
      [
        { transform: 'skewX(-11deg) translateX(-72px)', opacity: 0 },
        { transform: 'skewX(-11deg) translateX(0px)', opacity: 1 },
      ],
      { duration: 150, easing: 'cubic-bezier(0.16, 1, 0.3, 1)', fill: 'forwards' },
    ),
  );
  trackAnim(scrim.animate([{ opacity: 0 }, { opacity: 1 }], { duration: 130, fill: 'forwards' }));
  await finishAnimSafe(inAnim);
  if (epoch !== vfxEpoch) {
    layer.remove();
    return;
  }

  await waitMs(220, epoch);
  if (epoch !== vfxEpoch) {
    layer.remove();
    return;
  }

  const outAnim = trackAnim(
    layer.animate([{ opacity: 1 }, { opacity: 0 }], { duration: 140, easing: 'ease-in', fill: 'forwards' }),
  );
  await finishAnimSafe(outAnim);
  layer.remove();
}

function spawnShrinePowerPillar(
  shrine: { el: HTMLElement | null; rect: DOMRect },
  suit: Suit,
  reduced: boolean,
): Promise<void> {
  ensureVfxStyles();
  const pal = SUIT_VFX[suit] ?? SUIT_VFX.none;
  const tasks: Promise<void>[] = [];

  if (shrine.el) {
    tasks.push(
      finishAnimSafe(
        trackAnim(
          shrine.el.animate(
            reduced
              ? [{ opacity: 0.65 }, { opacity: 1 }]
              : [
                  { transform: 'scale(1)' },
                  { transform: 'scale(1.045)', offset: 0.38 },
                  { transform: 'scale(1)' },
                ],
            { duration: reduced ? 150 : 380, easing: 'cubic-bezier(0.22, 1, 0.36, 1)' },
          ),
        ),
      ),
    );
  }

  const aura = document.createElement('div');
  aura.className = 'vfx-shrine-aura vfx-transient';
  aura.style.left = `${shrine.rect.left - 6}px`;
  aura.style.top = `${shrine.rect.top - 6}px`;
  aura.style.width = `${shrine.rect.width + 12}px`;
  aura.style.height = `${shrine.rect.height + 12}px`;
  aura.style.border = `2px solid ${pal.primary}`;
  aura.style.boxShadow = `inset 0 0 22px ${pal.glow}, 0 0 20px ${pal.glow}`;
  ensureVfxStage().appendChild(aura);
  tasks.push(
    finishAnimSafe(
      trackAnim(
        aura.animate(
          reduced
            ? [{ opacity: 0 }, { opacity: 0.9, offset: 0.3 }, { opacity: 0 }]
            : [
                { transform: 'scale(0.92)', opacity: 0 },
                { transform: 'scale(1.04)', opacity: 0.95, offset: 0.32 },
                { transform: 'scale(1.1)', opacity: 0 },
              ],
          { duration: reduced ? 150 : 400, easing: 'ease-out', fill: 'forwards' },
        ),
      ),
    ).then(() => aura.remove()),
  );

  if (!reduced) {
    const sc = rectCenter(shrine.rect);
    const pillarW = Math.max(120, shrine.rect.width * 0.95);
    const pillarH = Math.max(210, shrine.rect.height + 110);
    const pillarSvg = createSvgEl('svg', {
      class: 'vfx-power-pillar vfx-transient',
      viewBox: '0 0 140 240',
      width: pillarW,
      height: pillarH,
      'aria-hidden': 'true',
    });
    pillarSvg.style.left = `${(sc.x - pillarW / 2).toFixed(1)}px`;
    pillarSvg.style.top = `${(shrine.rect.bottom - pillarH + 14).toFixed(1)}px`;

    const defs = createSvgEl('defs');
    const gradId = `vfx-pillar-grad-${++svgIdSeq}`;
    const grad = createSvgEl('linearGradient', { id: gradId, x1: '0', y1: '1', x2: '0', y2: '0' });
    grad.appendChild(createSvgEl('stop', { offset: '0%', 'stop-color': pal.primary, 'stop-opacity': '0.05' }));
    grad.appendChild(createSvgEl('stop', { offset: '28%', 'stop-color': pal.primary, 'stop-opacity': '0.68' }));
    grad.appendChild(createSvgEl('stop', { offset: '68%', 'stop-color': pal.bright, 'stop-opacity': '0.52' }));
    grad.appendChild(createSvgEl('stop', { offset: '100%', 'stop-color': pal.core, 'stop-opacity': '0' }));
    defs.appendChild(grad);
    pillarSvg.appendChild(defs);

    pillarSvg.appendChild(
      createSvgEl('polygon', {
        points: '34,234 52,16 88,16 106,234',
        fill: `url(#${gradId})`,
      }),
    );
    pillarSvg.appendChild(
      createSvgEl('polygon', {
        points: '58,234 65,20 75,20 82,234',
        fill: pal.core,
        opacity: '0.55',
      }),
    );
    const sparkleCoords = [
      { x: 46, y: 175, r: 5 },
      { x: 92, y: 150, r: 6 },
      { x: 56, y: 112, r: 4.5 },
      { x: 84, y: 84, r: 5.5 },
      { x: 70, y: 52, r: 6.5 },
    ];
    for (const sp of sparkleCoords) {
      pillarSvg.appendChild(createStarPolygon(sp.x, sp.y, sp.r, pal.bright, '0.9'));
    }
    ensureVfxStage().appendChild(pillarSvg);

    tasks.push(
      finishAnimSafe(
        trackAnim(
          pillarSvg.animate(
            [
              { transform: 'scaleX(1.28) scaleY(0.24)', opacity: 0 },
              { transform: 'scaleX(0.95) scaleY(1.12)', opacity: 0.96, offset: 0.36 },
              { transform: 'scaleX(0.35) scaleY(1.3)', opacity: 0 },
            ],
            { duration: 380, easing: 'cubic-bezier(0.22, 1, 0.36, 1)', fill: 'forwards' },
          ),
        ),
      ).then(() => pillarSvg.remove()),
    );

    // Expanding star ring around the shrine / spirit
    const ringSize = Math.max(150, Math.min(240, Math.max(shrine.rect.width, shrine.rect.height) * 1.45));
    const starRing = createSvgEl('svg', {
      class: 'vfx-power-pillar vfx-transient',
      viewBox: '0 0 160 160',
      width: ringSize,
      height: ringSize,
      'aria-hidden': 'true',
    });
    starRing.style.left = `${(sc.x - ringSize / 2).toFixed(1)}px`;
    starRing.style.top = `${(sc.y - ringSize / 2).toFixed(1)}px`;
    starRing.style.transformOrigin = '50% 50%';
    starRing.appendChild(
      createSvgEl('circle', {
        cx: 80,
        cy: 80,
        r: 56,
        fill: 'none',
        stroke: pal.primary,
        'stroke-width': 2.6,
      }),
    );
    starRing.appendChild(
      createSvgEl('polygon', {
        points: '80,14 96,64 146,80 96,96 80,146 64,96 14,80 64,64',
        fill: 'none',
        stroke: BRASS_BRIGHT,
        'stroke-width': 1.6,
        opacity: '0.9',
      }),
    );
    ensureVfxStage().appendChild(starRing);
    tasks.push(
      finishAnimSafe(
        trackAnim(
          starRing.animate(
            [
              { transform: 'scale(0.38) rotate(0deg)', opacity: 0.95 },
              { transform: 'scale(1.34) rotate(36deg)', opacity: 0 },
            ],
            { duration: 420, easing: 'cubic-bezier(0.16, 1, 0.3, 1)', fill: 'forwards' },
          ),
        ),
      ).then(() => starRing.remove()),
    );
  }

  return Promise.all(tasks).then(() => undefined);
}

function spawnExhaustSparks(
  originCenter: { x: number; y: number },
  exhaustCenter: { x: number; y: number },
  root: ParentNode,
): Promise<void> {
  ensureVfxStyles();
  const sparkCount = 7;
  const tasks: Promise<void>[] = [];
  const dxBase = exhaustCenter.x - originCenter.x;
  const dyBase = exhaustCenter.y - originCenter.y;

  for (let i = 0; i < sparkCount; i += 1) {
    const spark = createSvgEl('svg', {
      class: 'vfx-ash-spark vfx-transient',
      viewBox: '0 0 16 16',
      width: 14,
      height: 14,
      'aria-hidden': 'true',
    });
    const ox = (i - 3) * 14 + (i % 2 === 0 ? -6 : 8);
    const oy = ((i % 3) - 1) * 16;
    spark.style.left = `${(originCenter.x + ox - 7).toFixed(1)}px`;
    spark.style.top = `${(originCenter.y + oy - 7).toFixed(1)}px`;

    const isEmber = i % 3 !== 2;
    const color = isEmber ? (i % 2 === 0 ? '#ff934f' : '#ffd27d') : '#8f7566';
    spark.appendChild(
      isEmber
        ? createSvgEl('polygon', { points: '8,1 13,8 8,15 3,8', fill: color })
        : createSvgEl('circle', { cx: 8, cy: 8, r: 3.6, fill: color }),
    );
    ensureVfxStage().appendChild(spark);

    const tx = dxBase - ox + (i % 2 === 0 ? -6 : 6);
    const ty = dyBase - oy;
    const midX = tx * 0.42 + (i - 3) * 10;
    const midY = Math.min(-34, ty * 0.35 - 44 - (i % 3) * 12);

    const anim = trackAnim(
      spark.animate(
        [
          { transform: 'translate(0px, 0px) rotate(0deg) scale(0.55)', opacity: 0 },
          { transform: `translate(${(midX * 0.45).toFixed(1)}px, ${(-28 - i * 4).toFixed(1)}px) rotate(${(i % 2 ? 40 : -40)}deg) scale(1.15)`, opacity: 1, offset: 0.25 },
          { transform: `translate(${midX.toFixed(1)}px, ${midY.toFixed(1)}px) rotate(${(i % 2 ? 120 : -110)}deg) scale(0.95)`, opacity: 0.92, offset: 0.56 },
          { transform: `translate(${tx.toFixed(1)}px, ${ty.toFixed(1)}px) rotate(${(i % 2 ? 210 : -190)}deg) scale(0.25)`, opacity: 0 },
        ],
        {
          duration: 360 + (i % 3) * 35,
          delay: i * 24,
          easing: 'cubic-bezier(0.22, 1, 0.36, 1)',
          fill: 'both',
        },
      ),
    );
    tasks.push(finishAnimSafe(anim).then(() => spark.remove()));
  }

  const exhaustEl = root.querySelector('[data-pile="exhaust"]');
  const arrivalPulse = Promise.all(tasks).then(() => {
    if (exhaustEl instanceof HTMLElement) {
      return pulseSingleTarget(exhaustEl);
    }
    return undefined;
  });
  return arrivalPulse;
}

function spawnHexWardOverlay(
  overlay: HTMLElement,
  reduced: boolean,
  withShimmer = true,
): Promise<void> {
  const tasks: Promise<void>[] = [];

  const ripple = document.createElement('div');
  ripple.className = 'vfx-shield-ripple shield-ripple vfx-transient';
  overlay.appendChild(ripple);
  tasks.push(
    finishAnimSafe(
      trackAnim(
        ripple.animate(
          reduced ? [{ opacity: 0.7 }, { opacity: 0 }] : [{ transform: 'scale(0.95)', opacity: 0.85 }, { transform: 'scale(1.12)', opacity: 0 }],
          { duration: reduced ? 135 : 320, easing: 'ease-out', fill: 'forwards' },
        ),
      ),
    ),
  );

  const wardSvg = createSvgEl('svg', {
    class: 'vfx-ward-svg vfx-transient',
    viewBox: '0 0 240 160',
    'aria-hidden': 'true',
  });
  const wardCenter = createSvgEl('g', { transform: 'translate(120 80)' });
  const wardGroup = createSvgEl('g');
  wardGroup.appendChild(
    createSvgEl('polygon', {
      points: '0,-68 62,-34 62,34 0,68 -62,34 -62,-34',
      fill: 'rgba(99, 216, 203, 0.12)',
      stroke: '#63d8cb',
      'stroke-width': 2.6,
    }),
  );
  wardGroup.appendChild(
    createSvgEl('circle', {
      cx: 0,
      cy: 0,
      r: 52,
      fill: 'none',
      stroke: BRASS_BRIGHT,
      'stroke-width': 1.8,
      'stroke-dasharray': '10 5',
    }),
  );
  wardCenter.appendChild(wardGroup);
  wardSvg.appendChild(wardCenter);
  overlay.appendChild(wardSvg);

  tasks.push(
    finishAnimSafe(
      trackAnim(
        wardGroup.animate(
          reduced
            ? [{ opacity: 0 }, { opacity: 0.85, offset: 0.35 }, { opacity: 0 }]
            : [
                { transform: 'scale(0.74)', opacity: 0 },
                { transform: 'scale(1.04)', opacity: 0.96, offset: 0.36 },
                { transform: 'scale(1.16)', opacity: 0 },
              ],
          { duration: reduced ? 145 : 380, easing: 'cubic-bezier(0.22, 1, 0.36, 1)', fill: 'forwards' },
        ),
      ),
    ),
  );

  if (withShimmer && !reduced) {
    const shimmerWrap = document.createElement('div');
    shimmerWrap.className = 'vfx-ward-shimmer-wrap vfx-transient';
    const shimmer = document.createElement('div');
    shimmer.className = 'vfx-ward-shimmer';
    shimmerWrap.appendChild(shimmer);
    overlay.appendChild(shimmerWrap);
    tasks.push(
      finishAnimSafe(
        trackAnim(
          shimmer.animate(
            [
              { transform: 'translateX(-140%) skewX(-16deg)', opacity: 0 },
              { transform: 'translateX(40%) skewX(-16deg)', opacity: 0.95, offset: 0.45 },
              { transform: 'translateX(260%) skewX(-16deg)', opacity: 0 },
            ],
            { duration: 340, easing: 'ease-out', fill: 'forwards' },
          ),
        ),
      ),
    );
  }

  return Promise.all(tasks).then(() => undefined);
}

function spawnKineticSlashTrail(
  fromRect: DOMRect,
  toPoint: { x: number; y: number },
  suit: Suit,
  reduced: boolean,
): Promise<void> {
  ensureVfxStyles();
  const pal = SUIT_VFX[suit] ?? SUIT_VFX.none;
  const startX = fromRect.right - fromRect.width * 0.16;
  const startY = fromRect.top + fromRect.height * 0.45;
  const dx = toPoint.x - startX;
  const dy = toPoint.y - startY;
  const dist = Math.max(80, Math.hypot(dx, dy));
  const angleDeg = (Math.atan2(dy, dx) * 180) / Math.PI;

  const trailSvg = createSvgEl('svg', {
    class: 'vfx-kinetic-trail vfx-transient',
    viewBox: '0 0 180 48',
    width: 180,
    height: 48,
    'aria-hidden': 'true',
  });
  trailSvg.style.left = `${(startX - 16).toFixed(1)}px`;
  trailSvg.style.top = `${(startY - 24).toFixed(1)}px`;
  trailSvg.style.transformOrigin = '16px 24px';

  trailSvg.appendChild(
    createSvgEl('path', {
      d: 'M 4 24 Q 88 11 174 24 Q 88 37 4 24 Z',
      fill: pal.primary,
      opacity: '0.9',
    }),
  );
  trailSvg.appendChild(
    createSvgEl('path', {
      d: 'M 20 24 Q 96 19 166 24 Q 96 29 20 24 Z',
      fill: pal.core,
    }),
  );
  trailSvg.appendChild(createStarPolygon(38, 12, 4.5, pal.bright, '0.9'));
  trailSvg.appendChild(createStarPolygon(56, 36, 4, pal.bright, '0.85'));
  ensureVfxStage().appendChild(trailSvg);

  if (reduced) {
    const rAnim = trackAnim(
      trailSvg.animate(
        [
          { transform: `rotate(${angleDeg.toFixed(1)}deg) scale(0.75)`, opacity: 0.85 },
          { transform: `rotate(${angleDeg.toFixed(1)}deg) scale(0.95)`, opacity: 0 },
        ],
        { duration: 130, easing: 'ease-out', fill: 'forwards' },
      ),
    );
    return finishAnimSafe(rAnim).then(() => trailSvg.remove());
  }

  const stretch = Math.min(1.5, Math.max(0.8, dist / 160));
  const anim = trackAnim(
    trailSvg.animate(
      [
        { transform: `translate3d(0px, 0px, 0px) rotate(${angleDeg.toFixed(1)}deg) scaleX(0.32) scaleY(0.75)`, opacity: 0.2 },
        { transform: `translate3d(${(dx * 0.46).toFixed(1)}px, ${(dy * 0.46).toFixed(1)}px, 0px) rotate(${angleDeg.toFixed(1)}deg) scaleX(${stretch.toFixed(2)}) scaleY(1.06)`, opacity: 1, offset: 0.44 },
        { transform: `translate3d(${dx.toFixed(1)}px, ${dy.toFixed(1)}px, 0px) rotate(${angleDeg.toFixed(1)}deg) scaleX(0.62) scaleY(0.58)`, opacity: 0 },
      ],
      { duration: 205, easing: 'cubic-bezier(0.16, 1, 0.3, 1)', fill: 'forwards' },
    ),
  );
  return finishAnimSafe(anim).then(() => trailSvg.remove());
}

function animateActorBraceLift(actorEl: HTMLElement | null, reduced: boolean): Promise<void> {
  if (!actorEl) return Promise.resolve();
  const anim = trackAnim(
    actorEl.animate(
      reduced
        ? [{ opacity: 0.72 }, { opacity: 1 }]
        : [
            { transform: 'translate3d(0px, 0px, 0px) scale(1)' },
            { transform: 'translate3d(0px, -10px, 0px) scale(1.04)', offset: 0.38 },
            { transform: 'translate3d(0px, 0px, 0px) scale(1)' },
          ],
      { duration: reduced ? 130 : 280, easing: 'cubic-bezier(0.22, 1, 0.36, 1)' },
    ),
  );
  return finishAnimSafe(anim).then(() => cancelAnimSafe(anim));
}

function playFoolAndSpiritAction(
  ev: Extract<CombatEvent, { kind: 'card_play' }>,
  before: CombatRectSnapshot,
  root: ParentNode,
  bgTasks: Promise<void>[],
  reduced: boolean,
): void {
  const foolEl = getPlayerActorEl(root, 'fool');
  const mainEl = getPlayerActorEl(root, 'main');
  const foolRect = getActorRectOrFallback(root, before, 'fool');
  const mainRect = getActorRectOrFallback(root, before, 'main');
  const pal = SUIT_VFX[ev.suit] ?? SUIT_VFX.none;
  const isPower = ev.cardType === 'power' || ev.dest === 'power';

  if (ev.cardType === 'attack') {
    if (foolEl) {
      const lunge = trackAnim(
        foolEl.animate(
          reduced
            ? [{ opacity: 0.74 }, { opacity: 1 }]
            : [
                { transform: 'translate3d(0px, 0px, 0px) rotate(0deg) scale(1)' },
                { transform: 'translate3d(-8px, 2px, 0px) rotate(-2.5deg) scale(0.98)', offset: 0.16 },
                { transform: 'translate3d(44px, -4px, 0px) rotate(5deg) scale(1.05)', offset: 0.44 },
                { transform: 'translate3d(0px, 0px, 0px) rotate(0deg) scale(1)' },
              ],
          { duration: reduced ? 130 : 300, easing: 'cubic-bezier(0.22, 1, 0.36, 1)' },
        ),
      );
      bgTasks.push(finishAnimSafe(lunge).then(() => cancelAnimSafe(lunge)));
    }
    if (mainEl) {
      const flare = trackAnim(
        mainEl.animate(
          reduced
            ? [{ opacity: 0.7 }, { opacity: 1 }]
            : [
                { transform: 'translate3d(0px, 0px, 0px) scale(1)', filter: 'brightness(1)' },
                { transform: 'translate3d(6px, -6px, 0px) scale(1.08)', filter: `brightness(1.3) drop-shadow(0 0 14px ${pal.primary})`, offset: 0.38 },
                { transform: 'translate3d(0px, 0px, 0px) scale(1)', filter: 'brightness(1)' },
              ],
          { duration: reduced ? 130 : 310, easing: 'cubic-bezier(0.22, 1, 0.36, 1)' },
        ),
      );
      bgTasks.push(finishAnimSafe(flare).then(() => cancelAnimSafe(flare)));
    }
    const targetUid = ev.targetEnemyUid ?? ev.targetUid;
    const targetRect = getEnemyTargetRect(root, before, targetUid);
    const targetCenter = targetRect ? rectCenter(targetRect) : getCenterTablePoint(getDoc(root));
    bgTasks.push(spawnKineticSlashTrail(foolRect, targetCenter, ev.suit, reduced));
  } else if (ev.cardType === 'skill' && !isPower) {
    bgTasks.push(animateActorBraceLift(foolEl, reduced));
    if (foolEl) {
      const foolTarget = spawnFoolFxOverlay(root, before);
      bgTasks.push(spawnHexWardOverlay(foolTarget.el, reduced, false).then(() => foolTarget.cleanup()));
    }
    const hudRect = getHudRectOrFallback(root, before);
    const hudOverlay = createOverlayForRect(hudRect);
    bgTasks.push(spawnHexWardOverlay(hudOverlay, reduced, true).then(() => hudOverlay.remove()));
  }

  if (isPower || ev.isSpecialHolo) {
    if (foolEl) {
      const foolGlow = trackAnim(
        foolEl.animate(
          reduced
            ? [{ opacity: 0.7 }, { opacity: 1 }]
            : [
                { transform: 'translate3d(0px, 0px, 0px) scale(1)', filter: 'brightness(1)' },
                { transform: 'translate3d(0px, -6px, 0px) scale(1.05)', filter: `brightness(1.25) drop-shadow(0 0 14px ${pal.primary})`, offset: 0.4 },
                { transform: 'translate3d(0px, 0px, 0px) scale(1)', filter: 'brightness(1)' },
              ],
          { duration: reduced ? 140 : 380, easing: 'cubic-bezier(0.22, 1, 0.36, 1)' },
        ),
      );
      bgTasks.push(finishAnimSafe(foolGlow).then(() => cancelAnimSafe(foolGlow)));
    }
    if (mainEl) {
      const mainGlow = trackAnim(
        mainEl.animate(
          reduced
            ? [{ opacity: 0.7 }, { opacity: 1 }]
            : [
                { transform: 'translate3d(0px, 0px, 0px) scale(1)', filter: 'brightness(1)' },
                { transform: 'translate3d(0px, -10px, 0px) scale(1.09)', filter: `brightness(1.36) drop-shadow(0 0 18px ${pal.primary})`, offset: 0.4 },
                { transform: 'translate3d(0px, 0px, 0px) scale(1)', filter: 'brightness(1)' },
              ],
          { duration: reduced ? 140 : 400, easing: 'cubic-bezier(0.22, 1, 0.36, 1)' },
        ),
      );
      bgTasks.push(finishAnimSafe(mainGlow).then(() => cancelAnimSafe(mainGlow)));
      bgTasks.push(spawnShrinePowerPillar({ el: null, rect: mainRect }, ev.suit, reduced));
    }
    const shrine = getShrineTarget(root, before);
    if (!isPower || !before.cards.get(ev.uid)) {
      bgTasks.push(spawnShrinePowerPillar(shrine, ev.suit, reduced));
    }
  }
}

async function playCardPlay(
  ev: Extract<CombatEvent, { kind: 'card_play' }>,
  before: CombatRectSnapshot,
  root: ParentNode,
  epoch: number,
  bgTasks: Promise<void>[],
  nonBlockingBg = false,
): Promise<void> {
  sfx.playCardPlay(ev.suit);
  if (ev.isSpecialHolo) {
    if (nonBlockingBg) {
      bgTasks.push(playStarSoulCutIn(ev, epoch));
    } else {
      await playStarSoulCutIn(ev, epoch);
      if (epoch !== vfxEpoch) return;
    }
  }

  const isPower = ev.cardType === 'power' || ev.dest === 'power';
  const isExhaust = (ev.exhaust === true || ev.dest === 'exhaust') && !isPower;
  const reduced = isReducedMotion();
  const phase1Dur = reduced ? 80 : (nonBlockingBg ? 95 : 175);
  playFoolAndSpiritAction(ev, before, root, bgTasks, reduced);

  const snap = before.cards.get(ev.uid);
  if (!snap) {
    return;
  }

  const { el: clone, startCenter, startScale } = buildFlyingCardEl(ev, snap);

  if (reduced) {
    if (isExhaust) {
      const rim = document.createElement('div');
      rim.className = 'vfx-exhaust-rim';
      clone.appendChild(rim);
      trackAnim(rim.animate([{ opacity: 0 }, { opacity: 0.9, offset: 0.35 }, { opacity: 0 }], { duration: 150, fill: 'forwards' }));
    }
    const fade = trackAnim(
      clone.animate(
        [{ transform: `scale(${startScale.toFixed(3)})`, opacity: 0.92 }, { transform: `scale(${startScale.toFixed(3)})`, opacity: 0 }],
        { duration: 110, easing: 'ease-out', fill: 'forwards' },
      ),
    );
    if (isPower) {
      const shrine = getShrineTarget(root, before);
      bgTasks.push(spawnShrinePowerPillar(shrine, ev.suit, true));
    }
    if (nonBlockingBg) {
      bgTasks.push(finishAnimSafe(fade).then(() => clone.remove()));
    } else {
      await finishAnimSafe(fade);
      clone.remove();
    }
    return;
  }

  // C. Power card: arc smoothly up as a luminous pillar directly into .shrine-main-card
  if (isPower) {
    const shrine = getShrineTarget(root, before);
    const shrineCenter = rectCenter(shrine.rect);
    const dx = shrineCenter.x - startCenter.x;
    const dy = shrineCenter.y - startCenter.y;
    const midX = dx * 0.42;
    const midY = Math.min(dy * 0.45 - 64, -120);
    const pal = SUIT_VFX[ev.suit] ?? SUIT_VFX.none;

    const rim = document.createElement('div');
    rim.className = 'vfx-exhaust-rim';
    rim.style.borderColor = pal.primary;
    rim.style.background = `radial-gradient(circle at center, ${pal.glow} 0%, transparent 72%)`;
    rim.style.boxShadow = `0 0 24px ${pal.glow}`;
    clone.appendChild(rim);
    trackAnim(rim.animate([{ opacity: 0 }, { opacity: 0.95 }], { duration: 150, fill: 'forwards' }));

    const phase1 = trackAnim(
      clone.animate(
        [
          { transform: `translate(0px, 0px) scale(${startScale.toFixed(3)})`, opacity: 1 },
          { transform: `translate(${midX.toFixed(1)}px, ${midY.toFixed(1)}px) scale(0.9)`, opacity: 1 },
        ],
        { duration: phase1Dur, easing: 'cubic-bezier(0.22, 1, 0.36, 1)', fill: 'forwards' },
      ),
    );
    const phase1Wait = finishAnimSafe(phase1);
    const afterPhase1 = phase1Wait.then(() => {
      if (epoch !== vfxEpoch) {
        clone.remove();
        return undefined;
      }
      const phase2 = trackAnim(
        clone.animate(
          [
            { transform: `translate(${midX.toFixed(1)}px, ${midY.toFixed(1)}px) scale(0.9)`, opacity: 1 },
            { transform: `translate(${dx.toFixed(1)}px, ${dy.toFixed(1)}px) scale(0.26)`, opacity: 0 },
          ],
          { duration: 225, easing: 'cubic-bezier(0.4, 0, 0.85, 0.45)', fill: 'forwards' },
        ),
      );
      return Promise.all([
        finishAnimSafe(phase2).then(() => clone.remove()),
        waitMs(nonBlockingBg ? 40 : 75, epoch).then(() => {
          if (epoch !== vfxEpoch) return undefined;
          return spawnShrinePowerPillar(shrine, ev.suit, false);
        }),
      ]).then(() => undefined);
    });
    bgTasks.push(afterPhase1);
    if (nonBlockingBg) {
      await Promise.race([phase1Wait, waitMs(phase1Dur, epoch)]);
    } else {
      await phase1Wait;
    }
    return;
  }

  const targetUid = ev.targetEnemyUid ?? ev.targetUid;
  const targetRect = getEnemyTargetRect(root, before, targetUid);
  const targetCenter = targetRect ? rectCenter(targetRect) : getCenterTablePoint(getDoc(root));
  const tx = targetCenter.x - startCenter.x;
  const ty = targetCenter.y - startCenter.y;

  const phase1 = trackAnim(
    clone.animate(
      [
        { transform: `translate(0px, 0px) scale(${startScale.toFixed(3)})`, opacity: 1 },
        { transform: `translate(${tx.toFixed(1)}px, ${ty.toFixed(1)}px) rotate(-6deg) scale(0.84)`, opacity: 1 },
      ],
      { duration: phase1Dur, easing: 'cubic-bezier(0.22, 1, 0.36, 1)', fill: 'forwards' },
    ),
  );
  const phase1Wait = finishAnimSafe(phase1);
  const afterPhase1 = phase1Wait.then(() => {
    if (epoch !== vfxEpoch) {
      clone.remove();
      return undefined;
    }

    // E. Exhaust Ash Dissolution: flash ember rim, dissolve + 7 rising ash/ember sparks toward [data-pile="exhaust"]
    if (isExhaust) {
      const exhaustRect = getPileRect(root, before, 'exhaust');
      const exhaustCenter = rectCenter(exhaustRect);
      const dx = exhaustCenter.x - startCenter.x;
      const dy = exhaustCenter.y - startCenter.y;
      const burnEndX = tx + (dx - tx) * 0.28;
      const burnEndY = ty + (dy - ty) * 0.22 - 22;

      const rim = document.createElement('div');
      rim.className = 'vfx-exhaust-rim';
      clone.appendChild(rim);
      trackAnim(
        rim.animate(
          [{ opacity: 0 }, { opacity: 1, offset: 0.25 }, { opacity: 0.55, offset: 0.65 }, { opacity: 0 }],
          { duration: 270, easing: 'ease-out', fill: 'forwards' },
        ),
      );

      const dissolve = trackAnim(
        clone.animate(
          [
            { transform: `translate(${tx.toFixed(1)}px, ${ty.toFixed(1)}px) rotate(-6deg) scale(0.84)`, opacity: 1 },
            { transform: `translate(${(tx + 4).toFixed(1)}px, ${(ty - 10).toFixed(1)}px) rotate(-10deg) scale(0.74)`, opacity: 0.78, offset: 0.36 },
            { transform: `translate(${burnEndX.toFixed(1)}px, ${burnEndY.toFixed(1)}px) rotate(-22deg) scale(0.28)`, opacity: 0 },
          ],
          { duration: 280, easing: 'cubic-bezier(0.32, 0, 0.67, 0.2)', fill: 'forwards' },
        ),
      );

      return Promise.all([
        finishAnimSafe(dissolve).then(() => clone.remove()),
        spawnExhaustSparks(targetCenter, exhaustCenter, root),
      ]).then(() => undefined);
    }

    const destRect = getPileRect(root, before, ev.dest);
    const destCenter = rectCenter(destRect);
    const dx = destCenter.x - startCenter.x;
    const dy = destCenter.y - startCenter.y;

    const phase2 = trackAnim(
      clone.animate(
        [
          { transform: `translate(${tx.toFixed(1)}px, ${ty.toFixed(1)}px) rotate(-6deg) scale(0.84)`, opacity: 1 },
          { transform: `translate(${dx.toFixed(1)}px, ${dy.toFixed(1)}px) rotate(18deg) scale(0.24)`, opacity: 0 },
        ],
        { duration: 175, easing: 'ease-in', fill: 'forwards' },
      ),
    );
    return finishAnimSafe(phase2).then(() => clone.remove());
  });
  bgTasks.push(afterPhase1);
  if (nonBlockingBg) {
    await Promise.race([phase1Wait, waitMs(phase1Dur, epoch)]);
  } else {
    await phase1Wait;
  }
}

function resolveHitVisualSuit(ev: Extract<CombatEvent, { kind: 'enemy_hit' }>): Suit {
  if (ev.suit && ev.suit !== 'none') return ev.suit;
  if (ev.tag === 'tide') return 'cup';
  if (ev.tag === 'tower') return 'wand';
  if (ev.tag === 'verdict') return 'coin';
  return 'none';
}

function spawnSuitImpactFx(
  mount: HTMLElement,
  suit: Suit,
  angleDeg: number,
  reduced: boolean,
): { svg: SVGSVGElement; wait: Promise<void> } {
  const pal = SUIT_VFX[suit] ?? SUIT_VFX.none;
  const svg = createSvgEl('svg', {
    class: 'vfx-slash-svg vfx-transient',
    viewBox: '0 0 260 220',
    'aria-hidden': 'true',
  });
  const waits: Promise<void>[] = [];
  const cx = 130;
  const cy = 110;

  if (suit === 'sword') {
    const orientGroup = createSvgEl('g', { transform: `translate(${cx} ${cy}) rotate(${angleDeg})` });
    const slashGroup = createSvgEl('g');
    slashGroup.appendChild(
      createSvgEl('path', {
        d: 'M -114 8 Q 0 -20 116 -4 Q 4 4 -114 8 Z',
        fill: pal.primary,
      }),
    );
    slashGroup.appendChild(
      createSvgEl('path', {
        d: 'M -92 -16 Q 6 -32 104 -14 Q 6 -16 -92 -16 Z',
        fill: pal.bright,
        opacity: '0.88',
      }),
    );
    slashGroup.appendChild(
      createSvgEl('path', {
        d: 'M -86 18 Q 2 8 92 22',
        fill: 'none',
        stroke: pal.primary,
        'stroke-width': 2.4,
        'stroke-linecap': 'round',
        opacity: '0.8',
      }),
    );

    const coreFlash = createSvgEl('g');
    coreFlash.appendChild(
      createSvgEl('path', {
        d: 'M -98 2 Q 0 -10 102 -1 Q 0 1 -98 2 Z',
        fill: pal.core,
      }),
    );
    coreFlash.appendChild(createStarPolygon(0, 0, 18, pal.core, '0.96'));

    orientGroup.append(slashGroup, coreFlash);
    svg.appendChild(orientGroup);

    const sparks: { el: SVGElement; dx: number; dy: number }[] = [];
    const sparkDefs = [
      { dx: 74, dy: -16 },
      { dx: -78, dy: 18 },
      { dx: 52, dy: 24 },
      { dx: -56, dy: -22 },
      { dx: 96, dy: 4 },
      { dx: -94, dy: -6 },
    ];
    for (const sp of sparkDefs) {
      const streak = createSvgEl('polygon', {
        points: '-10,0 0,-2.3 10,0 0,2.3',
        fill: pal.bright,
      });
      orientGroup.appendChild(streak);
      sparks.push({ el: streak, ...sp });
    }

    if (reduced) {
      waits.push(finishAnimSafe(trackAnim(orientGroup.animate([{ opacity: 0.92 }, { opacity: 0 }], { duration: 140, fill: 'forwards' }))));
    } else {
      waits.push(
        finishAnimSafe(
          trackAnim(
            slashGroup.animate(
              [
                { transform: 'translate(-22px, 0px) scaleX(0.35) scaleY(0.72)', opacity: 0.25 },
                { transform: 'translate(4px, 0px) scaleX(1.08) scaleY(1.06)', opacity: 1, offset: 0.42 },
                { transform: 'translate(22px, 0px) scaleX(1.16) scaleY(0.75)', opacity: 0 },
              ],
              { duration: 240, easing: 'cubic-bezier(0.16, 1, 0.3, 1)', fill: 'forwards' },
            ),
          ),
        ),
      );
      waits.push(
        finishAnimSafe(
          trackAnim(
            coreFlash.animate(
              [
                { transform: 'scale(0.45)', opacity: 0 },
                { transform: 'scale(1.22)', opacity: 1, offset: 0.34 },
                { transform: 'scale(0.82)', opacity: 0 },
              ],
              { duration: 170, easing: 'ease-out', fill: 'forwards' },
            ),
          ),
        ),
      );
      for (const sp of sparks) {
        waits.push(
          finishAnimSafe(
            trackAnim(
              sp.el.animate(
                [
                  { transform: 'translate(0px, 0px) scale(0.9)', opacity: 1 },
                  { transform: `translate(${sp.dx}px, ${sp.dy}px) scale(0.35)`, opacity: 0 },
                ],
                { duration: 260, easing: 'cubic-bezier(0.22, 1, 0.36, 1)', fill: 'forwards' },
              ),
            ),
          ),
        );
      }
    }
  } else if (suit === 'cup') {
    const centerGroup = createSvgEl('g', { transform: `translate(${cx} ${cy})` });
    const ringOuter = createSvgEl('circle', { cx: 0, cy: 0, r: 66, fill: 'none', stroke: pal.primary, 'stroke-width': 3.4 });
    const ringInner = createSvgEl('circle', {
      cx: 0,
      cy: 0,
      r: 46,
      fill: 'none',
      stroke: pal.bright,
      'stroke-width': 2.2,
      'stroke-dasharray': '16 8',
    });
    const crescentWrap = createSvgEl('g', { transform: `rotate(${angleDeg})` });
    crescentWrap.appendChild(
      createSvgEl('path', {
        d: 'M -86 30 Q -12 -54 90 -16 Q 10 -18 -86 30 Z',
        fill: pal.primary,
        opacity: '0.92',
      }),
    );
    crescentWrap.appendChild(
      createSvgEl('path', {
        d: 'M -70 22 Q -6 -38 78 -10',
        fill: 'none',
        stroke: pal.core,
        'stroke-width': 3,
        'stroke-linecap': 'round',
      }),
    );
    centerGroup.append(ringOuter, ringInner, crescentWrap);

    const dropDefs = [
      { dx: -68, dy: -44 },
      { dx: 64, dy: -48 },
      { dx: -82, dy: 12 },
      { dx: 82, dy: 14 },
      { dx: -44, dy: 64 },
      { dx: 48, dy: 62 },
      { dx: 0, dy: -74 },
    ];
    const drops = dropDefs.map((dp) => {
      const d = createSvgEl('path', {
        d: 'M 0 -7 C 4 -1 5 3 0 7 C -5 3 -4 -1 0 -7 Z',
        fill: pal.bright,
      });
      centerGroup.appendChild(d);
      return { el: d, ...dp };
    });
    svg.appendChild(centerGroup);

    if (reduced) {
      waits.push(finishAnimSafe(trackAnim(centerGroup.animate([{ opacity: 0.9 }, { opacity: 0 }], { duration: 145, fill: 'forwards' }))));
    } else {
      waits.push(
        finishAnimSafe(
          trackAnim(
            ringOuter.animate(
              [{ transform: 'scale(0.28)', opacity: 0.96 }, { transform: 'scale(1.42)', opacity: 0 }],
              { duration: 310, easing: 'cubic-bezier(0.16, 1, 0.3, 1)', fill: 'forwards' },
            ),
          ),
        ),
      );
      waits.push(
        finishAnimSafe(
          trackAnim(
            ringInner.animate(
              [{ transform: 'scale(0.3)', opacity: 0.92 }, { transform: 'scale(1.28)', opacity: 0 }],
              { duration: 280, delay: 42, easing: 'cubic-bezier(0.16, 1, 0.3, 1)', fill: 'forwards' },
            ),
          ),
        ),
      );
      waits.push(
        finishAnimSafe(
          trackAnim(
            crescentWrap.animate(
              [
                { transform: `rotate(${angleDeg - 18}deg) scale(0.54)`, opacity: 0.2 },
                { transform: `rotate(${angleDeg + 4}deg) scale(1.08)`, opacity: 1, offset: 0.42 },
                { transform: `rotate(${angleDeg + 14}deg) scale(1.18)`, opacity: 0 },
              ],
              { duration: 255, easing: 'ease-out', fill: 'forwards' },
            ),
          ),
        ),
      );
      for (const dp of drops) {
        waits.push(
          finishAnimSafe(
            trackAnim(
              dp.el.animate(
                [
                  { transform: 'translate(0px, 0px) scale(0.95)', opacity: 1 },
                  { transform: `translate(${dp.dx}px, ${dp.dy}px) scale(0.45)`, opacity: 0 },
                ],
                { duration: 295, easing: 'cubic-bezier(0.22, 1, 0.36, 1)', fill: 'forwards' },
              ),
            ),
          ),
        );
      }
    }
  } else if (suit === 'wand') {
    const centerGroup = createSvgEl('g', { transform: `translate(${cx} ${cy})` });
    const fireArc = createSvgEl('g', { transform: `rotate(${angleDeg})` });
    fireArc.appendChild(
      createSvgEl('path', {
        d: 'M -94 26 C -42 -44, 44 -48, 96 12 C 38 -18, -32 -14, -94 26 Z',
        fill: pal.primary,
      }),
    );
    fireArc.appendChild(
      createSvgEl('path', {
        d: 'M -68 16 C -26 -28, 30 -30, 72 6 C 24 -10, -24 -8, -68 16 Z',
        fill: pal.bright,
      }),
    );

    const coreFlash = createSvgEl('g');
    coreFlash.appendChild(createSvgEl('circle', { cx: 0, cy: 0, r: 24, fill: pal.primary, opacity: '0.68' }));
    coreFlash.appendChild(createStarPolygon(0, 0, 26, pal.core, '0.98'));

    centerGroup.append(fireArc, coreFlash);

    const emberDefs = [
      { sx: -28, sy: 16, dx: -54, dy: -66 },
      { sx: 26, sy: 14, dx: 56, dy: -62 },
      { sx: -12, sy: 6, dx: -24, dy: -86 },
      { sx: 14, sy: 8, dx: 28, dy: -82 },
      { sx: -46, sy: -4, dx: -72, dy: -46 },
      { sx: 48, sy: -6, dx: 74, dy: -44 },
      { sx: 0, sy: 22, dx: 4, dy: -64 },
      { sx: -6, sy: -14, dx: -14, dy: -92 },
    ];
    const embers = emberDefs.map((em, idx) => {
      const poly = createSvgEl('polygon', {
        points: '0,-5.5 4.2,0 0,5.5 -4.2,0',
        fill: idx % 2 === 0 ? pal.primary : pal.bright,
      });
      centerGroup.appendChild(poly);
      return { el: poly, ...em };
    });
    svg.appendChild(centerGroup);

    if (reduced) {
      waits.push(finishAnimSafe(trackAnim(centerGroup.animate([{ opacity: 0.92 }, { opacity: 0 }], { duration: 145, fill: 'forwards' }))));
    } else {
      waits.push(
        finishAnimSafe(
          trackAnim(
            fireArc.animate(
              [
                { transform: `rotate(${angleDeg - 12}deg) scale(0.42)`, opacity: 0.25 },
                { transform: `rotate(${angleDeg + 4}deg) scale(1.12)`, opacity: 1, offset: 0.42 },
                { transform: `rotate(${angleDeg + 10}deg) scale(1.22)`, opacity: 0 },
              ],
              { duration: 255, easing: 'ease-out', fill: 'forwards' },
            ),
          ),
        ),
      );
      waits.push(
        finishAnimSafe(
          trackAnim(
            coreFlash.animate(
              [
                { transform: 'scale(0.35)', opacity: 0 },
                { transform: 'scale(1.26)', opacity: 1, offset: 0.35 },
                { transform: 'scale(0.75)', opacity: 0 },
              ],
              { duration: 185, easing: 'ease-out', fill: 'forwards' },
            ),
          ),
        ),
      );
      for (const em of embers) {
        waits.push(
          finishAnimSafe(
            trackAnim(
              em.el.animate(
                [
                  { transform: `translate(${em.sx}px, ${em.sy}px) scale(1.1)`, opacity: 1 },
                  { transform: `translate(${em.dx}px, ${em.dy}px) scale(0.28)`, opacity: 0 },
                ],
                { duration: 320, easing: 'cubic-bezier(0.22, 1, 0.36, 1)', fill: 'forwards' },
              ),
            ),
          ),
        );
      }
    }
  } else {
    // coin & none: geometric brass diamond starburst + rotating star-sigil glint + flying gold shards
    const centerGroup = createSvgEl('g', { transform: `translate(${cx} ${cy})` });
    const burst = createSvgEl('g');
    burst.appendChild(createStarPolygon(0, 0, 52, pal.primary, '0.88'));
    burst.appendChild(createStarPolygon(0, 0, 30, pal.core, '0.96'));
    if (suit === 'none') {
      const neutralSlash = createSvgEl('path', {
        d: 'M -86 12 Q 0 -10 88 -8 Q 0 2 -86 12 Z',
        fill: pal.bright,
        transform: `rotate(${angleDeg})`,
      });
      burst.appendChild(neutralSlash);
    }

    const sigil = createSvgEl('g');
    sigil.appendChild(
      createSvgEl('polygon', {
        points: '0,-48 34,-34 48,0 34,34 0,48 -34,34 -48,0 -34,-34',
        fill: 'none',
        stroke: pal.primary,
        'stroke-width': 2.2,
      }),
    );
    sigil.appendChild(
      createSvgEl('polygon', {
        points: '0,-34 24,0 0,34 -24,0',
        fill: 'none',
        stroke: pal.bright,
        'stroke-width': 1.8,
      }),
    );

    centerGroup.append(burst, sigil);

    const shardDefs = [
      { dx: -76, dy: -38, rot: -65 },
      { dx: 76, dy: -40, rot: 72 },
      { dx: -82, dy: 28, rot: -84 },
      { dx: 84, dy: 30, rot: 88 },
      { dx: 0, dy: -82, rot: 45 },
      { dx: -44, dy: 72, rot: -52 },
      { dx: 46, dy: 70, rot: 56 },
    ];
    const shards = shardDefs.map((sh) => {
      const poly = createSvgEl('polygon', {
        points: '-7,0 0,-3.8 7,0 0,3.8',
        fill: pal.primary,
        stroke: pal.bright,
        'stroke-width': 0.8,
      });
      centerGroup.appendChild(poly);
      return { el: poly, ...sh };
    });
    svg.appendChild(centerGroup);

    if (reduced) {
      waits.push(finishAnimSafe(trackAnim(centerGroup.animate([{ opacity: 0.92 }, { opacity: 0 }], { duration: 145, fill: 'forwards' }))));
    } else {
      waits.push(
        finishAnimSafe(
          trackAnim(
            burst.animate(
              [
                { transform: 'scale(0.25)', opacity: 0.35 },
                { transform: 'scale(1.16)', opacity: 1, offset: 0.36 },
                { transform: 'scale(1.24)', opacity: 0 },
              ],
              { duration: 245, easing: 'ease-out', fill: 'forwards' },
            ),
          ),
        ),
      );
      waits.push(
        finishAnimSafe(
          trackAnim(
            sigil.animate(
              [
                { transform: 'rotate(0deg) scale(0.48)', opacity: 0.96 },
                { transform: 'rotate(65deg) scale(1.16)', opacity: 0 },
              ],
              { duration: 300, easing: 'cubic-bezier(0.22, 1, 0.36, 1)', fill: 'forwards' },
            ),
          ),
        ),
      );
      for (const sh of shards) {
        waits.push(
          finishAnimSafe(
            trackAnim(
              sh.el.animate(
                [
                  { transform: 'translate(0px, 0px) rotate(0deg) scale(1)', opacity: 1 },
                  { transform: `translate(${sh.dx}px, ${sh.dy}px) rotate(${sh.rot}deg) scale(0.4)`, opacity: 0 },
                ],
                { duration: 300, easing: 'cubic-bezier(0.22, 1, 0.36, 1)', fill: 'forwards' },
              ),
            ),
          ),
        );
      }
    }
  }

  mount.appendChild(svg);
  return { svg, wait: Promise.all(waits).then(() => undefined) };
}

function playArenaSweepWave(
  arenaRect: DOMRect,
  suit: Suit,
  reduced: boolean,
): Promise<void> {
  const pal = SUIT_VFX[suit] ?? SUIT_VFX.none;
  const waveRect = new DOMRect(
    arenaRect.left - 36,
    arenaRect.top - 16,
    Math.max(240, arenaRect.width + 72),
    Math.max(140, arenaRect.height + 32),
  );
  const overlay = createOverlayForRect(waveRect, 'vfx-arena-wave');
  const svg = createSvgEl('svg', {
    viewBox: '0 0 600 220',
    preserveAspectRatio: 'none',
    width: '100%',
    height: '100%',
    'aria-hidden': 'true',
  });

  svg.appendChild(
    createSvgEl('path', {
      d: 'M 14 146 Q 300 40 586 112 Q 300 84 14 146 Z',
      fill: pal.primary,
      opacity: '0.84',
    }),
  );
  svg.appendChild(
    createSvgEl('path', {
      d: 'M 28 138 Q 300 52 572 108',
      fill: 'none',
      stroke: pal.core,
      'stroke-width': 4,
      'stroke-linecap': 'round',
    }),
  );
  svg.appendChild(
    createSvgEl('path', {
      d: 'M 52 158 Q 300 86 550 132',
      fill: 'none',
      stroke: pal.bright,
      'stroke-width': 2.2,
      'stroke-linecap': 'round',
      opacity: '0.76',
    }),
  );

  const moteXs = [110, 195, 295, 390, 485];
  moteXs.forEach((mx, idx) => {
    const my = 96 + (idx % 2 === 0 ? -12 : 14);
    svg.appendChild(createStarPolygon(mx, my, 6, pal.bright, '0.88'));
  });
  overlay.appendChild(svg);

  const anim = trackAnim(
    svg.animate(
      reduced
        ? [{ opacity: 0 }, { opacity: 0.85, offset: 0.35 }, { opacity: 0 }]
        : [
            { transform: 'translateX(-34%) scaleX(0.72)', opacity: 0 },
            { transform: 'translateX(0%) scaleX(1.04)', opacity: 1, offset: 0.38 },
            { transform: 'translateX(32%) scaleX(0.88)', opacity: 0 },
          ],
      { duration: reduced ? 150 : 330, easing: 'cubic-bezier(0.22, 1, 0.36, 1)', fill: 'forwards' },
    ),
  );
  return finishAnimSafe(anim).then(() => overlay.remove());
}

function playEnemyKillShatterAndStardust(
  enemyEl: HTMLElement | null,
  stageRect: DOMRect,
  root: ParentNode,
  reduced: boolean,
  epoch: number,
): Promise<void> {
  ensureVfxStyles();
  sfx.playEnemyKill();
  const tasks: Promise<void>[] = [];

  if (enemyEl && !reduced) {
    tasks.push(
      finishAnimSafe(
        trackAnim(
          enemyEl.animate(
            [
              { transform: 'scale(1)', opacity: 1 },
              { transform: 'scale(1.04)', opacity: 0.9, offset: 0.22 },
              { transform: 'scale(0.86)', opacity: 0.25 },
            ],
            { duration: 240, easing: 'ease-out' },
          ),
        ),
      ),
    );
  }

  // Dramatic shard burst at enemy center
  if (!reduced) {
    const burstBox = createOverlayForRect(stageRect);
    const shatterSvg = createSvgEl('svg', {
      class: 'vfx-kill-shatter-svg vfx-transient',
      viewBox: '0 0 240 240',
      'aria-hidden': 'true',
    });
    const shatterCenter = createSvgEl('g', { transform: 'translate(120 120)' });
    const ring = createSvgEl('circle', {
      cx: 0,
      cy: 0,
      r: 42,
      fill: 'none',
      stroke: BRASS_BRIGHT,
      'stroke-width': 3.2,
    });
    shatterCenter.appendChild(ring);

    const shardDefs = [
      { dx: -94, dy: -72, rot: -74, fill: CRIMSON_SEAL },
      { dx: 92, dy: -68, rot: 82, fill: BRASS_BRIGHT },
      { dx: -102, dy: 34, rot: -92, fill: '#1a2422' },
      { dx: 98, dy: 42, rot: 78, fill: CRIMSON_BRIGHT },
      { dx: -42, dy: -104, rot: -55, fill: BRASS_BRIGHT },
      { dx: 46, dy: -102, rot: 60, fill: '#1a2422' },
      { dx: -54, dy: 94, rot: -66, fill: BRASS_DIM },
      { dx: 58, dy: 92, rot: 68, fill: CRIMSON_SEAL },
      { dx: 0, dy: -112, rot: 45, fill: BRASS_BRIGHT },
      { dx: 6, dy: 104, rot: -45, fill: '#222d2a' },
    ];
    const shards = shardDefs.map((sh) => {
      const poly = createSvgEl('polygon', {
        points: '0,-12 9,0 0,12 -9,2',
        fill: sh.fill,
        stroke: BRASS_BRIGHT,
        'stroke-width': 1,
      });
      shatterCenter.appendChild(poly);
      return { el: poly, ...sh };
    });
    shatterSvg.appendChild(shatterCenter);
    burstBox.appendChild(shatterSvg);

    const ringAnim = trackAnim(
      ring.animate(
        [{ transform: 'scale(0.4)', opacity: 0.95 }, { transform: 'scale(1.85)', opacity: 0 }],
        { duration: 320, easing: 'ease-out', fill: 'forwards' },
      ),
    );
    const shardAnims = shards.map((sh) =>
      finishAnimSafe(
        trackAnim(
          sh.el.animate(
            [
              { transform: 'translate(0px, 0px) rotate(0deg) scale(1.1)', opacity: 1 },
              { transform: `translate(${sh.dx}px, ${sh.dy}px) rotate(${sh.rot}deg) scale(0.25)`, opacity: 0 },
            ],
            { duration: 360, easing: 'cubic-bezier(0.16, 1, 0.3, 1)', fill: 'forwards' },
          ),
        ),
      ),
    );
    tasks.push(Promise.all([finishAnimSafe(ringAnim), ...shardAnims]).then(() => burstBox.remove()));
  }

  // Fly 5 golden stardust motes along curved arcs up into .ephem-stardust
  const from = rectCenter(stageRect);
  const stardust = getStardustTarget(root);
  const to = rectCenter(stardust.rect);

  if (reduced) {
    if (epoch === vfxEpoch) {
      scheduleTimer(() => {
        if (epoch === vfxEpoch) sfx.playGold();
      }, 90);
    }
    if (stardust.el) {
      tasks.push(pulseSingleTarget(stardust.el));
    }
    return Promise.all(tasks).then(() => undefined);
  }

  const startOffsets = [
    { x: -18, y: -6 },
    { x: 16, y: -12 },
    { x: -8, y: 12 },
    { x: 22, y: 6 },
    { x: 0, y: -18 },
  ];
  const arcSpreads = [-56, -24, 16, 48, -12];
  const arcLifts = [48, 72, 60, 84, 52];

  const moteFlights: Promise<void>[] = [];
  for (let i = 0; i < 5; i += 1) {
    const mote = createSvgEl('svg', {
      class: 'vfx-stardust-mote vfx-transient',
      viewBox: '0 0 20 20',
      width: 18,
      height: 18,
      'aria-hidden': 'true',
    });
    const sx = from.x + startOffsets[i].x;
    const sy = from.y + startOffsets[i].y;
    mote.style.left = `${(sx - 9).toFixed(1)}px`;
    mote.style.top = `${(sy - 9).toFixed(1)}px`;

    mote.appendChild(createSvgEl('circle', { cx: 10, cy: 10, r: 5.5, fill: 'rgba(242, 213, 144, 0.38)' }));
    mote.appendChild(createStarPolygon(10, 10, 7.5, BRASS_BRIGHT, '1'));
    mote.appendChild(createSvgEl('circle', { cx: 10, cy: 10, r: 2.2, fill: '#ffffff' }));
    ensureVfxStage().appendChild(mote);

    const dx = to.x - sx;
    const dy = to.y - sy;
    const midX = dx * 0.48 + arcSpreads[i];
    const midY = dy * 0.48 - arcLifts[i];

    const anim = trackAnim(
      mote.animate(
        [
          { transform: 'translate(0px, 0px) scale(0.35)', opacity: 0 },
          { transform: 'translate(0px, 0px) scale(1.22)', opacity: 1, offset: 0.14 },
          { transform: `translate(${midX.toFixed(1)}px, ${midY.toFixed(1)}px) scale(1.05)`, opacity: 1, offset: 0.56 },
          { transform: `translate(${dx.toFixed(1)}px, ${dy.toFixed(1)}px) scale(0.45)`, opacity: 0.2 },
        ],
        {
          duration: 430,
          delay: i * 42,
          easing: 'cubic-bezier(0.22, 1, 0.36, 1)',
          fill: 'both',
        },
      ),
    );
    moteFlights.push(finishAnimSafe(anim).then(() => mote.remove()));
  }

  const arrivalTask = Promise.all(moteFlights).then(() => {
    if (epoch === vfxEpoch) {
      sfx.playGold();
    }
    if (stardust.el) {
      return pulseSingleTarget(stardust.el);
    }
    return undefined;
  });
  tasks.push(arrivalTask);

  return Promise.all(tasks).then(() => undefined);
}

function spawnHeavyShockwave(mount: HTMLElement, suit: Suit): Promise<void> {
  const pal = SUIT_VFX[suit] ?? SUIT_VFX.none;
  const svg = createSvgEl('svg', {
    class: 'vfx-heavy-shockwave vfx-transient',
    viewBox: '0 0 240 240',
    'aria-hidden': 'true',
  });
  const outer = createSvgEl('circle', {
    cx: 120,
    cy: 120,
    r: 72,
    fill: 'none',
    stroke: BRASS_BRIGHT,
    'stroke-width': 3.4,
  });
  const inner = createSvgEl('circle', {
    cx: 120,
    cy: 120,
    r: 50,
    fill: 'none',
    stroke: pal.primary,
    'stroke-width': 2.6,
    'stroke-dasharray': '12 6',
  });
  svg.append(outer, inner);
  mount.appendChild(svg);

  const anim = trackAnim(
    svg.animate(
      [
        { transform: 'translate(-50%, -50%) scale(0.32)', opacity: 0.96 },
        { transform: 'translate(-50%, -50%) scale(1.48)', opacity: 0 },
      ],
      { duration: 310, easing: 'cubic-bezier(0.16, 1, 0.3, 1)', fill: 'forwards' },
    ),
  );
  return finishAnimSafe(anim).then(() => svg.remove());
}

function spawnHeavySpeedLines(stageRect: DOMRect, suit: Suit): Promise<void> {
  const pal = SUIT_VFX[suit] ?? SUIT_VFX.none;
  const c = rectCenter(stageRect);
  const size = 320;
  const svg = createSvgEl('svg', {
    class: 'vfx-heavy-speedlines vfx-transient',
    viewBox: '0 0 320 320',
    width: size,
    height: size,
    'aria-hidden': 'true',
  });
  svg.style.left = `${(c.x - size / 2).toFixed(1)}px`;
  svg.style.top = `${(c.y - size / 2).toFixed(1)}px`;
  svg.style.transformOrigin = '50% 50%';

  const rootG = createSvgEl('g', { transform: 'translate(160 160)' });
  const angles = [-38, -22, -14, 18, 34, 142, 160, 198, 218, 324];
  angles.forEach((deg, idx) => {
    const innerR = 46 + (idx % 3) * 14;
    const outerR = 132 + (idx % 2) * 22;
    const blade = createSvgEl('polygon', {
      points: `${innerR},-2.4 ${outerR},0 ${innerR},2.4`,
      fill: idx % 3 === 0 ? pal.core : idx % 2 === 0 ? BRASS_BRIGHT : pal.primary,
      transform: `rotate(${deg})`,
      opacity: idx % 2 === 0 ? '0.92' : '0.78',
    });
    rootG.appendChild(blade);
  });
  svg.appendChild(rootG);
  ensureVfxStage().appendChild(svg);

  const anim = trackAnim(
    svg.animate(
      [
        { transform: 'scale(0.42)', opacity: 0.96 },
        { transform: 'scale(1.12)', opacity: 0.85, offset: 0.45 },
        { transform: 'scale(1.42)', opacity: 0 },
      ],
      { duration: 255, easing: 'cubic-bezier(0.16, 1, 0.3, 1)', fill: 'forwards' },
    ),
  );
  return finishAnimSafe(anim).then(() => svg.remove());
}

function playArenaShake(root: ParentNode, shakePx: number): Promise<void> {
  if (shakePx <= 0) return Promise.resolve();
  const target =
    root.querySelector('.arena-duel-floor') ??
    root.querySelector('.table') ??
    root.querySelector('.enemies-arena');
  if (!(target instanceof HTMLElement)) return Promise.resolve();

  const s = shakePx;
  const s2 = Math.max(1, Math.round(s * 0.55));
  const y1 = Math.max(1, Math.round(s * 0.3));
  const anim = trackAnim(
    target.animate(
      [
        { transform: 'translate3d(0px, 0px, 0px)' },
        { transform: `translate3d(${-s}px, ${y1}px, 0px)`, offset: 0.16 },
        { transform: `translate3d(${s}px, ${-y1}px, 0px)`, offset: 0.36 },
        { transform: `translate3d(${-s2}px, ${y1}px, 0px)`, offset: 0.58 },
        { transform: `translate3d(${Math.max(1, Math.round(s2 * 0.5))}px, -1px, 0px)`, offset: 0.8 },
        { transform: 'translate3d(0px, 0px, 0px)' },
      ],
      { duration: s >= 10 ? 230 : s >= 6 ? 190 : 145, easing: 'ease-out' },
    ),
  );
  return finishAnimSafe(anim).then(() => cancelAnimSafe(anim));
}

async function playSingleEnemyHit(
  ev: Extract<CombatEvent, { kind: 'enemy_hit' }>,
  effectiveHitIndex: number,
  effectiveHitCount: number,
  before: CombatRectSnapshot,
  root: ParentNode,
  epoch: number,
  bgTasks: Promise<void>[],
  nonBlockingBg = false,
): Promise<void> {
  const { mount, cleanup, stageEl, stageRect } = spawnEnemyFxMount(root, before, ev.enemyUid);
  const enemyEl = findEnemyEl(root, ev.enemyUid);
  const monsterImg = enemyEl?.querySelector('.enemy-monster-img');
  const flipperEl = enemyEl?.querySelector('.enemy-card-flipper');
  const knockTarget = flipperEl instanceof HTMLElement ? flipperEl : stageEl;
  const reduced = isReducedMotion();
  const visualSuit = resolveHitVisualSuit(ev);
  const angleDeg = SLASH_ANGLES[effectiveHitIndex % SLASH_ANGLES.length];
  const isHeavy = ev.dmg >= 12;
  const hitstopMs = !reduced && ev.dmg > 0
    ? (nonBlockingBg ? (isHeavy ? 42 : ev.dmg >= 6 ? 28 : 0) : (isHeavy ? 60 : ev.dmg >= 6 ? 45 : 0))
    : 0;
  const shakePx = !reduced && ev.dmg > 0 ? (isHeavy ? 10 : ev.dmg >= 7 ? 6 : 3) : 0;
  const waits: Promise<void>[] = [];

  sfx.playHit(visualSuit, ev.dmg, isHeavy);

  const { svg: impactSvg, wait: impactWait } = spawnSuitImpactFx(mount, visualSuit, angleDeg, reduced);
  waits.push(impactWait);

  let flashAnim: Animation | null = null;
  let knockAnim: Animation | null = null;

  // 1. 怪物瞬间受击高亮闪白（峰值保持，结束后 cancel 确保零残留 inline filter）
  if (!reduced && ev.dmg > 0 && monsterImg instanceof HTMLElement) {
    flashAnim = trackAnim(
      monsterImg.animate(
        [
          { filter: 'brightness(2.8) contrast(1.25) saturate(0.18) drop-shadow(0 0 16px rgba(255, 246, 214, 0.82))' },
          { filter: 'brightness(2.8) contrast(1.25) saturate(0.18) drop-shadow(0 0 16px rgba(255, 246, 214, 0.82))', offset: 0.56 },
          { filter: 'brightness(1) contrast(1) saturate(1) drop-shadow(0 10px 14px rgba(0, 0, 0, 0.74))' },
        ],
        { duration: 135, easing: 'ease-out' },
      ),
    );
    const activeFlash = flashAnim;
    waits.push(finishAnimSafe(activeFlash).then(() => cancelAnimSafe(activeFlash)));
  }

  // 2. 右向弹性受击击退（translateX(+18px) rotate(4deg) scale(0.95) -> 回弹归零）
  if (knockTarget) {
    if (reduced) {
      const rAnim = trackAnim(
        knockTarget.animate([{ opacity: 0.72 }, { opacity: 1 }], { duration: 115, easing: 'ease-out' }),
      );
      waits.push(finishAnimSafe(rAnim).then(() => cancelAnimSafe(rAnim)));
    } else {
      const frames: Keyframe[] =
        ev.dmg > 0
          ? isHeavy
            ? [
                { transform: 'translate3d(0px, 0px, 0px) rotate(0deg) scale(1)' },
                { transform: 'translate3d(28px, -4px, 0px) rotate(6.5deg) scale(0.91)', offset: 0.18 },
                { transform: 'translate3d(-8px, 2px, 0px) rotate(-1.8deg) scale(1.035)', offset: 0.56 },
                { transform: 'translate3d(3px, 0px, 0px) rotate(0.6deg) scale(0.995)', offset: 0.8 },
                { transform: 'translate3d(0px, 0px, 0px) rotate(0deg) scale(1)' },
              ]
            : [
                { transform: 'translate3d(0px, 0px, 0px) rotate(0deg) scale(1)' },
                { transform: 'translate3d(18px, -2px, 0px) rotate(4deg) scale(0.95)', offset: 0.2 },
                { transform: 'translate3d(-5px, 1px, 0px) rotate(-1.2deg) scale(1.02)', offset: 0.58 },
                { transform: 'translate3d(0px, 0px, 0px) rotate(0deg) scale(1)' },
              ]
          : [
              { transform: 'translate3d(0px, 0px, 0px) scale(1)' },
              { transform: 'translate3d(7px, 0px, 0px) scale(0.98)', offset: 0.3 },
              { transform: 'translate3d(0px, 0px, 0px) scale(1)' },
            ];
      const dur = isHeavy ? 260 : effectiveHitCount > 1 ? 175 : 220;
      knockAnim = trackAnim(knockTarget.animate(frames, { duration: dur, easing: 'cubic-bezier(0.22, 1, 0.36, 1)' }));
      const activeKnock = knockAnim;
      waits.push(finishAnimSafe(activeKnock).then(() => cancelAnimSafe(activeKnock)));
    }
  }

  const spreadX = effectiveHitIndex % 3 === 0 ? -16 : effectiveHitIndex % 3 === 1 ? 18 : 0;
  const spreadY = (effectiveHitIndex % 2) * 18 - 6;
  const tagPrefix = ev.tag === 'verdict' ? '裁决 ' : ev.tag === 'tide' ? '潮汐 ' : ev.tag === 'tower' ? '崩塌 ' : '';
  const dmgText = ev.dmg > 0 ? `${tagPrefix}-${ev.dmg}` : ev.blocked > 0 ? '格挡' : '0';
  const dmgCls = ev.dmg > 0 ? (isHeavy ? 'is-dmg is-crit' : 'is-dmg') : 'is-block';
  waits.push(spawnFloatingPopup(mount, dmgText, dmgCls, spreadX, spreadY, isHeavy ? 600 : 520));

  if (ev.killed) {
    bgTasks.push(playEnemyKillShatterAndStardust(enemyEl, stageRect, root, reduced, epoch));
  }

  // 3. 顿帧停顿 Hitstop（常规 45/60ms · 快速连打模式 28/42ms）于高亮峰值瞬时定格再释放
  if (hitstopMs > 0) {
    await waitMs(nonBlockingBg ? 10 : 22, epoch);
    if (epoch !== vfxEpoch) {
      cancelAnimSafe(flashAnim);
      cancelAnimSafe(knockAnim);
      impactSvg.remove();
      cleanup();
      return;
    }
    if (flashAnim && flashAnim.playState === 'running') flashAnim.pause();
    if (knockAnim && knockAnim.playState === 'running') knockAnim.pause();
    await waitMs(hitstopMs, epoch);
    if (epoch !== vfxEpoch) {
      cancelAnimSafe(flashAnim);
      cancelAnimSafe(knockAnim);
      impactSvg.remove();
      cleanup();
      return;
    }
    if (flashAnim && flashAnim.playState === 'paused') flashAnim.play();
    if (knockAnim && knockAnim.playState === 'paused') knockAnim.play();
  }

  // 4. 分级震屏（轻 3px / 中>=7 6px / 重>=12 10px）与重击冲击波/斜向速度线
  if (shakePx > 0) {
    waits.push(playArenaShake(root, shakePx));
  }
  if (isHeavy && !reduced) {
    waits.push(spawnHeavyShockwave(mount, visualSuit));
    waits.push(spawnHeavySpeedLines(stageRect, visualSuit));
  }

  await Promise.all(waits);
  cancelAnimSafe(flashAnim);
  cancelAnimSafe(knockAnim);
  impactSvg.remove();
  cleanup();
  if (epoch !== vfxEpoch) return;
}

async function playEnemyHitBatch(
  batch: Extract<CombatEvent, { kind: 'enemy_hit' }>[],
  before: CombatRectSnapshot,
  root: ParentNode,
  epoch: number,
  bgTasks: Promise<void>[],
  nonBlockingBg = false,
): Promise<void> {
  if (!batch.length) return;
  const reduced = isReducedMotion();
  const batchStart = performance.now();

  const distinctEnemies = new Set(batch.map((ev) => ev.enemyUid));
  const isAoeBatch = batch.some((ev) => ev.aoe) || distinctEnemies.size >= 2;

  if (isAoeBatch) {
    const aoeSuitEv = batch.find((ev) => ev.suit && ev.suit !== 'none') ?? batch[0];
    const aoeSuit = resolveHitVisualSuit(aoeSuitEv);
    const arenaRect = getArenaRect(root, before);
    bgTasks.push(playArenaSweepWave(arenaRect, aoeSuit, reduced));
  }

  const perEnemyCount = new Map<number, number>();
  for (const item of batch) {
    perEnemyCount.set(item.enemyUid, (perEnemyCount.get(item.enemyUid) ?? 0) + 1);
  }
  const perEnemySeen = new Map<number, number>();
  const hitPromises: Promise<void>[] = [];

  for (let i = 0; i < batch.length; i += 1) {
    if (epoch !== vfxEpoch) return;
    const ev = batch[i];
    const seen = perEnemySeen.get(ev.enemyUid) ?? 0;
    perEnemySeen.set(ev.enemyUid, seen + 1);
    const effectiveHitIndex = ev.hitIndex ?? seen;
    const effectiveHitCount = Math.max(ev.hitCount ?? 1, perEnemyCount.get(ev.enemyUid) ?? 1);

    const p = playSingleEnemyHit(ev, effectiveHitIndex, effectiveHitCount, before, root, epoch, bgTasks, nonBlockingBg);
    hitPromises.push(p);
    bgTasks.push(p);

    if (i < batch.length - 1) {
      const next = batch[i + 1];
      const sameWaveDifferentEnemy =
        next.enemyUid !== ev.enemyUid && (next.hitIndex ?? 0) === (ev.hitIndex ?? 0);
      const stagger = nonBlockingBg
        ? (sameWaveDifferentEnemy ? (reduced ? 12 : 18) : (reduced ? 16 : 28))
        : (sameWaveDifferentEnemy ? (reduced ? 20 : 38) : (reduced ? 36 : 72));
      await waitMs(stagger, epoch);
    }
  }

  const batchCap = batch.length >= 3 ? 90 : batch.length === 2 ? 70 : 58;
  const maxCap = nonBlockingBg
    ? Math.max(32, (reduced ? 50 : batchCap) - (performance.now() - batchStart))
    : (reduced ? 130 : 210);
  await Promise.race([
    Promise.all(hitPromises),
    waitMs(maxCap, epoch),
  ]);
}

async function playEnemyPurify(
  ev: Extract<CombatEvent, { kind: 'enemy_purify' }>,
  before: CombatRectSnapshot,
  root: ParentNode,
  epoch: number,
): Promise<void> {
  sfx.playPurify();
  const { mount, cleanup } = spawnEnemyFxMount(root, before, ev.enemyUid);
  const enemyEl = findEnemyEl(root, ev.enemyUid);
  const flipperEl = enemyEl?.querySelector('.enemy-card-flipper, .enemy-monster-stage, .enemy-card-stage, .enemy-card-wrap');
  const spinTarget = flipperEl instanceof HTMLElement ? flipperEl : enemyEl;
  const suitColor = SUIT_COLOR[ev.suit] ?? BRASS_BRIGHT;
  const reduced = isReducedMotion();
  const waits: Promise<void>[] = [];

  // 触发逆位封印光环 / 裂纹蒙版破碎动画（兼容旧 .enemy-crack-seal 与新 .monster-crack-halo）
  const haloSeal = enemyEl?.querySelector('.enemy-crack-seal, .monster-crack-halo');
  if (haloSeal instanceof HTMLElement || haloSeal instanceof SVGElement) {
    waits.push(
      finishAnimSafe(
        trackAnim(
          haloSeal.animate(
            reduced
              ? [{ opacity: 0.9 }, { opacity: 0 }]
              : [
                  { transform: 'scale(1) rotate(0deg)', opacity: 1 },
                  { transform: 'scale(1.32) rotate(10deg)', opacity: 0 },
                ],
            { duration: reduced ? 130 : 280, easing: 'ease-out' },
          ),
        ),
      ),
    );
  }

  // 1. 暗红碎封爆裂 SVG
  const crackSvg = createSvgEl('svg', {
    class: 'vfx-crack-svg vfx-transient',
    viewBox: '0 0 240 240',
    'aria-hidden': 'true',
  });
  const crackPaths = [
    'M 42 54 L 108 112 L 198 186',
    'M 192 48 L 122 118 L 48 192',
    'M 120 26 L 118 116 L 136 210',
  ];
  crackPaths.forEach((d, idx) => {
    crackSvg.appendChild(
      createSvgEl('path', {
        d,
        fill: 'none',
        stroke: idx === 1 ? BRASS_BRIGHT : idx === 2 ? PLUM_SEAL : CRIMSON_SEAL,
        'stroke-width': idx === 0 ? 3.5 : 2.6,
        'stroke-linecap': 'round',
      }),
    );
  });
  const shards = [
    { x: 112, y: 108, dx: -56, dy: -48, rot: -42 },
    { x: 128, y: 108, dx: 58, dy: -44, rot: 46 },
    { x: 106, y: 128, dx: -62, dy: 46, rot: -58 },
    { x: 132, y: 128, dx: 60, dy: 50, rot: 54 },
  ];
  const shardEls = shards.map((sh) => {
    const wrap = createSvgEl('g', { transform: `translate(${sh.x} ${sh.y})` });
    const poly = createSvgEl('polygon', {
      points: '0,-9 8,4 -7,8',
      fill: CRIMSON_SEAL,
      stroke: CRIMSON_BRIGHT,
      'stroke-width': 1.2,
    });
    wrap.appendChild(poly);
    crackSvg.appendChild(wrap);
    return { el: poly, sh };
  });
  mount.appendChild(crackSvg);

  if (reduced) {
    waits.push(
      finishAnimSafe(
        trackAnim(crackSvg.animate([{ opacity: 0.9 }, { opacity: 0 }], { duration: 150, fill: 'forwards' })),
      ),
    );
  } else {
    waits.push(
      finishAnimSafe(
        trackAnim(
          crackSvg.animate(
            [{ transform: 'translate(-50%, -50%) scale(0.85)', opacity: 1 }, { transform: 'translate(-50%, -50%) scale(1.18)', opacity: 0 }],
            { duration: 300, easing: 'ease-out', fill: 'forwards' },
          ),
        ),
      ),
    );
    for (const { el, sh } of shardEls) {
      waits.push(
        finishAnimSafe(
          trackAnim(
            el.animate(
              [
                { transform: 'translate(0px, 0px) rotate(0deg) scale(1)', opacity: 1 },
                { transform: `translate(${sh.dx}px, ${sh.dy}px) rotate(${sh.rot}deg) scale(0.4)`, opacity: 0 },
              ],
              { duration: 320, easing: 'cubic-bezier(0.22, 1, 0.36, 1)', fill: 'forwards' },
            ),
          ),
        ),
      );
    }
  }

  // 2. 原地 3D Y 轴 360° 净化自旋（保持正立可读，绝不倒置 180°）
  if (spinTarget) {
    const spinAnim = trackAnim(
      reduced
        ? spinTarget.animate([{ opacity: 0.65 }, { opacity: 1 }], { duration: 150, easing: 'ease-out' })
        : spinTarget.animate(
            [
              { transform: 'perspective(1100px) rotateY(0deg) scale(1)' },
              { transform: 'perspective(1100px) rotateY(180deg) scale(1.06)', offset: 0.46 },
              { transform: 'perspective(1100px) rotateY(360deg) scale(1)' },
            ],
            { duration: 480, delay: 60, easing: 'cubic-bezier(0.22, 1, 0.36, 1)' },
          ),
    );
    waits.push(finishAnimSafe(spinAnim));
  }

  // 3. 金色星仪光环冲击波
  const shockSvg = createSvgEl('svg', {
    class: 'vfx-purify-shockwave vfx-transient',
    viewBox: '0 0 240 240',
    'aria-hidden': 'true',
  });
  shockSvg.appendChild(createSvgEl('circle', { cx: 120, cy: 120, r: 94, fill: 'none', stroke: BRASS_BRIGHT, 'stroke-width': 3.5 }));
  shockSvg.appendChild(createSvgEl('circle', { cx: 120, cy: 120, r: 74, fill: 'none', stroke: suitColor, 'stroke-width': 2.2, 'stroke-dasharray': '10 6' }));
  mount.appendChild(shockSvg);

  waits.push(
    finishAnimSafe(
      trackAnim(
        shockSvg.animate(
          reduced
            ? [{ opacity: 0.75 }, { opacity: 0 }]
            : [
                { transform: 'translate(-50%, -50%) scale(0.35)', opacity: 0.95 },
                { transform: 'translate(-50%, -50%) scale(1.42)', opacity: 0 },
              ],
          { duration: reduced ? 150 : 460, delay: reduced ? 0 : 120, easing: 'cubic-bezier(0.16, 1, 0.3, 1)', fill: 'both' },
        ),
      ),
    ),
  );

  // 4. 「正位 · 已净化!」浮标
  const badge = document.createElement('div');
  badge.className = 'vfx-purify-badge vfx-transient';
  badge.textContent = '正位 · 已净化!';
  mount.appendChild(badge);
  waits.push(
    finishAnimSafe(
      trackAnim(
        badge.animate(
          reduced
            ? [{ opacity: 0 }, { opacity: 1, offset: 0.25 }, { opacity: 0 }]
            : [
                { transform: 'translate(-50%, 10px) scale(0.84)', opacity: 0 },
                { transform: 'translate(-50%, -14px) scale(1.06)', opacity: 1, offset: 0.28 },
                { transform: 'translate(-50%, -36px) scale(1)', opacity: 0 },
              ],
          { duration: reduced ? 155 : 620, delay: reduced ? 0 : 140, easing: 'cubic-bezier(0.22, 1, 0.36, 1)', fill: 'both' },
        ),
      ),
    ),
  );

  await Promise.all(waits);
  crackSvg.remove();
  shockSvg.remove();
  badge.remove();
  cleanup();
  if (epoch !== vfxEpoch) return;
}

async function playEnemyBlock(
  ev: Extract<CombatEvent, { kind: 'enemy_block' }>,
  before: CombatRectSnapshot,
  root: ParentNode,
  epoch: number,
): Promise<void> {
  const { mount, cleanup } = spawnEnemyFxMount(root, before, ev.enemyUid);
  const ripple = document.createElement('div');
  ripple.className = 'vfx-shield-ripple vfx-transient';
  mount.appendChild(ripple);
  const reduced = isReducedMotion();

  const rAnim = trackAnim(
    ripple.animate(
      reduced
        ? [{ opacity: 0.7 }, { opacity: 0 }]
        : [
            { transform: 'scale(0.94)', opacity: 0.9 },
            { transform: 'scale(1.12)', opacity: 0 },
          ],
      { duration: reduced ? 140 : 320, easing: 'ease-out', fill: 'forwards' },
    ),
  );
  await Promise.all([
    finishAnimSafe(rAnim),
    spawnFloatingPopup(mount, `+${ev.amount} 格挡`, 'is-block', 0, -6, 460),
  ]);
  ripple.remove();
  cleanup();
  if (epoch !== vfxEpoch) return;
}

function spawnPlayerCrimsonSlash(overlay: HTMLElement): Promise<void> {
  const svg = createSvgEl('svg', {
    class: 'vfx-player-slash-svg vfx-transient',
    viewBox: '0 0 220 160',
    'aria-hidden': 'true',
  });
  const slashGroup = createSvgEl('g');
  slashGroup.appendChild(
    createSvgEl('path', {
      d: 'M 204 16 Q 112 64 16 144 Q 124 88 204 16 Z',
      fill: CRIMSON_BRIGHT,
    }),
  );
  slashGroup.appendChild(
    createSvgEl('path', {
      d: 'M 192 22 Q 112 70 28 136',
      fill: 'none',
      stroke: '#ffdcd3',
      'stroke-width': 3.2,
      'stroke-linecap': 'round',
    }),
  );
  slashGroup.appendChild(
    createSvgEl('path', {
      d: 'M 176 44 Q 116 86 48 134',
      fill: 'none',
      stroke: CRIMSON_SEAL,
      'stroke-width': 2.2,
      'stroke-linecap': 'round',
      opacity: '0.85',
    }),
  );
  svg.appendChild(slashGroup);

  const sparkDefs = [
    { x: 112, y: 78, dx: -44, dy: 28 },
    { x: 120, y: 72, dx: 42, dy: -26 },
    { x: 96, y: 92, dx: -36, dy: -24 },
    { x: 132, y: 66, dx: 36, dy: 28 },
  ];
  const sparkTasks: Promise<void>[] = [];
  for (const sp of sparkDefs) {
    const line = createSvgEl('polygon', {
      points: `${sp.x - 8},${sp.y} ${sp.x},${sp.y - 2.4} ${sp.x + 8},${sp.y} ${sp.x},${sp.y + 2.4}`,
      fill: '#ffd8ce',
    });
    svg.appendChild(line);
    sparkTasks.push(
      finishAnimSafe(
        trackAnim(
          line.animate(
            [
              { transform: 'translate(0px, 0px) scale(1)', opacity: 1 },
              { transform: `translate(${sp.dx}px, ${sp.dy}px) scale(0.35)`, opacity: 0 },
            ],
            { duration: 240, easing: 'cubic-bezier(0.22, 1, 0.36, 1)', fill: 'forwards' },
          ),
        ),
      ),
    );
  }

  overlay.appendChild(svg);
  const slashAnim = trackAnim(
    slashGroup.animate(
      [
        { transform: 'translate(22px, -16px) scale(0.42)', opacity: 0.2 },
        { transform: 'translate(0px, 0px) scale(1.06)', opacity: 1, offset: 0.4 },
        { transform: 'translate(-12px, 8px) scale(1.14)', opacity: 0 },
      ],
      { duration: 230, easing: 'cubic-bezier(0.16, 1, 0.3, 1)', fill: 'forwards' },
    ),
  );
  return Promise.all([finishAnimSafe(slashAnim), ...sparkTasks]).then(() => svg.remove());
}

function spawnPlayerEdgePulse(): Promise<void> {
  document.getElementById('vfx-player-hit-edge')?.remove();
  const edge = document.createElement('div');
  edge.id = 'vfx-player-hit-edge';
  edge.className = 'vfx-transient';
  ensureVfxStage().appendChild(edge);
  const anim = trackAnim(
    edge.animate(
      [{ opacity: 0 }, { opacity: 0.9, offset: 0.25 }, { opacity: 0 }],
      { duration: 280, easing: 'ease-out', fill: 'forwards' },
    ),
  );
  return finishAnimSafe(anim).then(() => edge.remove());
}

function spawnWardDeflectSparks(overlay: HTMLElement): Promise<void> {
  const svg = createSvgEl('svg', {
    class: 'vfx-ward-sparks-svg vfx-transient',
    viewBox: '0 0 220 160',
    'aria-hidden': 'true',
  });
  const center = createSvgEl('g', { transform: 'translate(110 80)' });
  const hex = createSvgEl('polygon', {
    points: '0,-56 50,-28 50,28 0,56 -50,28 -50,-28',
    fill: 'rgba(99, 216, 203, 0.14)',
    stroke: '#63d8cb',
    'stroke-width': 2.4,
  });
  const innerDiamond = createSvgEl('polygon', {
    points: '0,-40 36,0 0,40 -36,0',
    fill: 'none',
    stroke: BRASS_BRIGHT,
    'stroke-width': 1.8,
  });
  center.append(hex, innerDiamond);
  svg.appendChild(center);

  const shardDefs = [
    { dx: -68, dy: -36, rot: -55, fill: '#63d8cb' },
    { dx: 70, dy: -34, rot: 58, fill: BRASS_BRIGHT },
    { dx: -74, dy: 28, rot: -75, fill: BRASS_BRIGHT },
    { dx: 72, dy: 30, rot: 72, fill: '#63d8cb' },
    { dx: 0, dy: -66, rot: 45, fill: '#c2fbf3' },
    { dx: 0, dy: 64, rot: -45, fill: BRASS_BRIGHT },
  ];
  const tasks: Promise<void>[] = [];
  for (const sh of shardDefs) {
    const poly = createSvgEl('polygon', {
      points: '-6,0 0,-3.5 6,0 0,3.5',
      fill: sh.fill,
    });
    center.appendChild(poly);
    tasks.push(
      finishAnimSafe(
        trackAnim(
          poly.animate(
            [
              { transform: 'translate(0px, 0px) rotate(0deg) scale(1.1)', opacity: 1 },
              { transform: `translate(${sh.dx}px, ${sh.dy}px) rotate(${sh.rot}deg) scale(0.35)`, opacity: 0 },
            ],
            { duration: 280, easing: 'cubic-bezier(0.22, 1, 0.36, 1)', fill: 'forwards' },
          ),
        ),
      ),
    );
  }

  overlay.appendChild(svg);
  const frameAnim = trackAnim(
    center.animate(
      [
        { transform: 'translate(110px, 80px) scale(0.74)', opacity: 0.2 },
        { transform: 'translate(110px, 80px) scale(1.06)', opacity: 1, offset: 0.35 },
        { transform: 'translate(110px, 80px) scale(1.16)', opacity: 0 },
      ],
      { duration: 290, easing: 'ease-out', fill: 'forwards' },
    ),
  );
  return Promise.all([finishAnimSafe(frameAnim), ...tasks]).then(() => svg.remove());
}

async function playEnemyAct(
  ev: Extract<CombatEvent, { kind: 'enemy_act' }>,
  before: CombatRectSnapshot,
  root: ParentNode,
  epoch: number,
  bgTasks: Promise<void>[],
): Promise<void> {
  const enemyEl = findEnemyEl(root, ev.enemyUid);
  const monsterImg = enemyEl?.querySelector('.enemy-monster-img');
  const lungeTarget = monsterImg instanceof HTMLElement ? monsterImg : enemyEl;
  const targetRect = getActorRectOrFallback(root, before, 'fool');
  const enemyRect = enemyEl?.getBoundingClientRect() ?? before.enemies.get(ev.enemyUid);
  const reduced = isReducedMotion();

  if (ev.moveName) {
    const { mount, cleanup } = spawnEnemyFxMount(root, before, ev.enemyUid);
    bgTasks.push(spawnFloatingPopup(mount, ev.moveName, 'is-move-tag', 0, -28, 440).then(cleanup));
  }

  if (lungeTarget && (ev.intent === 'attack' || ev.dmg > 0) && enemyRect) {
    if (reduced) {
      const rPulse = trackAnim(lungeTarget.animate([{ opacity: 0.7 }, { opacity: 1 }], { duration: 130, easing: 'ease-out' }));
      await finishAnimSafe(rPulse).then(() => cancelAnimSafe(rPulse));
      return;
    }

    // 1. ~95ms 猩红掠食蓄力警示光晕 + 微幅后拉蓄势
    const { mount: teleMount, cleanup: teleCleanup } = spawnEnemyFxMount(root, before, ev.enemyUid);
    const teleGlow = document.createElement('div');
    teleGlow.className = 'vfx-predatory-telegraph vfx-transient';
    teleMount.appendChild(teleGlow);
    const teleRingAnim = trackAnim(
      teleGlow.animate(
        [
          { transform: 'scale(0.84)', opacity: 0 },
          { transform: 'scale(1.04)', opacity: 0.95, offset: 0.55 },
          { transform: 'scale(1.12)', opacity: 0 },
        ],
        { duration: 145, easing: 'ease-out', fill: 'forwards' },
      ),
    );
    bgTasks.push(finishAnimSafe(teleRingAnim).then(() => { teleGlow.remove(); teleCleanup(); }));

    const pullback = trackAnim(
      lungeTarget.animate(
        [
          { transform: 'translate3d(0px, 0px, 0px) rotate(0deg) scale(1)', filter: 'brightness(1)' },
          {
            transform: 'translate3d(16px, -3px, 0px) rotate(3deg) scale(0.97)',
            filter: 'brightness(1.22) drop-shadow(0 0 18px rgba(224, 123, 105, 0.92))',
          },
        ],
        { duration: 95, easing: 'ease-out', fill: 'forwards' },
      ),
    );
    await waitMs(95, epoch);
    cancelAnimSafe(pullback);
    if (epoch !== vfxEpoch) return;

    // 2. 朝向 [data-player-actor="fool"] 猛烈扑击
    const eC = rectCenter(enemyRect);
    const tC = rectCenter(targetRect);
    const lx = tC.x <= eC.x ? -62 : 62;
    const ly = Math.max(-18, Math.min(18, (tC.y - eC.y) * 0.16));

    const lunge = trackAnim(
      lungeTarget.animate(
        [
          { transform: 'translate3d(12px, -2px, 0px) scale(0.98)' },
          { transform: `translate3d(${lx}px, ${ly.toFixed(1)}px, 0px) scale(1.08)`, offset: 0.38 },
          { transform: 'translate3d(0px, 0px, 0px) scale(1)' },
        ],
        { duration: 260, easing: 'cubic-bezier(0.22, 1, 0.36, 1)' },
      ),
    );
    bgTasks.push(finishAnimSafe(lunge).then(() => cancelAnimSafe(lunge)));
    await waitMs(105, epoch);
  } else if (lungeTarget) {
    const pulse = trackAnim(
      lungeTarget.animate(
        reduced
          ? [{ opacity: 0.75 }, { opacity: 1 }]
          : [{ transform: 'scale(1)' }, { transform: 'scale(1.04)', offset: 0.5 }, { transform: 'scale(1)' }],
        { duration: reduced ? 120 : 220, easing: 'ease-out' },
      ),
    );
    await finishAnimSafe(pulse).then(() => cancelAnimSafe(pulse));
  }
}

async function playSinglePlayerHit(
  ev: Extract<CombatEvent, { kind: 'player_hit' }>,
  hitIndex: number,
  before: CombatRectSnapshot,
  root: ParentNode,
  epoch: number,
): Promise<void> {
  sfx.playPlayerHit(ev.hpLost, ev.blocked);
  const hudEl = getPlayerHudEl(root);
  const hudRect = getHudRectOrFallback(root, before);
  const overlay = createOverlayForRect(hudRect);
  const foolEl = getPlayerActorEl(root, 'fool');
  const foolTarget = foolEl ? spawnFoolFxOverlay(root, before) : null;
  const reduced = isReducedMotion();
  const waits: Promise<void>[] = [];

  if (ev.blocked > 0) {
    const existingRipple = hudEl?.querySelector('.shield-ripple');
    const rippleTarget =
      existingRipple instanceof HTMLElement
        ? existingRipple
        : (() => {
            const r = document.createElement('div');
            r.className = 'vfx-shield-ripple shield-ripple vfx-transient';
            overlay.appendChild(r);
            return r;
          })();
    waits.push(
      finishAnimSafe(
        trackAnim(
          rippleTarget.animate(
            reduced
              ? [{ opacity: 0.75 }, { opacity: 0 }]
              : [
                  { transform: 'scale(0.95)', opacity: 0.92 },
                  { transform: 'scale(1.14)', opacity: 0 },
                ],
            { duration: reduced ? 140 : 360, easing: 'ease-out', fill: existingRipple ? 'none' : 'forwards' },
          ),
        ),
      ),
    );
    if (!reduced) {
      waits.push(spawnWardDeflectSparks(overlay));
    }
    if (foolTarget) {
      const fRipple = document.createElement('div');
      fRipple.className = 'vfx-shield-ripple vfx-transient';
      foolTarget.el.appendChild(fRipple);
      waits.push(
        finishAnimSafe(
          trackAnim(
            fRipple.animate(
              reduced
                ? [{ opacity: 0.75 }, { opacity: 0 }]
                : [{ transform: 'scale(0.92)', opacity: 0.92 }, { transform: 'scale(1.16)', opacity: 0 }],
              { duration: reduced ? 140 : 340, easing: 'ease-out', fill: 'forwards' },
            ),
          ),
        ),
      );
      if (!reduced) {
        waits.push(spawnWardDeflectSparks(foolTarget.el));
        if (ev.hpLost <= 0) {
          const brace = trackAnim(
            foolTarget.actorEl!.animate(
              [
                { transform: 'translate3d(0px, 0px, 0px) scale(1)' },
                { transform: 'translate3d(-7px, 0px, 0px) scale(1.02)', offset: 0.35 },
                { transform: 'translate3d(0px, 0px, 0px) scale(1)' },
              ],
              { duration: 170, easing: 'ease-out' },
            ),
          );
          waits.push(finishAnimSafe(brace).then(() => cancelAnimSafe(brace)));
        }
      }
    }
    waits.push(spawnFloatingPopup(overlay, `格挡 -${ev.blocked}`, 'is-block', hitIndex % 2 === 0 ? -10 : 12, -8, 520));
  }

  if (ev.hpLost > 0) {
    const flash = document.createElement('div');
    flash.className = 'vfx-crimson-flash vfx-transient';
    overlay.appendChild(flash);
    waits.push(
      finishAnimSafe(
        trackAnim(flash.animate([{ opacity: 0 }, { opacity: 0.9, offset: 0.35 }, { opacity: 0 }], { duration: reduced ? 140 : 250, fill: 'forwards' })),
      ),
    );
    if (!reduced) {
      waits.push(spawnPlayerCrimsonSlash(overlay));
      waits.push(spawnPlayerEdgePulse());
    }
    if (foolTarget) {
      const fFlash = document.createElement('div');
      fFlash.className = 'vfx-crimson-flash vfx-transient';
      foolTarget.el.appendChild(fFlash);
      waits.push(
        finishAnimSafe(
          trackAnim(fFlash.animate([{ opacity: 0 }, { opacity: 0.88, offset: 0.35 }, { opacity: 0 }], { duration: reduced ? 140 : 240, fill: 'forwards' })),
        ),
      );
      if (!reduced) {
        waits.push(spawnPlayerCrimsonSlash(foolTarget.el));
        const recoil = trackAnim(
          foolTarget.actorEl!.animate(
            [
              { transform: 'translate3d(0px, 0px, 0px) rotate(0deg) scale(1)' },
              { transform: 'translate3d(-22px, 3px, 0px) rotate(-6deg) scale(0.95)', offset: 0.24 },
              { transform: 'translate3d(5px, 0px, 0px) rotate(1.5deg) scale(1.01)', offset: 0.64 },
              { transform: 'translate3d(0px, 0px, 0px) rotate(0deg) scale(1)' },
            ],
            { duration: 240, easing: 'cubic-bezier(0.22, 1, 0.36, 1)' },
          ),
        );
        waits.push(finishAnimSafe(recoil).then(() => cancelAnimSafe(recoil)));
      }
    }
    if (hudEl && !reduced) {
      const shake = trackAnim(
        hudEl.animate(
          [
            { transform: 'translate3d(0px, 0px, 0px)' },
            { transform: 'translate3d(-7px, 2px, 0px)', offset: 0.25 },
            { transform: 'translate3d(5px, -1px, 0px)', offset: 0.6 },
            { transform: 'translate3d(0px, 0px, 0px)' },
          ],
          { duration: 190, easing: 'ease-out' },
        ),
      );
      waits.push(finishAnimSafe(shake).then(() => cancelAnimSafe(shake)));
    }
    waits.push(spawnFloatingPopup(overlay, `-${ev.hpLost}`, 'is-hp-loss', 8, ev.blocked > 0 ? 16 : -4, 540));
  }

  await Promise.all(waits);
  overlay.remove();
  foolTarget?.cleanup();
  if (epoch !== vfxEpoch) return;
}

async function playPlayerHitBatch(
  batch: Extract<CombatEvent, { kind: 'player_hit' }>[],
  before: CombatRectSnapshot,
  root: ParentNode,
  epoch: number,
  bgTasks: Promise<void>[],
): Promise<void> {
  if (!batch.length) return;
  const reduced = isReducedMotion();
  const stagger = reduced ? 40 : 85;
  const list: Promise<void>[] = [];

  for (let i = 0; i < batch.length; i += 1) {
    if (epoch !== vfxEpoch) return;
    const p = playSinglePlayerHit(batch[i], i, before, root, epoch);
    list.push(p);
    bgTasks.push(p);
    if (i < batch.length - 1) await waitMs(stagger, epoch);
  }
  await Promise.race([Promise.all(list), waitMs(reduced ? 140 : 220, epoch)]);
}

async function playPlayerBlock(
  amount: number,
  before: CombatRectSnapshot,
  root: ParentNode,
  epoch: number,
  bgTasks: Promise<void>[],
): Promise<void> {
  sfx.playBlock(amount);
  const hudRect = getHudRectOrFallback(root, before);
  const overlay = createOverlayForRect(hudRect);
  const reduced = isReducedMotion();
  const tasks: Promise<void>[] = [];

  // 1. Fool sprite brace/lift + hex ward shield flash right over Fool
  const foolEl = getPlayerActorEl(root, 'fool');
  if (foolEl) {
    tasks.push(animateActorBraceLift(foolEl, reduced));
    const foolTarget = spawnFoolFxOverlay(root, before);
    tasks.push(spawnHexWardOverlay(foolTarget.el, reduced, false).then(() => foolTarget.cleanup()));
  }

  // 2. Hex ward barrier + shimmer over [data-player-hud] + block popup
  tasks.push(spawnHexWardOverlay(overlay, reduced, true));
  tasks.push(spawnFloatingPopup(overlay, `+${amount} 格挡`, 'is-block', 0, -8, 480));
  bgTasks.push(Promise.all(tasks).then(() => overlay.remove()));
  await waitMs(reduced ? 50 : 90, epoch);
}

async function playPlayerHeal(
  amount: number,
  before: CombatRectSnapshot,
  root: ParentNode,
  epoch: number,
  bgTasks: Promise<void>[],
): Promise<void> {
  const hudRect = getHudRectOrFallback(root, before);
  const overlay = createOverlayForRect(hudRect);
  const reduced = isReducedMotion();
  const tasks: Promise<void>[] = [];

  // Soft emerald-gold glow around [data-player-hud]
  const glow = document.createElement('div');
  glow.className = 'vfx-heal-glow vfx-transient';
  overlay.appendChild(glow);
  tasks.push(
    finishAnimSafe(
      trackAnim(
        glow.animate(
          [{ opacity: 0 }, { opacity: 0.92, offset: 0.35 }, { opacity: 0 }],
          { duration: reduced ? 150 : 420, easing: 'ease-out', fill: 'forwards' },
        ),
      ),
    ),
  );

  // Rising emerald-gold vitality motes
  if (!reduced) {
    const moteCount = 8;
    for (let i = 0; i < moteCount; i += 1) {
      const mote = createSvgEl('svg', {
        class: 'vfx-vital-mote vfx-transient',
        viewBox: '0 0 16 16',
        width: 14,
        height: 14,
        'aria-hidden': 'true',
      });
      const px = hudRect.left + 14 + ((hudRect.width - 28) * (i + 0.5)) / moteCount;
      const py = hudRect.bottom - 12 - (i % 3) * 10;
      mote.style.left = `${(px - 7).toFixed(1)}px`;
      mote.style.top = `${(py - 7).toFixed(1)}px`;

      const fill = i % 3 === 0 ? EMERALD_VITAL : i % 3 === 1 ? '#63d8cb' : BRASS_BRIGHT;
      mote.appendChild(
        i % 2 === 0
          ? createStarPolygon(8, 8, 6.2, fill, '0.96')
          : createSvgEl('circle', { cx: 8, cy: 8, r: 3.4, fill, opacity: '0.95' }),
      );
      ensureVfxStage().appendChild(mote);

      const driftX = (i % 2 === 0 ? -1 : 1) * (6 + (i % 3) * 4);
      const riseY = -36 - (i % 4) * 11;
      tasks.push(
        finishAnimSafe(
          trackAnim(
            mote.animate(
              [
                { transform: 'translate(0px, 4px) scale(0.4)', opacity: 0 },
                { transform: `translate(${(driftX * 0.4).toFixed(1)}px, ${(riseY * 0.45).toFixed(1)}px) scale(1.12)`, opacity: 1, offset: 0.35 },
                { transform: `translate(${driftX.toFixed(1)}px, ${riseY.toFixed(1)}px) scale(0.4)`, opacity: 0 },
              ],
              { duration: 450, delay: i * 28, easing: 'cubic-bezier(0.22, 1, 0.36, 1)', fill: 'both' },
            ),
          ),
        ).then(() => mote.remove()),
      );
    }
  }

  tasks.push(spawnFloatingPopup(overlay, `+${amount} 生命`, 'is-heal', 0, -8, 480));
  bgTasks.push(Promise.all(tasks).then(() => overlay.remove()));
  await waitMs(reduced ? 50 : 90, epoch);
}

function playChainUp(
  ev: Extract<CombatEvent, { kind: 'chain_up' }>,
  root: ParentNode,
): Promise<void> {
  const compass = root.querySelector('[data-chain-compass]');
  const reduced = isReducedMotion();
  const pal = SUIT_VFX[ev.suit] ?? SUIT_VFX.none;
  const tasks: Promise<void>[] = [];

  tasks.push(pulseSingleTarget(compass));

  if (compass instanceof HTMLElement) {
    const r = compass.getBoundingClientRect();
    if (r.width > 0 && r.height > 0) {
      const pad = 34;
      const box = createOverlayForRect(new DOMRect(r.left - pad, r.top - pad, r.width + pad * 2, r.height + pad * 2));
      const svg = createSvgEl('svg', {
        class: 'vfx-chain-ring-svg vfx-transient',
        viewBox: '0 0 160 160',
        'aria-hidden': 'true',
      });
      const centerGroup = createSvgEl('g', { transform: 'translate(80 80)' });
      const ring = createSvgEl('circle', {
        cx: 0,
        cy: 0,
        r: 44,
        fill: 'none',
        stroke: pal.primary,
        'stroke-width': 3,
      });
      centerGroup.appendChild(ring);

      if (ev.count >= 3) {
        centerGroup.appendChild(
          createSvgEl('circle', {
            cx: 0,
            cy: 0,
            r: 56,
            fill: 'none',
            stroke: BRASS_BRIGHT,
            'stroke-width': 1.8,
            'stroke-dasharray': '8 6',
          }),
        );
      }

      const sparkles: { el: SVGElement; dx: number; dy: number }[] = [];
      if (!reduced) {
        for (let k = 0; k < 6; k += 1) {
          const theta = (Math.PI * 2 * k) / 6 - Math.PI / 6;
          const dist = 56 + (k % 2) * 12;
          const dx = Math.cos(theta) * dist;
          const dy = Math.sin(theta) * dist;
          const star = createStarPolygon(0, 0, 5.5, k % 2 === 0 ? pal.bright : BRASS_BRIGHT, '0.96');
          centerGroup.appendChild(star);
          sparkles.push({ el: star, dx, dy });
        }
      }
      svg.appendChild(centerGroup);
      box.appendChild(svg);

      const ringWait = finishAnimSafe(
        trackAnim(
          ring.animate(
            reduced
              ? [{ opacity: 0.9 }, { opacity: 0 }]
              : [{ transform: 'scale(0.45)', opacity: 0.95 }, { transform: 'scale(1.48)', opacity: 0 }],
            { duration: reduced ? 140 : 340, easing: 'cubic-bezier(0.16, 1, 0.3, 1)', fill: 'forwards' },
          ),
        ),
      );
      const sparkWaits = sparkles.map((sp) =>
        finishAnimSafe(
          trackAnim(
            sp.el.animate(
              [
                { transform: 'translate(0px, 0px) scale(0.9)', opacity: 1 },
                { transform: `translate(${sp.dx.toFixed(1)}px, ${sp.dy.toFixed(1)}px) scale(0.35)`, opacity: 0 },
              ],
              { duration: 350, easing: 'cubic-bezier(0.22, 1, 0.36, 1)', fill: 'forwards' },
            ),
          ),
        ),
      );
      tasks.push(Promise.all([ringWait, ...sparkWaits]).then(() => box.remove()));
    }
  }

  if (ev.count >= 3 && !reduced) {
    document.getElementById('vfx-chain-edge-flash')?.remove();
    const edgeFlash = document.createElement('div');
    edgeFlash.id = 'vfx-chain-edge-flash';
    edgeFlash.style.border = `2px solid ${pal.primary}`;
    edgeFlash.style.boxShadow = `inset 0 0 72px ${pal.glow}, inset 0 0 18px ${pal.glow}`;
    ensureVfxStage().appendChild(edgeFlash);
    tasks.push(
      finishAnimSafe(
        trackAnim(
          edgeFlash.animate(
            [{ opacity: 0 }, { opacity: 0.88, offset: 0.25 }, { opacity: 0 }],
            { duration: 320, easing: 'ease-out', fill: 'forwards' },
          ),
        ),
      ).then(() => edgeFlash.remove()),
    );
  }

  return Promise.all(tasks).then(() => undefined);
}

function pulseSingleTarget(el: Element | null): Promise<void> {
  if (!(el instanceof HTMLElement)) return Promise.resolve();
  const reduced = isReducedMotion();
  const anim = trackAnim(
    el.animate(
      reduced
        ? [{ opacity: 0.62 }, { opacity: 1 }]
        : [
            { transform: 'scale(1)', opacity: 0.85 },
            { transform: 'scale(1.06)', opacity: 1, offset: 0.45 },
            { transform: 'scale(1)', opacity: 1 },
          ],
      { duration: reduced ? 140 : 340, easing: 'cubic-bezier(0.22, 1, 0.36, 1)' },
    ),
  );
  return finishAnimSafe(anim);
}

function playCelestialToast(pill: Element | null, title: string): Promise<void> {
  if (!(pill instanceof HTMLElement)) return Promise.resolve();
  ensureVfxStyles();
  const r = pill.getBoundingClientRect();
  if (r.width === 0 && r.height === 0) return Promise.resolve();
  const toast = document.createElement('div');
  toast.className = 'vfx-celestial-toast vfx-transient';
  toast.textContent = title;
  toast.style.left = `${Math.max(12, Math.min(window.innerWidth - 220, r.left))}px`;
  toast.style.top = `${Math.min(window.innerHeight - 40, r.bottom + 8)}px`;
  ensureVfxStage().appendChild(toast);

  const reduced = isReducedMotion();
  const anim = trackAnim(
    toast.animate(
      reduced
        ? [{ opacity: 0 }, { opacity: 1, offset: 0.2 }, { opacity: 0 }]
        : [
            { transform: 'translateY(-4px)', opacity: 0 },
            { transform: 'translateY(0px)', opacity: 1, offset: 0.22 },
            { transform: 'translateY(4px)', opacity: 0 },
          ],
      { duration: reduced ? 150 : 480, easing: 'ease-out', fill: 'forwards' },
    ),
  );
  return finishAnimSafe(anim).then(() => toast.remove());
}

const STATUS_VFX_META: Record<string, { label: string; color: string; border: string }> = {
  vulnerable: { label: '易伤', color: '#ff9e8a', border: '#cf5e4e' },
  weak: { label: '虚弱', color: '#d4b2f0', border: '#9164ba' },
  frail: { label: '脆弱', color: '#e8a898', border: '#a35d4e' },
  burn: { label: '灼烧', color: '#ff934f', border: '#d96b27' },
  mark: { label: '印记', color: '#6ad4ff', border: '#4a9cc2' },
  tide: { label: '潮汐', color: '#63d8cb', border: '#3e9e93' },
  sharpness: { label: '锋锐', color: '#f2d590', border: '#d6b267' },
  sharp: { label: '锋锐', color: '#f2d590', border: '#d6b267' },
  resolve: { label: '坚毅', color: '#7ae0b4', border: '#48a67c' },
  dodge: { label: '闪避', color: '#a8f0e4', border: '#58b5a6' },
  thorns: { label: '荆棘', color: '#e8b36b', border: '#b07a32' },
};

function spawnSingleStatusPill(
  ev: Extract<CombatEvent, { kind: 'status_apply' }>,
  stackIdx: number,
  before: CombatRectSnapshot,
  root: ParentNode,
  reduced: boolean,
): Promise<void> {
  if (ev.amount <= 0) return Promise.resolve();
  ensureVfxStyles();

  let anchorRect: DOMRect | null = null;
  let targetKey = 'player';
  if (ev.target === 'player') {
    anchorRect = getHudRectOrFallback(root, before);
  } else if (ev.enemyUid != null) {
    targetKey = `enemy:${ev.enemyUid}`;
    anchorRect = getEnemyTargetRect(root, before, ev.enemyUid);
  }
  if (!anchorRect || (anchorRect.width === 0 && anchorRect.height === 0)) {
    return Promise.resolve();
  }

  const meta = STATUS_VFX_META[ev.status] ?? {
    label: ev.status,
    color: '#f2ebe0',
    border: BRASS_DIM,
  };
  const pill = document.createElement('div');
  pill.className = 'vfx-status-pill vfx-transient';
  pill.setAttribute('data-status-target', targetKey);
  pill.textContent = `+${ev.amount} ${meta.label}`;
  pill.style.color = meta.color;
  pill.style.borderColor = meta.border;

  const xOffset = (stackIdx % 2 === 0 ? -1 : 1) * Math.min(24, stackIdx * 10);
  const cx = Math.max(70, Math.min(window.innerWidth - 70, anchorRect.left + anchorRect.width / 2 + xOffset));
  const baseTop = ev.target === 'player' ? anchorRect.top - 12 : anchorRect.top + 8;
  const topY = Math.max(54, baseTop - stackIdx * 26);

  pill.style.left = `${cx.toFixed(1)}px`;
  pill.style.top = `${topY.toFixed(1)}px`;
  ensureVfxStage().appendChild(pill);

  const anim = trackAnim(
    pill.animate(
      reduced
        ? [{ opacity: 0 }, { opacity: 1, offset: 0.25 }, { opacity: 0 }]
        : [
            { transform: 'translate(-50%, 6px) scale(0.84)', opacity: 0 },
            { transform: 'translate(-50%, -14px) scale(1.06)', opacity: 1, offset: 0.26 },
            { transform: 'translate(-50%, -32px) scale(0.98)', opacity: 0 },
          ],
      {
        duration: reduced ? 150 : 480,
        delay: reduced ? 0 : Math.min(180, stackIdx * 55),
        easing: 'cubic-bezier(0.22, 1, 0.36, 1)',
        fill: 'both',
      },
    ),
  );
  return finishAnimSafe(anim).then(() => pill.remove());
}

function playStatusApplyBatch(
  batch: Extract<CombatEvent, { kind: 'status_apply' }>[],
  before: CombatRectSnapshot,
  root: ParentNode,
  bgTasks: Promise<void>[],
): void {
  if (!batch.length) return;
  const reduced = isReducedMotion();
  const perTargetCount = new Map<string, number>();

  for (const ev of batch) {
    if (ev.amount <= 0) continue;
    const key = ev.target === 'player' ? 'player' : `enemy:${ev.enemyUid ?? 0}`;
    const existingDomCount = document.querySelectorAll(`.vfx-status-pill[data-status-target="${key}"]`).length;
    const seen = perTargetCount.get(key) ?? 0;
    perTargetCount.set(key, seen + 1);
    const stackIdx = existingDomCount + seen;
    bgTasks.push(spawnSingleStatusPill(ev, stackIdx, before, root, reduced));
  }
}

function playRelicTrigger(
  ev: Extract<CombatEvent, { kind: 'relic_trigger' }>,
  root: ParentNode,
  epoch: number,
): Promise<void> {
  if (epoch !== vfxEpoch) return Promise.resolve();
  ensureVfxStyles();
  const reduced = isReducedMotion();
  const tasks: Promise<void>[] = [];

  const selector = `[data-relic-id="${escapeAttrVal(ev.relicId)}"]`;
  const chipEl = root.querySelector(selector) ?? document.querySelector(selector);
  if (chipEl instanceof HTMLElement) {
    const pulse = trackAnim(
      chipEl.animate(
        reduced
          ? [{ opacity: 0.65 }, { opacity: 1 }]
          : [
              { transform: 'scale(1)' },
              { transform: 'scale(1.16)', offset: 0.38 },
              { transform: 'scale(1)' },
            ],
        { duration: reduced ? 145 : 360, easing: 'cubic-bezier(0.22, 1, 0.36, 1)' },
      ),
    );
    tasks.push(
      finishAnimSafe(pulse).then(() => {
        try {
          pulse.cancel();
        } catch {
          // ignore
        }
      }),
    );

    const r = chipEl.getBoundingClientRect();
    if (r.width > 0 && r.height > 0 && !reduced) {
      const ring = document.createElement('div');
      ring.className = 'vfx-relic-ring vfx-transient';
      const pad = 5;
      ring.style.left = `${(r.left - pad).toFixed(1)}px`;
      ring.style.top = `${(r.top - pad).toFixed(1)}px`;
      ring.style.width = `${(r.width + pad * 2).toFixed(1)}px`;
      ring.style.height = `${(r.height + pad * 2).toFixed(1)}px`;
      ensureVfxStage().appendChild(ring);

      const ringAnim = trackAnim(
        ring.animate(
          [
            { transform: 'scale(0.84)', opacity: 0.96 },
            { transform: 'scale(1.56)', opacity: 0 },
          ],
          { duration: 420, easing: 'cubic-bezier(0.16, 1, 0.3, 1)', fill: 'forwards' },
        ),
      );
      tasks.push(finishAnimSafe(ringAnim).then(() => ring.remove()));
    }
  }

  const topbar = root.querySelector('.ephemeris-bar, .topbar');
  const topBottom = topbar instanceof HTMLElement ? topbar.getBoundingClientRect().bottom : 44;
  const crestEl = root.querySelector('.party-crest');
  const crestRight = crestEl instanceof HTMLElement ? crestEl.getBoundingClientRect().right : 0;
  const minLeft = crestRight > 0 ? crestRight + 12 : 20;
  const chipRect = chipEl instanceof HTMLElement ? chipEl.getBoundingClientRect() : null;
  const preferredLeft = chipRect && chipRect.width > 0 ? Math.min(chipRect.left, minLeft + 36) : minLeft;
  const leftPx = Math.max(minLeft, Math.min(window.innerWidth - 220, preferredLeft));
  const activeRibbons = document.querySelectorAll('.vfx-relic-ribbon').length;
  const ribbon = document.createElement('div');
  ribbon.className = 'vfx-relic-ribbon vfx-transient';
  ribbon.textContent = `铭章触发 · ${ev.relicName}`;
  ribbon.style.left = `${leftPx.toFixed(1)}px`;
  ribbon.style.top = `${Math.max(48, topBottom + 6) + activeRibbons * 34}px`;
  ensureVfxStage().appendChild(ribbon);

  const ribAnim = trackAnim(
    ribbon.animate(
      reduced
        ? [{ opacity: 0 }, { opacity: 1, offset: 0.2 }, { opacity: 1, offset: 0.8 }, { opacity: 0 }]
        : [
            { transform: 'translateY(-6px)', opacity: 0 },
            { transform: 'translateY(0px)', opacity: 1, offset: 0.22 },
            { transform: 'translateY(0px)', opacity: 1, offset: 0.78 },
            { transform: 'translateY(-4px)', opacity: 0 },
          ],
      { duration: reduced ? 155 : 700, easing: 'ease-out', fill: 'forwards' },
    ),
  );
  tasks.push(finishAnimSafe(ribAnim).then(() => ribbon.remove()));

  return Promise.all(tasks).then(() => undefined);
}

export function captureCombatSnapshot(root: ParentNode = document): CombatRectSnapshot {
  const cards = new Map<number, { rect: DOMRect; cloneHtml?: string; width?: number; height?: number }>();
  const enemies = new Map<number, DOMRect>();

  for (const el of root.querySelectorAll('[data-card-uid]')) {
    if (!(el instanceof HTMLElement)) continue;
    const uid = Number(el.getAttribute('data-card-uid'));
    if (!Number.isFinite(uid)) continue;
    cards.set(uid, {
      rect: el.getBoundingClientRect(),
      cloneHtml: el.outerHTML,
      width: el.offsetWidth || undefined,
      height: el.offsetHeight || undefined,
    });
  }

  for (const el of root.querySelectorAll('[data-enemy-uid]')) {
    if (!(el instanceof HTMLElement)) continue;
    const uid = Number(el.getAttribute('data-enemy-uid'));
    if (!Number.isFinite(uid)) continue;
    enemies.set(uid, findEnemyStageEl(el).getBoundingClientRect());
  }

  const drawEl = root.querySelector('[data-pile="draw"]');
  const discardEl = root.querySelector('[data-pile="discard"]');
  const exhaustEl = root.querySelector('[data-pile="exhaust"]');
  const playerHudEl = root.querySelector('[data-player-hud]');
  const playerActorEl = root.querySelector('[data-player-actor="fool"]');
  const mainSpiritEl = root.querySelector('[data-player-actor="main"]');

  return {
    cards,
    enemies,
    drawPile: drawEl instanceof HTMLElement ? drawEl.getBoundingClientRect() : undefined,
    discardPile: discardEl instanceof HTMLElement ? discardEl.getBoundingClientRect() : undefined,
    exhaustPile: exhaustEl instanceof HTMLElement ? exhaustEl.getBoundingClientRect() : undefined,
    playerHud: playerHudEl instanceof HTMLElement ? playerHudEl.getBoundingClientRect() : undefined,
    playerActor: playerActorEl instanceof HTMLElement ? playerActorEl.getBoundingClientRect() : undefined,
    mainSpirit: mainSpiritEl instanceof HTMLElement ? mainSpiritEl.getBoundingClientRect() : undefined,
  };
}

export function bindHandInteractions(opts: {
  handEl: HTMLElement;
  items: HandInteractionItem[];
  selectedUid: number | null;
  onPlay: (uid: number, targetEnemyUid?: number) => void;
  onClickSelect: (uid: number) => void;
  onDragStateChange?: (dragging: boolean) => void;
  onTargetHoverChange?: (enemyUid: number | null) => void;
  onCancelAim?: () => void;
}): () => void {
  ensureVfxStyles();

  // 确保重复绑定同一手牌容器时先清理旧监听
  handControllers.get(opts.handEl)?.abort();
  const ac = new AbortController();
  const { signal } = ac;
  handControllers.set(opts.handEl, ac);

  const doc = getDoc(opts.handEl);
  let hoveredIdx = opts.items.findIndex((it) => {
    try {
      return it.slotEl.matches(':hover');
    } catch {
      return false;
    }
  });
  let focusedIdx = opts.items.findIndex((it) => {
    try {
      return doc.activeElement != null && it.slotEl.contains(doc.activeElement) && it.slotEl.matches(':focus-visible');
    } catch {
      return false;
    }
  });
  let dragState: ActiveAimState | null = null;
  let suppressClickUid: number | null = null;
  let lastReportedTargetUid: number | null = null;
  let rafId: number | null = null;
  let selMoveRafId: number | null = null;
  let selLastX: number | undefined;
  let selLastY: number | undefined;

  const selectedIdx = opts.selectedUid != null ? opts.items.findIndex((it) => it.uid === opts.selectedUid) : -1;
  const cachedEnemiesForSel: CachedEnemyHitbox[] = selectedIdx !== -1 ? buildCachedEnemies(doc) : [];
  let selActiveTargetUid: number | null = null;

  const cancelDrawAnim = (cardEl: HTMLElement) => {
    const da = drawAnimMap.get(cardEl);
    if (da) {
      drawAnimMap.delete(cardEl);
      cancelAnimSafe(da);
    }
  };

  const reportTargetHover = (uid: number | null) => {
    if (uid === lastReportedTargetUid) return;
    lastReportedTargetUid = uid;
    opts.onTargetHoverChange?.(uid);
  };

  const syncTargetedEnemyClass = (nextUid: number | null, enemiesList: CachedEnemyHitbox[], prevUid: number | null): number | null => {
    if (nextUid === prevUid) return prevUid;
    if (prevUid != null) {
      const prevEl = enemiesList.find((x) => x.uid === prevUid)?.el;
      prevEl?.classList.remove('is-targeted');
    } else {
      clearTargetedEnemies(doc);
    }
    if (nextUid != null) {
      const nextEl = enemiesList.find((x) => x.uid === nextUid)?.el;
      nextEl?.classList.add('is-targeted');
    }
    return nextUid;
  };

  const updateSpread = () => {
    const aimingIdx = dragState?.activeAim ? dragState.idx : -1;
    const active =
      aimingIdx !== -1
        ? aimingIdx
        : selectedIdx !== -1
          ? selectedIdx
          : hoveredIdx !== -1
            ? hoveredIdx
            : focusedIdx;

    opts.items.forEach((it, i) => {
      it.slotEl.classList.toggle('is-raised', i === active);
      it.slotEl.classList.toggle('is-aiming', i === aimingIdx || i === selectedIdx);
      if (active === -1 || i === active) {
        it.cardEl.style.setProperty('--push-x', '0px');
      } else if (i < active) {
        const dist = active - i;
        it.cardEl.style.setProperty('--push-x', dist === 1 ? '-20px' : '-10px');
      } else {
        const dist = i - active;
        it.cardEl.style.setProperty('--push-x', dist === 1 ? '20px' : '10px');
      }
    });
  };

  const drawSelectedFallbackArrow = (pointerX?: number, pointerY?: number) => {
    if (selectedIdx === -1 || dragState?.activeAim) return;
    const selItem = opts.items[selectedIdx];
    if (!selItem || !selItem.cardEl.isConnected) return;
    const r = selItem.cardEl.getBoundingClientRect();
    if (r.width === 0 && r.height === 0) return;
    const sx = r.left + r.width / 2;
    const sy = r.top + 14;

    if (pointerX != null && pointerY != null) {
      const hovered = hitTestCachedEnemies(cachedEnemiesForSel, pointerX, pointerY);
      if (hovered) {
        selActiveTargetUid = syncTargetedEnemyClass(hovered.uid, cachedEnemiesForSel, selActiveTargetUid);
        drawAimBezier(sx, sy, hovered.centerX, hovered.centerY, true, selItem.suit);
        reportTargetHover(hovered.uid);
      } else {
        selActiveTargetUid = syncTargetedEnemyClass(null, cachedEnemiesForSel, selActiveTargetUid);
        drawAimBezier(sx, sy, pointerX, pointerY, false, selItem.suit);
        reportTargetHover(null);
      }
      return;
    }

    const firstAlive = cachedEnemiesForSel[0];
    if (firstAlive) {
      selActiveTargetUid = syncTargetedEnemyClass(firstAlive.uid, cachedEnemiesForSel, selActiveTargetUid);
      drawAimBezier(sx, sy, firstAlive.centerX, firstAlive.centerY, true, selItem.suit);
    } else {
      selActiveTargetUid = syncTargetedEnemyClass(null, cachedEnemiesForSel, selActiveTargetUid);
      const center = getCenterTablePoint(doc);
      drawAimBezier(sx, sy, center.x, center.y, false, selItem.suit);
    }
  };

  const flushDragFrame = () => {
    const ds = dragState;
    if (!ds || !ds.activeAim || signal.aborted) return;
    ds.aimRafId = null;

    if (ds.item.needsTarget) {
      const hit = hitTestCachedEnemies(ds.cachedEnemies, ds.lastClientX, ds.lastClientY);
      if (hit) {
        ds.activeTargetUid = syncTargetedEnemyClass(hit.uid, ds.cachedEnemies, ds.activeTargetUid);
        drawAimBezier(ds.cardOriginX, ds.cardOriginY, hit.centerX, hit.centerY, true, ds.item.suit);
        reportTargetHover(hit.uid);
      } else {
        ds.activeTargetUid = syncTargetedEnemyClass(null, ds.cachedEnemies, ds.activeTargetUid);
        drawAimBezier(ds.cardOriginX, ds.cardOriginY, ds.lastClientX, ds.lastClientY, false, ds.item.suit);
        reportTargetHover(null);
      }
    } else {
      ds.activeTargetUid = syncTargetedEnemyClass(null, ds.cachedEnemies, ds.activeTargetUid);
      reportTargetHover(null);
      const dy = ds.lastClientY - ds.startY;
      const playReady = ds.lastClientY < ds.deckThreshold || dy < -72;
      if (playReady) {
        drawAimBezier(ds.cardOriginX, ds.cardOriginY, ds.centerPoint.x, ds.centerPoint.y, true, ds.item.suit);
      } else {
        drawAimBezier(ds.cardOriginX, ds.cardOriginY, ds.lastClientX, ds.lastClientY, false, ds.item.suit);
      }
    }
  };

  const endAimVisuals = (notifyDragEnd: boolean) => {
    if (notifyDragEnd) opts.onDragStateChange?.(false);
    reportTargetHover(null);
    clearAimSvg();
    clearTargetedEnemies(doc);
    selActiveTargetUid = null;
    updateSpread();
  };

  const cancelAimFromRightClick = () => {
    const ds = dragState;
    if (ds) {
      if (ds.aimRafId != null) {
        window.cancelAnimationFrame(ds.aimRafId);
        ds.aimRafId = null;
      }
      dragState = null;
      try {
        if (ds.item.slotEl.hasPointerCapture(ds.pointerId)) {
          ds.item.slotEl.releasePointerCapture(ds.pointerId);
        }
      } catch {
        // ignore
      }
      suppressClickUid = ds.item.uid;
      scheduleTimer(() => {
        if (suppressClickUid === ds.item.uid) suppressClickUid = null;
      }, 120);
    }
    lastReportedTargetUid = null;
    endAimVisuals(true);
    if (selectedIdx !== -1) {
      opts.items[selectedIdx]?.slotEl.classList.remove('is-aiming', 'is-raised');
    }
    opts.onTargetHoverChange?.(null);
    opts.onCancelAim?.();
    sfx.playCancel();
  };

  opts.items.forEach((item, idx) => {
    item.slotEl.addEventListener(
      'pointerenter',
      () => {
        if (dragState?.activeAim) return;
        cancelDrawAnim(item.cardEl);
        if (hoveredIdx !== idx) {
          hoveredIdx = idx;
          sfx.playCardHover();
          updateSpread();
        }
      },
      { signal },
    );
    item.slotEl.addEventListener(
      'pointermove',
      () => {
        if (dragState?.activeAim || hoveredIdx === idx) return;
        cancelDrawAnim(item.cardEl);
        hoveredIdx = idx;
        sfx.playCardHover();
        updateSpread();
      },
      { signal },
    );
    item.slotEl.addEventListener(
      'pointerleave',
      () => {
        if (hoveredIdx === idx) {
          hoveredIdx = -1;
          updateSpread();
        }
      },
      { signal },
    );
    item.slotEl.addEventListener(
      'focusin',
      () => {
        try {
          if (!item.slotEl.matches(':focus-visible')) return;
        } catch {
          return;
        }
        cancelDrawAnim(item.cardEl);
        focusedIdx = idx;
        updateSpread();
      },
      { signal },
    );
    item.slotEl.addEventListener(
      'focusout',
      (e: FocusEvent) => {
        const next = e.relatedTarget as Node | null;
        if (next && item.slotEl.contains(next)) return;
        if (focusedIdx === idx) {
          focusedIdx = -1;
          updateSpread();
        }
      },
      { signal },
    );

    item.slotEl.addEventListener(
      'pointerdown',
      (e: PointerEvent) => {
        sfx.unlockAudio();
        if (e.button !== 0 && e.pointerType === 'mouse') return;
        if (!item.playable) return;
        cancelDrawAnim(item.cardEl);
        const cardRect = item.cardEl.getBoundingClientRect();
        const slotRect = item.slotEl.getBoundingClientRect();
        const isRaisedNow = item.slotEl.classList.contains('is-raised');
        const originX = slotRect.width > 0 ? slotRect.left + slotRect.width / 2 : cardRect.left + cardRect.width / 2;
        const originY = isRaisedNow ? cardRect.top + 14 : Math.max(12, slotRect.bottom - 214 * 1.04 - 8);
        dragState = {
          item,
          idx,
          startX: e.clientX,
          startY: e.clientY,
          pointerId: e.pointerId,
          moved: false,
          activeAim: false,
          cardOriginX: originX,
          cardOriginY: originY,
          cachedEnemies: item.needsTarget ? buildCachedEnemies(doc) : [],
          centerPoint: getCenterTablePoint(doc),
          deckThreshold: Math.min(window.innerHeight - 215, window.innerHeight * 0.77),
          lastClientX: e.clientX,
          lastClientY: e.clientY,
          aimRafId: null,
          activeTargetUid: null,
        };
      },
      { signal },
    );

    item.slotEl.addEventListener(
      'click',
      () => {
        if (suppressClickUid === item.uid) {
          suppressClickUid = null;
          return;
        }
        if (dragState) return;
        if (!item.playable) {
          if (focusedIdx === idx) {
            focusedIdx = -1;
            updateSpread();
          }
          try {
            if (!item.slotEl.matches(':focus-visible')) item.slotEl.blur();
          } catch {
            item.slotEl.blur();
          }
          if (!isReducedMotion()) {
            item.cardEl.animate(
              [
                { marginLeft: '0px' },
                { marginLeft: '-5px' },
                { marginLeft: '5px' },
                { marginLeft: '-3px' },
                { marginLeft: '0px' },
              ],
              { duration: 210, easing: 'ease-out' },
            );
          }
        }
        opts.onClickSelect(item.uid);
      },
      { signal },
    );

    item.slotEl.addEventListener(
      'keydown',
      (e: KeyboardEvent) => {
        if (e.key === 'Enter' || e.key === ' ') {
          e.preventDefault();
          suppressClickUid = item.uid;
          window.setTimeout(() => {
            if (suppressClickUid === item.uid) suppressClickUid = null;
          }, 60);
          opts.onClickSelect(item.uid);
        }
      },
      { signal },
    );
  });

  const armContextMenuSuppress = () => {
    suppressNextContextMenuUntil = performance.now() + 800;
    const blockOnce = (cmEv: MouseEvent) => {
      cmEv.preventDefault();
      suppressNextContextMenuUntil = 0;
    };
    window.addEventListener('contextmenu', blockOnce, { once: true, capture: true });
    window.setTimeout(() => {
      window.removeEventListener('contextmenu', blockOnce, { capture: true });
    }, 850);
  };

  const handleRightCancelInput = (e: Event, allowPendingDrag: boolean): boolean => {
    if (dragState?.activeAim || selectedIdx !== -1) {
      e.preventDefault();
      e.stopPropagation();
      armContextMenuSuppress();
      cancelAimFromRightClick();
      return true;
    }
    if (allowPendingDrag && dragState) {
      e.preventDefault();
      e.stopPropagation();
      armContextMenuSuppress();
      const ds = dragState;
      dragState = null;
      try {
        if (ds.item.slotEl.hasPointerCapture(ds.pointerId)) {
          ds.item.slotEl.releasePointerCapture(ds.pointerId);
        }
      } catch {
        // ignore
      }
      suppressClickUid = ds.item.uid;
      scheduleTimer(() => {
        if (suppressClickUid === ds.item.uid) suppressClickUid = null;
      }, 120);
      return true;
    }
    return false;
  };

  window.addEventListener(
    'pointerdown',
    (e: PointerEvent) => {
      if (e.button !== 2) return;
      handleRightCancelInput(e, true);
    },
    { signal, capture: true },
  );

  // Chromium fires mousedown(button=2) & pointermove(buttons&2) instead of pointerdown(button=2) for chorded right-click during left-drag
  window.addEventListener(
    'mousedown',
    (e: MouseEvent) => {
      if (e.button !== 2) return;
      handleRightCancelInput(e, true);
    },
    { signal, capture: true },
  );

  window.addEventListener(
    'contextmenu',
    (e: MouseEvent) => {
      if (dragState?.activeAim || selectedIdx !== -1) {
        e.preventDefault();
        e.stopPropagation();
        suppressNextContextMenuUntil = 0;
        cancelAimFromRightClick();
        return;
      }
      if (performance.now() < suppressNextContextMenuUntil) {
        e.preventDefault();
        e.stopPropagation();
        suppressNextContextMenuUntil = 0;
      }
    },
    { signal, capture: true },
  );

  window.addEventListener(
    'pointermove',
    (e: PointerEvent) => {
      if (dragState && e.pointerId === dragState.pointerId) {
        if (e.button === 2 || (e.buttons & 2) !== 0) {
          handleRightCancelInput(e, true);
          return;
        }
        const dx = e.clientX - dragState.startX;
        const dy = e.clientY - dragState.startY;
        if (!dragState.moved && Math.hypot(dx, dy) > 6) {
          dragState.moved = true;
        }

        if (dy < -36) {
          if (!dragState.activeAim) {
            dragState.activeAim = true;
            try {
              dragState.item.slotEl.setPointerCapture(e.pointerId);
            } catch {
              // ignore in synthetic/non-captured environments
            }
            opts.onDragStateChange?.(true);
            updateSpread();
          }

          dragState.lastClientX = e.clientX;
          dragState.lastClientY = e.clientY;
          if (dragState.aimRafId == null) {
            dragState.aimRafId = window.requestAnimationFrame(flushDragFrame);
          }
        } else if (dragState.activeAim) {
          dragState.activeAim = false;
          if (dragState.aimRafId != null) {
            window.cancelAnimationFrame(dragState.aimRafId);
            dragState.aimRafId = null;
          }
          dragState.activeTargetUid = null;
          try {
            if (dragState.item.slotEl.hasPointerCapture(e.pointerId)) {
              dragState.item.slotEl.releasePointerCapture(e.pointerId);
            }
          } catch {
            // ignore
          }
          endAimVisuals(true);
        }
        return;
      }

      if (selectedIdx !== -1 && !dragState) {
        selLastX = e.clientX;
        selLastY = e.clientY;
        if (selMoveRafId == null) {
          selMoveRafId = window.requestAnimationFrame(() => {
            selMoveRafId = null;
            if (!signal.aborted && selectedIdx !== -1 && !dragState?.activeAim && selLastX != null && selLastY != null) {
              drawSelectedFallbackArrow(selLastX, selLastY);
            }
          });
        }
      }
    },
    { signal },
  );

  const handlePointerRelease = (e: PointerEvent) => {
    if (!dragState || e.pointerId !== dragState.pointerId) return;
    const ds = dragState;
    if (ds.aimRafId != null) {
      window.cancelAnimationFrame(ds.aimRafId);
      ds.aimRafId = null;
    }
    dragState = null;
    try {
      if (ds.item.slotEl.hasPointerCapture(e.pointerId)) {
        ds.item.slotEl.releasePointerCapture(e.pointerId);
      }
    } catch {
      // ignore
    }

    if (e.type === 'pointercancel') {
      const wasAiming = ds.activeAim;
      endAimVisuals(wasAiming);
      return;
    }

    if (ds.activeAim) {
      const dy = e.clientY - ds.startY;
      endAimVisuals(true);
      suppressClickUid = ds.item.uid;
      window.setTimeout(() => {
        if (suppressClickUid === ds.item.uid) suppressClickUid = null;
      }, 60);

      if (ds.item.needsTarget) {
        const hit = hitTestCachedEnemies(ds.cachedEnemies, e.clientX, e.clientY);
        if (hit) {
          opts.onPlay(ds.item.uid, hit.uid);
        }
      } else {
        const playReady = e.clientY < ds.deckThreshold || dy < -72;
        if (playReady) {
          opts.onPlay(ds.item.uid);
        }
      }
      return;
    }

    if (!ds.moved) {
      suppressClickUid = ds.item.uid;
      window.setTimeout(() => {
        if (suppressClickUid === ds.item.uid) suppressClickUid = null;
      }, 60);
      opts.onClickSelect(ds.item.uid);
    } else {
      // 曾拖拽但已拖回取消：抑制后续合成 click，避免误触发点选
      suppressClickUid = ds.item.uid;
      window.setTimeout(() => {
        if (suppressClickUid === ds.item.uid) suppressClickUid = null;
      }, 60);
    }
  };

  window.addEventListener('pointerup', handlePointerRelease, { signal });
  window.addEventListener('pointercancel', handlePointerRelease, { signal });

  window.addEventListener(
    'keydown',
    (e: KeyboardEvent) => {
      if (e.key !== 'Escape') return;
      if (dragState?.activeAim) {
        if (dragState.aimRafId != null) {
          window.cancelAnimationFrame(dragState.aimRafId);
          dragState.aimRafId = null;
        }
        try {
          if (dragState.item.slotEl.hasPointerCapture(dragState.pointerId)) {
            dragState.item.slotEl.releasePointerCapture(dragState.pointerId);
          }
        } catch {
          // ignore
        }
        dragState.activeAim = false;
        dragState.moved = true;
        endAimVisuals(true);
        sfx.playCancel();
      } else if (selectedIdx !== -1) {
        reportTargetHover(null);
        clearAimSvg();
        clearTargetedEnemies(doc);
        opts.items[selectedIdx]?.slotEl.classList.remove('is-aiming', 'is-raised');
      }
    },
    { signal },
  );

  updateSpread();
  if (selectedIdx !== -1) {
    drawSelectedFallbackArrow();
    rafId = window.requestAnimationFrame(() => {
      rafId = null;
      if (!signal.aborted && selectedIdx !== -1 && !dragState?.activeAim) {
        drawSelectedFallbackArrow();
      }
    });
  } else {
    clearAimSvg();
    clearTargetedEnemies(doc);
  }

  return () => {
    const wasAiming = !!dragState?.activeAim;
    if (dragState?.aimRafId != null) {
      window.cancelAnimationFrame(dragState.aimRafId);
      dragState.aimRafId = null;
    }
    dragState = null;
    if (rafId != null) {
      window.cancelAnimationFrame(rafId);
      rafId = null;
    }
    if (selMoveRafId != null) {
      window.cancelAnimationFrame(selMoveRafId);
      selMoveRafId = null;
    }
    ac.abort();
    if (handControllers.get(opts.handEl) === ac) {
      handControllers.delete(opts.handEl);
    }
    if (wasAiming) opts.onDragStateChange?.(false);
    clearAimSvg();
    clearTargetedEnemies(doc);
  };
}

export async function playCombatEvents(
  events: CombatEvent[],
  before: CombatRectSnapshot,
  opts?: { root?: ParentNode; quick?: boolean; nonBlockingBg?: boolean },
): Promise<void> {
  if (opts?.quick || events.length === 0) return;

  ensureVfxStage();
  const epoch = vfxEpoch;
  const root = opts?.root ?? document;
  const nonBlockingBg = !!opts?.nonBlockingBg;
  const bgTasks: Promise<void>[] = [];

  let i = 0;
  while (i < events.length) {
    if (epoch !== vfxEpoch) return;
    const ev = events[i];

    if (ev.kind === 'draw_card') {
      const batch: Extract<CombatEvent, { kind: 'draw_card' }>[] = [];
      while (i < events.length && events[i].kind === 'draw_card') {
        batch.push(events[i] as Extract<CombatEvent, { kind: 'draw_card' }>);
        i += 1;
      }
      if (nonBlockingBg) {
        bgTasks.push(playDrawBatch(batch, before, root, epoch, true));
      } else {
        await playDrawBatch(batch, before, root, epoch, false);
      }
      continue;
    }

    if (ev.kind === 'enemy_hit') {
      const batch: Extract<CombatEvent, { kind: 'enemy_hit' }>[] = [];
      while (i < events.length && events[i].kind === 'enemy_hit') {
        batch.push(events[i] as Extract<CombatEvent, { kind: 'enemy_hit' }>);
        i += 1;
      }
      await playEnemyHitBatch(batch, before, root, epoch, bgTasks, nonBlockingBg);
      continue;
    }

    if (ev.kind === 'player_hit') {
      const batch: Extract<CombatEvent, { kind: 'player_hit' }>[] = [];
      while (i < events.length && events[i].kind === 'player_hit') {
        batch.push(events[i] as Extract<CombatEvent, { kind: 'player_hit' }>);
        i += 1;
      }
      await playPlayerHitBatch(batch, before, root, epoch, bgTasks);
      continue;
    }

    if (ev.kind === 'status_apply') {
      const batch: Extract<CombatEvent, { kind: 'status_apply' }>[] = [];
      while (i < events.length && events[i].kind === 'status_apply') {
        batch.push(events[i] as Extract<CombatEvent, { kind: 'status_apply' }>);
        i += 1;
      }
      playStatusApplyBatch(batch, before, root, bgTasks);
      continue;
    }

    switch (ev.kind) {
      case 'turn_banner':
        if (ev.side === 'player' || nonBlockingBg) {
          bgTasks.push(playTurnBanner(ev, epoch));
        } else {
          await playTurnBanner(ev, epoch);
        }
        break;
      case 'reshuffle':
        if (nonBlockingBg) {
          bgTasks.push(playReshuffle(before, root, epoch));
        } else {
          await playReshuffle(before, root, epoch);
        }
        break;
      case 'card_play':
        await playCardPlay(ev, before, root, epoch, bgTasks, nonBlockingBg);
        break;
      case 'enemy_purify':
        if (nonBlockingBg) {
          bgTasks.push(playEnemyPurify(ev, before, root, epoch));
        } else {
          await playEnemyPurify(ev, before, root, epoch);
        }
        break;
      case 'enemy_block':
        if (nonBlockingBg) {
          bgTasks.push(playEnemyBlock(ev, before, root, epoch));
        } else {
          await playEnemyBlock(ev, before, root, epoch);
        }
        break;
      case 'enemy_act':
        await playEnemyAct(ev, before, root, epoch, bgTasks);
        break;
      case 'player_block':
        if (nonBlockingBg) {
          bgTasks.push(playPlayerBlock(ev.amount, before, root, epoch, bgTasks));
        } else {
          await playPlayerBlock(ev.amount, before, root, epoch, bgTasks);
        }
        break;
      case 'player_heal':
        if (nonBlockingBg) {
          bgTasks.push(playPlayerHeal(ev.amount, before, root, epoch, bgTasks));
        } else {
          await playPlayerHeal(ev.amount, before, root, epoch, bgTasks);
        }
        break;
      case 'chain_up':
        bgTasks.push(playChainUp(ev, root));
        break;
      case 'celestial_trigger': {
        const pill = root.querySelector('[data-celestial-pill]');
        bgTasks.push(pulseSingleTarget(pill));
        bgTasks.push(playCelestialToast(pill, ev.title));
        break;
      }
      case 'relic_trigger':
        bgTasks.push(playRelicTrigger(ev, root, epoch));
        break;
      default: {
        const _exhaustive: never = ev;
        void _exhaustive;
      }
    }
    i += 1;
  }

  if (bgTasks.length > 0 && !nonBlockingBg) {
    await Promise.all(bgTasks);
  }
}

function spawnFateGoldenDust(cardEl: HTMLElement, host: HTMLElement): void {
  const rect = cardEl.getBoundingClientRect();
  if (rect.width === 0 || rect.height === 0) return;

  const center = rectCenter(rect);
  const ringOverlay = document.createElement('div');
  ringOverlay.className = 'vfx-fx-overlay vfx-transient';
  ringOverlay.style.left = `${rect.left}px`;
  ringOverlay.style.top = `${rect.top}px`;
  ringOverlay.style.width = `${rect.width}px`;
  ringOverlay.style.height = `${rect.height}px`;
  ringOverlay.style.zIndex = '120';

  const burstSvg = createSvgEl('svg', {
    class: 'vfx-forge-burst-svg vfx-transient',
    viewBox: '0 0 220 220',
    'aria-hidden': 'true',
  });
  const ring = createSvgEl('circle', {
    cx: 110,
    cy: 110,
    r: 64,
    fill: 'none',
    stroke: BRASS_BRIGHT,
    'stroke-width': 2.6,
  });
  burstSvg.appendChild(ring);
  ringOverlay.appendChild(burstSvg);
  host.appendChild(ringOverlay);

  const ringAnim = trackAnim(
    ring.animate(
      [
        { transform: 'scale(0.45)', opacity: 0.95 },
        { transform: 'scale(1.45)', opacity: 0 },
      ],
      { duration: 420, easing: 'cubic-bezier(0.16, 1, 0.3, 1)', fill: 'forwards' },
    ),
  );
  void finishAnimSafe(ringAnim).then(() => ringOverlay.remove());

  const moteCount = 14;
  for (let i = 0; i < moteCount; i += 1) {
    const theta = (Math.PI * 2 * i) / moteCount + (i % 2 === 0 ? 0.12 : -0.1);
    const radius = 32 + (i % 3) * 16;
    const sx = center.x + Math.cos(theta) * (radius * 0.45);
    const sy = center.y + Math.sin(theta) * (radius * 0.55);
    const dx = Math.cos(theta) * (58 + (i % 4) * 18);
    const dy = Math.sin(theta) * (64 + (i % 3) * 16) - 18;

    const mote = createSvgEl('svg', {
      class: 'vfx-fate-dust vfx-transient',
      viewBox: '0 0 16 16',
      width: 14,
      height: 14,
      'aria-hidden': 'true',
    });
    mote.style.left = `${(sx - 7).toFixed(1)}px`;
    mote.style.top = `${(sy - 7).toFixed(1)}px`;
    const color = i % 3 === 0 ? '#fff6dc' : i % 2 === 0 ? BRASS_BRIGHT : BRASS_DIM;
    mote.appendChild(
      i % 2 === 0
        ? createStarPolygon(8, 8, 6.2, color, '0.96')
        : createSvgEl('circle', { cx: 8, cy: 8, r: 3.1, fill: color, opacity: '0.94' }),
    );
    host.appendChild(mote);

    const anim = trackAnim(
      mote.animate(
        [
          { transform: 'translate(0px, 0px) scale(0.4)', opacity: 0 },
          { transform: `translate(${(dx * 0.4).toFixed(1)}px, ${(dy * 0.4).toFixed(1)}px) scale(1.15)`, opacity: 1, offset: 0.28 },
          { transform: `translate(${dx.toFixed(1)}px, ${dy.toFixed(1)}px) scale(0.28)`, opacity: 0 },
        ],
        {
          duration: 440 + (i % 3) * 45,
          delay: (i % 4) * 20,
          easing: 'cubic-bezier(0.22, 1, 0.36, 1)',
          fill: 'both',
        },
      ),
    );
    void finishAnimSafe(anim).then(() => mote.remove());
  }
}

export function animateFateFlip(cardEl: HTMLElement): void {
  ensureVfxStyles();
  sfx.playCardDraw();
  const reduced = isReducedMotion();
  const epoch = vfxEpoch;
  const host = getTopOverlayHost(cardEl);

  const candidate = cardEl.querySelector('.fate-card-flipper, .fate-flipper, .fate-card-3d, .fate-card-inner, .fate-inner');
  const isInnerFlipper =
    candidate instanceof HTMLElement &&
    (candidate.matches('.fate-card-flipper, .fate-flipper, .fate-card-3d, .fate-card-inner') ||
      (candidate.querySelector('[class*="back"]') != null && candidate.querySelector('[class*="front"]') != null));
  const flipTarget = isInnerFlipper ? candidate : cardEl;

  if (reduced) {
    sfx.playGold();
    const anim = trackAnim(
      flipTarget.animate([{ opacity: 0 }, { opacity: 1 }], { duration: 150, easing: 'ease-out' }),
    );
    anim.addEventListener(
      'finish',
      () => {
        cancelAnimSafe(anim);
      },
      { once: true },
    );
    return;
  }

  const parentPersp = flipTarget.parentElement ? window.getComputedStyle(flipTarget.parentElement).perspective : 'none';
  const persp = !parentPersp || parentPersp === 'none' ? 'perspective(1100px) ' : '';

  const anim = trackAnim(
    flipTarget.animate(
      [
        { transform: `${persp}rotateY(180deg) scale(0.92)` },
        { transform: `${persp}rotateY(84deg) scale(1.06)`, offset: 0.44 },
        { transform: `${persp}rotateY(-11deg) scale(1.03)`, offset: 0.78 },
        { transform: `${persp}rotateY(0deg) scale(1)` },
      ],
      { duration: 560, easing: 'cubic-bezier(0.22, 1, 0.36, 1)' },
    ),
  );

  scheduleTimer(() => {
    if (epoch !== vfxEpoch || !cardEl.isConnected) return;
    sfx.playGold();
    spawnFateGoldenDust(cardEl, host);
  }, 205);

  anim.addEventListener(
    'finish',
    () => {
      cancelAnimSafe(anim);
    },
    { once: true },
  );
}

export async function playCardUpgradeForge(cardEl: HTMLElement): Promise<void> {
  if (!cardEl.isConnected) return;
  ensureVfxStyles();
  const rect = cardEl.getBoundingClientRect();
  if (rect.width === 0 || rect.height === 0) return;

  sfx.playForge();
  const reduced = isReducedMotion();
  const host = getTopOverlayHost(cardEl);
  const tasks: Promise<void>[] = [];

  if (reduced) {
    const rAnim = trackAnim(
      cardEl.animate([{ opacity: 0.65 }, { opacity: 1 }], { duration: 150, easing: 'ease-out' }),
    );
    tasks.push(
      finishAnimSafe(rAnim).then(() => {
        try {
          rAnim.cancel();
        } catch {
          // ignore
        }
      }),
    );
    await Promise.all(tasks);
    return;
  }

  // 1. 卡牌本体的星锻微弹与瞬间光辉
  const cardAnim = trackAnim(
    cardEl.animate(
      [
        { transform: 'scale(1)', filter: 'brightness(1)' },
        { transform: 'scale(1.06)', filter: 'brightness(1.42)', offset: 0.28 },
        { transform: 'scale(1)', filter: 'brightness(1)' },
      ],
      { duration: 420, easing: 'cubic-bezier(0.22, 1, 0.36, 1)' },
    ),
  );
  tasks.push(
    finishAnimSafe(cardAnim).then(() => {
      try {
        cardAnim.cancel();
      } catch {
        // ignore
      }
    }),
  );

  const overlay = document.createElement('div');
  overlay.className = 'vfx-fx-overlay vfx-forge-overlay vfx-transient';
  overlay.style.left = `${rect.left}px`;
  overlay.style.top = `${rect.top}px`;
  overlay.style.width = `${rect.width}px`;
  overlay.style.height = `${rect.height}px`;
  host.appendChild(overlay);

  // 2. 古金边框流光与斜向光扫
  const rim = document.createElement('div');
  rim.className = 'vfx-forge-rim vfx-transient';
  overlay.appendChild(rim);
  tasks.push(
    finishAnimSafe(
      trackAnim(
        rim.animate(
          [{ opacity: 0 }, { opacity: 1, offset: 0.28 }, { opacity: 0 }],
          { duration: 460, easing: 'ease-out', fill: 'forwards' },
        ),
      ),
    ),
  );

  const sweepWrap = document.createElement('div');
  sweepWrap.className = 'vfx-ward-shimmer-wrap vfx-transient';
  const sweep = document.createElement('div');
  sweep.className = 'vfx-forge-sweep';
  sweepWrap.appendChild(sweep);
  overlay.appendChild(sweepWrap);
  tasks.push(
    finishAnimSafe(
      trackAnim(
        sweep.animate(
          [
            { transform: 'translateX(-150%) skewX(-20deg)', opacity: 0 },
            { transform: 'translateX(35%) skewX(-20deg)', opacity: 0.96, offset: 0.45 },
            { transform: 'translateX(260%) skewX(-20deg)', opacity: 0 },
          ],
          { duration: 430, easing: 'cubic-bezier(0.22, 1, 0.36, 1)', fill: 'forwards' },
        ),
      ),
    ),
  );

  // 3. 镀金星芒爆发 SVG
  const burstSvg = createSvgEl('svg', {
    class: 'vfx-forge-burst-svg vfx-transient',
    viewBox: '0 0 220 220',
    'aria-hidden': 'true',
  });
  const burstCenter = createSvgEl('g', { transform: 'translate(110 110)' });
  const outerRing = createSvgEl('circle', {
    cx: 0,
    cy: 0,
    r: 56,
    fill: 'none',
    stroke: BRASS_BRIGHT,
    'stroke-width': 2.6,
  });
  const octagram = createSvgEl('g');
  octagram.appendChild(
    createSvgEl('polygon', {
      points: '0,-46 32,-32 46,0 32,32 0,46 -32,32 -46,0 -32,-32',
      fill: 'none',
      stroke: BRASS_DIM,
      'stroke-width': 1.8,
    }),
  );
  octagram.appendChild(
    createSvgEl('polygon', {
      points: '0,-34 24,0 0,34 -24,0',
      fill: 'rgba(242, 213, 144, 0.14)',
      stroke: BRASS_BRIGHT,
      'stroke-width': 1.6,
    }),
  );
  const starFlare = createSvgEl('g');
  starFlare.appendChild(createStarPolygon(0, 0, 44, BRASS_BRIGHT, '0.94'));
  starFlare.appendChild(createStarPolygon(0, 0, 24, '#fff8dc', '1'));
  burstCenter.append(outerRing, octagram, starFlare);
  burstSvg.appendChild(burstCenter);
  overlay.appendChild(burstSvg);

  tasks.push(
    finishAnimSafe(
      trackAnim(
        outerRing.animate(
          [{ transform: 'scale(0.32)', opacity: 0.96 }, { transform: 'scale(1.48)', opacity: 0 }],
          { duration: 400, easing: 'cubic-bezier(0.16, 1, 0.3, 1)', fill: 'forwards' },
        ),
      ),
    ),
  );
  tasks.push(
    finishAnimSafe(
      trackAnim(
        octagram.animate(
          [
            { transform: 'rotate(0deg) scale(0.38)', opacity: 0.95 },
            { transform: 'rotate(48deg) scale(1.24)', opacity: 0 },
          ],
          { duration: 430, easing: 'cubic-bezier(0.22, 1, 0.36, 1)', fill: 'forwards' },
        ),
      ),
    ),
  );
  tasks.push(
    finishAnimSafe(
      trackAnim(
        starFlare.animate(
          [
            { transform: 'scale(0.2)', opacity: 0 },
            { transform: 'scale(1.22)', opacity: 1, offset: 0.32 },
            { transform: 'scale(0.58)', opacity: 0 },
          ],
          { duration: 360, easing: 'ease-out', fill: 'forwards' },
        ),
      ),
    ),
  );

  // 4. 10 颗升腾的古金星尘微粒
  for (let i = 0; i < 10; i += 1) {
    const mote = createSvgEl('svg', {
      class: 'vfx-forge-mote vfx-transient',
      viewBox: '0 0 16 16',
      width: 14,
      height: 14,
      'aria-hidden': 'true',
    });
    const fracX = 0.1 + ((i % 5) * 0.2) + (i >= 5 ? 0.04 : -0.02);
    const sx = rect.left + rect.width * Math.max(0.06, Math.min(0.94, fracX));
    const sy = rect.bottom - 16 - (i % 3) * (rect.height * 0.22);
    mote.style.left = `${(sx - 7).toFixed(1)}px`;
    mote.style.top = `${(sy - 7).toFixed(1)}px`;

    const color = i % 3 === 0 ? '#fff6dc' : i % 2 === 0 ? BRASS_BRIGHT : BRASS_DIM;
    mote.appendChild(
      i % 2 === 0
        ? createStarPolygon(8, 8, 6.2, color, '0.98')
        : createSvgEl('polygon', { points: '8,2 13,8 8,14 3,8', fill: color, opacity: '0.94' }),
    );
    host.appendChild(mote);

    const driftX = (i % 2 === 0 ? -1 : 1) * (8 + (i % 4) * 5);
    const riseY = -52 - (i % 4) * 14;
    const mAnim = trackAnim(
      mote.animate(
        [
          { transform: 'translate(0px, 6px) scale(0.35)', opacity: 0 },
          { transform: `translate(${(driftX * 0.45).toFixed(1)}px, ${(riseY * 0.45).toFixed(1)}px) scale(1.16)`, opacity: 1, offset: 0.32 },
          { transform: `translate(${driftX.toFixed(1)}px, ${riseY.toFixed(1)}px) scale(0.32)`, opacity: 0 },
        ],
        {
          duration: 430 + (i % 3) * 45,
          delay: i * 26,
          easing: 'cubic-bezier(0.22, 1, 0.36, 1)',
          fill: 'both',
        },
      ),
    );
    tasks.push(finishAnimSafe(mAnim).then(() => mote.remove()));
  }

  await Promise.all(tasks);
  overlay.remove();
}

export function cleanupVfx(): void {
  vfxEpoch += 1;
  suppressNextContextMenuUntil = 0;

  for (const id of activeTimers) {
    window.clearTimeout(id);
  }
  activeTimers.clear();

  for (const resolve of [...activeSleepResolvers]) {
    resolve();
  }
  activeSleepResolvers.clear();

  for (const anim of [...activeAnims]) {
    cancelAnimSafe(anim);
  }
  activeAnims.clear();

  if (typeof document === 'undefined') return;

  aimSvgRefs = null;
  document.getElementById('combat-aim-svg')?.remove();
  document.getElementById('vfx-cutin-layer')?.remove();
  document.getElementById('vfx-turn-banner')?.remove();
  document.getElementById('vfx-chain-edge-flash')?.remove();
  document.getElementById('vfx-player-hit-edge')?.remove();
  document.getElementById('vfx-stage')?.replaceChildren();

  document
    .querySelectorAll(
      '.vfx-transient, .vfx-flying-card, .vfx-fx-overlay, .vfx-arena-wave, .vfx-card-back-ghost, .vfx-dmg-popup, .vfx-status-pill, .vfx-relic-ring, .vfx-relic-ribbon, .vfx-slash-svg, .vfx-player-slash-svg, .vfx-ward-sparks-svg, .vfx-heavy-shockwave, .vfx-heavy-speedlines, .vfx-purify-shockwave, .vfx-crack-svg, .vfx-kill-shatter-svg, .vfx-ward-svg, .vfx-chain-ring-svg, .vfx-purify-badge, .vfx-shield-ripple, .vfx-crimson-flash, .vfx-celestial-toast, .vfx-vital-mote, .vfx-ash-spark, .vfx-stardust-mote, .vfx-forge-mote, .vfx-fate-dust, .vfx-power-pillar, .vfx-shrine-aura, .vfx-kinetic-trail, .vfx-predatory-telegraph',
    )
    .forEach((el) => el.remove());

  document.querySelectorAll('[data-enemy-uid].is-targeted').forEach((el) => {
    el.classList.remove('is-targeted');
  });
}
