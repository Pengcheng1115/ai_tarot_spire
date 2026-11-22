// 卡面美术注册表：列出所有已定稿并落盘到 public/assets/cards/<id>.webp 的正式卡面 ID（全量 193 张原生 4:3）
// 另导出 MAJOR_ARCANA_ART_PATHS 供星环图鉴 0~XXI 展示 10 张非牌桌大阿卡纳原画（public/assets/arcana/*.webp）
// 全量 193 张卡面均已定稿落盘，无测试目录或孤儿底板回退
import type { RealSuit } from './types';

export const COMPLETED_CARD_ART_IDS: ReadonlySet<string> = new Set([
  'basic_coin_guard', 'basic_cup_guard', 'basic_sword_strike', 'basic_wand_strike', 'blank_token', 'chatgpt_c01',
  'chatgpt_c02', 'chatgpt_c03', 'chatgpt_c04', 'chatgpt_c05', 'chatgpt_c06', 'chatgpt_c07',
  'chatgpt_c08', 'chatgpt_c09', 'chatgpt_c10', 'chatgpt_c11', 'chatgpt_c12', 'chatgpt_c13',
  'chatgpt_c14', 'claude_c01', 'claude_c02', 'claude_c03', 'claude_c04', 'claude_c05',
  'claude_c06', 'claude_c07', 'claude_c08', 'claude_c09', 'claude_c10', 'claude_c11',
  'claude_c12', 'claude_c13', 'claude_c14', 'coin_01', 'coin_02', 'coin_03',
  'coin_04', 'coin_05', 'coin_06', 'coin_07', 'coin_08', 'coin_09',
  'coin_10', 'coin_king', 'coin_knight', 'coin_page', 'coin_queen', 'coin_token',
  'cup_01', 'cup_02', 'cup_03', 'cup_04', 'cup_05', 'cup_06',
  'cup_07', 'cup_08', 'cup_09', 'cup_10', 'cup_king', 'cup_knight',
  'cup_page', 'cup_queen', 'cup_token', 'curse_confusion', 'curse_decay', 'curse_fetter',
  'curse_oblivion', 'curse_obsession', 'curse_omen', 'deepseek_c01', 'deepseek_c02', 'deepseek_c03',
  'deepseek_c04', 'deepseek_c05', 'deepseek_c06', 'deepseek_c07', 'deepseek_c08', 'deepseek_c09',
  'deepseek_c10', 'deepseek_c11', 'deepseek_c12', 'deepseek_c13', 'deepseek_c14', 'gemini_c01',
  'gemini_c02', 'gemini_c03', 'gemini_c04', 'gemini_c05', 'gemini_c06', 'gemini_c07',
  'gemini_c08', 'gemini_c09', 'gemini_c10', 'gemini_c11', 'gemini_c12', 'gemini_c13',
  'gemini_c14', 'glm_c01', 'glm_c02', 'glm_c03', 'glm_c04', 'glm_c05',
  'glm_c06', 'glm_c07', 'glm_c08', 'glm_c09', 'glm_c10', 'glm_c11',
  'glm_c12', 'glm_c13', 'glm_c14', 'grok_c01', 'grok_c02', 'grok_c03',
  'grok_c04', 'grok_c05', 'grok_c06', 'grok_c07', 'grok_c08', 'grok_c09',
  'grok_c10', 'grok_c11', 'grok_c12', 'grok_c13', 'grok_c14', 'kimi_c01',
  'kimi_c02', 'kimi_c03', 'kimi_c04', 'kimi_c05', 'kimi_c06', 'kimi_c07',
  'kimi_c08', 'kimi_c09', 'kimi_c10', 'kimi_c11', 'kimi_c12', 'kimi_c13',
  'kimi_c14', 'legend_chariot', 'legend_death', 'legend_emperor', 'legend_tower', 'qwen_c01',
  'qwen_c02', 'qwen_c03', 'qwen_c04', 'qwen_c05', 'qwen_c06', 'qwen_c07',
  'qwen_c08', 'qwen_c09', 'qwen_c10', 'qwen_c11', 'qwen_c12', 'qwen_c13',
  'qwen_c14', 'status_chills', 'status_crack', 'status_mist', 'status_rust', 'status_scorch',
  'status_splinter', 'sword_01', 'sword_02', 'sword_03', 'sword_04', 'sword_05',
  'sword_06', 'sword_07', 'sword_08', 'sword_09', 'sword_10', 'sword_king',
  'sword_knight', 'sword_page', 'sword_queen', 'sword_token', 'wand_01', 'wand_02',
  'wand_03', 'wand_04', 'wand_05', 'wand_06', 'wand_07', 'wand_08',
  'wand_09', 'wand_10', 'wand_king', 'wand_knight', 'wand_page', 'wand_queen',
  'wand_token',
]);

export const MAJOR_ARCANA_ART_PATHS: Readonly<Record<string, string>> = {
  major_00_fool: './assets/arcana/major_00_fool.webp',
  major_02_priestess: './assets/arcana/major_02_priestess.webp',
  major_03_empress: './assets/arcana/major_03_empress.webp',
  major_05_hierophant: './assets/arcana/major_05_hierophant.webp',
  major_09_hermit: './assets/arcana/major_09_hermit.webp',
  major_12_hanged: './assets/arcana/major_12_hanged.webp',
  major_14_temperance: './assets/arcana/major_14_temperance.webp',
  major_19_sun: './assets/arcana/major_19_sun.webp',
  major_20_judgment: './assets/arcana/major_20_judgment.webp',
  major_21_world: './assets/arcana/major_21_world.webp',
};

export interface CardArtInfo {
  src: string;
  isArcanaPending: boolean;
  objectPosition: string;
}

export function resolveCardArt(id: string, _owner: string | null = null): CardArtInfo {
  if (COMPLETED_CARD_ART_IDS.has(id)) {
    return {
      src: `./assets/cards/${id}.webp`,
      isArcanaPending: false,
      objectPosition: 'center center',
    };
  }
  return {
    src: '',
    isArcanaPending: true,
    objectPosition: 'center center',
  };
}

export const ENEMY_MONSTER_ART: Readonly<Record<string, string>> = {
  // Act 1 Normal (8 distinct sprites)
  act1_sword_ace: './assets/enemies/act1_sword_ace.webp',
  act1_sword_three: './assets/enemies/act1_norm_sword.webp',
  act1_cup_two: './assets/enemies/act1_cup_two.webp',
  act1_cup_three: './assets/enemies/act1_norm_cup.webp',
  act1_wand_ace: './assets/enemies/act1_norm_wand.webp',
  act1_wand_two: './assets/enemies/act1_wand_two.webp',
  act1_coin_two: './assets/enemies/act1_norm_coin.webp',
  act1_coin_three: './assets/enemies/act1_coin_three.webp',
  // Act 1 Elites & Boss
  act1_elite_chariot: './assets/enemies/act1_elite_chariot.webp',
  act1_elite_emperor: './assets/enemies/act1_elite_emperor.webp',
  act1_elite_knight: './assets/enemies/act1_elite_knight.webp',
  act1_boss_death: './assets/enemies/act1_boss_death.webp',

  // Act 2 Normal (8 distinct sprites)
  act2_sword_four: './assets/enemies/act2_sword_four.webp',
  act2_sword_seven: './assets/enemies/act2_norm_sword.webp',
  act2_cup_five: './assets/enemies/act2_norm_cup.webp',
  act2_cup_six: './assets/enemies/act2_cup_six.webp',
  act2_wand_five: './assets/enemies/act2_norm_wand.webp',
  act2_wand_six: './assets/enemies/act2_wand_six.webp',
  act2_coin_four: './assets/enemies/act2_norm_coin.webp',
  act2_coin_seven: './assets/enemies/act2_coin_seven.webp',
  // Act 2 Elites & Boss
  act2_elite_chariot: './assets/enemies/act2_elite_chariot.webp',
  act2_elite_emperor: './assets/enemies/act2_elite_emperor.webp',
  act2_elite_queen: './assets/enemies/act2_elite_queen.webp',
  act2_boss_tower: './assets/enemies/act2_boss_tower.webp',

  // Act 3 Normal (8 distinct sprites)
  act3_sword_eight: './assets/enemies/act3_sword_eight.webp',
  act3_sword_ten: './assets/enemies/act3_norm_sword.webp',
  act3_cup_eight: './assets/enemies/act3_cup_eight.webp',
  act3_cup_nine: './assets/enemies/act3_norm_cup.webp',
  act3_wand_eight: './assets/enemies/act3_wand_eight.webp',
  act3_wand_ten: './assets/enemies/act3_norm_wand.webp',
  act3_coin_nine: './assets/enemies/act3_coin_nine.webp',
  act3_coin_ten: './assets/enemies/act3_norm_coin.webp',
  // Act 3 Elites & Boss
  act3_elite_chariot: './assets/enemies/act3_elite_chariot.webp',
  act3_elite_emperor: './assets/enemies/act3_elite_emperor.webp',
  act3_elite_king: './assets/enemies/act3_elite_king.webp',
  act3_boss_world: './assets/enemies/act3_boss_world.webp',
};

export function resolveEnemyArt(
  defId: string,
  _purifyReward?: string | null,
  enemySuit?: RealSuit | string | null,
): string {
  const direct = ENEMY_MONSTER_ART[defId];
  if (direct) {
    return direct;
  }
  const actMatch = /^act([123])_/.exec(defId);
  const actNum = actMatch ? actMatch[1] : '1';
  const validSuit =
    enemySuit === 'sword' || enemySuit === 'cup' || enemySuit === 'wand' || enemySuit === 'coin'
      ? enemySuit
      : null;
  if (validSuit) {
    return `./assets/enemies/act${actNum}_norm_${validSuit}.webp`;
  }
  return './assets/enemies/act1_norm_sword.webp';
}
