// 幕间天象法则与节点天象词缀
import type { Rng } from './rng';
import type { RealSuit } from './types';

export interface ActLawDef {
  id: string;
  act: number;
  name: string;
  summary: string;
  detail: string;
}

export const ACT_LAWS: Record<number, ActLawDef> = {
  1: {
    id: 'act1_first_gleam',
    act: 1,
    name: '初启星辉',
    summary: '首牌同敌元素 +2 格挡',
    detail: '每回合你打出的第 1 张牌若与任一存活敌人的元素花色一致，立即获得 2 点格挡。',
  },
  2: {
    id: 'act2_tide_cycle',
    act: 2,
    name: '逆潮轮转',
    summary: '每回合轮转星潮花色（增幅+2 / 末未打敌+3盾）',
    detail: '每回合按「宝剑→圣杯→权杖→星币」轮转星潮花色；打出星潮花色牌伤害与格挡 +2；回合末若未打出过该花色，所有存活敌人获得 3 点格挡。',
  },
  3: {
    id: 'act3_tower_cycle',
    act: 3,
    name: '高塔回环',
    summary: '每3回合敌锋锐+1并塞迷雾 / 净化抽1回1能',
    detail: '每逢第 3、6、9… 回合开始，所有未净化敌人获得 1 层锋锐，并向弃牌堆洗入 1 张「迷雾」；该回合内若完成任意敌人净化，立即抽 1 张牌并回复 1 点能量。',
  },
};

export interface NodeAffixDef {
  id: string;
  name: string;
  shortTag: string;
  suitBias: RealSuit | 'none';
  acts: number[];
  benefit: string;
  hazard: string;
  rewardNote: string;
  summary: string;
}

export const NODE_AFFIXES: Record<string, NodeAffixDef> = {
  wind_gale: {
    id: 'wind_gale',
    name: '疾风蚀甲',
    shortTag: '疾风',
    suitBias: 'sword',
    acts: [1, 2, 3],
    benefit: '宝剑牌伤害 +2',
    hazard: '敌方开局 +8 格挡',
    rewardNote: '胜利额外 +15 星尘',
    summary: '宝剑牌伤害 +2；敌方开局 +8 格挡；胜利额外 +15 星尘',
  },
  tide_surge: {
    id: 'tide_surge',
    name: '满潮溢流',
    shortTag: '满潮',
    suitBias: 'cup',
    acts: [1, 2, 3],
    benefit: '连打达到第 3 张时额外抽 1 牌（每回合限 1 次）',
    hazard: '首回合敌方攻击伤害 +2',
    rewardNote: '胜利额外 +15 星尘',
    summary: '连打第 3 张抽 1 牌（每回合 1 次）；首回合敌伤 +2；胜利 +15 星尘',
  },
  ember_forge: {
    id: 'ember_forge',
    name: '余烬淬火',
    shortTag: '余烬',
    suitBias: 'wand',
    acts: [1, 2, 3],
    benefit: '能力牌与蓄势牌费用 -1（最低 0）',
    hazard: '每回合末你受 2 点伤害（格挡可挡）',
    rewardNote: '胜利卡牌奖励第 1 张自带升级（+）',
    summary: '能力/蓄势牌 -1 费；回合末受 2 伤；首张奖励牌自带升级',
  },
  gilded_pact: {
    id: 'gilded_pact',
    name: '星币密约',
    shortTag: '密约',
    suitBias: 'coin',
    acts: [1, 2, 3],
    benefit: '开局将 1 张 0 费「星币」加入手牌',
    hazard: '敌方初始生命 +20%',
    rewardNote: '本战星尘 +60%',
    summary: '开局手牌 +1「星币」；敌方生命 +20%；本战星尘 +60%',
  },
  twin_eclipse: {
    id: 'twin_eclipse',
    name: '双星蚀刻',
    shortTag: '双蚀',
    suitBias: 'none',
    acts: [1, 2, 3],
    benefit: '每成功净化 1 名敌人立即回复 5 点生命',
    hazard: '敌方净化需求 +1',
    rewardNote: '每净化 1 敌额外 +20 星尘',
    summary: '每净化 1 敌回 5 血并 +20 星尘；敌方净化需求 +1',
  },
  arcane_haste: {
    id: 'arcane_haste',
    name: '星轨加速',
    shortTag: '星轨',
    suitBias: 'none',
    acts: [1, 2, 3],
    benefit: '第 1 回合额外 +1 能量并多抽 1 牌',
    hazard: '第 4 回合起未净化敌人每回合开始获得 1 层锋锐',
    rewardNote: '抢速对局无额外战利品',
    summary: '首回合 +1 能量并多抽 1 牌；第 4 回合起未净化敌每回合 +1 锋锐',
  },
  iron_bastion: {
    id: 'iron_bastion',
    name: '铁壁对垒',
    shortTag: '铁壁',
    suitBias: 'none',
    acts: [1, 2, 3],
    benefit: '回合开始保留最多 6 点格挡（Claude 主命取较大值）',
    hazard: '敌方回合开始也保留最多 6 点格挡',
    rewardNote: '胜利额外回复 6 点生命',
    summary: '双方每回合最多保留 6 点格挡；胜利回复 6 点生命',
  },
  prism_echo: {
    id: 'prism_echo',
    name: '棱镜回声',
    shortTag: '棱镜',
    suitBias: 'none',
    acts: [2, 3],
    benefit: '每回合你打出的第 1 张费用 ≥ 2 的牌触发 2 次',
    hazard: '敌方开局 +1 锋锐',
    rewardNote: '胜利额外掉 1 枚随机符石（托盘满则改 +25 星尘）',
    summary: '每回合首张 ≥2 费牌触发 2 次；敌开局 +1 锋锐；胜利额外掉符石',
  },
};

export function getActLaw(act: number): ActLawDef {
  return ACT_LAWS[act] ?? ACT_LAWS[1];
}

export function getNodeAffix(id?: string | null): NodeAffixDef | null {
  if (!id) return null;
  return NODE_AFFIXES[id] ?? null;
}

export function rollNodeAffix(
  act: number,
  tier: 'normal' | 'elite',
  rng: Rng,
  excludeIds: string[] = [],
): NodeAffixDef {
  const all = Object.values(NODE_AFFIXES);
  const eligible = all.filter((a) => a.acts.includes(act) || (tier === 'elite' && a.id === 'prism_echo'));
  const pool = eligible.filter((a) => !excludeIds.includes(a.id));
  return rng.pick(pool.length ? pool : eligible);
}
