// 内容数据库：全部内容来自 ../../data/*.json，代码中不写死任何卡牌
import cardsPublicRaw from '../../../data/cards_public.json';
import cardsMiscRaw from '../../../data/cards_misc.json';
import enemiesRaw from '../../../data/enemies.json';
import eventsRaw from '../../../data/events.json';
import relicsRaw from '../../../data/relics.json';
import runesRaw from '../../../data/runes.json';
import chatgpt from '../../../data/characters/chatgpt.json';
import claude from '../../../data/characters/claude.json';
import deepseek from '../../../data/characters/deepseek.json';
import gemini from '../../../data/characters/gemini.json';
import glm from '../../../data/characters/glm.json';
import grok from '../../../data/characters/grok.json';
import kimi from '../../../data/characters/kimi.json';
import qwen from '../../../data/characters/qwen.json';
import type {
  CardDef, CharacterDef, EncounterDef, EnemyDef, EventDef, RelicDef, RuneDef, Effect, Suit,
} from './types';

export interface ResolvedCard {
  id: string;
  name: string;
  def: CardDef;
  up: boolean;
  cost: number;
  text: string;
  effects: Effect[];
  keywords: string[];
  suit: Suit;
  type: CardDef['type'];
}

export class ContentDB {
  cards = new Map<string, CardDef>();
  characters: CharacterDef[] = [];
  charById = new Map<string, CharacterDef>();
  enemies = new Map<string, EnemyDef>();
  encounters: EncounterDef[] = [];
  encounterById = new Map<string, EncounterDef>();
  relics: RelicDef[] = [];
  relicById = new Map<string, RelicDef>();
  runes: RuneDef[] = [];
  runeById = new Map<string, RuneDef>();
  events: EventDef[] = [];
  /** 所有原始数据（validate 用） */
  raw: Record<string, unknown>;

  constructor() {
    const pub = cardsPublicRaw as unknown as CardDef[];
    const misc = cardsMiscRaw as unknown as CardDef[];
    const chars = [chatgpt, claude, deepseek, gemini, glm, grok, kimi, qwen] as unknown as CharacterDef[];
    for (const c of [...pub, ...misc]) this.cards.set(c.id, c);
    // 角色顺序按规范枚举
    const order = ['gemini', 'glm', 'kimi', 'deepseek', 'chatgpt', 'claude', 'grok', 'qwen'];
    this.characters = order.map((id) => chars.find((c) => c.id === id)!).filter(Boolean);
    for (const ch of this.characters) {
      this.charById.set(ch.id, ch);
      for (const c of ch.cards) {
        if (!c.owner) c.owner = ch.id;
        this.cards.set(c.id, c);
      }
    }
    const e = enemiesRaw as unknown as { acts: Record<string, { enemies: EnemyDef[]; encounters: EncounterDef[] }> };
    for (const act of Object.values(e.acts)) {
      for (const en of act.enemies) this.enemies.set(en.id, en);
      for (const enc of act.encounters) {
        this.encounters.push(enc);
        this.encounterById.set(enc.id, enc);
      }
    }
    this.relics = relicsRaw as unknown as RelicDef[];
    for (const r of this.relics) this.relicById.set(r.id, r);
    this.runes = runesRaw as unknown as RuneDef[];
    for (const r of this.runes) this.runeById.set(r.id, r);
    this.events = eventsRaw as unknown as EventDef[];
    this.raw = {
      'cards_public.json': pub, 'cards_misc.json': misc, 'enemies.json': e, 'events.json': this.events,
      'relics.json': this.relics, 'runes.json': this.runes,
      ...Object.fromEntries(this.characters.map((c) => [`characters/${c.id}.json`, c])),
    };
  }

  card(id: string): CardDef {
    const c = this.cards.get(id);
    if (!c) throw new Error(`未知卡牌 ${id}`);
    return c;
  }

  private rcache = new Map<string, ResolvedCard>();
  resolve(id: string, up: boolean, suitOverride?: Suit | null): ResolvedCard {
    const key = `${id}|${up ? 1 : 0}|${suitOverride ?? ''}`;
    let r = this.rcache.get(key);
    if (!r) {
      r = this.resolveRaw(id, up, suitOverride);
      this.rcache.set(key, r);
    }
    return r;
  }

  private resolveRaw(id: string, up: boolean, suitOverride?: Suit | null): ResolvedCard {
    const def = this.card(id);
    const u = up && def.upgrade ? def.upgrade : null;
    return {
      id,
      def,
      up: !!u,
      name: def.name + (u ? '+' : ''),
      cost: u ? u.cost : def.cost,
      text: u ? u.text : def.text,
      effects: u ? u.effects : def.effects,
      keywords: u ? u.keywords ?? def.keywords : def.keywords,
      suit: suitOverride ?? def.suit,
      type: def.type,
    };
  }

  publicCards(rarity?: string): CardDef[] {
    return [...this.cards.values()].filter((c) => c.pool === 'public' && (!rarity || c.rarity === rarity));
  }

  characterPool(charId: string, allowRare: boolean): CardDef[] {
    const ch = this.charById.get(charId);
    if (!ch) return [];
    return ch.cards.filter((c) => c.rarity !== 'basic' && (allowRare || c.rarity !== 'rare'));
  }

  encountersFor(act: number, tier: string, pool?: string): EncounterDef[] {
    return this.encounters.filter((e) => e.act === act && e.tier === tier && (!pool || e.pool === pool));
  }
}

let _db: ContentDB | null = null;
export function getDB(): ContentDB {
  if (!_db) _db = new ContentDB();
  return _db;
}

export const SUIT_NAME: Record<Suit, string> = { sword: '宝剑', cup: '圣杯', wand: '权杖', coin: '星币', none: '无花色' };
export const SUIT_ELEMENT: Record<Suit, string> = { sword: '风', cup: '水', wand: '火', coin: '土', none: '—' };
export const TYPE_NAME: Record<string, string> = { attack: '攻击', skill: '技能', power: '能力', status: '状态', curse: '诅咒' };
export const RARITY_NAME: Record<string, string> = {
  basic: '基础', common: '普通', uncommon: '罕见', rare: '稀有', legend: '传说', special: '特殊', shop: '商店', boss: 'Boss',
};
export const STATUS_NAME: Record<string, string> = {
  vulnerable: '易伤', weak: '虚弱', frail: '脆弱', sharpness: '锋锐', resolve: '坚毅', mark: '印记', tide: '潮汐',
};
