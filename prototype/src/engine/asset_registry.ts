// 世界美术资产注册表：战场背景、商店背景、主角愚者与星魂透明立绘、HUD/状态图标、星图与节点图标、命运翻牌、40 铭章、20 占星符石、32 事件插画
// 所有路径均指向 prototype/public/assets/ 下的正式 WebP 资产

export const ARENA_BG_PATHS: Record<number, string> = {
  1: './assets/arenas/act1_arena.webp',
  2: './assets/arenas/act2_arena.webp',
  3: './assets/arenas/act3_arena.webp',
};

export const SHOP_BG_PATH = './assets/arenas/shop_bg.webp';

export const PLAYER_FOOL_ART = './assets/player/fool_idle.webp';

export const MAP_BG_PATH = './assets/map/star_chart_bg.webp';

export const FATE_CARD_PATHS = {
  back: './assets/map/fate_card_back.webp',
  front: './assets/map/fate_card_front.webp',
} as const;

export const MAP_NODE_ICON_PATHS: Record<string, string> = {
  fight: './assets/map/node_fight.webp',
  elite: './assets/map/node_elite.webp',
  boss_1: './assets/map/node_boss_1.webp',
  boss_2: './assets/map/node_boss_2.webp',
  boss_3: './assets/map/node_boss_3.webp',
  mystery: './assets/map/node_mystery.webp',
  campfire: './assets/map/node_campfire.webp',
  shop: './assets/map/node_shop.webp',
  sun: './assets/map/node_sun.webp',
  temperance: './assets/map/node_temperance.webp',
  judgment: './assets/map/node_judgment.webp',
  hanged: './assets/map/node_hanged.webp',
  altar: './assets/map/node_altar.webp',
};

export const STATUS_ICON_PATHS: Record<string, string> = {
  vulnerable: './assets/hud/status_vulnerable.webp',
  weak: './assets/hud/status_weak.webp',
  frail: './assets/hud/status_frail.webp',
  sharpness: './assets/hud/status_sharpness.webp',
  resolve: './assets/hud/status_resolve.webp',
  mark: './assets/hud/status_mark.webp',
  tide: './assets/hud/status_tide.webp',
};

export const HUD_ICON_PATHS = {
  hp_heart: './assets/hud/hud_hp_heart.webp',
  stardust: './assets/hud/hud_stardust.webp',
  shield: './assets/hud/hud_shield.webp',
  deck_back: './assets/hud/hud_deck_back.webp',
  energy_core: './assets/hud/hud_energy_core.webp',
  fool_token: './assets/hud/hud_fool_token.webp',
  empty_companion_seal: './assets/hud/hud_empty_companion_seal.webp',
} as const;

export function resolveCharCutoutArt(id: string): string {
  return `./assets/chars_cutout/${id}.webp`;
}

export function resolveRelicArt(id: string): string {
  return `./assets/relics/${id}.webp`;
}

export function resolveRuneArt(id: string): string {
  return `./assets/runes/${id}.webp`;
}

export function resolveEventArt(id: string): string {
  return `./assets/events/${id}.webp`;
}
