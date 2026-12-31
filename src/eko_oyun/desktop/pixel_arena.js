/* Eko Oyun — Offline Pixel-Art Sprite, Animation & 8-Bit Web Audio Engine */
(function () {
  "use strict";

  // 16x16 el yapımı piksel karakter şablonları ('.' saydam)
  const SPRITE_TEMPLATES = {
    witcher: {
      palette: {
        H: "#f1f5f9", h: "#cbd5e1", S: "#e2b89b", E: "#facc15",
        A: "#1e293b", a: "#334155", M: "#64748b", B: "#78350f",
        W: "#e2e8f0", G: "#d97706",
      },
      rows: [
        "....HHHHH...W...",
        "...HHHHHHH.W....",
        "..HHhSSShH.W.M..",
        "..HhSESEShW.M...",
        "...hSSSSSh.M....",
        "...hhSSShh.B....",
        "..GAAAAAAAG.....",
        ".AAAaAAAaAAA....",
        ".AAaAAMAaAAA....",
        ".AAaAAAAAaAA....",
        ".B.BBBBBBB.B....",
        "...AA...AA......",
        "...AA...AA......",
        "...aA...Aa......",
        "..BBB...BBB.....",
        "................",
      ],
    },
    fremen: {
      palette: {
        H: "#3b2314", S: "#d4a574", E: "#38bdf8", e: "#0284c7",
        C: "#92623a", c: "#6b4226", A: "#1f2937", a: "#374151",
        T: "#60a5fa", B: "#0f172a",
      },
      rows: [
        "....CCCCC.......",
        "...CHHHHCC......",
        "..CHCSSSCC......",
        "..CCcESECc......",
        "...CSSTSSc......",
        "...CCCCCCc......",
        "..CCAAAAACC.....",
        ".CCCAAaAACCC....",
        ".CC.AAaAA.CC....",
        ".C..AAAAA..C....",
        "....AaAaA.......",
        "...AA...AA......",
        "...AA...AA......",
        "...BB...BB......",
        "..BBB...BBB.....",
        "................",
      ],
    },
    noble: {
      palette: {
        H: "#1f2937", h: "#4b5563", S: "#e2b89b", E: "#0f172a",
        C: "#581c87", c: "#3b0764", G: "#f59e0b", A: "#1e1b4b",
        R: "#be123c", B: "#0f172a",
      },
      rows: [
        "....HHHHH.......",
        "...HHhhhHH......",
        "...HSSSSSH......",
        "...HSE.ESH......",
        "...HSSHSSH......",
        "....SSSSS.......",
        "..CCHCGCHCC.....",
        ".CCCARARACCC....",
        ".CCcAAAAAACC....",
        ".CCcAAAAAcCC....",
        "..CcRRRRRcC.....",
        "...AA...AA......",
        "...AA...AA......",
        "...cA...Ac......",
        "..BBB...BBB.....",
        "................",
      ],
    },
    lannister: {
      palette: {
        H: "#facc15", h: "#ca8a04", S: "#e8be9e", E: "#16a34a",
        R: "#991b1b", r: "#7f1d1d", G: "#f59e0b", g: "#fef08a",
        B: "#451a03",
      },
      rows: [
        "................",
        "....HHHHH.......",
        "...HHhhhHH......",
        "...HSSSSSH......",
        "...HSE.ESH......",
        "...HSSHSSH......",
        "....SSSSS...g...",
        "..GRRRRRRG.GGG..",
        ".RRRGRGRRR..G...",
        ".RRrRRRRrR..G...",
        "..GrRRRRrG......",
        "...rR...Rr......",
        "...rR...Rr......",
        "...BB...BB......",
        "..BBB...BBB.....",
        "................",
      ],
    },
    matrix: {
      palette: {
        H: "#09090b", S: "#e5c29f", E: "#22c55e", G: "#020617",
        C: "#111827", c: "#1f2937", T: "#0f172a", g: "#16a34a",
      },
      rows: [
        "....HHHHH.......",
        "...HHHHHHH......",
        "...HSSSSSH......",
        "...GGGGGGG......",
        "...GGeSeGG......",
        "....SSSSS.......",
        "..CCCCCCCCc.....",
        ".CCCcCCCcCCC....",
        ".CCCcTgTcCCC....",
        ".CCCcCCCcCCC....",
        ".CCCc...cCCC....",
        ".CCC.....CCC....",
        "..CC.....CC.....",
        "..TT.....TT.....",
        ".TTT.....TTT....",
        "................",
      ],
    },
    pirate: {
      palette: {
        H: "#1c1917", h: "#44403c", R: "#dc2626", S: "#d6a47d",
        E: "#0f172a", G: "#f59e0b", W: "#f1f5f9", C: "#78350f",
        B: "#292524",
      },
      rows: [
        "..HHHHHHHHH.....",
        ".HHHhGGGhHHH....",
        "..RRRRRRRRR.....",
        "..HSSSSSSSH.....",
        "..HSE.E.ESH.....",
        "..H.SHSHS.H.....",
        "..H.SSSSS.H.....",
        "..CWWWWWWWC.....",
        ".CCCWWGWWCCC....",
        ".CC.WWWWW.CC....",
        "....BBGBB.......",
        "...CC...CC......",
        "...CC...CC......",
        "...BB...BB......",
        "..BBB...BBB.....",
        "................",
      ],
    },
    detective: {
      palette: {
        H: "#78350f", h: "#92400e", S: "#e8be9e", E: "#0f172a",
        C: "#57534e", c: "#44403c", G: "#f59e0b", L: "#bae6fd",
        B: "#292524",
      },
      rows: [
        "...HHHHHHH......",
        "..HHhhhhhHH.....",
        ".HHHHHHHHHHH....",
        "...SSSSSSS......",
        "...SE.E.ES...GG.",
        "...SSSSSSS..GLLG",
        "....SSSSS...GLLG",
        "..CCCCCCCCC..GG.",
        ".CCCcCCCcCCC.B..",
        ".CCCcCCGcCCC....",
        ".CC.cCCCc.CC....",
        "...CC...CC......",
        "...CC...CC......",
        "...BB...BB......",
        "..BBB...BBB.....",
        "................",
      ],
    },
    assassin: {
      palette: {
        W: "#f8fafc", w: "#cbd5e1", S: "#d6a47d", E: "#0f172a",
        R: "#dc2626", r: "#991b1b", A: "#e2e8f0", B: "#334155",
      },
      rows: [
        ".....WWW........",
        "....WWWWW.......",
        "...WWWwWWW......",
        "..WWSSWSSWW.....",
        "..WwSE.ESwW.....",
        "..WwSSSSSwW.....",
        "..WWWWWWWWW.....",
        ".AAwRRRRRwAA....",
        ".AA.RAAAR.AA....",
        ".AA.AAAAA.AA....",
        "...rRRRRRr......",
        "...WW...WW......",
        "...wW...Ww......",
        "...BB...BB......",
        "..BBB...BBB.....",
        "................",
      ],
    },
    evo: {
      palette: {
        H: "#94a3b8", S: "#d6b89c", E: "#fef08a", A: "#475569",
        a: "#334155", G: "#f59e0b", C: "#cbd5e1", B: "#0f172a",
      },
      rows: [
        "...G.G.G.G......",
        "...GGGGGGG......",
        "...HHHHHHH......",
        "..HHSSSSSHH.....",
        "..HHE.E.EHH.....",
        "...SSSSSSS......",
        "..AAAAAAAAA.....",
        ".AAAaGGGaaAA....",
        ".AA.AAAAA.AA....",
        ".A..aAAAa..A....",
        "....GGGGG.......",
        "...AA...AA......",
        "...AA...AA......",
        "...BB...BB......",
        "..BBB...BBB.....",
        "................",
      ],
    },
    cyber: {
      palette: {
        H: "#0f172a", V: "#a855f7", v: "#38bdf8", A: "#1e293b",
        a: "#334155", S: "#94a3b8", B: "#020617",
      },
      rows: [
        "....HHHHH.......",
        "...HvvvvvH......",
        "..HHSSSSSHH.....",
        "..HVVVVVVVH.....",
        "..HVvVvVvVH.....",
        "...HSSSSSH......",
        "..AAAaAaAAA.....",
        ".AAAaVvVaAAA....",
        ".AA.AAAAA.AA....",
        ".A..aAAAa..A....",
        "....vvvvv.......",
        "...AA...AA......",
        "...AA...AA......",
        "...BB...BB......",
        "..BBB...BBB.....",
        "................",
      ],
    },
  };

  // İkonik karakter atamaları (kişilik/strateji eşleşmesi)
  const PERSONAS = {
    fair_trader: { name: "Geralt of Rivia", universe: "The Witcher", sprite: "witcher", color: "#38bdf8" },
    bayesian_merchant: { name: "Paul Atreides", universe: "Dune", sprite: "fremen", color: "#0ea5e9" },
    shark_bot: { name: "Littlefinger", universe: "Game of Thrones", sprite: "noble", color: "#ef4444" },
    adaptive_grim: { name: "Tyrion Lannister", universe: "Game of Thrones", sprite: "lannister", color: "#f59e0b" },
    tiny_mlp: { name: "Neo", universe: "The Matrix", sprite: "matrix", color: "#22c55e" },
    ucb_trader: { name: "Jack Sparrow", universe: "Karayip Korsanları", sprite: "pirate", color: "#ec4899" },
    q_learner: { name: "Sherlock Holmes", universe: "Sherlock Holmes", sprite: "detective", color: "#06b6d4" },
    custom_momentum_bot: { name: "Ezio Auditore", universe: "Assassin's Creed", sprite: "assassin", color: "#14b8a6" },
  };

  const EVO_GEN_COLORS = ["#92400e", "#06b6d4", "#10b981", "#8b5cf6", "#f59e0b", "#facc15"];

  const AVATAR_META = {
    witcher: { label: "Geralt (Witcher)", color: "#38bdf8" },
    fremen: { label: "Paul Atreides (Dune)", color: "#0ea5e9" },
    matrix: { label: "Neo (Matrix)", color: "#22c55e" },
    pirate: { label: "Jack Sparrow (Korsan)", color: "#ec4899" },
    detective: { label: "Sherlock (Dedektif)", color: "#06b6d4" },
    assassin: { label: "Ezio (Suikastçı)", color: "#14b8a6" },
    noble: { label: "Littlefinger (Entrikacı)", color: "#ef4444" },
    lannister: { label: "Tyrion (Stratejist)", color: "#f59e0b" },
  };

  function resolvePersona(agentId, fallbackName, family, generation, avatarTheme) {
    const id = String(agentId || "");
    if (avatarTheme && SPRITE_TEMPLATES[avatarTheme]) {
      return {
        name: fallbackName || id,
        universe: "Özel Bot",
        sprite: avatarTheme,
        color: (AVATAR_META[avatarTheme] || {}).color || "#14b8a6",
        accentOverride: null,
        showCrown: false,
      };
    }
    if (PERSONAS[id]) {
      return Object.assign({ accentOverride: null, showCrown: false }, PERSONAS[id]);
    }
    if (id.startsWith("evo_g") || family === "evolutionary") {
      const g = Math.max(1, Number(generation) || 1);
      const col = EVO_GEN_COLORS[Math.min(EVO_GEN_COLORS.length - 1, g - 1)];
      return {
        name: fallbackName || `Evrim G${g}`,
        universe: `Evrim Nesil G${g}`,
        sprite: "evo",
        color: col,
        accentOverride: col,
        showCrown: g >= 4,
      };
    }
    if (id.startsWith("neuro_g") || family === "neuro_evolution") {
      const g = Math.max(1, Number(generation) || 1);
      const col = EVO_GEN_COLORS[Math.min(EVO_GEN_COLORS.length - 1, g - 1)];
      return {
        name: fallbackName || `Siber-Ajan G${g}`,
        universe: `Nöro Nesil G${g}`,
        sprite: "cyber",
        color: col,
        accentOverride: col,
        showCrown: g >= 4,
      };
    }
    return {
      name: fallbackName || id,
      universe: "Arena",
      sprite: "witcher",
      color: "#94a3b8",
      accentOverride: null,
      showCrown: false,
    };
  }

  function drawSprite(ctx, spriteKey, x, y, scale, flipX, frame, opts) {
    const tpl = SPRITE_TEMPLATES[spriteKey] || SPRITE_TEMPLATES.witcher;
    const bob = frame % 2 === 1 ? -1 : 0;
    const flashRed = opts && opts.flashRed;
    const accent = opts && opts.accentOverride;
    ctx.save();
    ctx.translate(Math.round(x), Math.round(y + bob));
    if (flipX) {
      ctx.translate(16 * scale, 0);
      ctx.scale(-1, 1);
    }
    for (let r = 0; r < tpl.rows.length; r++) {
      const row = tpl.rows[r];
      for (let c = 0; c < row.length; c++) {
        const ch = row[c];
        if (ch === ".") continue;
        let color = tpl.palette[ch] || "#ffffff";
        if (flashRed) {
          color = "#ef4444";
        } else if (accent && (ch === "G" || ch === "v")) {
          color = accent;
        }
        ctx.fillStyle = color;
        ctx.fillRect(c * scale, r * scale, scale, scale);
      }
    }
    ctx.restore();
  }

  const portraitCache = {};
  function renderPortraitDataUrl(persona, size) {
    const sz = size || 32;
    const key = `${persona.sprite}|${persona.accentOverride || ""}|${sz}`;
    if (portraitCache[key]) return portraitCache[key];
    const c = document.createElement("canvas");
    c.width = sz;
    c.height = sz;
    const ctx = c.getContext("2d");
    ctx.imageSmoothingEnabled = false;
    ctx.fillStyle = "#0b1120";
    ctx.fillRect(0, 0, sz, sz);
    drawSprite(ctx, persona.sprite, 0, 0, sz / 16, false, 0, {
      accentOverride: persona.accentOverride,
    });
    const url = c.toDataURL("image/png");
    portraitCache[key] = url;
    return url;
  }

  function drawItemIcon(ctx, type, x, y, s) {
    ctx.save();
    ctx.translate(Math.round(x), Math.round(y));
    if (type === "coin") {
      ctx.fillStyle = "#f59e0b";
      ctx.fillRect(s, 0, s * 2, s * 4);
      ctx.fillRect(0, s, s * 4, s * 2);
      ctx.fillStyle = "#fef08a";
      ctx.fillRect(s, s, s, s);
    } else if (type === "energy") {
      ctx.fillStyle = "#38bdf8";
      ctx.fillRect(0, 0, s * 4, s * 4);
      ctx.fillStyle = "#e0f2fe";
      ctx.fillRect(s, s, s * 2, s * 2);
    } else {
      ctx.fillStyle = "#10b981";
      ctx.fillRect(0, 0, s * 4, s * 4);
      ctx.fillStyle = "#d1fae5";
      ctx.fillRect(s, 0, s, s * 4);
      ctx.fillRect(0, s * 2, s * 4, s);
    }
    ctx.restore();
  }

  // 8-bit Web Audio Synth (sıfır harici ses dosyası)
  class PixelSFX {
    constructor() {
      this.enabled = true;
      this.ctx = null;
    }
    _ensureCtx() {
      if (!this.enabled) return null;
      const AC = window.AudioContext || window.webkitAudioContext;
      if (!AC) return null;
      if (!this.ctx) {
        try {
          this.ctx = new AC();
        } catch (_e) {
          return null;
        }
      }
      if (this.ctx.state === "suspended") {
        this.ctx.resume().catch(() => {});
      }
      return this.ctx;
    }
    _tone(freq, dur, type, startOffset, vol) {
      const ctx = this._ensureCtx();
      if (!ctx) return;
      const now = ctx.currentTime + (startOffset || 0);
      const osc = ctx.createOscillator();
      const gain = ctx.createGain();
      osc.type = type || "square";
      osc.frequency.setValueAtTime(freq, now);
      gain.gain.setValueAtTime(vol || 0.05, now);
      gain.gain.exponentialRampToValueAtTime(0.001, now + dur);
      osc.connect(gain);
      gain.connect(ctx.destination);
      osc.start(now);
      osc.stop(now + dur);
    }
    playCoop() {
      this._tone(523, 0.07, "triangle", 0, 0.05);
      this._tone(659, 0.1, "triangle", 0.06, 0.05);
    }
    playTrade() {
      this._tone(880, 0.06, "square", 0, 0.035);
      this._tone(1175, 0.09, "square", 0.05, 0.035);
    }
    playDefect() {
      this._tone(220, 0.12, "sawtooth", 0, 0.05);
      this._tone(155, 0.16, "sawtooth", 0.08, 0.045);
    }
    playWar() {
      this._tone(140, 0.14, "sawtooth", 0, 0.06);
      this._tone(110, 0.2, "square", 0.08, 0.05);
    }
    playBluff() {
      this._tone(600, 0.06, "square", 0, 0.04);
      this._tone(420, 0.08, "square", 0.06, 0.04);
      this._tone(680, 0.07, "square", 0.12, 0.035);
    }
    playProduction() {
      this._tone(523, 0.07, "triangle", 0, 0.05);
      this._tone(659, 0.07, "triangle", 0.07, 0.05);
      this._tone(784, 0.07, "triangle", 0.14, 0.05);
      this._tone(1047, 0.16, "triangle", 0.21, 0.06);
    }
  }

  const sfx = new PixelSFX();

  // Canlı 1v1 Pixel-Art Düello Sahnesi (Replay + İnsan vs Bot)
  class DuelCanvasStage {
    constructor(canvasEl) {
      this.canvas = canvasEl;
      this.ctx = canvasEl ? canvasEl.getContext("2d") : null;
      this.W = 320;
      this.H = 110;
      this.scale = 2;
      this.left = resolvePersona("fair_trader", "Geralt");
      this.right = resolvePersona("bayesian_merchant", "Paul Atreides");
      this.nwLeft = 300;
      this.nwRight = 300;
      this.marketEvent = "none";
      this.roundNum = 0;
      this.animTimer = 0;
      this.leftOffset = 0;
      this.rightOffset = 0;
      this.flashLeft = 0;
      this.flashRight = 0;
      this.warBarrier = 0;
      this.particles = [];
      this.floatingTexts = [];
      this.flyingItems = [];
      this.bubbles = [];
      this.rainCols = Array.from({ length: 18 }, (_, i) => ({
        x: i * 18 + 4,
        y: (i * 23) % 100,
        sp: 0.7 + (i % 4) * 0.25,
      }));
      this.tick = 0;
      if (this.ctx) this._loop();
    }

    setFighters(leftPersona, rightPersona, nwLeft, nwRight, marketEvent) {
      this.left = leftPersona;
      this.right = rightPersona;
      if (typeof nwLeft === "number") this.nwLeft = nwLeft;
      if (typeof nwRight === "number") this.nwRight = nwRight;
      this.marketEvent = marketEvent || "none";
    }

    _spawnBurst(x, y, color, count) {
      for (let i = 0; i < count; i++) {
        const ang = (Math.PI * 2 * i) / count + Math.random() * 0.4;
        const spd = 0.6 + Math.random() * 1.6;
        this.particles.push({
          x, y,
          vx: Math.cos(ang) * spd,
          vy: Math.sin(ang) * spd - 0.8,
          color,
          life: 26 + Math.floor(Math.random() * 16),
        });
      }
    }

    triggerRoundAnimation(record, leftPersona, rightPersona, playSound) {
      this.setFighters(leftPersona, rightPersona, record.net_worth_a, record.net_worth_b, record.market_event);
      this.roundNum = record.round_num;
      this.animTimer = 45;
      const sa = record.action_a.stance;
      const sb = record.action_b.stance;

      if (sa === "COOPERATE" && sb === "COOPERATE") {
        this.leftOffset = 14;
        this.rightOffset = -14;
        this._spawnBurst(160, 56, "#10b981", 12);
        this.floatingTexts.push({ x: 160, y: 36, text: "İŞBİRLİĞİ +8", color: "#6ee7b7", life: 55 });
        if (playSound) sfx.playCoop();
      } else if (sa === "DEFECT" && sb === "DEFECT") {
        this.warBarrier = 48;
        this._spawnBurst(160, 58, "#ef4444", 16);
        this.floatingTexts.push({ x: 160, y: 32, text: "SAVAŞ BLOKU!", color: "#fca5a5", life: 60 });
        if (playSound) sfx.playWar();
      } else if (sa === "DEFECT") {
        this.leftOffset = 22;
        this.flashRight = 24;
        this._spawnBurst(236, 56, "#ef4444", 12);
        this.floatingTexts.push({ x: 160, y: 34, text: "İHANET +15!", color: "#fca5a5", life: 58 });
        this.flyingItems.push({ fromX: 230, fromY: 56, toX: 82, toY: 56, t: 0, type: "coin" });
        if (playSound) sfx.playDefect();
      } else {
        this.rightOffset = -22;
        this.flashLeft = 24;
        this._spawnBurst(84, 56, "#ef4444", 12);
        this.floatingTexts.push({ x: 160, y: 34, text: "İHANET +15!", color: "#fca5a5", life: 58 });
        this.flyingItems.push({ fromX: 90, fromY: 56, toX: 236, toY: 56, t: 0, type: "coin" });
        if (playSound) sfx.playDefect();
      }

      if (record.trade_executed) {
        const type = record.round_resource === "energy" ? "energy" : "data";
        this.flyingItems.push({ fromX: 84, fromY: 60, toX: 236, toY: 60, t: 0, type });
        this.flyingItems.push({ fromX: 236, fromY: 46, toX: 84, toY: 46, t: 0, type: "coin" });
        this.floatingTexts.push({
          x: 160, y: 74,
          text: `TAKAS ${record.trade_qty}@${record.clearing_price.toFixed(1)}`,
          color: "#fde68a", life: 60,
        });
        if (playSound) sfx.playTrade();
      }

      if (record.bluff_a) {
        this.bubbles.push({ x: 80, y: 26, text: "! BLÖF !", life: 65 });
        if (playSound) sfx.playBluff();
      }
      if (record.bluff_b) {
        this.bubbles.push({ x: 240, y: 26, text: "! BLÖF !", life: 65 });
        if (playSound) sfx.playBluff();
      }
      if (record.production_bonus_a > 0) {
        this._spawnBurst(76, 52, "#f59e0b", 10);
        this.floatingTexts.push({ x: 76, y: 20, text: `+${record.production_bonus_a.toFixed(0)} ÜRETİM`, color: "#fde047", life: 60 });
        if (playSound) sfx.playProduction();
      }
      if (record.production_bonus_b > 0) {
        this._spawnBurst(244, 52, "#f59e0b", 10);
        this.floatingTexts.push({ x: 244, y: 20, text: `+${record.production_bonus_b.toFixed(0)} ÜRETİM`, color: "#fde047", life: 60 });
        if (playSound) sfx.playProduction();
      }
    }

    _loop() {
      this.tick += 1;
      const ctx = this.ctx;
      if (!ctx) return;
      ctx.save();
      ctx.imageSmoothingEnabled = false;
      ctx.scale(this.scale, this.scale);

      // Arka plan atmosferi (makro şoklara duyarlı)
      let bgTop = "#060d1f";
      let bgBot = "#0f172a";
      if (this.marketEvent === "energy_crisis") {
        bgTop = this.tick % 40 < 20 ? "#2a0b12" : "#1a070c";
        bgBot = "#1e1118";
      } else if (this.marketEvent === "data_boom") {
        bgTop = "#031a12";
        bgBot = "#06211a";
      } else if (this.marketEvent === "tariff_surge") {
        bgTop = "#1f1606";
        bgBot = "#17140d";
      }
      ctx.fillStyle = bgTop;
      ctx.fillRect(0, 0, this.W, 74);
      ctx.fillStyle = bgBot;
      ctx.fillRect(0, 74, this.W, this.H - 74);

      // Veri Patlaması: Matrix kod yağmuru
      if (this.marketEvent === "data_boom") {
        ctx.fillStyle = "rgba(34, 197, 94, 0.35)";
        for (const col of this.rainCols) {
          col.y = (col.y + col.sp) % 74;
          ctx.fillRect(col.x, col.y, 2, 7);
          ctx.fillRect(col.x, (col.y - 10 + 74) % 74, 2, 4);
        }
      } else {
        // Yıldızlar
        ctx.fillStyle = "rgba(226, 232, 240, 0.35)";
        for (let i = 0; i < 16; i++) {
          const sx = (i * 47 + 13) % this.W;
          const sy = (i * 19 + 5) % 44;
          if ((this.tick + i * 7) % 90 > 6) ctx.fillRect(sx, sy, 1, 1);
        }
      }

      // Pazar zemin karoları
      for (let tx = 0; tx < this.W; tx += 16) {
        ctx.fillStyle = (tx / 16) % 2 === 0 ? "#1e293b" : "#162032";
        ctx.fillRect(tx, 76, 16, 18);
        ctx.fillStyle = "#0f172a";
        ctx.fillRect(tx, 94, 16, 16);
      }

      // Orta ticaret masası
      ctx.fillStyle = "#78350f";
      ctx.fillRect(136, 68, 48, 8);
      ctx.fillStyle = "#451a03";
      ctx.fillRect(140, 76, 6, 10);
      ctx.fillRect(174, 76, 6, 10);
      ctx.fillStyle = "#f59e0b";
      ctx.fillRect(156, 65, 8, 3);

      // Meşaleler
      const fCol = this.tick % 16 < 8 ? "#f59e0b" : "#fde047";
      ctx.fillStyle = "#451a03";
      ctx.fillRect(18, 56, 3, 20);
      ctx.fillRect(299, 56, 3, 20);
      ctx.fillStyle = fCol;
      ctx.fillRect(17, 50, 5, 6);
      ctx.fillRect(298, 50, 5, 6);

      // Ofset & sönümleme
      this.leftOffset *= 0.9;
      this.rightOffset *= 0.9;
      if (this.flashLeft > 0) this.flashLeft -= 1;
      if (this.flashRight > 0) this.flashRight -= 1;

      // Karakter sprite'ları (16x16 @ 2x -> 32x32)
      const frame = Math.floor(this.tick / 20) % 2;
      drawSprite(ctx, this.left.sprite, 58 + this.leftOffset, 46, 2, false, frame, {
        flashRed: this.flashLeft % 6 >= 3,
        accentOverride: this.left.accentOverride,
      });
      drawSprite(ctx, this.right.sprite, 230 + this.rightOffset, 46, 2, true, (frame + 1) % 2, {
        flashRed: this.flashRight % 6 >= 3,
        accentOverride: this.right.accentOverride,
      });

      // Savaş bariyeri (D/D)
      if (this.warBarrier > 0) {
        this.warBarrier -= 1;
        ctx.fillStyle = this.tick % 6 < 3 ? "#ef4444" : "#fca5a5";
        ctx.fillRect(158, 22, 4, 54);
      }

      // Uçan eşyalar / altınlar
      this.flyingItems = this.flyingItems.filter((it) => {
        it.t += 0.045;
        if (it.t >= 1) return false;
        const x = it.fromX + (it.toX - it.fromX) * it.t;
        const arc = Math.sin(it.t * Math.PI) * 18;
        const y = it.fromY + (it.toY - it.fromY) * it.t - arc;
        drawItemIcon(ctx, it.type, x, y, 2);
        return true;
      });

      // Parçacıklar
      this.particles = this.particles.filter((p) => {
        p.x += p.vx;
        p.y += p.vy;
        p.vy += 0.06;
        p.life -= 1;
        if (p.life <= 0) return false;
        ctx.fillStyle = p.color;
        ctx.fillRect(Math.round(p.x), Math.round(p.y), 2, 2);
        return true;
      });

      // İsim plakaları ve Net Değer barları
      ctx.font = "bold 7px monospace";
      ctx.textAlign = "left";
      ctx.fillStyle = "#e2e8f0";
      ctx.fillText(this.left.name.slice(0, 18), 8, 92);
      ctx.fillStyle = "#1e293b";
      ctx.fillRect(8, 96, 100, 5);
      ctx.fillStyle = this.left.color;
      ctx.fillRect(8, 96, Math.min(100, Math.max(4, (this.nwLeft / 500) * 100)), 5);
      ctx.fillStyle = "#94a3b8";
      ctx.fillText(`Net:${this.nwLeft.toFixed(0)}`, 8, 107);

      ctx.textAlign = "right";
      ctx.fillStyle = "#e2e8f0";
      ctx.fillText(this.right.name.slice(0, 18), 312, 92);
      ctx.fillStyle = "#1e293b";
      ctx.fillRect(212, 96, 100, 5);
      const rw = Math.min(100, Math.max(4, (this.nwRight / 500) * 100));
      ctx.fillStyle = this.right.color;
      ctx.fillRect(312 - rw, 96, rw, 5);
      ctx.fillStyle = "#94a3b8";
      ctx.fillText(`Net:${this.nwRight.toFixed(0)}`, 312, 107);

      // Blöf konuşma balonları
      this.bubbles = this.bubbles.filter((b) => {
        b.life -= 1;
        if (b.life <= 0) return false;
        ctx.fillStyle = "#ef4444";
        ctx.fillRect(b.x - 22, b.y - 10, 44, 12);
        ctx.fillStyle = "#fff";
        ctx.textAlign = "center";
        ctx.font = "bold 6px monospace";
        ctx.fillText(b.text, b.x, b.y - 2);
        return true;
      });

      // Yüzen metinler
      ctx.textAlign = "center";
      ctx.font = "bold 7px monospace";
      this.floatingTexts = this.floatingTexts.filter((ft) => {
        ft.y -= 0.25;
        ft.life -= 1;
        if (ft.life <= 0) return false;
        ctx.fillStyle = "#020617";
        ctx.fillText(ft.text, ft.x + 1, ft.y + 1);
        ctx.fillStyle = ft.color;
        ctx.fillText(ft.text, ft.x, ft.y);
        return true;
      });

      if (this.marketEvent !== "none") {
        const EV = { energy_crisis: "⚡ ENERJİ KRİZİ", data_boom: "◈ VERİ PATLAMASI", tariff_surge: "⚖ TARİFE ARTIŞI" };
        ctx.textAlign = "center";
        ctx.font = "bold 7px monospace";
        ctx.fillStyle = "#fde68a";
        ctx.fillText(EV[this.marketEvent] || this.marketEvent, 160, 10);
      }

      ctx.restore();
      requestAnimationFrame(() => this._loop());
    }
  }

  // 4'lü Pazar Masası Canlı Sahnesi
  class MarketCanvasStage {
    constructor(canvasEl) {
      this.canvas = canvasEl;
      this.ctx = canvasEl ? canvasEl.getContext("2d") : null;
      this.W = 320;
      this.H = 135;
      this.scale = 2;
      this.seats = [
        { x: 50, y: 18, flip: false },
        { x: 238, y: 18, flip: true },
        { x: 50, y: 78, flip: false },
        { x: 238, y: 78, flip: true },
      ];
      this.players = [];
      this.flyingItems = [];
      this.tick = 0;
      if (this.ctx) this._loop();
    }

    setReplay(replay) {
      if (!replay) return;
      const last = replay.rounds[replay.rounds.length - 1] || {};
      const nws = last.net_worths || {};
      const leaderId = (replay.standings && replay.standings[0]) ? replay.standings[0].agent_id : "";
      this.players = replay.agent_ids.slice(0, 4).map((aid, idx) => ({
        agent_id: aid,
        persona: resolvePersona(aid, replay.agent_names[aid], replay.agent_families[aid], 0, ""),
        nw: nws[aid] || 300,
        isLeader: aid === leaderId,
        seat: this.seats[idx],
      }));
      this.flyingItems = [];
      const fills = (last.fills || []).slice(0, 5);
      fills.forEach((f) => {
        const b = this.players.find((p) => p.agent_id === f.buyer_id);
        const s = this.players.find((p) => p.agent_id === f.seller_id);
        if (b && s) {
          this.flyingItems.push({
            fromX: s.seat.x + 16, fromY: s.seat.y + 16,
            toX: b.seat.x + 16, toY: b.seat.y + 16,
            t: 0, type: last.round_resource === "energy" ? "energy" : "data",
          });
        }
      });
    }

    _loop() {
      this.tick += 1;
      const ctx = this.ctx;
      if (!ctx) return;
      ctx.save();
      ctx.imageSmoothingEnabled = false;
      ctx.scale(this.scale, this.scale);

      ctx.fillStyle = "#081021";
      ctx.fillRect(0, 0, this.W, this.H);

      // Büyük ortak pazar masası
      ctx.fillStyle = "#451a03";
      ctx.fillRect(102, 46, 116, 46);
      ctx.fillStyle = "#78350f";
      ctx.fillRect(106, 50, 108, 38);
      ctx.fillStyle = "#92400e";
      ctx.fillRect(114, 56, 92, 26);
      ctx.textAlign = "center";
      ctx.font = "bold 7px monospace";
      ctx.fillStyle = "#fde68a";
      ctx.fillText("ORTAK EMİR DEFTERİ", 160, 71);

      const frame = Math.floor(this.tick / 22) % 2;
      this.players.forEach((p, idx) => {
        const s = p.seat;
        drawSprite(ctx, p.persona.sprite, s.x, s.y, 2, s.flip, (frame + idx) % 2, {
          accentOverride: p.persona.accentOverride,
        });
        if (p.isLeader) {
          ctx.fillStyle = "#facc15";
          ctx.fillRect(s.x + 10, s.y - 6, 12, 4);
          ctx.fillRect(s.x + 10, s.y - 9, 2, 3);
          ctx.fillRect(s.x + 15, s.y - 10, 2, 4);
          ctx.fillRect(s.x + 20, s.y - 9, 2, 3);
        }
        ctx.font = "bold 6px monospace";
        ctx.fillStyle = "#e2e8f0";
        ctx.fillText(p.persona.name.slice(0, 14), s.x + 16, s.y + 38);
        ctx.fillStyle = p.persona.color;
        ctx.fillText(`Net:${p.nw.toFixed(0)}`, s.x + 16, s.y + 46);
      });

      this.flyingItems.forEach((it) => {
        it.t = (it.t + 0.015) % 1;
        const x = it.fromX + (it.toX - it.fromX) * it.t;
        const y = it.fromY + (it.toY - it.fromY) * it.t - Math.sin(it.t * Math.PI) * 14;
        drawItemIcon(ctx, it.type, x, y, 2);
      });

      ctx.restore();
      requestAnimationFrame(() => this._loop());
    }
  }

  function renderStudioPreview(canvasEl, themeKey, genes) {
    if (!canvasEl) return;
    const ctx = canvasEl.getContext("2d");
    ctx.save();
    ctx.imageSmoothingEnabled = false;
    const W = canvasEl.width;
    const H = canvasEl.height;
    ctx.fillStyle = "#0b1120";
    ctx.fillRect(0, 0, W, H);

    const coop = Number((genes || {}).init_coop_prob ?? 0.5);
    const greed = Number((genes || {}).greed_defect_rate ?? 0.2);
    const aura = coop >= 0.7 && greed <= 0.2 ? "#10b981" : (greed >= 0.45 ? "#ef4444" : "#f59e0b");
    ctx.fillStyle = aura;
    ctx.globalAlpha = 0.22;
    ctx.fillRect(10, 10, W - 20, H - 20);
    ctx.globalAlpha = 1;
    ctx.strokeStyle = aura;
    ctx.lineWidth = 3;
    ctx.strokeRect(4, 4, W - 8, H - 8);

    const scale = Math.max(2, Math.floor((Math.min(W, H) - 16) / 16));
    const ox = Math.floor((W - 16 * scale) / 2);
    const oy = Math.floor((H - 16 * scale) / 2);
    drawSprite(ctx, themeKey || "witcher", ox, oy, scale, false, 0, {});
    ctx.restore();
  }

  window.PixelArena = {
    PERSONAS,
    AVATAR_META,
    SPRITE_TEMPLATES,
    resolvePersona,
    renderPortraitDataUrl,
    DuelCanvasStage,
    MarketCanvasStage,
    renderStudioPreview,
    sfx,
  };
})();
