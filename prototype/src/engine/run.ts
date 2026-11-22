// 局内流程：地图、节点、奖励、商店、事件、换幕、逆位等级
import type { ContentDB } from './content';
import { rollNodeAffix } from './celestial';
import { Rng } from './rng';
import type { CardDef, Effect, RealSuit, RelicDef } from './types';
import type { CombatContext } from './combat';

export type NodeType =
  | 'fight' | 'elite' | 'campfire' | 'shop' | 'sun' | 'temperance' | 'judgment' | 'hanged' | 'altar' | 'mystery' | 'boss';

export const NODE_INFO: Record<NodeType, { name: string; arcana: string; desc: string }> = {
  fight: { name: '普通战', arcana: '逆位小阿卡纳', desc: '战斗' },
  elite: { name: '精英', arcana: 'VII 战车 / IV 皇帝 / 宫廷牌', desc: '精英战，必掉 1 个铭章' },
  campfire: { name: '篝火', arcana: 'IX 隐士', desc: '休息或冥想' },
  shop: { name: '商店', arcana: 'III 皇后', desc: '买牌、符石、铭章、删牌' },
  sun: { name: '宝箱', arcana: 'XIX 太阳', desc: '1 个铭章 + 星尘' },
  temperance: { name: '删改', arcana: 'XIV 节制', desc: '删 1 张牌或改 1 张牌的花色' },
  judgment: { name: '升级', arcana: 'XX 审判', desc: '免费升级 2 张牌' },
  hanged: { name: '献祭', arcana: 'XII 倒吊人', desc: '扣血换稀有牌或铭章' },
  altar: { name: '星坛', arcana: 'V 教皇', desc: '购买主命角色牌' },
  mystery: { name: '？', arcana: 'II 女祭司', desc: '女祭司的帷幕' },
  boss: { name: 'Boss', arcana: '', desc: '幕底 Boss' },
};

export type MysteryResult = 'upright' | 'reversed' | 'ambush' | 'sun' | 'shop' | 'altar';
export const MYSTERY_NAME: Record<MysteryResult, string> = {
  upright: '女祭司（正位）· 正面事件', reversed: '女祭司（逆位）· 代价事件', ambush: '逆位小阿卡纳 · 伏击战',
  sun: '太阳 · 宝箱', shop: '皇后 · 商店', altar: '教皇 · 星坛',
};
export const MYSTERY_FLAVOR: Record<MysteryResult, { title: string; subtitle: string }> = {
  upright: {
    title: 'II 女祭司 · 正位启幕',
    subtitle: '石榴纹丝绒帷幕向两侧悄然分开，黑白双柱间星光清澈——前方的际遇对你报以善意。',
  },
  reversed: {
    title: 'II 女祭司 · 逆位密语',
    subtitle: '倒悬新月在黑曜水镜里泛起微澜，暗影为强力馈赠标好了冷峻的筹码与代价。',
  },
  ambush: {
    title: '逆位小阿卡纳 · 星轨伏击',
    subtitle: '帷幕褶皱中寒芒骤现，被逆位星象驱使的守卫截断去路——唯有击败他们才能继续前行。',
  },
  sun: {
    title: 'XIX 太阳 · 黄金密匣',
    subtitle: '晨曦穿透黑曜穹顶，雕满太阳徽记的锻铜宝箱自动开启，星尘与铭章在暖光中苏醒。',
  },
  shop: {
    title: 'III 皇后 · 秘境行商',
    subtitle: '黑曜长廊深处铺开深翠丝绒桌布，皇后的铜秤、秘牌与符石正静候旅人驻足挑选。',
  },
  altar: {
    title: 'V 教皇 · 秘传星坛',
    subtitle: '双钥石柱间燃起不灭的圣坛星火，唯有与你共鸣的主命密传牌面正在坛心静静等候。',
  },
};

export interface MapNode {
  id: string;
  floor: number;
  col: number;
  type: NodeType;
  next: string[];
  visited: boolean;
  mystery: MysteryResult | null;
  revealed: boolean;
  encounterId?: string;
  affixId?: string | null;
}

export interface DeckCard {
  uid: number;
  id: string;
  up: boolean;
  suit?: RealSuit | null;
}

export interface RunState {
  seed: number;
  rng: number;
  ascension: number;
  mainId: string;
  companions: { id: string; resonance: boolean }[];
  act: number;
  hp: number;
  maxHp: number;
  gold: number;
  deck: DeckCard[];
  relics: string[];
  runes: (string | null)[];
  nodes: MapNode[];
  currentNodeId: string | null;
  removeCount: number;
  charPity: number;
  ambushMisses: number;
  legendsDropped: string[];
  seenEvents: string[];
  uidSeq: number;
  bossesBeaten: number;
  ending: null | 'true' | 'normal' | 'dead';
  log: string[];
  lastEliteEnc: string | null;
}

export interface RewardBundle {
  gold: number;
  cardChoices: string[];
  cardChoicesUp?: boolean[];
  extraCards: string[]; // 净化获得的正位牌 / 传说牌（可选择加入）
  rune: string | null;
  relic: string | null;
  relicChoices: string[]; // Boss 铭章三选一
  healBonus?: number;
  notes: string[];
}

export interface ShopState {
  cards: { id: string; price: number; sold: boolean }[];
  runes: { id: string; price: number; sold: boolean }[];
  relics: { id: string; price: number; sold: boolean }[];
  removePrice: number;
  removeUsed: boolean;
}

export interface AltarState {
  items: { id: string; price: number; sold: boolean }[];
  freeUsed: boolean;
}

export type Pending = { type: 'remove' } | { type: 'upgrade'; n: number } | { type: 'fight'; encounterId: string };

export const RUNE_SLOTS = 3;

export class RunManager {
  rngObj: Rng;
  constructor(public db: ContentDB, public r: RunState) {
    this.rngObj = new Rng(r.rng);
  }
  rng(): Rng {
    return this.rngObj;
  }
  sync() {
    this.r.rng = this.rngObj.state;
  }

  static offerMains(db: ContentDB, seed: number): string[] {
    return new Rng(seed ^ 0x9e3779b9).sample(db.characters.map((c) => c.id), 3);
  }

  static newRun(db: ContentDB, seed: number, ascension: number, mainId: string): RunManager {
    const main = db.charById.get(mainId)!;
    const r: RunState = {
      seed, rng: seed >>> 0, ascension, mainId, companions: [], act: 1,
      hp: ascension >= 6 ? 70 : 75, maxHp: ascension >= 6 ? 70 : 75, gold: 99,
      deck: [], relics: [], runes: [null, null, null], nodes: [], currentNodeId: null, removeCount: 0, charPity: 0,
      ambushMisses: 0, legendsDropped: [], seenEvents: [], uidSeq: 1, bossesBeaten: 0, ending: null, log: [], lastEliteEnc: null,
    };
    const m = new RunManager(db, r);
    for (const id of RunManager.starterDeckIds(db, mainId, ascension)) m.addCard(id);
    void main;
    m.generateMap();
    m.sync();
    return m;
  }

  static starterDeckIds(db: ContentDB, mainId: string, ascension: number): string[] {
    const main = db.charById.get(mainId)!;
    const ids = ['basic_sword_strike', 'basic_sword_strike', 'basic_wand_strike', 'basic_wand_strike',
      'basic_cup_guard', 'basic_cup_guard', 'basic_coin_guard', 'basic_coin_guard',
      ...main.cards.filter((c) => c.rarity === 'basic').map((c) => c.id)];
    if (ascension >= 8) ids.push('curse_confusion');
    return ids;
  }

  combatContext(affixId?: string | null): CombatContext {
    const resolvedAffix = affixId !== undefined ? affixId : (this.node(this.r.currentNodeId)?.affixId ?? null);
    return {
      mainId: this.r.mainId,
      companions: this.r.companions,
      relics: this.r.relics,
      ascension: this.r.ascension,
      act: this.r.act,
      affixId: resolvedAffix,
    };
  }

  hasRelicSpecial(sp: string) {
    return this.r.relics.some((id) => this.db.relicById.get(id)?.special === sp);
  }
  runeSlots(): number {
    return RUNE_SLOTS + (this.hasRelicSpecial('rune_slots_plus_1') ? 1 : 0);
  }
  ensureRuneSlots() {
    while (this.r.runes.length < this.runeSlots()) this.r.runes.push(null);
  }
  addCard(id: string, up = false) {
    this.r.deck.push({ uid: this.r.uidSeq++, id, up });
  }
  addRune(id: string): boolean {
    this.ensureRuneSlots();
    const i = this.r.runes.indexOf(null);
    if (i < 0) return false;
    this.r.runes[i] = id;
    return true;
  }
  addRelic(id: string) {
    if (this.r.relics.includes(id)) return;
    this.r.relics.push(id);
    this.ensureRuneSlots();
    const sp = this.db.relicById.get(id)?.special;
    if (sp === 'no_ambush_in_mystery_node') {
      for (const n of this.r.nodes) {
        if (n.type === 'mystery' && !n.visited && n.mystery === 'ambush') {
          n.mystery = null;
          if (this.hasRelicSpecial('reveal_mystery_node_orientation') || n.revealed) this.resolveMystery(n);
        }
      }
    }
    if (sp === 'reveal_mystery_node_orientation') this.preResolveMysteries();
  }
  heal(n: number) {
    this.r.hp = Math.min(this.r.maxHp, this.r.hp + Math.max(0, Math.floor(n)));
  }
  log(s: string) {
    this.r.log.push(s);
    if (this.r.log.length > 50) this.r.log.shift();
  }
  canUpgrade(c: DeckCard) {
    return !c.up && !!this.db.cards.get(c.id)?.upgrade;
  }
  upgradeCard(uid: number) {
    const c = this.r.deck.find((x) => x.uid === uid);
    if (c && this.canUpgrade(c)) c.up = true;
  }
  removeCard(uid: number) {
    this.r.deck = this.r.deck.filter((x) => x.uid !== uid);
  }
  ownedIds(): Set<string> {
    return new Set(this.r.deck.map((d) => d.id));
  }

  // ---------------- 地图 ----------------
  generateMap() {
    const rng = this.rng();
    const FLOORS = 13, COLS = 7, PATHS = 7;
    const key = (f: number, c: number) => `a${this.r.act}_f${f}_c${c}`;
    const nodes = new Map<string, MapNode>();
    const ensure = (f: number, c: number) => {
      const k = key(f, c);
      if (!nodes.has(k)) nodes.set(k, { id: k, floor: f, col: c, type: 'fight', next: [], visited: false, mystery: null, revealed: false, affixId: null });
      return nodes.get(k)!;
    };
    const canLink = (f: number, c: number, nc: number): boolean => {
      if (nc < 0 || nc >= COLS || Math.abs(nc - c) > 1) return false;
      for (const other of nodes.values()) {
        if (other.floor !== f || other.col === c) continue;
        for (const tid of other.next) {
          const tc = nodes.get(tid)!.col;
          if (other.col < c && tc > nc) return false;
          if (other.col > c && tc < nc) return false;
        }
      }
      return true;
    };
    const addEdge = (from: MapNode, to: MapNode) => {
      if (!from.next.includes(to.id)) from.next.push(to.id);
    };

    const starts = rng.shuffle([0, 1, 2, 3, 4, 5, 6]);
    for (let p = 0; p < PATHS; p++) {
      let col = p < 5 ? starts[p] : rng.int(0, COLS - 1);
      let prev = ensure(1, col);
      for (let f = 2; f <= FLOORS; f++) {
        const valid = [-1, 0, 1].map((d) => col + d).filter((nc) => canLink(f - 1, col, nc));
        const fresh = valid.filter((nc) => !prev.next.includes(key(f, nc)));
        const pool = fresh.length ? fresh : valid;
        const nc = pool.length ? rng.pick(pool) : col;
        const n = ensure(f, nc);
        addEdge(prev, n);
        col = nc;
        prev = n;
      }
    }

    const branchRatio = () => {
      const elig = [...nodes.values()].filter((n) => n.floor >= 1 && n.floor <= FLOORS - 1);
      return elig.length ? elig.filter((n) => n.next.length >= 2).length / elig.length : 1;
    };
    for (const n of rng.shuffle([...nodes.values()].filter((x) => x.floor >= 1 && x.floor <= FLOORS - 1))) {
      if (n.next.length >= 3) continue;
      if (n.next.length === 2 && !rng.chance(0.25)) continue;
      const targets = [...nodes.values()].filter(
        (t) => t.floor === n.floor + 1 && Math.abs(t.col - n.col) <= 1 && !n.next.includes(t.id) && canLink(n.floor, n.col, t.col),
      );
      if (targets.length) addEdge(n, rng.pick(targets));
    }
    let guard = 0;
    while (branchRatio() < 0.72 && guard++ < 40) {
      let added = false;
      const singles = rng.shuffle([...nodes.values()].filter((x) => x.floor >= 1 && x.floor <= FLOORS - 1 && x.next.length < 2));
      for (const n of singles) {
        const existingTargets = [...nodes.values()].filter(
          (t) => t.floor === n.floor + 1 && Math.abs(t.col - n.col) <= 1 && !n.next.includes(t.id) && canLink(n.floor, n.col, t.col),
        );
        if (existingTargets.length) {
          addEdge(n, rng.pick(existingTargets));
          added = true;
          if (branchRatio() >= 0.74) break;
          continue;
        }
        const candCols = rng.shuffle([n.col - 1, n.col + 1, n.col]).filter(
          (nc) => nc >= 0 && nc < COLS && !nodes.has(key(n.floor + 1, nc)) && canLink(n.floor, n.col, nc),
        );
        for (const nc of candCols) {
          if (n.floor + 1 === FLOORS) {
            const bridge = ensure(FLOORS, nc);
            addEdge(n, bridge);
            added = true;
            break;
          }
          const nextFloorTargets = [...nodes.values()].filter(
            (t2) => t2.floor === n.floor + 2 && Math.abs(t2.col - nc) <= 1 && canLink(n.floor + 1, nc, t2.col),
          );
          if (nextFloorTargets.length) {
            const bridge = ensure(n.floor + 1, nc);
            addEdge(n, bridge);
            addEdge(bridge, rng.pick(nextFloorTargets));
            const extra = nextFloorTargets.filter((t2) => !bridge.next.includes(t2.id) && canLink(bridge.floor, bridge.col, t2.col));
            if (extra.length) addEdge(bridge, rng.pick(extra));
            added = true;
            break;
          }
        }
        if (branchRatio() >= 0.74) break;
      }
      if (!added) break;
    }

    const boss: MapNode = { id: `a${this.r.act}_boss`, floor: 14, col: 3, type: 'boss', next: [], visited: false, mystery: null, revealed: true, affixId: null };
    for (const n of nodes.values()) {
      if (n.floor === FLOORS) n.next = [boss.id];
      else n.next.sort((a, b) => nodes.get(a)!.col - nodes.get(b)!.col);
    }

    const all = [...nodes.values()];
    for (const n of all) {
      if (n.floor === 1) n.type = 'fight';
      else if (n.floor === 7) n.type = 'sun';
      else if (n.floor === 13) n.type = 'campfire';
    }
    const parents = new Map<string, MapNode[]>();
    for (const n of all) {
      for (const tid of n.next) {
        if (tid === boss.id) continue;
        const arr = parents.get(tid) ?? [];
        arr.push(n);
        parents.set(tid, arr);
      }
    }
    const hasAdjType = (n: MapNode, t: NodeType) =>
      n.next.some((id) => nodes.get(id)?.type === t) || (parents.get(n.id) ?? []).some((p) => p.type === t);

    const cands = rng.shuffle(all.filter((n) => n.floor !== 1 && n.floor !== 7 && n.floor !== 13));
    const assigned = new Set<string>();
    const place = (type: NodeType, count: number, ok: (n: MapNode) => boolean, fallbackOk?: (n: MapNode) => boolean) => {
      for (let i = 0; i < count; i++) {
        const n = cands.find((x) => !assigned.has(x.id) && ok(x))
          ?? (fallbackOk ? cands.find((x) => !assigned.has(x.id) && fallbackOk(x)) : undefined);
        if (!n) return;
        n.type = type;
        assigned.add(n.id);
      }
    };
    const placedShops: MapNode[] = [];
    const placeShop = (minFloor: number, maxFloor: number) => {
      const floorOk = (n: MapNode) => !assigned.has(n.id) && n.floor >= minFloor && n.floor <= maxFloor;
      const spreadOk = (n: MapNode) => placedShops.every((s) => Math.abs(s.col - n.col) >= 2);
      const notSameFloor = (n: MapNode) => placedShops.every((s) => s.floor !== n.floor);
      const pick =
        cands.find((n) => floorOk(n) && !hasAdjType(n, 'shop') && spreadOk(n) && notSameFloor(n))
        ?? cands.find((n) => floorOk(n) && !hasAdjType(n, 'shop') && spreadOk(n))
        ?? cands.find((n) => floorOk(n) && !hasAdjType(n, 'shop'))
        ?? cands.find((n) => floorOk(n));
      if (pick) {
        pick.type = 'shop';
        assigned.add(pick.id);
        placedShops.push(pick);
      }
    };
    placeShop(3, 5);
    placeShop(7, 11);
    placeShop(7, 11);
    const elites = 3 + (this.r.ascension >= 1 ? 1 : 0);
    place('altar', 1, (n) => n.floor >= 4 && n.floor <= 10 && !hasAdjType(n, 'shop'), (n) => n.floor >= 4 && n.floor <= 10);
    place('elite', elites, (n) => n.floor >= 5 && n.floor <= 12 && !hasAdjType(n, 'elite'), (n) => n.floor >= 5 && n.floor <= 12);
    place('campfire', 1, (n) => n.floor >= 7 && n.floor <= 10);
    place('temperance', 1, (n) => n.floor >= 2);
    place('judgment', 1, (n) => n.floor >= 4);
    place('hanged', 1, (n) => n.floor >= 3);
    place('mystery', rng.int(7, 9), () => true);
    for (const n of cands) if (!assigned.has(n.id)) n.type = 'fight';

    const isMonotonousParent = (p: MapNode) => {
      if (p.next.length < 2) return false;
      const types = p.next.map((id) => nodes.get(id)?.type).filter(Boolean) as NodeType[];
      if (types.length < 2) return false;
      const t0 = types[0];
      if (t0 === 'fight' || t0 === 'sun' || t0 === 'campfire' || t0 === 'boss') return false;
      return types.every((t) => t === t0);
    };
    const okForType = (t: NodeType, n: MapNode, orig?: MapNode): boolean => {
      if (n.floor === 1 || n.floor === 7 || n.floor === 13) return false;
      if (t === 'elite') return n.floor >= 5 && n.floor <= 12;
      if (t === 'shop') {
        const early = orig ? orig.floor <= 5 : n.floor <= 5;
        const inBand = early ? (n.floor >= 3 && n.floor <= 5) : (n.floor >= 7 && n.floor <= 11);
        return inBand && !hasAdjType(n, 'altar') && !hasAdjType(n, 'shop');
      }
      if (t === 'altar') return n.floor >= 4 && n.floor <= 10 && !hasAdjType(n, 'shop');
      if (t === 'campfire') return n.floor >= 7 && n.floor <= 10;
      if (t === 'temperance') return n.floor >= 2;
      if (t === 'judgment') return n.floor >= 4;
      if (t === 'hanged') return n.floor >= 3;
      return true;
    };
    for (let pass = 0; pass < 10; pass++) {
      let changed = false;
      for (const p of all) {
        if (!isMonotonousParent(p)) continue;
        let resolved = false;
        for (const cid of p.next) {
          const c0 = nodes.get(cid)!;
          const t = c0.type;
          const fights = cands.filter((x) => x.type === 'fight' && okForType(t, x, c0));
          fights.sort((a, b) => {
            const sameA = a.floor === c0.floor ? 0 : 1;
            const sameB = b.floor === c0.floor ? 0 : 1;
            if (sameA !== sameB) return sameA - sameB;
            return (hasAdjType(a, t) ? 1 : 0) - (hasAdjType(b, t) ? 1 : 0);
          });
          for (const fNode of fights) {
            c0.type = 'fight';
            fNode.type = t;
            const bad = isMonotonousParent(p) || (parents.get(fNode.id) ?? []).some(isMonotonousParent);
            if (!bad) {
              changed = true;
              resolved = true;
              break;
            }
            fNode.type = 'fight';
            c0.type = t;
          }
          if (resolved) break;
        }
      }
      if (!changed) break;
    }

    const sorted = [...all.sort((a, b) => a.floor - b.floor || a.col - b.col), boss];
    const floorAffixes = new Map<number, string[]>();
    for (const n of sorted) {
      if (n.floor === 1 || n.type === 'boss') {
        n.affixId = null;
        continue;
      }
      if (n.type === 'elite' || (n.type === 'fight' && rng.chance(0.45))) {
        const used = floorAffixes.get(n.floor) ?? [];
        const affix = rollNodeAffix(this.r.act, n.type === 'elite' ? 'elite' : 'normal', rng, used);
        n.affixId = affix.id;
        used.push(affix.id);
        floorAffixes.set(n.floor, used);
      } else {
        n.affixId = null;
      }
    }
    this.r.nodes = sorted;
    this.r.currentNodeId = null;
    if (this.hasRelicSpecial('reveal_mystery_node_orientation')) this.preResolveMysteries();
  }

  node(id: string | null): MapNode | undefined {
    return id ? this.r.nodes.find((n) => n.id === id) : undefined;
  }
  availableNodes(): MapNode[] {
    const cur = this.node(this.r.currentNodeId);
    if (!cur) return this.r.nodes.filter((n) => n.floor === 1);
    return cur.next.map((id) => this.node(id)!).filter(Boolean);
  }
  currentFloor(): number {
    return this.node(this.r.currentNodeId)?.floor ?? 0;
  }

  resolveMystery(node: MapNode): MysteryResult {
    if (node.mystery && !(node.mystery === 'ambush' && this.hasRelicSpecial('no_ambush_in_mystery_node'))) {
      return node.mystery;
    }
    node.mystery = null;
    const rng = this.rng();
    const noAmbush = this.hasRelicSpecial('no_ambush_in_mystery_node');
    const pAmbush = noAmbush ? 0 : Math.min(0.95, 0.15 + 0.1 * this.r.ambushMisses);
    let res: MysteryResult;
    if (rng.chance(pAmbush)) {
      res = 'ambush';
      this.r.ambushMisses = 0;
    } else {
      if (!noAmbush) this.r.ambushMisses += 1;
      const table: [MysteryResult, number][] = [['upright', 44], ['reversed', 22], ['sun', 13], ['shop', 7], ['altar', 2]];
      res = rng.weighted(table, (t) => t[1])[0];
    }
    node.mystery = res;
    return res;
  }
  preResolveMysteries() {
    for (const n of this.r.nodes) if (n.type === 'mystery' && !n.visited) this.resolveMystery(n);
  }
  /** 符石「窥帷」：揭开下一层所有 ？ 节点 */
  revealNextLayer() {
    const f = this.currentFloor() + 1;
    for (const n of this.r.nodes) if (n.type === 'mystery' && n.floor === f) {
      this.resolveMystery(n);
      n.revealed = true;
    }
  }
  mysteryOrientation(n: MapNode): 'upright' | 'reversed' | null {
    if (!n.mystery) return null;
    return n.mystery === 'reversed' || n.mystery === 'ambush' ? 'reversed' : 'upright';
  }

  pickEncounter(tier: 'normal' | 'elite' | 'boss', floor: number): string {
    const rng = this.rng();
    const act = this.r.act;
    if (tier === 'normal') {
      let pool = this.db.encountersFor(act, 'normal', floor <= 3 ? 'early' : 'standard');
      if (!pool.length) pool = this.db.encountersFor(act, 'normal');
      return rng.weighted(pool, (e) => e.weight ?? 1).id;
    }
    if (tier === 'elite') {
      let pool = this.db.encountersFor(act, 'elite');
      if (pool.length > 1 && this.r.lastEliteEnc) pool = pool.filter((e) => e.id !== this.r.lastEliteEnc);
      const id = rng.pick(pool).id;
      this.r.lastEliteEnc = id;
      return id;
    }
    return this.db.encountersFor(act, 'boss')[0].id;
  }

  // ---------------- 奖励 ----------------
  rollRarity(w: [string, number][]): string {
    return this.rng().weighted(w, (x) => x[1])[0];
  }
  randomPublic(rarity: string, exclude: string[] = []): string {
    const pool = this.db.publicCards(rarity).filter((c) => !exclude.includes(c.id));
    return this.rng().pick(pool.length ? pool : this.db.publicCards(rarity)).id;
  }
  allowCharRare(): boolean {
    return this.r.bossesBeaten >= 2;
  }
  randomCharCard(exclude: string[] = [], rarity?: string): string | null {
    const rare = this.allowCharRare();
    let pool = this.db.characterPool(this.r.mainId, rare).filter((c) => !exclude.includes(c.id));
    if (rarity) {
      const f = pool.filter((c) => c.rarity === rarity);
      if (f.length) pool = f;
    } else {
      const w: [string, number][] = rare ? [['common', 60], ['uncommon', 30], ['rare', 10]] : [['common', 65], ['uncommon', 35]];
      const rr = this.rollRarity(w);
      const f = pool.filter((c) => c.rarity === rr);
      if (f.length) pool = f;
    }
    if (!pool.length) return null;
    return this.rng().pick(pool).id;
  }
  randomRelic(rarities: [string, number][]): string | null {
    const owned = new Set(this.r.relics);
    for (let tries = 0; tries < 6; tries++) {
      const rr = this.rollRarity(rarities);
      const pool = this.db.relics.filter((r) => r.rarity === rr && !owned.has(r.id));
      if (pool.length) return this.rng().pick(pool).id;
    }
    const any = this.db.relics.filter((r) => ['common', 'uncommon', 'rare'].includes(r.rarity) && !owned.has(r.id));
    return any.length ? this.rng().pick(any).id : null;
  }
  randomRune(): string {
    return this.rng().pick(this.db.runes).id;
  }

  combatRewards(
    summary: ReturnType<import('./combat').Combat['summary']>,
    tier: 'normal' | 'elite' | 'boss',
    ambush: boolean,
    affixId?: string | null,
  ): RewardBundle {
    const rng = this.rng();
    const b: RewardBundle = { gold: 0, cardChoices: [], extraCards: [], rune: null, relic: null, relicChoices: [], notes: [] };
    const pickCards = (rw: [string, number][], n: number): string[] => {
      const out: string[] = [];
      for (let i = 0; i < n; i++) out.push(this.randomPublic(this.rollRarity(rw), out));
      return out;
    };
    if (tier === 'normal') {
      b.gold = rng.int(15, 20);
      if (ambush) b.gold = Math.floor(b.gold * 1.5);
      b.cardChoices = pickCards([['common', 60], ['uncommon', 32], ['rare', 8]], 3);
      const guaranteed = this.r.charPity >= 6;
      if (guaranteed || rng.chance(0.08)) {
        const cc = this.randomCharCard(b.cardChoices);
        if (cc) {
          b.cardChoices[rng.int(0, 2)] = cc;
          this.r.charPity = 0;
          b.notes.push(guaranteed ? '角色牌保底触发' : '奖励中出现角色牌');
        } else this.r.charPity += 1;
      } else this.r.charPity += 1;
      if (rng.chance(0.4)) b.rune = this.randomRune();
    } else if (tier === 'elite') {
      b.gold = rng.int(30, 40);
      b.cardChoices = pickCards([['common', 45], ['uncommon', 40], ['rare', 15]], 3);
      const cc = this.randomCharCard(b.cardChoices);
      if (cc) b.cardChoices[rng.int(0, 2)] = cc;
      b.relic = this.randomRelic([['common', 50], ['uncommon', 33], ['rare', 17]]);
    } else {
      this.r.bossesBeaten += 1;
      b.gold = 80;
      const out: string[] = [];
      for (let i = 0; i < 3; i++) {
        const cc = this.randomCharCard(out);
        if (cc) out.push(cc);
      }
      b.cardChoices = out;
      b.relicChoices = this.db.relics.filter((r) => r.rarity === 'boss' && !this.r.relics.includes(r.id)).map((r) => r.id);
    }
    // 净化奖励
    const normalPurified: { id: string; name: string }[] = [];
    for (const e of summary) {
      if (!e.purified || !e.reward) continue;
      const def = this.db.cards.get(e.reward);
      if (!def) continue;
      if (e.tier === 'boss') {
        if (def.pool === 'legend') {
          if (this.r.legendsDropped.includes(def.id)) {
            b.gold += 50;
            b.notes.push(`${def.name} 已掉落过，改为 50 星尘`);
          } else {
            this.r.legendsDropped.push(def.id);
            b.extraCards.push(def.id);
            b.notes.push(`净化击杀：掉落正位传说牌「${def.name}」`);
          }
        } else {
          b.extraCards.push(def.id);
          b.notes.push(`净化击杀：奖励中出现正位牌「${def.name}」`);
        }
      } else if (e.tier === 'elite') {
        if (rng.chance(0.6)) {
          if (def.pool === 'legend') {
            if (this.r.legendsDropped.includes(def.id)) {
              b.gold += 50;
              b.notes.push(`净化精英（60% 命中）：${def.name} 已掉落过，改为 50 星尘`);
            } else {
              this.r.legendsDropped.push(def.id);
              b.extraCards.push(def.id);
              b.notes.push(`净化击杀（60% 命中）：掉落正位传说牌「${def.name}」`);
            }
          } else {
            b.extraCards.push(def.id);
            b.notes.push(`净化击杀（60% 命中）：奖励中出现正位牌「${def.name}」`);
          }
        } else {
          b.gold += 25;
          b.notes.push(`净化精英（60% 未命中「${def.name}」）：改为 +25 星尘`);
        }
      } else {
        normalPurified.push({ id: def.id, name: def.name });
      }
    }
    if (normalPurified.length >= 1) {
      const k = normalPurified.length;
      const chance = k === 1 ? 0.35 : k === 2 ? 0.6 : 0.8;
      const pct = Math.round(chance * 100);
      if (rng.chance(chance)) {
        const picked = rng.pick(normalPurified);
        b.extraCards.push(picked.id);
        b.notes.push(`净化 ${k} 敌（${pct}% 命中）：奖励中出现正位牌「${picked.name}」`);
      } else {
        b.gold += 8;
        b.notes.push(`净化 ${k} 敌（${pct}% 未命中正位牌）：改为 +8 星尘`);
      }
    }
    // 节点天象奖励加成
    const activeAffix = affixId !== undefined ? affixId : (this.node(this.r.currentNodeId)?.affixId ?? null);
    switch (activeAffix) {
      case 'wind_gale':
        b.gold += 15;
        b.notes.push('天象「疾风蚀甲」：额外 +15 星尘');
        break;
      case 'tide_surge':
        b.gold += 15;
        b.notes.push('天象「满潮溢流」：额外 +15 星尘');
        break;
      case 'ember_forge':
        if (b.cardChoices.length > 0) {
          b.cardChoicesUp = b.cardChoices.map((_, i) => i === 0 && !!this.db.cards.get(b.cardChoices[0])?.upgrade);
          if (b.cardChoicesUp[0]) b.notes.push('天象「余烬淬火」：首张可选卡牌已自动升级（+）');
        }
        break;
      case 'gilded_pact': {
        const bonus = Math.floor(b.gold * 0.6);
        b.gold += bonus;
        b.notes.push(`天象「星币密约」：星尘 +60%（+${bonus}）`);
        break;
      }
      case 'twin_eclipse': {
        const purCount = summary.filter((e) => e.purified).length;
        if (purCount > 0) {
          const bg = purCount * 20;
          b.gold += bg;
          b.notes.push(`天象「双星蚀刻」：净化 ${purCount} 敌，额外 +${bg} 星尘`);
        }
        break;
      }
      case 'iron_bastion':
        this.heal(6);
        b.healBonus = 6;
        b.notes.push('天象「铁壁对垒」：胜利回复 6 点生命');
        break;
      case 'prism_echo': {
        this.ensureRuneSlots();
        const hasSpace = this.r.runes.includes(null);
        if (!b.rune && hasSpace) {
          b.rune = this.randomRune();
          b.notes.push('天象「棱镜回声」：额外掉落 1 枚占星符石');
        } else {
          b.gold += 25;
          b.notes.push(`天象「棱镜回声」：${!hasSpace ? '符石托盘已满' : '已有符石掉落'}，改为 +25 星尘`);
        }
        break;
      }
    }
    this.sync();
    return b;
  }

  // ---------------- 商店 / 星坛 ----------------
  priceMult(): number {
    let m = 1;
    if (this.hasRelicSpecial('shop_discount_20')) m *= 0.8;
    if (this.r.ascension >= 9) m *= 1.15;
    return m;
  }
  makeShop(): ShopState {
    const rng = this.rng();
    const m = this.priceMult();
    const cards: ShopState['cards'] = [];
    const used: string[] = [];
    const add = (rarity: string, base: number) => {
      const id = this.randomPublic(rarity, used);
      used.push(id);
      cards.push({ id, price: Math.round(base * m), sold: false });
    };
    add('common', 50); add('common', 50); add('common', 50); add('uncommon', 75); add('rare', 150);
    const half = rng.int(0, cards.length - 1);
    cards[half].price = Math.round(cards[half].price / 2);
    const runes = rng.sample(this.db.runes, 3).map((r) => ({ id: r.id, price: Math.round(rng.int(50, 75) * m), sold: false }));
    const relicPrice: Record<string, number> = { common: 150, uncommon: 200, rare: 280, shop: 180 };
    const relics: ShopState['relics'] = [];
    const shopOnly = this.db.relics.filter((r) => r.rarity === 'shop' && !this.r.relics.includes(r.id));
    if (shopOnly.length) {
      const r = rng.pick(shopOnly);
      relics.push({ id: r.id, price: Math.round(relicPrice.shop * m), sold: false });
    }
    while (relics.length < 3) {
      const id = this.randomRelic([['common', 50], ['uncommon', 35], ['rare', 15]]);
      if (!id || relics.some((x) => x.id === id)) {
        if (!id) break;
        continue;
      }
      const def = this.db.relicById.get(id)!;
      relics.push({ id, price: Math.round((relicPrice[def.rarity] ?? 200) * m), sold: false });
    }
    this.sync();
    return { cards, runes, relics, removePrice: Math.round((75 + 25 * this.r.removeCount) * m), removeUsed: false };
  }
  makeAltar(): AltarState {
    const owned = this.ownedIds();
    const pool = this.db.characterPool(this.r.mainId, this.allowCharRare()).filter((c) => !owned.has(c.id));
    const pick = this.rng().sample(pool, 3);
    const order: Record<string, number> = { common: 0, uncommon: 1, rare: 2 };
    pick.sort((a, b) => order[a.rarity] - order[b.rarity]);
    const prices = [120, 150, 180];
    this.sync();
    return {
      items: pick.map((c, i) => ({ id: c.id, price: Math.round(prices[i] * this.priceMult()), sold: false })),
      freeUsed: false,
    };
  }

  // ---------------- 篝火 / 倒吊人 / 太阳 ----------------
  canRest(): boolean {
    return !this.hasRelicSpecial('boss_energy_plus_1_no_campfire_rest');
  }
  rest() {
    const pct = this.r.ascension >= 5 ? 0.25 : 0.3;
    this.heal(this.r.maxHp * pct);
  }
  sunReward(): { relic: string | null; gold: number } {
    const relic = this.randomRelic([['common', 60], ['uncommon', 30], ['rare', 10]]);
    const gold = this.rng().int(25, 50);
    this.sync();
    return { relic, gold };
  }

  // ---------------- 事件 ----------------
  pickEvent(kind: 'upright' | 'reversed'): string {
    const act = this.r.act;
    const taken = new Set([this.r.mainId, ...this.r.companions.map((c) => c.id)]);
    const ok = (e: import('./types').EventDef) => {
      if (!e.act.includes(act)) return false;
      if (kind === 'reversed') return e.kind === 'reversed';
      if (e.kind === 'upright') return true;
      if (e.kind === 'cameo') return !!e.cameo && !taken.has(e.cameo);
      if (e.kind === 'main_only') return e.main_only === this.r.mainId;
      return false;
    };
    let pool = this.db.events.filter((e) => ok(e) && !this.r.seenEvents.includes(e.id));
    if (!pool.length) pool = this.db.events.filter(ok);
    const ev = this.rng().pick(pool);
    this.r.seenEvents.push(ev.id);
    this.sync();
    return ev.id;
  }
  optionAvailable(outcomes: Effect[]): boolean {
    for (const o of outcomes) {
      if (o.op === 'lose_gold' && this.r.gold < o.n) return false;
      if (o.op === 'remove_card' && this.r.deck.length <= 1) return false;
    }
    return true;
  }
  applyOutcomes(outcomes: Effect[]): { log: string[]; pending: Pending[] } {
    const log: string[] = [];
    const pending: Pending[] = [];
    for (const o of outcomes) {
      const h = EVENT_OPS[o.op];
      if (!h) throw new Error(`未实现的事件 op：${o.op}`);
      h(this, o, log, pending);
    }
    this.sync();
    return { log, pending };
  }

  // ---------------- 换幕 ----------------
  companionOffer(): string[] {
    const taken = new Set([this.r.mainId, ...this.r.companions.map((c) => c.id)]);
    const pool = this.db.characters.map((c) => c.id).filter((id) => !taken.has(id));
    const out = this.rng().sample(pool, 3);
    this.sync();
    return out;
  }
  addCompanion(id: string) {
    const main = this.db.charById.get(this.r.mainId)!;
    const ch = this.db.charById.get(id)!;
    this.r.companions.push({ id, resonance: main.suit === ch.suit });
  }
  /** 击败本幕 Boss 后调用；返回是否进入下一幕 */
  onBossBeaten(trueEnding: boolean): 'next' | 'end' {
    if (this.r.act >= 3) {
      this.r.ending = trueEnding ? 'true' : 'normal';
      return 'end';
    }
    return 'next';
  }
  advanceAct() {
    const pct = this.r.ascension >= 9 ? 0.25 : 0.5;
    this.heal((this.r.maxHp - this.r.hp) * pct);
    this.r.act += 1;
    this.generateMap();
    this.sync();
  }
}

type EventOpHandler = (m: RunManager, o: Effect, log: string[], pending: Pending[]) => void;
/** 事件 outcome op 注册表（validate 读取） */
export const EVENT_OPS: Record<string, EventOpHandler> = {
  gain_gold(m, o, log) {
    m.r.gold += o.n;
    log.push(`获得 ${o.n} 星尘`);
  },
  lose_gold(m, o, log) {
    m.r.gold = Math.max(0, m.r.gold - o.n);
    log.push(`失去 ${o.n} 星尘`);
  },
  heal(m, o, log) {
    m.heal(o.n);
    log.push(`回复 ${o.n} 点生命`);
  },
  lose_hp(m, o, log) {
    m.r.hp = Math.max(1, m.r.hp - o.n);
    log.push(`失去 ${o.n} 点生命`);
  },
  max_hp(m, o, log) {
    m.r.maxHp = Math.max(1, m.r.maxHp + o.n);
    if (o.n > 0) m.r.hp += o.n;
    m.r.hp = Math.min(m.r.hp, m.r.maxHp);
    log.push(`最大生命 ${o.n > 0 ? '+' : ''}${o.n}`);
  },
  add_card(m, o, log) {
    let id: string | null = null;
    if (o.card_id) id = o.card_id;
    else if (o.pool === 'character') id = m.randomCharCard([...m.ownedIds()], o.rarity) ?? m.randomCharCard([], o.rarity);
    else id = m.randomPublic(o.rarity ?? 'common');
    if (id) {
      m.addCard(id);
      log.push(`获得卡牌「${m.db.card(id).name}」`);
    }
  },
  remove_card(_m, _o, _log, pending) {
    pending.push({ type: 'remove' });
  },
  upgrade_card(m, o, log, pending) {
    const n = o.n ?? 1;
    if (o.random) {
      const ups = m.rng().sample(m.r.deck.filter((c) => m.canUpgrade(c)), n);
      for (const c of ups) {
        c.up = true;
        log.push(`升级「${m.db.card(c.id).name}」`);
      }
    } else pending.push({ type: 'upgrade', n });
  },
  add_relic(m, o, log) {
    const id = m.randomRelic([[o.rarity ?? 'common', 1]]);
    if (id) {
      m.addRelic(id);
      log.push(`获得铭章「${m.db.relicById.get(id)!.name}」`);
    }
  },
  add_rune(m, _o, log) {
    const id = m.randomRune();
    if (m.addRune(id)) log.push(`获得符石「${m.db.runeById.get(id)!.name}」`);
    else log.push('符石托盘已满，符石滚落在地');
  },
  add_curse(m, o, log) {
    m.addCard(o.card_id);
    log.push(`获得诅咒「${m.db.card(o.card_id).name}」`);
  },
  fight(_m, o, _log, pending) {
    pending.push({ type: 'fight', encounterId: o.encounter_id });
  },
};

export function relicPriceLabel(r: RelicDef) {
  return r.rarity;
}
export type { CardDef };
