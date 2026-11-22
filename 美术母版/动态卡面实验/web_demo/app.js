(() => {
  const CARDS = [
    {
      id: "deepseek",
      group: 0,
      slotIdx: 0,
      title: "XVII · 小 DeepSeek",
      name: "沧溟星涌",
      cost: 1,
      type: "技能",
      roman: "XVII",
      sub: "DEEPSEEK  ·  THE STAR",
      refNote: "@ZipZipPipe 缩小版三头身鲸鱼娘（1:1 零白边星魂重制）",
      effect: "获得 8 点格挡，抽 2 张牌；若本回合结束前手牌不少于 6 张，星芒水滴额外化作 1 点能量。",
      artUrl: "./assets/deepseek.png",
      maskUrl: "./assets/mask_deepseek.png",
      accentRgb: [110, 224, 255],
      phase: 0.4,
      fanRot: "-6deg",
      fanY: "18px",
    },
    {
      id: "gpt",
      group: 0,
      slotIdx: 1,
      title: "I · ChatGPT",
      name: "白龙星契",
      cost: 2,
      type: "能力",
      roman: "I",
      sub: "CHATGPT  ·  THE MAGICIAN",
      refNote: "@ZipZipPipe 社区公认白龙御姐与小蓝云团（Flow 原生星魂）",
      effect: "每回合打出的第一张技能牌额外结算一次，并唤醒肩侧小云团额外获得 4 点格挡。",
      artUrl: "./assets/gpt.png",
      maskUrl: "./assets/mask_gpt.png",
      accentRgb: [224, 212, 255],
      phase: 1.7,
      fanRot: "-2deg",
      fanY: "2px",
    },
    {
      id: "claude",
      group: 0,
      slotIdx: 2,
      title: "VIII · Claude",
      name: "不动蓄势",
      cost: 1,
      type: "技能",
      roman: "VIII",
      sub: "CLAUDE  ·  STRENGTH",
      refNote: "@ZipZipPipe 橙发大小姐（无眼镜无头巾、维多利亚黑橙长裙与硬壳典籍）",
      effect: "获得 10 点格挡。留在手中触发蓄势成长；作为主命时每回合开始保留一半格挡。",
      artUrl: "./assets/claude.png",
      maskUrl: "./assets/mask_claude.png",
      accentRgb: [242, 184, 110],
      phase: 3.1,
      fanRot: "2deg",
      fanY: "2px",
    },
    {
      id: "gemini",
      group: 0,
      slotIdx: 3,
      title: "VI · Gemini",
      name: "双子星链",
      cost: 1,
      type: "攻击",
      roman: "VI",
      sub: "GEMINI  ·  THE LOVERS",
      refNote: "@ZipZipPipe 蓝紫猫耳双子星（粉金异色瞳清晰可见）",
      effect: "造成 5 点伤害 2 次。若处于宝剑连打，每一段连击均可吃到全额连打增伤。",
      artUrl: "./assets/gemini.png",
      maskUrl: "./assets/mask_gemini.png",
      accentRgb: [194, 165, 255],
      phase: 4.5,
      fanRot: "6deg",
      fanY: "18px",
    },
    {
      id: "grok",
      group: 1,
      slotIdx: 0,
      title: "XV · Grok",
      name: "魔鬼契约",
      cost: 1,
      type: "攻击",
      roman: "XV",
      sub: "GROK  ·  THE DEVIL",
      refNote: "@ZipZipPipe 正常比例（金色双马尾、蝙蝠翼、黑红裙装与 X 巨斧）",
      effect: "契约 3。造成 14 点伤害；本回合初次自损生命时额外获得 1 层锋锐。",
      artUrl: "./assets/grok.png",
      maskUrl: "./assets/mask_grok.png",
      accentRgb: [244, 134, 116],
      phase: 0.9,
      fanRot: "-6deg",
      fanY: "18px",
    },
    {
      id: "kimi",
      group: 1,
      slotIdx: 1,
      title: "XVIII · Kimi",
      name: "暗月潮汐",
      cost: 1,
      type: "技能",
      roman: "XVIII",
      sub: "KIMI  ·  THE MOON",
      refNote: "@ZipZipPipe 正常比例（银白长卷发、月夜深蓝星裙与 K 标识）",
      effect: "获得 6 点格挡，对目标施加 3 层潮汐；主命下潮汐只需 5 层即刻引发满月爆破。",
      artUrl: "./assets/kimi.png",
      maskUrl: "./assets/mask_kimi.png",
      accentRgb: [144, 212, 255],
      phase: 2.2,
      fanRot: "-2deg",
      fanY: "2px",
    },
    {
      id: "glm",
      group: 1,
      slotIdx: 2,
      title: "XI · 智谱 GLM",
      name: "因果裁决",
      cost: 2,
      type: "攻击",
      roman: "XI",
      sub: "GLM  ·  JUSTICE",
      refNote: "@ZipZipPipe 正常比例（黑长直狐耳、黑白学院装、GLM 典籍与 Z 徽记）",
      effect: "造成 10 点伤害。叠加印记并触发裁决，一次性引爆目标全部裁决印记。",
      artUrl: "./assets/glm.png",
      maskUrl: "./assets/mask_glm.png",
      accentRgb: [152, 208, 255],
      phase: 3.6,
      fanRot: "2deg",
      fanY: "2px",
    },
    {
      id: "qwen",
      group: 1,
      slotIdx: 3,
      title: "X · 千问 Qwen",
      name: "天旋星轮",
      cost: 1,
      type: "技能",
      roman: "X",
      sub: "QWEN  ·  WHEEL OF FORTUNE",
      refNote: "@ZipZipPipe 正常比例（蓝紫编发、中式玄紫罗裙、折扇与手提包）",
      effect: "占卜 3 张牌并向手牌加入 2 张 0 费「星币」，连打叠加高额倾泻。",
      artUrl: "./assets/qwen.png",
      maskUrl: "./assets/mask_qwen.png",
      accentRgb: [176, 168, 255],
      phase: 5.0,
      fanRot: "6deg",
      fanY: "18px",
    },
  ];

  const PRESETS = {
    standard: { glow: 1.0, breeze: 1.0, parallax: 1.0, dust: 1.0, driver: "WebGL2 星魂多通道着色器（60fps 全牌通用，无需云端视频）" },
    surge: { glow: 1.65, breeze: 1.45, parallax: 1.5, dust: 1.6, driver: "WebGL2 星涌强化闪烁态（高亮度星座脉冲与星箔反光）" },
    video: { glow: 0.75, breeze: 0.45, parallax: 1.15, dust: 1.05, driver: "本地循环视频 + 实时星箔混成（未挂载视频时无缝回退 Shader）" },
  };

  const state = {
    selectedId: "deepseek",
    group: 0,
    preset: "standard",
    frameMode: "spire",
    paused: false,
    reducedMotion: window.matchMedia("(prefers-reduced-motion: reduce)").matches,
    offscreenSkipped: false,
    params: { ...PRESETS.standard },
    mountedVideos: new Map(), // cardId -> { el, name, url }
  };

  const stageMount = document.getElementById("stageMount");
  const handFan = document.getElementById("handFan");
  const arenaStage = document.getElementById("arenaStage");
  const toggleMotionBtn = document.getElementById("toggleMotionBtn");
  const fpsValue = document.getElementById("fpsValue");
  const videoStatus = document.getElementById("videoStatus");
  const clearVideoBtn = document.getElementById("clearVideoBtn");
  const videoFileInput = document.getElementById("videoFileInput");

  const sliders = {
    glow: document.getElementById("glowSlider"),
    breeze: document.getElementById("breezeSlider"),
    parallax: document.getElementById("parallaxSlider"),
    dust: document.getElementById("dustSlider"),
  };
  const valEls = {
    glow: document.getElementById("glowVal"),
    breeze: document.getElementById("breezeVal"),
    parallax: document.getElementById("parallaxVal"),
    dust: document.getElementById("dustVal"),
  };

  const handEntries = []; // 固定 4 个扇形 WebGL2 槽位，支持在两组 8 张卡之间无缝切图
  let stageSlot = null;

  function findHandEntry(cardId) {
    return handEntries.find((e) => e.card.id === cardId) || null;
  }

  function applyCardToSlot(entry, card, isStage) {
    entry.card = card;
    if (!isStage) {
      entry.rootEl.setAttribute("aria-label", `选择卡牌 ${card.title}：${card.name}`);
      entry.rootEl.style.setProperty("--fan-rot", card.fanRot);
      entry.rootEl.style.setProperty("--fan-y", card.fanY);
    }
    entry.overlayEl.querySelector(".cost-orb").textContent = card.cost;
    entry.overlayEl.querySelector(".arcana-chip").textContent = card.roman;
    entry.overlayEl.querySelector(".spire-card-name").textContent = card.name;
    entry.overlayEl.querySelector(".spire-card-type").textContent = card.type;
    entry.overlayEl.querySelector(".spire-card-text").textContent = card.effect;
    entry.overlayEl.querySelector(".tarot-sub").textContent = card.sub;
    entry.overlayEl.querySelector(".tarot-roman").textContent = card.roman;
    entry.renderer.loadCardAssets(card);
    const mounted = state.mountedVideos.get(card.id);
    entry.renderer.setVideoElement(mounted ? mounted.el : null);
  }

  function createCardMarkup(card, isStage) {
    const slot = document.createElement(isStage ? "div" : "button");
    slot.className = "hand-slot";
    if (!isStage) {
      slot.type = "button";
      slot.setAttribute("aria-label", `选择卡牌 ${card.title}：${card.name}`);
      slot.style.setProperty("--fan-rot", card.fanRot);
      slot.style.setProperty("--fan-y", card.fanY);
    }

    const rig = document.createElement("div");
    rig.className = "card-rig";

    const surface = document.createElement("div");
    surface.className = `card-surface frame-${state.frameMode}`;

    const canvas = document.createElement("canvas");
    canvas.className = "card-canvas";
    canvas.width = isStage ? 720 : 420;
    canvas.height = isStage ? 1080 : 630;

    const overlay = document.createElement("div");
    overlay.className = "card-overlay";
    overlay.innerHTML = `
      <div class="spire-top-hud">
        <span class="cost-orb num-tabular">${card.cost}</span>
        <span class="arcana-chip">${card.roman}</span>
      </div>
      <div class="spire-bottom-plate">
        <div class="spire-plate-head">
          <span class="spire-card-name">${card.name}</span>
          <span class="spire-card-type">${card.type}</span>
        </div>
        <p class="spire-card-text">${card.effect}</p>
      </div>
      <div class="tarot-bottom-plate">
        <div class="tarot-divider">
          <span class="tarot-line"></span>
          <span class="tarot-diamond"></span>
          <span class="tarot-line"></span>
        </div>
        <div class="tarot-sub">${card.sub}</div>
        <div class="tarot-roman">${card.roman}</div>
      </div>
    `;

    surface.appendChild(canvas);
    surface.appendChild(overlay);
    rig.appendChild(surface);
    slot.appendChild(rig);

    const renderer = new window.AstralCardRenderer(canvas, card);
    const entry = {
      card,
      rootEl: slot,
      rigEl: rig,
      surfaceEl: surface,
      overlayEl: overlay,
      canvas,
      renderer,
      hovered: false,
      targetX: 0,
      targetY: 0,
      curX: 0,
      curY: 0,
    };

    slot.addEventListener("pointermove", (ev) => {
      const rect = slot.getBoundingClientRect();
      const nx = ((ev.clientX - rect.left) / Math.max(1, rect.width)) * 2 - 1;
      const ny = ((ev.clientY - rect.top) / Math.max(1, rect.height)) * 2 - 1;
      entry.hovered = true;
      entry.targetX = Math.max(-1, Math.min(1, nx));
      entry.targetY = Math.max(-1, Math.min(1, ny));
    });

    slot.addEventListener("pointerleave", () => {
      entry.hovered = false;
      entry.targetX = 0;
      entry.targetY = 0;
    });

    if (!isStage) {
      slot.addEventListener("click", () => selectCard(entry.card.id));
    }

    return entry;
  }

  function updateStageCardContent(card) {
    applyCardToSlot(stageSlot, card, true);
  }

  function selectCard(cardId) {
    state.selectedId = cardId;
    const card = CARDS.find((c) => c.id === cardId) || CARDS[0];
    for (const entry of handEntries) {
      entry.rootEl.classList.toggle("is-selected", entry.card.id === cardId);
    }
    updateStageCardContent(card);
    syncInspector();
  }

  function applyGroup(groupIdx) {
    state.group = groupIdx;
    const groupCards = CARDS.filter((c) => c.group === groupIdx);
    groupCards.forEach((card, i) => {
      if (handEntries[i]) applyCardToSlot(handEntries[i], card, false);
    });
    document.querySelectorAll("[data-group]").forEach((btn) => {
      btn.classList.toggle("is-active", Number(btn.dataset.group) === groupIdx);
    });
    if (groupCards.length) selectCard(groupCards[0].id);
  }

  function syncInspector() {
    const card = CARDS.find((c) => c.id === state.selectedId) || CARDS[0];
    document.getElementById("inspTitle").textContent = card.title;
    document.getElementById("inspRole").textContent = `${card.cost} 费 · ${card.type} · ${card.name}`;
    document.getElementById("inspDesc").textContent = card.effect;
    document.getElementById("factRef").textContent = card.refNote;

    const mounted = state.mountedVideos.get(card.id);
    if (mounted) {
      videoStatus.textContent = `已挂载：${mounted.name}`;
      clearVideoBtn.hidden = false;
      document.getElementById("factDriver").textContent =
        state.preset === "video"
          ? "本地循环视频 + 实时星箔与微风混成"
          : `${PRESETS[state.preset].driver}（已挂载本地视频待命）`;
    } else {
      videoStatus.textContent = "未挂载（实时 Shader 驱动中）";
      clearVideoBtn.hidden = true;
      document.getElementById("factDriver").textContent = PRESETS[state.preset].driver;
    }

    for (const k of Object.keys(sliders)) {
      sliders[k].value = state.params[k].toFixed(2);
      valEls[k].textContent = state.params[k].toFixed(2);
    }
  }

  function applyFrameMode(mode) {
    state.frameMode = mode;
    const allSurfaces = [stageSlot.surfaceEl, ...handEntries.map((s) => s.surfaceEl)];
    for (const sf of allSurfaces) {
      sf.classList.toggle("frame-spire", mode === "spire");
      sf.classList.toggle("frame-tarot", mode === "tarot");
    }
    document.querySelectorAll("[data-frame]").forEach((btn) => {
      btn.classList.toggle("is-active", btn.dataset.frame === mode);
    });
  }

  function applyPreset(presetKey) {
    state.preset = presetKey;
    const p = PRESETS[presetKey];
    state.params = { glow: p.glow, breeze: p.breeze, parallax: p.parallax, dust: p.dust };
    document.querySelectorAll("[data-preset]").forEach((btn) => {
      btn.classList.toggle("is-active", btn.dataset.preset === presetKey);
    });
    syncVideoPlaybackState();
    syncInspector();
  }

  function isAnimationHalted() {
    return state.paused || state.offscreenSkipped || document.hidden;
  }

  function syncVideoPlaybackState() {
    const halt = isAnimationHalted();
    for (const mounted of state.mountedVideos.values()) {
      if (halt) {
        mounted.el.pause();
      } else {
        mounted.el.play().catch(() => {});
      }
    }
  }

  function setUserPaused(nextPaused) {
    state.paused = nextPaused;
    document.body.classList.toggle("is-paused", nextPaused);
    const labelSpan = toggleMotionBtn.querySelector("span");
    const svg = toggleMotionBtn.querySelector("svg");
    if (nextPaused) {
      labelSpan.textContent = "播放动效";
      svg.innerHTML = `<polygon points="4,2.5 13,8 4,13.5" fill="currentColor"></polygon>`;
      fpsValue.textContent = "已暂停";
    } else {
      labelSpan.textContent = "暂停动效";
      svg.innerHTML = `<rect x="3" y="2.5" width="3.5" height="11" rx="0.8" fill="currentColor"></rect><rect x="9.5" y="2.5" width="3.5" height="11" rx="0.8" fill="currentColor"></rect>`;
      fpsCount = 0;
      fpsTimer = performance.now();
      fpsValue.textContent = "-- fps";
    }
    syncVideoPlaybackState();
    if (!nextPaused) {
      lastTickTs = performance.now();
      scheduleFrame();
    }
  }

  function initDom() {
    stageSlot = createCardMarkup(CARDS[0], true);
    stageMount.appendChild(stageSlot.rootEl);

    for (const c of CARDS.filter((x) => x.group === 0)) {
      const entry = createCardMarkup(c, false);
      handEntries.push(entry);
      handFan.appendChild(entry.rootEl);
    }

    document.querySelectorAll("[data-group]").forEach((btn) => {
      btn.addEventListener("click", () => applyGroup(Number(btn.dataset.group)));
    });

    document.querySelectorAll("[data-preset]").forEach((btn) => {
      btn.addEventListener("click", () => applyPreset(btn.dataset.preset));
    });

    document.querySelectorAll("[data-frame]").forEach((btn) => {
      btn.addEventListener("click", () => applyFrameMode(btn.dataset.frame));
    });

    toggleMotionBtn.addEventListener("click", () => setUserPaused(!state.paused));

    for (const k of Object.keys(sliders)) {
      sliders[k].addEventListener("input", () => {
        state.params[k] = parseFloat(sliders[k].value);
        valEls[k].textContent = state.params[k].toFixed(2);
      });
    }

    videoFileInput.addEventListener("change", () => {
      const file = videoFileInput.files && videoFileInput.files[0];
      if (!file) return;
      const cardId = state.selectedId;
      const prev = state.mountedVideos.get(cardId);
      if (prev) URL.revokeObjectURL(prev.url);

      const url = URL.createObjectURL(file);
      const vid = document.createElement("video");
      vid.src = url;
      vid.loop = true;
      vid.muted = true;
      vid.playsInline = true;
      vid.play().catch(() => {});

      state.mountedVideos.set(cardId, { el: vid, name: file.name, url });
      const handEntry = findHandEntry(cardId);
      if (handEntry) handEntry.renderer.setVideoElement(vid);
      stageSlot.renderer.setVideoElement(vid);
      applyPreset("video");
      videoFileInput.value = "";
    });

    clearVideoBtn.addEventListener("click", () => {
      const cardId = state.selectedId;
      const prev = state.mountedVideos.get(cardId);
      if (prev) {
        prev.el.pause();
        URL.revokeObjectURL(prev.url);
        state.mountedVideos.delete(cardId);
      }
      const handEntry = findHandEntry(cardId);
      if (handEntry) handEntry.renderer.setVideoElement(null);
      stageSlot.renderer.setVideoElement(null);
      applyPreset("standard");
    });

    // content-visibility 生命周期感知 + 老版本 IntersectionObserver 回退
    if ("contentVisibility" in document.documentElement.style) {
      arenaStage.addEventListener("contentvisibilityautostatechange", (ev) => {
        state.offscreenSkipped = Boolean(ev.skipped);
        syncVideoPlaybackState();
        if (!isAnimationHalted()) scheduleFrame();
      });
    } else {
      const io = new IntersectionObserver(
        (entries) => {
          state.offscreenSkipped = !entries.some((e) => e.isIntersecting);
          syncVideoPlaybackState();
          if (!isAnimationHalted()) scheduleFrame();
        },
        { rootMargin: "160px" }
      );
      io.observe(arenaStage);
    }

    document.addEventListener("visibilitychange", () => {
      syncVideoPlaybackState();
      if (!isAnimationHalted()) {
        lastTickTs = performance.now();
        scheduleFrame();
      }
    });

    applyGroup(0);
    applyFrameMode("spire");
  }

  let rafId = 0;
  let simTime = 0;
  let lastTickTs = performance.now();
  let fpsCount = 0;
  let fpsTimer = performance.now();

  function stepEntry(entry, timeSec) {
    const motionScale = state.reducedMotion ? 0.18 : 1.0;
    const idleX = Math.sin(timeSec * 0.85 + entry.card.phase) * 0.24 * motionScale;
    const idleY = Math.cos(timeSec * 0.65 + entry.card.phase) * 0.18 * motionScale;

    const desiredX = entry.hovered ? entry.targetX : idleX;
    const desiredY = entry.hovered ? entry.targetY : idleY;
    entry.curX += (desiredX - entry.curX) * 0.14;
    entry.curY += (desiredY - entry.curY) * 0.14;

    if (entry.hovered && !state.reducedMotion) {
      entry.rigEl.style.setProperty("--rx", `${(-entry.curY * 7.5).toFixed(2)}deg`);
      entry.rigEl.style.setProperty("--ry", `${(entry.curX * 9.5).toFixed(2)}deg`);
    } else {
      entry.rigEl.style.setProperty("--rx", "0deg");
      entry.rigEl.style.setProperty("--ry", "0deg");
    }

    const useVideo =
      state.mountedVideos.has(entry.card.id) &&
      (state.preset === "video" || state.mountedVideos.get(entry.card.id).el.readyState >= 2);

    const effectiveParams = state.reducedMotion
      ? { glow: state.params.glow * 0.5, breeze: 0.15, parallax: 0.2, dust: state.params.dust * 0.35 }
      : state.params;

    entry.renderer.render({
      timeSec,
      tiltX: entry.curX,
      tiltY: entry.curY,
      params: effectiveParams,
      useVideo,
    });
  }

  function tick(now) {
    rafId = 0;
    const dt = Math.min(0.05, Math.max(0.0, (now - lastTickTs) / 1000));
    lastTickTs = now;
    if (!isAnimationHalted()) {
      simTime += dt;
    }

    stepEntry(stageSlot, simTime);
    for (const entry of handEntries) {
      stepEntry(entry, simTime);
    }

    fpsCount += 1;
    if (!state.paused && now - fpsTimer >= 500) {
      const fps = Math.round((fpsCount * 1000) / Math.max(1, now - fpsTimer));
      fpsValue.textContent = `${fps} fps`;
      fpsCount = 0;
      fpsTimer = now;
    }

    if (!isAnimationHalted()) {
      scheduleFrame();
    }
  }

  function scheduleFrame() {
    if (!rafId) {
      rafId = requestAnimationFrame(tick);
    }
  }

  // 对外暴露精简只读调试句柄，便于自动化核验帧差分与 WebGL2 状态
  window.__tarotMotionDebug = {
    getState: () => ({
      selectedId: state.selectedId,
      group: state.group,
      stageCardId: stageSlot ? stageSlot.card.id : null,
      handCardIds: handEntries.map((e) => e.card.id),
      preset: state.preset,
      frameMode: state.frameMode,
      paused: state.paused,
      simTime,
      fpsText: fpsValue.textContent,
    }),
  };

  initDom();
  scheduleFrame();
})();
