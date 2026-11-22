// npm run sim：无界面自动对战。8 位主命 × 第 1 幕全部遭遇 × 每个遭遇 N 次（默认 200）
import { writeFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { dirname, join } from 'node:path';
import { getDB } from '../src/engine/content';
import { Combat, drive } from '../src/engine/combat';
import { RunManager } from '../src/engine/run';
import { botChooser, botTurn } from '../src/engine/bot';

const db = getDB();
const RUNS = Number(process.env.SIM_RUNS ?? process.argv[2] ?? 200);
const ACT = 1;
const START_HP = 75;
const MAX_TURNS = 50;
const encounters = db.encounters.filter((e) => e.act === ACT);

interface Agg { fights: number; wins: number; turns: number; hpLost: number; purifies: number }
const newAgg = (): Agg => ({ fights: 0, wins: 0, turns: 0, hpLost: 0, purifies: 0 });
const perMain = new Map<string, Agg>();
const perMainTier = new Map<string, Agg>();
const perMainEnc = new Map<string, Agg>();
const perEnemy = new Map<string, { kills: number; killTurnSum: number; seen: number; purified: number }>();

const t0 = Date.now();
let seed = 20261120;
for (const ch of db.characters) {
  const deck = RunManager.starterDeckIds(db, ch.id, 0).map((id) => ({ id, up: false }));
  for (const enc of encounters) {
    for (let i = 0; i < RUNS; i++) {
      seed = (seed * 1664525 + 1013904223) >>> 0;
      const c = Combat.create(db, { mainId: ch.id, companions: [], relics: [], ascension: 0 }, {
        deck, hp: START_HP, maxHp: START_HP, enemyIds: enc.enemies, seed,
      });
      drive(c.start(), botChooser(c));
      while (!c.s.over && c.s.turn <= MAX_TURNS) botTurn(c);
      const win = c.s.over === 'win';
      const lost = START_HP - (win ? c.s.player.hp : 0);
      const add = (m: Map<string, Agg>, k: string) => {
        const a = m.get(k) ?? newAgg();
        a.fights++;
        if (win) a.wins++;
        a.turns += c.s.turn;
        a.hpLost += lost;
        a.purifies += c.s.enemies.filter((e) => e.purifiedEver).length;
        m.set(k, a);
      };
      add(perMain, ch.id);
      add(perMainTier, `${ch.id}|${enc.tier}`);
      add(perMainEnc, `${ch.id}|${enc.id}`);
      for (const en of c.s.enemies) {
        const p = perEnemy.get(en.defId) ?? { kills: 0, killTurnSum: 0, seen: 0, purified: 0 };
        p.seen++;
        if (!en.alive) {
          p.kills++;
          p.killTurnSum += en.killedTurn;
        }
        if (en.purifiedEver) p.purified++;
        perEnemy.set(en.defId, p);
      }
    }
  }
  const a = perMain.get(ch.id)!;
  console.log(`${ch.name.padEnd(10)} 胜率 ${((a.wins / a.fights) * 100).toFixed(1)}%  平均回合 ${(a.turns / a.fights).toFixed(2)}  平均掉血 ${(a.hpLost / a.fights).toFixed(1)}  （${((Date.now() - t0) / 1000).toFixed(0)}s）`);
}

const pct = (a: Agg | undefined) => (a && a.fights ? `${((a.wins / a.fights) * 100).toFixed(1)}%` : '—');
const lines: string[] = [];
lines.push('# 模拟对战报告 · 第 1 幕（sim_report）');
lines.push('');
lines.push(`> 生成时间：${new Date().toLocaleString('zh-CN', { hour12: false })}；命令 \`npm.cmd run sim\`；耗时 ${((Date.now() - t0) / 1000).toFixed(1)} 秒。`);
lines.push(`> 条件：每位主命用起始牌组（8 张基础牌 + 2 张主命起始牌，共 10 张），生命 ${START_HP}，无铭章、无伴星、无符石、逆位等级 0；第 1 幕全部 ${encounters.length} 个遭遇（普通 ${encounters.filter((e) => e.tier === 'normal').length} / 精英 ${encounters.filter((e) => e.tier === 'elite').length} / Boss 1）每个各打 ${RUNS} 次，每场独立满血开打；${MAX_TURNS} 回合未分胜负记为失败。`);
lines.push('> 机器人：贪心策略，每一步克隆战斗状态把每张可打的牌（含每个目标、ChatGPT 首牌的 4 种花色）都试打一遍，按局面评估分（敌方生命、预计承伤、净化进度与净化奖励、状态层数、能量与手牌）选收益最高的一张，直到没有正收益再结束回合。');
lines.push('> 平均掉血：胜利场 = 开局生命 - 剩余生命；失败场按全部生命计。');
lines.push('');
lines.push('## 1. 每位主命总览');
lines.push('');
lines.push('| 主命 | 总胜率 | 普通战胜率 | 精英胜率 | Boss 胜率 | 平均回合数 | 平均掉血 | 场均净化数 |');
lines.push('| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |');
for (const ch of db.characters) {
  const a = perMain.get(ch.id)!;
  lines.push(`| ${ch.name}（${ch.arcana}） | ${pct(a)} | ${pct(perMainTier.get(`${ch.id}|normal`))} | ${pct(perMainTier.get(`${ch.id}|elite`))} | ${pct(perMainTier.get(`${ch.id}|boss`))} | ${(a.turns / a.fights).toFixed(2)} | ${(a.hpLost / a.fights).toFixed(1)} | ${(a.purifies / a.fights).toFixed(2)} |`);
}
lines.push('');
lines.push('## 2. 各敌人平均击杀回合');
lines.push('');
lines.push('| 敌人 | 级别 | 出场次数 | 击杀率 | 平均击杀回合 | 被净化率 |');
lines.push('| :--- | :--- | ---: | ---: | ---: | ---: |');
const tierName: Record<string, string> = { normal: '普通', elite: '精英', boss: 'Boss' };
for (const [id, p] of perEnemy) {
  const def = db.enemies.get(id)!;
  lines.push(`| ${def.name} | ${tierName[def.tier]} | ${p.seen} | ${((p.kills / p.seen) * 100).toFixed(1)}% | ${p.kills ? (p.killTurnSum / p.kills).toFixed(2) : '—'} | ${((p.purified / p.seen) * 100).toFixed(1)}% |`);
}
lines.push('');
lines.push('## 3. 主命 × 遭遇 胜率矩阵');
lines.push('');
lines.push(`| 遭遇 | ${db.characters.map((c) => c.name).join(' | ')} |`);
lines.push(`| :--- | ${db.characters.map(() => '---:').join(' | ')} |`);
for (const enc of encounters) {
  lines.push(`| ${enc.name}（${tierName[enc.tier]}） | ${db.characters.map((c) => pct(perMainEnc.get(`${c.id}|${enc.id}`))).join(' | ')} |`);
}
lines.push('');
lines.push('## 4. 读数提示');
lines.push('');
lines.push('- 这是**起始牌组裸打**的数据：真实一局里打精英 / Boss 前已有 5～8 场战斗的奖励牌、铭章、符石和篝火升级，所以精英与 Boss 胜率偏低属于预期，主要用来横向比较 8 位主命的起手强度和各敌人的威胁程度。');
lines.push('- 机器人是一步贪心，不会为下回合保留蓄势牌或规划多回合净化，蓄势 / 潮汐类主命的数据会略被低估。');
lines.push('');
const out = join(dirname(fileURLToPath(import.meta.url)), '..', 'sim_report.md');
writeFileSync(out, lines.join('\n'), 'utf8');
console.log(`\n报告已写入 ${out}`);
