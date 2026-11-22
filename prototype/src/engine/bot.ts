// 贪心机器人：克隆战斗状态逐张试打，按局面评估分选最高收益（优先完成净化）
import { Combat, drive } from './combat';
import type { Answer, CardInst, Choice } from './combat';
import type { RealSuit } from './types';
import { SUITS } from './types';

function cardBadness(c: Combat, card: CardInst): number {
  const rc = c.rc(card);
  if (rc.type === 'curse' || rc.type === 'status') return 100;
  if (rc.cost < 0) return 90;
  return Math.max(0, rc.cost - c.s.player.energy) * 10 + (rc.def.rarity === 'basic' ? 5 : 0) - rc.cost;
}

export function botChooser(c: Combat, suitPref?: RealSuit | null) {
  return (ch: Choice): Answer => {
    if (ch.kind === 'suit') {
      if (suitPref && ch.options.includes(suitPref)) return suitPref;
      return bestSuit(c, ch.card, ch.options);
    }
    if (ch.purpose === 'scry') {
      const totalDeck = c.s.draw.length + c.s.discard.length + c.s.hand.length;
      const discardBasics = totalDeck >= 14;
      return ch.cards.filter((x) => {
        const rc = c.rc(x);
        if (rc.type === 'status' || rc.type === 'curse') return true;
        if (discardBasics && rc.def.pool === 'basic' && !x.up) {
          const neededForEnemy = c.aliveEnemies().some((en) => {
            if (en.purifiedPhase || en.suit !== rc.suit) return false;
            const inHand = c.s.hand.filter((h) => c.effSuit(h) === en.suit).length;
            return en.progress + inHand < c.purifyNeed(en);
          });
          return !neededForEnemy;
        }
        return false;
      }).map((x) => x.uid);
    }
    const sorted = [...ch.cards].sort((a, b) => cardBadness(c, b) - cardBadness(c, a));
    return sorted.slice(0, ch.min).map((x) => x.uid);
  };
}

function bestSuit(c: Combat, card: CardInst, options: RealSuit[]): RealSuit {
  // 能完成净化的花色优先，其次延续连打，最后原花色
  for (const en of c.aliveEnemies()) {
    if (!en.purifiedPhase && options.includes(en.suit) && en.progress + 1 >= c.purifyNeed(en)) return en.suit;
  }
  if (c.s.chainSuit && options.includes(c.s.chainSuit)) return c.s.chainSuit;
  const own = c.rc(card).suit;
  if (own !== 'none' && options.includes(own as RealSuit)) return own as RealSuit;
  return options[0];
}

const TIER_PURIFY: Record<string, number> = { normal: 9, elite: 16, boss: 22 };

/** 含后续阶段的剩余生命（死神多阶段、宝剑十站起、逆位等级 10 额外阶段） */
function remainingHp(c: Combat, en: import('./combat').EnemyState): number {
  const sp = c.specialOf(en);
  let hp = en.hp;
  if (sp === 'death_refuse_end') {
    const base = c.enemyDef(en).hp[0];
    const phases = [base, Math.floor(base / 2), Math.floor(base / 4)];
    if (c.ctx.ascension >= 10) phases.push(Math.floor(base / 4));
    for (let i = en.phase; i < phases.length; i++) hp += phases[i];
  } else if (sp === 'sword_ten_refuse' && !en.reviveUsed) hp += 15;
  else if (en.tier === 'boss' && c.ctx.ascension >= 10 && !en.reviveUsed) hp += Math.floor(en.maxHp * 0.4);
  return hp;
}

export function evaluate(c: Combat): number {
  const s = c.s;
  const p = s.player;
  if (s.over === 'win') return 100000 + p.hp * 20 + (s.enemies.some((e) => e.purifiedLatePhase) ? 500 : 0);
  if (s.over === 'lose') return -100000;
  let score = p.hp * 2;
  for (const en of s.enemies) {
    if (!en.alive) {
      score += 12;
      continue;
    }
    const sp = c.specialOf(en);
    score -= remainingHp(c, en) * 1.0 + en.block * 0.6;
    if (sp === 'death_refuse_end') {
      const totalPhases = c.ctx.ascension >= 10 ? 4 : 3;
      score -= (totalPhases - en.phase) * 34;
    }
    score += Math.min(en.st.vulnerable, 3) * 2.5 + Math.min(en.st.weak, 3) * 2 + Math.min(en.st.frail, 2) * 0.5;
    score += en.st.mark * 1.1 + en.st.tide * 1.3 - en.st.sharpness * 2.5;
    if (en.purifiedPhase) {
      score += (sp === 'world_endless_loop' && en.phase >= 2) ? 36 : (TIER_PURIFY[en.tier] ?? 8);
    } else {
      const need = c.purifyNeed(en);
      const matching = s.hand.filter((h) => c.canPlay(h).ok && c.effSuit(h) === en.suit).length;
      if (en.progress > 0 && en.progress + matching >= need) {
        const w = (sp === 'world_endless_loop' && en.phase >= 2) ? 14 : 6;
        score += (en.progress / need) * w;
      }
    }
  }
  const incoming = c.incomingDamage();
  const loss = Math.max(0, incoming - p.block);
  score -= loss * 2.3;
  if (loss >= p.hp) score -= 300;
  score += Math.max(0, p.block - incoming) * (c.hasSpecial('claude_steady_stance') ? 0.6 : 0.05);
  score += p.st.sharpness * 5 + p.st.resolve * 4 - p.st.weak * 2 - p.st.vulnerable * 2.5 - p.st.frail * 1.5;
  score += s.powers.length * 7 + s.player.energy * 0.6 + s.goldGained * 0.05;
  for (const h of s.hand) {
    const rc = c.rc(h);
    if (rc.type === 'status' || rc.type === 'curse') score -= 1.5;
    else score += 0.8 + h.charge * 1.5;
  }
  if (s.forbid) score -= 0;
  return score;
}

function evaluateEnd(c: Combat): number {
  let sc = evaluate(c);
  if (c.s.over) return sc;
  const enemyRem = c.aliveEnemies().reduce((sum, en) => sum + remainingHp(c, en), 0);
  if (enemyRem > 18) {
    const incoming = c.incomingDamage();
    const chargeBonus = c.hasSpecial('claude_steady_stance') ? 3.2 : 2.0;
    for (const h of c.s.hand) {
      if (h.charge >= 3) continue;
      const rc = c.rc(h);
      if (!rc.keywords.includes('charge')) continue;
      sc += chargeBonus;
      if (incoming === 0 && rc.effects.some((e) => e.op === 'block')) sc += 0.8;
    }
  }
  return sc;
}

function meaningfulSuits(c: Combat, card: CardInst): RealSuit[] {
  const set = new Set<RealSuit>();
  const own = c.effSuit(card);
  if (own !== 'none' && own !== c.s.forbid) set.add(own as RealSuit);
  for (const en of c.aliveEnemies()) {
    if (!en.purifiedPhase && en.suit !== c.s.forbid) set.add(en.suit);
  }
  for (const h of c.s.hand) {
    if (h === card || !c.canPlay(h).ok) continue;
    const hs = c.effSuit(h);
    if (hs !== 'none' && hs !== c.s.forbid) set.add(hs as RealSuit);
  }
  if (!set.size) {
    const fallback = SUITS.find((x) => x !== c.s.forbid);
    if (fallback) set.add(fallback);
  }
  return [...set];
}

let simSeed = 12345;

interface ActionStep {
  uid: number;
  t?: number;
  su: RealSuit | null;
}

function expandState(c: Combat): { action: ActionStep; sim: Combat; midScore: number; endScore: number }[] {
  const out: { action: ActionStep; sim: Combat; midScore: number; endScore: number }[] = [];
  if (c.s.over) return out;
  const seen = new Set<string>();
  const chatgptFirst = !c.s.firstCardPlayed && c.hasSpecial('chatgpt_first_card_any_suit');
  const alive = c.aliveEnemies();
  for (const card of c.s.hand) {
    if (!c.canPlay(card).ok) continue;
    const rc = c.rc(card);
    const targets: (number | undefined)[] = c.needsTarget(rc.effects) && alive.length > 1 ? alive.map((e) => e.uid) : [undefined];
    const suits: (RealSuit | null)[] = chatgptFirst ? meaningfulSuits(c, card) : [null];
    for (const t of targets) {
      for (const su of suits) {
        const key = `${card.id}|${card.up}|${card.charge}|${card.suit ?? ''}|${t ?? ''}|${su ?? ''}`;
        if (seen.has(key)) continue;
        seen.add(key);
        simSeed = (simSeed * 1103515245 + 12345) >>> 0;
        const sim = c.clone(simSeed);
        if (sim.s.draw.length > 1) sim.rng().shuffle(sim.s.draw);
        drive(sim.playCard(card.uid, t), botChooser(sim, su));
        out.push({
          action: { uid: card.uid, t, su },
          sim,
          midScore: evaluate(sim),
          endScore: evaluateEnd(sim),
        });
      }
    }
  }
  return out;
}

/** 机器人打完一个回合（含结束回合与敌人行动） */
export function botTurn(c: Combat) {
  const BEAM_W = 4;
  for (let guard = 0; guard < 40 && !c.s.over; guard++) {
    const stopScore = evaluateEnd(c);
    const maxDepth = c.s.cardsPlayedTurn === 0 ? 3 : 2;
    const firstSteps = expandState(c);
    if (!firstSteps.length) break;

    let bestAction: ActionStep | null = null;
    let bestEndScore = -Infinity;
    for (const st of firstSteps) {
      if (st.endScore > bestEndScore) {
        bestEndScore = st.endScore;
        bestAction = st.action;
      }
    }

    let beam = firstSteps
      .filter((st) => !st.sim.s.over)
      .sort((a, b) => b.midScore - a.midScore)
      .slice(0, BEAM_W)
      .map((st) => ({ sim: st.sim, firstAction: st.action }));

    for (let d = 2; d <= maxDepth && beam.length; d++) {
      const nextBeam: { firstAction: ActionStep; sim: Combat; midScore: number }[] = [];
      for (const node of beam) {
        const children = expandState(node.sim);
        for (const ch of children) {
          if (ch.endScore > bestEndScore) {
            bestEndScore = ch.endScore;
            bestAction = node.firstAction;
          }
          if (!ch.sim.s.over) {
            nextBeam.push({ firstAction: node.firstAction, sim: ch.sim, midScore: ch.midScore });
          }
        }
      }
      nextBeam.sort((a, b) => b.midScore - a.midScore);
      beam = nextBeam.slice(0, BEAM_W).map((x) => ({ sim: x.sim, firstAction: x.firstAction }));
    }

    if (!bestAction || bestEndScore <= stopScore + 0.3) break;
    drive(c.playCard(bestAction.uid, bestAction.t), botChooser(c, bestAction.su));
  }
  if (!c.s.over) drive(c.endTurn(), botChooser(c));
}
