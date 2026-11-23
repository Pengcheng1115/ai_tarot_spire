// 界面与流程：黑曜星仪 · 羊皮星典融合版（标题对开魔导典 → 选主命 → 星径牌阵 → 战斗牌桌与演出 → 结局）
import { getDB, SUIT_NAME, SUIT_ELEMENT, STATUS_NAME, RARITY_NAME } from '../engine/content';
import { Combat } from '../engine/combat';
import type { Answer, CardInst, Choice, EnemyState, Gen } from '../engine/combat';
import { getActLaw, getNodeAffix } from '../engine/celestial';
import { KEYWORD_DEFS } from '../engine/keywords';
import {
  ARENA_BG_PATHS,
  FATE_CARD_PATHS,
  HUD_ICON_PATHS,
  MAP_BG_PATH,
  MAP_NODE_ICON_PATHS,
  PLAYER_FOOL_ART,
  SHOP_BG_PATH,
  STATUS_ICON_PATHS,
  resolveCharCutoutArt,
  resolveEventArt,
  resolveRelicArt,
  resolveRuneArt,
} from '../engine/asset_registry';
import { RunManager, NODE_INFO, MYSTERY_NAME, MYSTERY_FLAVOR } from '../engine/run';
import type { AltarState, MapNode, MysteryResult, Pending, RewardBundle, ShopState, DeckCard, RunState } from '../engine/run';
import type { Effect, RealSuit } from '../engine/types';
import { SUITS } from '../engine/types';
import { h, modal, pickMany, svg, toast } from './dom';
import type { Child } from './dom';
import { buildUpgradeDiffChips, cardView, INTENT_SVG, relicCard, relicChip, runeCard, setCardInspectSuppressed, setPreviewModeInspect, suitBadge, updateCardLiveDesc } from './cards';
import * as sfx from './sfx';
import { MAJOR_ARCANA_ART_PATHS, resolveEnemyArt } from '../engine/card_art_registry';
import {
  NODE_SCENE_BG_PATHS,
  enhanceImageFadeIn,
  preloadActAssets,
  preloadMapNextLayer,
  preloadTitleAndSelect,
  resolveCharAvatarArt,
  resolveCharPortraitWebp,
} from './media';
import {
  animateFateFlip,
  bindHandInteractions,
  captureCombatSnapshot,
  cleanupVfx,
  playCardUpgradeForge,
  playCombatEvents,
} from './vfx';
import type { HandInteractionItem } from './vfx';

const db = getDB();
const root = document.getElementById('app')!;
const SVG_NS = 'http://www.w3.org/2000/svg';
const LS_ASC = 'tarot_spire_asc_unlocked';
const LS_SAVE = 'tarot_spire_save';
const LS_ALL = 'tarot_spire_unlock_all';

const ASC_DESC = [
  '标准难度',
  '每幕地图多 1 个精英节点',
  '普通敌人生命 +10%',
  '精英生命和伤害 +10%',
  'Boss 生命 +12% 和伤害 +10%',
  '篝火休息回复 30% → 25%',
  '起始生命 75 → 70',
  '普通敌人净化需求 2 → 3',
  '起始牌组加入 1 张「迷惘」',
  '商店价格 +15%，换幕回复 50% → 25%',
  '每个 Boss 多一个阶段',
];

interface UIState {
  screen: string;
  m: RunManager | null;
  combat: Combat | null;
  meta: { tier: 'normal' | 'elite' | 'boss'; ambush: boolean; encId: string } | null;
  reward: RewardBundle | null;
  rewardTaken: { card: boolean; cardId?: string; cardUp?: boolean; extras: Set<string>; rune: boolean; bossRelic: boolean; bossRelicId?: string };
  bossTrue: boolean;
  shop: ShopState | null;
  altar: AltarState | null;
  sun: { relic: string | null; gold: number } | null;
  eventId: string | null;
  eventDone: { text: string; log: string[] } | null;
  mystery: MysteryResult | null;
  forgedCards: { id: string; suit?: RealSuit | null }[];
  forgedAnimatePending: boolean;
  mainOffer: string[];
  selectMainFocus: string | null;
  companionOffer: string[];
  targeting: { kind: 'card' | 'rune'; uid: number } | null;
  chatgptSuitPick: 'auto' | RealSuit;
  busy: boolean;
  nodeDone: boolean;
  ascension: number;
}

const S: UIState = {
  screen: 'title', m: null, combat: null, meta: null, reward: null,
  rewardTaken: { card: false, extras: new Set(), rune: false, bossRelic: false }, bossTrue: false,
  shop: null, altar: null, sun: null, eventId: null, eventDone: null, mystery: null, forgedCards: [], forgedAnimatePending: false, mainOffer: [], selectMainFocus: null, companionOffer: [],
  targeting: null, chatgptSuitPick: 'auto', busy: false, nodeDone: false, ascension: 0,
};

let isPreviewMode = false;
let unbindHand: (() => void) | null = null;
let currentHandItems: HandInteractionItem[] = [];
let deferOverModal = false;
let hoveredAimEnemyUid: number | null = null;
let globalInputBound = false;

const ascUnlocked = () => (localStorage.getItem(LS_ALL) === '1' ? 10 : Number(localStorage.getItem(LS_ASC) ?? 0));

function isDevQuery(): boolean {
  return new URLSearchParams(window.location.search).get('dev') === '1';
}

function hudIconImg(src: string, cls = 'hud-ico-img', size = 16, alt = ''): HTMLElement {
  return h('img', {
    class: cls,
    src,
    alt,
    width: size,
    height: size,
    decoding: 'async',
    draggable: 'false',
  });
}

function sfxSpeakerSvg(muted: boolean): string {
  return muted
    ? '<svg viewBox="0 0 20 20" width="14" height="14" aria-hidden="true"><path d="M3.5 7.8h3.4l4.1-3.4v11.2L6.9 12.2H3.5z" fill="currentColor"/><path d="M13.5 7.2l3.8 5.6M17.3 7.2l-3.8 5.6" stroke="currentColor" stroke-width="1.7" stroke-linecap="round"/></svg>'
    : '<svg viewBox="0 0 20 20" width="14" height="14" aria-hidden="true"><path d="M3.5 7.8h3.4l4.1-3.4v11.2L6.9 12.2H3.5z" fill="currentColor"/><path d="M13.3 7.2a4.2 4.2 0 0 1 0 5.6M15.4 5.2a7 7 0 0 1 0 9.6" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round"/></svg>';
}

function syncAllSfxButtons() {
  const muted = sfx.isMuted();
  root.querySelectorAll('[data-sfx-toggle="true"]').forEach((el) => {
    if (!(el instanceof HTMLButtonElement)) return;
    el.classList.toggle('is-muted', muted);
    el.setAttribute('aria-pressed', muted ? 'true' : 'false');
    el.setAttribute('aria-label', muted ? '开启音效' : '静音音效');
    el.title = muted ? '音效已静音（点击开启）' : '音效已开启（点击静音）';
    const ico = el.querySelector('.sfx-ico');
    if (ico instanceof HTMLElement) ico.innerHTML = sfxSpeakerSvg(muted);
    const lbl = el.querySelector('.sfx-label');
    if (lbl instanceof HTMLElement) lbl.textContent = muted ? '静音' : '音效';
  });
}

function sfxToggleButton(compact = false): HTMLElement {
  const muted = sfx.isMuted();
  const icoSpan = h('span', { class: 'svgwrap sfx-ico', html: sfxSpeakerSvg(muted) });
  return h('button', {
    type: 'button',
    class: `top-btn sfx-toggle-btn${compact ? ' is-compact' : ''}${muted ? ' is-muted' : ''}`,
    'data-sfx-toggle': 'true',
    'aria-pressed': muted ? 'true' : 'false',
    'aria-label': muted ? '开启音效' : '静音音效',
    title: muted ? '音效已静音（点击开启）' : '音效已开启（点击静音）',
    onclick: () => {
      sfx.unlockAudio();
      const nextMuted = sfx.toggleMute();
      syncAllSfxButtons();
      if (!nextMuted) sfx.playClick();
    },
  }, icoSpan, h('span', { class: 'sfx-label' }, muted ? '静音' : '音效'));
}

function cancelCombatTargeting(playSound = true) {
  if (!S.targeting) return;
  S.targeting = null;
  hoveredAimEnemyUid = null;
  setCardInspectSuppressed(false);
  if (playSound) sfx.playCancel();
  render();
}

function handleGlobalKeyDown(e: KeyboardEvent) {
  if (S.screen !== 'combat' || !S.combat || S.busy || S.combat.s.over) return;
  if (document.querySelector('dialog[open]')) return;
  if (e.ctrlKey || e.metaKey || e.altKey) return;
  const target = e.target;
  if (target instanceof HTMLElement && target.matches('input, textarea, select')) return;

  if (e.key === 'Escape') {
    if (S.targeting) {
      e.preventDefault();
      cancelCombatTargeting(true);
    }
    return;
  }

  if (/^[1-9]$/.test(e.key)) {
    const k = Number(e.key) - 1;
    const playable = S.combat.s.hand.filter((cd) => S.combat!.canPlay(cd).ok);
    const card = playable[k];
    if (card) {
      e.preventDefault();
      sfx.playClick();
      void clickCardByUid(card.uid);
    } else {
      sfx.playError();
    }
    return;
  }

  if (e.key === 'q' || e.key === 'Q') {
    if (isChatgptFirstCardActive(S.combat)) {
      e.preventDefault();
      cycleChatgptSuitPick();
    }
    return;
  }

  if (e.key === 'e' || e.key === 'E') {
    e.preventDefault();
    sfx.playClick();
    void onEndTurn();
    return;
  }

  if (e.key === ' ') {
    const active = document.activeElement;
    if (active instanceof HTMLElement && active.closest('.hand-slot, button, [role="button"], .relic-chip')) return;
    e.preventDefault();
    sfx.playClick();
    void onEndTurn();
  }
}

function useIcon(symbolId: string, cls = '', w = 16, hPx = 16): SVGSVGElement {
  const el = document.createElementNS(SVG_NS, 'svg');
  if (cls) el.setAttribute('class', cls);
  el.setAttribute('width', String(w));
  el.setAttribute('height', String(hPx));
  el.setAttribute('aria-hidden', 'true');
  const use = document.createElementNS(SVG_NS, 'use');
  use.setAttribute('href', `#${symbolId}`);
  el.appendChild(use);
  return el;
}

function octPanel(wrapCls: string, frameCls: string, innerCls: string, ...children: Child[]): HTMLElement {
  return h('div', { class: `oct-wrap ${wrapCls}`.trim() },
    h('div', { class: `oct-frame ${frameCls}`.trim() },
      h('div', { class: `oct-inner ${innerCls}`.trim() }, ...children)));
}

function nodeArcanaFrame(artSrc: string, alt: string): HTMLElement {
  return h('div', { class: 'node-arcana-showcase' },
    h('div', { class: 'node-arcana-showcase-inner' },
      h('img', { src: artSrc, alt, width: 480, height: 360, decoding: 'async', draggable: 'false' })));
}

function nodeSceneBackdrop(sceneKey: keyof typeof NODE_SCENE_BG_PATHS, alt: string): HTMLElement {
  return h('div', { class: 'node-scene-backdrop', 'aria-hidden': 'true' },
    h('img', {
      class: 'node-scene-bg-img',
      src: NODE_SCENE_BG_PATHS[sceneKey],
      alt,
      width: 1920,
      height: 1080,
      decoding: 'sync',
      fetchpriority: 'high',
      draggable: 'false',
    }),
    h('div', { class: 'node-scene-vignette' }),
  );
}

function eventArcanaFrame(evId: string, alt: string): HTMLElement {
  const img = h('img', {
    src: resolveEventArt(evId),
    alt,
    width: 480,
    height: 360,
    decoding: 'async',
    draggable: 'false',
  });
  img.addEventListener('error', () => {
    if (img.dataset.fallbackUsed) return;
    img.dataset.fallbackUsed = '1';
    img.setAttribute('src', MAJOR_ARCANA_ART_PATHS.major_02_priestess);
  });
  return h('div', { class: 'node-arcana-showcase is-event-art' },
    h('div', { class: 'node-arcana-showcase-inner' }, img));
}

function forgedCardsShowcase(): HTMLElement | null {
  if (!S.forgedCards.length) return null;
  return h('div', { class: 'forge-result-stage' },
    h('div', { class: 'forge-result-kicker' },
      useIcon('icon-forge-star', 'forge-star-ico', 13, 13),
      '星锻强化完成'),
    h('div', { class: 'forge-result-cards' }, S.forgedCards.map((fc) => {
      const cardEl = cardView(fc.id, { up: true, suitOverride: fc.suit ?? null });
      cardEl.setAttribute('data-forged-card', 'true');
      return cardEl;
    })),
  );
}

function interactiveRelicChip(id: string, flash = false): HTMLElement {
  const chip = relicChip(id, flash);
  chip.setAttribute('tabindex', '0');
  chip.setAttribute('role', 'button');
  const openRelic = () => {
    const def = db.relicById.get(id)!;
    const close = modal(`铭章详情 · ${def.name}`, h('div', { class: 'row' }, relicCard(id)), [{ label: '关闭', onClick: () => close(), primary: true }]);
  };
  chip.addEventListener('click', openRelic);
  chip.addEventListener('keydown', (e: KeyboardEvent) => {
    if (e.key === 'Enter' || e.key === ' ') {
      e.preventDefault();
      openRelic();
    }
  });
  return chip;
}

export function start() {
  if (!globalInputBound) {
    globalInputBound = true;
    const unlockGesture = () => sfx.unlockAudio();
    window.addEventListener('pointerdown', unlockGesture, { passive: true, capture: true });
    window.addEventListener('keydown', (e: KeyboardEvent) => {
      sfx.unlockAudio();
      handleGlobalKeyDown(e);
    });
    window.addEventListener('contextmenu', (e: MouseEvent) => {
      if (S.screen === 'combat' && S.targeting) {
        e.preventDefault();
        cancelCombatTargeting(true);
      }
    });
  }

  const params = new URLSearchParams(window.location.search);
  const prodPreview = params.get('prod_preview');
  if (prodPreview) {
    const ids = prodPreview
      .split(',')
      .map((s) => s.trim())
      .filter((s) => s.length > 0 && db.cards.has(s));
    if (ids.length > 0) {
      bootProdPreview(ids, params.get('up') === '1', params.get('enc'));
      return;
    }
  }
  const devScreen = isDevQuery() ? params.get('screen') : null;
  if (devScreen && bootDevScreen(devScreen, params)) {
    return;
  }
  preloadTitleAndSelect(db);
  render();
}

function bootDevScreen(screenParam: string, params: URLSearchParams): boolean {
  isPreviewMode = false;
  setPreviewModeInspect(false);
  hoveredAimEnemyUid = null;
  cleanupVfx();
  setCardInspectSuppressed(false);

  const asc = Math.max(0, Math.min(10, Number(params.get('asc') ?? 0) || 0));
  const reqMain = params.get('main');
  const mainId = reqMain && db.charById.has(reqMain) ? reqMain : 'deepseek';
  const m = RunManager.newRun(db, 20261123, asc, mainId);
  m.ensureRuneSlots();

  const advancePathToFloor = (targetFloor: number) => {
    let cur = m.r.nodes.find((n) => n.floor === 1 && n.next.length > 0) ?? m.r.nodes.find((n) => n.floor === 1);
    while (cur && cur.floor < targetFloor) {
      cur.visited = true;
      m.r.currentNodeId = cur.id;
      const nextId = cur.next[0];
      cur = nextId ? m.node(nextId) : undefined;
    }
    if (cur) {
      cur.visited = true;
      m.r.currentNodeId = cur.id;
    }
  };

  const setupActAndPath = (act: number, floor: number) => {
    m.r.act = act;
    m.generateMap();
    advancePathToFloor(floor);
  };

  const launchCombat = (encId: string, tier: 'normal' | 'elite' | 'boss', customHandIds?: string[]) => {
    const enc = db.encounterById.get(encId)!;
    const c = Combat.create(db, m.combatContext(), {
      deck: m.r.deck.map((d) => ({ id: d.id, up: d.up, suit: d.suit ?? null })),
      hp: m.r.hp,
      maxHp: m.r.maxHp,
      enemyIds: enc.enemies,
      seed: 20261123,
      runes: m.r.runes,
    });
    c.recordEvents = false;
    m.sync();
    S.combat = c;
    S.meta = { tier, ambush: false, encId };
    S.targeting = null;
    S.chatgptSuitPick = 'auto';
    S.screen = 'combat';
    render();
    void runCombatAction(c, () => c.start()).then(() => {
      if (S.combat !== c) return;
      if (customHandIds && customHandIds.length) {
        c.s.hand = customHandIds
          .filter((id) => db.cards.has(id))
          .map((id, idx) => ({
            uid: ++c.s.uidSeq,
            id,
            up: idx === 1,
            charge: 0,
            suit: null,
          }));
        c.s.player.energy = Math.max(c.s.player.energy, 3);
        render();
      }
    });
  };

  S.m = m;
  S.combat = null;
  S.meta = null;
  S.reward = null;
  S.rewardTaken = { card: false, extras: new Set(), rune: false, bossRelic: false };
  S.bossTrue = false;
  S.shop = null;
  S.altar = null;
  S.sun = null;
  S.eventId = null;
  S.eventDone = null;
  S.mystery = null;
  S.forgedCards = [];
  S.forgedAnimatePending = false;
  S.nodeDone = false;

  switch (screenParam) {
    case 'map': {
      setupActAndPath(1, 3);
      m.addCompanion('gemini');
      m.addRelic('relic_silver_moon');
      m.addRelic('relic_wind_feather');
      m.addRune('rune_star_prism');
      m.addRune('rune_sealing_amber');
      S.screen = 'map';
      render();
      return true;
    }
    case 'combat_normal': {
      setupActAndPath(1, 2);
      m.addCompanion('gemini');
      m.addRelic('relic_silver_moon');
      m.addRelic('relic_wind_feather');
      m.addRune('rune_star_prism');
      m.addRune('rune_sealing_amber');
      const reqEnc = params.get('enc');
      const enc = (reqEnc ? db.encounterById.get(reqEnc) : undefined) ?? db.encounterById.get('enc_act1_cup_two') ?? db.encountersFor(1, 'normal')[0];
      launchCombat(enc.id, 'normal', ['deepseek_c09', 'deepseek_c08', 'deepseek_c01', 'basic_cup_guard', 'basic_sword_strike']);
      return true;
    }
    case 'combat_elite': {
      setupActAndPath(2, 6);
      m.addCompanion('gemini');
      m.addRelic('relic_silver_moon');
      m.addRelic('relic_wind_feather');
      m.addRelic('relic_whetstone_edge');
      m.addRune('rune_star_prism');
      m.addRune('rune_sealing_amber');
      const enc = db.encounterById.get('enc_act2_elite_emperor') ?? db.encountersFor(2, 'elite')[0];
      launchCombat(enc.id, 'elite', ['deepseek_c08', 'deepseek_c09', 'deepseek_c03', 'basic_cup_guard', 'basic_sword_strike']);
      return true;
    }
    case 'combat_boss': {
      setupActAndPath(3, 13);
      m.r.hp = 58;
      m.addCompanion('gemini');
      m.addCompanion(params.get('comp2') === 'kimi' ? 'kimi' : 'claude');
      m.addRelic('relic_silver_moon');
      m.addRelic('relic_wind_feather');
      m.addRelic('relic_stone_shield');
      m.addRelic('relic_whetstone_edge');
      m.addRune('rune_star_prism');
      m.addRune('rune_sealing_amber');
      const enc = db.encounterById.get('enc_act3_boss_world') ?? db.encountersFor(3, 'boss')[0];
      launchCombat(enc.id, 'boss', ['deepseek_c08', 'deepseek_c14', 'deepseek_c09', 'basic_cup_guard', 'basic_sword_strike']);
      return true;
    }
    case 'reward': {
      setupActAndPath(2, 6);
      m.addRelic('relic_silver_moon');
      const enc = db.encounterById.get('enc_act2_elite_chariot') ?? db.encountersFor(2, 'elite')[0];
      S.meta = { tier: 'elite', ambush: false, encId: enc.id };
      const sum = [{ defId: 'act2_elite_chariot', tier: 'elite' as const, purified: true, latePurified: false, phase: 1, reward: 'cup_06', special: null, killedTurn: 2, alive: false }];
      const bundle = m.combatRewards(sum, 'elite', false);
      if (!bundle.rune && db.runes.length) bundle.rune = db.runes[0].id;
      if (!bundle.extraCards.length) {
        const uc = db.publicCards('uncommon')[0];
        if (uc) bundle.extraCards = [uc.id];
      }
      if (!bundle.relic) {
        const rel = db.relics.find((r) => !m.r.relics.includes(r.id));
        if (rel) bundle.relic = rel.id;
      }
      S.reward = bundle;
      S.screen = 'reward';
      render();
      return true;
    }
    case 'shop': {
      setupActAndPath(1, 5);
      m.r.gold = 360;
      m.addRelic('relic_silver_moon');
      m.addRelic('relic_wind_feather');
      m.addRune(db.runes[0].id);
      S.shop = m.makeShop();
      S.screen = 'shop';
      render();
      return true;
    }
    case 'campfire': {
      setupActAndPath(1, 4);
      m.r.hp = 48;
      S.screen = 'campfire';
      render();
      return true;
    }
    case 'mystery': {
      setupActAndPath(1, 3);
      S.mystery = params.get('mystery') === 'reversed' ? 'reversed' : 'upright';
      S.screen = 'mystery';
      render();
      return true;
    }
    case 'event': {
      setupActAndPath(1, 4);
      const ev = db.events.find((e) => e.options.length >= 3) ?? db.events[0];
      S.eventId = ev.id;
      S.eventDone = null;
      S.screen = 'event';
      render();
      return true;
    }
    case 'sun': {
      setupActAndPath(1, 7);
      S.sun = m.sunReward();
      if (S.sun.relic) m.addRelic(S.sun.relic);
      m.r.gold += S.sun.gold;
      S.screen = 'sun';
      render();
      return true;
    }
    case 'temperance': {
      setupActAndPath(2, 5);
      S.screen = 'temperance';
      render();
      return true;
    }
    case 'judgment': {
      setupActAndPath(2, 8);
      S.screen = 'judgment';
      render();
      return true;
    }
    case 'hanged': {
      setupActAndPath(2, 6);
      m.r.hp = 60;
      S.screen = 'hanged';
      render();
      return true;
    }
    case 'altar': {
      setupActAndPath(2, 5);
      m.r.gold = 260;
      S.altar = m.makeAltar();
      S.screen = 'altar';
      render();
      return true;
    }
    case 'companion': {
      setupActAndPath(1, 13);
      m.r.act = 1;
      S.companionOffer = m.companionOffer();
      S.screen = 'companion';
      render();
      return true;
    }
    case 'ending_win': {
      setupActAndPath(3, 13);
      m.r.bossesBeaten = 3;
      m.addCompanion('gemini');
      m.addCompanion('kimi');
      m.addRelic('relic_silver_moon');
      m.addRelic('relic_ember');
      m.addRelic('relic_wind_feather');
      m.r.legendsDropped = ['legend_death', 'legend_tower'];
      m.r.ending = 'true';
      S.screen = 'ending';
      render();
      return true;
    }
    case 'ending_lose': {
      setupActAndPath(2, 9);
      m.r.bossesBeaten = 1;
      m.addCompanion('gemini');
      m.r.ending = 'dead';
      S.screen = 'ending';
      render();
      return true;
    }
    default:
      return false;
  }
}

function bootProdPreview(testIds: string[], upgradeFirst = false, encParam: string | null = null) {
  isPreviewMode = true;
  setPreviewModeInspect(true);
  hoveredAimEnemyUid = null;
  cleanupVfx();
  setCardInspectSuppressed(false);
  const encId = encParam && db.encounterById.has(encParam)
    ? encParam
    : (db.encounterById.has('enc_act1_aces') ? 'enc_act1_aces' : db.encounters[0].id);
  const m = RunManager.newRun(db, 20261121, 0, 'deepseek');
  S.m = m;
  const enc = db.encounterById.get(encId)!;
  m.r.act = enc.act;
  m.ensureRuneSlots();
  const c = Combat.create(db, m.combatContext(), {
    deck: m.r.deck.map((d) => ({ id: d.id, up: d.up, suit: d.suit ?? null })),
    hp: m.r.hp,
    maxHp: m.r.maxHp,
    enemyIds: enc.enemies,
    seed: 20261121,
    runes: m.r.runes,
  });
  c.recordEvents = false;
  m.sync();
  S.combat = c;
  S.meta = { tier: enc.tier, ambush: false, encId };
  S.targeting = null;
  S.chatgptSuitPick = 'auto';
  c.log('正式版卡面预览：实时加载手牌');
  go('combat');
  void runCombatAction(c, () => c.start()).then(() => {
    if (S.combat !== c) return;
    c.s.hand = testIds.map((id, idx) => ({
      uid: ++c.s.uidSeq,
      id,
      up: upgradeFirst && idx === 0,
      charge: 0,
      suit: null,
    }));
    c.s.player.energy = 3;
    render();
  });
}

function go(screen: string) {
  if (S.screen === 'combat' && screen !== 'combat') {
    cleanupVfx();
    unbindHand?.();
    unbindHand = null;
    currentHandItems = [];
    hoveredAimEnemyUid = null;
    S.targeting = null;
    S.chatgptSuitPick = 'auto';
    setCardInspectSuppressed(false);
  }
  if (screen === 'map') {
    S.forgedCards = [];
    S.forgedAnimatePending = false;
  }
  S.screen = screen;
  if (screen === 'select_main') {
    preloadTitleAndSelect(db);
  }
  if (screen === 'map' && S.m) {
    S.m.sync();
    localStorage.setItem(LS_SAVE, JSON.stringify(S.m.r));
  }
  render();
}

function isChatgptFirstCardActive(c: Combat): boolean {
  return !c.s.firstCardPlayed && !c.s.over && c.hasSpecial('chatgpt_first_card_any_suit');
}

function resolveChatgptSuitForCard(c: Combat, card: CardInst): RealSuit | undefined {
  if (!isChatgptFirstCardActive(c)) return undefined;
  const forbid = c.s.forbid;
  if (S.chatgptSuitPick !== 'auto' && S.chatgptSuitPick !== forbid) {
    return S.chatgptSuitPick;
  }
  const cardSuit = c.effSuit(card);
  if (cardSuit !== 'none' && cardSuit !== forbid) {
    return cardSuit;
  }
  return undefined;
}

function buildHandCardExtras(
  c: Combat,
  card: CardInst,
  preview: { damages: { base: number; final: number }[]; blocks: { base: number; final: number }[] },
  chosenSuit?: RealSuit,
): string | undefined {
  const rc = c.rc(card);
  const extras: string[] = [];
  if (rc.keywords.includes('charge') && card.charge) {
    extras.push(`蓄势 +${card.charge * (c.hasSpecial('claude_steady_stance') ? 3 : 2)}`);
  }
  if (rc.keywords.includes('chant') && c.s.powersPlayed) {
    extras.push(`咏唱 +${c.s.powersPlayed * 2}`);
  }
  const eff = chosenSuit ?? c.effSuit(card);
  if (eff !== 'none' && c.s.chainSuit === eff && c.s.chainCount) {
    extras.push(`连打 +${c.chainBonusFor(c.s.chainCount + 1)}`);
  }
  if (rc.id === 'claude_c05' && preview.damages[0]?.final > 0) {
    extras.push(`格挡伤 ${preview.damages[0].final}`);
  }
  return extras.join(' · ') || undefined;
}

function updateHandLivePreviews(c: Combat, enemyUid: number | null) {
  hoveredAimEnemyUid = enemyUid;
  const handEl = root.querySelector('.hand');
  if (!(handEl instanceof HTMLElement)) return;
  for (const card of c.s.hand) {
    const cardEl = handEl.querySelector(`[data-card-uid="${card.uid}"]`);
    if (!(cardEl instanceof HTMLElement)) continue;
    const chosenSuit = resolveChatgptSuitForCard(c, card);
    const preview = c.previewCardEffects(card, enemyUid ?? undefined, chosenSuit);
    const extraText = buildHandCardExtras(c, card, preview, chosenSuit);
    updateCardLiveDesc(cardEl, c.rc(card), preview, extraText);
  }
}

function selectChatgptSuitPick(next: 'auto' | RealSuit) {
  const c = S.combat;
  if (!c || !isChatgptFirstCardActive(c)) return;
  if (next !== 'auto' && c.s.forbid === next) {
    sfx.playError();
    return;
  }
  S.chatgptSuitPick = next;
  const bar = root.querySelector('.chatgpt-suit-bar');
  if (bar instanceof HTMLElement) {
    bar.querySelectorAll('[data-chatgpt-suit]').forEach((btn) => {
      if (!(btn instanceof HTMLButtonElement)) return;
      const key = btn.getAttribute('data-chatgpt-suit');
      const active = key === S.chatgptSuitPick && !btn.disabled;
      btn.classList.toggle('is-active', active);
      btn.setAttribute('aria-pressed', active ? 'true' : 'false');
    });
  }
  for (const it of currentHandItems) {
    const card = c.s.hand.find((cd) => cd.uid === it.uid);
    if (card) {
      it.suit = resolveChatgptSuitForCard(c, card) ?? c.effSuit(card);
    }
  }
  updateHandLivePreviews(c, hoveredAimEnemyUid);
}

function cycleChatgptSuitPick() {
  const c = S.combat;
  if (!c || !isChatgptFirstCardActive(c)) return;
  const options: ('auto' | RealSuit)[] = ['auto', ...SUITS.filter((su) => su !== c.s.forbid)];
  const idx = options.indexOf(S.chatgptSuitPick);
  const next = options[(idx + 1) % options.length];
  sfx.playClick();
  selectChatgptSuitPick(next);
}

function mountCombatInteractions(c: Combat) {
  const handEl = root.querySelector('.hand');
  if (!(handEl instanceof HTMLElement)) return;
  const items: HandInteractionItem[] = [];
  for (const card of c.s.hand) {
    const cardEl = handEl.querySelector(`[data-card-uid="${card.uid}"]`);
    if (!(cardEl instanceof HTMLElement)) continue;
    const slotEl = cardEl.closest('.hand-slot');
    if (!(slotEl instanceof HTMLElement)) continue;
    const chk = c.canPlay(card);
    const rc = c.rc(card);
    items.push({
      slotEl,
      cardEl,
      uid: card.uid,
      playable: !S.busy && !c.s.over && chk.ok,
      needsTarget: c.needsTarget(rc.effects),
      suit: resolveChatgptSuitForCard(c, card) ?? c.effSuit(card),
    });
  }
  currentHandItems = items;
  unbindHand?.();
  unbindHand = bindHandInteractions({
    handEl,
    items,
    selectedUid: S.targeting?.kind === 'card' ? S.targeting.uid : null,
    onDragStateChange: (dragging) => setCardInspectSuppressed(dragging || Boolean(S.targeting)),
    onTargetHoverChange: (enemyUid) => updateHandLivePreviews(c, enemyUid),
    onCancelAim: () => {
      S.targeting = null;
      hoveredAimEnemyUid = null;
      setCardInspectSuppressed(false);
      render();
    },
    onPlay: (uid, targetUid) => void playCardByUid(uid, targetUid),
    onClickSelect: (uid) => void clickCardByUid(uid),
  });
}

function syncCombatAfterVfx(c: Combat) {
  if (c.s.over) {
    render();
    return;
  }
  const endBtn = root.querySelector('#btn-end-turn');
  if (endBtn instanceof HTMLButtonElement) {
    endBtn.disabled = S.busy || !!c.s.over;
  }
  mountCombatInteractions(c);
}

function render() {
  unbindHand?.();
  unbindHand = null;
  currentHandItems = [];
  root.innerHTML = '';
  const fn: Record<string, () => Child> = {
    title: renderTitle, select_main: renderSelectMain, map: renderMap, mystery: renderMystery, combat: renderCombat,
    reward: renderReward, shop: renderShop, campfire: renderCampfire, event: renderEvent, temperance: renderTemperance,
    judgment: renderJudgment, sun: renderSun, hanged: renderHanged, altar: renderAltar, companion: renderCompanion, ending: renderEnding,
  };
  const out = (fn[S.screen] ?? renderTitle)();
  const wrap = h('div', { class: `screen screen-${S.screen}` }, out);
  root.appendChild(wrap);
  enhanceImageFadeIn(wrap);
  if (S.screen === 'map' && S.m) {
    const act = S.m.r.act;
    void preloadMapNextLayer(db, S.m).then(() => preloadActAssets(db, act));
  }
  if (S.screen === 'combat' && S.combat) {
    mountCombatInteractions(S.combat);
    S.combat.s.flash = [];
  } else if (S.screen === 'mystery') {
    const fateEl = wrap.querySelector('.fate-card');
    if (fateEl instanceof HTMLElement) animateFateFlip(fateEl);
  }
  if (S.forgedAnimatePending) {
    S.forgedAnimatePending = false;
    wrap.querySelectorAll('[data-forged-card]').forEach((el) => {
      if (el instanceof HTMLElement) void playCardUpgradeForge(el);
    });
  }
}

// ======================= 通用部件 =======================
function topbar(): HTMLElement {
  const m = S.m!;
  const r = m.r;
  const node = m.node(r.currentNodeId);
  return h('header', { class: 'topbar' },
    h('div', { class: 'tb-left' },
      h('span', { class: 'tb-hp' }, hudIconImg(HUD_ICON_PATHS.hp_heart, 'hud-ico-img is-heart', 16), h('b', {}, '生命 '), h('span', { class: 'num' }, `${r.hp}/${r.maxHp}`)),
      h('span', { class: 'tb-gold' }, hudIconImg(HUD_ICON_PATHS.stardust, 'hud-ico-img', 16), h('b', {}, '星尘 '), h('span', { class: 'num' }, String(r.gold))),
      h('span', {}, `第 ${r.act} 幕 · 第 ${node?.floor ?? 0} 层`),
      h('span', { class: 'tb-asc' }, `逆位等级 ${r.ascension}`),
      h('button', { type: 'button', class: 'top-btn', onclick: () => { sfx.playClick(); showDeck(); } }, hudIconImg(HUD_ICON_PATHS.deck_back, 'hud-ico-img', 15), `牌组 ${r.deck.length}`),
      h('button', { type: 'button', class: 'top-btn', onclick: () => { sfx.playClick(); showCodexModal('ring', Math.max(0, ARCANA_RING.findIndex((x) => x.charId === r.mainId))); } }, useIcon('icon-celestial', '', 14, 14), '星环图鉴（0～XXI）'),
      sfxToggleButton(false),
    ),
    h('div', { class: 'tb-rail' }, r.relics.length ? r.relics.map((id) => interactiveRelicChip(id)) : h('span', { class: 'dim small' }, '铜轨上还没有铭章')),
    h('div', { class: 'tb-runes' }, runeSlotsMap()),
  );
}

function runeSlotsMap(): HTMLElement[] {
  const m = S.m!;
  m.ensureRuneSlots();
  return m.r.runes.map((rid, i) => {
    if (!rid) return h('div', { class: 'rune-slot empty', title: '空符石槽' }, '空槽');
    const def = db.runeById.get(rid)!;
    const mapUsable = def.special === 'reveal_next_layer_veil' || (def.effects.length > 0 && def.effects.every((e) => e.op === 'heal'));
    return h('button', {
      type: 'button',
      class: `rune-slot${mapUsable && S.screen === 'map' ? ' usable' : ' disabled'}`,
      title: `${def.name}\n${def.text}${mapUsable ? '\n（地图上可使用）' : '\n（战斗中使用）'}`,
      onclick: () => {
        if (S.screen !== 'map' || !mapUsable) {
          sfx.playError();
          return toast(mapUsable ? '请在地图上使用' : '这枚符石只能在战斗中使用');
        }
        if (def.special === 'reveal_next_layer_veil') m.revealNextLayer();
        else for (const e of def.effects) if (e.op === 'heal') m.heal(e.n);
        m.r.runes[i] = null;
        sfx.playPurify();
        toast(`捏碎符石：${def.name}`);
        go('map');
      },
    },
      h('img', {
        class: 'rune-chip-img',
        src: resolveRuneArt(rid),
        alt: '',
        width: 22,
        height: 22,
        decoding: 'async',
        draggable: 'false',
      }),
      h('span', { class: 'rune-slot-name' }, def.name),
    );
  });
}

function showDeck(cards?: DeckCard[], title = '当前牌组') {
  const deck = cards ?? S.m!.r.deck;
  const sorted = [...deck].sort((a, b) => db.card(a.id).suit.localeCompare(db.card(b.id).suit) || a.id.localeCompare(b.id));
  const close = modal(`${title}（${deck.length} 张）`, h('div', { class: 'pick-grid' }, sorted.map((d) => cardView(d.id, { up: d.up, suitOverride: d.suit ?? null, small: true }))),
    [{ label: '关闭', onClick: () => close(), primary: true }], true);
}

interface ArcanaStation {
  roman: string;
  name: string;
  kind: 'player' | 'char' | 'node' | 'elite' | 'boss';
  short: string;
  role: string;
  charId?: string;
  artSrc?: string;
  legendCardId?: string;
}

const ARCANA_RING: ArcanaStation[] = [
  { roman: '0', name: '愚者', kind: 'player', short: '愚者 · 玩家', role: '空白的起点：由玩家扮演，走完愚者之旅并在第二阶段净化「世界」后回到 0', artSrc: MAJOR_ARCANA_ART_PATHS.major_00_fool },
  { roman: 'I', name: '魔术师', kind: 'char', short: 'ChatGPT', role: '权杖（火）· 主命强化「咏唱」且每回合第 1 张牌视为任意花色', charId: 'chatgpt' },
  { roman: 'II', name: '女祭司', kind: 'node', short: '？事件', role: '未知节点：石榴纹帷幕，进入时抽牌决定正面事件、代价事件、伏击或秘宝', artSrc: MAJOR_ARCANA_ART_PATHS.major_02_priestess },
  { roman: 'III', name: '皇后', kind: 'node', short: '商店', role: '商店节点：消耗星尘购买公共小阿卡纳、占星符石、铭章及删牌服务', artSrc: MAJOR_ARCANA_ART_PATHS.major_03_empress },
  { roman: 'IV', name: '皇帝', kind: 'elite', short: '精英 Boss', role: '逆位皇帝（火）· 独断 / 铁律 / 暴政：下回合禁止使用特定花色，净化解除禁令', artSrc: './assets/cards/legend_emperor.webp', legendCardId: 'legend_emperor' },
  { roman: 'V', name: '教皇', kind: 'node', short: '星坛', role: '星坛节点：用星尘兑换你尚未拥有的主命角色牌（第 2 幕后开放稀有牌）', artSrc: MAJOR_ARCANA_ART_PATHS.major_05_hierophant },
  { roman: 'VI', name: '恋人', kind: 'char', short: 'Gemini', role: '宝剑（风）· 主命强化「连击」，同花色连打加成作用于连击的每一段', charId: 'gemini' },
  { roman: 'VII', name: '战车', kind: 'elite', short: '精英', role: '逆位战车（水）· 脱缰 / 狂奔 / 失控：随机多段乱撞冲击', artSrc: './assets/cards/legend_chariot.webp', legendCardId: 'legend_chariot' },
  { roman: 'VIII', name: '力量', kind: 'char', short: 'Claude', role: '权杖（火）· 主命强化「蓄势」，回合开始保留一半格挡并提高蓄势成长', charId: 'claude' },
  { roman: 'IX', name: '隐士', kind: 'node', short: '篝火', role: '篝火节点：休息回复最大生命，或冥想免费升级 1 张牌', artSrc: MAJOR_ARCANA_ART_PATHS.major_09_hermit },
  { roman: 'X', name: '命运之轮', kind: 'char', short: '千问 Qwen', role: '星币（土）· 主命强化「占卜 / 星币」，操控牌顶并衍生零费星币', charId: 'qwen' },
  { roman: 'XI', name: '正义', kind: 'char', short: '智谱 GLM', role: '宝剑（风）· 主命强化「印记 / 裁决」，叠层后一举引爆处决', charId: 'glm' },
  { roman: 'XII', name: '倒吊人', kind: 'node', short: '献祭', role: '献祭节点：以当前生命或最大生命为代价换取稀有公共牌或罕见铭章', artSrc: MAJOR_ARCANA_ART_PATHS.major_12_hanged },
  { roman: 'XIII', name: '死神', kind: 'boss', short: '第 1 幕 Boss', role: '逆位死神（水）· 抗拒结束：3 阶段站起，需回合内净化或溢出伤害 ≥ 8 才能终结', artSrc: './assets/cards/legend_death.webp', legendCardId: 'legend_death' },
  { roman: 'XIV', name: '节制', kind: 'node', short: '删改', role: '删改节点：删除 1 张多余卡牌，或改换 1 张卡牌的花色', artSrc: MAJOR_ARCANA_ART_PATHS.major_14_temperance },
  { roman: 'XV', name: '恶魔', kind: 'char', short: 'Grok', role: '星币（土）· 主命强化「契约」，主动损血换取爆发、锋锐与高额收益', charId: 'grok' },
  { roman: 'XVI', name: '高塔', kind: 'boss', short: '第 2 幕 Boss', role: '逆位高塔（火）· 每回合加盖 1 层塔层叠甲，第 6 层倾覆重击；净化使其当场自塌', artSrc: './assets/cards/legend_tower.webp', legendCardId: 'legend_tower' },
  { roman: 'XVII', name: '星星', kind: 'char', short: '小 DeepSeek', role: '圣杯（水）· 主命强化「回流」，掌控过牌、回能与续航回流', charId: 'deepseek' },
  { roman: 'XVIII', name: '月亮', kind: 'char', short: 'Kimi', role: '圣杯（水）· 主命强化「潮汐」，缩短满月阈值并引爆高额潮汐伤害', charId: 'kimi' },
  { roman: 'XIX', name: '太阳', kind: 'node', short: '宝箱', role: '宝箱节点：开启太阳铜匣稳定获得 1 个星盘铭章与星尘', artSrc: MAJOR_ARCANA_ART_PATHS.major_19_sun },
  { roman: 'XX', name: '审判', kind: 'node', short: '升级', role: '审判节点：唤醒沉睡牌纹，免费升级牌组中 2 张牌', artSrc: MAJOR_ARCANA_ART_PATHS.major_20_judgment },
  { roman: 'XXI', name: '世界', kind: 'boss', short: '最终 Boss', role: '逆位世界（土）· 第 3 幕关底，半血洗回弃牌堆进入第 2 阶段；二阶段净化击杀进入真结局', artSrc: MAJOR_ARCANA_ART_PATHS.major_21_world },
];

type CodexTab = 'ring' | 'public' | 'misc' | 'relics' | 'runes';

function showCodexModal(initialTab: CodexTab = 'ring', initialArcanaIdx = 0) {
  let activeTab: CodexTab = initialTab;
  let selArcana = Math.max(0, Math.min(ARCANA_RING.length - 1, initialArcanaIdx));
  let showUpgraded = false;
  let publicSuitFilter: RealSuit | 'all' = 'all';

  const container = h('div', { class: 'codex-wrap' });
  const tabsBar = h('div', { class: 'codex-bar' });
  const bodyWrap = h('div', { class: 'codex-body' });
  container.appendChild(tabsBar);
  container.appendChild(bodyWrap);

  const TABS: { id: CodexTab; label: string }[] = [
    { id: 'ring', label: '0～XXI 星环与角色' },
    { id: 'public', label: `公共牌 ${db.publicCards().length}` },
    { id: 'misc', label: '传说与特殊' },
    { id: 'relics', label: `星盘铭章 ${db.relics.length}` },
    { id: 'runes', label: `占星符石 ${db.runes.length}` },
  ];

  const repaint = () => {
    tabsBar.innerHTML = '';
    bodyWrap.innerHTML = '';

    const tabBtns = h('div', { class: 'codex-tabs' }, TABS.map((tb) =>
      h('button', {
        type: 'button',
        class: `btn sm${activeTab === tb.id ? ' primary' : ' ghost'}`,
        onclick: () => { activeTab = tb.id; repaint(); },
      }, tb.label)));
    tabsBar.appendChild(tabBtns);

    if (activeTab === 'ring' || activeTab === 'public' || activeTab === 'misc') {
      const upCheck = h('input', {
        type: 'checkbox',
        ...(showUpgraded ? { checked: 'checked' } : {}),
        onchange: (e: Event) => { showUpgraded = (e.target as HTMLInputElement).checked; repaint(); },
      });
      tabsBar.appendChild(h('label', { class: 'codex-up-toggle small' }, upCheck, ' 显示升级版（+）'));
    }

    if (activeTab === 'ring') {
      const grid = h('div', { class: 'arcana-ring-grid' }, ARCANA_RING.map((st, idx) => {
        const ch = st.charId ? db.charById.get(st.charId)! : null;
        return h('button', {
          type: 'button',
          class: `arcana-cell kind-${st.kind}${ch ? ` suit-${ch.suit}` : ''}${idx === selArcana ? ' active' : ''}`,
          onclick: () => { selArcana = idx; repaint(); },
        },
          h('span', { class: 'cell-roman' }, st.roman),
          h('span', { class: 'cell-name' }, st.name),
          h('span', { class: 'cell-short' }, st.short),
        );
      }));
      bodyWrap.appendChild(grid);

      const st = ARCANA_RING[selArcana];
      const detail = h('div', { class: 'arcana-detail' });
      detail.appendChild(h('div', { class: 'arcana-detail-head' },
        h('span', { class: 'detail-title' }, `${st.name}`),
        h('span', { class: 'detail-roman dim' }, `编号 ${st.roman}`),
      ));

      if (st.charId) {
        detail.appendChild(h('p', { class: 'small' }, st.role));
        const ch = db.charById.get(st.charId)!;
        detail.appendChild(h('div', { class: 'codex-char-showcase' },
          h('div', { class: `codex-portrait-frame suit-${ch.suit}` },
            charPortraitImg(st.charId, 'codex-portrait-img', { w: 180, h: 240, priority: 'low' })),
          h('div', { class: `char-codex-meta suit-${ch.suit}` },
            h('div', { class: 'small dim' }, `${ch.arcana} · ${SUIT_NAME[ch.suit]}（${SUIT_ELEMENT[ch.suit]}）`),
            h('div', { class: 'codex-passives' },
              h('div', { class: 'passive-box' }, h('b', {}, `主命 · ${ch.main_passive.name ?? ''}`), h('p', { class: 'small' }, ch.main_passive.text)),
              h('div', { class: 'passive-box' }, h('b', {}, `伴星 · ${ch.companion_passive.name ?? ''}`), h('p', { class: 'small' }, ch.companion_passive.text)),
              h('div', { class: 'passive-box' }, h('b', {}, '同花色共鸣升级'), h('p', { class: 'small' }, ch.resonance_upgrade.text)),
            ),
            h('div', { class: 'small' }, `${ch.archetypes['甲']} ｜ ${ch.archetypes['乙']}`),
          ),
        ));
        detail.appendChild(h('div', { class: 'rw-title' }, `${ch.name} 专属角色牌（共 ${ch.cards.length} 张：2 起始 + 两系构筑各 6）`));
        detail.appendChild(h('div', { class: 'pick-grid' }, ch.cards.map((c) =>
          cardView(c.id, { up: showUpgraded && !!c.upgrade, small: true }))));
      } else if (st.artSrc) {
        const meta = h('div', { class: 'codex-arcana-meta' },
          h('p', { class: 'small' }, st.role),
        );
        if (st.legendCardId && db.cards.has(st.legendCardId)) {
          const def = db.cards.get(st.legendCardId)!;
          meta.appendChild(h('div', { class: 'rw-title' }, `对应正位传说牌：${def.name}`));
          meta.appendChild(cardView(st.legendCardId, { up: showUpgraded && !!def.upgrade, small: true }));
        }
        detail.appendChild(h('div', { class: 'codex-arcana-showcase' },
          h('div', { class: 'codex-arcana-frame' },
            h('img', {
              class: 'codex-arcana-img',
              src: st.artSrc,
              alt: `${st.roman} · ${st.name} 大阿卡纳插画`,
              width: 280,
              height: 210,
              loading: 'lazy',
              decoding: 'async',
            }),
          ),
          meta,
        ));
      } else {
        detail.appendChild(h('p', { class: 'small' }, st.role));
      }
      bodyWrap.appendChild(detail);
    } else if (activeTab === 'public') {
      const filters = h('div', { class: 'row codex-filters' },
        (['all', ...SUITS] as const).map((su) => h('button', {
          type: 'button',
          class: `btn sm${publicSuitFilter === su ? ' primary' : ' ghost'}`,
          onclick: () => { publicSuitFilter = su; repaint(); },
        }, su === 'all' ? '全部 56 张' : `${SUIT_NAME[su]}（14）`)));
      bodyWrap.appendChild(filters);
      const list = db.publicCards().filter((c) => publicSuitFilter === 'all' || c.suit === publicSuitFilter);
      bodyWrap.appendChild(h('div', { class: 'pick-grid' }, list.map((c) =>
        cardView(c.id, { up: showUpgraded && !!c.upgrade, small: true }))));
    } else if (activeTab === 'misc') {
      const list = [...db.cards.values()].filter((c) => ['basic', 'legend', 'status', 'curse', 'token'].includes(c.pool));
      bodyWrap.appendChild(h('div', { class: 'pick-grid' }, list.map((c) =>
        cardView(c.id, { up: showUpgraded && !!c.upgrade, small: true }))));
    } else if (activeTab === 'relics') {
      bodyWrap.appendChild(h('div', { class: 'pick-grid' }, db.relics.map((r) => relicCard(r.id))));
    } else {
      bodyWrap.appendChild(h('div', { class: 'pick-grid' }, db.runes.map((r) => runeCard(r.id))));
    }
  };

  repaint();
  const close = modal('星环与全牌图鉴（0～XXI）', container, [{ label: '关闭', onClick: () => close(), primary: true }], true);
}

function deckPick(title: string, filter: (d: DeckCard) => boolean, n: number, cancelable = true, preview?: (d: DeckCard) => HTMLElement) {
  const m = S.m!;
  const cands = m.r.deck.filter(filter);
  const need = Math.min(n, cands.length);
  if (!need) {
    toast('没有可选的牌');
    return Promise.resolve([] as number[]);
  }
  return pickMany(title, cands.map((d) => ({ key: d.uid, el: preview ? preview(d) : cardView(d.id, { up: d.up, suitOverride: d.suit ?? null, small: true }) })), need, need, { cancelable }).then((x) => x ?? []);
}

function charPortraitImg(id: string, cls: string, opts: { w: number; h: number; priority?: 'high' | 'low' }): HTMLElement {
  const ch = db.charById.get(id)!;
  const props: Record<string, any> = {
    class: cls,
    src: resolveCharPortraitWebp(id),
    alt: `${ch.name} · ${ch.arcana} 星魂立绘`,
    width: opts.w,
    height: opts.h,
    decoding: 'async',
  };
  if (opts.priority) props.fetchpriority = opts.priority;
  return h('img', props);
}

function charAvatarImg(id: string, cls: string, opts: { w: number; h: number; priority?: 'high' | 'low' }): HTMLElement {
  const ch = db.charById.get(id)!;
  const props: Record<string, any> = {
    class: cls,
    src: resolveCharAvatarArt(id),
    alt: `${ch.name} · ${ch.arcana} 头像`,
    width: opts.w,
    height: opts.h,
    decoding: 'async',
    draggable: 'false',
  };
  if (opts.priority) props.fetchpriority = opts.priority;
  return h('img', props);
}

function charCard(id: string, mode: 'main' | 'companion'): HTMLElement {
  const ch = db.charById.get(id)!;
  const main = S.m ? db.charById.get(S.m.r.mainId) : null;
  const res = mode === 'companion' && main ? main.suit === ch.suit : false;
  return h('div', { class: `char-panel suit-${ch.suit}` },
    h('div', { class: 'char-art-wrap' }, charPortraitImg(id, 'char-art-img', { w: 120, h: 160 })),
    h('div', { class: 'char-head' }, suitBadge(ch.suit, 'lg'),
      h('div', {}, h('div', { class: 'char-name' }, ch.name), h('div', { class: 'char-arcana' }, `${ch.arcana} · ${SUIT_NAME[ch.suit]}（${SUIT_ELEMENT[ch.suit]}）`))),
    mode === 'main'
      ? [
        h('div', { class: 'char-sec' }, h('b', {}, `主命被动 · ${ch.main_passive.name ?? ''}`), h('p', {}, ch.main_passive.text)),
        h('div', { class: 'char-sec' }, h('b', {}, '流派'), h('p', {}, `甲：${ch.archetypes['甲']}`), h('p', {}, `乙：${ch.archetypes['乙']}`)),
        h('div', { class: 'char-sec' }, h('b', {}, '主命起始牌'), h('div', { class: 'mini-cards' }, ch.cards.filter((c) => c.rarity === 'basic').map((c) => cardView(c.id, { small: true })))),
      ]
      : [
        h('div', { class: 'char-sec' }, h('b', {}, `副命被动 · ${ch.companion_passive.name ?? ''}`), h('p', {}, res ? ch.resonance_upgrade.text : ch.companion_passive.text)),
        h('div', { class: `char-sec reso ${res ? 'same' : 'diff'}` }, h('b', {}, '共鸣'),
          h('p', {}, res ? `与主命同为${SUIT_NAME[ch.suit]}：副命被动已升级` : `与主命花色不同：${SUIT_NAME[ch.suit]}元素敌人的净化需求 -1`)),
      ],
  );
}

// ======================= 标题 / 选主命 =======================
function renderTitle(): Child {
  const unlocked = ascUnlocked();
  S.ascension = Math.min(S.ascension, unlocked);
  const save = localStorage.getItem(LS_SAVE);
  const ascText = S.ascension === 0
    ? h('div', {}, `阶位 0 · ${ASC_DESC[0]}：完整牌桌与三幕星径试炼。`)
    : ASC_DESC.slice(1, S.ascension + 1).map((d, i) => h('div', {}, `${i + 1}. ${d}`));

  const leftPage = octPanel('spread-page title-left-page', 'lg', '',
    h('div', { class: 'fool-illumination-frame is-stargazer-stage' },
      h('div', { class: 'fool-illumination-inner is-stargazer-inner' },
        h('div', { class: 'fool-stage-halo', 'aria-hidden': 'true' }),
        h('div', {
          class: 'fool-stage-sky-art',
          'aria-hidden': 'true',
          html: `<svg viewBox="0 0 480 360" preserveAspectRatio="xMidYMid slice">
            <ellipse cx="240" cy="166" rx="188" ry="126" fill="none" stroke="rgba(214,178,103,0.22)" stroke-width="1" stroke-dasharray="4 6" transform="rotate(-11 240 166)"/>
            <ellipse cx="240" cy="172" rx="142" ry="92" fill="none" stroke="rgba(99,216,203,0.20)" stroke-width="1" transform="rotate(8 240 172)"/>
            <circle cx="88" cy="64" r="1.8" fill="#f2d590" opacity="0.82"/>
            <circle cx="134" cy="42" r="1.2" fill="#9cf2e6" opacity="0.72"/>
            <circle cx="378" cy="58" r="1.9" fill="#f2d590" opacity="0.84"/>
            <circle cx="416" cy="108" r="1.3" fill="#9cf2e6" opacity="0.74"/>
            <circle cx="66" cy="138" r="1.2" fill="#f2d590" opacity="0.62"/>
            <circle cx="404" cy="204" r="1.5" fill="#f2d590" opacity="0.68"/>
            <path d="M0 360 L0 302 L68 278 L128 294 L182 268 L244 282 L308 264 L366 286 L432 272 L480 296 L480 360 Z" fill="rgba(7,12,12,0.88)"/>
            <path d="M0 360 L0 322 L84 304 L164 316 L240 298 L334 312 L418 296 L480 318 L480 360 Z" fill="rgba(4,7,8,0.96)"/>
          </svg>`,
        }),
        h('div', { class: 'fool-stage-ring', 'aria-hidden': 'true' }),
        h('span', { class: 'fool-stage-numeral', 'aria-hidden': 'true' }, '0'),
        h('img', {
          class: 'fool-title-hero',
          src: PLAYER_FOOL_ART,
          alt: '0 · 愚者 黑曜观星旅人',
          width: 480,
          height: 480,
          decoding: 'async',
          draggable: 'false',
        }),
        h('div', { class: 'fool-stage-floor-mist', 'aria-hidden': 'true' }),
      ),
    ),
    h('div', { class: 'epigraph-box' },
      h('div', { class: 'epigraph-kicker' }, '0 · 愚者 · 观星启程'),
      h('p', { class: 'epigraph-copy' }, '面对面的黑曜占卜牌桌。与一位主命、两位伴星同行，在天象法则与花色共鸣之间，把逆位的大阿卡纳翻回正位。'),
    ),
  );

  const spine = h('div', { class: 'spread-spine', 'aria-hidden': 'true' },
    h('span', { class: 'spine-rivet' }),
    h('span', { class: 'spine-rivet' }),
    h('span', { class: 'spine-rivet' }),
    h('span', { class: 'spine-rivet' }),
  );

  const devDrawer = isDevQuery()
    ? h('details', { class: 'title-dev-details' },
        h('summary', { class: 'title-dev-summary' }, '测试选项'),
        h('label', { class: 'toggle' },
          h('input', {
            type: 'checkbox',
            ...(localStorage.getItem(LS_ALL) === '1' ? { checked: 'checked' } : {}),
            onchange: (e: Event) => { sfx.playClick(); localStorage.setItem(LS_ALL, (e.target as HTMLInputElement).checked ? '1' : '0'); render(); },
          }),
          ' 原型测试：解锁全部等级（正常规则为通关当前等级解锁下一级）',
        ),
      )
    : null;

  const rightPage = octPanel('spread-page title-right-page', 'lg', '',
    h('div', { class: 'title-brand-block' },
      h('div', { class: 'title-kicker' }, '黑曜星仪 · 占卜牌桌'),
      h('h1', { class: 'title-heading' }, '塔罗尖塔 · 愚者之旅'),
      h('div', { class: 'title-brass-divider', 'aria-hidden': 'true' }),
      h('p', { class: 'title-sub' }, '三命同调 · 花色连打 · 正逆净化构筑卡牌'),
    ),
    h('div', { class: 'asc-ladder-panel' },
      h('div', { class: 'asc-ladder-head' },
        h('span', {}, '逆位等级试炼（0～10 阶）'),
        h('span', { class: 'num' }, `已选：逆位 ${S.ascension} 阶`),
      ),
      h('div', { class: 'asc-rune-row', role: 'group', 'aria-label': '逆位等级 0 到 10' },
        ASC_DESC.map((d, i) => h('button', {
          type: 'button',
          class: `asc-rune-btn${S.ascension === i ? ' sel' : ''}`,
          disabled: i > unlocked,
          'aria-pressed': S.ascension === i ? 'true' : 'false',
          title: d,
          onclick: () => { sfx.playClick(); S.ascension = i; render(); },
        }, h('span', { class: 'num' }, String(i))))),
      h('div', { class: `asc-rule-readout${S.ascension > 0 ? ' is-multi-grid' : ''}` }, ascText),
    ),
    h('div', { class: 'title-footer-bar' },
      h('div', { class: 'title-cta-row' },
        h('button', {
          type: 'button',
          class: 'end-turn-wrap title-primary-cta',
          onclick: () => {
            sfx.playClick();
            S.mainOffer = RunManager.offerMains(db, Date.now() >>> 0);
            S.selectMainFocus = S.mainOffer[0] ?? null;
            go('select_main');
          },
        },
          h('div', { class: 'end-turn-frame' },
            h('div', { class: 'end-turn-inner' }, '开始新的旅程'))),
        save ? h('button', { type: 'button', class: 'btn lg title-sec-btn', onclick: () => { sfx.playClick(); continueRun(save); } }, '继续上次的旅程') : null,
        h('button', {
          type: 'button',
          class: 'btn lg title-sec-btn',
          onclick: () => { sfx.playClick(); showCodexModal('ring', 0); },
        }, useIcon('icon-celestial', 'btn-ico', 15, 15), '星环图鉴（0～XXI）'),
        sfxToggleButton(false),
      ),
      devDrawer,
    ),
  );

  return h('div', { class: 'grimoire-spread' }, leftPage, spine, rightPage);
}

function continueRun(save: string) {
  try {
    const r = JSON.parse(save) as RunState;
    S.m = new RunManager(db, r);
    S.combat = null;
    go('map');
  } catch {
    localStorage.removeItem(LS_SAVE);
    toast('存档损坏，已清除');
    render();
  }
}

function buildSelectMainStage(id: string): HTMLElement {
  const ch = db.charById.get(id)!;
  const romanGlyph = ch.arcana.split(/\s+/)[0] || '0';
  let activeArch: '甲' | '乙' = '甲';
  const archDescEl = h('p', { class: 'select-arch-desc' }, ch.archetypes['甲']);
  const archTitle = (s: string, fallback: string) => s.split(/[：:]/)[0]?.trim() || fallback;
  const tabA = h('button', {
    type: 'button',
    class: 'select-arch-tab is-active',
    onclick: () => {
      sfx.playClick();
      activeArch = '甲';
      tabA.classList.add('is-active');
      tabB.classList.remove('is-active');
      archDescEl.textContent = ch.archetypes['甲'];
    },
  }, archTitle(ch.archetypes['甲'], '主修流派'));
  const tabB = h('button', {
    type: 'button',
    class: 'select-arch-tab',
    onclick: () => {
      sfx.playClick();
      activeArch = '乙';
      tabB.classList.add('is-active');
      tabA.classList.remove('is-active');
      archDescEl.textContent = ch.archetypes['乙'];
    },
  }, archTitle(ch.archetypes['乙'], '转修流派'));
  void activeArch;

  return h('div', { class: `select-stage suit-${ch.suit}` },
    h('div', { class: 'select-stage-aura', 'aria-hidden': 'true' }),
    h('div', { class: 'select-arcana-watermark', 'aria-hidden': 'true' }, romanGlyph),
    h('div', { class: 'select-stage-info' },
      h('div', { class: 'select-hero-badge' },
        suitBadge(ch.suit, 'sm'),
        h('span', {}, `${ch.arcana} · ${SUIT_NAME[ch.suit]}（${SUIT_ELEMENT[ch.suit]}）`),
      ),
      h('h3', { class: 'select-hero-name' }, ch.name),
      h('div', { class: 'select-passive-card' },
        h('div', { class: 'select-sec-kicker' }, `主命被动 · ${ch.main_passive.name ?? ''}`),
        h('p', { class: 'select-passive-copy' }, ch.main_passive.text),
      ),
      h('div', { class: 'select-arch-card' },
        h('div', { class: 'select-arch-head' },
          h('span', { class: 'select-sec-kicker' }, '构筑方向'),
          h('div', { class: 'select-arch-tabs' }, tabA, tabB),
        ),
        archDescEl,
      ),
      h('div', { class: 'select-starter-block' },
        h('div', { class: 'select-sec-kicker' }, '主命起始牌'),
        h('div', { class: 'mini-cards select-starter-cards' },
          ch.cards.filter((c) => c.rarity === 'basic').map((c) => cardView(c.id, { small: true }))),
      ),
      h('div', { class: 'char-col select-confirm-col select-stage-cta' },
        h('button', {
          type: 'button',
          class: 'btn primary lg select-main-confirm',
          onclick: () => { sfx.playClick(); startRun(ch.id); },
        }, `与 ${ch.name} 缔结主命`),
      ),
    ),
    h('div', { class: 'select-stage-hero' },
      h('div', { class: 'select-hero-glow', 'aria-hidden': 'true' }),
      h('div', { class: 'select-hero-pedestal', 'aria-hidden': 'true' }),
      h('img', {
        class: 'select-breakout-art',
        src: resolveCharCutoutArt(ch.id),
        alt: `${ch.name} · ${ch.arcana} 破框星魂立绘`,
        decoding: 'sync',
        fetchpriority: 'high',
        draggable: 'false',
      }),
    ),
  );
}

function renderSelectMain(): Child {
  const offers = S.mainOffer;
  const focusedId = S.selectMainFocus && offers.includes(S.selectMainFocus) ? S.selectMainFocus : offers[0];
  S.selectMainFocus = focusedId ?? null;
  const focusedCh = focusedId ? db.charById.get(focusedId) : null;

  const stageMist = h('div', { class: `select-screen-mist${focusedCh ? ` suit-${focusedCh.suit}` : ''}`, 'aria-hidden': 'true' });
  const stageHost = h('div', { class: `select-stage-host${focusedCh ? ` suit-${focusedCh.suit}` : ''}` },
    focusedId ? buildSelectMainStage(focusedId) : null,
  );
  const rowHost = h('div', { class: 'select-portrait-strip', role: 'tablist', 'aria-label': '切换预览三位主命星魂' });

  const setFocus = (id: string) => {
    if (S.selectMainFocus === id) return;
    S.selectMainFocus = id;
    const ch = db.charById.get(id)!;
    stageMist.className = `select-screen-mist suit-${ch.suit}`;
    stageHost.className = `select-stage-host suit-${ch.suit}`;
    stageHost.textContent = '';
    stageHost.appendChild(buildSelectMainStage(id));
    rowHost.querySelectorAll<HTMLElement>('.select-roster-card').forEach((card) => {
      const active = card.dataset.charId === id;
      card.classList.toggle('is-focused', active);
      card.setAttribute('aria-selected', active ? 'true' : 'false');
    });
  };

  for (const id of offers) {
    const ch = db.charById.get(id)!;
    const active = id === focusedId;
    const rosterCard = h('button', {
      type: 'button',
      class: `select-roster-card suit-${ch.suit}${active ? ' is-focused' : ''}`,
      'data-char-id': id,
      role: 'tab',
      'aria-selected': active ? 'true' : 'false',
      'aria-label': `预览主命 ${ch.name}（${ch.arcana}）`,
      onpointerenter: () => setFocus(id),
      onclick: () => { sfx.playClick(); setFocus(id); },
    },
      h('div', { class: 'char-tile-thumb' }, charAvatarImg(id, 'char-tile-img', { w: 66, h: 66 })),
      h('div', { class: 'char-tile-meta' },
        h('div', { class: 'char-tile-name' }, suitBadge(ch.suit, 'sm'), h('span', {}, ch.name)),
        h('div', { class: 'char-tile-arcana' }, `${ch.arcana} · ${SUIT_NAME[ch.suit]}`),
      ),
    );
    rowHost.appendChild(rosterCard);
  }

  return [stageMist, h('div', { class: 'select-wrap is-stage-layout' },
    h('div', { class: 'select-header' },
      h('div', { class: 'select-head-copy' },
        h('h2', {}, '缔结主命'),
        h('p', { class: 'dim' }, '从本局抽出的 3 位答案之灵中缔结 1 位主命，悬停或点选下方星象肖像预览破框立绘与起始构筑。'),
      ),
      h('div', { class: 'select-head-actions' },
        h('button', { type: 'button', class: 'btn ghost sm', onclick: () => { sfx.playClick(); showCodexModal('ring', 0); } }, useIcon('icon-celestial', '', 14, 14), '查看 0～XXI 星环图鉴'),
        h('button', { type: 'button', class: 'btn ghost sm', onclick: () => { sfx.playClick(); go('title'); } }, '返回'),
      ),
    ),
    stageHost,
    rowHost,
  )];
}

function startRun(mainId: string) {
  S.m = RunManager.newRun(db, Date.now() >>> 0, S.ascension, mainId);
  S.combat = null;
  go('map');
}

// ======================= 地图 =======================
const BOSS_GLYPH = ['XIII', 'XVI', 'XXI'];

function renderMap(): Child {
  const m = S.m!;
  const nodes = m.r.nodes;
  const avail = new Set(m.availableNodes().map((n) => n.id));
  const regularNodes = nodes.filter((n) => n.type !== 'boss');
  const maxCol = Math.max(6, ...regularNodes.map((n) => n.col));
  const maxFloor = Math.max(13, ...regularNodes.map((n) => n.floor));
  const vw = typeof window !== 'undefined' ? window.innerWidth : 1920;
  const COLW = vw >= 1700 ? 184 : vw >= 1480 ? 162 : 136;
  const PADX = vw >= 1700 ? 104 : vw >= 1480 ? 92 : 76;
  const ROWH = 148, PADY = 168;
  const BOSS_Y = 114;
  const TOP_FLOOR_Y = 282;
  const W = PADX * 2 + COLW * maxCol;
  const H = TOP_FLOOR_Y + ROWH * (maxFloor - 1) + PADY;
  const pos = (n: MapNode) => {
    const jx = (((n.col * 7 + n.floor * 13) % 5) - 2) * 3;
    const jy = (((n.col * 5 + n.floor * 11) % 3) - 1) * 2;
    return {
      x: PADX + n.col * COLW + jx,
      y: TOP_FLOOR_Y + (maxFloor - n.floor) * ROWH + jy,
    };
  };
  const bossPos = () => ({ x: W / 2, y: BOSS_Y });
  const startPlinthPos = () => ({ x: W / 2, y: H - 72 });
  const compass = m.hasRelicSpecial('reveal_mystery_node_orientation');

  // 预计算当前可前往节点之后的所有可达路径 DAG，悬停任一未访问节点时高亮可达路线
  const reachableFromAvail = new Set<string>();
  const parentsInReachable = new Map<string, string[]>();
  const bfsQueue: string[] = [];
  for (const id of avail) {
    reachableFromAvail.add(id);
    bfsQueue.push(id);
  }
  while (bfsQueue.length > 0) {
    const curId = bfsQueue.shift()!;
    const curNode = m.node(curId);
    if (!curNode) continue;
    for (const nextId of curNode.next) {
      const pList = parentsInReachable.get(nextId) ?? [];
      if (!pList.includes(curId)) pList.push(curId);
      parentsInReachable.set(nextId, pList);
      if (!reachableFromAvail.has(nextId)) {
        reachableFromAvail.add(nextId);
        bfsQueue.push(nextId);
      }
    }
  }

  const nodeDisplayInfo = (n: MapNode) => {
    const iconKey = n.type === 'boss' ? `boss_${m.r.act}` : n.type;
    const iconSrc = MAP_NODE_ICON_PATHS[iconKey] ?? MAP_NODE_ICON_PATHS.fight;
    let label = n.type === 'boss' ? ['逆位死神', '逆位高塔', '逆位世界'][m.r.act - 1] : NODE_INFO[n.type].name;
    let extra = '';
    if (n.type === 'mystery') {
      if (n.revealed && n.mystery) label = MYSTERY_NAME[n.mystery].split(/\s*·\s*/)[1] ?? MYSTERY_NAME[n.mystery];
      else if (compass && n.mystery) extra = m.mysteryOrientation(n) === 'upright' ? '正' : '逆';
      if (n.visited && n.mystery) label = MYSTERY_NAME[n.mystery].split(/\s*·\s*/)[1] ?? MYSTERY_NAME[n.mystery];
    }
    const arcana = n.type === 'boss'
      ? `${BOSS_GLYPH[m.r.act - 1]} ${['死神', '高塔', '世界'][m.r.act - 1]}`
      : NODE_INFO[n.type].arcana;
    return { iconKey, iconSrc, label, extra, arcana };
  };

  let guides = '';
  for (let fl = 1; fl <= maxFloor; fl++) {
    const fy = TOP_FLOOR_Y + (maxFloor - fl) * ROWH;
    guides += `<line x1="34" y1="${fy}" x2="${W - 34}" y2="${fy}" class="map-floor-guide"/>`;
    guides += `<text x="16" y="${fy + 4}" class="map-floor-num">${fl}</text>`;
  }

  let lines = '';
  if (!m.r.currentNodeId) {
    const sp = startPlinthPos();
    for (const n of nodes) {
      if (n.floor === 1 && avail.has(n.id)) {
        const bp = pos(n);
        const cx = (sp.x + bp.x) / 2;
        const cy = (sp.y + bp.y) / 2 + 12;
        lines += `<path d="M ${sp.x.toFixed(1)} ${sp.y.toFixed(1)} Q ${cx.toFixed(1)} ${cy.toFixed(1)} ${bp.x.toFixed(1)} ${bp.y.toFixed(1)}" data-from="__start__" data-to="${n.id}" class="map-line avail-path" fill="none"/>`;
      }
    }
  }
  for (const n of nodes) {
    if (n.type === 'boss') continue;
    const a = pos(n);
    for (const nid of n.next) {
      const b = m.node(nid)!;
      const bp = b.type === 'boss' ? bossPos() : pos(b);
      const dx = bp.x - a.x;
      const dy = bp.y - a.y;
      const len = Math.hypot(dx, dy) || 1;
      const sign = (n.col + b.col + n.floor) % 2 === 0 ? 1 : -1;
      const bend = sign * Math.min(18, Math.max(8, len * 0.11));
      const cx = (a.x + bp.x) / 2 + (-dy / len) * bend;
      const cy = (a.y + bp.y) / 2 + (dx / len) * bend;
      const walked = n.visited && b.visited;
      const isAvailEdge = !walked && n.id === m.r.currentNodeId && avail.has(b.id);
      const cls = `map-line${walked ? ' walked' : ''}${isAvailEdge ? ' avail-path' : ''}`;
      lines += `<path d="M ${a.x.toFixed(1)} ${a.y.toFixed(1)} Q ${cx.toFixed(1)} ${cy.toFixed(1)} ${bp.x.toFixed(1)} ${bp.y.toFixed(1)}" data-from="${n.id}" data-to="${b.id}" class="${cls}" fill="none"/>`;
    }
  }

  const svgEl = h('div', {
    class: 'map-svg',
    html: `<svg viewBox="0 0 ${W} ${H}" width="${W}" height="${H}">${guides}${lines}</svg>`,
  });
  const layer = h('div', { class: 'map-nodes', style: { width: `${W}px`, height: `${H}px` } });

  const highlightReachablePath = (target: MapNode | null) => {
    svgEl.querySelectorAll('.map-line.preview-path').forEach((p) => p.classList.remove('preview-path'));
    layer.querySelectorAll('.map-node.preview-node').forEach((nd) => nd.classList.remove('preview-node'));
    if (!target || target.visited || !reachableFromAvail.has(target.id)) return;

    const previewNodeIds = new Set<string>([target.id]);
    const previewEdgeKeys = new Set<string>();
    const revQueue: string[] = [target.id];
    const startOrigin = m.r.currentNodeId ?? '__start__';

    while (revQueue.length > 0) {
      const curId = revQueue.shift()!;
      if (avail.has(curId)) {
        previewEdgeKeys.add(`${startOrigin}->${curId}`);
      }
      const pList = parentsInReachable.get(curId) ?? [];
      for (const pid of pList) {
        if (!reachableFromAvail.has(pid)) continue;
        previewEdgeKeys.add(`${pid}->${curId}`);
        if (!previewNodeIds.has(pid)) {
          previewNodeIds.add(pid);
          revQueue.push(pid);
        }
      }
    }

    layer.querySelectorAll<HTMLElement>('[data-node-id]').forEach((nd) => {
      const nid = nd.dataset.nodeId;
      if (nid && previewNodeIds.has(nid)) nd.classList.add('preview-node');
    });
    svgEl.querySelectorAll<SVGPathElement>('.map-line[data-from][data-to]').forEach((pathEl) => {
      const key = `${pathEl.dataset.from}->${pathEl.dataset.to}`;
      if (previewEdgeKeys.has(key)) pathEl.classList.add('preview-path');
    });
  };

  const inspectorBox = h('div', { class: 'node-inspector-card', 'aria-live': 'polite' });
  const renderInspector = (n: MapNode) => {
    const info = nodeDisplayInfo(n);
    const isCur = n.id === m.r.currentNodeId;
    const isAvail = avail.has(n.id);
    const isReachable = !n.visited && reachableFromAvail.has(n.id);
    const affix = getNodeAffix(n.affixId);
    const statusLabel = isCur ? '当前所在' : isAvail ? '可前往' : n.visited ? '已探索' : isReachable ? '前方星位' : '支线不可达';
    const statusCls = isCur ? 'is-cur' : isAvail ? 'is-avail' : n.visited ? 'is-vis' : !isReachable ? 'is-unreach' : '';
    let extraDesc = NODE_INFO[n.type].desc;
    if (n.type === 'mystery') {
      if ((n.revealed || n.visited) && n.mystery) extraDesc = `已揭开：${MYSTERY_NAME[n.mystery]}`;
      else if (info.extra) extraDesc = `罗盘感应此帷幕倾向「${info.extra === '正' ? '正位' : '逆位'}」命运。`;
    }
    inspectorBox.innerHTML = '';
    inspectorBox.appendChild(h('div', { class: 'inspector-kicker' },
      h('span', {}, '节点星鉴'),
      h('span', { class: `inspector-status ${statusCls}` }, statusLabel),
    ));
    inspectorBox.appendChild(h('div', { class: 'inspector-head' },
      h('div', { class: 'inspector-icon-wrap' },
        h('img', {
          class: 'inspector-icon-img',
          src: info.iconSrc,
          alt: info.label,
          width: 40,
          height: 40,
          decoding: 'async',
          draggable: 'false',
        })),
      h('div', { class: 'inspector-titles' },
        h('div', { class: 'inspector-title' }, info.label),
        h('div', { class: 'inspector-sub' }, `第 ${n.floor} 层${info.arcana ? ` · ${info.arcana}` : ''}`),
      ),
    ));
    inspectorBox.appendChild(h('div', { class: 'inspector-desc' }, extraDesc));
    if (affix) {
      inspectorBox.appendChild(h('div', { class: `inspector-affix-box suit-${affix.suitBias}` },
        h('div', { class: 'inspector-affix-title' }, `天象词缀 · ${affix.name}`),
        h('div', { class: 'inspector-affix-line' }, h('b', {}, '益处：'), affix.benefit),
        h('div', { class: 'inspector-affix-line' }, h('b', {}, '危机：'), affix.hazard),
        h('div', { class: 'inspector-affix-line' }, h('b', {}, '报酬：'), affix.rewardNote),
      ));
    }
  };

  for (const n of nodes) {
    const p = n.type === 'boss' ? bossPos() : pos(n);
    const info = nodeDisplayInfo(n);
    const isBoss = n.type === 'boss';
    const iconPx = isBoss ? 88 : 64;
    const isCur = n.id === m.r.currentNodeId;
    const isAvail = avail.has(n.id);
    const affix = getNodeAffix(n.affixId);
    const baseTitle = `${NODE_INFO[n.type].name}${info.arcana ? `（${info.arcana}）` : ''}\n${NODE_INFO[n.type].desc}`;
    const fullTitle = affix
      ? `${baseTitle}\n\n天象词缀「${affix.name}」\n益处：${affix.benefit}\n危机：${affix.hazard}\n报酬：${affix.rewardNote}`
      : baseTitle;

    const el = h('div', {
      class: `map-node t-${n.type}${isAvail ? ' avail' : ''}${n.visited ? ' visited' : ''}${isCur ? ' current' : ''}`,
      'data-node-id': n.id,
      style: { left: `${p.x}px`, top: `${p.y}px` },
      title: fullTitle,
      tabindex: '0',
      role: isAvail ? 'button' : undefined,
      'aria-label': isAvail
        ? `前往第 ${n.floor} 层 ${info.label}${affix ? `（天象：${affix.name}）` : ''}`
        : `第 ${n.floor} 层 ${info.label}${affix ? `（天象：${affix.name}）` : ''}`,
      onpointerenter: () => { renderInspector(n); highlightReachablePath(n); },
      onpointerleave: () => highlightReachablePath(null),
      onfocusin: () => { renderInspector(n); highlightReachablePath(n); },
      onfocusout: () => highlightReachablePath(null),
      onclick: () => { if (isAvail) { sfx.playClick(); enterNode(n); } },
      onkeydown: (e: KeyboardEvent) => {
        if (isAvail && (e.key === 'Enter' || e.key === ' ')) {
          e.preventDefault();
          sfx.playClick();
          enterNode(n);
        }
      },
    },
      isBoss ? h('span', { class: 'boss-crest-badge' }, `首领 · 第 ${m.r.act} 幕 · ${BOSS_GLYPH[m.r.act - 1]}`) : null,
      affix ? h('span', { class: `node-affix-chip suit-${affix.suitBias}` }, affix.shortTag) : null,
      h('div', { class: 'node-icon-shell' },
        h('img', {
          class: 'node-icon-img',
          src: info.iconSrc,
          alt: info.label,
          width: iconPx,
          height: iconPx,
          decoding: 'async',
          draggable: 'false',
        }),
        info.extra ? h('span', { class: `node-ori ${info.extra === '正' ? 'up' : 'down'}` }, info.extra) : null,
        isCur ? h('span', { class: 'map-fool-badge', title: '当前所在位置' },
          hudIconImg(HUD_ICON_PATHS.fool_token, 'fool-token-img', 26, '当前所在')) : null,
      ),
      h('div', { class: 'node-label' }, info.label),
    );
    layer.appendChild(el);
  }

  if (!m.r.currentNodeId) {
    const sp = startPlinthPos();
    layer.appendChild(h('div', {
      class: 'map-start-plinth',
      style: { left: `${sp.x}px`, top: `${sp.y}px` },
      title: '旅程起点 · 0 愚者（选择第 1 层节点启程）',
    },
      h('span', { class: 'map-fool-badge is-start' },
        hudIconImg(HUD_ICON_PATHS.fool_token, 'fool-token-img', 28, '起点 · 0 愚者')),
      h('span', { class: 'start-plinth-label' }, '起点 · 0 愚者'),
    ));
  }

  const initialPreview = nodes.find((n) => avail.has(n.id)) ?? nodes.find((n) => n.id === m.r.currentNodeId) ?? nodes[0];
  if (initialPreview) renderInspector(initialPreview);

  const law = getActLaw(m.r.act);
  const mapBg = h('div', { class: 'map-bg-layer', 'aria-hidden': 'true' },
    h('img', {
      class: 'map-bg-img',
      src: MAP_BG_PATH,
      alt: '',
      decoding: 'async',
      draggable: 'false',
    }),
    h('div', { class: 'map-bg-vignette' }),
  );
  const scroller = h('div', { class: 'map-scroll' },
    h('div', { class: 'map-canvas', style: { width: `${W}px`, height: `${H}px` } }, svgEl, layer));

  const scrollToCurrentPos = (smooth = true) => {
    const cur = m.node(m.r.currentNodeId);
    const maxScroll = Math.max(0, scroller.scrollHeight - scroller.clientHeight);
    const top = cur
      ? Math.max(0, Math.min(maxScroll, pos(cur).y - scroller.clientHeight * 0.56))
      : maxScroll;
    const maxScrollX = Math.max(0, scroller.scrollWidth - scroller.clientWidth);
    const left = cur
      ? Math.max(0, Math.min(maxScrollX, pos(cur).x - scroller.clientWidth * 0.5))
      : maxScrollX * 0.5;
    if (smooth && typeof scroller.scrollTo === 'function') {
      scroller.scrollTo({ top, left, behavior: 'smooth' });
    } else {
      scroller.scrollTop = top;
      scroller.scrollLeft = left;
    }
  };

  const legend = h('div', { class: 'map-legend' },
    h('div', { class: 'legend-head-row' },
      h('div', { class: 'legend-title' }, `第 ${m.r.act} 幕牌阵`),
      h('button', {
        type: 'button',
        class: 'btn ghost sm map-center-btn',
        title: '定位到当前节点位置',
        onclick: () => { sfx.playClick(); scrollToCurrentPos(true); },
      }, hudIconImg(HUD_ICON_PATHS.fool_token, 'hud-ico-img', 14), '回到当前位置'),
    ),
    h('div', { class: 'act-law-card' },
      h('div', { class: 'act-law-head' }, useIcon('icon-celestial', '', 14, 14), `第 ${m.r.act} 幕天象 · ${law.name}`),
      h('div', { class: 'act-law-detail' }, law.detail),
    ),
    inspectorBox,
    h('div', { class: 'legend-grid' },
      (['fight', 'elite', 'mystery', 'campfire', 'shop', 'sun', 'temperance', 'judgment', 'hanged', 'altar'] as const).map((t) =>
        h('div', { class: `legend-item t-${t}` },
          h('img', {
            class: 'legend-icon-img',
            src: MAP_NODE_ICON_PATHS[t],
            alt: '',
            width: 20,
            height: 20,
            decoding: 'async',
            draggable: 'false',
          }),
          NODE_INFO[t].name))),
    h('div', { class: 'char-mini' }, companionsMini()),
    h('button', { type: 'button', class: 'btn ghost sm', onclick: () => { sfx.playClick(); if (confirm('放弃本局并返回标题？')) { localStorage.removeItem(LS_SAVE); S.m = null; go('title'); } } }, '放弃本局'),
  );
  const mapViewport = h('div', { class: 'map-viewport-pane' },
    mapBg,
    h('div', { class: 'map-top-fade', 'aria-hidden': 'true' }),
    scroller,
  );
  setTimeout(() => scrollToCurrentPos(false), 0);
  return [topbar(), h('div', { class: `map-wrap act-theme-${m.r.act}` }, legend, mapViewport)];
}

function companionsMini(): Child {
  const m = S.m!;
  const main = db.charById.get(m.r.mainId)!;
  return [
    h('div', { class: `mini-star main suit-${main.suit}` },
      h('div', { class: 'mini-star-head' },
        h('span', { class: 'mini-star-avatar' },
          h('img', { src: resolveCharAvatarArt(main.id), alt: main.name, width: 36, height: 36, decoding: 'async', draggable: 'false' })),
        h('div', { class: 'mini-star-titles' },
          h('div', { class: 'mini-star-name' }, suitBadge(main.suit, 'sm'), h('b', {}, `主命 ${main.name}`)),
          h('div', { class: 'small' }, main.main_passive.text),
        ),
      )),
    ...[0, 1].map((idx) => {
      const c = m.r.companions[idx];
      if (!c) {
        return h('div', { class: 'mini-star is-empty' },
          h('div', { class: 'mini-star-head' },
            h('span', { class: 'mini-star-avatar is-empty' },
              hudIconImg(HUD_ICON_PATHS.empty_companion_seal, 'mini-empty-seal', 24)),
            h('div', { class: 'mini-star-titles' },
              h('div', { class: 'mini-star-name dim' }, `伴星位 ${idx + 1} · 虚位以待`),
              h('div', { class: 'small dim' }, idx === 0 ? '第 2 幕开场结缘' : '第 3 幕开场结缘'),
            ),
          ));
      }
      const ch = db.charById.get(c.id)!;
      return h('div', { class: `mini-star suit-${ch.suit}` },
        h('div', { class: 'mini-star-head' },
          h('span', { class: 'mini-star-avatar' },
            h('img', { src: resolveCharAvatarArt(ch.id), alt: ch.name, width: 36, height: 36, decoding: 'async', draggable: 'false' })),
          h('div', { class: 'mini-star-titles' },
            h('div', { class: 'mini-star-name' }, suitBadge(ch.suit, 'sm'), h('b', {}, `伴星 ${ch.name}${c.resonance ? '（共鸣）' : ''}`)),
            h('div', { class: 'small' }, c.resonance ? ch.resonance_upgrade.text : `${ch.companion_passive.text}（${SUIT_NAME[ch.suit]}敌人净化需求 -1）`),
          ),
        ));
    }),
  ];
}

function enterNode(n: MapNode) {
  const m = S.m!;
  m.r.currentNodeId = n.id;
  n.visited = true;
  S.nodeDone = false;
  S.forgedCards = [];
  S.forgedAnimatePending = false;
  dispatchNode(n.type === 'mystery' ? 'mystery' : n.type, n);
}

function dispatchNode(type: string, n: MapNode, ambush = false) {
  const m = S.m!;
  switch (type) {
    case 'fight': return startCombat(m.pickEncounter('normal', n.floor), 'normal', ambush);
    case 'elite': return startCombat(m.pickEncounter('elite', n.floor), 'elite', false);
    case 'boss': return startCombat(m.pickEncounter('boss', n.floor), 'boss', false);
    case 'mystery':
      S.mystery = m.resolveMystery(n);
      m.sync();
      return go('mystery');
    case 'campfire': return go('campfire');
    case 'shop':
      S.shop = m.makeShop();
      return go('shop');
    case 'sun': {
      S.sun = m.sunReward();
      if (S.sun.relic) m.addRelic(S.sun.relic);
      m.r.gold += S.sun.gold;
      if (S.sun.gold > 0) toast(`太阳铜匣：+${S.sun.gold} 星尘已自动入账`);
      return go('sun');
    }
    case 'temperance': return go('temperance');
    case 'judgment': return go('judgment');
    case 'hanged': return go('hanged');
    case 'altar': {
      const altarState = m.makeAltar();
      S.altar = altarState;
      return go('altar');
    }
  }
}

function renderMystery(): Child {
  const res = S.mystery!;
  const m = S.m!;
  const node = m.node(m.r.currentNodeId)!;
  const reversed = res === 'reversed' || res === 'ambush';
  const parts = MYSTERY_NAME[res].split(/\s*·\s*/);
  const cardOutcome = parts[1] ?? MYSTERY_NAME[res];
  const flavor = MYSTERY_FLAVOR[res];
  return [topbar(), h('div', { class: 'center-panel mystery-panel' },
    h('h2', {}, 'II 女祭司的帷幕'),
    h('p', { class: 'dim' }, '石榴纹帷幕揭开，你从一叠命运牌里抽出一张。'),
    h('div', { class: `fate-card${reversed ? ' reversed' : ''}` },
      h('div', { class: 'fate-card-3d' },
        h('div', { class: 'fate-face fate-back' },
          h('img', {
            class: 'fate-art-img',
            src: FATE_CARD_PATHS.back,
            alt: '女祭司命运牌背',
            width: 192,
            height: 276,
            decoding: 'async',
            draggable: 'false',
          }),
        ),
        h('div', { class: 'fate-face fate-front' },
          h('img', {
            class: `fate-art-img${reversed ? ' is-reversed-art' : ''}`,
            src: FATE_CARD_PATHS.front,
            alt: `${MYSTERY_NAME[res]} 命运卡面`,
            width: 192,
            height: 276,
            decoding: 'async',
            draggable: 'false',
          }),
          h('div', { class: 'fate-front-seal' },
            h('span', { class: 'fate-tag' }, reversed ? '逆位' : '正位'),
            h('div', { class: 'fate-name' }, cardOutcome),
          ),
        ),
      ),
    ),
    h('p', { class: 'fate-result' }, flavor?.title ?? MYSTERY_NAME[res]),
    h('p', { class: 'fate-flavor dim' }, flavor?.subtitle ?? ''),
    h('button', {
      type: 'button',
      class: 'btn primary lg',
      onclick: () => {
        if (res === 'upright' || res === 'reversed') {
          S.eventId = m.pickEvent(res);
          S.eventDone = null;
          go('event');
        } else if (res === 'ambush') dispatchNode('fight', node, true);
        else dispatchNode(res, node);
      },
    }, '揭幕前行'),
  )];
}

// ======================= 战斗与演出驱动 =======================
function startCombat(encId: string, tier: 'normal' | 'elite' | 'boss', ambush: boolean) {
  isPreviewMode = false;
  setPreviewModeInspect(false);
  hoveredAimEnemyUid = null;
  cleanupVfx();
  setCardInspectSuppressed(false);
  const m = S.m!;
  const enc = db.encounterById.get(encId)!;
  m.ensureRuneSlots();
  const c = Combat.create(db, m.combatContext(), {
    deck: m.r.deck.map((d) => ({ id: d.id, up: d.up, suit: d.suit ?? null })), hp: m.r.hp, maxHp: m.r.maxHp,
    enemyIds: enc.enemies, seed: m.rng().int(1, 2 ** 31 - 1), runes: m.r.runes,
  });
  c.recordEvents = true;
  m.sync();
  S.combat = c;
  S.meta = { tier, ambush, encId };
  S.targeting = null;
  S.chatgptSuitPick = 'auto';
  c.log(`遭遇：${enc.name}${ambush ? '（伏击战，星尘 +50%）' : ''}`);
  go('combat');
  void runCombatAction(c, () => c.start());
}

async function askChoice(ch: Choice): Promise<Answer> {
  if (ch.kind === 'suit') {
    return new Promise((resolve) => {
      const unpurifiedSuits = new Set(
        S.combat ? S.combat.aliveEnemies().filter((en) => !en.purifiedPhase).map((en) => en.suit) : [],
      );
      let done = false;
      let closeFn: () => void = () => {};
      const pick = (su: RealSuit) => {
        if (done) return;
        done = true;
        window.removeEventListener('keydown', onKey, true);
        sfx.playClick();
        closeFn();
        resolve(su);
      };
      const onKey = (e: KeyboardEvent) => {
        if (e.ctrlKey || e.metaKey || e.altKey) return;
        const n = Number(e.key);
        if (Number.isInteger(n) && n >= 1 && n <= ch.options.length) {
          e.preventDefault();
          e.stopPropagation();
          pick(ch.options[n - 1]);
        }
      };
      window.addEventListener('keydown', onKey, true);
      closeFn = modal(
        ch.title,
        h('div', { class: 'suit-choice-wrap' },
          h('div', { class: 'suit-choice' }, ch.options.map((su, idx) => {
            const hasMatch = unpurifiedSuits.has(su);
            return h('button', {
              type: 'button',
              class: `btn suit-btn suit-${su}${hasMatch ? ' has-match' : ''}`,
              onclick: () => pick(su),
            },
              h('kbd', { class: 'hotkey-cap', 'aria-hidden': 'true' }, String(idx + 1)),
              suitBadge(su),
              `${SUIT_ELEMENT[su]}·${SUIT_NAME[su]}`,
              hasMatch ? h('span', { class: 'chatgpt-match-dot', title: '场上有未净化匹配敌人' }) : null,
            );
          })),
          h('p', { class: 'dim small suit-choice-hint' }, '按键 1–4 快速定色 · 可提前点击手牌上方药丸或按 Q 预设花色免弹窗'),
        ),
        [],
        false,
        { dismissable: false },
      );
    });
  }
  const items = ch.cards.map((card) => ({ key: card.uid, el: cardView(card.id, { up: card.up, suitOverride: card.suit ?? null, small: true }) }));
  const res = await pickMany(ch.title, items, ch.min, ch.max, { confirmLabel: ch.purpose === 'scry' ? '确定（未选的放回牌顶）' : '确定' });
  return res ?? [];
}

async function runCombatAction(c: Combat, action: () => Gen, nonBlockingBg = true) {
  if (S.busy || S.combat !== c) return;
  const snap = captureCombatSnapshot(root);
  const prevTurn = c.s.turn;
  S.busy = true;
  let aborted = false;
  try {
    const g = action();
    let r = g.next();
    while (!r.done) {
      if (S.combat !== c || S.screen !== 'combat') {
        aborted = true;
        return;
      }
      render();
      const ans = await askChoice(r.value);
      r = g.next(ans);
    }
    if (S.combat !== c || S.screen !== 'combat') {
      aborted = true;
      return;
    }
    if (c.s.firstCardPlayed || c.s.turn !== prevTurn || (c.s.forbid && S.chatgptSuitPick === c.s.forbid)) {
      S.chatgptSuitPick = 'auto';
    }
    const evs = c.recordEvents ? c.drainEvents() : [];
    if (!c.recordEvents) c.drainEvents();
    deferOverModal = c.recordEvents && !isPreviewMode && evs.length > 0 && c.s.over != null;
    render();
    deferOverModal = false;
    if (evs.length > 0 && c.recordEvents) {
      await playCombatEvents(evs, snap, { root, quick: isPreviewMode, nonBlockingBg });
    }
    if (!aborted && S.screen === 'combat' && S.combat === c && c.s.over === 'win') {
      if (!isPreviewMode) {
        await new Promise<void>((resolve) => window.setTimeout(resolve, 260));
      }
      if (S.screen === 'combat' && S.combat === c && c.s.over === 'win') {
        finishCombat();
        return;
      }
    }
  } finally {
    deferOverModal = false;
    S.busy = false;
    setCardInspectSuppressed(false);
    if (!aborted && S.screen === 'combat' && S.combat === c) {
      syncCombatAfterVfx(c);
    }
  }
}

function renderCombat(): Child {
  const c = S.combat!;
  const s = c.s;
  const m = S.m!;
  const flashes = new Set(s.flash);
  const main = db.charById.get(m.r.mainId)!;
  const p = s.player;
  const floor = m.node(m.r.currentNodeId)?.floor ?? '-';
  const law = getActLaw(m.r.act);
  const affix = getNodeAffix(c.affix());

  // 1. 顶部居中浮空星历带 + 右上角符石与战局抽屉（<=42px 高）
  const ephemerisBar = h('header', { class: 'ephemeris-bar' },
    h('div', { class: 'ephemeris-spacer', 'aria-hidden': 'true' }),
    h('div', { class: 'ephemeris-center-ribbon' },
      octPanel('ribbon-shell', 'sm', '',
        h('div', { class: 'ephem-meta' },
          h('span', { class: 'num' }, `第 ${m.r.act} 幕`),
          h('span', { class: 'ephem-dot', 'aria-hidden': 'true' }, '·'),
          h('span', { class: 'num' }, `第 ${floor} 层`),
          h('span', { class: 'ephem-dot', 'aria-hidden': 'true' }, '·'),
          h('span', { class: 'num' }, `回合 ${s.turn}`),
          h('span', { class: 'ephem-dot', 'aria-hidden': 'true' }, '·'),
          h('span', { class: 'ephem-stardust num' },
            hudIconImg(HUD_ICON_PATHS.stardust, 'hud-ico-img', 15),
            `星尘 ${m.r.gold}${s.goldGained ? ` (+${s.goldGained})` : ''}`),
          h('span', { class: 'ephem-dot', 'aria-hidden': 'true' }, '·'),
          h('span', { class: 'num' }, `逆位 ${m.r.ascension}`),
        ),
        h('div', { class: `ephem-relics${m.r.relics.length >= 3 ? ' is-compact' : ''}`, 'aria-label': '已持有星盘铭章' },
          m.r.relics.length ? m.r.relics.map((id) => interactiveRelicChip(id, flashes.has(`relic:${id}`))) : h('span', { class: 'dim small' }, '暂无铭章'),
        ),
        h('div', { class: 'ephem-actions' },
          h('button', { type: 'button', class: 'top-btn', onclick: () => { sfx.playClick(); showDeck(); } }, hudIconImg(HUD_ICON_PATHS.deck_back, 'hud-ico-img', 14), `牌组 ${m.r.deck.length}`),
          h('button', { type: 'button', class: 'top-btn', onclick: () => { sfx.playClick(); showCodexModal('ring', Math.max(0, ARCANA_RING.findIndex((x) => x.charId === m.r.mainId))); } }, useIcon('icon-celestial', '', 13, 13), '星环图鉴（0～XXI）'),
        ),
      ),
    ),
    h('div', { class: 'ephemeris-right' },
      octPanel('rune-strip-wrap', 'sm', 'rune-strip-inner',
        h('span', { class: 'rune-strip-label' }, '占星符石'),
        s.runes.map((rid, i) => {
          if (!rid) {
            return h('button', { type: 'button', class: 'rune-chip-btn', disabled: true, title: '空符石槽' },
              h('span', { class: 'rune-chip empty' }, '空槽'));
          }
          const def = db.runeById.get(rid)!;
          const mapOnly = def.special === 'reveal_next_layer_veil';
          return h('button', {
            type: 'button',
            class: 'rune-chip-btn',
            disabled: mapOnly,
            title: `${def.name}\n${def.text}${mapOnly ? '\n（只能在地图界面使用）' : ''}`,
            onclick: () => void onRuneClick(i),
          }, h('span', { class: `rune-chip${mapOnly ? ' is-disabled' : ''}` },
            h('img', {
              class: 'rune-chip-img',
              src: resolveRuneArt(rid),
              alt: '',
              width: 22,
              height: 22,
              decoding: 'async',
              draggable: 'false',
            }),
            h('span', { class: 'rune-chip-name' }, def.name)));
        }),
      ),
      sfxToggleButton(true),
      h('button', {
        type: 'button',
        class: 'top-btn',
        popovertarget: 'combat-log-drawer',
        onclick: () => sfx.playClick(),
      }, useIcon('icon-scroll', '', 13, 13), '战局记录'),
    ),
  );

  const logDrawer = h('aside', { id: 'combat-log-drawer', popover: 'auto', class: 'discrete-drawer', 'aria-label': '战局记录' },
    h('div', { class: 'drawer-head' },
      h('span', { class: 'drawer-title' }, '战局记录'),
      h('button', { type: 'button', class: 'btn ghost sm', popovertarget: 'combat-log-drawer', popovertargetaction: 'hide' }, '关闭'),
    ),
    h('div', { class: 'drawer-list' }, s.log.slice(-24).map((l) => h('div', { class: 'log-entry' }, l))),
  );

  // 2. 左上角紧凑星魂编队徽记（主命 54×72 + 双伴星） + 左侧「0 · 愚者」全身立绘与悬浮星魂
  const mainShrine = octPanel('shrine-main-wrap', '', `shrine-main-card suit-${main.suit}${flashes.has(`main:${main.id}`) ? ' flash' : ''}`,
    h('div', { class: 'shrine-portrait-frame' },
      charAvatarImg(main.id, 'shrine-portrait-img', { w: 64, h: 64, priority: 'high' })),
    h('div', { class: 'destiny-info' },
      h('div', { class: 'destiny-kicker' }, `主命 · ${main.arcana}`),
      h('div', { class: 'destiny-name-row' },
        h('span', { class: 'destiny-name' }, main.name),
        h('span', { class: 'destiny-suit-tag' }, suitBadge(main.suit, 'sm'), `${SUIT_NAME[main.suit]}·${SUIT_ELEMENT[main.suit]}`),
      ),
      h('div', { class: 'destiny-passive', title: `${main.main_passive.name ?? ''}：${main.main_passive.text}` },
        h('b', {}, main.main_passive.name ?? ''), '：', main.main_passive.text),
    ),
  );

  const compCells = h('div', { class: 'companions-grid' }, [0, 1].map((i) => {
    const comp = m.r.companions[i];
    if (!comp) {
      return h('div', { class: 'comp-cell is-empty', title: i === 0 ? '击败第 1 幕 Boss 后解锁伴星位' : '击败第 2 幕 Boss 后解锁伴星位' },
        hudIconImg(HUD_ICON_PATHS.empty_companion_seal, 'empty-comp-seal-img', 22),
        h('div', { class: 'comp-empty-copy' },
          h('span', {}, '伴星位'),
          h('span', {}, i === 0 ? '第 2 幕加入' : '第 3 幕加入'),
        ),
      );
    }
    const ch = db.charById.get(comp.id)!;
    const passiveText = comp.resonance ? ch.resonance_upgrade.text : ch.companion_passive.text;
    const tip = `${ch.name}（${ch.arcana} · ${SUIT_NAME[ch.suit]}）\n${comp.resonance ? '同花色共鸣升级：' : '伴星被动：'}${passiveText}${comp.resonance ? '' : `\n破印减需：${SUIT_NAME[ch.suit]}敌人净化需求 -1`}`;
    return h('div', {
      class: `comp-cell suit-${ch.suit}${flashes.has(`comp:${ch.id}`) ? ' flash' : ''}`,
      title: tip,
    },
      h('div', { class: 'comp-cell-top' },
        h('div', { class: 'comp-avatar' }, charAvatarImg(ch.id, '', { w: 34, h: 34 })),
        h('div', { class: 'comp-title-col' },
          h('div', { class: 'comp-name' }, suitBadge(ch.suit, 'sm'), ch.name),
          comp.resonance ? h('div', { class: 'comp-reso-tag' }, '同色共鸣') : null,
        ),
      ),
      h('div', { class: 'comp-summary' }, ch.companion_passive.name ? `${ch.companion_passive.name} · ${passiveText}` : passiveText),
    );
  }));

  const shrineCol = h('aside', { class: 'shrine-col party-crest', 'aria-label': '星魂编队与伴星' }, mainShrine, compCells);

  const spiritsStage = h('div', {
    class: 'arena-spirits-stage',
    'data-spirit-count': String(1 + m.r.companions.length),
  },
    m.r.companions.map((comp, idx) => {
      const ch = db.charById.get(comp.id)!;
      return h('div', {
        class: `spirit-actor spirit-comp suit-${ch.suit}${comp.resonance ? ' is-resonant' : ''}${flashes.has(`comp:${ch.id}`) ? ' flash' : ''}`,
        'data-player-actor': `comp-${idx}`,
        title: `伴星 · ${ch.name}（${ch.arcana}）\n${comp.resonance ? ch.resonance_upgrade.text : ch.companion_passive.text}`,
      },
        h('img', {
          class: 'spirit-actor-img',
          src: resolveCharCutoutArt(ch.id),
          alt: `${ch.name} 伴星透明立绘`,
          width: 448,
          height: 600,
          decoding: 'async',
          draggable: 'false',
        }),
      );
    }),
    h('div', {
      class: `spirit-actor spirit-main suit-${main.suit}${flashes.has(`main:${main.id}`) ? ' flash' : ''}`,
      'data-player-actor': 'main',
      title: `主命星魂 · ${main.name}（${main.arcana}）\n${main.main_passive.name ?? ''}：${main.main_passive.text}`,
    },
      h('img', {
        class: 'spirit-actor-img',
        src: resolveCharCutoutArt(main.id),
        alt: `${main.name} 主命星魂透明立绘`,
        width: 448,
        height: 600,
        decoding: 'async',
        draggable: 'false',
      }),
    ),
  );

  const foolActor = h('div', { class: 'player-actor-fool', 'data-player-actor': 'fool' },
    h('div', { class: 'fool-ground-shadow', 'aria-hidden': 'true' }),
    h('img', {
      class: 'fool-actor-img',
      src: PLAYER_FOOL_ART,
      alt: '0 · 愚者 战斗立绘',
      width: 416,
      height: 416,
      decoding: 'async',
      draggable: 'false',
    }),
    h('div', { class: 'fool-actor-fx', 'aria-hidden': 'true' }),
  );

  const foolHudCard = octPanel('', '', 'fool-hud',
    h('div', { class: 'shield-ripple', 'aria-hidden': 'true' }),
    h('div', { class: 'fool-hud-top' },
      h('span', { class: 'fool-title' }, hudIconImg(HUD_ICON_PATHS.fool_token, 'hud-ico-img', 15), '0 · 愚者'),
      h('span', { class: `shield-badge num${p.block <= 0 ? ' is-zero' : ''}` },
        hudIconImg(HUD_ICON_PATHS.shield, 'hud-ico-img', 14),
        `格挡 ${p.block}`,
      ),
    ),
    h('div', { class: 'fool-hp-row' },
      hudIconImg(HUD_ICON_PATHS.hp_heart, 'hud-ico-img is-heart', 16),
      hpBar(p.hp, p.maxHp),
    ),
    statusRow(p.st as unknown as Record<string, number>),
  );
  const hudInner = foolHudCard.querySelector('.fool-hud');
  if (hudInner instanceof HTMLElement) hudInner.setAttribute('data-player-hud', 'true');

  const foolHud = h('div', { class: 'fool-hud-wrap' },
    h('div', { class: 'arena-actors-stage' }, spiritsStage, foolActor),
    foolHudCard,
  );

  // 3. 顶部天象法则条 + 开放左右对阵战场（左侧愚者星魂 vs 右侧逆位怪阵）
  let lawLiveEl: Child = law.summary;
  if (m.r.act === 2 && s.celestialSuit) {
    lawLiveEl = ['当前星潮：', suitBadge(s.celestialSuit, 'sm'), ` ${SUIT_NAME[s.celestialSuit]}（+2伤/盾）`];
  } else if (m.r.act === 3) {
    const rem = s.turn % 3 === 0 ? 0 : 3 - (s.turn % 3);
    lawLiveEl = rem === 0 ? '回环回合已至（净化抽1回1能）' : `距下次高塔回环：${rem} 回合`;
  }

  const celestialBar = h('div', { class: 'celestial-bar', 'data-celestial-pill': 'true' },
    h('div', { class: 'celestial-pill', title: `第 ${m.r.act} 幕天象法则「${law.name}」\n${law.detail}` },
      useIcon('icon-celestial', '', 13, 13),
      h('b', {}, `第 ${m.r.act} 幕 · ${law.name}`),
      h('span', { class: 'num' }, lawLiveEl),
    ),
    affix ? h('div', {
      class: `affix-pill suit-${affix.suitBias}`,
      title: `节点天象「${affix.name}」\n益处：${affix.benefit}\n危机：${affix.hazard}\n报酬：${affix.rewardNote}`,
    },
      h('b', {}, `节点词缀 · ${affix.name}`),
      h('span', {}, affix.benefit),
    ) : null,
  );

  const banners: Child[] = [];
  if (s.forbid) banners.push(h('div', { class: 'banner forbid' }, `皇帝禁令：本回合不能打出${SUIT_NAME[s.forbid]}牌`));
  if (s.handSuit) banners.push(h('div', { class: 'banner' }, `火漆：本回合手牌视为${SUIT_NAME[s.handSuit]}`));
  if (s.doubleNext) banners.push(h('div', { class: 'banner' }, '碎星棱镜：下一张牌触发 2 次'));
  if (S.targeting) {
    banners.push(h('div', { class: 'banner target' },
      '选择目标敌人（点击敌方单位 · 右键 / Esc 取消）',
      h('button', { type: 'button', class: 'btn ghost sm', onclick: () => cancelCombatTargeting(true) }, '取消'),
    ));
  }

  const chatgptBar = renderChatgptSuitBar(c);
  const combatMid = h('div', { class: 'combat-mid' },
    shrineCol,
    h('section', { class: 'center-stage', 'aria-label': '开放星坛对阵舞台' },
      h('div', { class: 'stage-top-bar' },
        h('div', { class: 'stage-alerts-row' },
          celestialBar,
          banners.length ? h('div', { class: 'banners' }, banners) : null,
        ),
        chatgptBar,
      ),
      h('div', { class: 'arena-duel-floor' },
        h('div', { class: 'arena-player-zone' }, foolHud),
        h('div', {
          class: `enemies enemies-arena${s.enemies.length === 1 ? ' is-single-enemy' : ''}`,
          'data-enemy-count': String(s.enemies.length),
        }, s.enemies.map((en) => enemyView(c, en))),
      ),
    ),
  );

  // 4. 底部黄金三角操控区：左下抽牌堆+能量球 ｜ 中央扇形手牌 ｜ 右下弃消耗+连打罗盘+结束回合
  const drawEmpty = s.draw.length === 0;
  const drawPileBtn = h('button', {
    type: 'button',
    class: `pile-card-btn${drawEmpty ? ' is-empty' : ''}`,
    'data-pile': 'draw',
    'aria-label': `查看抽牌堆 ${s.draw.length} 张`,
    onclick: () => { sfx.playClick(); showPile('抽牌堆（顺序已打乱显示）', [...s.draw].sort((a, b) => a.id.localeCompare(b.id))); },
  },
    h('div', { class: 'pile-stack' },
      h('div', { class: 'pile-layer l3' }),
      h('div', { class: 'pile-layer l2' }),
      h('div', { class: 'pile-layer l1' },
        h('img', {
          class: 'pile-deck-art',
          src: HUD_ICON_PATHS.deck_back,
          alt: '',
          width: 46,
          height: 62,
          decoding: 'async',
          draggable: 'false',
        })),
      h('span', { class: 'pile-count-badge num' }, String(s.draw.length)),
    ),
    h('span', { class: 'pile-label' }, '抽牌堆'),
  );

  const energyOrb = h('div', { class: 'energy-star-core', 'aria-label': `当前能量 ${p.energy}/${c.energyPerTurn()}` },
    h('img', {
      class: 'energy-core-art',
      src: HUD_ICON_PATHS.energy_core,
      alt: '',
      width: 78,
      height: 78,
      decoding: 'async',
      draggable: 'false',
    }),
    h('div', {
      class: 'energy-star-svg',
      html: `<svg viewBox="0 0 108 108" width="102" height="102" aria-hidden="true">
        <g class="energy-orbit-ring">
          <circle cx="54" cy="54" r="44" fill="none" stroke="rgba(242,213,144,0.52)" stroke-width="1.2" stroke-dasharray="5 5" />
        </g>
      </svg>`,
    }),
    h('div', { class: 'energy-readout' },
      h('div', { class: 'energy-nums num' }, String(p.energy), h('small', {}, `/${c.energyPerTurn()}`)),
      h('div', { class: 'energy-caption' }, '能量'),
    ),
  );

  const handSlots = s.hand.map((card, i) =>
    h('div', { class: 'hand-slot', style: { '--slot-i': String(i) } },
      handCard(c, card, i, s.hand.length)));
  const hand = h('div', { class: 'hand', 'data-count': String(s.hand.length) }, handSlots);

  const rightPiles = h('div', { class: `right-piles-pair${s.powers.length ? ' has-powers' : ''}` },
    h('button', {
      type: 'button',
      class: 'compact-pile-btn',
      'data-pile': 'discard',
      onclick: () => { sfx.playClick(); showPile('弃牌堆', s.discard); },
    }, h('div', { class: 'compact-pile-box' },
      h('span', { class: 'compact-pile-lbl' }, hudIconImg(HUD_ICON_PATHS.deck_back, 'mini-pile-ico', 13), '弃牌'),
      h('span', { class: 'compact-pile-num num' }, String(s.discard.length)))),
    h('button', {
      type: 'button',
      class: 'compact-pile-btn',
      'data-pile': 'exhaust',
      onclick: () => { sfx.playClick(); showPile('消耗', s.exhaust); },
    }, h('div', { class: 'compact-pile-box' },
      h('span', { class: 'compact-pile-lbl' }, hudIconImg(HUD_ICON_PATHS.deck_back, 'mini-pile-ico', 13), '消耗'),
      h('span', { class: 'compact-pile-num num' }, String(s.exhaust.length)))),
    s.powers.length ? h('button', {
      type: 'button',
      class: 'compact-pile-btn',
      'data-pile': 'powers',
      onclick: () => { sfx.playClick(); showPile('已打出的能力', s.powers.map((x) => ({ uid: x.uid, id: x.id, up: x.up, charge: 0 }))); },
    }, h('div', { class: 'compact-pile-box' },
      h('span', { class: 'compact-pile-lbl' }, hudIconImg(HUD_ICON_PATHS.deck_back, 'mini-pile-ico', 13), '能力'),
      h('span', { class: 'compact-pile-num num' }, String(s.powers.length)))) : null,
  );

  const chainCompass = h('div', {
    class: `chain-compass${s.chainSuit ? ` suit-${s.chainSuit}` : ''}`,
    'data-chain-compass': 'true',
    title: '同花色连打加成：第2张+1，第3张+3，第4张起+4',
  },
    h('span', { class: 'chain-left' },
      s.chainSuit ? suitBadge(s.chainSuit, 'sm') : useIcon('icon-celestial', 'chain-star-ico', 14, 14),
      h('span', {}, s.chainSuit && s.chainCount ? `${SUIT_NAME[s.chainSuit]}连打 ×${s.chainCount}` : '连打 · 未起手'),
    ),
    h('span', { class: 'chain-right' },
      h('span', { class: 'chain-pips', 'aria-hidden': 'true' },
        [1, 2, 3, 4].map((lv) => h('span', { class: `chain-pip${s.chainCount >= lv ? ' on' : ''}` }))),
      h('span', { class: 'chain-bonus num' },
        s.chainSuit && s.chainCount ? `+${c.chainBonusFor(s.chainCount + 1)}` : `${s.cardsPlayedTurn}张`),
    ),
  );

  const noPlayableMoves = !S.busy && !s.over && s.hand.every((cd) => !c.canPlay(cd).ok);
  const endTurnBtn = h('button', {
    type: 'button',
    id: 'btn-end-turn',
    class: `end-turn-wrap${noPlayableMoves ? ' is-no-moves' : ''}`,
    disabled: S.busy || !!s.over,
    title: '结束本回合（快捷键 E / 空格）',
    onclick: () => { sfx.playClick(); void onEndTurn(); },
  },
    h('div', { class: 'end-turn-frame' },
      h('div', { class: 'end-turn-inner' },
        h('span', {}, '结束回合'),
        h('kbd', { class: 'hotkey-cap', 'aria-hidden': 'true' }, 'E'),
      )));

  const bottomDeck = h('footer', { class: 'bottom-deck', 'aria-label': '牌桌操控区' },
    h('div', { class: 'deck-left-hub' }, drawPileBtn, energyOrb),
    h('section', { class: 'hand-runway', 'aria-label': '手牌区' }, hand),
    h('div', { class: 'deck-right-hub' }, rightPiles, chainCompass, endTurnBtn),
  );

  const arenaBackdrop = h('div', { class: 'arena-backdrop', 'aria-hidden': 'true' },
    h('img', {
      class: 'arena-bg-img',
      src: ARENA_BG_PATHS[m.r.act] ?? ARENA_BG_PATHS[1],
      alt: '',
      decoding: 'async',
      draggable: 'false',
    }),
    h('div', { class: 'arena-vignette' }),
  );

  const table = h('div', { class: 'table' }, arenaBackdrop, ephemerisBar, combatMid, bottomDeck, logDrawer);
  table.addEventListener('click', (e: MouseEvent) => {
    if (!S.targeting || S.busy) return;
    const t = e.target;
    if (!(t instanceof Element)) return;
    if (t.closest('[data-enemy-uid], .hand-slot, .rune-chip-btn, .banner.target, button, [role="button"], .relic-chip, dialog')) return;
    cancelCombatTargeting(true);
  });

  if (s.over === 'lose' && !deferOverModal) {
    const box = h('div', { class: 'overlay' }, h('div', { class: 'modal' },
      h('div', { class: 'modal-title' }, '愚者倒下了'),
      h('div', { class: 'modal-body' }, h('p', {}, '旅程在这里中断了。')),
      h('div', { class: 'modal-actions' }, h('button', { type: 'button', class: 'btn primary', onclick: () => { sfx.playClick(); endRun('dead'); } }, '查看结局'))));
    return [table, box];
  }
  return table;
}

function hpBar(hp: number, max: number): HTMLElement {
  return h('div', { class: 'hpbar' },
    h('div', { class: 'hp-fill', style: { width: `${Math.max(0, Math.min(100, (hp / max) * 100))}%` } }),
    h('div', { class: 'hp-text num' }, `${hp}/${max}`),
  );
}

function statusRow(st: Record<string, number>): HTMLElement {
  return h('div', { class: 'status-row' }, Object.entries(st).filter(([, v]) => v > 0).map(([k, v]) => {
    const name = STATUS_NAME[k] ?? k;
    const desc = KEYWORD_DEFS[k]?.desc ?? name;
    const iconSrc = STATUS_ICON_PATHS[k];
    return h('span', {
      class: `st st-${k}`,
      title: `${name} ${v} · ${desc}`,
      'aria-label': `${name} ${v}`,
    },
      iconSrc ? h('img', {
        class: 'status-ico-img',
        src: iconSrc,
        alt: name,
        width: 16,
        height: 16,
        decoding: 'async',
        draggable: 'false',
      }) : `${name} `,
      h('span', { class: 'st-val num' }, String(v)),
    );
  }));
}

function enemyView(c: Combat, en: EnemyState): HTMLElement {
  const def = c.enemyDef(en);
  const need = c.purifyNeed(en);
  const info = c.intentInfo(en);
  const targetable = !!S.targeting && en.alive;
  const artSrc = resolveEnemyArt(en.defId, def.purify_reward, en.suit);
  const tierName = { normal: '普通', elite: '精英', boss: 'Boss' }[en.tier];
  const isUpright = en.purifiedPhase;
  const litCount = isUpright ? need : en.progress;
  const spritePx = en.tier === 'boss' ? 432 : en.tier === 'elite' ? 408 : 388;

  const intentMainParts: Child[] = [];
  const fullExtra = info.extra.length ? info.extra.join(' · ') : '';
  if (en.alive) {
    intentMainParts.push(svg(INTENT_SVG[info.intent] ?? INTENT_SVG.unknown, 'ico'));
    intentMainParts.push(h('span', { class: 'intent-act-name' }, info.name));
    if (info.dmg || info.intent === 'attack') {
      intentMainParts.push(h('span', { class: 'intent-val num' }, info.hits > 1 ? `${info.dmg}×${info.hits}` : String(info.dmg)));
    }
    if (info.block) {
      intentMainParts.push(h('span', { class: 'intent-blk num' }, `格挡 ${info.block}`));
    }
    if (en.purifiedTurn) {
      intentMainParts.push(h('span', { class: 'intent-halved-tag' }, '-35%'));
    }
  } else {
    intentMainParts.push('已击败');
  }

  const intentBanner = h('div', {
    class: `intent-twin-banner int-${en.alive ? info.intent : 'unknown'}${fullExtra && en.alive ? ' has-sub' : ''}`,
    title: fullExtra ? `${info.name}${info.dmg ? ` ${info.dmg}${info.hits > 1 ? `×${info.hits}` : ''}` : ''} · ${fullExtra}` : undefined,
  },
    h('div', { class: 'intent-main-row' }, intentMainParts),
    fullExtra && en.alive ? h('div', { class: 'intent-sub', title: fullExtra }, fullExtra) : null,
  );

  const crackSvg = document.createElementNS(SVG_NS, 'svg');
  crackSvg.setAttribute('class', 'enemy-crack-seal monster-crack-halo');
  crackSvg.setAttribute('viewBox', '0 0 200 200');
  crackSvg.setAttribute('preserveAspectRatio', 'none');
  crackSvg.setAttribute('aria-hidden', 'true');
  const crackUse = document.createElementNS(SVG_NS, 'use');
  crackUse.setAttribute('href', '#icon-monster-seal-crack');
  crackSvg.appendChild(crackUse);

  const enemyMonsterStage = h('div', { class: 'enemy-card-stage enemy-monster-stage' },
    h('div', { class: 'enemy-card-flipper' },
      h('div', { class: 'monster-ground-shadow', 'aria-hidden': 'true' }),
      h('div', { class: 'monster-aura-ring', 'aria-hidden': 'true' }, crackSvg),
      h('img', {
        class: 'enemy-art-img enemy-monster-img',
        src: artSrc,
        alt: `${en.name} 敌方立绘`,
        width: spritePx,
        height: spritePx,
        decoding: 'async',
        draggable: 'false',
      }),
    ),
    h('div', { class: 'enemy-fx-layer', 'aria-hidden': 'true' }),
  );

  const purifyPillar = h('aside', {
    class: 'purify-pillar is-inline',
    'aria-label': `${SUIT_NAME[en.suit]}净化进度 ${litCount}/${need}`,
    title: `${SUIT_NAME[en.suit]}（${SUIT_ELEMENT[en.suit]}）净化 ${litCount}/${need}：${isUpright ? '本阶段已净化正位' : `打出${SUIT_NAME[en.suit]}牌推进净化`}`,
  },
    suitBadge(en.suit, 'sm'),
    h('div', { class: 'pillar-segments' },
      Array.from({ length: need }, (_, i) => h('span', { class: `pillar-seg purify-pip${i < litCount ? ' is-lit' : ''}` }))),
    h('span', { class: 'pillar-count num' }, `${litCount}/${need}`),
    h('span', { class: 'pillar-label' }, isUpright ? '已净' : '净化'),
  );

  const vitals = h('div', { class: 'enemy-vitals-wrap' },
    h('div', { class: 'enemy-name-row' },
      h('span', { class: 'enemy-name' }, en.name),
      h('span', { class: 'enemy-meta-pills' },
        en.phase > 1 ? h('span', { class: 'enemy-tier-pill num' }, `${en.phase}阶`) : null,
        h('span', { class: 'seal-badge' }, isUpright ? '正位 · 已净化' : '逆位'),
      ),
    ),
    h('div', { class: 'enemy-vitals' },
      en.block > 0 ? h('span', { class: 'block-crest num', title: `格挡 ${en.block}` }, hudIconImg(HUD_ICON_PATHS.shield, 'hud-ico-img', 13), String(en.block)) : null,
      hpBar(en.hp, en.maxHp),
    ),
    purifyPillar,
    statusRow(en.st as unknown as Record<string, number>),
  );

  return h('article', {
    class: `enemy enemy-entity is-monster suit-${en.suit} tier-${en.tier}${isUpright ? ' upright is-upright is-purified' : ''}${!en.alive ? ' dead' : ''}${targetable ? ' targetable' : ''}`,
    'data-enemy-uid': String(en.uid),
    onclick: () => void onEnemyClick(en),
    title: `${def.name}（${tierName} · ${SUIT_NAME[en.suit]}/${SUIT_ELEMENT[en.suit]}）\n逆位牌义：${def.reversed_meaning}${def.special.text ? `\n特性：${def.special.text}` : ''}`,
  },
    intentBanner,
    enemyMonsterStage,
    vitals,
  );
}

function renderChatgptSuitBar(c: Combat): HTMLElement | null {
  if (S.targeting || !isChatgptFirstCardActive(c)) return null;
  const forbid = c.s.forbid;
  if (S.chatgptSuitPick !== 'auto' && S.chatgptSuitPick === forbid) {
    S.chatgptSuitPick = 'auto';
  }
  const unpurifiedSuits = new Set(
    c.aliveEnemies().filter((en) => !en.purifiedPhase).map((en) => en.suit),
  );
  const opts: { key: 'auto' | RealSuit; label: string; title: string }[] = [
    { key: 'auto', label: '原色', title: '按卡牌自身花色打出（无色或被禁花色时弹出快捷选色）' },
    { key: 'sword', label: '风·宝剑', title: '将本回合首牌视为风·宝剑' },
    { key: 'cup', label: '水·圣杯', title: '将本回合首牌视为水·圣杯' },
    { key: 'wand', label: '火·权杖', title: '将本回合首牌视为火·权杖' },
    { key: 'coin', label: '土·星币', title: '将本回合首牌视为土·星币' },
  ];
  return h('div', {
    class: 'chatgpt-suit-bar',
    role: 'toolbar',
    'aria-label': '万象启示首牌花色快捷栏（按 Q 循环切换）',
  },
    h('div', { class: 'chatgpt-suit-bar-inner' },
      h('span', { class: 'chatgpt-bar-label' },
        useIcon('icon-celestial', 'chatgpt-bar-ico', 13, 13),
        '万象启示 · 首牌：',
        h('kbd', { class: 'hotkey-cap', title: '按 Q 循环切换花色' }, 'Q'),
      ),
      h('div', { class: 'chatgpt-suit-pills' }, opts.map((opt) => {
        const isForbidden = opt.key !== 'auto' && forbid === opt.key;
        const isActive = S.chatgptSuitPick === opt.key && !isForbidden;
        const hasMatch = opt.key !== 'auto' && unpurifiedSuits.has(opt.key);
        return h('button', {
          type: 'button',
          class: `chatgpt-suit-pill${opt.key !== 'auto' ? ` suit-${opt.key}` : ' is-auto'}${isActive ? ' is-active' : ''}${isForbidden ? ' is-forbidden' : ''}${hasMatch && !isForbidden ? ' has-match' : ''}`,
          'data-chatgpt-suit': opt.key,
          disabled: isForbidden,
          'aria-pressed': isActive ? 'true' : 'false',
          title: isForbidden
            ? `皇帝禁令：本回合禁止${SUIT_NAME[opt.key as RealSuit]}`
            : `${opt.title}${hasMatch ? '（场上有未净化匹配敌人）' : ''}`,
          onclick: () => {
            if (S.busy || c.s.over) return;
            sfx.playClick();
            selectChatgptSuitPick(opt.key);
          },
        },
          opt.key !== 'auto' ? suitBadge(opt.key, 'sm') : null,
          h('span', { class: 'chatgpt-pill-text' }, opt.label),
          hasMatch && !isForbidden ? h('span', { class: 'chatgpt-match-dot', 'aria-hidden': 'true' }) : null,
        );
      })),
    ),
  );
}

function handCard(c: Combat, card: CardInst, i: number, n: number): HTMLElement {
  const rc = c.rc(card);
  const chk = c.canPlay(card);
  const chosenSuit = resolveChatgptSuitForCard(c, card);
  const preview = c.previewCardEffects(card, hoveredAimEnemyUid ?? undefined, chosenSuit);
  const extraText = buildHandCardExtras(c, card, preview, chosenSuit);
  const el = cardView(card.id, {
    uid: card.uid,
    up: card.up,
    suitOverride: c.s.handSuit && rc.type !== 'status' && rc.type !== 'curse' ? c.s.handSuit : card.suit ?? null,
    extra: extraText,
    costOverride: c.cardCost(card),
    livePreview: preview,
  });
  const mid = (n - 1) / 2;
  const off = i - mid;
  const stepDeg = n > 6 ? 12 / n : 2.2;
  const rot = `${(off * stepDeg).toFixed(2)}deg`;
  const fanY = `${(Math.abs(off) * Math.abs(off) * (n > 6 ? 0.8 : 1.5)).toFixed(2)}px`;
  el.style.setProperty('--fan-rot', rot);
  el.style.setProperty('--fan-y', fanY);
  el.style.setProperty('--rot', rot);
  el.style.setProperty('--lift', fanY);
  el.classList.add('in-hand');
  if (!chk.ok) {
    const isForbidden = !!(c.s.forbid && chk.reason?.includes('禁止'));
    el.classList.add('unplayable');
    if (isForbidden) el.classList.add('is-forbidden');
    el.title += `\n（${chk.reason}）`;
    const lockSvg = '<svg viewBox="0 0 16 16" width="12" height="12" aria-hidden="true"><rect x="3.5" y="7" width="9" height="6.5" rx="1.4" fill="currentColor" opacity="0.24" stroke="currentColor" stroke-width="1.4"/><path d="M5.5 7V5a2.5 2.5 0 0 1 5 0v2" fill="none" stroke="currentColor" stroke-width="1.4" stroke-linecap="round"/></svg>';
    el.appendChild(h('span', {
      class: `card-unplayable-seal${isForbidden ? ' is-forbidden-seal' : ''}`,
      'aria-hidden': 'true',
    },
      svg(lockSvg, 'unplayable-seal-ico'),
      isForbidden ? h('span', { class: 'unplayable-seal-text' }, '禁') : null,
    ));
  }
  if (S.targeting?.kind === 'card' && S.targeting.uid === card.uid) el.classList.add('selected');
  return el;
}

function notifyUnplayableReason(c: Combat, reason?: string) {
  sfx.playError();
  if (c.s.forbid && reason?.includes('禁止')) {
    const forbidBanner = root.querySelector('.banner.forbid');
    if (forbidBanner instanceof HTMLElement) {
      forbidBanner.classList.remove('is-pulsing');
      void forbidBanner.offsetWidth;
      forbidBanner.classList.add('is-pulsing');
      return;
    }
  }
  toast(reason ?? '无法打出');
}

function showPile(title: string, cards: CardInst[]) {
  const close = modal(`${title}（${cards.length}）`, h('div', { class: 'pick-grid' }, cards.map((x) => cardView(x.id, { up: x.up, suitOverride: x.suit ?? null, small: true }))),
    [{ label: '关闭', primary: true, onClick: () => close() }], true);
}

async function clickCardByUid(uid: number) {
  const c = S.combat;
  if (!c || S.busy || c.s.over) return;
  const card = c.s.hand.find((x) => x.uid === uid);
  if (!card) return;
  const chk = c.canPlay(card);
  if (!chk.ok) {
    return notifyUnplayableReason(c, chk.reason);
  }
  const rc = c.rc(card);
  if (c.needsTarget(rc.effects) && c.aliveEnemies().length > 1) {
    S.targeting = S.targeting?.uid === card.uid ? null : { kind: 'card', uid: card.uid };
    hoveredAimEnemyUid = null;
    setCardInspectSuppressed(Boolean(S.targeting));
    render();
    return;
  }
  S.targeting = null;
  hoveredAimEnemyUid = null;
  setCardInspectSuppressed(false);
  const chosenSuit = resolveChatgptSuitForCard(c, card);
  await runCombatAction(c, () => c.playCard(card.uid, c.aliveEnemies()[0]?.uid, chosenSuit));
}

async function playCardByUid(uid: number, targetEnemyUid?: number) {
  const c = S.combat;
  if (!c || S.busy || c.s.over) return;
  const card = c.s.hand.find((x) => x.uid === uid);
  if (!card) return;
  const chk = c.canPlay(card);
  if (!chk.ok) {
    return notifyUnplayableReason(c, chk.reason);
  }
  S.targeting = null;
  hoveredAimEnemyUid = null;
  setCardInspectSuppressed(false);
  const resolvedTarget = targetEnemyUid ?? c.aliveEnemies()[0]?.uid;
  const chosenSuit = resolveChatgptSuitForCard(c, card);
  await runCombatAction(c, () => c.playCard(card.uid, resolvedTarget, chosenSuit));
}

async function onEnemyClick(en: EnemyState) {
  const c = S.combat!;
  if (!S.targeting || !en.alive || S.busy) return;
  const t = S.targeting;
  S.targeting = null;
  hoveredAimEnemyUid = null;
  setCardInspectSuppressed(false);
  if (t.kind === 'card') {
    const card = c.s.hand.find((x) => x.uid === t.uid);
    const chosenSuit = card ? resolveChatgptSuitForCard(c, card) : undefined;
    await runCombatAction(c, () => c.playCard(t.uid, en.uid, chosenSuit));
  } else {
    await runCombatAction(c, () => c.useRune(t.uid, en.uid));
  }
}

async function onRuneClick(slot: number) {
  const c = S.combat!;
  if (S.busy || c.s.over) return;
  const rid = c.s.runes[slot];
  if (!rid) return;
  const def = db.runeById.get(rid)!;
  if (def.special === 'reveal_next_layer_veil') {
    sfx.playError();
    return toast('窥帷只能在地图上使用');
  }
  sfx.playClick();
  if (def.target === 'enemy' && c.aliveEnemies().length > 1) {
    S.targeting = { kind: 'rune', uid: slot };
    setCardInspectSuppressed(true);
    render();
    return;
  }
  S.targeting = null;
  hoveredAimEnemyUid = null;
  setCardInspectSuppressed(false);
  await runCombatAction(c, () => c.useRune(slot, c.aliveEnemies()[0]?.uid));
}

async function onEndTurn() {
  const c = S.combat!;
  if (S.busy || c.s.over) return;
  S.targeting = null;
  hoveredAimEnemyUid = null;
  setCardInspectSuppressed(false);
  await runCombatAction(c, () => c.endTurn(), false);
}

function finishCombat() {
  const m = S.m!;
  const c = S.combat!;
  const meta = S.meta!;
  m.r.hp = c.s.player.hp;
  m.r.maxHp = c.s.player.maxHp;
  if (m.hasRelicSpecial('heal_on_battle_end_4')) m.heal(4);
  const fightGold = c.s.goldGained;
  m.r.gold += fightGold;
  m.r.runes = [...c.s.runes];
  const sum = c.summary();
  S.bossTrue = sum.some((e) => e.special === 'world_endless_loop' && (e.latePurified || (e.purified && e.phase === 1)));
  S.reward = m.combatRewards(sum, meta.tier, meta.ambush);
  m.r.gold += S.reward.gold;
  if (S.reward.relic) m.addRelic(S.reward.relic);
  S.rewardTaken = { card: false, extras: new Set(), rune: false, bossRelic: false };
  S.combat = null;
  go('reward');
}

// ======================= 单屏交互战利品舞台 =======================
function renderReward(): Child {
  const m = S.m!;
  const b = S.reward!;
  const t = S.rewardTaken;
  const meta = S.meta!;
  const relicDef = b.relic ? db.relicById.get(b.relic) : null;
  let primarySection: Child | null = null;
  const sideSections: Child[] = [];

  if (b.cardChoices.length) {
    primarySection = h('section', { class: `reward-stage-section is-primary-choices${t.card ? ' is-done' : ''}` },
      h('div', { class: 'reward-sec-head' },
        h('div', { class: 'reward-sec-title' },
          useIcon('icon-cardback', 'tray-ico', 15, 15),
          meta.tier === 'boss' ? '角色牌三选一 · 点击加入牌组' : '卡牌三选一 · 点击加入牌组'),
        !t.card
          ? h('button', {
              type: 'button',
              class: 'btn ghost sm',
              onclick: () => { sfx.playClick(); t.card = true; render(); },
            }, '跳过选牌')
          : h('span', { class: 'tray-row-tag' },
              t.cardId ? `已收入「${db.card(t.cardId).name}${t.cardUp ? '+' : ''}」` : '已跳过'),
      ),
      !t.card
        ? h('div', { class: 'rw-cards reward-inline-cards' },
            b.cardChoices.map((id, idx) => {
              const up = !!b.cardChoicesUp?.[idx];
              const isCharCard = db.card(id).pool === 'character';
              return h('div', {
                class: `pickable reward-pick-card${isCharCard ? ' is-char-reward' : ''}`,
                role: 'button',
                tabindex: '0',
                onclick: () => {
                  m.addCard(id, up);
                  t.card = true;
                  t.cardId = id;
                  t.cardUp = up;
                  sfx.playGold();
                  toast(`「${db.card(id).name}${up ? '+' : ''}」加入牌组`);
                  render();
                },
                onkeydown: (e: KeyboardEvent) => {
                  if (e.key === 'Enter' || e.key === ' ') {
                    e.preventDefault();
                    (e.currentTarget as HTMLElement).click();
                  }
                },
              },
                isCharCard ? h('span', { class: 'reward-char-tag' }, '专属角色牌') : null,
                h('div', { class: 'reward-card-scale-box' }, cardView(id, { up })));
            }))
        : null,
    );
  }

  if (b.extraCards.length) {
    const remainingExtras = b.extraCards.filter((id) => !t.extras.has(id));
    sideSections.push(h('section', { class: `reward-stage-section is-purify${remainingExtras.length === 0 ? ' is-done' : ''}` },
      h('div', { class: 'reward-sec-head' },
        h('div', { class: 'reward-sec-title' },
          useIcon('icon-celestial', 'tray-ico', 15, 15),
          '净化掉落 · 正位奖励牌（点击收入）'),
        remainingExtras.length > 0
          ? h('button', {
              type: 'button',
              class: 'btn ghost sm',
              onclick: () => { sfx.playClick(); remainingExtras.forEach((id) => t.extras.add(id)); render(); },
            }, '跳过余下')
          : h('span', { class: 'tray-row-tag' }, '已处理'),
      ),
      remainingExtras.length > 0
        ? h('div', { class: 'rw-cards reward-inline-cards' },
            remainingExtras.map((id) => h('div', {
              class: 'pickable reward-pick-card',
              role: 'button',
              tabindex: '0',
              onclick: () => {
                m.addCard(id);
                t.extras.add(id);
                sfx.playGold();
                toast(`正位牌「${db.card(id).name}」加入牌组`);
                render();
              },
              onkeydown: (e: KeyboardEvent) => {
                if (e.key === 'Enter' || e.key === ' ') {
                  e.preventDefault();
                  (e.currentTarget as HTMLElement).click();
                }
              },
            }, h('div', { class: 'reward-card-scale-box is-extra' }, cardView(id)))))
        : null,
    ));
  }

  if (b.rune) {
    m.ensureRuneSlots();
    const full = !m.r.runes.includes(null);
    const runeDef = db.runeById.get(b.rune)!;
    sideSections.push(h('section', { class: `reward-stage-section is-rune${t.rune ? ' is-done' : ''}` },
      h('div', { class: 'reward-sec-head' },
        h('div', { class: 'reward-sec-title' },
          h('img', { class: 'rune-chip-img', src: resolveRuneArt(b.rune), alt: '', width: 20, height: 20, decoding: 'async', draggable: 'false' }),
          `占星符石 · ${runeDef.name}`),
        !t.rune
          ? h('button', {
              type: 'button',
              class: 'btn ghost sm',
              onclick: () => { sfx.playClick(); t.rune = true; render(); },
            }, '放弃符石')
          : h('span', { class: 'tray-row-tag' }, '已处理'),
      ),
      !t.rune
        ? h('div', { class: 'reward-rune-inline' },
            runeCard(b.rune),
            h('div', { class: 'reward-rune-actions' },
              !full
                ? h('button', {
                    type: 'button',
                    class: 'btn primary',
                    onclick: () => {
                      m.addRune(b.rune!);
                      t.rune = true;
                      sfx.playGold();
                      toast(`收下占星符石「${runeDef.name}」`);
                      render();
                    },
                  }, '收入符石托盘')
                : [
                    h('div', { class: 'small dim' }, '占星符石托盘已满，可直接点选要替换的槽位：'),
                    h('div', { class: 'row' }, m.r.runes.map((oldId, idx) => {
                      const oldName = oldId ? db.runeById.get(oldId)!.name : '空槽';
                      return h('button', {
                        type: 'button',
                        class: 'btn sm',
                        onclick: () => {
                          m.r.runes[idx] = b.rune!;
                          t.rune = true;
                          sfx.playGold();
                          toast(`替换为「${runeDef.name}」`);
                          render();
                        },
                      }, `替换槽位 ${idx + 1}（${oldName}）`);
                    })),
                  ],
            ),
          )
        : null,
    ));
  }

  if (b.relicChoices.length) {
    sideSections.push(h('section', { class: `reward-stage-section is-boss-relic${t.bossRelic ? ' is-done' : ''}` },
      h('div', { class: 'reward-sec-head' },
        h('div', { class: 'reward-sec-title' },
          useIcon('icon-celestial', 'tray-ico', 15, 15),
          'Boss 铭章三选一（强力但带有对应代价）'),
        !t.bossRelic
          ? h('button', {
              type: 'button',
              class: 'btn ghost sm',
              onclick: () => { sfx.playClick(); t.bossRelic = true; render(); },
            }, '跳过铭章')
          : h('span', { class: 'tray-row-tag' },
              t.bossRelicId ? `已收入「${db.relicById.get(t.bossRelicId)!.name}」` : '已跳过'),
      ),
      !t.bossRelic
        ? h('div', { class: 'rw-cards reward-inline-cards' },
            b.relicChoices.map((id) => h('div', {
              class: 'pickable reward-pick-card',
              role: 'button',
              tabindex: '0',
              onclick: () => {
                m.addRelic(id);
                t.bossRelic = true;
                t.bossRelicId = id;
                sfx.playGold();
                toast(`获得铭章「${db.relicById.get(id)!.name}」`);
                render();
              },
              onkeydown: (e: KeyboardEvent) => {
                if (e.key === 'Enter' || e.key === ' ') {
                  e.preventDefault();
                  (e.currentTarget as HTMLElement).click();
                }
              },
            }, relicCard(id))))
        : null,
    ));
  }

  const hasBothSides = Boolean(primarySection && sideSections.length > 0);
  const hasAnySection = Boolean(primarySection || sideSections.length > 0);
  const stageContent = hasBothSides
    ? [primarySection, h('div', { class: 'reward-side-col' }, sideSections)]
    : [primarySection, ...sideSections].filter(Boolean);

  return [topbar(), h('div', { class: 'reward-triumph-halo', 'aria-hidden': 'true' }), h('div', { class: 'center-panel wide reward-stage-panel' },
    h('div', { class: 'reward-head-row' },
      h('h2', {}, meta.tier === 'boss' ? 'Boss 战利品 · 凯旋' : meta.tier === 'elite' ? '精英战利品 · 凯旋' : '战利品 · 凯旋'),
      h('div', { class: 'reward-summary-bar' },
        h('span', { class: 'auto-gold-chip num' },
          hudIconImg(HUD_ICON_PATHS.stardust, 'hud-ico-img', 16),
          `已自动收入 +${b.gold} 星尘`),
        relicDef ? h('button', {
          type: 'button',
          class: 'auto-relic-chip',
          title: `${relicDef.name}\n${relicDef.text}`,
          onclick: () => {
            sfx.playClick();
            const close = modal(`已获得铭章 · ${relicDef.name}`, h('div', { class: 'row' }, relicCard(b.relic!)), [{ label: '关闭', primary: true, onClick: () => close() }]);
          },
        },
          h('img', { class: 'relic-chip-img', src: resolveRelicArt(b.relic!), alt: '', width: 20, height: 20, decoding: 'async', draggable: 'false' }),
          `已收入铭章 · ${relicDef.name}`) : null,
        h('button', {
          type: 'button',
          class: 'btn ghost sm',
          onclick: () => { sfx.playClick(); showDeck(); },
        }, hudIconImg(HUD_ICON_PATHS.deck_back, 'hud-ico-img', 14), `查看当前牌组 (${m.r.deck.length})`),
      ),
    ),
    b.notes.length ? h('div', { class: 'reward-notes' }, b.notes.map((n) => {
      const isChar = n.includes('角色牌');
      const isCel = n.includes('天象');
      return h('div', { class: `rw-note${isChar ? ' is-char' : isCel ? ' is-celestial' : ''}` },
        useIcon(isChar ? 'icon-forge-star' : 'icon-celestial', 'rw-note-ico', 13, 13),
        h('span', {}, n));
    })) : null,
    hasAnySection
      ? h('div', { class: `reward-stage-sections${hasBothSides ? ' has-side-sections' : ''}` }, stageContent)
      : h('p', { class: 'dim small' }, '本场没有额外待领战利品。'),
    h('button', { type: 'button', class: 'btn primary lg reward-continue-btn', onclick: () => { sfx.playClick(); afterReward(); } }, '继续旅程'),
  )];
}

function afterReward() {
  const m = S.m!;
  if (S.meta?.tier === 'boss') {
    const res = m.onBossBeaten(S.bossTrue);
    if (res === 'end') return endRun(m.r.ending as 'true' | 'normal');
    S.companionOffer = m.companionOffer();
    return go('companion');
  }
  go('map');
}

// ======================= 节点页面 =======================
function renderCampfire(): Child {
  const m = S.m!;
  const pct = m.r.ascension >= 5 ? 25 : 30;
  const done = S.nodeDone;
  return [
    nodeSceneBackdrop('campfire', 'IX 隐士 · 篝火营地全屏场景'),
    topbar(),
    h('div', { class: 'center-panel node-scene-panel' },
      h('h2', {}, 'IX 隐士 · 篝火'),
      h('p', { class: 'dim' }, '隐士的提灯在风里摇晃。你可以休息，也可以冥想。'),
      done ? [h('p', {}, '火光渐暗，该继续上路了。'), forgedCardsShowcase()] : h('div', { class: 'choice-col' },
        h('button', {
          type: 'button',
          class: 'btn lg', disabled: !m.canRest(), onclick: () => { sfx.playPurify(); m.rest(); S.nodeDone = true; render(); },
        }, m.canRest() ? `休息：回复 ${pct}% 最大生命（${Math.floor(m.r.maxHp * pct / 100)} 点）` : '休息（愚者之履：篝火不能休息）'),
        h('button', {
          type: 'button',
          class: 'btn lg', onclick: async () => {
            sfx.playClick();
            const picked = await deckPick('冥想：升级 1 张牌', (d) => m.canUpgrade(d), 1, true, upgradePreview);
            if (picked.length) {
              const dc = m.r.deck.find((d) => d.uid === picked[0]);
              m.upgradeCard(picked[0]);
              if (dc) {
                S.forgedCards = [{ id: dc.id, suit: dc.suit ?? null }];
                S.forgedAnimatePending = true;
              }
              sfx.playForge();
              S.nodeDone = true;
              render();
            }
          },
        }, '冥想：升级 1 张牌')),
      done ? h('button', { type: 'button', class: 'btn primary', onclick: () => { sfx.playClick(); go('map'); } }, '继续') : null,
    ),
  ];
}

function upgradePreview(d: DeckCard): HTMLElement {
  const base = db.resolve(d.id, false, d.suit ?? null);
  const up = db.resolve(d.id, true, d.suit ?? null);
  const diffs = buildUpgradeDiffChips(base, up);
  return h('div', { class: 'up-preview up-forge-panel' },
    cardView(d.id, { up: false, suitOverride: d.suit ?? null, small: true }),
    h('div', { class: 'up-forge-bridge' },
      h('div', { class: 'up-forge-arrow' },
        useIcon('icon-forge-star', 'forge-star-ico', 14, 14),
        h('span', { class: 'arrow' }, '→'),
      ),
      diffs.length
        ? h('div', { class: 'up-forge-diffs' }, diffs.map((df) => h('span', { class: `forge-diff-chip is-${df.kind}` }, df.label)))
        : null,
    ),
    h('div', { class: 'up-forge-target' },
      cardView(d.id, { up: true, suitOverride: d.suit ?? null, small: true, compareFrom: base })),
  );
}

const SHOP_BASE_PRICE: Record<string, number> = { common: 50, uncommon: 75, rare: 150 };

function renderShop(): Child {
  const m = S.m!;
  const shop = S.shop!;
  m.ensureRuneSlots();
  const runeFull = !m.r.runes.includes(null);
  const mult = m.priceMult();
  const buy = (price: number, fn: () => void) => {
    if (m.r.gold < price) {
      sfx.playError();
      return toast('星尘不足');
    }
    m.r.gold -= price;
    fn();
    sfx.playGold();
    render();
  };
  const shopBackdrop = h('div', { class: 'shop-backdrop', 'aria-hidden': 'true' },
    h('img', {
      class: 'shop-bg-img',
      src: SHOP_BG_PATH,
      alt: '',
      decoding: 'async',
      draggable: 'false',
    }),
    h('div', { class: 'shop-vignette' }),
  );
  return [
    shopBackdrop,
    topbar(),
    h('div', { class: 'center-panel wide shop-panel' },
      h('div', { class: 'shop-head-row' },
        h('div', { class: 'shop-head-titles' },
          h('h2', {}, 'III 皇后 · 秘境商店'),
          h('p', { class: 'dim' }, '深翠丝绒商台陈列着奇珍秘牌。每日一卡半价特惠。'),
        ),
        h('div', { class: 'shop-head-tools' },
          h('span', { class: 'shop-stardust-badge num' },
            hudIconImg(HUD_ICON_PATHS.stardust, 'hud-ico-img', 17),
            `持有星尘 ${m.r.gold}`),
          h('button', {
            type: 'button',
            class: 'btn sm',
            onclick: () => { sfx.playClick(); showDeck(); },
          }, hudIconImg(HUD_ICON_PATHS.deck_back, 'hud-ico-img', 15), `查看当前牌组 (${m.r.deck.length})`),
        ),
      ),
      h('section', { class: 'shop-shelf shop-cards-shelf' },
        h('div', { class: 'shop-shelf-title' }, '公共秘牌'),
        h('div', { class: 'rw-cards' }, shop.cards.map((it) => {
          const fullPrice = Math.round((SHOP_BASE_PRICE[db.card(it.id).rarity] ?? 50) * mult);
          const isDiscounted = it.price < Math.round(fullPrice * 0.75);
          return h('div', { class: `shop-item${it.sold ? ' sold' : ''}${isDiscounted ? ' is-discounted' : ''}` },
            isDiscounted ? h('span', { class: 'shop-sale-tag' }, '半价特惠') : null,
            cardView(it.id),
            h('button', {
              type: 'button',
              class: 'btn sm shop-buy-btn',
              disabled: it.sold || m.r.gold < it.price,
              onclick: () => buy(it.price, () => { m.addCard(it.id); it.sold = true; }),
            }, it.sold ? '已售' : `购买 · ${it.price} 星尘`));
        })),
      ),
      h('div', { class: 'shop-two-col' },
        h('section', { class: 'shop-shelf' },
          h('div', { class: 'shop-shelf-title' }, '占星符石'),
          h('div', { class: 'rw-cards shop-shelf-grid' }, shop.runes.map((it) => h('div', { class: `shop-item${it.sold ? ' sold' : ''}` }, runeCard(it.id),
            h('button', { type: 'button', class: 'btn sm shop-buy-btn', disabled: it.sold || runeFull || m.r.gold < it.price, onclick: () => buy(it.price, () => { m.addRune(it.id); it.sold = true; }) }, it.sold ? '已售' : runeFull ? '托盘已满' : `购买 · ${it.price} 星尘`)))),
        ),
        h('section', { class: 'shop-shelf' },
          h('div', { class: 'shop-shelf-title' }, '星盘铭章'),
          h('div', { class: 'rw-cards shop-shelf-grid' }, shop.relics.map((it) => h('div', { class: `shop-item${it.sold ? ' sold' : ''}` }, relicCard(it.id),
            h('button', { type: 'button', class: 'btn sm shop-buy-btn', disabled: it.sold || m.r.gold < it.price, onclick: () => buy(it.price, () => { m.addRelic(it.id); it.sold = true; }) }, it.sold ? '已售' : `购买 · ${it.price} 星尘`)))),
        ),
      ),
      h('div', { class: 'shop-footer-bar' },
        h('section', { class: 'shop-shelf shop-service-row' },
          h('div', { class: 'shop-service-copy' },
            h('span', { class: 'shop-shelf-title' }, '删牌净化服务'),
            h('span', { class: 'dim small' }, '每家商店限使用 1 次，精简冗余卡牌。'),
          ),
          h('button', {
            type: 'button',
            class: 'btn',
            disabled: shop.removeUsed || m.r.gold < shop.removePrice,
            onclick: async () => {
              sfx.playClick();
              const picked = await deckPick(`删除 1 张牌（${shop.removePrice} 星尘）`, () => true, 1);
              if (picked.length) buy(shop.removePrice, () => { m.removeCard(picked[0]); m.r.removeCount += 1; shop.removeUsed = true; });
            },
          }, shop.removeUsed ? '已使用' : `删除 1 张牌 · ${shop.removePrice} 星尘`),
        ),
        h('button', { type: 'button', class: 'btn primary lg shop-leave-btn', onclick: () => { sfx.playClick(); go('map'); } }, '离开商店'),
      ),
    ),
  ];
}

function eventChoiceIcon(outcomes: Effect[], label: string): HTMLElement {
  const ops = new Set(outcomes.map((o) => o.op));
  const hasCost = ops.has('lose_hp') || ops.has('lose_max_hp') || ops.has('fight') || label.includes('失去') || label.includes('生命') || label.includes('交手');
  let tone = 'neutral';
  let path = '<circle cx="10" cy="10" r="6.5" fill="none" stroke="currentColor" stroke-width="1.6"/><path d="M10 6.5v3.8l2.5 1.8" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"/>';
  if (ops.has('add_relic') || label.includes('铭章')) {
    tone = hasCost ? 'risk' : 'gain';
    path = '<polygon points="10,2.2 16.6,7 14.1,16.5 5.9,16.5 3.4,7" fill="currentColor" opacity="0.22" stroke="currentColor" stroke-width="1.5" stroke-linejoin="round"/><circle cx="10" cy="10.2" r="2.3" fill="currentColor"/>';
  } else if (ops.has('add_card') || ops.has('remove_card') || label.includes('牌')) {
    tone = hasCost ? 'risk' : 'gain';
    path = '<rect x="3.5" y="3" width="9" height="13" rx="1.5" fill="currentColor" opacity="0.2" stroke="currentColor" stroke-width="1.5"/><circle cx="14.2" cy="13.2" r="3.4" fill="currentColor" opacity="0.24" stroke="currentColor" stroke-width="1.4"/><path d="M14.2 11.4v3.6M12.4 13.2h3.6" stroke="currentColor" stroke-width="1.3" stroke-linecap="round"/>';
  } else if (ops.has('upgrade_card') || ops.has('upgrade_random') || label.includes('升级')) {
    tone = hasCost ? 'risk' : 'gain';
    path = '<path d="M10 2.2l2 5.6 5.6 2-5.6 2-2 5.6-2-5.6-5.6-2 5.6-2z" fill="currentColor" opacity="0.25" stroke="currentColor" stroke-width="1.5" stroke-linejoin="round"/>';
  } else if (ops.has('heal') || ops.has('gain_max_hp') || label.includes('回复')) {
    tone = 'gain';
    path = '<path d="M10 3.5a6.5 6.5 0 1 0 6.5 6.5A6.5 6.5 0 0 0 10 3.5Zm0 3.2v6.6M6.7 10h6.6" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round"/>';
  } else if (ops.has('gold') || label.includes('星尘')) {
    tone = hasCost ? 'risk' : 'gain';
    path = '<circle cx="10" cy="10" r="6.8" fill="currentColor" opacity="0.2" stroke="currentColor" stroke-width="1.5"/><polygon points="10,5.5 11.3,8.5 14.5,8.8 12,11 12.8,14.2 10,12.5 7.2,14.2 8,11 5.5,8.8 8.7,8.5" fill="currentColor"/>';
  } else if (ops.has('fight') || label.includes('战斗')) {
    tone = 'risk';
    path = '<path d="M4.2 15.8L15.8 4.2M12.2 4.2h3.6v3.6M4.2 4.2l11.6 11.6" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/>';
  } else if (hasCost) {
    tone = 'risk';
    path = '<path d="M10 2.5C7 6.2 5.2 8.9 5.2 11.5a4.8 4.8 0 0 0 9.6 0c0-2.6-1.8-5.3-4.8-9Z" fill="currentColor" opacity="0.22" stroke="currentColor" stroke-width="1.6"/>';
  }
  return svg(`<svg viewBox="0 0 20 20" width="18" height="18" aria-hidden="true">${path}</svg>`, `ev-choice-ico is-${tone}`);
}

const EV_KEYWORD_RE = /(失去\s*\d+\s*点?最大生命|失去\s*\d+\s*点?生命|受到\s*\d+\s*点?伤害|加入[^，。；]*?(?:诅咒|迷惘|灼痕|锈蚀)[^，。；]*|-\d+[^，。；]*)|(获得[^，。；]+|换取[^，。；]+|回复[^，。；]+|升级[^，。；]+|移除[^，。；]+|\d+\s*星尘|稀有铭章|罕见铭章|铭章|稀有公共牌|罕见公共牌|占星符石)/g;

function renderEventChoiceLabel(label: string): DocumentFragment {
  const frag = document.createDocumentFragment();
  let last = 0;
  EV_KEYWORD_RE.lastIndex = 0;
  let m: RegExpExecArray | null;
  while ((m = EV_KEYWORD_RE.exec(label)) !== null) {
    if (m.index > last) {
      frag.appendChild(document.createTextNode(label.slice(last, m.index)));
    }
    const span = document.createElement('span');
    span.className = m[1] ? 'ev-kw-risk' : 'ev-kw-gain';
    span.textContent = m[0];
    frag.appendChild(span);
    last = m.index + m[0].length;
  }
  if (last < label.length) {
    frag.appendChild(document.createTextNode(label.slice(last)));
  }
  return frag;
}

function eventAmbientBackdrop(evId: string): HTMLElement {
  const img = h('img', {
    class: 'event-ambient-img',
    src: resolveEventArt(evId),
    alt: '',
    decoding: 'async',
    draggable: 'false',
  });
  img.addEventListener('error', () => {
    if (img.dataset.fallbackUsed) return;
    img.dataset.fallbackUsed = '1';
    img.setAttribute('src', MAJOR_ARCANA_ART_PATHS.major_02_priestess);
  });
  return h('div', { class: 'event-ambient-layer', 'aria-hidden': 'true' },
    img,
    h('div', { class: 'event-ambient-vignette' }),
  );
}

function renderEvent(): Child {
  const m = S.m!;
  const ev = db.events.find((e) => e.id === S.eventId)!;
  const kindName = { upright: '女祭司 · 正位', reversed: '女祭司 · 逆位', cameo: '答案之灵客串', main_only: '主命专属' }[ev.kind];
  const kindCls = `kind-${ev.kind.replace('_', '-')}`;
  if (S.eventDone) {
    return [eventAmbientBackdrop(ev.id), topbar(), h('div', { class: `event-theater ${kindCls} is-done` },
      h('div', { class: 'event-theater-backdrop', 'aria-hidden': 'true' }),
      h('div', { class: 'event-theater-art' }, eventArcanaFrame(ev.id, `${ev.name} 事件插画`)),
      h('div', { class: 'event-theater-copy' },
        h('div', { class: 'event-kind-tag' }, kindName),
        h('h2', { class: 'event-title' }, ev.name),
        h('blockquote', { class: 'event-quote-box' },
          h('p', { class: 'ev-text' }, S.eventDone.text),
        ),
        S.eventDone.log.length ? h('div', { class: 'event-result-logs' },
          S.eventDone.log.map((l) => h('div', { class: 'rw-note is-celestial' },
            useIcon('icon-celestial', 'rw-note-ico', 13, 13),
            h('span', {}, l)))) : null,
        forgedCardsShowcase(),
        h('div', { class: 'event-done-actions' },
          h('button', { type: 'button', class: 'btn primary lg', onclick: () => { sfx.playClick(); go('map'); } }, '继续旅程')),
      ),
    )];
  }
  return [eventAmbientBackdrop(ev.id), topbar(), h('div', { class: `event-theater ${kindCls}` },
    h('div', { class: 'event-theater-backdrop', 'aria-hidden': 'true' }),
    h('div', { class: 'event-theater-art' }, eventArcanaFrame(ev.id, `${ev.name} 事件插画`)),
    h('div', { class: 'event-theater-copy' },
      h('div', { class: 'event-kind-tag' }, kindName),
      h('h2', { class: 'event-title' }, ev.name),
      h('blockquote', { class: 'event-quote-box' },
        h('p', { class: 'ev-text' }, ev.text),
      ),
      h('div', { class: 'choice-col event-choices' }, ev.options.map((o) => {
        const labelEl = h('span', { class: 'ev-choice-label' });
        labelEl.appendChild(renderEventChoiceLabel(o.label));
        return h('button', {
          type: 'button',
          class: 'btn lg left event-choice-btn',
          disabled: !m.optionAvailable(o.outcomes),
          onclick: async () => {
            sfx.playClick();
            const res = m.applyOutcomes(o.outcomes);
            const log = [...res.log];
            await handlePending(res.pending, log);
            if (S.screen !== 'event') return;
            S.eventDone = { text: o.result_text, log };
            render();
          },
        }, eventChoiceIcon(o.outcomes, o.label), labelEl);
      })),
    ),
  )];
}

async function handlePending(pending: Pending[], log: string[]) {
  const m = S.m!;
  for (const p of pending) {
    if (p.type === 'remove') {
      const picked = await deckPick('移除 1 张牌', () => true, 1, false);
      for (const uid of picked) {
        log.push(`移除「${db.card(m.r.deck.find((d) => d.uid === uid)!.id).name}」`);
        m.removeCard(uid);
      }
    } else if (p.type === 'upgrade') {
      const picked = await deckPick(`升级 ${p.n} 张牌`, (d) => m.canUpgrade(d), p.n, false, upgradePreview);
      for (const uid of picked) {
        const dc = m.r.deck.find((d) => d.uid === uid);
        m.upgradeCard(uid);
        if (dc) {
          S.forgedCards.push({ id: dc.id, suit: dc.suit ?? null });
          S.forgedAnimatePending = true;
          log.push(`升级「${db.card(dc.id).name}」`);
        }
      }
      if (picked.length) sfx.playForge();
    } else if (p.type === 'fight') {
      startCombat(p.encounterId, db.encounterById.get(p.encounterId)?.tier ?? 'normal', false);
      return;
    }
  }
}

function renderTemperance(): Child {
  const m = S.m!;
  return [
    nodeSceneBackdrop('temperance', 'XIV 节制 · 双杯炼金廊全屏场景'),
    topbar(),
    h('div', { class: 'center-panel node-scene-panel' },
      h('h2', {}, 'XIV 节制 · 删改'),
      h('p', { class: 'dim' }, '圣水在双杯间流转调和。二选一：删除 1 张牌，或把 1 张牌改成另一种花色。'),
      S.nodeDone ? h('p', {}, '水面重新平静。') : h('div', { class: 'choice-col' },
        h('button', {
          type: 'button',
          class: 'btn lg', onclick: async () => {
            sfx.playClick();
            const picked = await deckPick('删除 1 张牌', () => true, 1);
            if (picked.length) { sfx.playPurify(); m.removeCard(picked[0]); S.nodeDone = true; render(); }
          },
        }, '删除 1 张牌'),
        h('button', {
          type: 'button',
          class: 'btn lg', onclick: async () => {
            sfx.playClick();
            const picked = await deckPick('选择要改花色的牌', (d) => !['status', 'curse'].includes(db.card(d.id).type), 1);
            if (!picked.length) return;
            const d = m.r.deck.find((x) => x.uid === picked[0])!;
            const cur = d.suit ?? db.card(d.id).suit;
            const suit = await new Promise<RealSuit | null>((resolve) => {
              const close = modal('改成哪种花色？', h('div', { class: 'suit-choice' }, SUITS.filter((s) => s !== cur).map((su) =>
                h('button', { type: 'button', class: `btn suit-btn suit-${su}`, onclick: () => { close(); resolve(su); } }, suitBadge(su), SUIT_NAME[su]))),
              [{ label: '取消', onClick: () => { close(); resolve(null); } }]);
            });
            if (suit) { d.suit = suit; sfx.playForge(); S.nodeDone = true; toast(`「${db.card(d.id).name}」改为${SUIT_NAME[suit]}`); render(); }
          },
        }, '把 1 张牌改成另一种花色')),
      S.nodeDone
        ? h('button', { type: 'button', class: 'btn primary', onclick: () => { sfx.playClick(); go('map'); } }, '继续')
        : h('button', { type: 'button', class: 'btn ghost', onclick: () => { sfx.playClick(); go('map'); } }, '什么都不做'),
    ),
  ];
}

function renderJudgment(): Child {
  const m = S.m!;
  return [
    nodeSceneBackdrop('judgment', 'XX 审判 · 钟楼锻造圣殿全屏场景'),
    topbar(),
    h('div', { class: 'center-panel node-scene-panel' },
      h('h2', {}, 'XX 审判 · 升级'),
      h('p', { class: 'dim' }, '号角响起，沉睡的牌纹苏醒。选择 2 张牌免费升级。'),
      S.nodeDone ? [h('p', {}, '号角声远去。'), forgedCardsShowcase()] : h('button', {
        type: 'button',
        class: 'btn lg primary', onclick: async () => {
          sfx.playClick();
          const picked = await deckPick('选择 2 张牌升级', (d) => m.canUpgrade(d), 2, true, upgradePreview);
          if (picked.length) {
            S.forgedCards = [];
            picked.forEach((u) => {
              const dc = m.r.deck.find((d) => d.uid === u);
              m.upgradeCard(u);
              if (dc) S.forgedCards.push({ id: dc.id, suit: dc.suit ?? null });
            });
            S.forgedAnimatePending = S.forgedCards.length > 0;
            sfx.playForge();
            S.nodeDone = true;
            render();
          }
        },
      }, '选择要升级的牌'),
      h('button', { type: 'button', class: `btn ${S.nodeDone ? 'primary' : 'ghost'}`, onclick: () => { sfx.playClick(); go('map'); } }, S.nodeDone ? '继续' : '离开'),
    ),
  ];
}

function renderSun(): Child {
  const sun = S.sun!;
  return [
    nodeSceneBackdrop('sun', 'XIX 太阳 · 黄金宝库全屏场景'),
    topbar(),
    h('div', { class: 'center-panel node-scene-panel' },
      h('h2', {}, 'XIX 太阳 · 宝箱'),
      h('p', { class: 'dim' }, '阳光照进铜匣。'),
      sun.relic ? relicCard(sun.relic) : h('p', {}, '铭章已全部收集'),
      h('div', { class: 'auto-gold-chip num' },
        hudIconImg(HUD_ICON_PATHS.stardust, 'hud-ico-img', 16),
        `+${sun.gold} 星尘已自动入账`),
      h('button', { type: 'button', class: 'btn primary', onclick: () => { sfx.playGold(); go('map'); } }, '继续'),
    ),
  ];
}

function renderHanged(): Child {
  const m = S.m!;
  const hpCost = Math.floor(m.r.hp * 0.15);
  return [
    nodeSceneBackdrop('hanged', 'XII 倒吊人 · 倒悬秘祭廊全屏场景'),
    topbar(),
    h('div', { class: 'center-panel node-scene-panel' },
      h('h2', {}, 'XII 倒吊人 · 献祭'),
      h('p', { class: 'dim' }, '倒悬提灯静静摇曳：换个角度，代价也是一种收获。'),
      S.nodeDone ? h('p', {}, '绳索轻轻摇晃。') : h('div', { class: 'choice-col' },
        h('button', {
          type: 'button',
          class: 'btn lg left', onclick: async () => {
            sfx.playClick();
            const opts: string[] = [];
            for (let i = 0; i < 3; i++) opts.push(m.randomPublic('rare', opts));
            m.sync();
            const picked = await pickMany('选择 1 张稀有公共牌', opts.map((id) => ({ key: id, el: cardView(id) })), 1, 1, { cancelable: true });
            if (!picked?.length) return;
            m.r.hp = Math.max(1, m.r.hp - hpCost);
            m.addCard(picked[0]);
            sfx.playGold();
            S.nodeDone = true;
            render();
          },
        }, `失去 ${hpCost} 点生命（当前 15%），换 1 张稀有公共牌`),
        h('button', {
          type: 'button',
          class: 'btn lg left', disabled: m.r.maxHp <= 9, onclick: () => {
            const id = m.randomRelic([['uncommon', 1]]);
            m.sync();
            m.r.maxHp -= 8;
            m.r.hp = Math.min(m.r.hp, m.r.maxHp);
            if (id) { m.addRelic(id); toast(`获得铭章「${db.relicById.get(id)!.name}」`); }
            sfx.playGold();
            S.nodeDone = true;
            render();
          },
        }, '失去 8 点最大生命，换 1 个罕见铭章'),
      ),
      h('button', { type: 'button', class: `btn ${S.nodeDone ? 'primary' : 'ghost'}`, onclick: () => { sfx.playClick(); go('map'); } }, S.nodeDone ? '继续' : '离开'),
    ),
  ];
}

function renderAltar(): Child {
  const m = S.m!;
  const altar = S.altar!;
  const items = altar.items;
  const freeUsed = !!altar.freeUsed;
  const unsold = items.filter((it) => !it.sold);
  const main = db.charById.get(m.r.mainId)!;

  const tradeBanner = !freeUsed && unsold.length > 0
    ? h('div', { class: 'altar-free-banner' },
        h('div', { class: 'altar-free-head' }, '教皇秘传交易 · 以牌易牌（每次星坛可使用 1 次）'),
        h('p', { class: 'dim small' }, '交出牌组中 1 张已有卡牌，免费换取坛上指定的 1 张角色牌；其余角色牌可用星尘购买。'),
        h('div', { class: 'row' },
          h('button', {
            type: 'button',
            class: 'btn primary',
            disabled: m.r.deck.length <= 1,
            title: m.r.deck.length <= 1 ? '牌组至少保留 1 张牌' : '交出 1 张已有牌，免费换取星坛中的指定角色牌',
            onclick: async () => {
              sfx.playClick();
              const remPicked = await deckPick('以牌易牌（第 1 步）：选择要交出的 1 张牌', () => true, 1, true);
              if (!remPicked.length) return;
              const takePicked = await pickMany(
                '以牌易牌（第 2 步）：选择要免费换取的角色牌',
                unsold.map((it) => ({ key: it.id, el: cardView(it.id) })),
                1,
                1,
                { cancelable: true, confirmLabel: '确认换取' },
              );
              if (!takePicked?.length) return;
              const remCard = m.r.deck.find((d) => d.uid === remPicked[0]);
              const target = items.find((it) => it.id === takePicked[0] && !it.sold);
              if (!remCard || !target) return;
              const remName = db.card(remCard.id).name;
              m.removeCard(remPicked[0]);
              m.addCard(target.id);
              target.sold = true;
              altar.freeUsed = true;
              sfx.playForge();
              toast(`以「${remName}」换得「${db.card(target.id).name}」`);
              render();
            },
          }, '以牌易牌（交 1 张牌换 1 张）'),
          h('button', {
            type: 'button',
            class: 'btn ghost',
            onclick: () => { sfx.playClick(); showDeck(); },
          }, hudIconImg(HUD_ICON_PATHS.deck_back, 'hud-ico-img', 15), `查看当前牌组 (${m.r.deck.length})`),
        ),
      )
    : h('div', { class: 'altar-free-used dim small' },
        unsold.length === 0 ? '星坛上的角色牌已全部请出。' : '本次星坛以牌易牌已使用（剩余角色牌仍可用星尘购买）。');

  return [
    nodeSceneBackdrop('altar', 'V 教皇 · 星象大殿星坛全屏场景'),
    topbar(),
    h('div', { class: 'center-panel wide node-scene-panel' },
      h('h2', {}, 'V 教皇 · 星坛'),
      h('p', { class: 'dim' }, `星坛上陈列着 ${main.name} 的角色牌（你还没有的）。${m.allowCharRare() ? '' : '稀有角色牌第 2 幕 Boss 后才会出现。'}`),
      tradeBanner,
      items.length ? h('div', { class: 'rw-cards altar-cards' }, items.map((it) => h('div', { class: `shop-item${it.sold ? ' sold' : ''}` }, cardView(it.id),
        h('button', {
          type: 'button',
          class: 'btn sm', disabled: it.sold || m.r.gold < it.price, onclick: () => {
            if (m.r.gold < it.price) {
              sfx.playError();
              return toast('星尘不足');
            }
            m.r.gold -= it.price;
            m.addCard(it.id);
            it.sold = true;
            sfx.playGold();
            toast(`购入「${db.card(it.id).name}」`);
            render();
          },
        }, it.sold ? '已请出' : `购买 · ${it.price} 星尘`)))) : h('p', {}, '星坛上空空如也。'),
      h('button', { type: 'button', class: 'btn primary lg', onclick: () => { sfx.playClick(); go('map'); } }, '离开星坛'),
    ),
  ];
}

function renderCompanion(): Child {
  const m = S.m!;
  const main = db.charById.get(m.r.mainId)!;
  const healPct = m.r.ascension >= 9 ? 25 : 50;
  return [
    topbar(),
    h('div', { class: 'companion-screen-mist', 'aria-hidden': 'true' }),
    h('div', { class: 'select-wrap companion-stage-wrap' },
      h('div', { class: 'companion-header' },
        h('h2', {}, `第 ${m.r.act + 1} 幕开场 · 选择伴星`),
        h('p', { class: 'dim' }, `从剩余答案之灵中迎请 1 位伴星立于主命身侧（换幕回复 ${healPct}% 已损失生命；伴星只提供副命被动，不加入牌组）。`),
      ),
      h('div', { class: 'char-row companion-hero-grid' }, S.companionOffer.map((id) => {
        const ch = db.charById.get(id)!;
        const res = main.suit === ch.suit;
        const romanGlyph = ch.arcana.split(/\s+/)[0] || '0';
        const passiveTitle = ch.companion_passive.name ? `副命被动 · ${ch.companion_passive.name}` : '副命被动';
        const passiveBody = res ? ch.resonance_upgrade.text : ch.companion_passive.text;
        return h('article', { class: `char-col companion-hero-col suit-${ch.suit}` },
          h('div', { class: 'companion-hero-stage' },
            h('div', { class: 'companion-hero-watermark', 'aria-hidden': 'true' }, romanGlyph),
            h('div', { class: 'companion-hero-glow', 'aria-hidden': 'true' }),
            h('div', { class: 'companion-hero-pedestal', 'aria-hidden': 'true' }),
            h('img', {
              class: 'companion-breakout-art',
              src: resolveCharCutoutArt(id),
              alt: `${ch.name} · ${ch.arcana} 伴星立绘`,
              width: 448,
              height: 600,
              decoding: 'sync',
              fetchpriority: 'high',
              draggable: 'false',
            }),
          ),
          h('div', { class: 'companion-info-card' },
            h('div', { class: 'companion-head-row' },
              suitBadge(ch.suit, 'lg'),
              h('div', { class: 'companion-head-titles' },
                h('h3', { class: 'companion-name' }, ch.name),
                h('div', { class: 'companion-arcana' }, `${ch.arcana} · ${SUIT_NAME[ch.suit]}（${SUIT_ELEMENT[ch.suit]}）`),
              ),
              h('span', { class: `companion-reso-tag ${res ? 'same' : 'diff'}` },
                res ? '同色共鸣' : `${SUIT_NAME[ch.suit]}破印 -1`),
            ),
            h('div', { class: 'companion-passive-box' },
              h('b', {}, passiveTitle),
              h('p', {}, passiveBody),
            ),
            h('div', { class: `companion-reso-note ${res ? 'same' : 'diff'}` },
              res ? `与主命 ${main.name} 同为${SUIT_NAME[ch.suit]}：副命被动已强化` : `异花色协律：${SUIT_NAME[ch.suit]}元素敌人的净化需求 -1`),
            h('button', {
              type: 'button',
              class: 'btn primary lg companion-confirm-btn',
              onclick: () => { sfx.playPurify(); m.addCompanion(id); m.advanceAct(); go('map'); },
            }, `与 ${ch.name} 结为伴星`),
          ),
        );
      })),
    ),
  ];
}

function endRun(kind: 'true' | 'normal' | 'dead') {
  const m = S.m!;
  m.r.ending = kind;
  localStorage.removeItem(LS_SAVE);
  if (kind !== 'dead') {
    const cur = Number(localStorage.getItem(LS_ASC) ?? 0);
    if (m.r.ascension >= cur && m.r.ascension < 10) localStorage.setItem(LS_ASC, String(m.r.ascension + 1));
  }
  S.combat = null;
  go('ending');
}

function renderEnding(): Child {
  const m = S.m!;
  const k = m.r.ending;
  const main = db.charById.get(m.r.mainId)!;
  const title = k === 'true' ? '真结局 · 愚者回到 0' : k === 'normal' ? '普通结局 · 旅程停在终点前' : '旅程中断';
  const text = k === 'true'
    ? '你在逆位世界循环的第二圈里把它翻回了正位。差的最后一步终于走完，空白的愚者牌回到 0，新的旅程从这里开始。'
    : k === 'normal'
      ? '逆位世界倒下了，却仍停在「差最后一步」。也许下一次，在它的第二阶段完成净化，才能让旅程真正圆满。'
      : `你倒在了第 ${m.r.act} 幕第 ${m.node(m.r.currentNodeId)?.floor ?? 0} 层。肉鸽的重开也是旅程的一部分。`;
  return h('div', { class: 'center-panel' },
    h('h2', {}, title),
    nodeArcanaFrame(k === 'true' ? MAJOR_ARCANA_ART_PATHS.major_00_fool : MAJOR_ARCANA_ART_PATHS.major_21_world, '大阿卡纳结局插画'),
    h('p', { class: 'ev-text' }, text),
    h('div', { class: 'rw-note' }, `主命：${main.name} ｜ 伴星：${m.r.companions.map((c) => db.charById.get(c.id)!.name).join('、') || '无'} ｜ 逆位等级 ${m.r.ascension}`),
    h('div', { class: 'rw-note' }, `牌组 ${m.r.deck.length} 张 ｜ 铭章 ${m.r.relics.length} 个 ｜ 击败 Boss ${m.r.bossesBeaten} 个`),
    h('div', { class: 'rw-note' }, `获得传说牌：${m.r.legendsDropped.map((id) => db.card(id).name).join('、') || '无'}`),
    k !== 'dead' && m.r.ascension < 10 ? h('div', { class: 'rw-note' }, `已解锁逆位等级 ${m.r.ascension + 1}`) : null,
    h('div', { class: 'row' },
      h('button', { type: 'button', class: 'btn', onclick: () => { sfx.playClick(); showDeck(); } }, '查看最终牌组'),
      h('button', { type: 'button', class: 'btn primary', onclick: () => { sfx.playClick(); S.m = null; go('title'); } }, '回到标题')),
  );
}

void RARITY_NAME;
