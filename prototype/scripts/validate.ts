// npm run validate：遍历全部数据，检查未实现的 op / 词条 / 触发器 / 条件 / 缩放源 / special / 引用缺失，
// 并对每张牌、每个符石、敌人、铭章、事件选项做一次实际运行冒烟测试。
import { getDB } from '../src/engine/content';
import {
  PLAYER_OPS, ENEMY_OPS, CONDITIONS, SOURCES, STATUSES, KEYWORDS, TRIGGERS,
  CHARACTER_SPECIALS, RELIC_SPECIALS, RUNE_SPECIALS, ENEMY_SPECIALS, CARD_CODE_SPECIALS, Combat, drive,
} from '../src/engine/combat';
import type { CombatContext } from '../src/engine/combat';
import { EVENT_OPS, RunManager } from '../src/engine/run';
import { botChooser, botTurn } from '../src/engine/bot';
import type { CardDef, Effect } from '../src/engine/types';

const db = getDB();
const errors: string[] = [];
const warnings: string[] = [];
const used = { ops: new Set<string>(), triggers: new Set<string>(), conds: new Set<string>(), sources: new Set<string>(), keywords: new Set<string>(), statuses: new Set<string>() };
const err = (where: string, msg: string) => errors.push(`[错误] ${where}：${msg}`);
const warn = (where: string, msg: string) => warnings.push(`[提示] ${where}：${msg}`);
const SUITS4 = ['sword', 'cup', 'wand', 'coin'];
const isNum = (v: unknown) => typeof v === 'number' && Number.isFinite(v);

function checkCond(cond: any, where: string) {
  if (!cond || typeof cond !== 'object') return err(where, `cond 格式错误 ${JSON.stringify(cond)}`);
  const keys = Object.keys(cond);
  if (keys.length !== 1) err(where, `cond 只能有一个键：${JSON.stringify(cond)}`);
  for (const k of keys) {
    used.conds.add(k);
    if (!CONDITIONS[k]) { err(where, `未实现的条件 ${k}`); continue; }
    const v = cond[k];
    if (k === 'target_has') {
      if (!STATUSES.includes(v?.status) || !isNum(v?.n)) err(where, `target_has 参数错误 ${JSON.stringify(v)}`);
    } else if (k === 'suit_played_this_turn') {
      if (!SUITS4.includes(v?.suit) || !isNum(v?.n)) err(where, `suit_played_this_turn 参数错误 ${JSON.stringify(v)}`);
    } else if (k === 'hp_lost_this_turn' || k === 'purified_this_turn') {
      if (typeof v !== 'boolean') err(where, `${k} 应为 true/false`);
    } else if (!isNum(v)) err(where, `${k} 应为数字`);
  }
}

function checkTrigger(t: unknown, where: string) {
  if (typeof t !== 'string') return err(where, `trigger 格式错误 ${JSON.stringify(t)}`);
  used.triggers.add(t);
  const [base, arg] = t.split(':');
  if (!TRIGGERS.includes(base)) return err(where, `未实现的触发器 ${t}`);
  if (base === 'suit_played' && !SUITS4.includes(arg)) err(where, `suit_played 花色错误 ${t}`);
  if (base === 'chain_reached' && !(Number(arg) >= 2)) err(where, `chain_reached 参数错误 ${t}`);
  if (base !== 'suit_played' && base !== 'chain_reached' && arg !== undefined) err(where, `触发器 ${t} 不应带参数`);
}

function checkPlusPer(e: Effect, where: string) {
  if (!e.plus_per) return;
  used.sources.add(e.plus_per.source);
  if (!SOURCES[e.plus_per.source]) err(where, `未实现的缩放源 ${e.plus_per.source}`);
  if (!isNum(e.plus_per.k)) err(where, 'plus_per.k 应为数字');
}

function needCard(id: unknown, where: string) {
  if (typeof id !== 'string' || !db.cards.has(id)) err(where, `引用缺失：卡牌 ${String(id)}`);
}

function checkPlayerEffects(list: unknown, where: string, inHook = false) {
  if (!Array.isArray(list)) return err(where, 'effects 不是数组');
  list.forEach((e: Effect, i) => {
    const w = `${where}.effects[${i}]`;
    if (!e || typeof e.op !== 'string') return err(w, '缺少 op');
    used.ops.add(e.op);
    if (!PLAYER_OPS[e.op]) return err(w, `未实现的 op ${e.op}`);
    checkPlusPer(e, w);
    switch (e.op) {
      case 'damage':
        if (!isNum(e.value)) err(w, 'damage 缺少 value');
        if (e.hits !== undefined && !isNum(e.hits)) err(w, 'hits 应为数字');
        if (!['enemy', 'all', 'random'].includes(e.target ?? 'enemy')) err(w, `damage target 非法 ${e.target}`);
        break;
      case 'block': if (!isNum(e.value)) err(w, 'block 缺少 value'); break;
      case 'draw': case 'energy': case 'heal': case 'lose_hp': case 'scry': case 'gain_gold':
        if (!isNum(e.n)) err(w, `${e.op} 缺少 n`); break;
      case 'apply':
        used.statuses.add(e.status);
        if (!STATUSES.includes(e.status)) err(w, `未实现的状态 ${e.status}`);
        if (!isNum(e.n)) err(w, 'apply 缺少 n');
        if (!['enemy', 'all', 'self'].includes(e.target ?? 'enemy')) err(w, `apply target 非法 ${e.target}`);
        break;
      case 'verdict':
        if (!['enemy', 'all'].includes(e.target ?? 'enemy')) err(w, `verdict target 非法 ${e.target}`);
        break;
      case 'create':
        needCard(e.card_id, w);
        if (!isNum(e.n)) err(w, 'create 缺少 n');
        if (!['hand', 'draw', 'discard'].includes(e.to)) err(w, `create to 非法 ${e.to}`);
        break;
      case 'discard': case 'exhaust_hand':
        if (!isNum(e.n)) err(w, `${e.op} 缺少 n`);
        if (typeof e.choose !== 'boolean') warn(w, `${e.op} 未写 choose，按随机处理`);
        break;
      case 'purify_progress':
        if (!isNum(e.n)) err(w, 'purify_progress 缺少 n');
        if (!['enemy', 'all'].includes(e.target ?? 'enemy')) err(w, `purify_progress target 非法 ${e.target}`);
        break;
      case 'chain_set': if (!SUITS4.includes(e.suit)) err(w, `chain_set 花色非法 ${e.suit}`); break;
      case 'if':
        checkCond(e.cond, w);
        checkPlayerEffects(e.then ?? [], `${w}.then`, inHook);
        if (e.else) checkPlayerEffects(e.else, `${w}.else`, inHook);
        break;
      case 'hook':
        if (inHook) err(w, 'hook 不能嵌套');
        checkTrigger(e.trigger, w);
        if (e.cond) checkCond(e.cond, w);
        if (e.limit_per_turn !== undefined && !isNum(e.limit_per_turn)) err(w, 'limit_per_turn 应为数字');
        checkPlayerEffects(e.effects, `${w}.hook`, true);
        break;
    }
  });
}

function checkKeywords(kws: unknown, where: string) {
  if (!Array.isArray(kws)) return err(where, 'keywords 不是数组');
  for (const k of kws) {
    used.keywords.add(String(k).split(':')[0]);
    if (typeof k !== 'string') { err(where, `词条格式错误 ${k}`); continue; }
    if (k.startsWith('contract:')) {
      if (!(Number(k.split(':')[1]) > 0)) err(where, `契约参数错误 ${k}`);
    } else if (!KEYWORDS.includes(k) || k === 'contract') err(where, `未实现的词条 ${k}`);
  }
}

const POOLS = ['basic', 'public', 'character', 'legend', 'status', 'curse', 'token'];
const RARITIES = ['basic', 'common', 'uncommon', 'rare', 'legend', 'special'];
const TYPES = ['attack', 'skill', 'power', 'status', 'curse'];
function checkCard(c: CardDef, where: string) {
  const w = `${where} ${c.id}`;
  if (!/^[a-z0-9_]+$/.test(c.id)) err(w, 'id 必须小写英文+下划线');
  if (!POOLS.includes(c.pool)) err(w, `pool 非法 ${c.pool}`);
  if (![...SUITS4, 'none'].includes(c.suit)) err(w, `suit 非法 ${c.suit}`);
  if (!RARITIES.includes(c.rarity)) err(w, `rarity 非法 ${c.rarity}`);
  if (!TYPES.includes(c.type)) err(w, `type 非法 ${c.type}`);
  if (!isNum(c.cost) || c.cost < -1 || c.cost > 3) err(w, `cost 非法 ${c.cost}`);
  if (!c.name || !c.text) err(w, '缺少 name / text');
  checkKeywords(c.keywords, w);
  checkPlayerEffects(c.effects, w);
  if (c.cost === -1 && !c.keywords.includes('unplayable')) warn(w, 'cost=-1 但没有「不可打出」词条');
  if (c.type !== 'power' && c.type !== 'status' && c.type !== 'curse' && c.effects.some((e) => e.op === 'hook')) err(w, '非能力牌不应有 hook');
  if (c.upgrade) {
    if (!isNum(c.upgrade.cost)) err(w, 'upgrade.cost 缺失');
    checkKeywords(c.upgrade.keywords ?? [], `${w}.upgrade`);
    checkPlayerEffects(c.upgrade.effects, `${w}.upgrade`);
  } else if (['basic', 'public', 'character', 'legend'].includes(c.pool)) err(w, '可抓的牌缺少升级版');
  if (c.notes && /特判|代码/.test(c.notes) && (c.type === 'status' || c.type === 'curse') && !CARD_CODE_SPECIALS[c.id] && !c.effects.length)
    err(w, `notes 要求代码特判但未实现：${c.notes}`);
}

// ---------------- 静态检查 ----------------
for (const c of db.raw['cards_public.json'] as CardDef[]) checkCard(c, 'cards_public.json');
for (const c of db.raw['cards_misc.json'] as CardDef[]) checkCard(c, 'cards_misc.json');
for (const id of Object.keys(CARD_CODE_SPECIALS)) if (!db.cards.has(id)) err('CARD_CODE_SPECIALS', `代码特判的卡牌 ${id} 不存在`);
const pub = db.publicCards();
for (const s of SUITS4) {
  const n = pub.filter((c) => c.suit === s).length;
  if (n !== 14) warn('cards_public.json', `${s} 花色公共牌 ${n} 张（规范 14）`);
}

for (const ch of db.characters) {
  const w = `characters/${ch.id}.json`;
  if (!SUITS4.includes(ch.suit)) err(w, `suit 非法 ${ch.suit}`);
  checkPlayerEffects(ch.main_passive.effects, `${w}.main_passive`);
  if (ch.main_passive.special && !CHARACTER_SPECIALS[ch.main_passive.special]) err(w, `未实现的角色 special ${ch.main_passive.special}`);
  checkPlayerEffects(ch.companion_passive.effects, `${w}.companion_passive`);
  checkPlayerEffects(ch.resonance_upgrade.effects, `${w}.resonance_upgrade`);
  if ((ch.companion_passive as any).special || (ch.resonance_upgrade as any).special) err(w, '副命被动不应使用 special');
  if (ch.cards.length !== 14) err(w, `角色牌 ${ch.cards.length} 张（应 14）`);
  if (ch.cards.filter((c) => c.rarity === 'basic').length !== 2) err(w, '主命起始牌应为 2 张');
  for (const c of ch.cards) {
    checkCard(c, w);
    if (c.owner !== ch.id) err(`${w} ${c.id}`, `owner 应为 ${ch.id}`);
    if (c.suit !== ch.suit) err(`${w} ${c.id}`, `角色牌花色应为 ${ch.suit}`);
  }
}

for (const en of db.enemies.values()) {
  const w = `enemies.json ${en.id}`;
  if (!SUITS4.includes(en.suit)) err(w, `suit 非法 ${en.suit}`);
  if (!Array.isArray(en.hp) || en.hp.length !== 2 || en.hp[0] > en.hp[1]) err(w, 'hp 应为 [min,max]');
  if (!isNum(en.purify_need)) err(w, '缺少 purify_need');
  if (!['sequence', 'weighted'].includes(en.pattern)) err(w, `pattern 非法 ${en.pattern}`);
  if (!['normal', 'elite', 'boss'].includes(en.tier)) err(w, `tier 非法 ${en.tier}`);
  if (en.special?.id && !ENEMY_SPECIALS[en.special.id]) err(w, `未实现的敌人 special ${en.special.id}`);
  if (en.purify_reward) needCard(en.purify_reward, `${w}.purify_reward`);
  if (en.special?.id?.startsWith('court_')) {
    const rank = en.special.id.replace('court_', '');
    for (const s of SUITS4) needCard(`${s}_${rank}`, `${w} 宫廷牌净化奖励`);
  }
  if (!en.moves.length) err(w, '没有招式');
  en.moves.forEach((m, mi) => {
    const mw = `${w}.moves[${mi}]`;
    if (!['attack', 'block', 'buff', 'debuff', 'add_card', 'unknown'].includes(m.intent)) err(mw, `intent 非法 ${m.intent}`);
    for (const e of m.effects) {
      used.ops.add(e.op);
      if (!ENEMY_OPS[e.op]) { err(mw, `未实现的敌人 op ${e.op}`); continue; }
      if (e.op === 'damage' && (e.target !== 'player' || !isNum(e.value))) err(mw, 'damage 需要 value 且 target=player');
      if (e.op === 'apply') {
        used.statuses.add(e.status);
        if (!STATUSES.includes(e.status)) err(mw, `未实现的状态 ${e.status}`);
        if (!['player', 'self'].includes(e.target)) err(mw, `apply target 非法 ${e.target}`);
      }
      if (e.op === 'block' && !isNum(e.value)) err(mw, 'block 缺少 value');
      if (e.op === 'add_card') {
        needCard(e.card_id, mw);
        if (!['hand', 'draw', 'discard'].includes(e.to)) err(mw, `add_card to 非法 ${e.to}`);
      }
      if (e.op === 'forbid_suit') {
        if (![...SUITS4, 'random', 'most_played'].includes(e.suit)) err(mw, `forbid_suit 参数非法 ${e.suit}`);
        if (en.special?.id !== 'emperor_edict') err(mw, 'forbid_suit 只允许逆位皇帝使用');
      }
    }
  });
}
for (const enc of db.encounters) {
  const w = `enemies.json 遭遇 ${enc.id}`;
  if (!enc.enemies.length || enc.enemies.length > 3) err(w, '敌人数量应为 1～3');
  for (const id of enc.enemies) if (!db.enemies.has(id)) err(w, `引用缺失：敌人 ${id}`);
}
for (const act of [1, 2, 3]) {
  for (const tier of ['normal', 'elite', 'boss']) if (!db.encountersFor(act, tier).length) err('enemies.json', `第 ${act} 幕没有 ${tier} 遭遇`);
  if (!db.encountersFor(act, 'normal', 'early').length) warn('enemies.json', `第 ${act} 幕没有 early 池遭遇（将回退到全部普通遭遇）`);
}

for (const r of db.relics) {
  const w = `relics.json ${r.id}`;
  if (!['common', 'uncommon', 'rare', 'shop', 'boss'].includes(r.rarity)) err(w, `rarity 非法 ${r.rarity}`);
  checkPlayerEffects(r.effects, w);
  for (const e of r.effects) if (e.op !== 'hook') err(w, '铭章 effects 只能是 hook');
  if (r.special && !RELIC_SPECIALS[r.special]) err(w, `未实现的铭章 special ${r.special}`);
  if (!r.special && !r.effects.length) err(w, '铭章既没有 effects 也没有 special');
}
for (const r of db.runes) {
  const w = `runes.json ${r.id}`;
  if (!['none', 'enemy'].includes(r.target)) err(w, `target 非法 ${r.target}`);
  checkPlayerEffects(r.effects, w);
  if (r.special && !RUNE_SPECIALS[r.special]) err(w, `未实现的符石 special ${r.special}`);
  if (!r.special && !r.effects.length) err(w, '符石既没有 effects 也没有 special');
}
for (const ev of db.events) {
  const w = `events.json ${ev.id}`;
  if (!['upright', 'reversed', 'cameo', 'main_only'].includes(ev.kind)) err(w, `kind 非法 ${ev.kind}`);
  if (ev.kind === 'cameo' && !db.charById.has(ev.cameo ?? '')) err(w, `cameo 角色不存在 ${ev.cameo}`);
  if (ev.kind === 'main_only' && !db.charById.has(ev.main_only ?? '')) err(w, `main_only 角色不存在 ${ev.main_only}`);
  if (!ev.options?.length) err(w, '没有选项');
  ev.options.forEach((o, oi) => {
    for (const e of o.outcomes) {
      const ow = `${w}.options[${oi}]`;
      used.ops.add(e.op);
      if (!EVENT_OPS[e.op]) { err(ow, `未实现的事件 op ${e.op}`); continue; }
      if (['gain_gold', 'lose_gold', 'heal', 'lose_hp', 'max_hp'].includes(e.op) && !isNum(e.n)) err(ow, `${e.op} 缺少 n`);
      if (e.op === 'add_card') {
        if (e.card_id) needCard(e.card_id, ow);
        else if (!['public', 'character'].includes(e.pool) || !['common', 'uncommon', 'rare'].includes(e.rarity)) err(ow, `add_card pool/rarity 非法 ${e.pool}/${e.rarity}`);
      }
      if (e.op === 'add_curse') {
        needCard(e.card_id, ow);
        if (db.cards.get(e.card_id)?.type !== 'curse') err(ow, `${e.card_id} 不是诅咒牌`);
      }
      if (e.op === 'add_relic' && !['common', 'uncommon', 'rare'].includes(e.rarity)) err(ow, `add_relic rarity 非法 ${e.rarity}`);
      if (e.op === 'upgrade_card' && (!isNum(e.n) || typeof e.random !== 'boolean')) err(ow, 'upgrade_card 需要 n 与 random');
      if (e.op === 'fight' && !db.encounterById.has(e.encounter_id)) err(ow, `引用缺失：遭遇 ${e.encounter_id}`);
    }
  });
}
for (const ch of db.characters) {
  if (!db.events.some((e) => e.kind === 'main_only' && e.main_only === ch.id)) warn('events.json', `${ch.id} 没有主命专属事件`);
}

// ---------------- 运行冒烟测试 ----------------
const baseDeck = RunManager.starterDeckIds(db, 'gemini', 0).map((id) => ({ id, up: false }));
const ctxOf = (over: Partial<CombatContext> = {}): CombatContext => ({ mainId: 'gemini', companions: [], relics: [], ascension: 0, ...over });
let smoke = 0;
function smokeTry(where: string, fn: () => void) {
  smoke++;
  try { fn(); } catch (e) { err(`运行 ${where}`, (e as Error).stack?.split('\n').slice(0, 3).join(' | ') ?? String(e)); }
}
function makeCombat(ctx: CombatContext, enemyIds = ['act1_sword_ace', 'act1_cup_two', 'act1_coin_two'], deck = baseDeck, seed = 7) {
  const c = Combat.create(db, ctx, { deck, hp: 75, maxHp: 75, enemyIds, seed, runes: [null, null, null] });
  drive(c.start(), botChooser(c));
  return c;
}
// 每张牌（普通 + 升级）都实际打一次
for (const card of db.cards.values()) {
  for (const up of [false, true]) {
    if (up && !card.upgrade) continue;
    const mainId = card.owner ?? 'gemini';
    smokeTry(`${card.id}${up ? '+' : ''}`, () => {
      const c = makeCombat(ctxOf({ mainId }));
      const inst = { uid: c.s.uidSeq++, id: card.id, up, charge: 1 };
      c.s.hand.push(inst);
      c.s.player.energy = 9;
      if (c.canPlay(inst).ok) drive(c.playCard(inst.uid, c.aliveEnemies()[0]?.uid), botChooser(c));
      drive(c.endTurn(), botChooser(c));
      for (let i = 0; i < 2 && !c.s.over; i++) botTurn(c);
    });
  }
}
// 每个符石
for (const r of db.runes) smokeTry(`符石 ${r.id}`, () => {
  const c = makeCombat(ctxOf());
  c.s.runes[0] = r.id;
  drive(c.useRune(0, c.aliveEnemies()[0]?.uid), botChooser(c));
  botTurn(c);
});
// 每个铭章
for (const r of db.relics) smokeTry(`铭章 ${r.id}`, () => {
  const c = makeCombat(ctxOf({ relics: [r.id] }));
  for (let i = 0; i < 4 && !c.s.over; i++) botTurn(c);
});
// 每位角色（主命 / 同花色伴星 / 异花色伴星）
for (const ch of db.characters) {
  smokeTry(`主命 ${ch.id}`, () => {
    const deck = RunManager.starterDeckIds(db, ch.id, 8).map((id) => ({ id, up: false }));
    const c = makeCombat(ctxOf({ mainId: ch.id, ascension: 10 }), undefined, deck);
    for (let i = 0; i < 5 && !c.s.over; i++) botTurn(c);
  });
  for (const res of [true, false]) smokeTry(`伴星 ${ch.id}${res ? '（共鸣）' : ''}`, () => {
    const c = makeCombat(ctxOf({ companions: [{ id: ch.id, resonance: res }] }));
    for (let i = 0; i < 3 && !c.s.over; i++) botTurn(c);
  });
}
// 每个遭遇打到结束（或 30 回合）
for (const enc of db.encounters) smokeTry(`遭遇 ${enc.id}`, () => {
  const c = makeCombat(ctxOf({ ascension: 10 }), enc.enemies);
  for (let i = 0; i < 30 && !c.s.over; i++) botTurn(c);
});
// 每个事件选项
for (const ev of db.events) ev.options.forEach((o, oi) => smokeTry(`事件 ${ev.id}#${oi}`, () => {
  const m = RunManager.newRun(db, 99 + oi, 0, ev.main_only ?? 'gemini');
  m.r.gold = 500;
  m.applyOutcomes(o.outcomes);
}));
// 地图生成与 ？ 节点
smokeTry('地图生成', () => {
  for (let seed = 1; seed <= 30; seed++) {
    const m = RunManager.newRun(db, seed, seed % 11, db.characters[seed % 8].id);
    for (const act of [1, 2, 3]) {
      if (act > 1) m.advanceAct();
      const q = m.r.nodes.filter((n) => n.type === 'mystery').length;
      if (q < 7 || q > 9) warn('地图', `seed ${seed} 第 ${act} 幕 ？ 节点 ${q} 个`);
      if (m.r.nodes.some((n) => n.type === 'elite' && n.floor <= 4)) err('地图', '第 1～4 层出现精英');
      for (const n of m.r.nodes) if (n.type === 'mystery') m.resolveMystery(n);
      m.makeShop(); m.makeAltar(); m.sunReward();
    }
  }
});

// ---------------- 报告 ----------------
const implementedOps = new Set([...Object.keys(PLAYER_OPS), ...Object.keys(ENEMY_OPS), ...Object.keys(EVENT_OPS)]);
console.log('==== AI 塔罗尖塔 · 数据校验 ====');
console.log(`卡牌 ${db.cards.size} 张 / 角色 ${db.characters.length} / 敌人 ${db.enemies.size} / 遭遇 ${db.encounters.length} / 铭章 ${db.relics.length} / 符石 ${db.runes.length} / 事件 ${db.events.length}`);
console.log(`已实现 op ${implementedOps.size} 个：${[...implementedOps].join(', ')}`);
console.log(`数据中使用的 op ${used.ops.size} 个；触发器 ${used.triggers.size} 种；条件 ${used.conds.size} 种；缩放源 ${used.sources.size} 种；词条 ${used.keywords.size} 种；状态 ${used.statuses.size} 种`);
const specials = { 角色: CHARACTER_SPECIALS, 铭章: RELIC_SPECIALS, 符石: RUNE_SPECIALS, 敌人: ENEMY_SPECIALS, 卡牌特判: CARD_CODE_SPECIALS };
console.log(`代码实现的 special：${Object.entries(specials).map(([k, v]) => `${k} ${Object.keys(v).length}`).join('，')}`);
console.log(`冒烟测试 ${smoke} 项`);
for (const w of warnings) console.log(w);
for (const e of errors) console.log(e);
console.log(`\n结果：${errors.length} 个错误，${warnings.length} 个提示`);
process.exit(errors.length ? 1 : 0);
