import { getDB } from '../src/engine/content';
import { Combat, drive } from '../src/engine/combat';
import { RunManager } from '../src/engine/run';
import { botChooser, botTurn } from '../src/engine/bot';
const db = getDB();
const main = process.argv[2] ?? 'kimi';
const enc = process.argv[3] ?? 'enc_act1_boss_death';
const deck = RunManager.starterDeckIds(db, main, 0).map((id) => ({ id, up: false }));
const c = Combat.create(db, { mainId: main, companions: [], relics: [], ascension: 0 }, { deck, hp: 75, maxHp: 75, enemyIds: db.encounterById.get(enc)!.enemies, seed: Number(process.argv[4] ?? 5) });
drive(c.start(), botChooser(c));
let printed = 0;
while (!c.s.over && c.s.turn < 30) {
  const en = c.s.enemies.map((e) => `${e.name} hp${e.hp}/${e.maxHp} blk${e.block} ph${e.phase} st${JSON.stringify(Object.fromEntries(Object.entries(e.st).filter(([, v]) => v)))} 意图:${JSON.stringify(c.intentInfo(e))}`).join(' ; ');
  console.log(`\n== 回合 ${c.s.turn} hp${c.s.player.hp} blk${c.s.player.block} E${c.s.player.energy} 手牌:${c.s.hand.map((h) => c.rc(h).name + (h.charge ? `(蓄${h.charge})` : '')).join(',')} 禁:${c.s.forbid}`);
  console.log('   ' + en);
  botTurn(c);
  for (const l of c.s.log.slice(printed)) console.log('   - ' + l);
  printed = c.s.log.length;
  if (printed >= 80) { c.s.log = []; printed = 0; }
}
console.log('结果', c.s.over, c.s.player.hp);
