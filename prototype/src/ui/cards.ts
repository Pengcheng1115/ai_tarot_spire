// 杀戮尖塔风格塔罗卡面 v2 + 悬停 2× 放大与侧边关键词弹框 + 特殊牌实时镭射
import cardMetaRaw from '../engine/card_meta_1a.json';
import { resolveRelicArt, resolveRuneArt } from '../engine/asset_registry';
import { resolveCardArt } from '../engine/card_art_registry';
import { getDB, RARITY_NAME, STATUS_NAME, SUIT_ELEMENT, SUIT_NAME, TYPE_NAME } from '../engine/content';
import { extractCardKeywords, KEYWORD_DEFS, renderHighlightedText, SUIT_TOOLTIP } from '../engine/keywords';
import { getTarotUprightMeaning } from '../engine/tarot_lore';
import type { ResolvedCard } from '../engine/content';
import type { CardDef, Effect, Suit } from '../engine/types';
import { h, svg } from './dom';

export interface CardMeta1A {
  roman: string;
  shortName: string;
  floatTag: string;
  upFloatTag: string;
  text1a: string;
  upText1a: string;
}

const CARD_META = cardMetaRaw as Record<string, CardMeta1A>;
const SVG_NS = 'http://www.w3.org/2000/svg';

const POOL_LABEL: Record<CardDef['pool'], string> = {
  basic: '基础牌',
  public: '公共池',
  character: '角色牌',
  legend: '传说牌',
  status: '状态牌',
  curse: '诅咒牌',
  token: '衍生牌',
};

export const SUIT_SVG: Record<Suit, string> = {
  sword: '<svg viewBox="0 0 24 24" width="24" height="24" aria-hidden="true"><path d="M12 1.5 14.2 13.5 12 15.6 9.8 13.5Z"/><rect x="6.5" y="15" width="11" height="1.8" rx=".9"/><rect x="11" y="16.8" width="2" height="4.4"/><circle cx="12" cy="22" r="1.3"/></svg>',
  cup: '<svg viewBox="0 0 24 24" width="24" height="24" aria-hidden="true"><path d="M5.5 3.5h13v3.2a6.5 6.5 0 0 1-13 0Z"/><rect x="11" y="13" width="2" height="5"/><rect x="7.5" y="18" width="9" height="2.2" rx="1.1"/></svg>',
  wand: '<svg viewBox="0 0 24 24" width="24" height="24" aria-hidden="true"><rect x="10.9" y="2.5" width="2.2" height="19" rx="1.1" transform="rotate(18 12 12)"/><path d="M15.6 4.4l4.2-1.6-1.3 4.1Z"/><path d="M9.8 10.2 5.6 8.9l1.6 4Z"/><path d="M13.6 14.6l4.1.6-2.6 3Z"/></svg>',
  coin: '<svg viewBox="0 0 24 24" width="24" height="24" aria-hidden="true"><circle cx="12" cy="12" r="9.2" fill="none" stroke="currentColor" stroke-width="1.6"/><path d="M12 5.2 13.9 10.3H19.3L14.9 13.5 16.6 18.7 12 15.5 7.4 18.7 9.1 13.5 4.7 10.3H10.1Z"/></svg>',
  none: '<svg viewBox="0 0 24 24" width="24" height="24" aria-hidden="true"><path d="M12 4 18 12 12 20 6 12Z" fill="none" stroke="currentColor" stroke-width="1.6"/><circle cx="12" cy="12" r="1.8"/></svg>',
};

export function suitBadge(suit: Suit, size = 'sm'): HTMLElement {
  const el = svg(SUIT_SVG[suit], `suit-badge suit-${suit} ${size}`);
  el.title = SUIT_NAME[suit];
  return el;
}

export const INTENT_SVG: Record<string, string> = {
  attack: '<svg viewBox="0 0 24 24" width="24" height="24" aria-hidden="true"><path d="M4 20 15 9l-1-3 5-3-3 5-3-1L2 18Z"/></svg>',
  block: '<svg viewBox="0 0 24 24" width="24" height="24" aria-hidden="true"><path d="M12 2 20 5v6c0 5-3.6 9-8 11-4.4-2-8-6-8-11V5Z"/></svg>',
  buff: '<svg viewBox="0 0 24 24" width="24" height="24" aria-hidden="true"><path d="M12 3 20 13h-5v8H9v-8H4Z"/></svg>',
  debuff: '<svg viewBox="0 0 24 24" width="24" height="24" aria-hidden="true"><path d="M12 21 4 11h5V3h6v8h5Z"/></svg>',
  add_card: '<svg viewBox="0 0 24 24" width="24" height="24" aria-hidden="true"><rect x="5" y="3" width="11" height="16" rx="1.5"/><rect x="9" y="6" width="11" height="16" rx="1.5" fill="none" stroke="currentColor" stroke-width="1.6"/></svg>',
  unknown: '<svg viewBox="0 0 24 24" width="24" height="24" aria-hidden="true"><circle cx="12" cy="12" r="9" fill="none" stroke="currentColor" stroke-width="1.8"/><text x="12" y="17" text-anchor="middle" font-size="13" fill="currentColor">?</text></svg>',
};

export interface CardLivePreview {
  damages: { base: number; final: number }[];
  blocks: { base: number; final: number }[];
}

export interface CardViewOpts {
  uid?: number;
  up?: boolean;
  suitOverride?: Suit | null;
  extra?: string; // 战斗实时动态加成（如 蓄势 +4 · 连打 +2）
  price?: number;
  small?: boolean;
  costOverride?: number;
  compareFrom?: ResolvedCard;
  livePreview?: CardLivePreview;
}

export interface UpgradeDiffChip {
  label: string;
  kind: 'cost' | 'stat' | 'kw';
}

function summarizeEffectsStats(effects: Effect[]): Map<string, number> {
  const stats = new Map<string, number>();
  const add = (k: string, v: number) => stats.set(k, (stats.get(k) ?? 0) + v);
  const walk = (list: Effect[]) => {
    for (const e of list) {
      if (!e) continue;
      if (e.op === 'damage') {
        const hits = Number(e.hits ?? 1);
        const val = Number(e.value ?? 0);
        add('damage_total', val * hits);
        if (hits > 1) add('damage_hits', hits);
      } else if (e.op === 'block') {
        add('block', Number(e.value ?? 0));
      } else if (e.op === 'draw') {
        add('draw', Number(e.n ?? 0));
      } else if (e.op === 'heal') {
        add('heal', Number(e.n ?? 0));
      } else if (e.op === 'energy') {
        add('energy', Number(e.n ?? 0));
      } else if (e.op === 'scry') {
        add('scry', Number(e.n ?? 0));
      } else if (e.op === 'purify_progress') {
        add('purify', Number(e.n ?? 0));
      } else if (e.op === 'verdict') {
        add('verdict', Number(e.per_mark ?? 3));
      } else if (e.op === 'apply' && typeof e.status === 'string') {
        add(`status:${e.status}`, Number(e.n ?? 0));
      } else if (e.op === 'create') {
        add(`create:${e.card_id ?? 'token'}`, Number(e.n ?? 1));
      } else if (e.op === 'if') {
        if (Array.isArray(e.then)) walk(e.then);
        if (Array.isArray(e.else)) walk(e.else);
      } else if (e.op === 'hook' && Array.isArray(e.effects)) {
        walk(e.effects);
      }
    }
  };
  walk(effects);
  return stats;
}

export function buildUpgradeDiffChips(base: ResolvedCard, up: ResolvedCard): UpgradeDiffChip[] {
  const chips: UpgradeDiffChip[] = [];
  if (up.cost !== base.cost && base.cost >= 0 && up.cost >= 0) {
    chips.push({ kind: 'cost', label: `费用 ${base.cost}→${up.cost}` });
  }

  const baseStats = summarizeEffectsStats(base.effects);
  const upStats = summarizeEffectsStats(up.effects);
  const STAT_NAMES: Record<string, string> = {
    damage_total: '总伤',
    damage_hits: '段数',
    block: '格挡',
    draw: '抽牌',
    heal: '回复',
    energy: '能量',
    scry: '占卜',
    purify: '净化',
    verdict: '裁决',
  };

  for (const [key, upVal] of upStats) {
    const baseVal = baseStats.get(key) ?? 0;
    if (upVal === baseVal) continue;
    let name = STAT_NAMES[key];
    if (!name && key.startsWith('status:')) {
      const st = key.slice(7);
      name = STATUS_NAME[st] ?? KEYWORD_DEFS[st]?.label ?? st;
    } else if (!name && key.startsWith('create:')) {
      name = '衍生';
    }
    if (!name) continue;
    if (baseVal === 0) chips.push({ kind: 'stat', label: `${name} +${upVal}` });
    else chips.push({ kind: 'stat', label: `${name} ${baseVal}→${upVal}` });
  }

  const baseKw = new Set(base.keywords);
  const upKw = new Set(up.keywords);
  for (const k of upKw) {
    if (!baseKw.has(k)) {
      const lbl = KEYWORD_DEFS[k.startsWith('contract:') ? 'contract' : k]?.label ?? k;
      chips.push({ kind: 'kw', label: `+${lbl}` });
    }
  }
  for (const k of baseKw) {
    if (!upKw.has(k)) {
      const lbl = KEYWORD_DEFS[k.startsWith('contract:') ? 'contract' : k]?.label ?? k;
      chips.push({ kind: 'kw', label: `移除${lbl}` });
    }
  }

  if (chips.length === 0 && up.text !== base.text) {
    const baseNums = base.text.match(/\d+/g) ?? [];
    const upNums = up.text.match(/\d+/g) ?? [];
    let numDiffAdded = false;
    const nLen = Math.min(baseNums.length, upNums.length);
    for (let i = 0; i < nLen; i++) {
      if (baseNums[i] !== upNums[i]) {
        chips.push({ kind: 'stat', label: `数值 ${baseNums[i]}→${upNums[i]}` });
        numDiffAdded = true;
        break;
      }
    }
    if (!numDiffAdded) {
      chips.push({ kind: 'kw', label: '效果强化' });
    }
  }

  return chips.slice(0, 3);
}

function renderUpgradedDiffText(baseText: string, upText: string): DocumentFragment {
  if (baseText === upText) return renderHighlightedText(upText);
  const frag = document.createDocumentFragment();
  const baseNums = baseText.match(/\d+/g) ?? [];
  const upRe = /\d+/g;
  let last = 0;
  let numIdx = 0;
  let m: RegExpExecArray | null;
  let markedAny = false;
  while ((m = upRe.exec(upText)) !== null) {
    const prevNum = baseNums[numIdx];
    const changed = prevNum !== undefined && prevNum !== m[0];
    if (m.index > last) {
      frag.appendChild(renderHighlightedText(upText.slice(last, m.index)));
    }
    if (changed) {
      const span = document.createElement('span');
      span.className = 'up-diff-num';
      span.textContent = m[0];
      frag.appendChild(span);
      markedAny = true;
    } else {
      frag.appendChild(document.createTextNode(m[0]));
    }
    last = m.index + m[0].length;
    numIdx += 1;
  }
  if (last < upText.length) {
    frag.appendChild(renderHighlightedText(upText.slice(last)));
  }
  if (!markedAny) {
    return renderHighlightedText(upText);
  }
  return frag;
}

const LIVE_STAT_RE = /(额外)?(造成\s*)(\d+)(\s*点?伤害)|(改为\s*)(\d+)(\s*点(?:伤害)?)|(获得\s*)(\d+)(\s*点?格挡)/g;

function renderLiveCardText(rc: ResolvedCard, preview?: CardLivePreview, compareFrom?: ResolvedCard): DocumentFragment {
  if (compareFrom && rc.up) {
    return renderUpgradedDiffText(compareFrom.text, rc.text);
  }
  if (!preview || (!preview.damages.length && !preview.blocks.length)) {
    return renderHighlightedText(rc.text);
  }
  const frag = document.createDocumentFragment();
  let last = 0;
  let dmgIdx = 0;
  let blkIdx = 0;
  LIVE_STAT_RE.lastIndex = 0;
  let m: RegExpExecArray | null;
  while ((m = LIVE_STAT_RE.exec(rc.text)) !== null) {
    if (m.index > last) {
      frag.appendChild(renderHighlightedText(rc.text.slice(last, m.index)));
    }
    if (m[2] !== undefined) {
      if (m[1]) {
        frag.appendChild(renderHighlightedText(m[0]));
      } else {
        const prefix = m[2];
        const numStr = m[3];
        const suffix = m[4];
        const entry = dmgIdx < preview.damages.length ? preview.damages[dmgIdx] : undefined;
        frag.appendChild(renderHighlightedText(prefix));
        if (entry && entry.base === Number(numStr)) {
          dmgIdx += 1;
          if (entry.final !== entry.base) {
            const span = document.createElement('span');
            span.className = `stat-live ${entry.final > entry.base ? 'is-buffed' : 'is-nerfed'}`;
            span.textContent = String(entry.final);
            frag.appendChild(span);
          } else {
            frag.appendChild(document.createTextNode(numStr));
          }
        } else {
          frag.appendChild(document.createTextNode(numStr));
        }
        frag.appendChild(renderHighlightedText(suffix));
      }
    } else if (m[5] !== undefined) {
      const prefix = m[5];
      const numStr = m[6];
      const suffix = m[7];
      const entry = dmgIdx < preview.damages.length ? preview.damages[dmgIdx] : undefined;
      frag.appendChild(renderHighlightedText(prefix));
      if (entry && entry.base === Number(numStr)) {
        dmgIdx += 1;
        if (entry.final !== entry.base) {
          const span = document.createElement('span');
          span.className = `stat-live ${entry.final > entry.base ? 'is-buffed' : 'is-nerfed'}`;
          span.textContent = String(entry.final);
          frag.appendChild(span);
        } else {
          frag.appendChild(document.createTextNode(numStr));
        }
      } else {
        frag.appendChild(document.createTextNode(numStr));
      }
      frag.appendChild(renderHighlightedText(suffix));
    } else if (m[8] !== undefined) {
      const prefix = m[8];
      const numStr = m[9];
      const suffix = m[10];
      const entry = blkIdx < preview.blocks.length ? preview.blocks[blkIdx] : undefined;
      frag.appendChild(renderHighlightedText(prefix));
      if (entry && entry.base === Number(numStr)) {
        blkIdx += 1;
        if (entry.final !== entry.base) {
          const span = document.createElement('span');
          span.className = `stat-live ${entry.final > entry.base ? 'is-buffed' : 'is-nerfed'}`;
          span.textContent = String(entry.final);
          frag.appendChild(span);
        } else {
          frag.appendChild(document.createTextNode(numStr));
        }
      } else {
        frag.appendChild(document.createTextNode(numStr));
      }
      frag.appendChild(renderHighlightedText(suffix));
    }
    last = m.index + m[0].length;
  }
  if (last < rc.text.length) {
    frag.appendChild(renderHighlightedText(rc.text.slice(last)));
  }
  return frag;
}

export function updateCardLiveDesc(cardEl: HTMLElement, rc: ResolvedCard, preview: CardLivePreview, extraText?: string): void {
  const descEl = cardEl.querySelector('.s2-desc');
  if (descEl instanceof HTMLElement) {
    descEl.textContent = '';
    descEl.appendChild(renderLiveCardText(rc, preview));
  }
  const payload = INSPECT_DATA.get(cardEl);
  if (payload) {
    payload.opts.livePreview = preview;
    if (extraText !== undefined) payload.opts.extra = extraText || undefined;
  }
}

interface CardInspectPayload {
  id: string;
  rc: ResolvedCard;
  def: CardDef;
  opts: CardViewOpts;
  roman: string;
  ownerLabel: string;
  cost: number;
  isArcanaPending: boolean;
  unplayableReason?: string;
}

const INSPECT_DATA = new WeakMap<HTMLElement, CardInspectPayload>();

let popEl: HTMLDivElement | null = null;
let activeCard: HTMLElement | null = null;
let hideTimer: number | null = null;
let dwellTimer: number | null = null;
let dwellTarget: HTMLElement | null = null;
let domObserver: MutationObserver | null = null;
let globalBound = false;
let inspectSuppressed = false;
let previewModeInspect = false;

export function setPreviewModeInspect(v: boolean) {
  previewModeInspect = v;
}

function isCompactHandInspectCard(card: HTMLElement): boolean {
  return !previewModeInspect && card.classList.contains('in-hand');
}

function cancelDwell() {
  if (dwellTimer != null) {
    window.clearTimeout(dwellTimer);
    dwellTimer = null;
  }
  dwellTarget = null;
}

export function setCardInspectSuppressed(v: boolean) {
  inspectSuppressed = v;
  if (v) {
    cancelDwell();
    hideCardInspect(true);
  }
}

function svgIcon(symbolId: string, cls: string, width: number, height: number): SVGSVGElement {
  const el = document.createElementNS(SVG_NS, 'svg');
  if (cls) el.setAttribute('class', cls);
  el.setAttribute('width', String(width));
  el.setAttribute('height', String(height));
  el.setAttribute('aria-hidden', 'true');
  const use = document.createElementNS(SVG_NS, 'use');
  use.setAttribute('href', `#${symbolId}`);
  el.appendChild(use);
  return el;
}

const RANK_ZH_MAP: Record<string, string> = {
  ACE: '王牌',
  PAGE: '侍从',
  KNIGHT: '骑士',
  QUEEN: '王后',
  KING: '国王',
  BASIC: '基础',
  STATUS: '状态',
  CURSE: '诅咒',
  TOKEN: '衍生',
};

function getCardRoman(id: string, def: CardDef): string {
  const m = CARD_META[id];
  if (m?.roman) return RANK_ZH_MAP[m.roman] ?? m.roman;
  const raw = def.rank && def.rank !== '-' ? def.rank.toUpperCase() : '—';
  return RANK_ZH_MAP[raw] ?? raw;
}

function consumeNativeTitle(el: HTMLElement): string {
  const t = el.getAttribute('title');
  if (t != null) {
    el.removeAttribute('title');
    const cleaned = t
      .split('\n')
      .map((s) => s.trim().replace(/^（(.+)）$/, '$1'))
      .filter(Boolean)
      .join(' · ');
    if (cleaned) {
      const payload = INSPECT_DATA.get(el);
      if (payload) payload.unplayableReason = cleaned;
    }
  }
  return INSPECT_DATA.get(el)?.unplayableReason ?? '';
}

function isPopOpen(): boolean {
  return !!popEl && (popEl.matches(':popover-open') || popEl.classList.contains(':popover-open'));
}

function cancelHide() {
  if (hideTimer != null) {
    window.clearTimeout(hideTimer);
    hideTimer = null;
  }
}

function hideCardInspect(immediate = false) {
  cancelHide();
  const doHide = () => {
    if (activeCard) {
      activeCard.classList.remove('is-zoom-source');
      if (activeCard.getAttribute('aria-describedby') === 'card-inspect-pop') {
        activeCard.removeAttribute('aria-describedby');
      }
      activeCard = null;
    }
    if (popEl) {
      if (popEl.matches(':popover-open')) {
        try {
          (popEl as unknown as { hidePopover?: () => void }).hidePopover?.();
        } catch {
          // ignore if already closed or unsupported
        }
      }
      popEl.classList.remove(':popover-open', 'is-compact-hand-inspect');
      if (popEl.parentElement !== document.body) {
        document.body.appendChild(popEl);
      }
    }
    domObserver?.disconnect();
  };
  if (immediate) {
    doHide();
  } else {
    hideTimer = window.setTimeout(() => {
      hideTimer = null;
      doHide();
    }, 50);
  }
}

function positionInspect(card: HTMLElement, pop: HTMLElement) {
  if (!card.isConnected) return;
  const stage = pop.querySelector('.inspect-stage') as HTMLElement | null;
  const zoomCard = pop.querySelector('.card-zoomed') as HTMLElement | null;
  const kwCol = pop.querySelector('.inspect-kw-col') as HTMLElement | null;
  if (!stage || !kwCol) return;

  const cardRect = card.getBoundingClientRect();
  const vw = window.innerWidth;
  const vh = window.innerHeight;
  const pad = 12;
  const compactHand = pop.classList.contains('is-compact-hand-inspect');

  if (compactHand) {
    stage.classList.remove('is-flipped', 'is-stacked');

    const slot = card.closest('.hand-slot');
    const slotRect = slot ? slot.getBoundingClientRect() : cardRect;
    const raisedW = 150 * 1.04;
    const raisedH = 214 * 1.04;
    const expLeft = slotRect.left + slotRect.width * 0.5 - raisedW * 0.5;
    const expRight = expLeft + raisedW;
    const expBottom = slotRect.bottom - 28;
    const expTop = expBottom - raisedH;
    const raisedRect = {
      left: Math.min(cardRect.left, expLeft),
      right: Math.max(cardRect.right, expRight),
      top: Math.min(cardRect.top, expTop),
      bottom: Math.max(cardRect.bottom, expBottom),
    };

    const handCardRects = [...document.querySelectorAll('.hand-slot > .card.in-hand')]
      .map((el) => el.getBoundingClientRect())
      .filter((r) => r.width > 0 && r.height > 0);
    const enemyRects = [...document.querySelectorAll('.enemies-arena [data-enemy-uid]:not(.dead)')]
      .map((el) => el.getBoundingClientRect())
      .filter((r) => r.width > 0 && r.height > 0);
    const hudWrapRect = document.querySelector('.fool-hud-wrap')?.getBoundingClientRect();
    const actorRects = [...document.querySelectorAll('[data-player-actor="fool"], [data-player-actor="main"], [data-player-hud], .shrine-col.party-crest, .celestial-bar, .banners, .chatgpt-suit-bar')]
      .map((el) => el.getBoundingClientRect())
      .filter((r) => r.width > 0 && r.height > 0);

    const overlapArea = (ax1: number, ay1: number, ax2: number, ay2: number, r: { left: number; right: number; top: number; bottom: number }, margin = 8) => {
      const ox = Math.max(0, Math.min(ax2, r.right + margin) - Math.max(ax1, r.left - margin));
      const oy = Math.max(0, Math.min(ay2, r.bottom + margin) - Math.max(ay1, r.top - margin));
      return ox * oy;
    };

    const deckRect = document.querySelector('.bottom-deck')?.getBoundingClientRect();
    const deckTop = deckRect ? deckRect.top : vh - 164;
    const topBarRect = document.querySelector('.celestial-bar')?.getBoundingClientRect() ?? document.querySelector('.stage-top-bar')?.getBoundingClientRect();
    const topBarBottom = topBarRect ? Math.round(topBarRect.bottom) : 84;
    const barRect = document.querySelector('.chatgpt-suit-bar')?.getBoundingClientRect();
    const barCeiling = barRect ? Math.min(deckTop - 8, barRect.top - 8) : deckTop - 8;
    const minHandTop = handCardRects.length ? Math.min(...handCardRects.map((r) => r.top)) : deckTop;
    const minEnemyTop = enemyRects.length ? Math.min(...enemyRects.map((r) => r.top)) : 180;
    const maxBottomCeiling = Math.min(deckTop - 8, vh - 14);
    const centerHandX = (raisedRect.left + raisedRect.right) * 0.5;
    const shrineRect = document.querySelector('.shrine-col')?.getBoundingClientRect();
    const foolRect = document.querySelector('[data-player-actor="fool"]')?.getBoundingClientRect();
    const firstEnemyLeft = enemyRects.length ? Math.min(...enemyRects.map((r) => r.left)) : vw - 220;
    const foolRight = Math.max(foolRect ? foolRect.right : 430, hudWrapRect ? hudWrapRect.right : 430);
    const corridorCenterX = (foolRight + firstEnemyLeft) * 0.5;
    const handCenterX = handCardRects.length
      ? (Math.min(...handCardRects.map((r) => r.left)) + Math.max(...handCardRects.map((r) => r.right))) * 0.5
      : centerHandX;
    const biasAboveCardX = Math.max(foolRight + 22, centerHandX);

    const evaluateLayout = (twoCol: boolean) => {
      kwCol.classList.toggle('is-two-col', twoCol);
      const kwW = kwCol.offsetWidth || (twoCol ? 444 : 244);
      const kwH = kwCol.offsetHeight || 220;
      const clampX = (x: number) => Math.max(pad, Math.min(x, vw - kwW - pad));
      const clampYAboveDeck = (y: number) => Math.max(pad, Math.min(y, maxBottomCeiling - kwH));
      const clearAboveHandY = clampYAboveDeck(Math.min(raisedRect.top - kwH - 12, minHandTop - kwH - 10, barCeiling - kwH));
      const clearSideY = clampYAboveDeck(Math.min(raisedRect.top - kwH * 0.55, barCeiling - kwH));

      const candidates: { left: number; top: number }[] = [
        { left: clampX(biasAboveCardX - kwW * 0.35), top: clearAboveHandY },
        { left: clampX(corridorCenterX - kwW * 0.5), top: clearAboveHandY },
        { left: clampX(corridorCenterX - kwW * 0.5), top: clampYAboveDeck(topBarBottom + 10) },
        { left: clampX(foolRight + 14), top: clampYAboveDeck(topBarBottom + 10) },
        { left: clampX(foolRight + 14), top: clearAboveHandY },
        { left: clampX(handCenterX - kwW * 0.5), top: clearAboveHandY },
        { left: clampX(centerHandX - kwW * 0.5), top: clearAboveHandY },
        { left: clampX(raisedRect.right + 14), top: clearAboveHandY },
        { left: clampX(raisedRect.left - kwW - 14), top: clearAboveHandY },
        { left: clampX(raisedRect.right + 16), top: clearSideY },
        { left: clampX(raisedRect.left - kwW - 16), top: clearSideY },
        { left: clampX(firstEnemyLeft - kwW - 14), top: clearAboveHandY },
        { left: clampX(firstEnemyLeft - kwW - 14), top: clearSideY },
        { left: clampX(corridorCenterX - kwW * 0.5), top: clampYAboveDeck(Math.min(raisedRect.top - kwH * 0.45, barCeiling - kwH)) },
        { left: clampX(corridorCenterX - kwW * 0.5), top: clampYAboveDeck(Math.max(topBarBottom + 10, minEnemyTop - kwH - 12)) },
      ];

      let best = candidates[0];
      let bestScore = Number.POSITIVE_INFINITY;
      for (const c of candidates) {
        const x1 = c.left;
        const y1 = c.top;
        const x2 = x1 + kwW;
        const y2 = y1 + kwH;
        let score = overlapArea(x1, y1, x2, y2, raisedRect, 8) * 5000;
        for (const hr of handCardRects) {
          score += overlapArea(x1, y1, x2, y2, hr, 6) * 4000;
        }
        for (const er of enemyRects) {
          score += overlapArea(x1, y1, x2, y2, er, 12) * 4800;
        }
        if (hudWrapRect) {
          score += overlapArea(x1, y1, x2, y2, hudWrapRect, 14) * 5600;
        }
        if (shrineRect) {
          score += overlapArea(x1, y1, x2, y2, shrineRect, 12) * 5200;
        }
        for (const ar of actorRects) {
          score += overlapArea(x1, y1, x2, y2, ar, 12) * 2600;
        }
        if (y2 > maxBottomCeiling) {
          score += (y2 - maxBottomCeiling) * 5000;
        }
        if (y1 < topBarBottom + 4) {
          score += (topBarBottom + 4 - y1) * 1800;
        }
        const dist = Math.hypot((x1 + x2) * 0.5 - handCenterX, y2 - raisedRect.top);
        score += dist * 0.05;
        if (score < bestScore) {
          bestScore = score;
          best = c;
        }
      }
      return { best, bestScore };
    };

    const allowTwoCol = kwCol.childElementCount >= 4;
    let chosen = evaluateLayout(false);
    if (allowTwoCol) {
      const two = evaluateLayout(true);
      if (two.bestScore <= chosen.bestScore * 1.08 + 500) {
        chosen = two;
      } else {
        kwCol.classList.remove('is-two-col');
      }
    }

    stage.style.left = `${Math.round(chosen.best.left)}px`;
    stage.style.top = `${Math.round(chosen.best.top)}px`;
    return;
  }

  stage.classList.remove('is-stacked');
  if (!zoomCard) return;

  const zoomW = zoomCard.offsetWidth || 300;
  const zoomH = zoomCard.offsetHeight || 428;
  const kwW = kwCol.offsetWidth || 232;
  const gap = 12;
  const hasKw = kwCol.childElementCount > 0;

  let cardLeft = cardRect.left + (cardRect.width - zoomW) / 2;
  cardLeft = Math.max(pad, Math.min(cardLeft, vw - zoomW - pad));

  let flipLeft = false;
  if (hasKw) {
    const fitsRight = cardLeft + zoomW + gap + kwW <= vw - pad;
    const fitsLeft = cardLeft - gap - kwW >= pad;
    if (!fitsRight && fitsLeft) {
      flipLeft = true;
    } else if (!fitsRight && !fitsLeft) {
      // Shift card left to make room on the right if total width fits
      const maxCardLeft = vw - pad - kwW - gap - zoomW;
      if (maxCardLeft >= pad) {
        cardLeft = maxCardLeft;
      } else {
        flipLeft = cardRect.left > vw / 2;
      }
    }
  }
  stage.classList.toggle('is-flipped', flipLeft);

  let cardTop: number;
  if (card.classList.contains('in-hand')) {
    const slot = card.closest('.hand-slot');
    const slotRect = slot ? slot.getBoundingClientRect() : cardRect;
    const raiseLift = vh <= 760 ? 30 : 44;
    const raisedCardTop = slotRect.bottom - slotRect.height * 1.04 - raiseLift;
    cardTop = Math.max(pad, Math.min(vh - zoomH - 18, raisedCardTop - zoomH - 16));
  } else {
    cardTop = cardRect.top + (cardRect.height - zoomH) / 2;
    cardTop = Math.max(pad, Math.min(cardTop, vh - zoomH - pad));
  }

  // Keep in-hand inspect clear of monster sprites/vitals whenever horizontal room permits
  if (card.classList.contains('in-hand')) {
    const enemyRects = [...document.querySelectorAll('.enemies-arena [data-enemy-uid]:not(.dead)')]
      .map((el) => el.getBoundingClientRect())
      .filter((r) => r.width > 0 && r.height > 0);
    if (enemyRects.length > 0) {
      const baseLeft = cardLeft;
      const stageW = hasKw ? zoomW + gap + kwW : zoomW;
      const kwH = kwCol.offsetHeight || Math.min(zoomH, 320);

      const rectOverlap = (ax1: number, ay1: number, ax2: number, ay2: number, r: DOMRect) => {
        const ox = Math.max(0, Math.min(ax2, r.right + 10) - Math.max(ax1, r.left - 10));
        const oy = Math.max(0, Math.min(ay2, r.bottom + 8) - Math.max(ay1, r.top - 8));
        return ox * oy;
      };

      const scoreCandidate = (candCardLeft: number, candFlip: boolean) => {
        const stLeft = candFlip && hasKw ? candCardLeft - gap - kwW : candCardLeft;
        const stRight = stLeft + stageW;
        if (stLeft < pad || stRight > vw - pad) return Number.POSITIVE_INFINITY;
        let overlap = 0;
        for (const er of enemyRects) {
          overlap += rectOverlap(candCardLeft, cardTop, candCardLeft + zoomW, cardTop + zoomH, er);
          if (hasKw) {
            const kwL = candFlip ? candCardLeft - gap - kwW : candCardLeft + zoomW + gap;
            overlap += rectOverlap(kwL, cardTop, kwL + kwW, cardTop + kwH, er) * 0.7;
          }
        }
        const shift = Math.abs(candCardLeft - baseLeft);
        if (overlap > 0 && shift > 420) return Number.POSITIVE_INFINITY;
        return overlap * 120 + shift;
      };

      const unionLeft = Math.min(...enemyRects.map((r) => r.left));
      const unionRight = Math.max(...enemyRects.map((r) => r.right));
      const candidates: { left: number; flip: boolean }[] = [
        { left: baseLeft, flip: flipLeft },
        { left: baseLeft, flip: !flipLeft },
        { left: unionLeft - zoomW - 14, flip: true },
        { left: unionLeft - stageW - 14, flip: false },
        { left: unionRight + 14, flip: false },
        { left: unionRight + gap + kwW + 14, flip: true },
      ];
      for (const er of enemyRects) {
        candidates.push({ left: er.left - zoomW - 14, flip: true });
        candidates.push({ left: er.right + 14, flip: false });
      }

      let bestScore = scoreCandidate(cardLeft, flipLeft);
      let bestLeft = cardLeft;
      let bestFlip = flipLeft;
      for (const c of candidates) {
        const clampedLeft = Math.max(pad, Math.min(c.left, vw - zoomW - pad));
        const sc = scoreCandidate(clampedLeft, c.flip);
        if (sc < bestScore) {
          bestScore = sc;
          bestLeft = clampedLeft;
          bestFlip = c.flip;
        }
      }
      cardLeft = bestLeft;
      flipLeft = bestFlip;
      stage.classList.toggle('is-flipped', flipLeft);
    }
  }

  const hostDlg = card.closest('dialog[open]') as HTMLElement | null;
  if (hostDlg && !card.classList.contains('in-hand')) {
    const tightTextRect = (el: Element | null): DOMRect | null => {
      if (!el) return null;
      const box = el.getBoundingClientRect();
      if (box.width <= 0 || box.height <= 0) return null;
      try {
        const rng = document.createRange();
        rng.selectNodeContents(el);
        const tr = rng.getBoundingClientRect();
        if (tr.width > 0 && tr.height > 0) return tr;
      } catch {
        // ignore range fallback
      }
      return box;
    };

    const headerBottom = (() => {
      const bottoms = ['.modal-title', '.codex-bar', '.codex-filters', '.pick-hint']
        .map((sel) => hostDlg.querySelector(sel))
        .filter((el): el is Element => el instanceof Element)
        .map((el) => el.getBoundingClientRect())
        .filter((r) => r.width > 0 && r.height > 0)
        .map((r) => r.bottom);
      if (bottoms.length > 0) return Math.round(Math.max(...bottoms)) + 8;
      return Math.round(hostDlg.getBoundingClientRect().top) + 46;
    })();
    const minDlgTop = Math.max(pad, Math.min(headerBottom, vh - zoomH - pad));
    cardTop = Math.max(minDlgTop, Math.min(cardTop, vh - zoomH - pad));

    const stageW = hasKw ? zoomW + gap + kwW : zoomW;
    const estStageH = Math.max(zoomH, stage.getBoundingClientRect().height || zoomH);
    const siblingCards = [...hostDlg.querySelectorAll('.card')]
      .filter((el) => el !== card && !el.closest('#card-inspect-pop'))
      .map((el) => el.getBoundingClientRect())
      .filter((r) => r.width > 0 && r.height > 0);
    const dlgTitleRect = tightTextRect(hostDlg.querySelector('.modal-title'));
    const dlgBarRect = hostDlg.querySelector('.codex-bar')?.getBoundingClientRect();
    const dlgFilterRect = hostDlg.querySelector('.codex-filters')?.getBoundingClientRect();
    const dlgHintRect = tightTextRect(hostDlg.querySelector('.pick-hint'));
    const dlgActionRects = [...hostDlg.querySelectorAll('.modal-actions button')]
      .map((el) => el.getBoundingClientRect())
      .filter((r) => r.width > 0 && r.height > 0);

    const overlapArea = (ax1: number, ay1: number, ax2: number, ay2: number, r: DOMRect) => {
      const ox = Math.max(0, Math.min(ax2, r.right) - Math.max(ax1, r.left));
      const oy = Math.max(0, Math.min(ay2, r.bottom) - Math.max(ay1, r.top));
      return ox * oy;
    };

    const dlgCandidates: { cardL: number; flip: boolean }[] = [
      { cardL: cardRect.right + 14, flip: false },
      { cardL: cardRect.left - zoomW - 14, flip: true },
      { cardL: cardRect.right + 14, flip: true },
      { cardL: cardRect.left - zoomW - 14, flip: false },
      { cardL: vw - pad - stageW, flip: false },
      { cardL: vw - pad - zoomW, flip: true },
      { cardL: pad, flip: false },
      { cardL: pad + gap + kwW, flip: true },
      { cardL: cardLeft, flip: flipLeft },
      { cardL: cardLeft, flip: !flipLeft },
    ];

    const actionBottomLimit = dlgActionRects.length
      ? Math.round(Math.min(...dlgActionRects.map((r) => r.top))) - 10
      : vh - pad;
    const maxDlgCardTop = Math.max(minDlgTop, Math.min(vh - zoomH - pad, actionBottomLimit - zoomH));
    const midDlgTop = Math.max(minDlgTop, Math.min(maxDlgCardTop, Math.round((minDlgTop + maxDlgCardTop) * 0.5)));
    const dlgTopCandidates = [...new Set([cardTop, minDlgTop, midDlgTop, maxDlgCardTop])];

    let bestDlgScore = Number.POSITIVE_INFINITY;
    let bestCardL = cardLeft;
    let bestCardT = cardTop;
    let bestDlgFlip = flipLeft;
    for (const cT of dlgTopCandidates) {
      for (const cand of dlgCandidates) {
        const cL = Math.max(pad, Math.min(cand.cardL, vw - zoomW - pad));
        const sL = cand.flip && hasKw ? cL - gap - kwW : cL;
        const sR = sL + stageW;
        if (sL < pad || sR > vw - pad) continue;
        const sBottom = cT + estStageH;
        if (sBottom > vh - pad) continue;
        let sc = overlapArea(sL, cT, sR, sBottom, cardRect) * 4000;
        if (dlgTitleRect) sc += overlapArea(sL, cT, sR, sBottom, dlgTitleRect) * 6000;
        if (dlgBarRect) sc += overlapArea(sL, cT, sR, sBottom, dlgBarRect) * 5500;
        if (dlgFilterRect) sc += overlapArea(sL, cT, sR, sBottom, dlgFilterRect) * 5500;
        if (dlgHintRect) sc += overlapArea(sL, cT, sR, sBottom, dlgHintRect) * 5500;
        for (const ar of dlgActionRects) sc += overlapArea(sL, cT, sR, sBottom, ar) * 6500;
        for (const sr of siblingCards) {
          sc += overlapArea(cL, cT, cL + zoomW, cT + zoomH, sr) * 90;
          if (hasKw) {
            const kwL = cand.flip ? cL - gap - kwW : cL + zoomW + gap;
            sc += overlapArea(kwL, cT, kwL + kwW, sBottom, sr) * 35;
          }
        }
        sc += Math.abs(cL - cardRect.left) * 0.25 + Math.abs(cT - cardTop) * 0.12;
        if (sc < bestDlgScore) {
          bestDlgScore = sc;
          bestCardL = cL;
          bestCardT = cT;
          bestDlgFlip = cand.flip;
        }
      }
    }

    // If horizontal side-by-side hits cards/headers inside a compact modal, try vertical stacking in side gutters
    if (hasKw && bestDlgScore > 6500) {
      stage.classList.add('is-stacked');
      stage.classList.remove('is-flipped');
      const stackGap = 8;
      const kwStackW = kwCol.offsetWidth || 232;
      const kwStackH = kwCol.offsetHeight || 160;
      const stackW = Math.max(zoomW, kwStackW);
      const stackH = zoomH + stackGap + kwStackH;
      if (stackH <= vh - pad * 2) {
        const allCards = [cardRect, ...siblingCards];
        const minCardsL = Math.min(...allCards.map((r) => r.left));
        const maxCardsR = Math.max(...allCards.map((r) => r.right));
        const xCands = [maxCardsR + 14, minCardsL - stackW - 14, vw - pad - stackW, pad];
        const yCands = [pad, headerBottom, Math.max(pad, Math.round((vh - stackH) * 0.5)), Math.max(pad, vh - pad - stackH)];
        let bestStackScore = Number.POSITIVE_INFINITY;
        let bestStackL = vw - pad - stackW;
        let bestStackT = pad;
        for (const xc of xCands) {
          const sL = Math.max(pad, Math.min(xc, vw - stackW - pad));
          for (const yc of yCands) {
            const sT = Math.max(pad, Math.min(yc, vh - stackH - pad));
            const kwT = sT + zoomH + stackGap;
            const boxes = [
              [sL, sT, sL + zoomW, sT + zoomH],
              [sL, kwT, sL + kwStackW, kwT + kwStackH],
            ] as const;
            let sc = 0;
            for (const [bx1, by1, bx2, by2] of boxes) {
              sc += overlapArea(bx1, by1, bx2, by2, cardRect) * 4000;
              for (const sr of siblingCards) sc += overlapArea(bx1, by1, bx2, by2, sr) * 2000;
              if (dlgTitleRect) sc += overlapArea(bx1, by1, bx2, by2, dlgTitleRect) * 6000;
              if (dlgBarRect) sc += overlapArea(bx1, by1, bx2, by2, dlgBarRect) * 5500;
              if (dlgFilterRect) sc += overlapArea(bx1, by1, bx2, by2, dlgFilterRect) * 5500;
              if (dlgHintRect) sc += overlapArea(bx1, by1, bx2, by2, dlgHintRect) * 5500;
              for (const ar of dlgActionRects) sc += overlapArea(bx1, by1, bx2, by2, ar) * 5500;
            }
            sc += Math.abs(sL - cardRect.left) * 0.1;
            if (sc < bestStackScore) {
              bestStackScore = sc;
              bestStackL = sL;
              bestStackT = sT;
            }
          }
        }
        if (bestStackScore < 500 && bestStackScore < bestDlgScore) {
          stage.style.left = `${Math.round(bestStackL)}px`;
          stage.style.top = `${Math.round(bestStackT)}px`;
          return;
        }
      }
      stage.classList.remove('is-stacked');
    }

    if (bestDlgScore < Number.POSITIVE_INFINITY) {
      cardLeft = bestCardL;
      cardTop = bestCardT;
      flipLeft = bestDlgFlip;
      stage.classList.toggle('is-flipped', flipLeft);
    }
  }

  const stageLeft = flipLeft && hasKw ? Math.max(pad, cardLeft - gap - kwW) : cardLeft;
  stage.style.left = `${Math.round(stageLeft)}px`;
  stage.style.top = `${Math.round(cardTop)}px`;

  // Clamp stage vertical alignment if kw column is taller than zoom card
  const stageRect = stage.getBoundingClientRect();
  if (stageRect.bottom > vh - pad) {
    const adjustedTop = Math.max(pad, vh - pad - stageRect.height);
    stage.style.top = `${Math.round(adjustedTop)}px`;
  }
}

function ensureInspectPopover(): HTMLDivElement {
  if (popEl) {
    if (!popEl.isConnected) document.body.appendChild(popEl);
  } else {
    const existing = document.getElementById('card-inspect-pop');
    if (existing instanceof HTMLDivElement) {
      popEl = existing;
    } else {
      popEl = document.createElement('div');
      popEl.id = 'card-inspect-pop';
      popEl.className = 'card-inspect-pop';
      popEl.setAttribute('popover', 'manual');
      document.body.appendChild(popEl);
    }
  }

  if (!globalBound) {
    window.addEventListener(
      'keydown',
      (e: KeyboardEvent) => {
        if (e.key === 'Escape' && isPopOpen()) {
          e.preventDefault();
          e.stopPropagation();
          hideCardInspect(true);
        }
      },
      true,
    );

    const onViewportChange = () => {
      if (!activeCard || !isPopOpen()) return;
      if (!activeCard.isConnected) {
        hideCardInspect(true);
        return;
      }
      const r = activeCard.getBoundingClientRect();
      if (r.bottom < 0 || r.top > window.innerHeight || r.right < 0 || r.left > window.innerWidth) {
        hideCardInspect(true);
        return;
      }
      if (popEl) positionInspect(activeCard, popEl);
    };
    window.addEventListener('scroll', onViewportChange, { passive: true, capture: true });
    window.addEventListener('resize', onViewportChange, { passive: true });

    domObserver = new MutationObserver(() => {
      if (!activeCard) return;
      if (!activeCard.isConnected) {
        hideCardInspect(true);
        return;
      }
      const openDlg = document.querySelector('dialog[open]');
      if (openDlg && !openDlg.contains(activeCard)) {
        hideCardInspect(true);
      }
    });

    globalBound = true;
  }

  return popEl;
}

export function isSpecialHoloCard(def: CardDef): boolean {
  return (def.pool === 'character' && def.rarity === 'rare') || def.pool === 'legend' || def.rarity === 'legend';
}

export function bindHoloInteraction(el: HTMLElement) {
  let rafId: number | null = null;
  let lastX = 0.5;
  let lastY = 0.5;

  const applyVars = () => {
    rafId = null;
    if (!el.isConnected) return;
    const reduced = typeof window !== 'undefined' && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    const nx = Math.max(-1, Math.min(1, (lastX - 0.5) * 2));
    const ny = Math.max(-1, Math.min(1, (lastY - 0.5) * 2));
    const rx = reduced ? 0 : -ny * 10.5;
    const ry = reduced ? 0 : nx * 12.5;
    const hyp = Math.min(1, Math.hypot(nx, ny));
    el.style.setProperty('--rx', `${rx.toFixed(2)}deg`);
    el.style.setProperty('--ry', `${ry.toFixed(2)}deg`);
    el.style.setProperty('--mx', `${(lastX * 100).toFixed(1)}%`);
    el.style.setProperty('--my', `${(lastY * 100).toFixed(1)}%`);
    el.style.setProperty('--foil-x', `${(50 + nx * 36).toFixed(1)}%`);
    el.style.setProperty('--foil-y', `${(50 + ny * 36).toFixed(1)}%`);
    el.style.setProperty('--holo-angle', `${(122 + nx * 42 - ny * 26).toFixed(1)}deg`);
    el.style.setProperty('--sheen-pos', `${(50 + (nx * 0.65 + ny * 0.35) * 44).toFixed(1)}%`);
    el.style.setProperty('--hyp', hyp.toFixed(3));
  };

  el.addEventListener('pointermove', (e: PointerEvent) => {
    const rect = el.getBoundingClientRect();
    if (!rect.width || !rect.height) return;
    lastX = (e.clientX - rect.left) / rect.width;
    lastY = (e.clientY - rect.top) / rect.height;
    el.classList.add('is-tilting');
    if (rafId == null) {
      rafId = window.requestAnimationFrame(applyVars);
    }
  });

  const resetHolo = () => {
    if (rafId != null) {
      window.cancelAnimationFrame(rafId);
      rafId = null;
    }
    el.classList.remove('is-tilting');
    el.style.removeProperty('--rx');
    el.style.removeProperty('--ry');
    el.style.removeProperty('--mx');
    el.style.removeProperty('--my');
    el.style.removeProperty('--foil-x');
    el.style.removeProperty('--foil-y');
    el.style.removeProperty('--holo-angle');
    el.style.removeProperty('--sheen-pos');
    el.style.removeProperty('--hyp');
  };

  el.addEventListener('pointerleave', resetHolo);
  el.addEventListener('pointercancel', resetHolo);
}

export function buildCardInner(
  rc: ResolvedCard,
  def: CardDef,
  opts: CardViewOpts,
  roman: string,
  cost: number,
  costModified: boolean,
  isZoomed: boolean,
): HTMLElement[] {
  const isSmall = !!opts.small && !isZoomed;
  const isSpecialHolo = isSpecialHoloCard(def);
  const art = resolveCardArt(rc.id, def.owner);

  const surface = h('div', { class: 'card-surface' },
    isSpecialHolo ? h('div', { class: 'holo-gold-edge', 'aria-hidden': 'true' }) : null,
    rc.up ? h('div', { class: 'up-forge-filigree', 'aria-hidden': 'true' }) : null,
  );

  const octSize = isZoomed ? 40 : isSmall ? 18 : 20;
  const suitSize = isZoomed ? 16 : isSmall ? 9 : 10;
  const typeIconSize = isZoomed ? 14 : isSmall ? 9 : 10;

  const costOct = h('div', {
    class: `cost-oct${cost < 0 ? ' none' : ''}${costModified ? ' is-cost-modified' : ''}`,
    'aria-label': cost < 0 ? '不可打出' : `费用 ${cost}`,
  },
    svgIcon('icon-oct-frame', 'oct-svg', octSize, octSize),
    h('span', { class: 'cost-num' }, cost < 0 ? '—' : String(cost)),
  );

  const elemChar = SUIT_ELEMENT[rc.suit];
  const suitPill = h('span', {
    class: 's2-suit-pill',
    'aria-label': `${SUIT_NAME[rc.suit] ?? rc.suit}${elemChar && elemChar !== '—' ? ` · ${elemChar}元素` : ''}`,
  },
    svgIcon(`icon-suit-${rc.suit}`, 'icon-suit', suitSize, suitSize),
    rc.suit !== 'none' ? h('span', { class: 's2-suit-elem' }, elemChar) : null,
  );

  const topBar = h('div', { class: 's1-top' },
    costOct,
    h('span', { class: 's1-zenith' }, roman),
    suitPill,
  );

  const nameBar = h('div', { class: 's2-name-bar' },
    h('span', { class: 's2-name' }, rc.name),
  );

  const artImg = art.src
    ? h('img', {
        class: `s2-art${art.isArcanaPending ? ' is-arcana-pending' : ''}`,
        src: art.src,
        style: { objectPosition: art.objectPosition },
        alt: `${rc.name}${art.isArcanaPending ? ' 大阿卡纳暗纹底板' : isSpecialHolo ? ' 特殊稀有卡插画' : ' 卡牌木刻插画'}`,
        decoding: 'async',
        draggable: 'false',
      })
    : null;

  const artFrame = h('div', { class: 's2-art-frame' },
    artImg,
    isSpecialHolo ? h('div', { class: 'holo-foil', 'aria-hidden': 'true' }) : null,
    isSpecialHolo ? h('div', { class: 'holo-sheen', 'aria-hidden': 'true' }) : null,
    h('div', { class: 's2-art-vignette', 'aria-hidden': 'true' }),
    rc.up ? h('span', { class: 'up-plus-badge', 'aria-hidden': 'true' }, '+') : null,
    opts.extra ? h('div', { class: 's2-live-extra' }, opts.extra) : null,
  );

  const typeLabel = TYPE_NAME[def.type] ?? def.type;
  const rarityLabel = RARITY_NAME[def.rarity] ?? def.rarity;
  const typeBar = h('div', {
    class: 's2-type-bar',
    'aria-label': `${typeLabel} · ${rarityLabel}`,
  },
    h('span', { class: 's2-type-wing' },
      h('span', { class: 's2-type-line' }),
      h('span', { class: 's2-rar-gem', title: `稀有度：${rarityLabel}` }),
    ),
    h('span', { class: 's2-type-pill' },
      svgIcon(`icon-type-${def.type}`, 'icon-type', typeIconSize, typeIconSize),
      h('span', {}, typeLabel),
    ),
    h('span', { class: 's2-type-wing' },
      h('span', { class: 's2-rar-gem', title: `稀有度：${rarityLabel}` }),
      h('span', { class: 's2-type-line' }),
    ),
  );

  const descEl = h('div', { class: 's2-desc' });
  descEl.appendChild(renderLiveCardText(rc, opts.livePreview, opts.compareFrom));

  const flavorEl = isZoomed
    ? h('div', { class: 's2-flavor' }, getTarotUprightMeaning(def))
    : null;

  const descBox = h('div', { class: 's2-desc-box' },
    descEl,
    flavorEl,
  );

  return [surface, topBar, nameBar, artFrame, typeBar, descBox];
}

function populateInspect(pop: HTMLDivElement, d: CardInspectPayload, sourceCard: HTMLElement, fromKeyboard: boolean, compactHand: boolean) {
  pop.textContent = '';

  const owner = d.def.owner ? getDB().charById.get(d.def.owner) : null;
  const isSpecialHolo = isSpecialHoloCard(d.def);

  const zoomCard = h('div', {
    class: `card card-zoomed rar-${d.def.rarity} suit-${d.rc.suit} type-${d.def.type}${owner ? ' char-card' : ''}${isSpecialHolo ? ' is-special-holo' : ''}${d.rc.up ? ' upgraded' : ''}${fromKeyboard ? ' is-kb-focus' : ''}`,
    'aria-hidden': 'true',
  }, ...buildCardInner(d.rc, d.def, d.opts, d.roman, d.cost, (d.opts.costOverride != null && d.opts.costOverride !== d.rc.cost) || (d.opts.compareFrom != null && d.opts.compareFrom.cost !== d.rc.cost), true));

  if (!compactHand) {
    if (isSpecialHolo) {
      bindHoloInteraction(zoomCard);
    }

    zoomCard.addEventListener('pointerenter', () => cancelHide());
    zoomCard.addEventListener('pointerleave', () => hideCardInspect(false));
    zoomCard.addEventListener('pointerdown', (e) => {
      if (e.button !== 0 && e.pointerType === 'mouse') return;
      const target = activeCard ?? sourceCard;
      if (!target.isConnected || !target.classList.contains('in-hand')) return;
      const slot = target.closest('.hand-slot') ?? target;
      hideCardInspect(true);
      slot.dispatchEvent(new PointerEvent('pointerdown', {
        bubbles: true,
        cancelable: true,
        clientX: e.clientX,
        clientY: e.clientY,
        button: e.button,
        buttons: e.buttons,
        pointerId: e.pointerId,
        pointerType: e.pointerType,
        isPrimary: e.isPrimary,
      }));
    });
    zoomCard.addEventListener('click', (e) => {
      e.stopPropagation();
      const target = activeCard ?? sourceCard;
      hideCardInspect(true);
      if (target.isConnected) {
        target.click();
      }
    });
  }

  const kwCol = h('div', {
    class: 'inspect-kw-col',
    role: 'tooltip',
  });
  if (!compactHand) {
    kwCol.addEventListener('pointerenter', () => cancelHide());
    kwCol.addEventListener('pointerleave', () => hideCardInspect(false));
  }

  // Header summary box (origin, rarity, cost)
  const rarityLabel = RARITY_NAME[d.def.rarity] ?? d.def.rarity;
  const typeLabel = TYPE_NAME[d.def.type] ?? d.def.type;
  const suitLabel = SUIT_NAME[d.rc.suit] ?? d.rc.suit;
  const costText = d.cost < 0 ? '不可打出' : `${d.cost} 费`;
  kwCol.appendChild(h('div', { class: 'kw-tip-box is-meta-tip' },
    h('div', { class: 'kw-tip-title' }, `${d.rc.name}（${d.roman} · ${d.ownerLabel}）`),
    h('div', { class: 'kw-tip-desc' }, `${costText} · ${rarityLabel}${typeLabel} · ${suitLabel}${d.rc.up ? '（已升级）' : ''}`),
  ));

  if (compactHand) {
    kwCol.appendChild(h('div', { class: 'kw-tip-box is-lore-tip' },
      h('div', { class: 'kw-tip-title' }, '正位牌义'),
      h('div', { class: 'kw-tip-desc' }, getTarotUprightMeaning(d.def)),
    ));
  }

  // Extracted keyword boxes
  const kws = extractCardKeywords(d.rc);
  for (const kw of kws) {
    kwCol.appendChild(h('div', { class: 'kw-tip-box' },
      h('div', { class: 'kw-tip-title' }, kw.label),
      h('div', { class: 'kw-tip-desc' }, kw.desc),
    ));
  }

  // Suit / Element reminder box
  if (d.rc.suit !== 'none') {
    const suitTip = SUIT_TOOLTIP[d.rc.suit];
    kwCol.appendChild(h('div', { class: `kw-tip-box is-suit-tip suit-${d.rc.suit}` },
      h('div', { class: 'kw-tip-title' }, suitTip.label),
      h('div', { class: 'kw-tip-desc' }, suitTip.desc),
    ));
  }

  // Live extra / unplayable warning / pending art / player notes
  if (d.opts.extra) {
    kwCol.appendChild(h('div', { class: 'kw-tip-box is-extra-tip' },
      h('div', { class: 'kw-tip-title' }, '当前动态加成'),
      h('div', { class: 'kw-tip-desc' }, d.opts.extra),
    ));
  }
  if (d.unplayableReason) {
    kwCol.appendChild(h('div', { class: 'kw-tip-box is-warn-tip' },
      h('div', { class: 'kw-tip-title' }, '当前无法打出'),
      h('div', { class: 'kw-tip-desc' }, d.unplayableReason),
    ));
  }
  if (d.isArcanaPending) {
    kwCol.appendChild(h('div', { class: 'kw-tip-box is-meta-tip' },
      h('div', { class: 'kw-tip-title' }, '阿卡纳古刻底纹'),
      h('div', { class: 'kw-tip-desc' }, '专属卡面插画待绘。'),
    ));
  }

  const stage = h('div', { class: `inspect-stage suit-${d.rc.suit}` }, zoomCard, kwCol);
  if (compactHand && kwCol.childElementCount >= 4) {
    kwCol.classList.add('is-two-col');
  }
  pop.appendChild(stage);
}

function showInspectForCard(card: HTMLElement, fromKeyboard = false) {
  if (inspectSuppressed) return;
  const payload = INSPECT_DATA.get(card);
  if (!payload || !card.isConnected) return;

  cancelHide();
  consumeNativeTitle(card);
  const compactHand = isCompactHandInspectCard(card);

  if (activeCard && activeCard !== card) {
    activeCard.classList.remove('is-zoom-source');
    if (activeCard.getAttribute('aria-describedby') === 'card-inspect-pop') {
      activeCard.removeAttribute('aria-describedby');
    }
  }
  activeCard = card;
  if (!compactHand) {
    card.classList.add('is-zoom-source');
  } else {
    card.classList.remove('is-zoom-source');
  }
  card.setAttribute('aria-describedby', 'card-inspect-pop');

  const pop = ensureInspectPopover();
  pop.classList.toggle('is-compact-hand-inspect', compactHand);
  const targetHost = (card.closest('dialog[open]') as HTMLElement | null) ?? (document.querySelector('dialog[open]') as HTMLElement | null) ?? document.body;
  if (pop.parentElement !== targetHost) {
    if (pop.matches(':popover-open')) {
      try {
        (pop as unknown as { hidePopover?: () => void }).hidePopover?.();
      } catch {
        // ignore
      }
    }
    pop.classList.remove(':popover-open');
    targetHost.appendChild(pop);
  }
  populateInspect(pop, payload, card, fromKeyboard, compactHand);

  try {
    const api = pop as unknown as { showPopover?: () => void; hidePopover?: () => void };
    if (pop.matches(':popover-open')) {
      api.hidePopover?.();
    }
    api.showPopover?.();
  } catch {
    // ignore in non-popover test environment
  }
  pop.classList.add(':popover-open');

  positionInspect(card, pop);
  domObserver?.observe(document.body, { childList: true, subtree: true });
}

export function cardView(id: string, opts: CardViewOpts = {}): HTMLElement {
  const db = getDB();
  const rc = db.resolve(id, !!opts.up, opts.suitOverride ?? null);
  const def = rc.def;
  const owner = def.owner ? db.charById.get(def.owner) : null;
  const cost = opts.costOverride ?? rc.cost;
  const costModified = (opts.costOverride != null && opts.costOverride !== rc.cost) || (opts.compareFrom != null && opts.compareFrom.cost !== rc.cost);
  const roman = getCardRoman(id, def);
  const art = resolveCardArt(id, def.owner);
  const isSmall = !!opts.small;
  const isSpecialHolo = isSpecialHoloCard(def);
  const ownerLabel = owner ? owner.name : POOL_LABEL[def.pool];

  const inner = buildCardInner(rc, def, opts, roman, cost, costModified, false);

  const el = h('div', {
    class: `card rar-${def.rarity} suit-${rc.suit} type-${def.type}${owner ? ' char-card' : ''}${isSpecialHolo ? ' is-special-holo' : ''}${rc.up ? ' upgraded' : ''}${isSmall ? ' small' : ''}${opts.price != null ? ' has-price' : ''}`,
    tabindex: '0',
    'data-card-uid': opts.uid != null ? String(opts.uid) : undefined,
    'aria-label': `${rc.name}，${cost < 0 ? '不可打出' : `${cost}费`}，${RARITY_NAME[def.rarity] ?? def.rarity}${TYPE_NAME[def.type] ?? def.type}，${SUIT_NAME[rc.suit]}，${rc.text}`,
  },
    ...inner,
    opts.price != null ? h('div', { class: 'card-price' }, `${opts.price} 星尘`) : null,
  );

  if (isSpecialHolo) {
    bindHoloInteraction(el);
  }

  INSPECT_DATA.set(el, {
    id,
    rc,
    def,
    opts,
    roman,
    ownerLabel,
    cost,
    isArcanaPending: art.isArcanaPending,
  });

  queueMicrotask(() => consumeNativeTitle(el));

  el.addEventListener('pointerenter', () => {
    if (isCompactHandInspectCard(el)) {
      if (activeCard && activeCard !== el) hideCardInspect(true);
      cancelDwell();
      dwellTarget = el;
      dwellTimer = window.setTimeout(() => {
        dwellTimer = null;
        if (dwellTarget === el && el.isConnected && !inspectSuppressed) {
          showInspectForCard(el, false);
        }
      }, 150);
    } else {
      cancelDwell();
      showInspectForCard(el, false);
    }
  });
  el.addEventListener('pointerleave', () => {
    if (el.classList.contains('in-hand')) {
      const slot = el.closest('.hand-slot');
      if (slot instanceof HTMLElement) {
        try {
          if (slot.matches(':hover')) {
            if (!slot.dataset.inspectLeaveBound) {
              slot.dataset.inspectLeaveBound = '1';
              slot.addEventListener('pointerleave', () => {
                delete slot.dataset.inspectLeaveBound;
                if (dwellTarget === el) cancelDwell();
                if (activeCard === el) hideCardInspect(false);
              }, { once: true });
            }
            return;
          }
        } catch {
          // ignore
        }
      }
    }
    if (dwellTarget === el) cancelDwell();
    if (activeCard === el) hideCardInspect(false);
  });
  el.addEventListener('pointerdown', () => {
    if (dwellTarget === el) cancelDwell();
    if (activeCard === el) hideCardInspect(true);
  });
  el.addEventListener('click', () => {
    if (dwellTarget === el) cancelDwell();
    if (activeCard === el) hideCardInspect(true);
  });
  el.addEventListener('focusin', () => {
    cancelDwell();
    showInspectForCard(el, true);
  });
  el.addEventListener('focusout', (e: FocusEvent) => {
    if (dwellTarget === el) cancelDwell();
    if (activeCard !== el) return;
    const next = e.relatedTarget as Node | null;
    if (next && (el.contains(next) || (popEl && popEl.contains(next)))) return;
    hideCardInspect(false);
  });

  return el;
}

export function relicChip(id: string, flash = false): HTMLElement {
  const r = getDB().relicById.get(id)!;
  const el = h('div', {
    class: `relic-chip rr-${r.rarity}${flash ? ' flash' : ''}`,
    'data-relic-id': id,
  },
    h('span', { class: 'relic-chip-icon' },
      h('img', {
        class: 'relic-chip-img',
        src: resolveRelicArt(id),
        alt: '',
        width: 24,
        height: 24,
        decoding: 'async',
        draggable: 'false',
      }),
    ),
    h('span', { class: 'relic-name' }, r.name),
  );
  el.title = `${r.name}（${RARITY_NAME[r.rarity]}）\n${r.text}`;
  return el;
}

export function relicCard(id: string, price?: number): HTMLElement {
  const r = getDB().relicById.get(id)!;
  return h('div', { class: `info-card rr-${r.rarity}` },
    h('div', { class: 'info-title' },
      h('span', { class: 'info-art-frame relic' },
        h('img', {
          class: 'relic-card-img',
          src: resolveRelicArt(id),
          alt: r.name,
          width: 42,
          height: 42,
          decoding: 'async',
          draggable: 'false',
        }),
      ),
      h('span', { class: 'info-title-text' }, r.name),
    ),
    h('div', { class: 'info-meta' }, `星盘铭章 · ${RARITY_NAME[r.rarity]}`),
    h('div', { class: 'info-text' }, r.text),
    price != null ? h('div', { class: 'card-price' }, `${price} 星尘`) : null,
  );
}

export function runeCard(id: string, price?: number): HTMLElement {
  const r = getDB().runeById.get(id)!;
  return h('div', { class: 'info-card rune' },
    h('div', { class: 'info-title' },
      h('span', { class: 'info-art-frame rune' },
        h('img', {
          class: 'rune-card-img',
          src: resolveRuneArt(id),
          alt: r.name,
          width: 40,
          height: 40,
          decoding: 'async',
          draggable: 'false',
        }),
      ),
      h('span', { class: 'info-title-text' }, r.name),
    ),
    h('div', { class: 'info-meta' }, `占星符石${r.target === 'enemy' ? ' · 需选目标' : ''}`),
    h('div', { class: 'info-text' }, r.text),
    price != null ? h('div', { class: 'card-price' }, `${price} 星尘`) : null,
  );
}
