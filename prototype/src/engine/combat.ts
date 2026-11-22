// 战斗引擎：规则书第 2、4 节 + 内容生成规范 DSL 全部 op / 条件 / 缩放 / 触发器
// 设计要点：所有可变状态都在 this.s（纯 JSON），便于克隆做机器人前瞻；
// 需要玩家选择的地方用 generator yield 出 Choice，界面与机器人各自驱动。
import type { ContentDB, ResolvedCard } from './content';
import { SUIT_NAME, STATUS_NAME } from './content';
import { getActLaw, getNodeAffix } from './celestial';
import { Rng } from './rng';
import type { CardDef, Effect, EnemyDef, RealSuit, Suit } from './types';
import { SUITS } from './types';

export type CombatEvent =
  | { kind: 'turn_banner'; side: 'player' | 'enemy'; turn: number; subtitle?: string }
  | { kind: 'draw_card'; uid: number; id: string }
  | { kind: 'card_play'; uid: number; id: string; name: string; suit: Suit; cardType: CardDef['type']; rarity: CardDef['rarity']; owner?: string | null; targetUid?: number; targetEnemyUid?: number; exhaust?: boolean; isSpecialHolo: boolean; dest: 'discard' | 'exhaust' | 'power' }
  | { kind: 'enemy_hit'; enemyUid: number; dmg: number; blocked: number; killed: boolean; suit?: Suit; tag?: 'verdict' | 'tide' | 'tower'; aoe?: boolean; hitIndex?: number; hitCount?: number }
  | { kind: 'enemy_purify'; enemyUid: number; enemyName: string; suit: RealSuit }
  | { kind: 'enemy_block'; enemyUid: number; amount: number }
  | { kind: 'enemy_act'; enemyUid: number; enemyName: string; intent: string; moveName: string; dmg: number; hits: number; block: number }
  | { kind: 'player_block'; amount: number }
  | { kind: 'player_hit'; dmg: number; blocked: number; hpLost: number }
  | { kind: 'player_heal'; amount: number }
  | { kind: 'chain_up'; suit: RealSuit; count: number; bonus: number }
  | { kind: 'celestial_trigger'; title: string; detail: string }
  | { kind: 'reshuffle'; count: number }
  | { kind: 'relic_trigger'; relicId: string; relicName: string; detail?: string }
  | { kind: 'status_apply'; target: 'player' | 'enemy'; enemyUid?: number; status: string; amount: number };

export type StatusKey = 'vulnerable' | 'weak' | 'frail' | 'sharpness' | 'resolve' | 'mark' | 'tide';
export type Statuses = Record<StatusKey, number>;
const emptyStatuses = (): Statuses => ({ vulnerable: 0, weak: 0, frail: 0, sharpness: 0, resolve: 0, mark: 0, tide: 0 });

export interface CardInst {
  uid: number;
  id: string;
  up: boolean;
  /** 蓄势成长次数（本场） */
  charge: number;
  /** 节制节点改过的花色 */
  suit?: Suit | null;
}

export interface Intent {
  moveIdx: number;
  hits?: number;
  forbid?: RealSuit | 'most_played' | null;
}

export interface EnemyState {
  uid: number;
  defId: string;
  name: string;
  tier: 'normal' | 'elite' | 'boss';
  suit: RealSuit;
  hp: number;
  maxHp: number;
  block: number;
  st: Statuses;
  progress: number;
  purifiedTurn: boolean; // 本回合已净化（意图数值降低 35%）
  purifiedPhase: boolean; // 本阶段已净化
  purifiedEver: boolean;
  purifiedLatePhase: boolean; // 世界：第 2 阶段起净化过
  phase: number;
  alive: boolean;
  seqIdx: number;
  history: number[];
  intent: Intent | null;
  layers: number;
  reviveUsed: boolean;
  zeroAttack: boolean;
  courtFlag: boolean;
  towerCollapsed: boolean;
  lastForbid: RealSuit | null;
  killedTurn: number;
}

export interface PowerInst {
  uid: number;
  id: string;
  up: boolean;
}

export interface CombatState {
  rng: number;
  turn: number;
  uidSeq: number;
  player: { hp: number; maxHp: number; block: number; energy: number; st: Statuses };
  draw: CardInst[];
  hand: CardInst[];
  discard: CardInst[];
  exhaust: CardInst[];
  powers: PowerInst[];
  enemies: EnemyState[];
  runes: (string | null)[];
  chainSuit: RealSuit | null;
  chainCount: number;
  bridgeUsed: boolean;
  cardsPlayedTurn: number;
  suitsPlayedTurn: Record<string, number>;
  powersPlayed: number;
  hpLostTurn: number;
  purifiedTurn: boolean;
  hookUses: Record<string, number>;
  chargeTotal: number;
  totalCardsPlayed: number;
  forbid: RealSuit | null;
  forbidNext: RealSuit | null;
  forbidSourceUid: number | null;
  doubleNext: boolean;
  handSuit: RealSuit | null;
  firstCardPlayed: boolean;
  celestialSuit: RealSuit | null;
  tideSurgeDrawnTurn: boolean;
  prismEchoUsedTurn: boolean;
  towerPurifyRewardedTurn: boolean;
  purifiesInCombat: number;
  goldGained: number;
  over: null | 'win' | 'lose';
  log: string[];
  flash: string[]; // 本步触发的铭章/被动 id（界面闪光用）
  damageDealt: number;
}

export interface CombatContext {
  mainId: string;
  companions: { id: string; resonance: boolean }[];
  relics: string[];
  ascension: number;
  act?: number;
  affixId?: string | null;
}

export type Choice =
  | { kind: 'cards'; title: string; cards: CardInst[]; min: number; max: number; purpose: 'discard' | 'exhaust' | 'scry' }
  | { kind: 'suit'; title: string; options: RealSuit[]; card: CardInst };
export type Answer = number[] | RealSuit;
export type Gen = Generator<Choice, void, Answer>;

interface Ctx {
  isCard: boolean;
  card?: CardInst;
  rc?: ResolvedCard;
  suit?: Suit;
  celestialBoosted?: boolean;
  target?: number;
  chainBonus: number;
  flat: number; // 咏唱 + 蓄势加成
  dmgOpUsed: boolean;
  blkOpUsed: boolean;
  depth: number;
}

const baseCtx = (over: Partial<Ctx> = {}): Ctx => ({
  isCard: false, chainBonus: 0, flat: 0, dmgOpUsed: false, blkOpUsed: false, depth: 0, ...over,
});

type OpHandler = (c: Combat, e: Effect, ctx: Ctx) => Gen;
type EnemyOpHandler = (c: Combat, en: EnemyState, e: Effect) => void;

// ---------------- 注册表（validate 直接读取这些表判断“已实现”） ----------------

/** 玩家侧 / 卡牌 / 铭章 / 符石 / 被动 可用的即时 op */
export const PLAYER_OPS: Record<string, OpHandler> = {
  *damage(c, e, ctx) {
    const hits = e.hits ?? 1;
    let base = c.val(e, 'value', ctx);
    if (ctx.isCard) {
      base += ctx.flat;
      const effSuit = ctx.suit ?? ctx.rc?.suit;
      if (c.affix() === 'wind_gale' && effSuit === 'sword') base += 2;
      if (c.act() === 2 && c.s.celestialSuit && effSuit === c.s.celestialSuit) {
        base += 2;
        if (!ctx.celestialBoosted) {
          ctx.celestialBoosted = true;
          c.emit({ kind: 'celestial_trigger', title: '逆潮轮转', detail: `${SUIT_NAME[c.s.celestialSuit]}星潮增幅：伤害 +2` });
        }
      }
    }
    const useBonus = ctx.isCard && !ctx.dmgOpUsed;
    ctx.dmgOpUsed = true;
    const gem = c.hasSpecial('gemini_chain_all_hits');
    const isAoe = e.target === 'all' || e.target === 'all_enemies';
    const hitMeta = (i: number): { aoe?: boolean; hitIndex?: number; hitCount?: number } | undefined =>
      hits > 1 || isAoe
        ? { ...(isAoe ? { aoe: true } : {}), hitIndex: i, hitCount: hits }
        : undefined;
    const targets = () => c.targetsFor(e.target ?? 'enemy', ctx);
    if (e.target === 'random') {
      for (let i = 0; i < hits; i++) {
        const alive = c.aliveEnemies();
        if (!alive.length) break;
        const en = c.rng().pick(alive);
        const bonus = useBonus && (i === 0 || gem) ? ctx.chainBonus : 0;
        c.hitEnemy(en, c.calcPlayerDamage(base + bonus, en, ctx), ctx.suit, undefined, hitMeta(i));
      }
      return;
    }
    for (let i = 0; i < hits; i++) {
      const meta = hitMeta(i);
      for (const en of targets()) {
        const bonus = useBonus && (i === 0 || gem) ? ctx.chainBonus : 0;
        c.hitEnemy(en, c.calcPlayerDamage(base + bonus, en, ctx), ctx.suit, undefined, meta);
      }
    }
  },
  *block(c, e, ctx) {
    let v = c.val(e, 'value', ctx);
    if (ctx.isCard) {
      v += ctx.flat;
      const effSuit = ctx.suit ?? ctx.rc?.suit;
      if (c.act() === 2 && c.s.celestialSuit && effSuit === c.s.celestialSuit) {
        v += 2;
        if (!ctx.celestialBoosted) {
          ctx.celestialBoosted = true;
          c.emit({ kind: 'celestial_trigger', title: '逆潮轮转', detail: `${SUIT_NAME[c.s.celestialSuit]}星潮增幅：格挡 +2` });
        }
      }
      if (!ctx.blkOpUsed) v += ctx.chainBonus;
      ctx.blkOpUsed = true;
    }
    yield* c.gainBlock(v, ctx);
  },
  *draw(c, e, ctx) {
    yield* c.drawCards(c.val(e, 'n', ctx));
  },
  *energy(c, e, ctx) {
    c.s.player.energy += c.val(e, 'n', ctx);
  },
  *heal(c, e, ctx) {
    c.heal(c.val(e, 'n', ctx));
  },
  *lose_hp(c, e, ctx) {
    yield* c.loseHp(c.val(e, 'n', ctx));
  },
  *apply(c, e, ctx) {
    const n = c.val(e, 'n', ctx);
    const st = e.status as StatusKey;
    if (e.target === 'self' || e.target === 'player') {
      c.applyToPlayer(st, n);
      return;
    }
    for (const en of c.targetsFor(e.target ?? 'enemy', ctx)) c.applyToEnemy(en, st, n);
  },
  *verdict(c, e, ctx) {
    const per = e.per_stack ?? 3;
    const isAoe = e.target === 'all' || e.target === 'all_enemies';
    const meta = isAoe ? { aoe: true, hitIndex: 0, hitCount: 1 } : undefined;
    for (const en of c.targetsFor(e.target ?? 'enemy', ctx)) {
      const marks = en.st.mark;
      if (marks <= 0) continue;
      en.st.mark = 0;
      c.log(`裁决：${en.name} 引爆 ${marks} 层印记`);
      c.hitEnemy(en, c.calcPlayerDamage(marks * per, en, baseCtx()), undefined, 'verdict', meta);
    }
  },
  *scry(c, e, ctx) {
    const n = c.val(e, 'n', ctx);
    if (c.s.draw.length < n && c.s.discard.length) c.reshuffle();
    const top = c.s.draw.slice(-n).reverse();
    if (!top.length) return;
    const ans = (yield { kind: 'cards', title: `占卜 ${n}：选择要弃置的牌（其余放回牌顶）`, cards: top, min: 0, max: top.length, purpose: 'scry' }) as number[];
    const set = new Set(ans ?? []);
    for (const card of top) {
      if (!set.has(card.uid)) continue;
      c.s.draw.splice(c.s.draw.indexOf(card), 1);
      c.s.discard.push(card);
      yield* c.fire('discarded', baseCtx());
    }
  },
  *create(c, e, ctx) {
    const n = c.val(e, 'n', ctx);
    for (let i = 0; i < n; i++) c.addCardTo(e.card_id, e.to ?? 'hand');
  },
  *discard(c, e, ctx) {
    const n = Math.min(c.val(e, 'n', ctx), c.s.hand.length);
    if (n <= 0) return;
    let picked: CardInst[];
    if (e.choose) {
      const ans = (yield { kind: 'cards', title: `选择弃置 ${n} 张手牌`, cards: [...c.s.hand], min: n, max: n, purpose: 'discard' }) as number[];
      picked = c.s.hand.filter((x) => ans.includes(x.uid)).slice(0, n);
      while (picked.length < n) picked.push(c.s.hand.find((x) => !picked.includes(x))!);
    } else picked = c.rng().sample(c.s.hand, n);
    for (const card of picked) yield* c.discardFromHand(card);
  },
  *exhaust_hand(c, e, ctx) {
    const n = Math.min(c.val(e, 'n', ctx), c.s.hand.length);
    if (n <= 0) return;
    let picked: CardInst[];
    if (e.choose) {
      const ans = (yield { kind: 'cards', title: `选择消耗 ${n} 张手牌`, cards: [...c.s.hand], min: n, max: n, purpose: 'exhaust' }) as number[];
      picked = c.s.hand.filter((x) => ans.includes(x.uid)).slice(0, n);
      while (picked.length < n) picked.push(c.s.hand.find((x) => !picked.includes(x))!);
    } else picked = c.rng().sample(c.s.hand, n);
    for (const card of picked) {
      c.s.hand.splice(c.s.hand.indexOf(card), 1);
      yield* c.exhaustCard(card);
    }
  },
  *purify_progress(c, e, ctx) {
    const n = c.val(e, 'n', ctx);
    for (const en of c.targetsFor(e.target ?? 'enemy', ctx)) yield* c.addProgress(en, n);
  },
  *chain_set(c, e) {
    c.s.chainSuit = e.suit as RealSuit;
    c.log(`连打花色改为${SUIT_NAME[e.suit as Suit]}（计数 ${c.s.chainCount}）`);
  },
  *gain_gold(c, e, ctx) {
    c.s.goldGained += c.val(e, 'n', ctx);
  },
  *if(c, e, ctx) {
    const branch = c.checkCond(e.cond, ctx) ? e.then : e.else;
    if (branch) yield* c.exec(branch, ctx);
  },
  *hook() {
    // 能力牌的 hook 在打出后登记为持续能力，由 fire() 统一调度
  },
};

/** 敌人招式可用 op */
export const ENEMY_OPS: Record<string, EnemyOpHandler> = {
  damage(c, en, e) {
    const hits = en.intent?.hits ?? e.hits ?? 1;
    for (let i = 0; i < hits; i++) {
      if (c.s.over) return;
      c.playerTakeAttack(c.calcEnemyDamage(en, e.value));
    }
  },
  block(c, en, e) {
    const amt = c.calcEnemyBlock(en, e.value);
    en.block += amt;
    if (amt > 0) c.emit({ kind: 'enemy_block', enemyUid: en.uid, amount: amt });
  },
  apply(c, en, e) {
    const st = e.status as StatusKey;
    if (e.target === 'self') c.applyToEnemy(en, st, e.n);
    else c.applyToPlayer(st, e.n);
  },
  add_card(c, _en, e) {
    for (let i = 0; i < (e.n ?? 1); i++) c.addCardTo(e.card_id, e.to ?? 'discard');
  },
  forbid_suit(c, en, e) {
    let suit: RealSuit;
    const cand: RealSuit[] = ['sword', 'cup', 'coin'];
    if (e.suit === 'random') suit = (en.intent?.forbid as RealSuit) || c.rng().pick(cand);
    else if (e.suit === 'most_played') {
      let pool = cand;
      if (en.lastForbid && c.db.enemies.get(en.defId)!.act >= 3) pool = cand.filter((s) => s !== en.lastForbid);
      const best = Math.max(...pool.map((s) => c.s.suitsPlayedTurn[s] ?? 0));
      suit = c.rng().pick(pool.filter((s) => (c.s.suitsPlayedTurn[s] ?? 0) === best));
    } else suit = e.suit as RealSuit;
    c.s.forbidNext = suit;
    c.s.forbidSourceUid = en.uid;
    en.lastForbid = suit;
    c.log(`${en.name} 颁布禁令：下回合禁止打出${SUIT_NAME[suit]}牌`);
  },
};

export const CONDITIONS: Record<string, (c: Combat, v: any, ctx: Ctx) => boolean> = {
  chain_gte: (c, v) => c.s.chainCount >= v,
  hand_lte: (c, v) => c.s.hand.length <= v,
  hp_lost_this_turn: (c, v) => (c.s.hpLostTurn > 0) === !!v,
  target_has: (c, v, ctx) => {
    const t = c.ctxTarget(ctx);
    return !!t && t.st[v.status as StatusKey] >= v.n;
  },
  purified_this_turn: (c, v) => c.s.purifiedTurn === !!v,
  powers_played_gte: (c, v) => c.s.powersPlayed >= v,
  cards_played_this_turn_gte: (c, v, ctx) => (c.s.cardsPlayedTurn + (ctx.isCard ? 1 : 0)) >= v,
  suit_played_this_turn: (c, v) => (c.s.suitsPlayedTurn[v.suit] ?? 0) >= v.n,
};

export const SOURCES: Record<string, (c: Combat, ctx: Ctx) => number> = {
  powers_played: (c) => c.s.powersPlayed,
  marks_on_target: (c, ctx) => c.ctxTarget(ctx)?.st.mark ?? 0,
  tide_on_target: (c, ctx) => c.ctxTarget(ctx)?.st.tide ?? 0,
  hp_lost_this_turn: (c) => c.s.hpLostTurn,
  cards_played_this_turn: (c) => c.s.cardsPlayedTurn,
  charge_stacks: (c, ctx) => (ctx.card && ctx.rc?.keywords.includes('charge') ? ctx.card.charge : c.s.chargeTotal),
  block: (c) => c.s.player.block,
};

export const STATUSES: StatusKey[] = ['vulnerable', 'weak', 'frail', 'sharpness', 'resolve', 'mark', 'tide'];
export const KEYWORDS = ['exhaust', 'retain', 'innate', 'ethereal', 'unplayable', 'chant', 'charge', 'reflux', 'contract'];
export const TRIGGERS = [
  'battle_start', 'turn_start', 'turn_end', 'card_played', 'attack_played', 'skill_played', 'power_played',
  'suit_played', 'chain_reached', 'hp_lost', 'purify', 'enemy_killed', 'discarded', 'exhausted', 'block_gained',
];
export const TARGETS_PLAYER = ['enemy', 'all', 'random', 'self'];

/** 角色 special 被动（主命） */
export const CHARACTER_SPECIALS: Record<string, string> = {
  chatgpt_first_card_any_suit: '每回合第 1 张牌打出时可选择视为任意花色（playCard 中询问）',
  claude_steady_stance: '回合开始格挡保留一半；蓄势每次成长 +3',
  gemini_chain_all_hits: '连打加成作用于连击每一段（damage op 中实现）',
  grok_contract_sharpness: '仅自身效果/契约失血时每回合首次 +1 锋锐（loseHp 中实现）',
  kimi_moon_tide: '潮汐 5 层引爆、每层 3 点（checkTide 中实现）',
};
/** 铭章 special */
export const RELIC_SPECIALS: Record<string, string> = {
  heal_on_battle_end_4: '战斗胜利回复 4',
  no_ambush_in_mystery_node: '？节点不出伏击（run.ts）',
  reveal_mystery_node_orientation: '地图显示？正逆位（run.ts）',
  chain_starts_at_tier_3: '连打第 2 张按第 3 张计算',
  every_3_turns_draw_2: '每 3 回合额外抽 2',
  rune_slots_plus_1: '符石槽 +1（run.ts）',
  first_suit_switch_keeps_chain: '每回合首次换花色连打不归零',
  purify_need_minus_1: '净化需求 -1',
  every_10_cards_damage_all_10: '每打出 10 张牌对全体 10 伤',
  shop_discount_20: '商店 8 折（run.ts）',
  boss_energy_plus_1_draw_minus_1: '能量 +1 抽牌 -1',
  boss_energy_plus_1_purify_plus_1: '能量 +1 净化需求 +1',
  boss_energy_plus_1_no_campfire_rest: '能量 +1 篝火不能休息（run.ts）',
};
/** 符石 special */
export const RUNE_SPECIALS: Record<string, string> = {
  reverse_hourglass: '弃掉全部手牌并抽等量',
  double_next_card: '下一张牌触发 2 次',
  zero_enemy_attack_intent: '目标本回合攻击变 0',
  hand_suit_sword: '本回合手牌视为宝剑',
  hand_suit_cup: '本回合手牌视为圣杯',
  hand_suit_wand: '本回合手牌视为权杖',
  hand_suit_coin: '本回合手牌视为星币',
  reveal_next_layer_veil: '揭开下一层？节点（地图阶段，run.ts）',
};
/** 敌人 special */
export const ENEMY_SPECIALS: Record<string, string> = {
  coin_three_shoddy_wall: '被净化时失去全部格挡',
  chariot_unbridled: '失控乱撞 2～4 段，同招不连用 3 次',
  chariot_rampage: '盲目冲锋 2～5 段；净化清锋锐',
  chariot_runaway: '脱轨横冲 3～5 段；净化清锋锐',
  emperor_edict: '禁花色；净化解除当前禁令；第 3 幕不连续禁同色',
  court_knight: '随机元素；回合结束若没打出其元素牌 +1 锋锐',
  court_queen: '随机元素；非元素花色连打到 3 张时 +6 格挡（每回合 1 次）',
  court_king: '随机元素；非元素花色连打到 3 张时 +1 锋锐（每回合 1 次）；净化清锋锐',
  death_refuse_end: '三阶段 80→40→20；净化或溢出 ≥8 才真正结束',
  coin_four_hoard: '只清一半格挡；被净化过则全清',
  tower_layers: '塔层计数；第 6 层崩塌；净化自塌每层 8 伤',
  sword_ten_refuse: '首次归零以 15 血站起，净化则直接倒下',
  wand_ten_unburden: '被净化时失去全部坚毅',
  world_endless_loop: '半血进入第 2 阶段：弃牌洗回、25 格挡、净化重置并开启四象元素轮转（每回合按宝剑→圣杯→权杖→星币顺次切换）；第 2 阶段净化后击败 = 真结局',
};
/** 没有 special 字段、但卡牌 notes 要求代码特判的牌 */
export const CARD_CODE_SPECIALS: Record<string, string> = {
  curse_obsession: '在手中时每回合第 1 张牌费用 +1',
  curse_oblivion: '抽到时随机弃 1 张手牌',
};

const CHARGE_GROWTH = 2;

export class Combat {
  s: CombatState;
  private _rng: Rng;
  recordEvents = false;
  events: CombatEvent[] = [];
  constructor(public db: ContentDB, public ctx: CombatContext, state: CombatState) {
    this.s = state;
    this._rng = new Rng(state.rng);
  }
  emit(ev: CombatEvent) {
    if (this.recordEvents) this.events.push(ev);
  }
  drainEvents(): CombatEvent[] {
    const out = this.events;
    this.events = [];
    return out;
  }
  act(): number {
    return this.ctx.act ?? 1;
  }
  affix(): string | null {
    return this.ctx.affixId ?? null;
  }

  // ---------------- 构造 ----------------
  static create(
    db: ContentDB,
    ctx: CombatContext,
    opts: { deck: { id: string; up: boolean; suit?: Suit | null }[]; hp: number; maxHp: number; enemyIds: string[]; seed: number; runes?: (string | null)[] },
  ): Combat {
    const rng = new Rng(opts.seed);
    const affix = ctx.affixId ?? null;
    const s: CombatState = {
      rng: 0, turn: 0, uidSeq: 1,
      player: { hp: opts.hp, maxHp: opts.maxHp, block: 0, energy: 0, st: emptyStatuses() },
      draw: [], hand: [], discard: [], exhaust: [], powers: [], enemies: [],
      runes: opts.runes ? [...opts.runes] : [],
      chainSuit: null, chainCount: 0, bridgeUsed: false, cardsPlayedTurn: 0, suitsPlayedTurn: {},
      powersPlayed: 0, hpLostTurn: 0, purifiedTurn: false, hookUses: {}, chargeTotal: 0, totalCardsPlayed: 0,
      forbid: null, forbidNext: null, forbidSourceUid: null, doubleNext: false, handSuit: null, firstCardPlayed: false,
      celestialSuit: null, tideSurgeDrawnTurn: false, prismEchoUsedTurn: false, towerPurifyRewardedTurn: false, purifiesInCombat: 0,
      goldGained: 0, over: null, log: [], flash: [], damageDealt: 0,
    };
    for (const d of opts.deck) s.draw.push({ uid: s.uidSeq++, id: d.id, up: d.up, charge: 0, suit: d.suit ?? null });
    const asc = ctx.ascension;
    for (const eid of opts.enemyIds) {
      const def = db.enemies.get(eid);
      if (!def) throw new Error(`未知敌人 ${eid}`);
      let hp = rng.int(def.hp[0], def.hp[1]);
      if (def.tier === 'normal' && asc >= 2) hp = Math.floor(hp * 1.1);
      if (def.tier === 'elite' && asc >= 3) hp = Math.floor(hp * 1.1);
      if (def.tier === 'boss' && asc >= 4) hp = Math.floor(hp * 1.12);
      if (affix === 'gilded_pact') hp = Math.floor(hp * 1.2);
      let suit = def.suit;
      if (def.special.id && def.special.id.startsWith('court_')) suit = rng.pick(SUITS);
      const sameName = opts.enemyIds.filter((x) => x === eid).length > 1;
      const idx = s.enemies.filter((x) => x.defId === eid).length;
      const st = emptyStatuses();
      if (affix === 'prism_echo') st.sharpness += 1;
      s.enemies.push({
        uid: s.uidSeq++, defId: eid, name: def.name + (sameName ? ` ${'甲乙丙'[idx]}` : ''), tier: def.tier, suit,
        hp, maxHp: hp, block: affix === 'wind_gale' ? 8 : 0, st, progress: 0, purifiedTurn: false, purifiedPhase: false,
        purifiedEver: false, purifiedLatePhase: false, phase: 1, alive: true, seqIdx: 0, history: [], intent: null,
        layers: 0, reviveUsed: false, zeroAttack: false, courtFlag: false, towerCollapsed: false, lastForbid: null, killedTurn: 0,
      });
    }
    rng.shuffle(s.draw);
    s.rng = rng.state;
    const c = new Combat(db, ctx, s);
    for (const en of s.enemies) c.rollIntent(en);
    // 固有牌放到牌顶
    const innate = s.draw.filter((x) => c.rc(x).keywords.includes('innate'));
    s.draw = [...s.draw.filter((x) => !innate.includes(x)), ...innate];
    return c;
  }

  clone(reseed?: number): Combat {
    const src = this.s;
    const st: CombatState = {
      ...src,
      rng: reseed ?? this._rng.state,
      player: { ...src.player, st: { ...src.player.st } },
      draw: src.draw.map((x) => ({ ...x })),
      hand: src.hand.map((x) => ({ ...x })),
      discard: src.discard.map((x) => ({ ...x })),
      exhaust: src.exhaust.map((x) => ({ ...x })),
      powers: src.powers.map((x) => ({ ...x })),
      enemies: src.enemies.map((e) => ({
        ...e,
        st: { ...e.st },
        history: [...e.history],
        intent: e.intent ? { ...e.intent } : null,
      })),
      runes: [...src.runes],
      suitsPlayedTurn: { ...src.suitsPlayedTurn },
      hookUses: { ...src.hookUses },
      log: [],
      flash: [],
    };
    const c = new Combat(this.db, this.ctx, st);
    c.recordEvents = false;
    return c;
  }

  rng(): Rng {
    return this._rng;
  }
  syncRng() {
    this.s.rng = this._rng.state;
  }

  // ---------------- 查询 ----------------
  rc(card: CardInst): ResolvedCard {
    return this.db.resolve(card.id, card.up, card.suit ?? null);
  }
  aliveEnemies(): EnemyState[] {
    return this.s.enemies.filter((e) => e.alive);
  }
  hasRelic(id: string) {
    return this.ctx.relics.some((r) => this.db.relicById.get(r)?.special === id || r === id);
  }
  emitRelic(relicId: string, detail?: string) {
    const def = this.db.relicById.get(relicId);
    const flashKey = `relic:${relicId}`;
    if (!this.s.flash.includes(flashKey)) this.s.flash.push(flashKey);
    this.emit({ kind: 'relic_trigger', relicId, relicName: def?.name ?? relicId, detail: detail ?? def?.text });
  }
  emitRelicSpecial(sp: string, detail?: string) {
    for (const rid of this.ctx.relics) {
      const def = this.db.relicById.get(rid);
      if (def?.special === sp) this.emitRelic(rid, detail ?? def.text);
    }
  }
  hasSpecial(id: string) {
    return this.db.charById.get(this.ctx.mainId)?.main_passive.special === id;
  }
  log(msg: string) {
    this.s.log.push(msg);
    if (this.s.log.length > 80) this.s.log.shift();
  }
  enemyDef(en: EnemyState): EnemyDef {
    return this.db.enemies.get(en.defId)!;
  }
  specialOf(en: EnemyState): string | null {
    return this.enemyDef(en).special.id;
  }
  energyPerTurn(): number {
    let e = 3;
    for (const sp of ['boss_energy_plus_1_draw_minus_1', 'boss_energy_plus_1_purify_plus_1', 'boss_energy_plus_1_no_campfire_rest'])
      if (this.hasRelic(sp)) e += 1;
    return e;
  }
  purifyNeed(en: EnemyState): number {
    let n = this.enemyDef(en).purify_need;
    if (en.tier === 'normal' && this.ctx.ascension >= 7) n = Math.max(n, 3);
    for (const comp of this.ctx.companions) {
      const ch = this.db.charById.get(comp.id);
      if (ch && !comp.resonance && ch.suit === en.suit) n -= 1;
    }
    if (this.hasRelic('purify_need_minus_1')) n -= 1;
    if (this.hasRelic('boss_energy_plus_1_purify_plus_1')) n += 1;
    if (this.affix() === 'twin_eclipse') n += 1;
    return Math.max(1, n);
  }
  /** 卡牌在当前状态下的有效花色（不含 ChatGPT 首牌选择） */
  effSuit(card: CardInst): Suit {
    const rc = this.rc(card);
    if (this.s.handSuit && rc.type !== 'status' && rc.type !== 'curse') return this.s.handSuit;
    return rc.suit;
  }
  cardCost(card: CardInst): number {
    const rc = this.rc(card);
    let cost = rc.cost;
    if (cost < 0) return cost;
    if (this.affix() === 'ember_forge' && (rc.type === 'power' || rc.keywords.includes('charge')) && cost > 0) {
      cost = Math.max(0, cost - 1);
    }
    if (!this.s.firstCardPlayed && this.s.hand.some((h) => h.id === 'curse_obsession' && h !== card)) cost += 1;
    return cost;
  }
  canPlay(card: CardInst): { ok: boolean; reason?: string } {
    if (this.s.over) return { ok: false, reason: '战斗已结束' };
    if (!this.s.hand.includes(card)) return { ok: false, reason: '不在手中' };
    const rc = this.rc(card);
    if (rc.cost < 0 || rc.keywords.includes('unplayable')) return { ok: false, reason: '不可打出' };
    if (this.cardCost(card) > this.s.player.energy) return { ok: false, reason: '能量不足' };
    const suit = this.effSuit(card);
    const chatgptFree = !this.s.firstCardPlayed && this.hasSpecial('chatgpt_first_card_any_suit');
    if (this.s.forbid && suit === this.s.forbid && !chatgptFree) return { ok: false, reason: `本回合禁止${SUIT_NAME[suit]}` };
    return { ok: true };
  }
  needsTarget(effects: Effect[]): boolean {
    const walk = (list: Effect[] | undefined): boolean =>
      !!list?.some((e) => {
        if (e.op === 'hook') return false;
        if (e.target === 'enemy' && e.op !== 'hook') return true;
        if (e.op === 'if') return (e.cond && 'target_has' in e.cond) || walk(e.then) || walk(e.else);
        if (e.plus_per && (e.plus_per.source === 'marks_on_target' || e.plus_per.source === 'tide_on_target')) return true;
        return false;
      });
    return walk(effects);
  }
  ctxTarget(ctx: Ctx): EnemyState | undefined {
    let t = ctx.target != null ? this.s.enemies.find((e) => e.uid === ctx.target && e.alive) : undefined;
    if (!t) {
      const alive = this.aliveEnemies();
      if (alive.length) {
        t = alive[0];
        ctx.target = t.uid;
      }
    }
    return t;
  }
  targetsFor(target: string, ctx: Ctx): EnemyState[] {
    if (target === 'all') return this.aliveEnemies();
    if (target === 'random') {
      const a = this.aliveEnemies();
      return a.length ? [this.rng().pick(a)] : [];
    }
    const t = this.ctxTarget(ctx);
    return t ? [t] : [];
  }
  val(e: Effect, key: 'value' | 'n', ctx: Ctx): number {
    let v = Number(e[key] ?? 0);
    if (e.plus_per) {
      const fn = SOURCES[e.plus_per.source];
      if (fn) v += fn(this, ctx) * (e.plus_per.k ?? 1);
    }
    return v;
  }
  chainBonusFor(count: number): number {
    if (count <= 1) return 0;
    if (count === 2) return this.hasRelic('chain_starts_at_tier_3') ? 3 : 1;
    if (count === 3) return 3;
    return 4;
  }
  checkCond(cond: any, ctx: Ctx): boolean {
    if (!cond) return true;
    for (const [k, v] of Object.entries(cond)) {
      const fn = CONDITIONS[k];
      if (!fn || !fn(this, v, ctx)) return false;
    }
    return true;
  }

  // ---------------- 数值 ----------------
  calcPlayerDamage(base: number, en: EnemyState, ctx: Ctx): number {
    let d = base;
    if (ctx.isCard) {
      d += this.s.player.st.sharpness;
      if (this.s.player.st.weak > 0) d *= 0.75;
    }
    if (en.st.vulnerable > 0) d *= 1.5;
    return Math.max(0, Math.floor(d));
  }
  enemyDmgMult(en: EnemyState): number {
    let m = 1;
    if (en.tier === 'elite' && this.ctx.ascension >= 3) m *= 1.1;
    if (en.tier === 'boss' && this.ctx.ascension >= 4) m *= 1.1;
    return m;
  }
  calcEnemyDamage(en: EnemyState, base: number): number {
    if (en.zeroAttack) return 0;
    let d = Math.floor(base * this.enemyDmgMult(en)) + en.st.sharpness;
    if (this.affix() === 'tide_surge' && this.s.turn <= 1) d += 2;
    if (en.st.weak > 0) d *= 0.75;
    if (this.s.player.st.vulnerable > 0) d *= 1.5;
    if (en.purifiedTurn) d *= 0.65;
    return Math.max(0, Math.floor(d));
  }
  calcEnemyBlock(en: EnemyState, base: number): number {
    let b = base + en.st.resolve;
    if (en.st.frail > 0) b *= 0.75;
    if (en.purifiedTurn) b *= 0.65;
    return Math.max(0, Math.floor(b));
  }

  /** 纯预览出牌后的伤害与格挡数值（无任何副作用，不消耗 RNG 或修改状态） */
  previewCardEffects(card: CardInst, targetEnemyUid?: number, chosenSuit?: RealSuit): {
    damages: { base: number; final: number }[];
    blocks: { base: number; final: number }[];
  } {
    const rc = this.rc(card);
    const targetEn =
      (targetEnemyUid != null ? this.s.enemies.find((e) => e.uid === targetEnemyUid && e.alive) : undefined)
      ?? this.aliveEnemies()[0];
    const baseEff = this.effSuit(card);
    const chatgptPending = !this.s.firstCardPlayed && this.hasSpecial('chatgpt_first_card_any_suit');
    const overrideSuit =
      chatgptPending && chosenSuit && SUITS.includes(chosenSuit) && chosenSuit !== this.s.forbid
        ? chosenSuit
        : undefined;
    const eff: Suit = overrideSuit ?? baseEff;
    const pendingUnknownSuit = chatgptPending && !overrideSuit;
    let nextCount = this.s.chainCount;
    if (eff !== 'none' && !pendingUnknownSuit) {
      if (this.s.chainSuit === eff && this.s.chainCount > 0) {
        nextCount = this.s.chainCount + 1;
      } else if (this.s.chainCount > 0 && this.s.chainSuit !== eff && !this.s.bridgeUsed && this.hasRelic('first_suit_switch_keeps_chain')) {
        nextCount = this.s.chainCount + 1;
      } else if (this.s.chainSuit === eff) {
        nextCount = this.s.chainCount + 1;
      } else {
        nextCount = 1;
      }
    } else if (eff !== 'none') {
      nextCount = 1;
    }
    const chainBonus = eff !== 'none' ? this.chainBonusFor(nextCount) : 0;
    const chant = rc.keywords.includes('chant') ? 2 * this.s.powersPlayed : 0;
    const growth = rc.keywords.includes('charge')
      ? card.charge * (this.hasSpecial('claude_steady_stance') ? 3 : CHARGE_GROWTH)
      : 0;
    const flat = chant + growth;

    const contractKw = rc.keywords.find((k) => k.startsWith('contract:'));
    const contractHp = contractKw ? Number(contractKw.split(':')[1]) : 0;
    const hpLostTurn = this.s.hpLostTurn + (contractHp > 0 && this.s.player.hp > 0 ? contractHp : 0);
    const handCountAfterPlay = this.s.hand.includes(card) ? this.s.hand.length - 1 : this.s.hand.length;
    const suitPurified =
      eff !== 'none' &&
      !pendingUnknownSuit &&
      this.aliveEnemies().some((en) => !en.purifiedPhase && en.suit === eff && en.progress + 1 >= this.purifyNeed(en));
    let purifiedTurn = this.s.purifiedTurn || suitPurified;

    const previewVal = (e: Effect): number => {
      let v = Number(e.value ?? 0);
      if (e.plus_per) {
        const src = e.plus_per.source;
        const k = e.plus_per.k ?? 1;
        let n = 0;
        if (src === 'powers_played') n = this.s.powersPlayed;
        else if (src === 'marks_on_target') n = targetEn?.st.mark ?? 0;
        else if (src === 'tide_on_target') n = targetEn?.st.tide ?? 0;
        else if (src === 'hp_lost_this_turn') n = hpLostTurn;
        else if (src === 'cards_played_this_turn') n = this.s.cardsPlayedTurn;
        else if (src === 'charge_stacks') n = rc.keywords.includes('charge') ? card.charge : this.s.chargeTotal;
        else if (src === 'block') n = this.s.player.block;
        v += n * k;
      }
      return v;
    };

    const previewCond = (cond: any): boolean => {
      if (!cond) return true;
      for (const [k, v] of Object.entries(cond)) {
        if (k === 'chain_gte') {
          if (!(nextCount >= (v as number))) return false;
        } else if (k === 'hand_lte') {
          if (!(handCountAfterPlay <= (v as number))) return false;
        } else if (k === 'hp_lost_this_turn') {
          if ((hpLostTurn > 0) !== !!v) return false;
        } else if (k === 'target_has') {
          const tv = v as { status: StatusKey; n: number };
          if (!targetEn || targetEn.st[tv.status] < tv.n) return false;
        } else if (k === 'purified_this_turn') {
          if (purifiedTurn !== !!v) return false;
        } else if (k === 'powers_played_gte') {
          if (!(this.s.powersPlayed >= (v as number))) return false;
        } else if (k === 'cards_played_this_turn_gte') {
          if (!(this.s.cardsPlayedTurn + 1 >= (v as number))) return false;
        } else if (k === 'suit_played_this_turn') {
          const sv = v as { suit: Suit; n: number };
          const cnt = (this.s.suitsPlayedTurn[sv.suit] ?? 0) + (eff === sv.suit ? 1 : 0);
          if (cnt < sv.n) return false;
        } else {
          return false;
        }
      }
      return true;
    };

    const damages: { base: number; final: number }[] = [];
    const blocks: { base: number; final: number }[] = [];
    const previewCtx = baseCtx({ isCard: true, card, rc, suit: eff, target: targetEn?.uid, chainBonus, flat });
    let dmgOpUsed = false;
    let blkOpUsed = false;

    const walk = (list: Effect[] | undefined) => {
      if (!list) return;
      for (const e of list) {
        if (e.op === 'damage') {
          let baseVal = previewVal(e) + flat;
          if (this.affix() === 'wind_gale' && eff === 'sword') baseVal += 2;
          if (this.act() === 2 && this.s.celestialSuit && eff === this.s.celestialSuit) baseVal += 2;
          const bonus = !dmgOpUsed ? chainBonus : 0;
          dmgOpUsed = true;
          const final = targetEn
            ? this.calcPlayerDamage(baseVal + bonus, targetEn, previewCtx)
            : Math.max(0, Math.floor((baseVal + bonus + this.s.player.st.sharpness) * (this.s.player.st.weak > 0 ? 0.75 : 1)));
          damages.push({ base: Number(e.value ?? 0), final });
        } else if (e.op === 'block') {
          let blkVal = previewVal(e) + flat;
          if (this.act() === 2 && this.s.celestialSuit && eff === this.s.celestialSuit) blkVal += 2;
          if (!blkOpUsed) blkVal += chainBonus;
          blkOpUsed = true;
          let b = blkVal + this.s.player.st.resolve;
          if (this.s.player.st.frail > 0) b *= 0.75;
          blocks.push({ base: Number(e.value ?? 0), final: Math.max(0, Math.floor(b)) });
        } else if (e.op === 'purify_progress') {
          const n = Number(e.n ?? 0);
          if (n > 0) {
            const targets = e.target === 'all' ? this.aliveEnemies() : targetEn ? [targetEn] : [];
            if (
              targets.some(
                (en) => !en.purifiedPhase && en.progress + (eff !== 'none' && !pendingUnknownSuit && en.suit === eff ? 1 : 0) + n >= this.purifyNeed(en),
              )
            ) {
              purifiedTurn = true;
            }
          }
        } else if (e.op === 'if') {
          walk(previewCond(e.cond) ? e.then : e.else);
        }
      }
    };

    walk(rc.effects);
    return { damages, blocks };
  }
  /** 意图预览 */
  intentInfo(en: EnemyState): { name: string; intent: string; dmg: number; hits: number; block: number; extra: string[] } {
    const def = this.enemyDef(en);
    if (!en.intent) return { name: '', intent: 'unknown', dmg: 0, hits: 0, block: 0, extra: [] };
    const mv = def.moves[en.intent.moveIdx];
    let dmg = 0, hits = 0, block = 0;
    const extra: string[] = [];
    for (const e of mv.effects) {
      if (e.op === 'damage') {
        dmg = this.calcEnemyDamage(en, e.value);
        hits = en.intent.hits ?? e.hits ?? 1;
      } else if (e.op === 'block') block += this.calcEnemyBlock(en, e.value);
      else if (e.op === 'apply') extra.push(`${e.target === 'self' ? '自身' : '你'}+${e.n}${STATUS_NAME[e.status] ?? e.status}`);
      else if (e.op === 'add_card') extra.push(`塞入${this.db.cards.get(e.card_id)?.name ?? e.card_id}×${e.n}（${e.to === 'hand' ? '手牌' : e.to === 'draw' ? '抽牌堆' : '弃牌堆'}）`);
      else if (e.op === 'forbid_suit') {
        const f = en.intent.forbid;
        extra.push(f && f !== 'most_played' ? `禁令：${SUIT_NAME[f]}` : '禁令：你本回合打出最多的花色');
      }
    }
    if (def.special.id === 'tower_layers') extra.push(`塔层 ${en.layers}/6`);
    return { name: mv.name, intent: mv.intent, dmg, hits, block, extra };
  }
  incomingDamage(): number {
    let total = 0;
    for (const en of this.aliveEnemies()) {
      const info = this.intentInfo(en);
      total += info.dmg * info.hits;
    }
    return total;
  }

  // ---------------- 基础动作 ----------------
  reshuffle() {
    const count = this.s.discard.length;
    this.s.draw = this.rng().shuffle([...this.s.discard, ...this.s.draw]);
    this.s.discard = [];
    if (count > 0) this.emit({ kind: 'reshuffle', count });
  }
  *drawCards(n: number): Gen {
    for (let i = 0; i < n; i++) {
      if (this.s.hand.length >= 10) break;
      if (!this.s.draw.length) {
        if (!this.s.discard.length) break;
        this.reshuffle();
      }
      const card = this.s.draw.pop()!;
      this.s.hand.push(card);
      this.emit({ kind: 'draw_card', uid: card.uid, id: card.id });
      if (card.id === 'curse_oblivion') {
        const others = this.s.hand.filter((h) => h !== card);
        if (others.length) {
          const victim = this.rng().pick(others);
          this.log(`遗忘：随机弃置了 ${this.rc(victim).name}`);
          yield* this.discardFromHand(victim);
        }
      }
    }
  }
  *discardFromHand(card: CardInst): Gen {
    const i = this.s.hand.indexOf(card);
    if (i < 0) return;
    this.s.hand.splice(i, 1);
    this.s.discard.push(card);
    yield* this.fire('discarded', baseCtx());
  }
  *exhaustCard(card: CardInst): Gen {
    this.s.exhaust.push(card);
    const rc = this.rc(card);
    // 状态/诅咒牌自身的 exhausted 钩子（如「厄兆」）
    if (rc.type === 'status' || rc.type === 'curse') {
      for (const h of rc.effects) if (h.op === 'hook' && h.trigger === 'exhausted') yield* this.exec(h.effects, baseCtx());
    }
    yield* this.fire('exhausted', baseCtx());
  }
  addCardTo(cardId: string, to: string) {
    const card: CardInst = { uid: this.s.uidSeq++, id: cardId, up: false, charge: 0 };
    if (to === 'hand' && this.s.hand.length < 10) this.s.hand.push(card);
    else if (to === 'draw') this.s.draw.splice(this.rng().int(0, this.s.draw.length), 0, card);
    else this.s.discard.push(card);
  }
  heal(n: number) {
    const p = this.s.player;
    const before = p.hp;
    p.hp = Math.min(p.maxHp, p.hp + Math.max(0, n));
    const actual = p.hp - before;
    if (actual > 0) this.emit({ kind: 'player_heal', amount: actual });
  }
  *gainBlock(v: number, ctx: Ctx): Gen {
    let b = v + this.s.player.st.resolve;
    if (this.s.player.st.frail > 0) b *= 0.75;
    b = Math.max(0, Math.floor(b));
    this.s.player.block += b;
    if (b > 0) this.emit({ kind: 'player_block', amount: b });
    if (b > 0 && ctx.depth < 3) yield* this.fire('block_gained', { ...baseCtx(), depth: ctx.depth + 1 });
  }
  *loseHp(n: number, emitHit = true): Gen {
    if (n <= 0 || this.s.over) return;
    const p = this.s.player;
    const before = p.hp;
    p.hp -= n;
    this.s.hpLostTurn += n;
    const hpLost = Math.min(n, before);
    if (emitHit) this.emit({ kind: 'player_hit', dmg: n, blocked: 0, hpLost });
    if (p.hp <= 0) {
      p.hp = 0;
      this.s.over = 'lose';
      this.log('愚者倒下了……');
      return;
    }
    if (emitHit && this.hasSpecial('grok_contract_sharpness') && !this.s.hookUses['main:grok_sharp']) {
      this.s.hookUses['main:grok_sharp'] = 1;
      this.s.flash.push('main:grok');
      this.applyToPlayer('sharpness', 1);
    }
    yield* this.fire('hp_lost', baseCtx());
  }
  playerTakeAttack(dmg: number) {
    const p = this.s.player;
    const absorbed = Math.min(p.block, dmg);
    p.block -= absorbed;
    const rest = dmg - absorbed;
    const before = p.hp;
    if (rest > 0) this.runSync(this.loseHp(rest, false));
    const hpLost = Math.max(0, before - p.hp);
    this.emit({ kind: 'player_hit', dmg, blocked: absorbed, hpLost });
  }
  /** 敌人回合中的钩子无法让玩家选择：自动选择（弃置/消耗最差的牌） */
  runSync(g: Gen) {
    let r = g.next();
    while (!r.done) {
      const ch = r.value;
      if (ch.kind === 'cards') r = g.next(ch.cards.slice(0, ch.purpose === 'scry' ? 0 : ch.min).map((x) => x.uid));
      else r = g.next(ch.card ? (this.rc(ch.card).suit as RealSuit) : 'sword');
    }
  }
  applyToPlayer(st: StatusKey, n: number) {
    if (this.s.over) return;
    this.s.player.st[st] += n;
    if (n > 0) this.emit({ kind: 'status_apply', target: 'player', status: st, amount: n });
  }
  applyToEnemy(en: EnemyState, st: StatusKey, n: number) {
    if (!en.alive || this.s.over) return;
    en.st[st] += n;
    if (n > 0) this.emit({ kind: 'status_apply', target: 'enemy', enemyUid: en.uid, status: st, amount: n });
    if (st === 'tide') this.checkTide(en);
  }
  checkTide(en: EnemyState) {
    const kimi = this.hasSpecial('kimi_moon_tide');
    const threshold = kimi ? 5 : 7;
    const per = 3;
    if (en.alive && en.st.tide >= threshold) {
      const stacks = en.st.tide;
      en.st.tide = 0;
      this.log(`满月潮汐：${en.name} 引爆 ${stacks} 层潮汐`);
      this.hitEnemy(en, this.calcPlayerDamage(stacks * per, en, baseCtx()), undefined, 'tide');
    }
  }
  /** 对敌人造成伤害（先扣格挡） */
  hitEnemy(
    en: EnemyState,
    dmg: number,
    suit?: Suit,
    tag?: 'verdict' | 'tide' | 'tower',
    meta?: { aoe?: boolean; hitIndex?: number; hitCount?: number },
  ) {
    if (!en.alive || this.s.over) return;
    const absorbed = Math.min(en.block, dmg);
    en.block -= absorbed;
    const rest = dmg - absorbed;
    const extra = meta
      ? {
          ...(meta.aoe ? { aoe: true } : {}),
          ...(meta.hitIndex != null ? { hitIndex: meta.hitIndex } : {}),
          ...(meta.hitCount != null ? { hitCount: meta.hitCount } : {}),
        }
      : {};
    if (rest <= 0) {
      this.emit({ kind: 'enemy_hit', enemyUid: en.uid, dmg: 0, blocked: absorbed, killed: false, suit, tag, ...extra });
      return;
    }
    const before = en.hp;
    en.hp -= rest;
    this.s.damageDealt += Math.min(rest, before);
    let killed = false;
    if (en.hp <= 0) {
      const overflow = rest - before;
      this.onEnemyZero(en, overflow);
      killed = !en.alive;
    } else this.checkWorldPhase(en);
    this.emit({ kind: 'enemy_hit', enemyUid: en.uid, dmg: rest, blocked: absorbed, killed, suit, tag, ...extra });
  }
  loseEnemyHp(en: EnemyState, n: number, suit?: Suit, tag?: 'verdict' | 'tide' | 'tower') {
    if (!en.alive || n <= 0) return;
    const before = en.hp;
    en.hp -= n;
    this.s.damageDealt += Math.min(n, before);
    let killed = false;
    if (en.hp <= 0) {
      this.onEnemyZero(en, n - before);
      killed = !en.alive;
    } else this.checkWorldPhase(en);
    this.emit({ kind: 'enemy_hit', enemyUid: en.uid, dmg: n, blocked: 0, killed, suit, tag });
  }
  clearDebuffs(en: EnemyState) {
    en.st.vulnerable = 0;
    en.st.weak = 0;
    en.st.frail = 0;
    en.st.mark = 0;
    en.st.tide = 0;
  }
  resetPurifyPhase(en: EnemyState) {
    en.purifiedPhase = false;
    en.progress = 0;
  }
  checkWorldPhase(en: EnemyState) {
    if (this.specialOf(en) === 'world_endless_loop' && en.phase === 1 && en.hp > 0 && en.hp <= Math.floor(en.maxHp / 2)) {
      en.phase = 2;
      const reshuffleCount = this.s.discard.length;
      this.s.draw = this.rng().shuffle([...this.s.draw, ...this.s.discard]);
      this.s.discard = [];
      if (reshuffleCount > 0) this.emit({ kind: 'reshuffle', count: reshuffleCount });
      en.block += 25;
      this.emit({ kind: 'enemy_block', enemyUid: en.uid, amount: 25 });
      this.resetPurifyPhase(en);
      en.suit = this.rng().pick(SUITS);
      this.log(`逆位世界进入第 2 阶段：弃牌堆洗回抽牌堆，世界获得 25 点格挡，净化重置，元素转为「${SUIT_NAME[en.suit]}」`);
    }
  }
  onEnemyZero(en: EnemyState, overflow: number) {
    const sp = this.specialOf(en);
    const asc10 = this.ctx.ascension >= 10 && en.tier === 'boss';
    if (sp === 'death_refuse_end') {
      const base = this.enemyDef(en).hp[0];
      const phases = [base, Math.floor(base / 2), Math.floor(base / 4)];
      if (asc10) phases.push(Math.floor(base / 4));
      const canEnd = en.purifiedTurn || overflow >= 8 || en.phase >= phases.length;
      if (!canEnd) {
        en.hp = phases[en.phase];
        en.maxHp = en.hp;
        en.phase += 1;
        en.block = 0;
        this.clearDebuffs(en);
        this.resetPurifyPhase(en);
        en.seqIdx = 0;
        this.rollIntent(en);
        this.log(`逆位死神拒绝结束：以 ${en.hp} 点生命站起（第 ${en.phase} 阶段）`);
        return;
      }
    } else if (sp === 'sword_ten_refuse' && !en.reviveUsed && !en.purifiedTurn) {
      en.reviveUsed = true;
      en.hp = 15;
      this.log(`${en.name} 拒绝倒下，以 15 点生命站起`);
      return;
    } else if (asc10 && !en.reviveUsed) {
      en.reviveUsed = true;
      en.hp = Math.floor(en.maxHp * 0.2);
      en.phase += 1;
      en.block = 0;
      this.clearDebuffs(en);
      this.resetPurifyPhase(en);
      this.log(`逆位等级 10：${en.name} 进入额外阶段，以 ${en.hp} 点生命站起`);
      return;
    }
    en.hp = 0;
    en.alive = false;
    en.killedTurn = this.s.turn;
    if (this.s.forbidSourceUid === en.uid) {
      this.s.forbid = null;
      this.s.forbidNext = null;
    }
    this.log(`${en.name} 被击败${en.purifiedEver ? '（已净化）' : ''}`);
    this.runSync(this.fire('enemy_killed', baseCtx()));
    if (!this.aliveEnemies().length && !this.s.over) {
      this.s.over = 'win';
      this.log('战斗胜利！');
      if (this.hasRelic('heal_on_battle_end_4')) {
        this.emitRelicSpecial('heal_on_battle_end_4', '战斗胜利回复 4 点生命');
      }
    }
  }
  *addProgress(en: EnemyState, n: number): Gen {
    if (!en.alive || en.purifiedPhase || n <= 0) return;
    en.progress += n;
    if (en.progress >= this.purifyNeed(en)) yield* this.purify(en);
  }
  *purify(en: EnemyState): Gen {
    const firstPurify = !en.purifiedEver;
    en.purifiedPhase = true;
    en.purifiedTurn = true;
    en.purifiedEver = true;
    if (en.phase >= 2) en.purifiedLatePhase = true;
    en.progress = Math.max(en.progress, this.purifyNeed(en));
    this.s.purifiedTurn = true;
    this.s.purifiesInCombat += 1;
    this.log(`净化！${en.name} 翻为正位，本回合意图伤害与格挡降低 35%`);
    this.emit({ kind: 'enemy_purify', enemyUid: en.uid, enemyName: en.name, suit: en.suit });
    const sp = this.specialOf(en);
    if (sp === 'coin_three_shoddy_wall') en.block = 0;
    if (sp === 'chariot_rampage' || sp === 'chariot_runaway' || sp === 'court_king') en.st.sharpness = 0;
    if (sp === 'wand_ten_unburden') en.st.resolve = 0;
    if (sp === 'emperor_edict' && this.s.forbidSourceUid === en.uid) {
      if (this.s.forbid) this.log('皇帝禁令解除');
      this.s.forbid = null;
    }
    if (sp === 'tower_layers' && !en.towerCollapsed) {
      en.towerCollapsed = true;
      const layers = en.layers;
      en.layers = 0;
      en.intent = { moveIdx: 0 };
      en.seqIdx = 1;
      this.log(`高塔当场自塌：${layers} 层塔层，失去 ${layers * 8} 点生命`);
      if (layers > 0) this.loseEnemyHp(en, layers * 8, undefined, 'tower');
    }
    if (this.affix() === 'twin_eclipse' && firstPurify) {
      this.log('天象「双星蚀刻」：净化敌人回复 5 点生命');
      this.emit({ kind: 'celestial_trigger', title: '双星蚀刻', detail: `净化 ${en.name}，回复 5 点生命` });
      this.heal(5);
    }
    if (this.act() === 3 && this.s.turn % 3 === 0 && !this.s.towerPurifyRewardedTurn && !this.s.over) {
      this.s.towerPurifyRewardedTurn = true;
      this.s.player.energy += 1;
      this.log('第 3 幕法则「高塔回环」：回环回合完成净化，抽 1 张牌并回复 1 点能量');
      this.emit({ kind: 'celestial_trigger', title: '高塔回环', detail: '回环净化：抽 1 张牌，回复 1 点能量' });
      yield* this.drawCards(1);
    }
    yield* this.fire('purify', baseCtx({ target: en.uid }));
  }

  // ---------------- 钩子 ----------------
  collectHooks(trigger: string): { key: string; hook: Effect; flash?: string; relicId?: string }[] {
    const out: { key: string; hook: Effect; flash?: string; relicId?: string }[] = [];
    const add = (list: Effect[] | undefined, key: string, flash?: string, relicId?: string) => {
      list?.forEach((h, i) => {
        if (h.op === 'hook' && h.trigger === trigger) out.push({ key: `${key}#${i}`, hook: h, flash, relicId });
      });
    };
    const main = this.db.charById.get(this.ctx.mainId);
    if (main) add(main.main_passive.effects, `main:${main.id}`, `main:${main.id}`);
    for (const comp of this.ctx.companions) {
      const ch = this.db.charById.get(comp.id);
      if (ch) add(comp.resonance ? ch.resonance_upgrade.effects : ch.companion_passive.effects, `comp:${ch.id}`, `comp:${ch.id}`);
    }
    this.ctx.relics.forEach((rid, i) => add(this.db.relicById.get(rid)?.effects, `relic:${rid}:${i}`, `relic:${rid}`, rid));
    for (const p of this.s.powers) add(this.db.resolve(p.id, p.up).effects, `power:${p.uid}`);
    if (trigger !== 'exhausted') {
      for (const h of this.s.hand) {
        const rc = this.rc(h);
        if (rc.type === 'status' || rc.type === 'curse') add(rc.effects, `hand:${h.uid}`);
      }
    }
    return out;
  }
  *fire(trigger: string, ctx: Ctx): Gen {
    if (this.s.over || ctx.depth > 6) return;
    const hooks = this.collectHooks(trigger);
    for (const h of hooks) {
      if (this.s.over) return;
      const limit = h.hook.limit_per_turn;
      const used = this.s.hookUses[h.key] ?? 0;
      if (limit && used >= limit) continue;
      const hctx = baseCtx({ target: ctx.target, depth: ctx.depth + 1 });
      if (h.hook.cond && !this.checkCond(h.hook.cond, hctx)) continue;
      this.s.hookUses[h.key] = used + 1;
      if (h.relicId) this.emitRelic(h.relicId);
      else if (h.flash) this.s.flash.push(h.flash);
      yield* this.exec(h.hook.effects, hctx);
    }
  }
  *exec(effects: Effect[], ctx: Ctx): Gen {
    for (const e of effects) {
      if (this.s.over) return;
      const h = PLAYER_OPS[e.op];
      if (!h) throw new Error(`未实现的 op：${e.op}`);
      yield* h(this, e, ctx);
    }
  }

  // ---------------- 回合流程 ----------------
  *start(): Gen {
    this.s.turn = 0;
    yield* this.startPlayerTurn(true);
    this.syncRng();
  }
  *startPlayerTurn(first: boolean): Gen {
    const s = this.s;
    const act = this.act();
    const affix = this.affix();
    s.turn += 1;
    s.cardsPlayedTurn = 0;
    s.suitsPlayedTurn = {};
    s.hpLostTurn = 0;
    s.purifiedTurn = false;
    s.hookUses = {};
    s.firstCardPlayed = false;
    s.bridgeUsed = false;
    s.chainSuit = null;
    s.chainCount = 0;
    s.forbid = s.forbidNext;
    s.forbidNext = null;
    s.tideSurgeDrawnTurn = false;
    s.prismEchoUsedTurn = false;
    s.towerPurifyRewardedTurn = false;
    s.celestialSuit = act === 2 ? SUITS[(s.turn - 1) % 4] : null;
    const law = getActLaw(act);
    let bannerSub: string | undefined = law.name;
    if (act === 2 && s.celestialSuit) bannerSub = `${law.name} · 星潮「${SUIT_NAME[s.celestialSuit]}」`;
    else if (act === 3 && s.turn % 3 === 0) bannerSub = `${law.name} · 回环回合`;
    else if (first && affix) {
      const af = getNodeAffix(affix);
      if (af) bannerSub = `${law.name} · ${af.name}`;
    }
    this.emit({ kind: 'turn_banner', side: 'player', turn: s.turn, subtitle: bannerSub });
    for (const en of s.enemies) {
      en.purifiedTurn = false;
      en.zeroAttack = false;
      en.courtFlag = false;
      en.progress = 0;
      if (!first && en.alive && en.phase >= 2 && !en.purifiedPhase && this.specialOf(en) === 'world_endless_loop') {
        en.suit = SUITS[(SUITS.indexOf(en.suit) + 1) % 4];
        this.log(`逆位世界四象轮转：本回合净化元素为「${SUIT_NAME[en.suit]}」`);
      }
    }
    // 1. 格挡清零（Claude 主命保留一半；铁壁对垒最多保留 6 点，取较大值）
    const halfBlk = this.hasSpecial('claude_steady_stance') ? Math.floor(s.player.block / 2) : 0;
    const bastionBlk = affix === 'iron_bastion' ? Math.min(s.player.block, 6) : 0;
    s.player.block = Math.max(halfBlk, bastionBlk);
    // 2. 能量 & 3. 抽牌 / 回合开始效果
    s.player.energy = this.energyPerTurn();
    let n = 5;
    if (this.hasRelic('boss_energy_plus_1_draw_minus_1')) n -= 1;
    if (!first && this.hasRelic('every_3_turns_draw_2') && s.turn % 3 === 0) {
      n += 2;
      this.emitRelicSpecial('every_3_turns_draw_2', `第 ${s.turn} 回合额外抽 2 张牌`);
    }
    if (first && affix === 'arcane_haste') {
      s.player.energy += 1;
      n += 1;
      this.log('天象「星轨加速」：第 1 回合额外 +1 能量并多抽 1 牌');
      this.emit({ kind: 'celestial_trigger', title: '星轨加速', detail: '第 1 回合 +1 能量，多抽 1 张牌' });
    }
    if (first) {
      // 第 1 回合先抽满起手 5 张，再触发 battle_start 与 turn_start，防止 battle_start 的 scry 误弃固有起手牌
      yield* this.drawCards(n);
      if (affix === 'gilded_pact') {
        this.addCardTo('coin_token', 'hand');
        this.log('天象「星币密约」：开局将 1 张「星币」加入手牌');
        this.emit({ kind: 'celestial_trigger', title: '星币密约', detail: '开局加入 1 张 0 费「星币」' });
      }
      if (this.hasRelic('purify_need_minus_1')) this.emitRelicSpecial('purify_need_minus_1');
      if (this.hasRelic('boss_energy_plus_1_draw_minus_1')) this.emitRelicSpecial('boss_energy_plus_1_draw_minus_1');
      if (this.hasRelic('boss_energy_plus_1_purify_plus_1')) this.emitRelicSpecial('boss_energy_plus_1_purify_plus_1');
      if (this.hasRelic('boss_energy_plus_1_no_campfire_rest')) this.emitRelicSpecial('boss_energy_plus_1_no_campfire_rest');
      yield* this.fire('battle_start', baseCtx());
      if (!s.over) yield* this.fire('turn_start', baseCtx());
      if (s.over) return;
    } else {
      if (affix === 'arcane_haste' && s.turn >= 4) {
        const targets = this.aliveEnemies().filter((en) => !en.purifiedPhase);
        if (targets.length) {
          for (const en of targets) this.applyToEnemy(en, 'sharpness', 1);
          this.log('天象「星轨加速」：未净化敌人获得 1 层锋锐');
          this.emit({ kind: 'celestial_trigger', title: '星轨加速', detail: '未净化敌人 +1 锋锐' });
        }
      }
      if (act === 3 && s.turn % 3 === 0) {
        for (const en of this.aliveEnemies()) {
          if (!en.purifiedPhase) this.applyToEnemy(en, 'sharpness', 1);
        }
        this.addCardTo('status_mist', 'discard');
        this.log('第 3 幕法则「高塔回环」：未净化敌人 +1 锋锐，弃牌堆洗入 1 张「迷雾」');
        this.emit({ kind: 'celestial_trigger', title: '高塔回环', detail: '未净化敌 +1 锋锐，洗入 1 张「迷雾」' });
      }
      yield* this.fire('turn_start', baseCtx());
      if (s.over) return;
      yield* this.drawCards(n);
    }
  }

  /** 打出一张牌。target 为敌人 uid，chosenSuit 为 ChatGPT 首牌预选花色（可选）。 */
  *playCard(uid: number, target?: number, chosenSuit?: RealSuit): Gen {
    const s = this.s;
    const card = s.hand.find((c) => c.uid === uid);
    if (!card) return;
    const chk = this.canPlay(card);
    if (!chk.ok) return;
    const rc = this.rc(card);
    const costPaid = this.cardCost(card);
    s.player.energy -= costPaid;
    s.hand.splice(s.hand.indexOf(card), 1);
    const wasFirstCardPlayed = s.firstCardPlayed;
    let suit = this.effSuit(card);
    // ChatGPT 主命：每回合第 1 张牌可视为任意花色
    if (!wasFirstCardPlayed && this.hasSpecial('chatgpt_first_card_any_suit')) {
      const opts = SUITS.filter((x) => x !== s.forbid);
      if (chosenSuit && opts.includes(chosenSuit)) {
        suit = chosenSuit;
      } else {
        const ans = (yield { kind: 'suit', title: `万象启示：${rc.name} 视为哪种花色？`, options: opts, card }) as RealSuit;
        if (ans && opts.includes(ans)) suit = ans;
      }
    }
    s.firstCardPlayed = true;
    this.log(`打出 ${rc.name}${suit !== 'none' ? `（${SUIT_NAME[suit]}）` : ''}`);
    if (target == null || !s.enemies.find((e) => e.uid === target && e.alive)) target = this.aliveEnemies()[0]?.uid;
    const dest: 'discard' | 'exhaust' | 'power' = rc.type === 'power' ? 'power' : rc.keywords.includes('exhaust') ? 'exhaust' : 'discard';
    const isSpecialHolo = (rc.def.pool === 'character' && rc.def.rarity === 'rare') || rc.def.pool === 'legend' || rc.def.rarity === 'legend';
    const resolvedTargetUid = this.needsTarget(rc.effects) ? target : undefined;
    this.emit({
      kind: 'card_play',
      uid: card.uid,
      id: card.id,
      name: rc.name,
      suit,
      cardType: rc.type,
      rarity: rc.def.rarity,
      owner: rc.def.owner,
      targetUid: resolvedTargetUid,
      targetEnemyUid: resolvedTargetUid,
      exhaust: dest === 'exhaust',
      isSpecialHolo,
      dest,
    });
    // 契约
    const contract = rc.keywords.find((k) => k.startsWith('contract:'));
    if (contract) yield* this.loseHp(Number(contract.split(':')[1]));
    if (s.over) return;
    // 第 1 幕法则：初启星辉
    if (!wasFirstCardPlayed && this.act() === 1 && suit !== 'none' && this.aliveEnemies().some((en) => en.suit === suit)) {
      this.log('第 1 幕法则「初启星辉」：首牌同敌元素，获得 2 点格挡');
      this.emit({ kind: 'celestial_trigger', title: '初启星辉', detail: '首牌同敌元素，+2 格挡' });
      yield* this.gainBlock(2, baseCtx());
      if (s.over) return;
    }
    // 连打
    let chainBonus = 0;
    let reached = 0;
    if (suit !== 'none') {
      const rs = suit as RealSuit;
      if (s.chainSuit === rs && s.chainCount > 0) s.chainCount += 1;
      else if (s.chainCount > 0 && s.chainSuit !== rs && !s.bridgeUsed && this.hasRelic('first_suit_switch_keeps_chain')) {
        s.bridgeUsed = true;
        s.chainCount += 1;
        this.emitRelicSpecial('first_suit_switch_keeps_chain', `延续连打计数至${SUIT_NAME[rs]}（×${s.chainCount}）`);
      } else if (s.chainSuit === rs) s.chainCount += 1;
      else s.chainCount = 1;
      s.chainSuit = rs;
      chainBonus = this.chainBonusFor(s.chainCount);
      reached = s.chainCount;
      if (reached === 2 && this.hasRelic('chain_starts_at_tier_3')) {
        this.emitRelicSpecial('chain_starts_at_tier_3', '连打第 2 张即享第 3 阶加成（+3）');
      }
      if (reached >= 2) this.emit({ kind: 'chain_up', suit: rs, count: reached, bonus: chainBonus });
      s.suitsPlayedTurn[rs] = (s.suitsPlayedTurn[rs] ?? 0) + 1;
      // 满潮溢流：连打达到第 3 张时额外抽 1 牌（每回合限 1 次）
      if (reached >= 3 && this.affix() === 'tide_surge' && !s.tideSurgeDrawnTurn) {
        s.tideSurgeDrawnTurn = true;
        this.log('天象「满潮溢流」：连打达到第 3 张，额外抽 1 张牌');
        this.emit({ kind: 'celestial_trigger', title: '满潮溢流', detail: '连打达到第 3 张，额外抽 1 牌' });
        yield* this.drawCards(1);
        if (s.over) return;
      }
      // 王后 / 国王：非元素花色连打到第 3 张
      if (reached === 3) {
        for (const en of this.aliveEnemies()) {
          const sp = this.specialOf(en);
          if ((sp === 'court_queen' || sp === 'court_king') && en.suit !== rs && !en.courtFlag) {
            en.courtFlag = true;
            if (sp === 'court_queen') {
              en.block += 6;
              this.emit({ kind: 'enemy_block', enemyUid: en.uid, amount: 6 });
            } else this.applyToEnemy(en, 'sharpness', 1);
            this.log(`${en.name} 对异色连打作出反应：${sp === 'court_queen' ? '+6 格挡' : '+1 锋锐'}`);
          }
        }
      }
      // 净化进度
      for (const en of this.aliveEnemies()) if (en.suit === rs) yield* this.addProgress(en, 1);
    }
    const refluxSmall = rc.keywords.includes('reflux') && s.hand.length < 4;
    const chant = rc.keywords.includes('chant') ? 2 * s.powersPlayed : 0;
    const growth = rc.keywords.includes('charge') ? card.charge * (this.hasSpecial('claude_steady_stance') ? 3 : CHARGE_GROWTH) : 0;
    const prismDouble = this.affix() === 'prism_echo' && !s.prismEchoUsedTurn && costPaid >= 2;
    if (prismDouble) {
      s.prismEchoUsedTurn = true;
      this.log(`天象「棱镜回声」：${rc.name} 触发 2 次`);
      this.emit({ kind: 'celestial_trigger', title: '棱镜回声', detail: `${rc.name} 触发 2 次` });
    }
    const times = (s.doubleNext ? 2 : 1) + (prismDouble ? 1 : 0);
    s.doubleNext = false;
    for (let t = 0; t < times; t++) {
      const ctx = baseCtx({ isCard: true, card, rc, suit, target, chainBonus, flat: chant + growth });
      yield* this.exec(rc.effects, ctx);
      if (s.over) break;
      const shouldReflux = t === 0 ? refluxSmall : rc.keywords.includes('reflux') && s.hand.length < 4;
      if (shouldReflux) yield* this.drawCards(1);
      if (s.over) break;
    }
    // 去向
    if (rc.type === 'power') {
      s.powersPlayed += times;
    } else if (rc.keywords.includes('exhaust')) {
      yield* this.exhaustCard(card);
    } else s.discard.push(card);
    s.cardsPlayedTurn += 1;
    s.totalCardsPlayed += 1;
    if (s.over) return this.syncRng();
    if (this.hasRelic('every_10_cards_damage_all_10') && s.totalCardsPlayed % 10 === 0) {
      this.emitRelicSpecial('every_10_cards_damage_all_10', '累计打出 10 张牌：敌方全体 10 点伤害');
      this.log('星环：对所有敌人造成 10 点伤害');
      for (const en of this.aliveEnemies()) {
        this.hitEnemy(en, this.calcPlayerDamage(10, en, baseCtx()), undefined, undefined, { aoe: true, hitIndex: 0, hitCount: 1 });
      }
    }
    const pctx = baseCtx({ target });
    yield* this.fire('card_played', pctx);
    if (rc.type === 'power') {
      for (let t = 0; t < times; t++) yield* this.fire('power_played', pctx);
    } else {
      yield* this.fire(`${rc.type}_played`, pctx);
    }
    if (suit !== 'none') yield* this.fire(`suit_played:${suit}`, pctx);
    if (reached >= 2) yield* this.fire(`chain_reached:${reached}`, pctx);
    if (rc.type === 'power') {
      for (let t = 0; t < times; t++) {
        s.powers.push({ uid: t === 0 ? card.uid : s.uidSeq++, id: card.id, up: card.up });
      }
    }
    this.syncRng();
  }

  *useRune(slot: number, target?: number): Gen {
    const s = this.s;
    const rid = s.runes[slot];
    if (!rid || s.over) return;
    const def = this.db.runeById.get(rid);
    if (!def) return;
    if (def.special === 'reveal_next_layer_veil') return; // 地图阶段使用
    s.runes[slot] = null;
    this.log(`捏碎符石：${def.name}`);
    if (target == null || !s.enemies.find((e) => e.uid === target && e.alive)) target = this.aliveEnemies()[0]?.uid;
    switch (def.special) {
      case 'reverse_hourglass': {
        const n = s.hand.length;
        for (const c of [...s.hand]) yield* this.discardFromHand(c);
        yield* this.drawCards(n);
        break;
      }
      case 'double_next_card':
        s.doubleNext = true;
        break;
      case 'zero_enemy_attack_intent': {
        const en = s.enemies.find((e) => e.uid === target);
        if (en) en.zeroAttack = true;
        break;
      }
      case 'hand_suit_sword':
      case 'hand_suit_cup':
      case 'hand_suit_wand':
      case 'hand_suit_coin':
        s.handSuit = def.special.replace('hand_suit_', '') as RealSuit;
        break;
    }
    yield* this.exec(def.effects, baseCtx({ target }));
    this.syncRng();
  }

  *endTurn(): Gen {
    const s = this.s;
    if (s.over) return;
    // 回合结束效果
    yield* this.fire('turn_end', baseCtx());
    if (s.over) return this.syncRng();
    for (const en of this.aliveEnemies()) {
      if (this.specialOf(en) === 'court_knight' && !(s.suitsPlayedTurn[en.suit] > 0)) {
        this.applyToEnemy(en, 'sharpness', 1);
        this.log(`${en.name} 因你没打出${SUIT_NAME[en.suit]}牌而获得 1 层锋锐`);
      }
    }
    if (this.affix() === 'ember_forge') {
      this.log('天象「余烬淬火」：回合结束受到 2 点伤害');
      this.emit({ kind: 'celestial_trigger', title: '余烬淬火', detail: '回合末受到 2 点伤害（格挡可挡）' });
      this.playerTakeAttack(2);
      if (s.over) return this.syncRng();
    }
    // 手牌处理
    const keep: CardInst[] = [];
    for (const card of [...s.hand]) {
      const rc = this.rc(card);
      if (rc.keywords.includes('charge')) {
        card.charge += 1;
        s.chargeTotal += 1;
        keep.push(card);
      } else if (rc.keywords.includes('retain')) keep.push(card);
      else if (rc.keywords.includes('ethereal')) {
        s.hand.splice(s.hand.indexOf(card), 1);
        yield* this.exhaustCard(card);
        continue;
      } else {
        s.discard.push(card);
      }
      s.hand.splice(s.hand.indexOf(card), 1);
    }
    s.hand = keep;
    if (s.over) return this.syncRng();
    const act2Penalty = this.act() === 2 && !!s.celestialSuit && !(s.suitsPlayedTurn[s.celestialSuit] > 0);
    const act2Suit = s.celestialSuit;
    const p = s.player.st;
    p.vulnerable = Math.max(0, p.vulnerable - 1);
    p.weak = Math.max(0, p.weak - 1);
    p.frail = Math.max(0, p.frail - 1);
    s.chainCount = 0;
    s.chainSuit = null;
    s.forbid = null;
    s.handSuit = null;
    s.doubleNext = false;
    for (const en of s.enemies) en.progress = 0;
    // 敌人回合
    if (this.aliveEnemies().length) {
      this.emit({ kind: 'turn_banner', side: 'enemy', turn: s.turn });
      if (act2Penalty && act2Suit) {
        this.log(`第 2 幕法则「逆潮轮转」：本回合未打出${SUIT_NAME[act2Suit]}牌，存活敌人获得 3 点格挡`);
        this.emit({ kind: 'celestial_trigger', title: '逆潮轮转', detail: `未打出${SUIT_NAME[act2Suit]}牌，敌方全体 +3 格挡` });
      }
    }
    for (const en of s.enemies) {
      if (!en.alive || s.over) continue;
      // 1. 格挡清零（钱币四保留一半；铁壁对垒最多保留 6 点，取较大值）
      const halfEnBlk = this.specialOf(en) === 'coin_four_hoard' && !en.purifiedTurn ? Math.floor(en.block / 2) : 0;
      const bastionEnBlk = this.affix() === 'iron_bastion' ? Math.min(en.block, 6) : 0;
      en.block = Math.max(halfEnBlk, bastionEnBlk);
      if (act2Penalty) {
        en.block += 3;
        this.emit({ kind: 'enemy_block', enemyUid: en.uid, amount: 3 });
      }
      // 2. 潮汐 +1
      if (en.st.tide > 0) {
        this.applyToEnemy(en, 'tide', 1);
        if (!en.alive) continue;
      }
      // 3. 行动
      this.enemyAct(en);
      if (s.over) break;
      // 减益递减
      en.st.vulnerable = Math.max(0, en.st.vulnerable - 1);
      en.st.weak = Math.max(0, en.st.weak - 1);
      en.st.frail = Math.max(0, en.st.frail - 1);
      // 4. 下回合意图
      if (en.alive) this.rollIntent(en);
    }
    if (s.over) return this.syncRng();
    yield* this.startPlayerTurn(false);
    this.syncRng();
  }

  enemyAct(en: EnemyState) {
    const def = this.enemyDef(en);
    if (!en.intent) this.rollIntent(en);
    const info = this.intentInfo(en);
    const mv = def.moves[en.intent!.moveIdx];
    this.log(`${en.name}：${mv.name}`);
    this.emit({
      kind: 'enemy_act',
      enemyUid: en.uid,
      enemyName: en.name,
      intent: info.intent,
      moveName: mv.name,
      dmg: info.dmg,
      hits: info.hits,
      block: info.block,
    });
    for (const e of mv.effects) {
      if (this.s.over || !en.alive) return;
      const h = ENEMY_OPS[e.op];
      if (!h) throw new Error(`未实现的敌人 op：${e.op}`);
      h(this, en, e);
    }
    if (def.special.id === 'tower_layers') {
      const idx = en.intent!.moveIdx;
      en.layers = idx >= def.moves.length - 1 ? 0 : idx + 1;
    }
  }

  rollIntent(en: EnemyState) {
    const def = this.enemyDef(en);
    const rng = this.rng();
    let idx: number;
    if (def.pattern === 'sequence') {
      idx = en.seqIdx % def.moves.length;
      en.seqIdx += 1;
    } else {
      const h = en.history;
      const banned = h.length >= 2 && h[h.length - 1] === h[h.length - 2] ? h[h.length - 1] : -1;
      const cands = def.moves.map((_, i) => i).filter((i) => i !== banned);
      idx = rng.weighted(cands, (i) => def.moves[i].weight ?? 1);
    }
    en.history.push(idx);
    if (en.history.length > 4) en.history.shift();
    const intent: Intent = { moveIdx: idx };
    const mv = def.moves[idx];
    const sp = def.special.id;
    if (idx === 0 && (sp === 'chariot_unbridled' || sp === 'chariot_rampage' || sp === 'chariot_runaway')) {
      const [lo, hi] = sp === 'chariot_unbridled' ? [2, 4] : sp === 'chariot_rampage' ? [2, 5] : [3, 5];
      intent.hits = rng.int(lo, hi);
    }
    const fb = mv.effects.find((e) => e.op === 'forbid_suit');
    if (fb) intent.forbid = fb.suit === 'random' ? rng.pick(['sword', 'cup', 'coin'] as RealSuit[]) : fb.suit === 'most_played' ? 'most_played' : fb.suit;
    en.intent = intent;
  }

  /** 战斗结果摘要（给 run 层发奖励） */
  summary() {
    return this.s.enemies.map((en) => {
      const def = this.enemyDef(en);
      let reward = def.purify_reward;
      const sp = def.special.id;
      if (sp && sp.startsWith('court_')) reward = `${en.suit}_${sp.replace('court_', '')}`;
      return {
        defId: en.defId, tier: en.tier, purified: en.purifiedEver, latePurified: en.purifiedLatePhase,
        phase: en.phase, reward, special: sp, killedTurn: en.killedTurn, alive: en.alive,
      };
    });
  }
}

/** 同步驱动 generator，用 chooser 回答所有选择 */
export function drive(g: Gen, chooser: (ch: Choice) => Answer) {
  let r = g.next();
  while (!r.done) r = g.next(chooser(r.value));
}
