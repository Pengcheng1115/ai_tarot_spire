(function () {
  "use strict";

  const SUIT_LABEL = {
    sword: "宝剑",
    cup: "圣杯",
    wand: "权杖",
    coin: "星币",
    none: "大阿卡纳",
  };

  const TYPE_LABEL = {
    attack: "攻击",
    skill: "技能",
    power: "能力",
  };

  const BASE_DECK = [
    {
      id: "sword_10",
      shortName: "宝剑十·终裁",
      fullName: "宝剑十·终裁（Vertex 实产）",
      owner: "公共池 · Vertex",
      cost: 2,
      type: "attack",
      suit: "sword",
      rarity: "common",
      roman: "X",
      floatTag: "单剑劈碑",
      text1a: "10 点伤害，裁决目标。",
      fullText: "造成 10 点伤害。裁决目标。",
      imgAlpha: "./assets/v4_sword_10.png",
      imgBeta: "./assets/v4_sword_10.png",
    },
    {
      id: "chatgpt_c01",
      shortName: "燃星法印",
      fullName: "燃星法印（Vertex 实产）",
      owner: "ChatGPT · Vertex",
      cost: 1,
      type: "power",
      suit: "wand",
      rarity: "basic",
      roman: "I",
      floatTag: "六瓣结+蓝云",
      text1a: "获得 1 层锋锐。",
      fullText: "获得 1 层锋锐。",
      imgAlpha: "./assets/v4_chatgpt_c01.png",
      imgBeta: "./assets/v4_chatgpt_c01.png",
    },
    {
      id: "kimi_c01",
      shortName: "月影涟漪",
      fullName: "月影涟漪（Vertex 实产）",
      owner: "Kimi · Vertex",
      cost: 1,
      type: "attack",
      suit: "cup",
      rarity: "basic",
      roman: "XVIII",
      floatTag: "棱镜+琴键笛",
      text1a: "6 点伤害，施加 1 潮汐。",
      fullText: "造成 6 点伤害。施加 1 层潮汐。",
      imgAlpha: "./assets/v4_kimi_c01.png",
      imgBeta: "./assets/v4_kimi_c01.png",
    },
    {
      id: "chatgpt_c08",
      shortName: "万象真言",
      fullName: "万象真言（Vertex 双垫图实产）",
      owner: "ChatGPT · 稀有",
      cost: 2,
      type: "power",
      suit: "wand",
      rarity: "rare",
      roman: "I",
      floatTag: "双垫图还原",
      text1a: "2锋锐2坚毅；回合初2盾(每能力+2)",
      fullText: "获得 2 层锋锐和 2 层坚毅。每回合开始时，获得 2 点格挡，本场每打出过 1 张能力牌再 +2。",
      imgAlpha: "./assets/v4_chatgpt_c08.png",
      imgBeta: "./assets/v4_chatgpt_c08.png",
    },
    {
      id: "grok_c08",
      shortName: "魔鬼终约",
      fullName: "魔鬼终约（Flow 基准）",
      owner: "Grok · 稀有",
      cost: 2,
      type: "power",
      suit: "coin",
      rarity: "rare",
      roman: "XV",
      floatTag: "限 2 次",
      text1a: "失血：4盾+抽1（限2次）",
      fullText: "每当你失去生命，获得 4 点格挡并抽 1 张牌（每回合最多 2 次）。失去过生命的回合结束时，回复 2 点生命。",
      imgAlpha: "./assets/v4_grok_c08.png",
      imgBeta: "./assets/v4_grok_c08.png",
    },
    {
      id: "deepseek_c08",
      shortName: "希望满溢",
      fullName: "希望满溢（Flow 基准）",
      owner: "DeepSeek · 稀有",
      cost: 2,
      type: "power",
      suit: "cup",
      rarity: "rare",
      roman: "XVII",
      floatTag: "限 4 次",
      text1a: "打牌后手牌 ≤3 张：随机 3 伤 + 3 盾（限 4 次）",
      fullText: "每当你打出牌后手牌不超过 3 张，对随机敌人造成 3 点伤害并获得 3 点格挡（每回合限 4 次）。",
      imgAlpha: "./assets/v3a_ds_hope.png",
      imgBeta: "./assets/v3b_ds_hope.png",
    },
  ];

  const COMPARE_DECK = [
    {
      id: "sword_10_old",
      shortName: "宝剑十·终裁",
      fullName: "宝剑十·终裁（旧·数数痛点）",
      owner: "1909 韦特数数型",
      cost: 2,
      type: "attack",
      suit: "sword",
      rarity: "common",
      roman: "X",
      floatTag: "旧·10把竖剑",
      isOld: true,
      text1a: "10 点伤害，裁决目标。",
      fullText: "造成 10 点伤害。裁决目标。（旧痛点：按数字画了 10 把竖剑，且与粗墨木刻笔触不统一）",
      img: "./assets/sword_10.webp",
    },
    Object.assign({}, BASE_DECK[0], {
      floatTag: "新·单剑劈碑",
      img: "./assets/v4_sword_10.png",
    }),
    {
      id: "chatgpt_c01_old",
      shortName: "燃星法印",
      fullName: "燃星法印（旧·缺 AI 元素）",
      owner: "无 AI 底板",
      cost: 1,
      type: "power",
      suit: "wand",
      rarity: "basic",
      roman: "I",
      floatTag: "旧·缺AI元素",
      isOld: true,
      text1a: "获得 1 层锋锐。",
      fullText: "获得 1 层锋锐。（旧痛点：仅古典魔术师底纹，看不出 ChatGPT / OpenAI 标识）",
      img: "./assets/_arcana_chatgpt.webp",
    },
    Object.assign({}, BASE_DECK[1], {
      floatTag: "新·六瓣结+小蓝云",
      img: "./assets/v4_chatgpt_c01.png",
    }),
    Object.assign({}, BASE_DECK[3], {
      floatTag: "新·龙角翼+星盘",
      img: "./assets/v4_chatgpt_c08.png",
    }),
    Object.assign({}, BASE_DECK[2], {
      floatTag: "新·暗月棱镜+琴键笛",
      img: "./assets/v4_kimi_c01.png",
    }),
  ];

  function buildDeck(variant) {
    return BASE_DECK.map(function (c) {
      return Object.assign({}, c, {
        img: variant === "beta" ? c.imgBeta : c.imgAlpha,
      });
    });
  }

  const ZOOM_ROWS = [
    {
      key: "alpha",
      title: "Vertex × Flow 同源木刻混排 · 推荐版 α（6 卡全统一）",
      badge: "4 张 Vertex + 2 张 Flow",
      warn: false,
      desc: "左 4 张为 Vertex API (gemini-nano-banana-2.1) 全自动实产（去数数《宝剑十》、GPT《燃星法印》、Kimi《月影涟漪》、双垫图大招《万象真言》），与右 2 张 Flow 基准《魔鬼终约》《希望满溢》处于同一粗墨木刻与 #08090e 深空暗底体系。",
      metrics: "896×1200 原生转 600×856 · 同排 0px 齐平",
      isTabletop: false,
      cards: buildDeck("alpha"),
    },
    {
      key: "beta",
      title: "Vertex × Flow 混排 · 含《希望满溢》金辉对照（版 β）",
      badge: "金辉背光对照",
      warn: false,
      desc: "将第 6 张《希望满溢》切换为暖金光幕版本，对照全黑底统合（版 α）与大招金辉背光（版 β）的视觉区分。",
      metrics: "黑底统合 vs 大招暖金光幕对照",
      isTabletop: false,
      cards: buildDeck("beta"),
    },
  ];

  const TABLETOP_ROWS = [
    {
      key: "alpha",
      title: "实机手牌比例：Vertex × Flow 混排（150×214 px）",
      badge: "同源一致通过",
      warn: false,
      desc: "牌桌 150×214 小图下扫描清晰：左 4 张 Vertex 新图与右 2 张 Flow 基准肉眼无法分辨来源差异；《宝剑十》只见一柄巨剑劈碑，GPT/Kimi 彩蛋清晰无塑料感。",
      metrics: "底栏锁高 58px (27.1%) · 悬停弹原文",
      isTabletop: true,
      cards: buildDeck("alpha"),
    },
    {
      key: "beta",
      title: "实机手牌比例：含金辉大招对照（150×214 px）",
      badge: "金辉对比",
      warn: false,
      desc: "对比小图手牌中黑底稀有三卡与暖金光幕在牌桌上的明度层级。",
      metrics: "底栏锁高 58px (27.1%) · 亮度参照",
      isTabletop: true,
      cards: buildDeck("beta"),
    },
    {
      key: "compare",
      title: "三大痛点前后直比（旧韦特/缺AI底板 → Vertex 木刻新产）",
      badge: "修复对比",
      warn: true,
      desc: "第 1→2 张修复「数数型 10 把竖剑」；第 3→4 张修复「大阿卡纳无 AI 识别元素」；第 5、6 张展示 @ZipZipPipe 双垫图大招与 Kimi 棱镜琴键银笛。",
      metrics: "根除数数型 / 缺 AI 图腾 / 笔触两张皮",
      isTabletop: true,
      cards: COMPARE_DECK,
    },
  ];

  function el(tag, className, text) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined) node.textContent = text;
    return node;
  }

  function svgIcon(symbolId, cls, width, height) {
    const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
    if (cls) svg.setAttribute("class", cls);
    svg.setAttribute("width", String(width));
    svg.setAttribute("height", String(height));
    svg.setAttribute("aria-hidden", "true");
    const use = document.createElementNS("http://www.w3.org/2000/svg", "use");
    use.setAttribute("href", "#" + symbolId);
    svg.appendChild(use);
    return svg;
  }

  function makeDivider() {
    const div = el("div", "tarot-divider");
    div.append(el("span", "td-line"), el("span", "td-diamond"), el("span", "td-line"));
    return div;
  }

  function makeTopBar(card, isTabletop) {
    const top = el("div", "s1-top");

    const oct = el("div", "cost-oct");
    oct.setAttribute("aria-label", "费用 " + card.cost);
    oct.append(
      svgIcon("icon-oct-frame", "oct-svg", isTabletop ? 22 : 26, isTabletop ? 22 : 26),
      el("span", "cost-num", String(card.cost))
    );

    const zenith = el("span", "s1-zenith", card.roman);

    const orb = el("span", "s1-suit-orb");
    orb.setAttribute("aria-label", SUIT_LABEL[card.suit]);
    orb.appendChild(
      svgIcon("icon-suit-" + card.suit, "icon-suit", isTabletop ? 11 : 13, isTabletop ? 11 : 13)
    );

    top.append(oct, zenith, orb);
    return top;
  }

  function makeHoverDetail(card) {
    const tip = el("div", "hover-detail");
    tip.setAttribute("role", "tooltip");

    const head = el("div", "hd-head");
    head.append(
      el("span", "hd-name", card.fullName),
      el("span", "hd-sub", card.roman + " · " + card.owner)
    );

    const meta = el("div", "hd-meta");
    meta.append(
      svgIcon("icon-type-" + card.type, "icon-type", 12, 12),
      el("span", "", card.cost + " 费 · " + TYPE_LABEL[card.type] + " · " + SUIT_LABEL[card.suit])
    );
    if (card.floatTag) {
      meta.appendChild(el("span", "hd-tag", card.floatTag));
    }

    tip.append(head, meta, el("p", "hd-text", card.fullText));
    return tip;
  }

  function makeCardSlot(card, isTabletop) {
    const wrap = el("div", "card-slot-wrap" + (isTabletop ? " is-tabletop" : ""));
    wrap.dataset.cardId = card.id;

    const cardNode = el(
      "article",
      [
        "tcard",
        "suit-" + card.suit,
        "rar-" + card.rarity,
        isTabletop ? "is-tabletop" : "",
        card.isOld ? "is-old" : "",
      ]
        .filter(Boolean)
        .join(" ")
    );
    cardNode.tabIndex = 0;
    cardNode.setAttribute(
      "aria-label",
      card.fullName + "，" + card.cost + "费，" + SUIT_LABEL[card.suit] + "，" + card.fullText
    );

    const img = document.createElement("img");
    img.className = "s1-art";
    img.src = card.img;
    img.alt = card.fullName + " 卡牌插画";

    cardNode.append(img, el("div", "s1-scrim"), makeTopBar(card, isTabletop));

    if (card.floatTag) {
      cardNode.appendChild(
        el("div", "s1-kw-float" + (card.isOld ? " tag-old" : ""), card.floatTag)
      );
    }

    const ch = el("div", "s1-chamber");
    ch.append(
      makeDivider(),
      el("div", "s1-name", card.shortName),
      el("div", "s1-desc-1a", card.text1a)
    );
    cardNode.appendChild(ch);

    wrap.append(cardNode, makeHoverDetail(card));
    return wrap;
  }

  function renderBoard(containerId, rowSpecs) {
    const board = document.getElementById(containerId);
    board.textContent = "";
    rowSpecs.forEach(function (spec) {
      const row = el("div", "scheme-row");
      row.dataset.modeKey = spec.key;

      const labelCol = el("div", "row-label");
      const badge = el("span", "row-badge" + (spec.warn ? " badge-warn" : ""), spec.badge);
      labelCol.append(
        el("div", "row-title", spec.title),
        badge,
        el("p", "row-desc", spec.desc),
        el("div", "row-metrics", spec.metrics)
      );
      row.appendChild(labelCol);

      spec.cards.forEach(function (card) {
        row.appendChild(makeCardSlot(card, spec.isTabletop));
      });
      board.appendChild(row);
    });
  }

  function applyFocus(focus) {
    const zoomSection = document.getElementById("zoomSection");
    const tabletopSection = document.getElementById("tabletopSection");
    const rows = document.querySelectorAll(".scheme-row");

    if (focus === "tabletop") {
      zoomSection.classList.add("is-hidden");
      tabletopSection.classList.remove("is-hidden");
      rows.forEach(function (r) {
        r.classList.remove("is-dimmed");
      });
    } else {
      zoomSection.classList.remove("is-hidden");
      tabletopSection.classList.remove("is-hidden");
      rows.forEach(function (r) {
        if (focus === "all") {
          r.classList.remove("is-dimmed");
        } else {
          r.classList.toggle("is-dimmed", r.dataset.modeKey !== focus);
        }
      });
    }
  }

  renderBoard("zoomBoard", ZOOM_ROWS);
  renderBoard("tabletopBoard", TABLETOP_ROWS);

  const buttons = document.querySelectorAll(".pill-btn[data-focus]");
  buttons.forEach(function (btn) {
    btn.addEventListener("click", function () {
      const target = btn.dataset.focus;
      buttons.forEach(function (b) {
        b.setAttribute("aria-pressed", String(b === btn));
      });
      applyFocus(target);
    });
  });
})();
