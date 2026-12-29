// Sits between the engine and WebGL. The engine sends some twelve thousand calls a frame and most of them set something to what
// it already is. On iPhones and iPads every call travels to another process, so the repeats cost more time than the drawing.
// Calls that change nothing stop here, and nothing waits for an answer in the middle of a frame.
// tools/web/glcheck.js compares the state seen by real draw calls with what the engine asked for.
(() => {
  const proto = HTMLCanvasElement.prototype, open = proto.getContext;
  proto.getContext = function (type, attrs) {
    const g = open.call(this, type, attrs);
    if (g && type === 'webgl2' && !g.ivFast) { g.ivFast = true; if (!/[?&]plaingl\b/.test(location.search)) fast(g); }
    return g;
  };
  function fast(gl) {
    const P = WebGL2RenderingContext.prototype, U = undefined;
    // Apple's graphics layer rewrites the index list of every draw that uses "flat" values unless the first corner of a triangle
    // supplies them. All three corners carry the same value in this game, so either corner will do.
    const pv = gl.getExtension('WEBGL_provoking_vertex'), id = gl.getExtension('WEBGL_debug_renderer_info'); window.IV_GPU = id ? gl.getParameter(id.UNMASKED_RENDERER_WEBGL) : ''; // the first quality level is chosen by it
    if (pv) pv.provokingVertexWEBGL(pv.FIRST_VERTEX_CONVENTION_WEBGL);

    // ---- textures: a unit is selected only when something is really bound to it or uploaded.
    // When the resolution changes the engine makes its new buffers on whichever unit was used last and leaves that unit empty. The sky
    // then misses the light settings that sat there and turns black for a frame. A unit gets back what it held before a texture was made on it.
    const T = new Array(128).fill(U), held = new Array(128).fill(null), made = new Array(128).fill(null), slot = (t) => (t === 3553 ? 0 : t === 35866 ? 1 : t === 32879 ? 2 : 3);
    let unit = 0, want = 0; const { activeTexture, bindTexture, deleteTexture, texParameteri, texParameterf } = P;
    const select = () => { if (unit !== want) { unit = want; activeTexture.call(gl, 33984 + want); } };
    gl.activeTexture = (u) => { want = u - 33984; };
    gl.bindTexture = (t, x) => {
      if (x === U) x = null; const i = want * 4 + slot(t), was = T[i]; if (was === x) return;
      if (x === null) { if (made[i] !== null) { made[i] = null; x = held[i]; } } else if (x.ivSeen) made[i] = null; else { x.ivSeen = true; if (made[i] === null) held[i] = was === U ? null : was; made[i] = x; }
      T[i] = x; select(); bindTexture.call(gl, t, x);
    };
    gl.deleteTexture = (x) => { if (x) for (let i = 0; i < 128; i++) { if (T[i] === x) { T[i] = U; made[i] = null; } if (held[i] === x) held[i] = null; } deleteTexture.call(gl, x); };
    const param = (f, keep) => (t, p, v) => { const x = T[want * 4 + slot(t)]; if (x) { const c = x.ivP || (x.ivP = new Map()); if (keep && c.get(p) === v) return; c.set(p, v); } select(); f.call(gl, t, p, v); };
    gl.texParameteri = param(texParameteri, true); gl.texParameterf = param(texParameterf, true);
    for (const n of ['texImage2D', 'texImage3D', 'texSubImage2D', 'texSubImage3D', 'texStorage2D', 'texStorage3D', 'compressedTexImage2D', 'compressedTexImage3D', 'compressedTexSubImage2D', 'compressedTexSubImage3D', 'copyTexImage2D', 'copyTexSubImage2D', 'copyTexSubImage3D', 'generateMipmap', 'getTexParameter']) {
      const f = P[n]; gl[n] = (...a) => { select(); return f.apply(gl, a); };
    }

    // ---- vertex arrays and buffers
    const layout = () => ({ eb: U, on: new Array(16).fill(U), at: new Array(16).fill(U), dv: new Array(16).fill(U) });
    const plain = layout(), gen = new Map(), ubo = []; let vao = null, A = plain, ab = {};
    const { bindVertexArray, deleteVertexArray, bindBuffer, bindBufferBase, bindBufferRange, deleteBuffer, enableVertexAttribArray, disableVertexAttribArray, vertexAttribPointer, vertexAttribIPointer, vertexAttribDivisor } = P;
    gl.bindVertexArray = (v) => { if (v === U) v = null; if (vao === v) return; vao = v; A = v ? v.ivA || (v.ivA = layout()) : plain; bindVertexArray.call(gl, v); };
    gl.deleteVertexArray = (v) => { if (v && vao === v) { vao = null; A = plain; } deleteVertexArray.call(gl, v); };
    gl.bindBuffer = (t, b) => {
      if (b === U) b = null;
      if (t === 34962) { if (ab === b) return; ab = b; } else if (t === 34963) { if (A.eb === b) return; A.eb = b; } else if (t !== 35982) { if (gen.get(t) === b) return; gen.set(t, b); }
      bindBuffer.call(gl, t, b);
    };
    gl.bindBufferBase = (t, i, b) => { if (b === U) b = null; if (t === 35345) { if (ubo[i] === b) return gl.bindBuffer(t, b); ubo[i] = b; gen.set(t, b); } bindBufferBase.call(gl, t, i, b); };
    gl.bindBufferRange = (t, i, b, o, s) => { if (t === 35345) { ubo[i] = U; gen.set(t, b === U ? null : b); } bindBufferRange.call(gl, t, i, b, o, s); };
    gl.deleteBuffer = (b) => {
      if (b) { if (ab === b) ab = {}; if (A.eb === b) A.eb = U; for (const [k, v] of gen) if (v === b) gen.delete(k); for (let i = 0; i < ubo.length; i++) if (ubo[i] === b) ubo[i] = U; for (let i = 0; i < A.at.length; i++) if (A.at[i] !== U && A.at[i].b === b) A.at[i] = U; }
      deleteBuffer.call(gl, b);
    };
    gl.enableVertexAttribArray = (i) => { if (A.on[i] === true) return; A.on[i] = true; enableVertexAttribArray.call(gl, i); };
    gl.disableVertexAttribArray = (i) => { if (A.on[i] === false) return; A.on[i] = false; disableVertexAttribArray.call(gl, i); };
    gl.vertexAttribDivisor = (i, d) => { if (A.dv[i] === d) return; A.dv[i] = d; vertexAttribDivisor.call(gl, i, d); };
    const known = (i, s, t, n, st, o) => { // n: normalised or not, 2 for whole numbers
      const k = A.at[i]; if (k === U) { A.at[i] = { b: ab, s, t, n, st, o }; return false; }
      if (k.b === ab && k.o === o && k.st === st && k.s === s && k.t === t && k.n === n) return true;
      k.b = ab; k.s = s; k.t = t; k.n = n; k.st = st; k.o = o; return false;
    };
    gl.vertexAttribPointer = (i, s, t, n, st, o) => { if (!known(i, s, t, n ? 1 : 0, st, o)) vertexAttribPointer.call(gl, i, s, t, n, st, o); };
    gl.vertexAttribIPointer = (i, s, t, st, o) => { if (!known(i, s, t, 2, st, o)) vertexAttribIPointer.call(gl, i, s, t, st, o); };

    // ---- programs: every uniform remembers its last value. elements of arrays can be written through more than one handle, those always pass
    let prog = U; const { useProgram, linkProgram, getUniformLocation } = P;
    gl.useProgram = (p) => { if (p === U) p = null; if (prog === p) return; prog = p; useProgram.call(gl, p); };
    gl.linkProgram = (p) => { if (prog === p) prog = U; linkProgram.call(gl, p); };
    gl.getUniformLocation = (p, n) => { const l = getUniformLocation.call(gl, p, n); if (l && n.endsWith(']')) l.ivPass = true; return l; };
    for (const n of ['uniform1f', 'uniform1i', 'uniform1ui']) { const f = P[n]; gl[n] = (l, x) => { if (!l) return; if (l.iv === x && !l.ivPass) return; l.iv = x; f.call(gl, l, x); }; }
    for (const n of ['uniform2f', 'uniform3f', 'uniform4f', 'uniform2i', 'uniform3i', 'uniform4i']) { const f = P[n]; gl[n] = (l, x, y, z, w) => { if (!l) return; const v = l.iv; if (v && !l.ivPass && v[0] === x && v[1] === y && v[2] === z && v[3] === w) return; l.iv = [x, y, z, w]; f.call(gl, l, x, y, z, w); }; }
    const stays = (l, h, o, size) => {
      let v = l.iv; if (!v) { v = l.iv = new Array(size); for (let i = 0; i < size; i++) v[i] = h[o + i]; return false; }
      let i = 0; while (i < size && v[i] === h[o + i]) i++;
      if (i === size) return true; for (; i < size; i++) v[i] = h[o + i]; return false;
    };
    for (const [n, size] of [['uniform1fv', 1], ['uniform2fv', 2], ['uniform3fv', 3], ['uniform4fv', 4], ['uniform1iv', 1], ['uniform2iv', 2], ['uniform3iv', 3], ['uniform4iv', 4], ['uniform1uiv', 1], ['uniform2uiv', 2], ['uniform3uiv', 3], ['uniform4uiv', 4]]) {
      const f = P[n]; gl[n] = (l, h, o, c) => { if (!l) return; if (c !== size || l.ivPass) { l.iv = U; return f.call(gl, l, h, o, c); } if (!stays(l, h, o, size)) f.call(gl, l, h, o, c); };
    }
    for (const [n, size] of [['uniformMatrix2fv', 4], ['uniformMatrix3fv', 9], ['uniformMatrix4fv', 16]]) {
      const f = P[n]; gl[n] = (l, t, h, o, c) => { if (!l) return; if (c !== size || t || l.ivPass) { l.iv = U; return f.call(gl, l, t, h, o, c); } if (!stays(l, h, o, size)) f.call(gl, l, t, h, o, c); };
    }

    // ---- switches
    const caps = new Map(), { enable, disable, getParameter, bindFramebuffer, deleteFramebuffer } = P;
    gl.enable = (c) => { if (caps.get(c) === true) return; caps.set(c, true); enable.call(gl, c); };
    gl.disable = (c) => { if (caps.get(c) === false) return; caps.set(c, false); disable.call(gl, c); };
    for (const n of ['depthMask', 'depthFunc', 'cullFace', 'frontFace', 'blendFuncSeparate', 'blendEquationSeparate', 'colorMask', 'viewport', 'scissor', 'polygonOffset', 'lineWidth', 'blendColor', 'clearColor', 'clearDepth', 'clearStencil']) {
      const f = P[n]; let a = U, b = U, c = U, d = U; gl[n] = (x, y, z, w) => { if (a === x && b === y && c === z && d === w) return; a = x; b = y; c = z; d = w; f.call(gl, x, y, z, w); };
    }
    gl.blendFunc = (s, d) => gl.blendFuncSeparate(s, d, s, d); gl.blendEquation = (m) => gl.blendEquationSeparate(m, m);
    let draw = U, read = U;
    gl.bindFramebuffer = (t, f) => {
      if (f === U) f = null;
      if (t === 36160) { if (draw === f && read === f) return; draw = read = f; } else if (t === 36009) { if (draw === f) return; draw = f; } else { if (read === f) return; read = f; }
      bindFramebuffer.call(gl, t, f);
    };
    gl.deleteFramebuffer = (f) => { if (f) { if (draw === f) draw = U; if (read === f) read = U; } deleteFramebuffer.call(gl, f); };

    // ---- questions: answered from here where possible, each real one makes the page wait for everything sent before it
    gl.getParameter = (p) => { if (p === 3089 && caps.has(p)) return caps.get(p); if (p === 36006 && draw !== U) return draw; select(); return getParameter.call(gl, p); };
    gl.fenceSync = () => ({}); gl.deleteSync = () => {}; gl.waitSync = () => {}; gl.isSync = () => true; gl.clientWaitSync = () => 37146; gl.getSyncParameter = (s, p) => (p === 37140 ? 37145 : p === 37138 ? 37142 : p === 37139 ? 37143 : 0);
  }
})();
