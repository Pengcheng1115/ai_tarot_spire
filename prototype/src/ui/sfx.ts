// Web Audio API 程序化音效合成器（零外部音频资产，暗黑奇幻塔罗牌桌触感）
import type { Suit } from '../engine/types';

const LS_MUTED = 'tarot_spire_muted';
const MASTER_GAIN = 0.44;
const NOISE_DURATION_SEC = 1.5;

type AudioCtxCtor = typeof AudioContext;

interface ToneOptions {
  freq: number;
  endFreq?: number;
  type?: OscillatorType;
  start?: number;
  attack?: number;
  decay: number;
  gain: number;
  filterFreq?: number;
  filterType?: BiquadFilterType;
  filterQ?: number;
}

interface NoiseOptions {
  start?: number;
  attack?: number;
  decay: number;
  gain: number;
  filterType: BiquadFilterType;
  freq: number;
  endFreq?: number;
  q?: number;
}

let ctx: AudioContext | null = null;
let sfxBus: GainNode | null = null;
let masterGain: GainNode | null = null;
let noiseBuffer: AudioBuffer | null = null;
let mutedCache: boolean | null = null;

let lastHoverAt = -1;
let lastDrawAt = -1;
let drawStreak = 0;

function clamp(v: number, min: number, max: number): number {
  return Math.min(max, Math.max(min, v));
}

function getStorage(): Storage | null {
  try {
    if (typeof window === 'undefined') return null;
    return window.localStorage ?? null;
  } catch {
    return null;
  }
}

function readMutedStorage(): boolean {
  try {
    const storage = getStorage();
    if (!storage) return false;
    const raw = storage.getItem(LS_MUTED);
    return raw === '1' || raw === 'true';
  } catch {
    return false;
  }
}

function writeMutedStorage(muted: boolean): void {
  try {
    const storage = getStorage();
    if (!storage) return;
    storage.setItem(LS_MUTED, muted ? '1' : '0');
  } catch {
    // 忽略受限存储环境错误
  }
}

function getAudioCtor(): AudioCtxCtor | null {
  try {
    if (typeof window === 'undefined') return null;
    const w = window as unknown as {
      AudioContext?: AudioCtxCtor;
      webkitAudioContext?: AudioCtxCtor;
    };
    return w.AudioContext ?? w.webkitAudioContext ?? null;
  } catch {
    return null;
  }
}

function hasUserActivation(): boolean {
  try {
    if (typeof navigator === 'undefined') return true;
    const ua = (navigator as { userActivation?: { isActive?: boolean; hasBeenActive?: boolean } }).userActivation;
    if (!ua) return true;
    return Boolean(ua.isActive || ua.hasBeenActive);
  } catch {
    return true;
  }
}

function buildNoiseBuffer(audioCtx: AudioContext): AudioBuffer {
  const length = Math.max(1, Math.floor(audioCtx.sampleRate * NOISE_DURATION_SEC));
  const buffer = audioCtx.createBuffer(1, length, audioCtx.sampleRate);
  const channel = buffer.getChannelData(0);
  // 轻微平缓白噪（一阶倾斜柔化刺耳极高频，保留羊皮纸干脆颗粒感）
  let prev = 0;
  for (let i = 0; i < length; i++) {
    const white = Math.random() * 2 - 1;
    prev = prev * 0.22 + white * 0.78;
    channel[i] = prev;
  }
  return buffer;
}

function initGraph(audioCtx: AudioContext): boolean {
  try {
    const bus = audioCtx.createGain();
    bus.gain.setValueAtTime(0.88, audioCtx.currentTime);

    const compressor = audioCtx.createDynamicsCompressor();
    compressor.threshold.setValueAtTime(-14, audioCtx.currentTime);
    compressor.knee.setValueAtTime(12, audioCtx.currentTime);
    compressor.ratio.setValueAtTime(8, audioCtx.currentTime);
    compressor.attack.setValueAtTime(0.002, audioCtx.currentTime);
    compressor.release.setValueAtTime(0.14, audioCtx.currentTime);

    const master = audioCtx.createGain();
    master.gain.setValueAtTime(isMuted() ? 0 : MASTER_GAIN, audioCtx.currentTime);

    bus.connect(compressor);
    compressor.connect(master);
    master.connect(audioCtx.destination);

    sfxBus = bus;
    masterGain = master;
    noiseBuffer = buildNoiseBuffer(audioCtx);
    return true;
  } catch {
    ctx = null;
    sfxBus = null;
    masterGain = null;
    noiseBuffer = null;
    return false;
  }
}

function resetClosedContext(): void {
  ctx = null;
  sfxBus = null;
  masterGain = null;
  noiseBuffer = null;
  lastHoverAt = -1;
  lastDrawAt = -1;
  drawStreak = 0;
}

function getReadyAudio(): { audioCtx: AudioContext; bus: GainNode } | null {
  if (isMuted()) return null;
  if (!ctx || !sfxBus) return null;
  try {
    if (ctx.state === 'closed') {
      resetClosedContext();
      return null;
    }
    if (ctx.state && ctx.state !== 'running') {
      return null;
    }
    return { audioCtx: ctx, bus: sfxBus };
  } catch {
    return null;
  }
}

function withAudio(fn: (audioCtx: AudioContext, bus: GainNode, now: number) => void): void {
  const ready = getReadyAudio();
  if (!ready) return;
  try {
    fn(ready.audioCtx, ready.bus, ready.audioCtx.currentTime);
  } catch {
    // 静音降级，避免无声环境抛出异常或警告
  }
}

function playTone(audioCtx: AudioContext, dest: AudioNode, opts: ToneOptions): void {
  const start = opts.start ?? audioCtx.currentTime;
  const attack = Math.max(0.001, opts.attack ?? 0.003);
  const decay = Math.max(0.012, opts.decay);
  const end = start + attack + decay;
  const peak = Math.max(0.0005, opts.gain);

  const osc = audioCtx.createOscillator();
  const gainNode = audioCtx.createGain();

  osc.type = opts.type ?? 'sine';
  osc.frequency.setValueAtTime(Math.max(20, opts.freq), start);
  if (opts.endFreq !== undefined && opts.endFreq > 0) {
    osc.frequency.exponentialRampToValueAtTime(Math.max(20, opts.endFreq), end);
  }

  gainNode.gain.setValueAtTime(0.0001, start);
  gainNode.gain.linearRampToValueAtTime(peak, start + attack);
  gainNode.gain.exponentialRampToValueAtTime(0.0001, end);

  if (opts.filterFreq !== undefined) {
    const filter = audioCtx.createBiquadFilter();
    filter.type = opts.filterType ?? 'lowpass';
    filter.frequency.setValueAtTime(Math.max(40, opts.filterFreq), start);
    if (opts.filterQ !== undefined) {
      filter.Q.setValueAtTime(opts.filterQ, start);
    }
    osc.connect(filter);
    filter.connect(gainNode);
  } else {
    osc.connect(gainNode);
  }

  gainNode.connect(dest);
  osc.onended = () => {
    try {
      gainNode.disconnect();
    } catch {
      // noop
    }
  };
  osc.start(start);
  osc.stop(end + 0.02);
}

function playNoise(audioCtx: AudioContext, dest: AudioNode, opts: NoiseOptions): void {
  if (!noiseBuffer) return;
  const start = opts.start ?? audioCtx.currentTime;
  const attack = Math.max(0.001, opts.attack ?? 0.003);
  const decay = Math.max(0.012, opts.decay);
  const duration = attack + decay;
  const end = start + duration;
  const peak = Math.max(0.0005, opts.gain);

  const src = audioCtx.createBufferSource();
  src.buffer = noiseBuffer;

  const filter = audioCtx.createBiquadFilter();
  filter.type = opts.filterType;
  filter.frequency.setValueAtTime(Math.max(40, opts.freq), start);
  if (opts.endFreq !== undefined && opts.endFreq > 0) {
    filter.frequency.exponentialRampToValueAtTime(Math.max(40, opts.endFreq), end);
  }
  if (opts.q !== undefined) {
    filter.Q.setValueAtTime(opts.q, start);
  }

  const gainNode = audioCtx.createGain();
  gainNode.gain.setValueAtTime(0.0001, start);
  gainNode.gain.linearRampToValueAtTime(peak, start + attack);
  gainNode.gain.exponentialRampToValueAtTime(0.0001, end);

  src.connect(filter);
  filter.connect(gainNode);
  gainNode.connect(dest);

  const maxOffset = Math.max(0, NOISE_DURATION_SEC - duration - 0.05);
  const offset = maxOffset > 0 ? Math.random() * maxOffset : 0;

  src.onended = () => {
    try {
      gainNode.disconnect();
    } catch {
      // noop
    }
  };
  src.start(start, offset, duration + 0.02);
}

function playMetallicModal(
  audioCtx: AudioContext,
  dest: AudioNode,
  freqs: readonly number[],
  gains: readonly number[],
  decays: readonly number[],
  start: number,
  jitter = 0,
  type: OscillatorType = 'sine',
): void {
  const spread = jitter > 0 ? 1 + (Math.random() * 2 - 1) * jitter : 1;
  for (let i = 0; i < freqs.length; i++) {
    const f = freqs[i];
    const g = gains[i] ?? gains[gains.length - 1] ?? 0.05;
    const d = decays[i] ?? decays[decays.length - 1] ?? 0.2;
    playTone(audioCtx, dest, {
      freq: f * spread,
      type,
      start,
      attack: 0.002,
      decay: d,
      gain: g,
    });
  }
}

export function isMuted(): boolean {
  if (mutedCache !== null) return mutedCache;
  if (!getStorage()) return false;
  mutedCache = readMutedStorage();
  return mutedCache;
}

export function setMuted(v: boolean): void {
  const next = Boolean(v);
  mutedCache = next;
  writeMutedStorage(next);

  try {
    if (ctx && masterGain && ctx.state !== 'closed') {
      const now = ctx.currentTime;
      masterGain.gain.cancelScheduledValues(now);
      masterGain.gain.setTargetAtTime(next ? 0 : MASTER_GAIN, now, 0.012);
    }
    if (!next) {
      unlockAudio();
    }
  } catch {
    // noop
  }
}

export function toggleMute(): boolean {
  const next = !isMuted();
  setMuted(next);
  return next;
}

export function unlockAudio(): void {
  try {
    const Ctor = getAudioCtor();
    if (!Ctor) return;
    if (!hasUserActivation()) return;

    if (ctx && ctx.state === 'closed') {
      resetClosedContext();
    }

    if (!ctx) {
      const created = new Ctor();
      ctx = created;
      if (!initGraph(created)) return;
    }

    if (ctx.state === 'suspended') {
      const resumeResult = ctx.resume();
      if (resumeResult && typeof resumeResult.catch === 'function') {
        resumeResult.catch(() => {
          // 忽略无音频输出设备或策略拒绝导致的恢复失败
        });
      }
    }
  } catch {
    resetClosedContext();
  }
}

export function playCardHover(): void {
  withAudio((audioCtx, bus, now) => {
    if (lastHoverAt >= 0 && now - lastHoverAt < 0.048) return;
    lastHoverAt = now;

    const pitch = 0.94 + Math.random() * 0.12;
    playNoise(audioCtx, bus, {
      start: now,
      attack: 0.004,
      decay: 0.032,
      gain: 0.042,
      filterType: 'bandpass',
      freq: 2150 * pitch,
      endFreq: 3250 * pitch,
      q: 1.5,
    });
    playTone(audioCtx, bus, {
      freq: 255 * pitch,
      endFreq: 185 * pitch,
      type: 'triangle',
      start: now,
      attack: 0.002,
      decay: 0.022,
      gain: 0.016,
    });
  });
}

export function playCardDraw(): void {
  withAudio((audioCtx, bus, now) => {
    let start = now;
    if (lastDrawAt >= 0 && now - lastDrawAt < 0.022) {
      // 同帧连抽自动微错峰，形成清脆洗切发牌声
      start = Math.min(now + 0.16, lastDrawAt + 0.032);
      drawStreak = Math.min(drawStreak + 1, 5);
    } else {
      drawStreak = 0;
    }
    lastDrawAt = start;

    const pitchStep = 1 + drawStreak * 0.045 + (Math.random() * 0.04 - 0.02);
    playNoise(audioCtx, bus, {
      start,
      attack: 0.004,
      decay: 0.072,
      gain: 0.125,
      filterType: 'bandpass',
      freq: 1450 * pitchStep,
      endFreq: 4300 * pitchStep,
      q: 1.35,
    });
    playNoise(audioCtx, bus, {
      start: start + 0.018,
      attack: 0.002,
      decay: 0.024,
      gain: 0.068,
      filterType: 'highpass',
      freq: 3300 * pitchStep,
    });
    playTone(audioCtx, bus, {
      freq: 310 * pitchStep,
      endFreq: 520 * pitchStep,
      type: 'triangle',
      start,
      attack: 0.002,
      decay: 0.042,
      gain: 0.052,
    });
  });
}

export function playCardPlay(suit: Suit): void {
  withAudio((audioCtx, bus, now) => {
    // 统一厚实牌桌落牌啪声基底
    playTone(audioCtx, bus, {
      freq: 176,
      endFreq: 66,
      type: 'sine',
      start: now,
      attack: 0.002,
      decay: 0.068,
      gain: 0.15,
    });
    playNoise(audioCtx, bus, {
      start: now,
      attack: 0.002,
      decay: 0.042,
      gain: 0.135,
      filterType: 'bandpass',
      freq: 2450,
      endFreq: 1650,
      q: 1.7,
    });

    switch (suit) {
      case 'sword':
        playNoise(audioCtx, bus, {
          start: now + 0.008,
          attack: 0.003,
          decay: 0.095,
          gain: 0.09,
          filterType: 'highpass',
          freq: 3400,
          endFreq: 6100,
        });
        playTone(audioCtx, bus, {
          freq: 1280,
          endFreq: 1640,
          type: 'sine',
          start: now + 0.006,
          attack: 0.003,
          decay: 0.105,
          gain: 0.05,
        });
        break;
      case 'cup':
        playTone(audioCtx, bus, {
          freq: 783.99,
          type: 'sine',
          start: now + 0.01,
          attack: 0.006,
          decay: 0.16,
          gain: 0.055,
        });
        playTone(audioCtx, bus, {
          freq: 1174.66,
          type: 'sine',
          start: now + 0.025,
          attack: 0.006,
          decay: 0.15,
          gain: 0.036,
        });
        break;
      case 'wand':
        playNoise(audioCtx, bus, {
          start: now + 0.006,
          attack: 0.006,
          decay: 0.115,
          gain: 0.095,
          filterType: 'bandpass',
          freq: 760,
          endFreq: 1480,
          q: 1.1,
        });
        playTone(audioCtx, bus, {
          freq: 293.66,
          endFreq: 440,
          type: 'triangle',
          start: now + 0.008,
          attack: 0.004,
          decay: 0.09,
          gain: 0.055,
          filterFreq: 1200,
        });
        break;
      case 'coin':
        playMetallicModal(audioCtx, bus, [1046.5, 2490], [0.052, 0.032], [0.11, 0.085], now + 0.008, 0.02);
        break;
      case 'none':
      default:
        playMetallicModal(audioCtx, bus, [523.25, 783.99], [0.05, 0.035], [0.16, 0.14], now + 0.01, 0.01);
        break;
    }
  });
}

export function playHit(suit: Suit, dmg: number, isHeavy: boolean): void {
  withAudio((audioCtx, bus, now) => {
    const safeDmg = Number.isFinite(dmg) ? Math.max(0, dmg) : 6;
    const power = clamp(safeDmg / 18, 0.25, 1.0);
    const heavy = isHeavy || safeDmg >= 12;
    const jitter = 0.96 + Math.random() * 0.08;

    // 重击或高伤（>=12）附带沉稳胸腔低频冲击
    if (heavy) {
      playTone(audioCtx, bus, {
        freq: 128,
        endFreq: 38,
        type: 'sine',
        start: now,
        attack: 0.002,
        decay: 0.19,
        gain: 0.34,
      });
      playNoise(audioCtx, bus, {
        start: now,
        attack: 0.002,
        decay: 0.095,
        gain: 0.19,
        filterType: 'lowpass',
        freq: 520,
      });
      playNoise(audioCtx, bus, {
        start: now,
        attack: 0.001,
        decay: 0.02,
        gain: 0.13,
        filterType: 'bandpass',
        freq: 1850,
        q: 1.5,
      });
    } else {
      playTone(audioCtx, bus, {
        freq: 145,
        endFreq: 54,
        type: 'sine',
        start: now,
        attack: 0.002,
        decay: 0.095,
        gain: 0.14 + 0.07 * power,
      });
    }

    switch (suit) {
      case 'sword':
        // 锐利风刃破空 + 冷冽剑鸣泛音
        playNoise(audioCtx, bus, {
          start: now,
          attack: 0.002,
          decay: 0.092,
          gain: 0.19 * (0.8 + 0.25 * power),
          filterType: 'bandpass',
          freq: 5200 * jitter,
          endFreq: 1650 * jitter,
          q: 2.0,
        });
        playMetallicModal(
          audioCtx,
          bus,
          [1480 * jitter, 2340 * jitter, 3710 * jitter],
          [0.105, 0.068, 0.038],
          [0.22, 0.25, 0.28],
          now + 0.003,
          0,
          'triangle',
        );
        break;

      case 'cup':
        // 灵动水波激荡 + 清澈水滴共鸣 + 光泽残响
        playNoise(audioCtx, bus, {
          start: now,
          attack: 0.004,
          decay: 0.115,
          gain: 0.14,
          filterType: 'bandpass',
          freq: 1120 * jitter,
          endFreq: 3600 * jitter,
          q: 2.2,
        });
        playNoise(audioCtx, bus, {
          start: now + 0.035,
          attack: 0.004,
          decay: 0.078,
          gain: 0.075,
          filterType: 'highpass',
          freq: 4100,
        });
        playTone(audioCtx, bus, {
          freq: 440 * jitter,
          endFreq: 980 * jitter,
          type: 'sine',
          start: now + 0.022,
          attack: 0.003,
          decay: 0.072,
          gain: 0.135,
        });
        playMetallicModal(
          audioCtx,
          bus,
          [659.25 * jitter, 987.77 * jitter, 993.5 * jitter],
          [0.07, 0.048, 0.035],
          [0.25, 0.27, 0.29],
          now + 0.015,
        );
        break;

      case 'wand':
        // 温暖火舌吞吐 + 零星火棘爆裂
        playNoise(audioCtx, bus, {
          start: now,
          attack: 0.005,
          decay: 0.185,
          gain: 0.23 * (0.8 + 0.2 * power),
          filterType: 'bandpass',
          freq: 440 * jitter,
          endFreq: 1380 * jitter,
          q: 0.9,
        });
        playTone(audioCtx, bus, {
          freq: 225 * jitter,
          endFreq: 108,
          type: 'triangle',
          start: now,
          attack: 0.004,
          decay: 0.135,
          gain: 0.14,
          filterFreq: 860,
        });
        playNoise(audioCtx, bus, {
          start: now + 0.022,
          attack: 0.001,
          decay: 0.016,
          gain: 0.105,
          filterType: 'highpass',
          freq: 2700,
        });
        playNoise(audioCtx, bus, {
          start: now + 0.058,
          attack: 0.001,
          decay: 0.015,
          gain: 0.088,
          filterType: 'highpass',
          freq: 3600,
        });
        playNoise(audioCtx, bus, {
          start: now + 0.095,
          attack: 0.001,
          decay: 0.014,
          gain: 0.075,
          filterType: 'highpass',
          freq: 4300,
        });
        break;

      case 'coin':
        // 沉浑岩石顿挫 + 锻造古铜钟鸣
        playNoise(audioCtx, bus, {
          start: now,
          attack: 0.002,
          decay: 0.11,
          gain: 0.21,
          filterType: 'lowpass',
          freq: 640,
        });
        playTone(audioCtx, bus, {
          freq: 162 * jitter,
          endFreq: 52,
          type: 'triangle',
          start: now,
          attack: 0.002,
          decay: 0.13,
          gain: 0.21,
          filterFreq: 720,
        });
        playMetallicModal(
          audioCtx,
          bus,
          [392 * jitter, 784 * jitter, 1192 * jitter, 1880 * jitter],
          [0.125, 0.078, 0.048, 0.028],
          [0.32, 0.28, 0.24, 0.19],
          now + 0.003,
        );
        break;

      case 'none':
      default:
        // 星界无花色秘术打击
        playNoise(audioCtx, bus, {
          start: now,
          attack: 0.003,
          decay: 0.09,
          gain: 0.15,
          filterType: 'bandpass',
          freq: 2800 * jitter,
          endFreq: 1400 * jitter,
          q: 1.5,
        });
        playMetallicModal(
          audioCtx,
          bus,
          [523.25 * jitter, 783.99 * jitter, 1567.98 * jitter],
          [0.09, 0.065, 0.035],
          [0.24, 0.23, 0.21],
          now + 0.004,
        );
        break;
    }
  });
}

export function playBlock(amount: number): void {
  withAudio((audioCtx, bus, now) => {
    const safeAmt = Number.isFinite(amount) ? Math.max(0, amount) : 6;
    const scale = clamp(safeAmt / 16, 0.3, 1.0);

    playTone(audioCtx, bus, {
      freq: 295 - scale * 28,
      endFreq: 180,
      type: 'triangle',
      start: now,
      attack: 0.002,
      decay: 0.068,
      gain: 0.11 + 0.04 * scale,
      filterFreq: 1400,
    });
    playNoise(audioCtx, bus, {
      start: now,
      attack: 0.002,
      decay: 0.026,
      gain: 0.085,
      filterType: 'bandpass',
      freq: 2600,
      q: 2.2,
    });
    playMetallicModal(
      audioCtx,
      bus,
      [783.99, 1174.66, 1975.53],
      [0.095 + 0.03 * scale, 0.072, 0.034],
      [0.22, 0.26, 0.3],
      now + 0.004,
      0.012,
    );
  });
}

export function playPlayerHit(hpLost: number, blocked: number): void {
  withAudio((audioCtx, bus, now) => {
    const safeLost = Number.isFinite(hpLost) ? Math.max(0, hpLost) : 0;
    const safeBlocked = Number.isFinite(blocked) ? Math.max(0, blocked) : 0;

    if (safeLost <= 0 && safeBlocked > 0) {
      // 完全格挡：坚实的铜盾偏折金鸣
      playTone(audioCtx, bus, {
        freq: 240,
        endFreq: 142,
        type: 'triangle',
        start: now,
        attack: 0.002,
        decay: 0.075,
        gain: 0.16,
      });
      playMetallicModal(audioCtx, bus, [880, 1410], [0.09, 0.05], [0.16, 0.14], now, 0.02);
      playNoise(audioCtx, bus, {
        start: now,
        attack: 0.002,
        decay: 0.05,
        gain: 0.095,
        filterType: 'bandpass',
        freq: 2800,
        q: 2.0,
      });
      return;
    }

    if (safeLost <= 0) {
      playTone(audioCtx, bus, {
        freq: 145,
        endFreq: 78,
        type: 'sine',
        start: now,
        attack: 0.002,
        decay: 0.055,
        gain: 0.07,
      });
      return;
    }

    const intensity = clamp(safeLost / 18, 0.35, 1.0);
    let bodyAt = now;

    if (safeBlocked > 0) {
      // 破盾后贯入躯体
      playMetallicModal(audioCtx, bus, [960, 1520], [0.08, 0.045], [0.075, 0.065], now, 0.02);
      bodyAt = now + 0.024;
    }

    playTone(audioCtx, bus, {
      freq: 116,
      endFreq: 36,
      type: 'sine',
      start: bodyAt,
      attack: 0.002,
      decay: 0.2,
      gain: 0.31 * intensity,
    });
    playNoise(audioCtx, bus, {
      start: bodyAt,
      attack: 0.002,
      decay: 0.13,
      gain: 0.22 * intensity,
      filterType: 'lowpass',
      freq: 760,
    });
    playTone(audioCtx, bus, {
      freq: 185,
      endFreq: 168,
      type: 'triangle',
      start: bodyAt,
      attack: 0.003,
      decay: 0.15,
      gain: 0.075 * intensity,
      filterFreq: 880,
    });
    playTone(audioCtx, bus, {
      freq: 196,
      endFreq: 179,
      type: 'triangle',
      start: bodyAt,
      attack: 0.003,
      decay: 0.15,
      gain: 0.06 * intensity,
      filterFreq: 880,
    });
  });
}

export function playPurify(): void {
  withAudio((audioCtx, bus, now) => {
    const notes = [523.25, 659.25, 783.99, 1046.5, 1318.51];
    const offsets = [0, 0.065, 0.13, 0.195, 0.25];
    const gains = [0.095, 0.1, 0.105, 0.115, 0.075];

    for (let i = 0; i < notes.length; i++) {
      const f = notes[i];
      const t = now + offsets[i];
      playTone(audioCtx, bus, {
        freq: f,
        type: 'sine',
        start: t,
        attack: 0.004,
        decay: 0.52 + i * 0.04,
        gain: gains[i],
      });
      playTone(audioCtx, bus, {
        freq: f * 2.003,
        type: 'triangle',
        start: t,
        attack: 0.003,
        decay: 0.26,
        gain: gains[i] * 0.32,
      });
    }

    playNoise(audioCtx, bus, {
      start: now + 0.04,
      attack: 0.03,
      decay: 0.24,
      gain: 0.035,
      filterType: 'highpass',
      freq: 3600,
    });
  });
}

export function playEnemyKill(): void {
  withAudio((audioCtx, bus, now) => {
    // 沉重终结低频轰鸣
    playTone(audioCtx, bus, {
      freq: 108,
      endFreq: 30,
      type: 'sine',
      start: now,
      attack: 0.003,
      decay: 0.34,
      gain: 0.34,
    });
    playNoise(audioCtx, bus, {
      start: now,
      attack: 0.004,
      decay: 0.26,
      gain: 0.19,
      filterType: 'lowpass',
      freq: 340,
    });

    // 逆位封印/瓷面碎裂飞溅
    playNoise(audioCtx, bus, {
      start: now,
      attack: 0.001,
      decay: 0.055,
      gain: 0.21,
      filterType: 'bandpass',
      freq: 3400,
      q: 1.4,
    });

    const shardFreqs = [3120, 2480, 3890, 1940, 2740];
    const shardOffsets = [0.015, 0.042, 0.078, 0.115, 0.16];
    const shardGains = [0.09, 0.075, 0.068, 0.055, 0.042];
    for (let i = 0; i < shardFreqs.length; i++) {
      playTone(audioCtx, bus, {
        freq: shardFreqs[i],
        endFreq: shardFreqs[i] * 0.88,
        type: 'sine',
        start: now + shardOffsets[i],
        attack: 0.001,
        decay: 0.08 + i * 0.012,
        gain: shardGains[i],
      });
    }
  });
}

export function playGold(): void {
  withAudio((audioCtx, bus, now) => {
    // 星尘金币清脆双连响
    playNoise(audioCtx, bus, {
      start: now,
      attack: 0.001,
      decay: 0.012,
      gain: 0.048,
      filterType: 'highpass',
      freq: 4600,
    });
    playMetallicModal(audioCtx, bus, [2093, 3340], [0.095, 0.052], [0.14, 0.11], now, 0.015);
    playMetallicModal(audioCtx, bus, [2637, 4186], [0.088, 0.044], [0.17, 0.14], now + 0.058, 0.015);
  });
}

export function playForge(): void {
  withAudio((audioCtx, bus, now) => {
    // 锻砧铁击基底
    playTone(audioCtx, bus, {
      freq: 196,
      endFreq: 68,
      type: 'triangle',
      start: now,
      attack: 0.002,
      decay: 0.115,
      gain: 0.21,
      filterFreq: 1100,
    });
    playNoise(audioCtx, bus, {
      start: now,
      attack: 0.001,
      decay: 0.036,
      gain: 0.13,
      filterType: 'bandpass',
      freq: 3200,
      q: 1.6,
    });
    playMetallicModal(
      audioCtx,
      bus,
      [932, 1465, 2210, 3180],
      [0.105, 0.072, 0.048, 0.028],
      [0.44, 0.5, 0.54, 0.36],
      now + 0.002,
      0.01,
    );

    // 淬火升华星辉残响
    const shimmer = [783.99, 1046.5, 1318.51, 1567.98];
    for (let i = 0; i < shimmer.length; i++) {
      playTone(audioCtx, bus, {
        freq: shimmer[i],
        type: 'sine',
        start: now + 0.09 + i * 0.068,
        attack: 0.012,
        decay: 0.32,
        gain: 0.052,
      });
    }
  });
}

export function playTurnStart(side: 'player' | 'enemy'): void {
  withAudio((audioCtx, bus, now) => {
    if (side === 'player') {
      playNoise(audioCtx, bus, {
        start: now,
        attack: 0.01,
        decay: 0.095,
        gain: 0.044,
        filterType: 'bandpass',
        freq: 1850,
        endFreq: 3100,
        q: 1.2,
      });
      playTone(audioCtx, bus, {
        freq: 440,
        type: 'sine',
        start: now,
        attack: 0.004,
        decay: 0.24,
        gain: 0.088,
      });
      playTone(audioCtx, bus, {
        freq: 659.25,
        type: 'sine',
        start: now + 0.075,
        attack: 0.004,
        decay: 0.3,
        gain: 0.1,
      });
      playTone(audioCtx, bus, {
        freq: 1318.51,
        type: 'triangle',
        start: now + 0.075,
        attack: 0.003,
        decay: 0.2,
        gain: 0.028,
      });
    } else {
      playNoise(audioCtx, bus, {
        start: now,
        attack: 0.008,
        decay: 0.125,
        gain: 0.065,
        filterType: 'bandpass',
        freq: 960,
        endFreq: 520,
        q: 1.2,
      });
      playTone(audioCtx, bus, {
        freq: 196,
        type: 'triangle',
        start: now,
        attack: 0.005,
        decay: 0.26,
        gain: 0.115,
        filterFreq: 720,
      });
      playTone(audioCtx, bus, {
        freq: 130.81,
        endFreq: 124,
        type: 'sine',
        start: now + 0.095,
        attack: 0.006,
        decay: 0.34,
        gain: 0.135,
      });
    }
  });
}

export function playClick(): void {
  withAudio((audioCtx, bus, now) => {
    playTone(audioCtx, bus, {
      freq: 640,
      endFreq: 240,
      type: 'triangle',
      start: now,
      attack: 0.001,
      decay: 0.026,
      gain: 0.092,
    });
    playTone(audioCtx, bus, {
      freq: 1480,
      type: 'sine',
      start: now,
      attack: 0.001,
      decay: 0.018,
      gain: 0.038,
    });
    playNoise(audioCtx, bus, {
      start: now,
      attack: 0.001,
      decay: 0.012,
      gain: 0.036,
      filterType: 'highpass',
      freq: 2800,
    });
  });
}

export function playCancel(): void {
  withAudio((audioCtx, bus, now) => {
    playTone(audioCtx, bus, {
      freq: 420,
      endFreq: 235,
      type: 'triangle',
      start: now,
      attack: 0.002,
      decay: 0.062,
      gain: 0.082,
      filterFreq: 1300,
    });
    playNoise(audioCtx, bus, {
      start: now,
      attack: 0.002,
      decay: 0.045,
      gain: 0.038,
      filterType: 'bandpass',
      freq: 1450,
      endFreq: 850,
      q: 1.4,
    });
  });
}

export function playError(): void {
  withAudio((audioCtx, bus, now) => {
    playTone(audioCtx, bus, {
      freq: 165,
      endFreq: 136,
      type: 'triangle',
      start: now,
      attack: 0.002,
      decay: 0.072,
      gain: 0.115,
      filterFreq: 620,
    });
    playTone(audioCtx, bus, {
      freq: 145,
      endFreq: 114,
      type: 'triangle',
      start: now + 0.085,
      attack: 0.002,
      decay: 0.082,
      gain: 0.115,
      filterFreq: 560,
    });
  });
}
