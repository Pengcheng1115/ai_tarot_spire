import type { ResolvedCard } from './content';
import type { Effect, Suit } from './types';

export interface KeywordDef {
  id: string;
  label: string;
  desc: string;
  related?: string[];
}

export const KEYWORD_DEFS: Record<string, KeywordDef> = {
  block: {
    id: 'block',
    label: '格挡',
    desc: '抵挡伤害，回合开始时清零（除非有「保留格挡」效果）。',
  },
  sharpness: {
    id: 'sharpness',
    label: '锋锐',
    desc: '你的攻击每次伤害 +N。',
  },
  resolve: {
    id: 'resolve',
    label: '坚毅',
    desc: '你获得的格挡每次 +N。',
  },
  vulnerable: {
    id: 'vulnerable',
    label: '易伤',
    desc: '受到的伤害 ×1.5（向下取整），持续 N 回合。',
  },
  weak: {
    id: 'weak',
    label: '虚弱',
    desc: '造成的伤害 ×0.75（向下取整），持续 N 回合。',
  },
  frail: {
    id: 'frail',
    label: '脆弱',
    desc: '获得的格挡 ×0.75（向下取整），持续 N 回合。',
  },
  exhaust: {
    id: 'exhaust',
    label: '消耗',
    desc: '打出后移出本场战斗，不进入弃牌堆。',
  },
  retain: {
    id: 'retain',
    label: '保留',
    desc: '回合结束时不弃置，留在手牌中。',
  },
  innate: {
    id: 'innate',
    label: '固有',
    desc: '每场战斗开始时必定出现在起手牌中。',
  },
  ethereal: {
    id: 'ethereal',
    label: '虚无',
    desc: '回合结束时若仍在手中，自动消耗。',
  },
  unplayable: {
    id: 'unplayable',
    label: '不可打出',
    desc: '无法主动打出，留在手中占位或触发被动效果。',
  },
  chain: {
    id: 'chain',
    label: '连打',
    desc: '本回合连续打出同花色牌，第 2 张 +2、第 3 张 +4、第 4 张起每张 +6（伤害或格挡）；换花色归零。',
  },
  multihit: {
    id: 'multihit',
    label: '连击',
    desc: '本次攻击连续结算多次；连打加成默认只加在第 1 段（Gemini 主命作用于每段）。',
  },
  purify: {
    id: 'purify',
    label: '净化',
    desc: '同一回合打出指定张数的对应花色牌，使逆位敌人翻为正位：本回合意图减半，并改变击杀奖励。',
  },
  mark: {
    id: 'mark',
    label: '印记',
    desc: '叠加在敌人身上的宝剑状态，可被「裁决」一次性引爆造成高额伤害。',
  },
  verdict: {
    id: 'verdict',
    label: '裁决',
    desc: '引爆目标身上全部「印记」，默认每层造成 3 点伤害并清空。',
    related: ['mark'],
  },
  tide: {
    id: 'tide',
    label: '潮汐',
    desc: '叠加在敌人身上的水元素状态；敌人回合开始时 +1 层；满 7 层（满月）自动引爆并清空。',
  },
  reflux: {
    id: 'reflux',
    label: '回流',
    desc: '打出这张牌时，若手牌少于 4 张，额外抽 1 张牌。',
  },
  chant: {
    id: 'chant',
    label: '咏唱',
    desc: '本场战斗中每打出过 1 张能力牌，这张牌的基础数值 +2。',
  },
  charge: {
    id: 'charge',
    label: '蓄势',
    desc: '回合结束仍在手中时保留，且本场战斗数值永久 +2（Claude 主命额外 +1）。',
  },
  contract: {
    id: 'contract',
    label: '契约',
    desc: '打出时先失去 N 点生命（不受格挡抵挡）。',
  },
  scry: {
    id: 'scry',
    label: '占卜',
    desc: '查看抽牌堆顶 N 张牌，可任意选择弃置或按原序放回牌顶。',
  },
  coin_token: {
    id: 'coin_token',
    label: '星币',
    desc: '0 费星币衍生攻击牌，造成 3 点伤害，消耗。可用于接续连打或推进土元素净化。',
  },
};

export const SUIT_TOOLTIP: Record<Exclude<Suit, 'none'>, { label: string; desc: string }> = {
  sword: {
    label: '宝剑 · 风元素',
    desc: '连续打出宝剑牌触发连打加成；对风元素敌人打出以推进净化。',
  },
  cup: {
    label: '圣杯 · 水元素',
    desc: '连续打出圣杯牌触发连打加成；对水元素敌人打出以推进净化。',
  },
  wand: {
    label: '权杖 · 火元素',
    desc: '连续打出权杖牌触发连打加成；对火元素敌人打出以推进净化。',
  },
  coin: {
    label: '星币 · 土元素',
    desc: '连续打出星币牌触发连打加成；对土元素敌人打出以推进净化。',
  },
};

const TEXT_PATTERNS: Array<{ re: RegExp; id: string }> = [
  { re: /不可打出/, id: 'unplayable' },
  { re: /格挡/, id: 'block' },
  { re: /锋锐/, id: 'sharpness' },
  { re: /坚毅/, id: 'resolve' },
  { re: /易伤/, id: 'vulnerable' },
  { re: /虚弱/, id: 'weak' },
  { re: /脆弱/, id: 'frail' },
  { re: /消耗/, id: 'exhaust' },
  { re: /保留/, id: 'retain' },
  { re: /固有/, id: 'innate' },
  { re: /虚无/, id: 'ethereal' },
  { re: /连打/, id: 'chain' },
  { re: /连击/, id: 'multihit' },
  { re: /净化/, id: 'purify' },
  { re: /印记/, id: 'mark' },
  { re: /裁决/, id: 'verdict' },
  { re: /潮汐/, id: 'tide' },
  { re: /回流/, id: 'reflux' },
  { re: /咏唱/, id: 'chant' },
  { re: /蓄势/, id: 'charge' },
  { re: /契约/, id: 'contract' },
  { re: /占卜/, id: 'scry' },
  { re: /「星币」|\d+\s*张星币(?!牌)/, id: 'coin_token' },
];

function collectEffectsKeywords(effects: Effect[], add: (id: string) => void) {
  for (const e of effects) {
    if (!e) continue;
    if (e.op === 'block') add('block');
    if (e.op === 'damage' && (e.hits ?? 1) > 1) add('multihit');
    if (e.op === 'verdict') add('verdict');
    if (e.op === 'scry') add('scry');
    if (e.op === 'purify_progress') add('purify');
    if (e.op === 'chain_set') add('chain');
    if (e.op === 'create' && e.card_id === 'coin_token') add('coin_token');
    if (e.op === 'apply' && typeof e.status === 'string' && KEYWORD_DEFS[e.status]) {
      add(e.status);
    }
    if (e.op === 'if') {
      if (e.cond && typeof e.cond === 'object') {
        if ('purified_this_turn' in e.cond) add('purify');
        if ('chain_gte' in e.cond) add('chain');
        if ('target_has' in e.cond && e.cond.target_has?.status && KEYWORD_DEFS[e.cond.target_has.status]) {
          add(e.cond.target_has.status);
        }
      }
      if (Array.isArray(e.then)) collectEffectsKeywords(e.then, add);
      if (Array.isArray(e.else)) collectEffectsKeywords(e.else, add);
    }
    if (e.op === 'hook' && Array.isArray(e.effects)) {
      if (typeof e.trigger === 'string') {
        if (e.trigger.startsWith('chain_reached')) add('chain');
        if (e.trigger === 'purify') add('purify');
        if (e.trigger === 'card_exhausted') add('exhaust');
      }
      collectEffectsKeywords(e.effects, add);
    }
  }
}

export function extractCardKeywords(rc: ResolvedCard): KeywordDef[] {
  const seen = new Set<string>();
  const ordered: KeywordDef[] = [];
  const add = (rawId: string) => {
    const id = rawId.startsWith('contract:') ? 'contract' : rawId;
    const def = KEYWORD_DEFS[id];
    if (!def || seen.has(id)) return;
    seen.add(id);
    ordered.push(def);
    if (def.related) {
      for (const rel of def.related) add(rel);
    }
  };

  for (const kw of rc.keywords) {
    add(kw);
  }
  for (const { re, id } of TEXT_PATTERNS) {
    if (re.test(rc.text)) add(id);
  }
  collectEffectsKeywords(rc.effects, add);

  return ordered;
}

const HIGHLIGHT_RE = /(不可打出|「星币」|格挡|锋锐|坚毅|易伤|虚弱|脆弱|消耗|保留|固有|虚无|连打|连击|净化|印记|裁决|潮汐|回流|咏唱|蓄势|契约|占卜|(?<=\d\s*张)星币(?!牌))/g;

export function renderHighlightedText(text: string): DocumentFragment {
  const frag = document.createDocumentFragment();
  let lastIndex = 0;
  HIGHLIGHT_RE.lastIndex = 0;
  let match: RegExpExecArray | null;
  while ((match = HIGHLIGHT_RE.exec(text)) !== null) {
    if (match.index > lastIndex) {
      frag.appendChild(document.createTextNode(text.slice(lastIndex, match.index)));
    }
    const span = document.createElement('span');
    span.className = 'kw-gold';
    span.textContent = match[0];
    frag.appendChild(span);
    lastIndex = match.index + match[0].length;
  }
  if (lastIndex < text.length) {
    frag.appendChild(document.createTextNode(text.slice(lastIndex)));
  }
  return frag;
}
