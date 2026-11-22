// npm run sim:run：全 3 幕完整通关模拟器 + 分幕真实进度遭遇遥测
import { writeFileSync } from 'node:fs';
import { fork } from 'node:child_process';
import { availableParallelism } from 'node:os';
import { fileURLToPath } from 'node:url';
import { dirname, join } from 'node:path';
import { getDB } from '../src/engine/content';
import { Combat, drive } from '../src/engine/combat';
import { RunManager } from '../src/engine/run';
import type { MapNode, ShopState, AltarState } from '../src/engine/run';
import { botChooser, botTurn } from '../src/engine/bot';
import type { Effect, EventDef, RealSuit, RelicDef } from '../src/engine/types';

const db = getDB();

function getArg(name: string): string | undefined {
  const prefix = `--${name}=`;
  for (const a of process.argv.slice(2)) {
    if (a.startsWith(prefix)) return a.slice(prefix.length);
  }
  return undefined;
}

const A0_RUNS = Number(getArg('a0') ?? process.env.SIM_A0 ?? 200);
const A5_RUNS = Number(getArg('a5') ?? process.env.SIM_A5 ?? 50);
const A10_RUNS = Number(getArg('a10') ?? process.env.SIM_A10 ?? 50);
const TEL_RUNS = Number(getArg('tel') ?? process.env.SIM_TEL ?? 10); // 每主命每遭遇场数（8×10=80）
const DEFAULT_WORKERS = Math.min(10, Math.max(1, availableParallelism() - 2));
const WORKERS = Math.max(1, Number(getArg('workers') ?? process.env.SIM_WORKERS ?? DEFAULT_WORKERS));
const CHAR_FILTER_RAW = getArg('chars') ?? process.env.SIM_CHARS ?? '';
const CHAR_FILTER = CHAR_FILTER_RAW.split(',').map((s) => s.trim()).filter(Boolean);
const NO_REPORT = process.argv.includes('--no-report') || CHAR_FILTER.length > 0;
const IS_WORKER = process.argv.includes('--worker');
const MAX_TURNS = 60;

// ---------------- 卡牌 / 遗物 / 符石 / 伴星 评分 ----------------

const RUNE_PRIORITY: Record<string, number> = {
  rune_purify_incense: 98,
  rune_sealing_amber: 95,
  rune_vita_nectar: 92,
  rune_starlight_dew: 90,
  rune_spring_stone: 88,
  rune_star_prism: 86,
  rune_twilight_opal: 84,
  rune_sharp_quartz: 80,
  rune_bastion_jade: 78,
  rune_coin_string: 74,
  rune_ember_firestone: 72,
  rune_iron_meteor: 70,
  rune_meteor_shard: 68,
  rune_ash_crystal: 62,
  rune_reverse_hourglass: 58,
  rune_wax_sword: 55,
  rune_wax_cup: 55,
  rune_wax_wand: 55,
  rune_wax_coin: 55,
  rune_veil_peek: 30,
};

function hasOp(effects: Effect[], op: string): boolean {
  for (const e of effects) {
    if (e.op === op) return true;
    if (e.op === 'if' && (hasOp(e.then ?? [], op) || hasOp(e.else ?? [], op))) return true;
    if (e.op === 'hook' && hasOp(e.effects ?? [], op)) return true;
  }
  return false;
}

function maxHits(effects: Effect[]): number {
  let h = 1;
  for (const e of effects) {
    if (e.op === 'damage' && (e.hits ?? 1) > h) h = e.hits ?? 1;
    if (e.op === 'if') h = Math.max(h, maxHits(e.then ?? []), maxHits(e.else ?? []));
  }
  return h;
}

function appliesStatus(effects: Effect[], st: string): boolean {
  for (const e of effects) {
    if (e.op === 'apply' && e.status === st) return true;
    if (e.op === 'if' && (appliesStatus(e.then ?? [], st) || appliesStatus(e.else ?? [], st))) return true;
    if (e.op === 'hook' && appliesStatus(e.effects ?? [], st)) return true;
  }
  return false;
}

function countSuitsInDeck(m: RunManager): Record<RealSuit, number> {
  const counts: Record<RealSuit, number> = { sword: 0, cup: 0, wand: 0, coin: 0 };
  for (const dc of m.r.deck) {
    const suit = (dc.suit ?? db.card(dc.id).suit) as string;
    if (suit === 'sword' || suit === 'cup' || suit === 'wand' || suit === 'coin') counts[suit] += 1;
  }
  return counts;
}

function hasEnergyRelic(m: RunManager): boolean {
  return m.r.relics.some((id) => {
    const sp = db.relicById.get(id)?.special;
    return sp === 'boss_energy_plus_1_draw_minus_1' || sp === 'boss_energy_plus_1_purify_plus_1' || sp === 'boss_energy_plus_1_no_campfire_rest';
  });
}

function scoreCardForRun(m: RunManager, cardId: string, up = false): number {
  const def = db.card(cardId);
  if (def.type === 'curse' || def.type === 'status') return -100;
  const main = db.charById.get(m.r.mainId)!;
  const suitCounts = countSuitsInDeck(m);
  const copies = m.r.deck.filter((d) => d.id === cardId).length;
  const highCostCount = m.r.deck.filter((d) => db.card(d.id).cost >= 2).length;

  let sc = 0;
  if (def.pool === 'legend') sc += 32;
  else if (def.rarity === 'rare') sc += 26;
  else if (def.rarity === 'uncommon') sc += 18;
  else if (def.rarity === 'common') sc += 12;

  if (def.owner === m.r.mainId) sc += 10;
  if (def.suit === main.suit) sc += 10;
  else if (def.suit === 'none') sc += 6;
  else if (suitCounts[def.suit as RealSuit] <= 2 && def.cost <= 1) sc += 8; // 保持跨花色净化覆盖

  if (up) sc += 7;
  if (def.cost === 0) sc += 6;
  if (def.cost >= 2) {
    if (!hasEnergyRelic(m) && highCostCount >= 4) sc -= 12;
    else if (highCostCount >= 6) sc -= 8;
  }

  // 关键通用机制加分
  if (hasOp(def.effects, 'draw')) sc += 6;
  if (hasOp(def.effects, 'energy')) sc += 6;
  if (hasOp(def.effects, 'purify_progress')) sc += 6;
  if (appliesStatus(def.effects, 'vulnerable') || appliesStatus(def.effects, 'weak')) sc += 5;
  if (def.keywords.includes('reflux')) sc += 5;

  // 主命流派契合度
  switch (m.r.mainId) {
    case 'gemini':
      if (maxHits(def.effects) >= 2) sc += 12;
      if (appliesStatus(def.effects, 'sharpness')) sc += 10;
      if (def.suit === 'sword' && def.cost <= 1) sc += 5;
      break;
    case 'glm':
      if (appliesStatus(def.effects, 'mark')) sc += 11;
      if (hasOp(def.effects, 'verdict')) sc += 12;
      break;
    case 'kimi':
      if (appliesStatus(def.effects, 'tide')) sc += 12;
      if (def.suit === 'cup') sc += 5;
      break;
    case 'deepseek':
      if (def.keywords.includes('reflux')) sc += 9;
      if (def.cost === 0) sc += 6;
      if (hasOp(def.effects, 'discard')) sc += 4;
      break;
    case 'chatgpt':
      if (def.type === 'power') sc += 14;
      if (def.keywords.includes('chant')) sc += 9;
      break;
    case 'claude':
      if (def.keywords.includes('charge')) sc += 11;
      if (def.keywords.includes('retain')) sc += 7;
      if (hasOp(def.effects, 'block')) sc += 5;
      break;
    case 'grok':
      if (def.keywords.includes('contract:1')) sc += 5;
      if (hasOp(def.effects, 'block') || hasOp(def.effects, 'heal')) sc += 6;
      if (maxHits(def.effects) >= 2) sc += 8;
      if (appliesStatus(def.effects, 'sharpness')) sc += 8;
      break;
    case 'qwen':
      if (def.effects.some((e) => e.op === 'create' && e.card_id === 'coin_token')) sc += 11;
      if (hasOp(def.effects, 'scry')) sc += 7;
      if (def.suit === 'coin' && def.cost <= 1) sc += 5;
      break;
  }

  // 避免重复冗余（能力牌最多拿 1 张同名，其他牌第 2 张起减分）
  if (def.type === 'power' && copies >= 1) sc -= 22;
  else if (copies >= 1) sc -= copies * 6;

  return sc;
}

function pickCardThreshold(deckLen: number): number {
  if (deckLen <= 13) return 14;
  if (deckLen <= 16) return 20;
  if (deckLen <= 18) return 26;
  if (deckLen <= 20) return 34;
  return 44;
}

function scoreRelic(m: RunManager, relicId: string): number {
  const def: RelicDef | undefined = db.relicById.get(relicId);
  if (!def) return 0;
  let sc = def.rarity === 'rare' ? 35 : def.rarity === 'shop' ? 28 : def.rarity === 'uncommon' ? 24 : 18;
  switch (def.id) {
    case 'relic_empress_mirror': sc += m.r.act <= 2 ? 18 : 2; break;
    case 'relic_full_chalice': sc += 16; break;
    case 'relic_four_winds_compass': sc += 16; break;
    case 'relic_starforge_anvil': sc += 14; break;
    case 'relic_astrolabe_four': sc += 15; break;
    case 'relic_empty_mirror': sc += m.r.mainId === 'deepseek' ? 18 : 10; break;
    case 'relic_ember': sc += 14; break;
    case 'relic_silver_moon': sc += 12; break;
    case 'relic_scales': sc += 12; break;
    case 'relic_wind_feather': sc += m.r.mainId === 'gemini' || m.r.mainId === 'grok' ? 16 : 10; break;
    case 'relic_stone_shield': sc += 11; break;
    case 'relic_whetstone_edge': sc += 12; break;
    case 'relic_mist_bell': sc += 12; break;
    case 'relic_solar_corona': sc += 13; break;
    case 'relic_twin_seal': sc += 12; break;
    case 'relic_bridge_star': sc += 11; break;
    case 'relic_chant_candle': sc += m.r.mainId === 'chatgpt' ? 18 : 6; break;
    case 'relic_blood_thorn':
    case 'relic_obsidian_thorn': sc += m.r.mainId === 'grok' ? 16 : 4; break;
  }
  return sc;
}

function scoreBossRelic(m: RunManager, relicId: string): number {
  if (relicId === 'relic_world_axis') {
    const drawCards = m.r.deck.filter((d) => hasOp(db.card(d.id).effects, 'draw')).length;
    return 30 + drawCards * 3 - (m.r.deck.length >= 20 ? 6 : 0);
  }
  if (relicId === 'relic_reversed_crown') {
    const bonus = (m.r.mainId === 'chatgpt' ? 12 : 0) + (m.hasRelicSpecial('purify_need_minus_1') ? 10 : 0);
    return 24 + bonus;
  }
  if (relicId === 'relic_fool_boots') {
    const hasHeal = m.hasRelicSpecial('heal_on_battle_end_4') || m.r.companions.some((c) => c.id === 'deepseek');
    const hpOk = m.r.hp >= m.r.maxHp * 0.72;
    return (hasHeal ? 32 : hpOk ? 18 : 10) + (hpOk && hasHeal ? 6 : 0) - (m.r.ascension >= 5 ? 6 : 0);
  }
  return 20;
}

function pickWorstCardToRemove(m: RunManager): number | null {
  if (m.r.deck.length <= 6) return null;
  const curses = m.r.deck.filter((d) => db.card(d.id).type === 'curse');
  if (curses.length) {
    curses.sort((a, b) => (b.id === 'curse_obsession' || b.id === 'curse_oblivion' ? 1 : 0) - (a.id === 'curse_obsession' || a.id === 'curse_oblivion' ? 1 : 0));
    return curses[0].uid;
  }
  const suitCounts = countSuitsInDeck(m);
  const basics = m.r.deck.filter((d) => db.card(d.id).pool === 'basic' && !d.up);
  if (basics.length) {
    const mainSuit = db.charById.get(m.r.mainId)!.suit;
    // 保留每个花色至少 2 张，优先删多余的基础牌（尤其是攻击，且尽量保留至少 1-2 张各副花色用于净化）
    basics.sort((a, b) => {
      const ca = db.card(a.id);
      const cb = db.card(b.id);
      const sa = (ca.suit === mainSuit ? -5 : 0) + (suitCounts[ca.suit as RealSuit] >= 3 ? 10 : 0) + (ca.type === 'attack' ? 3 : 0);
      const sb = (cb.suit === mainSuit ? -5 : 0) + (suitCounts[cb.suit as RealSuit] >= 3 ? 10 : 0) + (cb.type === 'attack' ? 3 : 0);
      return sb - sa;
    });
    return basics[0].uid;
  }
  // 无基础牌时删评分最低的普通牌
  const cands = m.r.deck
    .filter((d) => db.card(d.id).rarity === 'common')
    .sort((a, b) => scoreCardForRun(m, a.id, a.up) - scoreCardForRun(m, b.id, b.up));
  return cands.length ? cands[0].uid : null;
}

function scoreUpgradeCandidate(m: RunManager, dc: { id: string; up: boolean }): number {
  const def = db.card(dc.id);
  const up = def.upgrade!;
  let sc = 0;
  if (up.cost < def.cost) sc += 25;
  if (def.rarity === 'rare' || def.pool === 'legend') sc += 22;
  else if (def.rarity === 'uncommon') sc += 15;
  else if (def.owner === m.r.mainId && def.rarity === 'basic') sc += 13;
  else if (def.pool === 'basic') sc += 2;
  else sc += 10;
  if (def.type === 'power') sc += 8;
  if (def.suit === db.charById.get(m.r.mainId)!.suit) sc += 5;
  return sc;
}

function pickBestUpgradeUid(m: RunManager): number | null {
  const cands = m.r.deck.filter((d) => m.canUpgrade(d));
  if (!cands.length) return null;
  cands.sort((a, b) => scoreUpgradeCandidate(m, b) - scoreUpgradeCandidate(m, a));
  return cands[0].uid;
}

function addOrUpgradeRune(m: RunManager, runeId: string) {
  m.ensureRuneSlots();
  if (m.addRune(runeId)) return;
  const newP = RUNE_PRIORITY[runeId] ?? 50;
  let worstIdx = -1;
  let worstP = newP;
  m.r.runes.forEach((id, i) => {
    const p = id ? (RUNE_PRIORITY[id] ?? 50) : -1;
    if (p < worstP) {
      worstP = p;
      worstIdx = i;
    }
  });
  if (worstIdx >= 0) m.r.runes[worstIdx] = runeId;
}

// ---------------- 战斗内符石智能释放（不修改 bot.ts） ----------------

function useRuneInCombat(c: Combat, slot: number, target?: number) {
  drive(c.useRune(slot, target), botChooser(c));
}

function maybeUseRunesBeforeTurn(c: Combat, tier: 'normal' | 'elite' | 'boss') {
  if (c.s.over) return;
  const p = c.s.player;
  const alive = c.aliveEnemies();
  if (!alive.length) return;
  const isBoss = tier === 'boss';
  const isElite = tier === 'elite';
  const hardFight = isBoss || isElite;

  for (let pass = 0; pass < 3; pass++) {
    let usedAny = false;
    for (let slot = 0; slot < c.s.runes.length; slot++) {
      const rid = c.s.runes[slot];
      if (!rid || c.s.over) continue;

      if (rid === 'rune_vita_nectar') {
        const missing = p.maxHp - p.hp;
        if (missing >= 15 || (hardFight && p.hp <= p.maxHp * 0.55 && missing >= 8)) {
          useRuneInCombat(c, slot);
          usedAny = true;
          break;
        }
      }

      if (rid === 'rune_purify_incense') {
        if (isBoss) {
          const boss = alive.find((e) => e.tier === 'boss') ?? alive[0];
          const sp = c.specialOf(boss);
          const wantWorldP2 = sp === 'world_endless_loop' && boss.phase >= 2 && !boss.purifiedPhase;
          const wantTower = sp === 'tower_layers' && boss.layers >= 3 && !boss.purifiedPhase;
          const wantDeath = sp === 'death_refuse_end' && !boss.purifiedPhase && (boss.phase >= 2 || c.incomingDamage() >= 15);
          const wantOther = sp !== 'world_endless_loop' && sp !== 'tower_layers' && sp !== 'death_refuse_end' && !boss.purifiedPhase;
          if (wantWorldP2 || wantTower || wantDeath || wantOther) {
            useRuneInCombat(c, slot, boss.uid);
            usedAny = true;
            break;
          }
        } else if (isElite) {
          const el = alive.find((e) => !e.purifiedPhase);
          if (el && (c.s.forbid !== null || el.st.sharpness >= 2 || c.incomingDamage() >= 16)) {
            useRuneInCombat(c, slot, el.uid);
            usedAny = true;
            break;
          }
        } else {
          const dangerous = alive.find((e) => !e.purifiedPhase && c.intentInfo(e).dmg * c.intentInfo(e).hits >= 16);
          if (dangerous && (p.hp <= 28 || c.incomingDamage() - p.block >= 18)) {
            useRuneInCombat(c, slot, dangerous.uid);
            usedAny = true;
            break;
          }
        }
      }

      if (rid === 'rune_sealing_amber') {
        const topThreat = [...alive]
          .filter((e) => !e.zeroAttack)
          .map((e) => ({ e, tot: c.intentInfo(e).dmg * c.intentInfo(e).hits }))
          .sort((a, b) => b.tot - a.tot)[0];
        if (topThreat && topThreat.tot >= (hardFight ? 14 : 18) && (hardFight || topThreat.tot >= p.hp * 0.4)) {
          useRuneInCombat(c, slot, topThreat.e.uid);
          usedAny = true;
          break;
        }
      }

      const inc = c.incomingDamage();
      const urgentNormal = !hardFight && (inc - p.block >= 16 || p.hp <= 26);

      if ((hardFight && c.s.turn === 1) || urgentNormal) {
        if (rid === 'rune_sharp_quartz' || rid === 'rune_bastion_jade' || rid === 'rune_twilight_opal') {
          useRuneInCombat(c, slot);
          usedAny = true;
          break;
        }
      }

      if (isBoss || (isElite && (c.s.turn === 1 || inc >= 16)) || urgentNormal) {
        if (rid === 'rune_starlight_dew' || rid === 'rune_spring_stone' || rid === 'rune_star_prism' || rid === 'rune_coin_string') {
          useRuneInCombat(c, slot);
          usedAny = true;
          break;
        }
        if (rid === 'rune_iron_meteor' && inc - p.block >= 10) {
          useRuneInCombat(c, slot);
          usedAny = true;
          break;
        }
        if (rid === 'rune_ember_firestone') {
          const target = [...alive].sort((a, b) => a.hp - b.hp)[0];
          if (target && (target.hp <= 22 || isBoss || urgentNormal)) {
            useRuneInCombat(c, slot, target.uid);
            usedAny = true;
            break;
          }
        }
        if (rid === 'rune_meteor_shard' && (alive.length >= 2 || isBoss || urgentNormal)) {
          useRuneInCombat(c, slot);
          usedAny = true;
          break;
        }
        if (rid === 'rune_wax_sword' || rid === 'rune_wax_cup' || rid === 'rune_wax_wand' || rid === 'rune_wax_coin') {
          const suit = rid.replace('rune_wax_', '') as RealSuit;
          if (!c.s.handSuit && c.s.hand.length >= 3 && alive.some((e) => !e.purifiedPhase && e.suit === suit)) {
            useRuneInCombat(c, slot);
            usedAny = true;
            break;
          }
        }
        if (rid === 'rune_ash_crystal' && c.s.hand.some((h) => ['status', 'curse'].includes(c.rc(h).type))) {
          useRuneInCombat(c, slot);
          usedAny = true;
          break;
        }
      }
    }
    if (!usedAny) break;
  }
}

// ---------------- 战斗执行 ----------------

interface FightResult {
  win: boolean;
  turns: number;
  hpLost: number;
  purifiedCount: number;
  enemyCount: number;
  bossTrue: boolean;
  killedBy: string | null;
}

function runSingleCombat(
  ctx: ReturnType<RunManager['combatContext']>,
  deck: { id: string; up: boolean; suit?: RealSuit | null }[],
  hp: number,
  maxHp: number,
  enemyIds: string[],
  tier: 'normal' | 'elite' | 'boss',
  seed: number,
  runes: (string | null)[],
  useRunes: boolean,
): { c: Combat; res: FightResult } {
  const c = Combat.create(db, ctx, { deck, hp, maxHp, enemyIds, seed, runes });
  drive(c.start(), botChooser(c));
  while (!c.s.over && c.s.turn <= MAX_TURNS) {
    if (useRunes) maybeUseRunesBeforeTurn(c, tier);
    if (!c.s.over) botTurn(c);
  }
  const win = c.s.over === 'win';
  const sum = c.summary();
  const bossTrue = sum.some((e) => e.special === 'world_endless_loop' && (e.latePurified || (e.purified && e.phase === 1)));
  return {
    c,
    res: {
      win,
      turns: c.s.turn,
      hpLost: hp - (win ? c.s.player.hp : 0),
      purifiedCount: c.s.enemies.filter((e) => e.purifiedEver).length,
      enemyCount: c.s.enemies.length,
      bossTrue,
      killedBy: win ? null : (c.aliveEnemies()[0]?.defId ?? enemyIds[0]),
    },
  };
}

// ---------------- 节点决策（路线、事件、商店、星坛、篝火、伴星） ----------------

function scoreNodeBase(m: RunManager, n: MapNode): number {
  const hpRatio = m.r.hp / m.r.maxHp;
  const curses = m.r.deck.filter((d) => db.card(d.id).type === 'curse').length;
  const basics = m.r.deck.filter((d) => db.card(d.id).pool === 'basic').length;
  const upgradables = m.r.deck.filter((d) => m.canUpgrade(d)).length;

  let s = 0;
  switch (n.type) {
    case 'campfire':
      if (!m.canRest()) s = upgradables > 0 ? 11 : 2;
      else if (hpRatio < 0.45) s = 38;
      else if (hpRatio < 0.65) s = 22;
      else s = upgradables > 0 ? 14 : 6;
      break;
    case 'judgment':
      s = upgradables >= 2 ? 28 : upgradables === 1 ? 16 : 2;
      break;
    case 'sun':
      s = 23;
      break;
    case 'altar':
      s = 16 + (m.r.gold >= 130 ? 8 : 0);
      break;
    case 'temperance':
      s = curses > 0 ? 28 : basics >= 3 ? 16 : 9;
      break;
    case 'shop':
      if (m.r.gold >= 220) s = 22;
      else if (m.r.gold >= 120) s = 14;
      else if (m.r.gold >= 75 && (curses > 0 || basics >= 4)) s = 10;
      else s = -2;
      break;
    case 'hanged':
      if (hpRatio >= 0.68 && m.r.hp >= 42) s = 13;
      else if (hpRatio < 0.45) s = -10;
      else s = 3;
      break;
    case 'mystery':
      if (n.revealed && n.mystery) {
        if (n.mystery === 'sun') s = 22;
        else if (n.mystery === 'upright') s = 16;
        else if (n.mystery === 'altar') s = 16;
        else if (n.mystery === 'shop') s = m.r.gold >= 140 ? 14 : 4;
        else if (n.mystery === 'reversed') s = hpRatio >= 0.55 ? 10 : 1;
        else s = hpRatio >= 0.50 ? 9 : -4;
      } else {
        s = hpRatio >= 0.45 ? 13 : 4;
      }
      break;
    case 'elite': {
      const readyAct1 = m.r.act > 1 || (n.floor >= 6 && m.r.deck.length >= 12);
      if (hpRatio >= 0.72 && readyAct1) s = 24;
      else if (hpRatio >= 0.60 && readyAct1) s = 14;
      else if (hpRatio >= 0.50) s = 0;
      else s = -40;
      break;
    }
    case 'fight':
      s = hpRatio < 0.30 ? -6 : 8;
      break;
    case 'boss':
      s = 0;
      break;
  }

  if (n.affixId === 'gilded_pact' || n.affixId === 'twin_eclipse' || n.affixId === 'iron_bastion') s += 2;
  if (n.affixId === 'ember_forge' && hpRatio < 0.45) s -= 4;
  return s;
}

function chooseNextNode(m: RunManager): MapNode {
  const avail = m.availableNodes();
  if (avail.length <= 1) return avail[0];
  const memo = new Map<string, number>();
  const dp = (n: MapNode): number => {
    if (memo.has(n.id)) return memo.get(n.id)!;
    const base = scoreNodeBase(m, n);
    let bestChild = 0;
    if (n.next.length) {
      bestChild = -1e9;
      for (const nid of n.next) {
        const child = m.node(nid);
        if (child) bestChild = Math.max(bestChild, dp(child));
      }
      if (bestChild < -1e8) bestChild = 0;
    }
    const tot = base + bestChild * 0.92;
    memo.set(n.id, tot);
    return tot;
  };
  let best = avail[0];
  let bestVal = -1e9;
  for (const n of avail) {
    const v = dp(n);
    if (v > bestVal) {
      bestVal = v;
      best = n;
    }
  }
  return best;
}

function scoreEventOption(m: RunManager, ev: EventDef, oi: number): number {
  const opt = ev.options[oi];
  if (!m.optionAvailable(opt.outcomes)) return -9999;
  let sc = 0;
  let hpDelta = 0;
  for (const o of opt.outcomes) {
    switch (o.op) {
      case 'gain_gold': sc += o.n * 0.22; break;
      case 'lose_gold': sc -= o.n * 0.20; break;
      case 'heal': sc += Math.min(o.n, m.r.maxHp - m.r.hp) * 1.1; break;
      case 'lose_hp': hpDelta -= o.n; sc -= o.n * (m.r.hp < 35 ? 3.5 : 1.1); break;
      case 'max_hp':
        if (o.n > 0) sc += o.n * 1.6;
        else sc += o.n * 2.0; // o.n < 0
        break;
      case 'add_relic':
        sc += o.rarity === 'rare' ? 36 : o.rarity === 'uncommon' ? 26 : 18;
        break;
      case 'add_rune': sc += 11; break;
      case 'remove_card':
        sc += m.r.deck.some((d) => db.card(d.id).type === 'curse') ? 26 : m.r.deck.some((d) => db.card(d.id).pool === 'basic') ? 17 : 6;
        break;
      case 'upgrade_card':
        sc += Math.min(o.n ?? 1, m.r.deck.filter((d) => m.canUpgrade(d)).length) * (o.random ? 12 : 16);
        break;
      case 'add_card':
        if (o.pool === 'character') sc += o.rarity === 'rare' ? 28 : 20;
        else sc += o.rarity === 'rare' ? 22 : o.rarity === 'uncommon' ? 14 : 8;
        break;
      case 'add_curse':
        sc -= (o.card_id === 'curse_obsession' || o.card_id === 'curse_oblivion') ? 40 : 22;
        break;
      case 'fight': sc -= 20; break;
    }
  }
  if (m.r.hp + hpDelta < 22 && hpDelta < 0) sc -= 80;
  return sc;
}

function handleShop(m: RunManager, shop: ShopState) {
  // 1. 删诅咒
  if (!shop.removeUsed && m.r.gold >= shop.removePrice && m.r.deck.some((d) => db.card(d.id).type === 'curse')) {
    const uid = pickWorstCardToRemove(m);
    if (uid !== null) {
      m.r.gold -= shop.removePrice;
      m.removeCard(uid);
      m.r.removeCount += 1;
      shop.removeUsed = true;
    }
  }
  // 2. 买高价值铭章（优先皇后之镜）
  const mirror = shop.relics.find((r) => !r.sold && r.id === 'relic_empress_mirror');
  if (mirror && m.r.gold >= mirror.price && m.r.act <= 2) {
    m.r.gold -= mirror.price;
    m.addRelic(mirror.id);
    mirror.sold = true;
    // 更新剩余价格
    const mult = 0.8;
    for (const c of shop.cards) if (!c.sold) c.price = Math.round(c.price * mult);
    for (const r of shop.relics) if (!r.sold) r.price = Math.round(r.price * mult);
    for (const r of shop.runes) if (!r.sold) r.price = Math.round(r.price * mult);
    shop.removePrice = Math.round(shop.removePrice * mult);
  }
  const rankedRelics = shop.relics.filter((r) => !r.sold).sort((a, b) => scoreRelic(m, b.id) - scoreRelic(m, a.id));
  for (const rel of rankedRelics) {
    if (m.r.gold >= rel.price && scoreRelic(m, rel.id) >= 24) {
      m.r.gold -= rel.price;
      m.addRelic(rel.id);
      rel.sold = true;
      break;
    }
  }
  // 3. 删多余基础牌
  if (!shop.removeUsed && m.r.gold >= shop.removePrice && m.r.deck.filter((d) => db.card(d.id).pool === 'basic').length >= 3) {
    const uid = pickWorstCardToRemove(m);
    if (uid !== null) {
      m.r.gold -= shop.removePrice;
      m.removeCard(uid);
      m.r.removeCount += 1;
      shop.removeUsed = true;
    }
  }
  // 4. 买高契合卡牌（特惠优先）
  const rankedCards = shop.cards
    .filter((c) => !c.sold)
    .map((c) => ({ c, sc: scoreCardForRun(m, c.id, false) - c.price * 0.08 }))
    .sort((a, b) => b.sc - a.sc);
  for (const { c } of rankedCards) {
    if (m.r.gold >= c.price && scoreCardForRun(m, c.id, false) >= pickCardThreshold(m.r.deck.length)) {
      m.r.gold -= c.price;
      m.addCard(c.id);
      c.sold = true;
      break;
    }
  }
  // 5. 空符石槽买优质符石
  m.ensureRuneSlots();
  if (m.r.runes.includes(null)) {
    const bestRune = shop.runes
      .filter((r) => !r.sold)
      .sort((a, b) => (RUNE_PRIORITY[b.id] ?? 50) - (RUNE_PRIORITY[a.id] ?? 50))[0];
    if (bestRune && m.r.gold >= bestRune.price + 40 && (RUNE_PRIORITY[bestRune.id] ?? 50) >= 82) {
      m.r.gold -= bestRune.price;
      addOrUpgradeRune(m, bestRune.id);
      bestRune.sold = true;
    }
  }
}

function handleAltar(m: RunManager, altar: AltarState) {
  // 免费以牌易牌：拿最差基础/诅咒牌换最好的角色牌
  if (!altar.freeUsed && altar.items.some((i) => !i.sold) && m.r.deck.length > 1) {
    const bestItem = [...altar.items]
      .filter((i) => !i.sold)
      .sort((a, b) => scoreCardForRun(m, b.id, false) - scoreCardForRun(m, a.id, false))[0];
    const sacrificeUid = pickWorstCardToRemove(m);
    if (bestItem && sacrificeUid !== null && scoreCardForRun(m, bestItem.id, false) >= 16) {
      m.removeCard(sacrificeUid);
      m.addCard(bestItem.id);
      bestItem.sold = true;
      altar.freeUsed = true;
    }
  }
  // 星尘购入其余高分角色牌
  const rest = altar.items
    .filter((i) => !i.sold)
    .sort((a, b) => scoreCardForRun(m, b.id, false) - scoreCardForRun(m, a.id, false));
  for (const it of rest) {
    if (m.r.gold >= it.price && scoreCardForRun(m, it.id, false) >= pickCardThreshold(m.r.deck.length)) {
      m.r.gold -= it.price;
      m.addCard(it.id);
      it.sold = true;
    }
  }
}

function scoreCompanion(mainId: string, compId: string): number {
  const main = db.charById.get(mainId)!;
  const ch = db.charById.get(compId)!;
  const res = main.suit === ch.suit;
  let sc = res ? 14 : 0;
  switch (compId) {
    case 'chatgpt': sc += 22; break;
    case 'grok': sc += 18; break;
    case 'deepseek': sc += 15; break;
    case 'glm': sc += 13; break;
    case 'kimi': sc += 12; break;
    case 'claude': sc += 10; break;
    case 'gemini': sc += 10; break;
    case 'qwen': sc += 9; break;
  }
  return sc;
}

// ---------------- 单局全 3 幕模拟 ----------------

interface RunTelemetry {
  win: boolean;
  trueEnding: boolean;
  passA1: boolean;
  passA2: boolean;
  diedAct: number;
  diedFloor: number;
  killedBy: string | null;
  deckLen: number;
  relics: number;
  gold: number;
}

function simulateFullRun(mainId: string, ascension: number, seed: number): RunTelemetry {
  const m = RunManager.newRun(db, seed, ascension, mainId);
  let passA1 = false;
  let passA2 = false;
  let trueEnding = false;
  let diedAct = 0;
  let diedFloor = 0;
  let killedBy: string | null = null;

  const runCombatNode = (encId: string, tier: 'normal' | 'elite' | 'boss', ambush: boolean, affixId?: string | null): boolean => {
    const enc = db.encounterById.get(encId)!;
    m.ensureRuneSlots();
    const cSeed = m.rng().int(1, 0x7fffffff);
    const { c, res } = runSingleCombat(
      m.combatContext(affixId),
      m.r.deck.map((d) => ({ id: d.id, up: d.up, suit: d.suit ?? null })),
      m.r.hp,
      m.r.maxHp,
      enc.enemies,
      tier,
      cSeed,
      m.r.runes,
      true,
    );
    if (!res.win) {
      m.r.hp = 0;
      m.r.ending = 'dead';
      diedAct = m.r.act;
      diedFloor = m.currentFloor();
      killedBy = `${enc.name}（${res.killedBy}）`;
      return false;
    }
    m.r.hp = c.s.player.hp;
    m.r.maxHp = c.s.player.maxHp;
    if (m.hasRelicSpecial('heal_on_battle_end_4')) m.heal(4);
    m.r.gold += c.s.goldGained;
    m.r.runes = [...c.s.runes];

    const sum = c.summary();
    if (tier === 'boss' && m.r.act === 3 && res.bossTrue) trueEnding = true;
    const b = m.combatRewards(sum, tier, ambush, affixId);
    m.r.gold += b.gold;
    if (b.relic) m.addRelic(b.relic);

    // 选牌（克制膨胀）
    if (b.cardChoices.length) {
      let bestId: string | null = null;
      let bestUp = false;
      let bestSc = -1e9;
      b.cardChoices.forEach((cid, idx) => {
        const up = !!b.cardChoicesUp?.[idx];
        const sc = scoreCardForRun(m, cid, up);
        if (sc > bestSc) {
          bestSc = sc;
          bestId = cid;
          bestUp = up;
        }
      });
      const thresh = tier === 'boss' ? 12 : pickCardThreshold(m.r.deck.length);
      if (bestId && bestSc >= thresh) m.addCard(bestId, bestUp);
    }

    // 净化掉落正位/传说牌
    for (const eid of b.extraCards) {
      const def = db.card(eid);
      if (def.pool === 'legend' || scoreCardForRun(m, eid, false) >= pickCardThreshold(m.r.deck.length) - 2) {
        m.addCard(eid, false);
      }
    }

    if (b.rune) addOrUpgradeRune(m, b.rune);

    if (b.relicChoices.length) {
      const bestBossRelic = [...b.relicChoices].sort((a, bId) => scoreBossRelic(m, bId) - scoreBossRelic(m, a))[0];
      if (bestBossRelic && scoreBossRelic(m, bestBossRelic) >= 16) m.addRelic(bestBossRelic);
    }

    if (tier === 'boss') {
      const status = m.onBossBeaten(res.bossTrue);
      if (status === 'next') {
        if (m.r.act === 1) passA1 = true;
        if (m.r.act === 2) passA2 = true;
        const offers = m.companionOffer();
        const bestComp = [...offers].sort((a, bId) => scoreCompanion(m.r.mainId, bId) - scoreCompanion(m.r.mainId, a))[0];
        if (bestComp) m.addCompanion(bestComp);
        m.advanceAct();
      }
    }
    return true;
  };

  for (let step = 0; step < 50 && m.r.ending === null; step++) {
    // 若持有「窥帷」，进入有未知？节点的层前提前揭开
    const peekSlot = m.r.runes.indexOf('rune_veil_peek');
    if (peekSlot >= 0) {
      const nf = m.currentFloor() + 1;
      if (m.r.nodes.some((x) => x.type === 'mystery' && x.floor === nf && !x.revealed)) {
        m.revealNextLayer();
        m.r.runes[peekSlot] = null;
      }
    }

    const n = chooseNextNode(m);
    m.r.currentNodeId = n.id;
    n.visited = true;

    const dispatch = (type: string, ambush: boolean): boolean => {
      switch (type) {
        case 'fight': return runCombatNode(m.pickEncounter('normal', n.floor), 'normal', ambush, n.affixId);
        case 'elite': return runCombatNode(m.pickEncounter('elite', n.floor), 'elite', false, n.affixId);
        case 'boss': return runCombatNode(m.pickEncounter('boss', n.floor), 'boss', false, null);
        case 'campfire': {
          const restRatio = n.floor >= 12 ? 0.72 : m.r.mainId === 'grok' ? 0.70 : 0.62;
          const needRest = m.canRest() && (m.r.hp < m.r.maxHp * restRatio);
          if (needRest) m.rest();
          else {
            const uid = pickBestUpgradeUid(m);
            if (uid !== null) m.upgradeCard(uid);
            else if (m.canRest()) m.rest();
          }
          return true;
        }
        case 'shop':
          handleShop(m, m.makeShop());
          return true;
        case 'altar':
          handleAltar(m, m.makeAltar());
          return true;
        case 'sun': {
          const sun = m.sunReward();
          if (sun.relic) m.addRelic(sun.relic);
          m.r.gold += sun.gold;
          return true;
        }
        case 'temperance': {
          const hasCurseOrBasic = m.r.deck.some((d) => db.card(d.id).type === 'curse' || (db.card(d.id).pool === 'basic' && !d.up));
          if (hasCurseOrBasic) {
            const uid = pickWorstCardToRemove(m);
            if (uid !== null) m.removeCard(uid);
          } else {
            const mainSuit = db.charById.get(m.r.mainId)!.suit;
            const offCard = m.r.deck.find((d) => {
              const def = db.card(d.id);
              return def.type !== 'status' && def.type !== 'curse' && (d.suit ?? def.suit) !== mainSuit && (d.suit ?? def.suit) !== 'none';
            });
            if (offCard) offCard.suit = mainSuit;
          }
          return true;
        }
        case 'judgment': {
          for (let k = 0; k < 2; k++) {
            const uid = pickBestUpgradeUid(m);
            if (uid !== null) m.upgradeCard(uid);
          }
          return true;
        }
        case 'hanged': {
          const hpCost = Math.floor(m.r.hp * 0.15);
          if (m.r.hp - hpCost >= 28) {
            const opts: string[] = [];
            for (let i = 0; i < 3; i++) opts.push(m.randomPublic('rare', opts));
            m.sync();
            const best = [...opts].sort((a, bId) => scoreCardForRun(m, bId, false) - scoreCardForRun(m, a, false))[0];
            if (best && scoreCardForRun(m, best, false) >= 24) {
              m.r.hp = Math.max(1, m.r.hp - hpCost);
              m.addCard(best);
            }
          } else if (m.r.maxHp >= 65 && m.r.hp >= 36 && m.r.act <= 2) {
            const rid = m.randomRelic([['uncommon', 1]]);
            m.sync();
            m.r.maxHp -= 8;
            m.r.hp = Math.min(m.r.hp, m.r.maxHp);
            if (rid) m.addRelic(rid);
          }
          return true;
        }
        case 'mystery': {
          const res = m.resolveMystery(n);
          m.sync();
          if (res === 'upright' || res === 'reversed') {
            const evId = m.pickEvent(res);
            const ev = db.events.find((e) => e.id === evId)!;
            let bestOi = 0;
            let bestScore = -1e9;
            ev.options.forEach((_, oi) => {
              const sc = scoreEventOption(m, ev, oi);
              if (sc > bestScore) {
                bestScore = sc;
                bestOi = oi;
              }
            });
            const out = m.applyOutcomes(ev.options[bestOi].outcomes);
            for (const p of out.pending) {
              if (p.type === 'remove') {
                const uid = pickWorstCardToRemove(m);
                if (uid !== null) m.removeCard(uid);
              } else if (p.type === 'upgrade') {
                for (let k = 0; k < p.n; k++) {
                  const uid = pickBestUpgradeUid(m);
                  if (uid !== null) m.upgradeCard(uid);
                }
              } else if (p.type === 'fight') {
                const enc = db.encounterById.get(p.encounterId);
                if (!runCombatNode(p.encounterId, enc?.tier ?? 'normal', false, null)) return false;
              }
            }
            return true;
          }
          if (res === 'ambush') return dispatch('fight', true);
          return dispatch(res, false);
        }
      }
      return true;
    };

    if (!dispatch(n.type, false)) break;
  }

  const win = m.r.ending === 'true' || m.r.ending === 'normal';
  if (win) {
    passA1 = true;
    passA2 = true;
  }
  return {
    win,
    trueEnding,
    passA1,
    passA2,
    diedAct,
    diedFloor,
    killedBy,
    deckLen: m.r.deck.length,
    relics: m.r.relics.length,
    gold: m.r.gold,
  };
}

// ---------------- 构建贴近各幕进度的现实测试牌组（用真实三选一掉落模拟） ----------------

function buildRealisticState(
  mainId: string,
  act: number,
  encPool: string,
  tier: 'normal' | 'elite' | 'boss',
  seed: number,
): {
  deck: { id: string; up: boolean; suit?: RealSuit | null }[];
  relics: string[];
  companions: { id: string; resonance: boolean }[];
  runes: (string | null)[];
  hp: number;
} {
  const m = RunManager.newRun(db, seed, 0, mainId);

  const rollDraft = (rareRate: number, uncommonRate: number, forceChar: boolean) => {
    const out: string[] = [];
    for (let i = 0; i < 3; i++) {
      const rr = m.rollRarity([['common', Math.max(0, 100 - uncommonRate - rareRate)], ['uncommon', uncommonRate], ['rare', rareRate]]);
      out.push(m.randomPublic(rr, out));
    }
    if (forceChar) {
      const cc = m.randomCharCard(out);
      if (cc) out[0] = cc;
    } else if (m.rng().chance(0.15)) {
      const cc = m.randomCharCard(out);
      if (cc) out[0] = cc;
    }
    let bestId: string | null = null;
    let bestSc = -1e9;
    for (const cid of out) {
      const sc = scoreCardForRun(m, cid, false);
      if (sc > bestSc) {
        bestSc = sc;
        bestId = cid;
      }
    }
    if (bestId && bestSc >= pickCardThreshold(m.r.deck.length) - 2) m.addCard(bestId, false);
  };

  const doRem = (n: number) => {
    for (let i = 0; i < n; i++) {
      const uid = pickWorstCardToRemove(m);
      if (uid !== null) m.removeCard(uid);
    }
  };
  const doUp = (n: number) => {
    for (let i = 0; i < n; i++) {
      const uid = pickBestUpgradeUid(m);
      if (uid !== null) m.upgradeCard(uid);
    }
  };
  const doRelic = (rarities: [string, number][]) => {
    const rid = m.randomRelic(rarities);
    if (rid) m.addRelic(rid);
  };

  if (act === 1) {
    if (encPool === 'early') {
      rollDraft(8, 32, false);
      return {
        deck: m.r.deck.map((d) => ({ id: d.id, up: d.up, suit: d.suit ?? null })),
        relics: [],
        companions: [],
        runes: [null, null, null],
        hp: 75,
      };
    }
    const drafts = tier === 'boss' ? 4 : tier === 'elite' ? 3 : 2;
    for (let i = 0; i < drafts; i++) rollDraft(8, 32, tier === 'boss' && i === drafts - 1);
    if (tier === 'boss') {
      if (seed % 2 === 0) {
        const cc = m.randomCharCard([...m.ownedIds()]);
        if (cc) m.addCard(cc, false);
      }
      if (seed % 2 === 0) doRem(1);
      doUp(1);
      doRelic([['common', 60], ['uncommon', 30], ['rare', 10]]);
    } else if (tier === 'elite') {
      if (seed % 3 === 0) doRem(1);
      doUp(seed % 2 === 0 ? 1 : 0);
      if (seed % 2 === 0) doRelic([['common', 70], ['uncommon', 30]]);
    } else {
      if (seed % 3 === 0) doUp(1);
    }
    const runes: (string | null)[] = [
      tier === 'boss' || (tier === 'elite' && seed % 2 === 0) ? m.randomRune() : null,
      null,
      null,
    ];
    return {
      deck: m.r.deck.map((d) => ({ id: d.id, up: d.up, suit: d.suit ?? null })),
      relics: [...m.r.relics],
      companions: [],
      runes,
      hp: tier === 'normal' ? 62 : tier === 'elite' ? 56 : 52,
    };
  }

  // Act 2 起先经历 Act 1 成长
  for (let i = 0; i < 5; i++) rollDraft(8, 32, i === 4);
  doRem(1);
  doUp(2);
  doRelic([['common', 60], ['uncommon', 30], ['rare', 10]]);
  if (seed % 2 === 0) doRelic([['common', 55], ['uncommon', 35], ['rare', 10]]);
  const bossPool = ['relic_world_axis', 'relic_reversed_crown', 'relic_fool_boots'];
  const bestBoss1 = [...bossPool].sort((a, b) => scoreBossRelic(m, b) - scoreBossRelic(m, a))[seed % 2];
  m.addRelic(bestBoss1);
  const comp1Offers = m.companionOffer();
  m.addCompanion([...comp1Offers].sort((a, b) => scoreCompanion(mainId, b) - scoreCompanion(mainId, a))[0]);

  if (act === 2) {
    const a2Drafts = tier === 'boss' ? 4 : tier === 'elite' ? 3 : 2;
    for (let i = 0; i < a2Drafts; i++) rollDraft(12, 38, i === a2Drafts - 1);
    if (tier === 'boss') {
      const cc = m.randomCharCard([...m.ownedIds()]);
      if (cc) m.addCard(cc, false);
      doRem(1);
      doUp(2);
      doRelic([['common', 50], ['uncommon', 35], ['rare', 15]]);
      if (seed % 2 === 0) doRelic([['common', 50], ['uncommon', 35], ['rare', 15]]);
    } else if (tier === 'elite') {
      doUp(1);
      doRelic([['common', 60], ['uncommon', 30], ['rare', 10]]);
    } else {
      doUp(1);
      if (seed % 2 === 0) doRelic([['common', 65], ['uncommon', 25], ['rare', 10]]);
    }
    const runes: (string | null)[] = [
      m.randomRune(),
      tier === 'boss' || (tier === 'elite' && seed % 2 === 0) ? m.randomRune() : null,
      null,
    ];
    return {
      deck: m.r.deck.map((d) => ({ id: d.id, up: d.up, suit: d.suit ?? null })),
      relics: [...m.r.relics],
      companions: [...m.r.companions],
      runes,
      hp: tier === 'boss' ? 60 : tier === 'elite' ? 62 : 66,
    };
  }

  // Act 3 起完成 Act 2 + 解锁稀有角色牌
  for (let i = 0; i < 4; i++) rollDraft(12, 38, i === 3);
  doRem(1);
  doUp(2);
  doRelic([['common', 50], ['uncommon', 35], ['rare', 15]]);
  m.r.bossesBeaten = 2;
  const remBoss = bossPool.filter((id) => !m.r.relics.includes(id));
  if (remBoss.length) m.addRelic(remBoss[seed % remBoss.length]);
  const comp2Offers = m.companionOffer();
  if (comp2Offers.length) {
    m.addCompanion([...comp2Offers].sort((a, b) => scoreCompanion(mainId, b) - scoreCompanion(mainId, a))[0]);
  }
  const a3Drafts = tier === 'boss' ? 5 : tier === 'elite' ? 3 : 2;
  for (let i = 0; i < a3Drafts; i++) rollDraft(16, 40, i === a3Drafts - 1);
  if (tier === 'boss') {
    const cc = m.randomCharCard([...m.ownedIds()]);
    if (cc) m.addCard(cc, false);
    doRem(1);
    doUp(3);
    doRelic([['common', 45], ['uncommon', 35], ['rare', 20]]);
    if (seed % 2 === 0) doRelic([['common', 45], ['uncommon', 35], ['rare', 20]]);
  } else {
    doUp(1);
    doRelic([['common', 50], ['uncommon', 35], ['rare', 15]]);
  }
  const runes: (string | null)[] = [m.randomRune(), m.randomRune(), tier === 'boss' ? m.randomRune() : null];
  return {
    deck: m.r.deck.map((d) => ({ id: d.id, up: d.up, suit: d.suit ?? null })),
    relics: [...m.r.relics],
    companions: [...m.r.companions],
    runes,
    hp: tier === 'boss' ? 66 : tier === 'elite' ? 68 : 70,
  };
}

// ---------------- 主流程：运行全 3 幕 & 遭遇遥测（支持多进程并行） ----------------

type KillerEntry = { count: number; act: number; floorSum: number };

interface AscAgg {
  runs: number;
  wins: number;
  trueWins: number;
  passA1: number;
  passA2: number;
  deckSum: number;
  relicSum: number;
  goldSum: number;
  killers: Map<string, KillerEntry>;
}

interface SerializedAgg {
  runs: number;
  wins: number;
  trueWins: number;
  passA1: number;
  passA2: number;
  deckSum: number;
  relicSum: number;
  goldSum: number;
  killers: [string, KillerEntry][];
}

interface EncTel {
  act: number;
  encId: string;
  name: string;
  tier: string;
  pool: string;
  fights: number;
  wins: number;
  winHpLostSum: number;
  allHpLostSum: number;
  turnSum: number;
  purifiedSum: number;
  enemySum: number;
}

type RunsTask = {
  kind: 'runs';
  taskIndex: number;
  asc: number;
  chId: string;
  chIdx: number;
  start: number;
  count: number;
};

type TelTask = {
  kind: 'tel';
  taskIndex: number;
  encIdx: number;
  telRuns: number;
  charIds: string[];
};

type SimTask = RunsTask | TelTask;
type ControlMsg = SimTask | { kind: 'done' };
type WorkerResultMsg = { kind: 'result'; taskIndex: number; runsRes?: SerializedAgg; telRes?: EncTel };

const newAscAgg = (): AscAgg => ({
  runs: 0, wins: 0, trueWins: 0, passA1: 0, passA2: 0, deckSum: 0, relicSum: 0, goldSum: 0, killers: new Map(),
});

function mergeAgg(dst: AscAgg, src: SerializedAgg) {
  dst.runs += src.runs;
  dst.wins += src.wins;
  dst.trueWins += src.trueWins;
  dst.passA1 += src.passA1;
  dst.passA2 += src.passA2;
  dst.deckSum += src.deckSum;
  dst.relicSum += src.relicSum;
  dst.goldSum += src.goldSum;
  for (const [k, v] of src.killers) {
    const prev = dst.killers.get(k) ?? { count: 0, act: v.act, floorSum: 0 };
    prev.count += v.count;
    prev.floorSum += v.floorSum;
    dst.killers.set(k, prev);
  }
}

function execRunsTask(task: RunsTask): SerializedAgg {
  const agg = newAscAgg();
  for (let i = task.start; i < task.start + task.count; i++) {
    const seed = (20261122 + task.asc * 10000 + task.chIdx * 500 + i * 31) >>> 0;
    const res = simulateFullRun(task.chId, task.asc, seed);
    agg.runs++;
    if (res.win) agg.wins++;
    if (res.trueEnding) agg.trueWins++;
    if (res.passA1) agg.passA1++;
    if (res.passA2) agg.passA2++;
    agg.deckSum += res.deckLen;
    agg.relicSum += res.relics;
    agg.goldSum += res.gold;
    if (!res.win && res.killedBy) {
      const kKey = `Act${res.diedAct} ${res.killedBy}`;
      const prev = agg.killers.get(kKey) ?? { count: 0, act: res.diedAct, floorSum: 0 };
      prev.count++;
      prev.floorSum += res.diedFloor;
      agg.killers.set(kKey, prev);
    }
  }
  return {
    runs: agg.runs,
    wins: agg.wins,
    trueWins: agg.trueWins,
    passA1: agg.passA1,
    passA2: agg.passA2,
    deckSum: agg.deckSum,
    relicSum: agg.relicSum,
    goldSum: agg.goldSum,
    killers: [...agg.killers.entries()],
  };
}

function execTelTask(task: TelTask): EncTel {
  const enc = db.encounters[task.encIdx];
  const t: EncTel = {
    act: enc.act, encId: enc.id, name: enc.name, tier: enc.tier, pool: enc.pool,
    fights: 0, wins: 0, winHpLostSum: 0, allHpLostSum: 0, turnSum: 0, purifiedSum: 0, enemySum: 0,
  };
  for (const chId of task.charIds) {
    const chIdx = db.characters.findIndex((c) => c.id === chId);
    for (let i = 0; i < task.telRuns; i++) {
      const seed = (900001 + enc.act * 50000 + task.encIdx * 700 + chIdx * 41 + i * 17) >>> 0;
      const snap = buildRealisticState(chId, enc.act, enc.pool, enc.tier, seed);
      const { res } = runSingleCombat(
        { mainId: chId, companions: snap.companions, relics: snap.relics, ascension: 0, act: enc.act, affixId: null },
        snap.deck, snap.hp, 75, enc.enemies, enc.tier, seed ^ 0x55aa55, snap.runes, enc.tier !== 'normal',
      );
      t.fights++;
      if (res.win) {
        t.wins++;
        t.winHpLostSum += res.hpLost;
      }
      t.allHpLostSum += res.hpLost;
      t.turnSum += res.turns;
      t.purifiedSum += res.purifiedCount;
      t.enemySum += res.enemyCount;
    }
  }
  return t;
}

function runWorker() {
  process.on('message', (msg: ControlMsg) => {
    if (msg.kind === 'done') {
      process.exit(0);
    }
    if (msg.kind === 'runs') {
      const runsRes = execRunsTask(msg);
      process.send!({ kind: 'result', taskIndex: msg.taskIndex, runsRes } satisfies WorkerResultMsg);
    } else if (msg.kind === 'tel') {
      const telRes = execTelTask(msg);
      process.send!({ kind: 'result', taskIndex: msg.taskIndex, telRes } satisfies WorkerResultMsg);
    }
  });
}

async function runTasksInPool(tasks: SimTask[], workers: number): Promise<WorkerResultMsg[]> {
  if (!tasks.length) return [];
  const results = new Array<WorkerResultMsg>(tasks.length);
  if (workers <= 1) {
    for (const t of tasks) {
      if (t.kind === 'runs') results[t.taskIndex] = { kind: 'result', taskIndex: t.taskIndex, runsRes: execRunsTask(t) };
      else results[t.taskIndex] = { kind: 'result', taskIndex: t.taskIndex, telRes: execTelTask(t) };
    }
    return results;
  }

  const selfPath = fileURLToPath(import.meta.url);
  const poolSize = Math.min(workers, tasks.length);
  let nextIdx = 0;
  let completed = 0;
  let finished = false;

  return new Promise<WorkerResultMsg[]>((resolve, reject) => {
    const children: ReturnType<typeof fork>[] = [];
    const cleanup = () => {
      for (const ch of children) {
        if (!ch.killed) {
          try { ch.kill(); } catch { /* ignore */ }
        }
      }
    };
    const fail = (err: Error) => {
      if (finished) return;
      finished = true;
      cleanup();
      reject(err);
    };

    for (let w = 0; w < poolSize; w++) {
      let doneSent = false;
      const child = fork(selfPath, ['--worker'], {
        execArgv: process.execArgv,
        stdio: ['ignore', 'inherit', 'inherit', 'ipc'],
      });
      children.push(child);

      const assignNext = () => {
        if (finished) return;
        if (nextIdx < tasks.length) {
          child.send(tasks[nextIdx++]);
        } else {
          doneSent = true;
          child.send({ kind: 'done' } satisfies ControlMsg);
        }
      };

      child.on('message', (msg: WorkerResultMsg) => {
        if (finished) return;
        if (msg && msg.kind === 'result') {
          results[msg.taskIndex] = msg;
          completed++;
          if (completed === tasks.length) {
            finished = true;
            for (const c of children) {
              try { c.send({ kind: 'done' } satisfies ControlMsg); } catch { /* ignore */ }
            }
            resolve(results);
            return;
          }
          assignNext();
        }
      });

      child.on('error', (err) => fail(err));
      child.on('exit', (code, signal) => {
        if (!finished && (!doneSent || code !== 0 || signal !== null)) {
          fail(new Error(`Worker exited unexpectedly: code=${code}, signal=${signal}`));
        }
      });

      assignNext();
    }
  });
}

function calcCI(wins: number, n: number): number {
  if (!n) return 0;
  const p = wins / n;
  return 1.96 * Math.sqrt((p * (1 - p)) / n);
}

function pctWithCI(wins: number, n: number): string {
  if (!n) return '—';
  const p = wins / n;
  const ci = calcCI(wins, n);
  const lo = Math.max(0, (p - ci) * 100);
  const hi = Math.min(100, (p + ci) * 100);
  return `${(p * 100).toFixed(1)}% ± ${(ci * 100).toFixed(1)}% [${lo.toFixed(1)}%–${hi.toFixed(1)}%]`;
}

function pctPlusMinusCI(wins: number, n: number): string {
  if (!n) return '—';
  const p = wins / n;
  const ci = calcCI(wins, n);
  return `${(p * 100).toFixed(1)}% ± ${(ci * 100).toFixed(1)}%`;
}

const pct = (n: number, d: number) => (d ? `${((n / d) * 100).toFixed(1)}%` : '—');

async function main() {
  const t0 = Date.now();
  const activeChars = CHAR_FILTER.length
    ? db.characters.filter((c) => CHAR_FILTER.includes(c.id))
    : db.characters;
  if (!activeChars.length) {
    throw new Error(`未匹配到任何角色：${CHAR_FILTER_RAW}`);
  }

  const runLevels: [number, number][] = ([[0, A0_RUNS], [5, A5_RUNS], [10, A10_RUNS]] as [number, number][])
    .filter(([, n]) => n > 0);

  const CHUNK_SIZE = 25;
  const tasks: SimTask[] = [];
  for (const [asc, runsPerChar] of runLevels) {
    for (const ch of activeChars) {
      const chIdx = db.characters.indexOf(ch);
      for (let start = 0; start < runsPerChar; start += CHUNK_SIZE) {
        const count = Math.min(CHUNK_SIZE, runsPerChar - start);
        tasks.push({ kind: 'runs', taskIndex: tasks.length, asc, chId: ch.id, chIdx, start, count });
      }
    }
  }

  if (TEL_RUNS > 0) {
    const activeIds = activeChars.map((c) => c.id);
    for (let encIdx = 0; encIdx < db.encounters.length; encIdx++) {
      tasks.push({ kind: 'tel', taskIndex: tasks.length, encIdx, telRuns: TEL_RUNS, charIds: activeIds });
    }
  }

  const results = await runTasksInPool(tasks, WORKERS);

  const ascStats = new Map<number, AscAgg>();
  for (const [asc] of runLevels) ascStats.set(asc, newAscAgg());
  const perCharA0 = new Map<string, AscAgg>();
  if (A0_RUNS > 0) {
    for (const ch of activeChars) perCharA0.set(ch.id, newAscAgg());
  }
  const encTelemetry: EncTel[] = TEL_RUNS > 0 ? new Array<EncTel>(db.encounters.length) : [];

  for (let i = 0; i < tasks.length; i++) {
    const t = tasks[i];
    const r = results[i];
    if (t.kind === 'runs' && r.runsRes) {
      mergeAgg(ascStats.get(t.asc)!, r.runsRes);
      if (t.asc === 0) mergeAgg(perCharA0.get(t.chId)!, r.runsRes);
    } else if (t.kind === 'tel' && r.telRes) {
      encTelemetry[t.encIdx] = r.telRes;
    }
  }

  for (const [asc] of runLevels) {
    const agg = ascStats.get(asc)!;
    console.log(
      `[Asc ${String(asc).padStart(2)}] ${agg.runs} 局 | 总胜率 ${pctPlusMinusCI(agg.wins, agg.runs)} (真结局 ${pctPlusMinusCI(agg.trueWins, agg.runs)}) | Pass A1 ${pct(agg.passA1, agg.runs)} | Pass A2 ${pct(agg.passA2, agg.runs)}`,
    );
  }

  // Asc 0 明细与平衡目标判定
  const a0Agg = ascStats.get(0);
  let targetCheckLines: string[] = [];
  const failedCharIds = new Set<string>();

  if (a0Agg && a0Agg.runs > 0) {
    const avgWin = a0Agg.wins / a0Agg.runs;
    console.log(`\n[Asc 0 各主命明细（每位 ${A0_RUNS} 局，全体均值 ${(avgWin * 100).toFixed(1)}%）]`);
    for (const ch of activeChars) {
      const a = perCharA0.get(ch.id)!;
      const diffPp = (a.wins / a.runs - avgWin) * 100;
      const diffStr = `${diffPp >= 0 ? '+' : ''}${diffPp.toFixed(1)}pp`;
      console.log(
        `  ${ch.name.padEnd(12)} ${String(a.wins).padStart(3)}/${a.runs} | 胜率 ${pctWithCI(a.wins, a.runs)} (${diffStr}) | 真结局 ${String(a.trueWins).padStart(2)}/${a.runs} ${pctWithCI(a.trueWins, a.runs)} | A1 ${pct(a.passA1, a.runs)} | A2 ${pct(a.passA2, a.runs)} | 牌组 ${(a.deckSum / a.runs).toFixed(1)} | 铭章 ${(a.relicSum / a.runs).toFixed(1)}`,
      );
    }

    const totalWinPass = avgWin >= 0.40 && avgWin <= 0.55;
    let maxPosDiff = -Infinity;
    let maxNegDiff = Infinity;
    const winOutliers: string[] = [];
    const teOutliers: string[] = [];
    let minTe = Infinity;
    let maxTe = -Infinity;

    for (const ch of activeChars) {
      const a = perCharA0.get(ch.id)!;
      const wRate = a.wins / a.runs;
      const diffPp = (wRate - avgWin) * 100;
      if (diffPp > maxPosDiff) maxPosDiff = diffPp;
      if (diffPp < maxNegDiff) maxNegDiff = diffPp;
      if (Math.abs(diffPp) > 8.0 + 1e-9) {
        winOutliers.push(`${ch.name} (${(wRate * 100).toFixed(1)}%, ${diffPp >= 0 ? '+' : ''}${diffPp.toFixed(1)}pp)`);
        failedCharIds.add(ch.id);
      }
      const teRate = a.trueWins / a.runs;
      if (teRate < minTe) minTe = teRate;
      if (teRate > maxTe) maxTe = teRate;
      if (teRate < 0.10 - 1e-9 || teRate > 0.35 + 1e-9) {
        teOutliers.push(`${ch.name} (${(teRate * 100).toFixed(1)}%)`);
        failedCharIds.add(ch.id);
      }
    }

    const charWinPass = winOutliers.length === 0;
    const tePass = teOutliers.length === 0;
    const allPass = totalWinPass && charWinPass && tePass;

    targetCheckLines = [
      `1. **Asc 0 全体总胜率（目标 40.0%–55.0%）**：\`${(avgWin * 100).toFixed(1)}%\`（${a0Agg.wins}/${a0Agg.runs}，95% CI \`${pctWithCI(a0Agg.wins, a0Agg.runs)}\`）→ **${totalWinPass ? 'PASS' : 'FAIL'}**`,
      `2. **各主命总胜率相对全体均值偏差（目标 ±8.0pp 以内）**：范围 \`${maxNegDiff >= 0 ? '+' : ''}${maxNegDiff.toFixed(1)}pp ～ ${maxPosDiff >= 0 ? '+' : ''}${maxPosDiff.toFixed(1)}pp\`${winOutliers.length ? `，超标：${winOutliers.join('、')}` : '，全部达标'} → **${charWinPass ? 'PASS' : 'FAIL'}**`,
      `3. **各主命真结局率（目标 10.0%–35.0%）**：范围 \`${(minTe * 100).toFixed(1)}% ～ ${(maxTe * 100).toFixed(1)}%\`${teOutliers.length ? `，超标：${teOutliers.join('、')}` : '，全部达标'} → **${tePass ? 'PASS' : 'FAIL'}**`,
      `- **综合判定**：**${allPass ? '全部达标 (ALL PASS)' : '存在未达标项 (FAIL)'}**`,
    ];

    console.log('\n[Asc 0 平衡目标达标判定]');
    for (const line of targetCheckLines) console.log(`  ${line.replace(/\*\*/g, '').replace(/`/g, '')}`);

    if (failedCharIds.size > 0) {
      console.log('\n[未达标主命 Asc 0 Top 5 致死遭遇]');
      for (const ch of activeChars) {
        if (!failedCharIds.has(ch.id)) continue;
        const a = perCharA0.get(ch.id)!;
        const deaths = a.runs - a.wins;
        const top5 = [...a.killers.entries()].sort((x, y) => y[1].count - x[1].count).slice(0, 5);
        console.log(`  ${ch.name}（败局 ${deaths}/${a.runs}）：` + (top5.length ? top5.map(([k, v]) => `${k}×${v.count}(F${(v.floorSum / v.count).toFixed(1)})`).join('，') : '无'));
      }
    }
  }

  if (NO_REPORT) {
    console.log(`\n已跳过写入报告（耗时 ${((Date.now() - t0) / 1000).toFixed(1)}s）`);
    return;
  }

  // ---------------- 落盘报告 prototype/sim_run_report.md ----------------

  const tierCn: Record<string, string> = { normal: '普通', elite: '精英', boss: 'Boss' };
  const lines: string[] = [];
  lines.push('# 全 3 幕完整流程模拟报告（sim_run_report）');
  lines.push('');
  lines.push(`> 生成时间：${new Date().toLocaleString('zh-CN', { hour12: false })}；命令 \`npm.cmd run sim:run\`；耗时 ${((Date.now() - t0) / 1000).toFixed(1)} 秒。`);
  lines.push(`> 样本配置：Asc 0 每主命 ${A0_RUNS} 局（共 ${A0_RUNS * activeChars.length} 局） / Asc 5 每主命 ${A5_RUNS} 局（共 ${A5_RUNS * activeChars.length} 局） / Asc 10 每主命 ${A10_RUNS} 局（共 ${A10_RUNS * activeChars.length} 局）；并行工作进程 ${WORKERS}；95% 置信区间按 \`1.96 × sqrt(p(1-p)/n)\` 计算。`);
  lines.push(`> 全流程范围：Act 1 → Act 2 → Act 3（Floor 1..14），包含 DAG 路线规划、节点天象词缀、普通/精英/Boss 与伏击战、奖励选牌（含防膨胀阈值）、篝火休息/升级、商店购遗物/删基础牌/买良牌、教皇星坛（以牌易牌+购买）、太阳宝箱、节制删改、审判双升、倒吊人、？事件（\`db.events\`）、跨幕伴星选择、战斗符石自动释放。`);
  if (TEL_RUNS > 0) {
    lines.push(`> 分遭遇遥测：Act 1 / 2 / 3 分别构建贴近该幕进度的现实牌组（Asc 0），每个遭遇 ${activeChars.length} 主命 × ${TEL_RUNS} 场 = ${activeChars.length * TEL_RUNS} 场。`);
  }
  lines.push('');
  lines.push('## 1. 逆位等级（Asc 0 / 5 / 10）总览');
  lines.push('');
  lines.push('| 逆位等级 | 模拟局数 | 总胜率 (95% CI) | 真结局率 (95% CI) | Pass A1 | Pass A2 | 平均牌组厚度 | 平均铭章数 | 平均结余星尘 |');
  lines.push('| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |');
  for (const [asc] of runLevels) {
    const a = ascStats.get(asc)!;
    lines.push(
      `| Asc ${asc} | ${a.runs} | ${pctPlusMinusCI(a.wins, a.runs)} | ${pctPlusMinusCI(a.trueWins, a.runs)} | ${pct(a.passA1, a.runs)} | ${pct(a.passA2, a.runs)} | ${(a.deckSum / a.runs).toFixed(1)} | ${(a.relicSum / a.runs).toFixed(1)} | ${(a.goldSum / a.runs).toFixed(0)} |`,
    );
  }
  lines.push('');

  if (a0Agg && a0Agg.runs > 0) {
    const avgWin = a0Agg.wins / a0Agg.runs;
    lines.push(`## 2. Asc 0 八位主命全 3 幕明细（每位 ${A0_RUNS} 局）`);
    lines.push('');
    lines.push('| 主命 | 花色 | 胜/局 | 总胜率 (95% CI) | 相对均值 | 真结局/局 | 真结局率 (95% CI) | Pass A1 | Pass A2 | 平均牌组 | 平均铭章 | 结余星尘 |');
    lines.push('| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |');
    for (const ch of activeChars) {
      const a = perCharA0.get(ch.id)!;
      const diffPp = (a.wins / a.runs - avgWin) * 100;
      const diffStr = `${diffPp >= 0 ? '+' : ''}${diffPp.toFixed(1)}pp`;
      lines.push(
        `| ${ch.name}（${ch.arcana}） | ${ch.suit} | ${a.wins}/${a.runs} | ${pctWithCI(a.wins, a.runs)} | ${diffStr} | ${a.trueWins}/${a.runs} | ${pctWithCI(a.trueWins, a.runs)} | ${pct(a.passA1, a.runs)} | ${pct(a.passA2, a.runs)} | ${(a.deckSum / a.runs).toFixed(1)} | ${(a.relicSum / a.runs).toFixed(1)} | ${(a.goldSum / a.runs).toFixed(0)} |`,
      );
    }
    lines.push('');
    lines.push('### 2.1 平衡目标达标判定（Asc 0）');
    lines.push('');
    for (const line of targetCheckLines) lines.push(line);
    lines.push('');
  }

  if (TEL_RUNS > 0) {
    lines.push(`## 3. 各幕真实进度分遭遇遥测（Asc 0，每遭遇 ${activeChars.length * TEL_RUNS} 场）`);
    lines.push('');
    for (const act of [1, 2, 3]) {
      lines.push(`### 第 ${act} 幕`);
      lines.push('');
      lines.push('| 遭遇 | 级别 | 池 | 胜率 (Win%) | 胜场掉血 | 均掉血 | 平均回合 | 净化率 |');
      lines.push('| :--- | :--- | :--- | ---: | ---: | ---: | ---: | ---: |');
      for (const t of encTelemetry.filter((x) => x.act === act)) {
        lines.push(
          `| ${t.name} | ${tierCn[t.tier]} | ${t.pool} | ${pct(t.wins, t.fights)} | ${t.wins ? (t.winHpLostSum / t.wins).toFixed(1) : '—'} | ${(t.allHpLostSum / t.fights).toFixed(1)} | ${(t.turnSum / t.fights).toFixed(2)} | ${pct(t.purifiedSum, t.enemySum)} |`,
        );
      }
      lines.push('');
    }
  }

  lines.push('## 4. Top Killers（全流程团灭来源统计）');
  lines.push('');
  for (const [asc] of runLevels) {
    const a = ascStats.get(asc)!;
    const totalDeaths = a.runs - a.wins;
    const sorted = [...a.killers.entries()].sort((x, y) => y[1].count - x[1].count).slice(0, 10);
    lines.push(`### Asc ${asc}（总败局 ${totalDeaths} / ${a.runs}）`);
    lines.push('');
    if (!sorted.length) {
      lines.push('无败局。');
    } else {
      lines.push('| 致死遭遇 | 致死次数 | 占总败局 | 平均死亡层数 |');
      lines.push('| :--- | ---: | ---: | ---: |');
      for (const [name, info] of sorted) {
        lines.push(`| ${name} | ${info.count} | ${pct(info.count, totalDeaths)} | F${(info.floorSum / info.count).toFixed(1)} |`);
      }
    }
    lines.push('');
  }

  const out = join(dirname(fileURLToPath(import.meta.url)), '..', 'sim_run_report.md');
  writeFileSync(out, lines.join('\n'), 'utf8');
  console.log(`\n全流程报告已写入 ${out}（耗时 ${((Date.now() - t0) / 1000).toFixed(1)}s）`);
}

if (IS_WORKER) {
  runWorker();
} else {
  main().catch((err) => {
    console.error(err);
    process.exit(1);
  });
}






