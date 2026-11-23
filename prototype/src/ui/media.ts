// UI 层世界/角色补充视觉资产路径与淡入/智能预加载工具（保持 engine/ 零修改）
import {
  ARENA_BG_PATHS,
  HUD_ICON_PATHS,
  MAP_BG_PATH,
  PLAYER_FOOL_ART,
  SHOP_BG_PATH,
  resolveCharCutoutArt,
} from '../engine/asset_registry';
import { resolveCardArt, resolveEnemyArt } from '../engine/card_art_registry';
import type { ContentDB } from '../engine/content';
import type { RunManager } from '../engine/run';

export const NODE_SCENE_BG_PATHS = {
  campfire: './assets/arenas/node_campfire.webp',
  sun: './assets/arenas/node_sun.webp',
  temperance: './assets/arenas/node_temperance.webp',
  judgment: './assets/arenas/node_judgment.webp',
  hanged: './assets/arenas/node_hanged.webp',
  altar: './assets/arenas/node_altar.webp',
} as const;

export function resolveCharAvatarArt(id: string): string {
  return `./assets/chars_avatar/${id}.webp`;
}

export function resolveCharPortraitWebp(id: string): string {
  return `./assets/chars/${id}.webp`;
}

const preloaded = new Map<string, Promise<void>>();
const preloadRefs = new Map<string, HTMLImageElement>();
const loadedUrls = new Set<string>();
const preloadedActs = new Set<number>();
let waveEpoch = 0;
let titlePreloadPromise: Promise<void> | null = null;

function markUrlLoaded(rawUrl: string, resolvedUrl?: string) {
  if (rawUrl) loadedUrls.add(rawUrl);
  if (resolvedUrl) loadedUrls.add(resolvedUrl);
}

function preloadUrl(url: string, high = true): Promise<void> {
  if (!url) return Promise.resolve();
  const existing = preloaded.get(url);
  if (existing) return existing;

  const job = new Promise<void>((resolve) => {
    const img = new Image();
    img.decoding = 'async';
    if ('fetchPriority' in img) {
      (img as HTMLImageElement & { fetchPriority?: string }).fetchPriority = high ? 'high' : 'low';
    }
    preloadRefs.set(url, img);
    const done = (ok = false) => {
      if (ok || (img.complete && img.naturalWidth > 0)) {
        markUrlLoaded(url, img.src);
      }
      resolve();
    };
    img.addEventListener('load', () => {
      markUrlLoaded(url, img.src);
      if (typeof img.decode === 'function') {
        img.decode().catch(() => {}).finally(() => done(true));
      } else {
        done(true);
      }
    }, { once: true });
    img.addEventListener('error', () => done(false), { once: true });
    img.src = url;
    if (img.complete && img.naturalWidth > 0) {
      done(true);
    }
  });
  preloaded.set(url, job);
  return job;
}

export function preloadUrls(urls: Iterable<string>, high = true, concurrency = 4, epochGuard?: number): Promise<void> {
  if (epochGuard !== undefined && epochGuard !== waveEpoch) return Promise.resolve();
  const queue: string[] = [];
  const seen = new Set<string>();
  for (const url of urls) {
    if (url && !seen.has(url) && !preloaded.has(url)) {
      seen.add(url);
      queue.push(url);
    }
  }
  if (!queue.length) return Promise.resolve();

  let cursor = 0;
  const workerCount = Math.min(Math.max(1, concurrency), queue.length);
  const workers = Array.from({ length: workerCount }, async () => {
    while (cursor < queue.length) {
      if (epochGuard !== undefined && epochGuard !== waveEpoch) return;
      const nextUrl = queue[cursor++];
      await preloadUrl(nextUrl, high);
    }
  });
  return Promise.all(workers).then(() => undefined);
}

function collectEncounterEnemies(db: ContentDB, act: number, tier: 'normal' | 'elite' | 'boss'): string[] {
  const urls: string[] = [];
  for (const enc of db.encountersFor(act, tier)) {
    for (const enemyId of enc.enemies) {
      urls.push(resolveEnemyArt(enemyId));
    }
  }
  return urls;
}

export function preloadTitleAndSelect(db: ContentDB): Promise<void> {
  if (titlePreloadPromise) return titlePreloadPromise;
  const myEpoch = ++waveEpoch;
  const wave1 = [
    ARENA_BG_PATHS[1],
    PLAYER_FOOL_ART,
    ...Object.values(HUD_ICON_PATHS),
    ...['basic_sword_strike', 'basic_cup_guard', 'basic_wand_strike', 'basic_coin_guard']
      .filter((id) => db.cards.has(id))
      .map((id) => resolveCardArt(id, null).src),
    MAP_BG_PATH,
    ...collectEncounterEnemies(db, 1, 'normal'),
  ];

  const charPreloads = db.characters.flatMap((c) => [
    resolveCharAvatarArt(c.id),
    resolveCharCutoutArt(c.id),
  ]);

  titlePreloadPromise = preloadUrls(wave1, true, 6, myEpoch).then(() => {
    void preloadUrls(charPreloads, false, 4, myEpoch);
  });
  return titlePreloadPromise;
}

export function preloadActAssets(db: ContentDB, act: number): Promise<void> {
  if (preloadedActs.has(act)) return Promise.resolve();
  preloadedActs.add(act);
  const myEpoch = waveEpoch;

  const wave1 = [ARENA_BG_PATHS[act], PLAYER_FOOL_ART, MAP_BG_PATH];
  const wave2 = [
    ...collectEncounterEnemies(db, act, 'elite'),
    ...collectEncounterEnemies(db, act, 'boss'),
  ];
  return preloadUrls(wave1, true, 3, myEpoch).then(() => preloadUrls(wave2, false, 2, myEpoch));
}

export function preloadMapNextLayer(db: ContentDB, m: RunManager): Promise<void> {
  const myEpoch = ++waveEpoch;
  const act = m.r.act;
  const avail = m.availableNodes();
  const deckCards = [...new Set(m.r.deck.map((dc) => {
    const def = db.cards.get(dc.id);
    return resolveCardArt(dc.id, def?.owner ?? null).src;
  }))];
  const nextUrls: string[] = [
    ARENA_BG_PATHS[act],
    PLAYER_FOOL_ART,
    ...Object.values(HUD_ICON_PATHS),
    ...deckCards,
  ];

  const takenChars = new Set([m.r.mainId, ...m.r.companions.map((c) => c.id)]);
  const unrecruitedCutouts = db.characters
    .filter((c) => !takenChars.has(c.id))
    .map((c) => resolveCharCutoutArt(c.id));

  let queuedNormal = false;
  let queuedElite = false;
  let queuedBoss = false;
  for (const node of avail) {
    if ((node.type === 'fight' || node.type === 'mystery') && !queuedNormal) {
      queuedNormal = true;
      nextUrls.push(...collectEncounterEnemies(db, act, 'normal'));
    } else if (node.type === 'elite' && !queuedElite) {
      queuedElite = true;
      nextUrls.push(...collectEncounterEnemies(db, act, 'elite'));
    } else if (node.type === 'boss' && !queuedBoss) {
      queuedBoss = true;
      nextUrls.push(...collectEncounterEnemies(db, act, 'boss'), ...unrecruitedCutouts);
    } else if (node.type === 'shop') {
      nextUrls.push(SHOP_BG_PATH);
    } else if (node.type in NODE_SCENE_BG_PATHS) {
      nextUrls.push(NODE_SCENE_BG_PATHS[node.type as keyof typeof NODE_SCENE_BG_PATHS]);
    }
  }

  const wave2 = [
    ...unrecruitedCutouts,
    ...collectEncounterEnemies(db, act, 'elite'),
    ...collectEncounterEnemies(db, act, 'boss'),
  ];
  const wave3 = [...Object.values(NODE_SCENE_BG_PATHS), SHOP_BG_PATH];

  const w1 = preloadUrls(nextUrls, true, 6, myEpoch);
  w1.then(() => preloadUrls(wave2, false, 3, myEpoch))
    .then(() => preloadUrls(wave3, false, 2, myEpoch));
  return w1;
}

export function enhanceImageFadeIn(container: ParentNode): void {
  const imgs = container.querySelectorAll('img');
  imgs.forEach((img) => {
    const rawSrc = img.getAttribute('src') || '';
    if ((img.complete && img.naturalWidth > 0) || loadedUrls.has(rawSrc) || loadedUrls.has(img.src)) {
      markUrlLoaded(rawSrc, img.src);
      img.classList.remove('img-fade-pending');
      return;
    }
    img.classList.add('img-fade-ready', 'img-fade-pending');
    const reveal = () => {
      if (img.complete && img.naturalWidth > 0) {
        markUrlLoaded(rawSrc, img.src);
      }
      img.classList.remove('img-fade-pending');
    };
    img.addEventListener('load', reveal, { once: true });
    img.addEventListener('error', reveal, { once: true });
    queueMicrotask(() => {
      if (img.complete && img.naturalWidth > 0) {
        reveal();
      }
    });
  });
}
