(() => {
  const VERT_SRC = `#version 300 es
  in vec2 a_pos;
  out vec2 v_uv;
  void main() {
    v_uv = a_pos * 0.5 + 0.5;
    v_uv.y = 1.0 - v_uv.y;
    gl_Position = vec4(a_pos, 0.0, 1.0);
  }`;

  const FRAG_SRC = `#version 300 es
  precision highp float;

  in vec2 v_uv;
  out vec4 outColor;

  uniform sampler2D u_art;
  uniform sampler2D u_mask;
  uniform sampler2D u_video;

  uniform float u_time;
  uniform float u_phase;
  uniform vec2 u_tilt;
  uniform vec3 u_accent;
  uniform float u_glow;
  uniform float u_breeze;
  uniform float u_parallax;
  uniform float u_dust;
  uniform float u_hasVideo;
  uniform float u_videoRatio; // videoHeight / videoWidth

  const float ART_HEIGHT_FRAC = 0.8925; // 896x1200 scaled width-fit onto 800x1200 (1071/1200)
  const vec3 COSMOS = vec3(11.0 / 255.0, 13.0 / 255.0, 20.0 / 255.0);

  float hash12(vec2 p) {
    vec3 p3 = fract(vec3(p.xyx) * 0.1031);
    p3 += dot(p3, p3.yzx + 33.33);
    return fract((p3.x + p3.y) * p3.z);
  }

  float starPlane(vec2 uv, float scale, float density, float t) {
    vec2 g = uv * scale;
    vec2 id = floor(g);
    vec2 gv = fract(g) - 0.5;
    float r = hash12(id);
    if (r < density) return 0.0;
    vec2 offset = vec2(hash12(id + 13.7), hash12(id + 29.3)) - 0.5;
    float d = length(gv - offset * 0.58);
    float twinkle = 0.55 + 0.45 * sin(t * (1.2 + r * 2.2) + r * 40.0);
    float core = smoothstep(0.11, 0.01, d);
    return core * twinkle;
  }

  vec3 sampleForeground(vec2 uv) {
    if (uv.y >= ART_HEIGHT_FRAC) return COSMOS;
    vec2 aUv = vec2(uv.x, clamp(uv.y / ART_HEIGHT_FRAC, 0.001, 0.999));
    vec3 texRgb = texture(u_art, aUv).rgb;
    if (u_hasVideo > 0.5) {
      // Flow 9:16 exports place the 3:4 art frame at y = 60/1600 .. 1265/1600
      vec2 vUv = aUv;
      if (u_videoRatio > 1.55) {
        vUv.y = (60.0 + aUv.y * 1205.0) / 1600.0;
      }
      vec3 vidRgb = texture(u_video, clamp(vUv, vec2(0.001), vec2(0.999))).rgb;
      texRgb = mix(texRgb, vidRgb, 0.92);
    }
    return texRgb;
  }

  void main() {
    vec2 cardUv = v_uv;
    float bottomFade = smoothstep(0.79, 0.915, cardUv.y);

    // 1. 2.5D 深空背景视差 + 避免前景残影重影
    vec2 bgUv = clamp(cardUv - u_tilt * (0.015 * u_parallax), vec2(0.001), vec2(0.999));
    float bgMask = bgUv.y < ART_HEIGHT_FRAC
      ? texture(u_mask, vec2(bgUv.x, bgUv.y / ART_HEIGHT_FRAC)).r
      : 0.0;
    vec3 rawBg = bgUv.y < ART_HEIGHT_FRAC
      ? texture(u_art, vec2(bgUv.x, clamp(bgUv.y / ART_HEIGHT_FRAC, 0.001, 0.999))).rgb
      : COSMOS;
    vec3 deepCosmos = mix(rawBg, COSMOS, smoothstep(0.06, 0.40, bgMask));

    // 两层程序化微星，制造宇宙纵深感
    float s1 = starPlane(cardUv - u_tilt * (0.011 * u_parallax), 22.0, 0.87, u_time + u_phase);
    float s2 = starPlane(cardUv - u_tilt * (0.022 * u_parallax), 36.0, 0.91, u_time * 1.15 + 3.1);
    deepCosmos += mix(u_accent, vec3(0.95, 0.96, 1.0), 0.6) * (s1 * 0.45 + s2 * 0.35) * (1.0 - bottomFade);

    // 2. 前景人物层视差与零重力安全微风（脸部 m.b == 0 严格锁定）
    vec2 fgBaseUv = clamp(cardUv + u_tilt * (0.021 * u_parallax), vec2(0.001), vec2(0.999));
    vec4 maskVal = fgBaseUv.y < ART_HEIGHT_FRAC
      ? texture(u_mask, vec2(fgBaseUv.x, fgBaseUv.y / ART_HEIGHT_FRAC))
      : vec4(0.0);

    float w1 = sin(fgBaseUv.y * 12.5 - u_time * 1.9 + u_phase);
    float w2 = sin(fgBaseUv.y * 23.0 + fgBaseUv.x * 8.5 + u_time * 2.7 + u_phase * 0.7);
    vec2 breeze = vec2(
      w1 * 0.0052 + w2 * 0.0020,
      cos(fgBaseUv.x * 10.5 + u_time * 1.55 + u_phase) * 0.0024
    ) * maskVal.b * u_breeze;

    vec2 fgSampleUv = clamp(fgBaseUv + breeze, vec2(0.001), vec2(0.999));
    vec4 shiftedMask = fgSampleUv.y < ART_HEIGHT_FRAC
      ? texture(u_mask, vec2(fgSampleUv.x, fgSampleUv.y / ART_HEIGHT_FRAC))
      : vec4(0.0);
    vec3 fgCol = sampleForeground(fgSampleUv);

    float fgAlpha = max(maskVal.r, shiftedMask.r) * (1.0 - bottomFade);
    vec3 col = mix(deepCosmos, fgCol, smoothstep(0.02, 0.72, fgAlpha));

    // 3. 星座连线脉冲波 (< 0.4Hz，符合无障碍闪烁规范)
    float diag = fgSampleUv.x * 2.8 - fgSampleUv.y * 4.2;
    float wave = 0.5 + 0.5 * sin(diag * 3.14159 + u_time * 2.1 + u_phase);
    float waveGlow = pow(wave, 2.3) * shiftedMask.g * u_glow * (1.0 - bottomFade);
    vec3 glowTint = mix(u_accent, vec3(0.98, 0.90, 0.70), 0.38);
    col += glowTint * (waveGlow * 0.62);

    // 4. 指针响应式斜掠星箔反光
    float foilAxis = (fgSampleUv.x - 0.5 - u_tilt.x * 0.45) * 1.85 + (fgSampleUv.y - 0.44 - u_tilt.y * 0.30) * 1.05;
    float foilBand = exp(-foilAxis * foilAxis * 16.0);
    float foilMask = smoothstep(0.15, 0.85, fgAlpha) * (1.0 - bottomFade);
    col += mix(u_accent, vec3(0.96, 0.86, 0.62), 0.52) * foilBand * foilMask * (0.14 + 0.12 * u_glow);

    // 5. 膝下星尘消散带上升光粒 (28 颗独立周期粒子)
    float particleAccum = 0.0;
    vec3 particleColor = vec3(0.0);
    if (u_dust > 0.02) {
      for (int i = 0; i < 26; i++) {
        float fi = float(i);
        float rx = hash12(vec2(fi + 1.0, 17.3 + u_phase));
        float ry = hash12(vec2(fi + 5.0, 41.9 + u_phase));
        float spd = 0.16 + 0.16 * hash12(vec2(fi, 93.1));
        float life = fract(u_time * spd + hash12(vec2(fi, 7.7)));

        float px = mix(0.20, 0.80, rx) + sin(u_time * 1.4 + fi * 1.3) * 0.022 * u_breeze;
        float py = mix(0.56, 0.83, ry) - life * 0.23;
        float d = length((cardUv - vec2(px, py)) * vec2(1.0, 1.5));
        float size = mix(0.005, 0.011, hash12(vec2(fi, 61.1)));
        float spark = smoothstep(size, size * 0.12, d) * sin(life * 3.14159);

        vec3 pTint = mod(fi, 2.0) < 0.5 ? u_accent : vec3(0.98, 0.88, 0.62);
        particleColor += pTint * spark * (0.85 * u_dust);
        particleAccum += spark;
      }
    }
    col += particleColor * (1.0 - smoothstep(0.84, 0.93, cardUv.y));

    // 底端 10% 保证纯黑星夜铭牌衬底
    col = mix(col, COSMOS, smoothstep(0.84, 0.93, cardUv.y));

    outColor = vec4(clamp(col, 0.0, 1.0), 1.0);
  }`;

  function compileShader(gl, type, src) {
    const sh = gl.createShader(type);
    gl.shaderSource(sh, src);
    gl.compileShader(sh);
    if (!gl.getShaderParameter(sh, gl.COMPILE_STATUS)) {
      throw new Error(gl.getShaderInfoLog(sh) || "Shader compile error");
    }
    return sh;
  }

  function createProgram(gl, vsSrc, fsSrc) {
    const prog = gl.createProgram();
    gl.attachShader(prog, compileShader(gl, gl.VERTEX_SHADER, vsSrc));
    gl.attachShader(prog, compileShader(gl, gl.FRAGMENT_SHADER, fsSrc));
    gl.linkProgram(prog);
    if (!gl.getProgramParameter(prog, gl.LINK_STATUS)) {
      throw new Error(gl.getProgramInfoLog(prog) || "Program link error");
    }
    return prog;
  }

  function createPlaceholderTex(gl) {
    const tex = gl.createTexture();
    gl.bindTexture(gl.TEXTURE_2D, tex);
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, 1, 1, 0, gl.RGBA, gl.UNSIGNED_BYTE, new Uint8Array([11, 13, 20, 255]));
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
    return tex;
  }

  class AstralCardRenderer {
    constructor(canvas, cardDef) {
      this.canvas = canvas;
      this.cardDef = cardDef;
      this.gl = canvas.getContext("webgl2", { antialias: false, alpha: false, preserveDrawingBuffer: true });
      if (!this.gl) {
        throw new Error("WebGL2 不可用");
      }
      const gl = this.gl;
      this.program = createProgram(gl, VERT_SRC, FRAG_SRC);
      gl.useProgram(this.program);

      const vao = gl.createVertexArray();
      gl.bindVertexArray(vao);
      const buf = gl.createBuffer();
      gl.bindBuffer(gl.ARRAY_BUFFER, buf);
      gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 1, -1, -1, 1, -1, 1, 1, -1, 1, 1]), gl.STATIC_DRAW);
      const loc = gl.getAttribLocation(this.program, "a_pos");
      gl.enableVertexAttribArray(loc);
      gl.vertexAttribPointer(loc, 2, gl.FLOAT, false, 0, 0);
      this.vao = vao;

      this.texArt = createPlaceholderTex(gl);
      this.texMask = createPlaceholderTex(gl);
      this.texVideo = createPlaceholderTex(gl);

      this.uniforms = {
        u_art: gl.getUniformLocation(this.program, "u_art"),
        u_mask: gl.getUniformLocation(this.program, "u_mask"),
        u_video: gl.getUniformLocation(this.program, "u_video"),
        u_time: gl.getUniformLocation(this.program, "u_time"),
        u_phase: gl.getUniformLocation(this.program, "u_phase"),
        u_tilt: gl.getUniformLocation(this.program, "u_tilt"),
        u_accent: gl.getUniformLocation(this.program, "u_accent"),
        u_glow: gl.getUniformLocation(this.program, "u_glow"),
        u_breeze: gl.getUniformLocation(this.program, "u_breeze"),
        u_parallax: gl.getUniformLocation(this.program, "u_parallax"),
        u_dust: gl.getUniformLocation(this.program, "u_dust"),
        u_hasVideo: gl.getUniformLocation(this.program, "u_hasVideo"),
        u_videoRatio: gl.getUniformLocation(this.program, "u_videoRatio"),
      };

      this.videoEl = null;
      this.hasReadyTextures = false;
      this.loadCardAssets(cardDef);
    }

    loadCardAssets(cardDef) {
      this.cardDef = cardDef;
      const gl = this.gl;
      const loadImg = (src, tex) =>
        new Promise((resolve, reject) => {
          const im = new Image();
          im.onload = () => {
            gl.bindTexture(gl.TEXTURE_2D, tex);
            gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, im);
            resolve();
          };
          im.onerror = reject;
          im.src = src;
        });
      return Promise.all([
        loadImg(cardDef.artUrl, this.texArt),
        loadImg(cardDef.maskUrl, this.texMask),
      ]).then(() => {
        this.hasReadyTextures = true;
      });
    }

    setVideoElement(videoEl) {
      this.videoEl = videoEl;
    }

    render({ timeSec, tiltX, tiltY, params, useVideo }) {
      const gl = this.gl;
      gl.viewport(0, 0, this.canvas.width, this.canvas.height);
      gl.useProgram(this.program);
      gl.bindVertexArray(this.vao);

      gl.activeTexture(gl.TEXTURE0);
      gl.bindTexture(gl.TEXTURE_2D, this.texArt);
      gl.uniform1i(this.uniforms.u_art, 0);

      gl.activeTexture(gl.TEXTURE1);
      gl.bindTexture(gl.TEXTURE_2D, this.texMask);
      gl.uniform1i(this.uniforms.u_mask, 1);

      let videoActive = 0.0;
      let videoRatio = 0.75;
      if (useVideo && this.videoEl && this.videoEl.readyState >= 2) {
        gl.activeTexture(gl.TEXTURE2);
        gl.bindTexture(gl.TEXTURE_2D, this.texVideo);
        gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, this.videoEl);
        gl.uniform1i(this.uniforms.u_video, 2);
        videoActive = 1.0;
        videoRatio = this.videoEl.videoHeight / Math.max(1, this.videoEl.videoWidth);
      }

      const [r, g, b] = this.cardDef.accentRgb;
      gl.uniform1f(this.uniforms.u_time, timeSec);
      gl.uniform1f(this.uniforms.u_phase, this.cardDef.phase);
      gl.uniform2f(this.uniforms.u_tilt, tiltX, tiltY);
      gl.uniform3f(this.uniforms.u_accent, r / 255, g / 255, b / 255);
      gl.uniform1f(this.uniforms.u_glow, params.glow);
      gl.uniform1f(this.uniforms.u_breeze, params.breeze);
      gl.uniform1f(this.uniforms.u_parallax, params.parallax);
      gl.uniform1f(this.uniforms.u_dust, params.dust);
      gl.uniform1f(this.uniforms.u_hasVideo, videoActive);
      gl.uniform1f(this.uniforms.u_videoRatio, videoRatio);

      gl.drawArrays(gl.TRIANGLES, 0, 6);
    }
  }

  window.AstralCardRenderer = AstralCardRenderer;
})();
