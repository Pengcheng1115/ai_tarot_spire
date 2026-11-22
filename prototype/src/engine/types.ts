// 数据类型：与 data/*.json 及《内容生成规范》对应
export type Suit = 'sword' | 'cup' | 'wand' | 'coin' | 'none';
export const SUITS: Exclude<Suit, 'none'>[] = ['sword', 'cup', 'wand', 'coin'];
export type RealSuit = Exclude<Suit, 'none'>;
export type CardType = 'attack' | 'skill' | 'power' | 'status' | 'curse';
export type Rarity = 'basic' | 'common' | 'uncommon' | 'rare' | 'legend' | 'special';

export interface Effect {
  op: string;
  [k: string]: any;
}

export interface CardUpgrade {
  cost: number;
  text: string;
  effects: Effect[];
  keywords: string[];
}

export interface CardDef {
  id: string;
  name: string;
  pool: 'basic' | 'public' | 'character' | 'legend' | 'status' | 'curse' | 'token';
  owner: string | null;
  suit: Suit;
  rank: string;
  axis: string;
  rarity: Rarity;
  type: CardType;
  cost: number;
  keywords: string[];
  text: string;
  effects: Effect[];
  upgrade: CardUpgrade | null;
  art_hint?: string;
  notes?: string;
}

export interface Passive {
  name?: string;
  text: string;
  effects: Effect[];
  special?: string | null;
}

export interface CharacterDef {
  id: string;
  name: string;
  arcana: string;
  suit: RealSuit;
  axis: string;
  look: string;
  main_passive: Passive;
  companion_passive: Passive;
  resonance_upgrade: Passive;
  archetypes: Record<string, string>;
  cards: CardDef[];
}

export interface EnemyMove {
  id: string;
  name: string;
  intent: 'attack' | 'block' | 'buff' | 'debuff' | 'add_card' | 'unknown';
  effects: Effect[];
  weight: number;
}

export interface EnemyDef {
  id: string;
  name: string;
  act: number;
  tier: 'normal' | 'elite' | 'boss';
  suit: RealSuit;
  hp: [number, number];
  purify_need: number;
  pattern: 'sequence' | 'weighted';
  moves: EnemyMove[];
  special: { id: string | null; text: string };
  reversed_meaning: string;
  purify_reward: string | null;
}

export interface EncounterDef {
  id: string;
  name: string;
  act: number;
  tier: 'normal' | 'elite' | 'boss';
  pool: string;
  enemies: string[];
  weight: number;
  notes?: string;
}

export interface RelicDef {
  id: string;
  name: string;
  rarity: 'common' | 'uncommon' | 'rare' | 'shop' | 'boss';
  shape: string;
  text: string;
  effects: Effect[];
  special: string | null;
}

export interface RuneDef {
  id: string;
  name: string;
  text: string;
  target: 'none' | 'enemy';
  effects: Effect[];
  special: string | null;
  notes?: string;
}

export interface EventOption {
  label: string;
  result_text: string;
  outcomes: Effect[];
}

export interface EventDef {
  id: string;
  name: string;
  act: number[];
  kind: 'upright' | 'reversed' | 'cameo' | 'main_only';
  cameo: string | null;
  main_only: string | null;
  text: string;
  options: EventOption[];
}
