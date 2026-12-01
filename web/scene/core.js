// Stage: renderer, camera, sky, sun + static shadow map, shared shader patches, quality governor.
// Pure presentation. Nothing here describes the world; sizes come from the bounds passed to fit().
import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';

// ENU (x east, y north, z up) -> three.js (x, y up, -north)
export const w2t = (x, y, z) => new THREE.Vector3(x, z, -y);

// a muted slate sky that sits with the dark panels; the fog takes the horizon colour, so distance fades to it
const SKY_ZENITH = new THREE.Color(0x1e2c3d), SKY_HORIZON = new THREE.Color(0x5d6b76), SKY_HAZE = new THREE.Color(0x7c7a74);

// 07 D269: the backdrop behind their world. Their flat light grey (07 D267) was the largest and brightest thing on a
// dark page and the ground read as a board cut out of it; a dark sky with a little distance haze keeps the eye on the
// swarm. Their ground, grass, trees, site, plates and sun stay as D267 measured them.
const DARK_ZENITH = new THREE.Color(0x0a0e14), DARK_HORIZON = new THREE.Color(0x1a222c), DARK_HAZE = new THREE.Color(0x242e39);

// 07 D267: how much of their light reaches a surface, as fractions of the light and ambient values of their world file
// (Gazebo's own shading keeps some back). Measured on q3f's camera frames: a 0.95 white canopy shows 212, tree shadow on
// grass is 0.19 of the lit grass beside it.
const THEIR_SUN = 0.79, THEIR_AMBIENT = 0.33;

// Uniforms shared by every patched material (terrain + trees): draped data overlays, wind, time.
export const shared = {
  uOvRect: { value: new THREE.Vector4(0, 0, 1, 1) },     // belief grid: x0, y0 (ENU), 1/width, 1/height
  uBelief: { value: null }, uBeliefOn: { value: 1 },
  uKnown: { value: null }, uKnownOn: { value: 0 },
  uTime: { value: 0 }, uWind: { value: new THREE.Vector2(0, 0) },
  uContourStep: { value: 0 }, uContourOn: { value: 1 },
};

/** Patch a MeshLambertMaterial: data overlays for all; contours for terrain; sway + foliage-only tint for trees. */
export function patchMaterial(mat, { contours = false, foliage = false } = {}) {
  mat.onBeforeCompile = (sh) => {
    for (const k of Object.keys(shared)) sh.uniforms[k] = shared[k];
    sh.vertexShader = sh.vertexShader
      .replace('#include <common>', `#include <common>
        uniform vec4 uOvRect; uniform float uTime; uniform vec2 uWind;
        varying vec2 vOvUv; varying float vWorldH;
        ${foliage ? 'attribute float aFoliage;' : ''}`)
      .replace('#include <project_vertex>', `
        ${foliage ? `#ifdef USE_INSTANCING
          // sway grows with height in the tree (position.y is 0 at the root, 1 at the top) and with the
          // twin's wind vector; zero wind = still forest. Offsets are in crown-radius units.
          float swPh = instanceMatrix[3].x * 0.061 + instanceMatrix[3].z * 0.047;
          float swAmt = position.y * position.y * aFoliage;
          vec2 swDir = uWind * (0.030 + 0.018 * sin(uTime * 1.7 + swPh)) + length(uWind) * 0.010 * vec2(sin(uTime * 2.9 + swPh * 1.7), cos(uTime * 2.3 + swPh));
          transformed.x += swDir.x * swAmt; transformed.z -= swDir.y * swAmt;
        #endif` : ''}
        #include <project_vertex>
        vec4 ovW = vec4(transformed, 1.0);
        #ifdef USE_INSTANCING
          ovW = instanceMatrix * ovW;
        #endif
        ovW = modelMatrix * ovW;
        vOvUv = vec2((ovW.x - uOvRect.x) * uOvRect.z, (-ovW.z - uOvRect.y) * uOvRect.w);
        vWorldH = ovW.y;`);
    if (foliage) sh.vertexShader = sh.vertexShader.replace('vColor.xyz *= instanceColor.xyz;', 'vColor.xyz *= mix(vec3(1.0), instanceColor.xyz, aFoliage);');
    sh.fragmentShader = sh.fragmentShader
      .replace('#include <common>', `#include <common>
        uniform sampler2D uBelief; uniform sampler2D uKnown; uniform float uBeliefOn; uniform float uKnownOn;
        uniform float uContourStep; uniform float uContourOn;
        varying vec2 vOvUv; varying float vWorldH;`)
      .replace('#include <opaque_fragment>', `
        ${contours ? `if (uContourStep > 0.0 && uContourOn > 0.5) {
          float cv = vWorldH / uContourStep;
          float minor = 1.0 - smoothstep(0.0, 1.4, abs(fract(cv - 0.5) - 0.5) / max(fwidth(cv), 1e-5));
          float cm = cv / 5.0;
          float major = 1.0 - smoothstep(0.0, 1.8, abs(fract(cm - 0.5) - 0.5) / max(fwidth(cm), 1e-5));
          outgoingLight = mix(outgoingLight, outgoingLight * 0.42, max(minor * 0.42, major * 0.85));
        }` : ''}
        float ovIn = step(0.0, vOvUv.x) * step(vOvUv.x, 1.0) * step(0.0, vOvUv.y) * step(vOvUv.y, 1.0);
        vec4 ovK = texture2D(uKnown, vOvUv); outgoingLight = mix(outgoingLight, ovK.rgb, ovK.a * uKnownOn * ovIn);
        vec4 ovB = texture2D(uBelief, vOvUv); outgoingLight = mix(outgoingLight, ovB.rgb, ovB.a * uBeliefOn * ovIn);
        #include <opaque_fragment>`);
  };
  return mat;
}

export function createStage(canvas, viewportEl) {
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, powerPreference: 'high-performance' });
  renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.toneMappingExposure = 1.0;
  renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFSoftShadowMap; renderer.shadowMap.autoUpdate = false;
  const scene = new THREE.Scene();
  scene.fog = new THREE.FogExp2(SKY_HORIZON.getHex(), 0.0002);
  const camera = new THREE.PerspectiveCamera(46, 1, 2, 30000);
  const controls = new OrbitControls(camera, canvas);
  controls.enableDamping = true; controls.dampingFactor = 0.08; controls.maxPolarAngle = Math.PI * 0.492;
  controls.zoomToCursor = true; controls.screenSpacePanning = false;

  // sky dome: vertical gradient + haze band + sun glow, follows the camera
  const skyU = { uSun: { value: new THREE.Vector3(0, 1, 0) }, uZenith: { value: SKY_ZENITH }, uHorizon: { value: SKY_HORIZON }, uHaze: { value: SKY_HAZE },
    uGlow: { value: 1 } };
  const sky = new THREE.Mesh(new THREE.SphereGeometry(1, 32, 16), new THREE.ShaderMaterial({
    uniforms: skyU, side: THREE.BackSide, depthWrite: false, fog: false,
    vertexShader: 'varying vec3 vDir; void main(){ vDir = normalize(position); vec4 p = modelViewMatrix * vec4(position, 1.0); gl_Position = projectionMatrix * p; gl_Position.z = gl_Position.w; }',
    fragmentShader: `uniform vec3 uSun, uZenith, uHorizon, uHaze; uniform float uGlow; varying vec3 vDir;
      void main(){ vec3 d = normalize(vDir); float h = max(d.y, 0.0);
        vec3 c = mix(uHorizon, uZenith, pow(h, 0.55));
        float s = max(dot(d, normalize(uSun)), 0.0);
        c = mix(c, uHaze, pow(1.0 - h, 6.0) * 0.55);
        c += uGlow * vec3(1.0, 0.86, 0.62) * (pow(s, 420.0) * 1.6 + pow(s, 9.0) * 0.16);
        if (d.y < 0.0) c = mix(uHorizon, uHorizon * 0.82, min(-d.y * 4.0, 1.0));
        gl_FragColor = vec4(c, 1.0);
        #include <tonemapping_fragment>
        #include <colorspace_fragment>
      }`,
  }));
  sky.frustumCulled = false; sky.renderOrder = -10; scene.add(sky);

  const hemi = new THREE.HemisphereLight(0xd6e6ff, 0x55603f, 0.95); scene.add(hemi);
  const sun = new THREE.DirectionalLight(0xfff1dc, 2.6); sun.castShadow = true;
  sun.shadow.bias = -0.0004; sun.shadow.normalBias = 0.6;
  scene.add(sun, sun.target);

  const stage = { renderer, scene, camera, controls, sun, hemi, sky, bounds: null, sunElev: 38, sunAzim: 128, shadows: true,
    quality: { pixelRatio: Math.min(window.devicePixelRatio || 1, 2), fps: 0, frameMs: 0, level: 'high', throttled: false } };

  /** The organisers' sky and light (07 D267; `scene` of init.organiser_look), or null for ours. Call before fit():
   *  no tone mapping (theirs has none) and their white sun, in front of a dark backdrop (07 D269). */
  stage.setLook = (scn) => {
    const was = stage.look; stage.look = scn ?? null;
    skyU.uZenith.value = scn ? DARK_ZENITH : SKY_ZENITH; skyU.uHorizon.value = scn ? DARK_HORIZON : SKY_HORIZON;
    skyU.uHaze.value = scn ? DARK_HAZE : SKY_HAZE; skyU.uGlow.value = scn ? 0 : 1;
    renderer.toneMapping = scn ? THREE.NoToneMapping : THREE.ACESFilmicToneMapping;
    if (!scn) {
      scene.fog.color.copy(SKY_HORIZON); hemi.color.setHex(0xd6e6ff); hemi.groundColor.setHex(0x55603f);
      if (was) { stage.sunElev = 38; stage.sunAzim = 128; }
      return;
    }
    scene.fog.color.copy(DARK_HORIZON);
    hemi.color.setRGB(1, 1, 1); hemi.groundColor.setRGB(1, 1, 1);
    const [x, y, z] = scn.sun_direction;                                 // the way the light travels; the sun is the other way
    stage.sunElev = THREE.MathUtils.radToDeg(Math.atan2(-z, Math.hypot(x, y)));
    stage.sunAzim = (THREE.MathUtils.radToDeg(Math.atan2(-x, -y)) + 360) % 360;
  };

  stage.resize = () => {
    const r = viewportEl.getBoundingClientRect();
    renderer.setPixelRatio(stage.quality.pixelRatio);
    renderer.setSize(Math.max(r.width, 1), Math.max(r.height, 1), false);
    camera.aspect = r.width / Math.max(r.height, 1); camera.updateProjectionMatrix();
  };

  /** Fit sky, fog, shadow frustum and clip planes to the world box {x0,x1,y0,y1,hmin,hmax} (ENU metres). */
  stage.fit = (b) => {
    stage.bounds = b;
    const span = Math.hypot(b.x1 - b.x0, b.y1 - b.y0);
    scene.fog.density = (stage.look ? 0.16 : 0.55) / span;                      // ~40 % haze at one world-diagonal
    sky.scale.setScalar(span * 9); camera.far = span * 20; camera.updateProjectionMatrix();
    controls.maxDistance = span * 2.2; controls.minDistance = 6;
    stage.setSun(stage.sunElev, stage.sunAzim);
  };

  /** Sun from elevation and compass azimuth (degrees; azimuth clockwise from north). Re-renders the shadow map. */
  stage.setSun = (elevDeg, azimDeg) => {
    stage.sunElev = elevDeg; stage.sunAzim = azimDeg;
    const e = THREE.MathUtils.degToRad(elevDeg), a = THREE.MathUtils.degToRad(azimDeg);
    const dir = w2t(Math.sin(a) * Math.cos(e), Math.cos(a) * Math.cos(e), Math.sin(e));     // ENU unit vector
    skyU.uSun.value.copy(dir);
    const warm = 1 - Math.min(Math.max((elevDeg - 8) / 40, 0), 1);                            // low sun = warmer, dimmer
    sun.color.setRGB(1.0, 0.95 - 0.17 * warm, 0.86 - 0.38 * warm);
    sun.intensity = 3.6 - 1.2 * warm; hemi.intensity = 0.95 - 0.25 * warm;
    if (stage.look) {                                                                          // theirs: white, not warmed
      sun.color.setRGB(...stage.look.sun_diffuse); sun.intensity = Math.PI * THEIR_SUN;
      hemi.intensity = Math.PI * THEIR_AMBIENT * stage.look.ambient[0];
    }
    const b = stage.bounds; if (!b) return;
    const c = w2t((b.x0 + b.x1) / 2, (b.y0 + b.y1) / 2, (b.hmin + b.hmax) / 2);
    const R = 0.5 * Math.hypot(b.x1 - b.x0, b.y1 - b.y0, b.hmax - b.hmin);
    sun.target.position.copy(c); sun.position.copy(c).addScaledVector(dir, R * 2.2); sun.target.updateMatrixWorld();
    const sc = sun.shadow.camera; sc.left = -R; sc.right = R; sc.top = R; sc.bottom = -R; sc.near = R * 0.2; sc.far = R * 4.2; sc.updateProjectionMatrix();
    const size = Math.min(renderer.capabilities.maxTextureSize, stage.quality.level === 'low' ? 2048 : 4096);
    if (sun.shadow.mapSize.x !== size) { sun.shadow.mapSize.set(size, size); sun.shadow.map?.dispose(); sun.shadow.map = null; }
    stage.refreshShadows();
  };
  stage.refreshShadows = () => { renderer.shadowMap.needsUpdate = true; };
  stage.setShadows = (on) => { stage.shadows = on; sun.castShadow = on; stage.refreshShadows(); scene.traverse((o) => { if (o.material) [].concat(o.material).forEach((m) => (m.needsUpdate = true)); }); };

  // Quality governor: measures frame time; steps the pixel ratio down if the display cannot hold 30 fps,
  // and back up when there is headroom. Reports what it measured (docs/06 B4.6), never assumes.
  // Gaps over 250 ms are the browser throttling a background or hidden page, not render cost: they are
  // not counted, so quality is never lowered because the tab was in the background.
  let acc = 0, frames = 0, slow = 0, fast = 0, stalled = 0;
  stage.tick = (rawDt, onChange) => {
    sky.position.copy(camera.position);
    const q = stage.quality;
    if (rawDt > 0.25) { stalled += rawDt; if (stalled > 1.5) { q.throttled = true; slow = fast = 0; onChange?.(q); stalled = 0; } return; }
    acc += rawDt; frames++;
    if (acc < 1.5) return;
    const fps = frames / acc; q.fps = fps; q.frameMs = 1000 * acc / frames; q.throttled = false; acc = 0; frames = 0; stalled = 0;
    const maxPr = Math.min(window.devicePixelRatio || 1, 2);
    if (document.hidden) { slow = fast = 0; onChange?.(q); return; }
    slow = fps < 30 ? slow + 1 : 0; fast = fps > 55 ? fast + 1 : 0;
    if (slow >= 2 && q.pixelRatio > 0.75) { q.pixelRatio = Math.max(0.75, q.pixelRatio - 0.25); slow = 0; stage.resize(); }
    else if (fast >= 4 && q.pixelRatio < maxPr) { q.pixelRatio = Math.min(maxPr, q.pixelRatio + 0.25); fast = 0; stage.resize(); }
    q.level = q.pixelRatio >= maxPr ? 'high' : q.pixelRatio >= 1 ? 'medium' : 'low';
    onChange?.(q);
  };
  return stage;
}

/** Deterministic PRNG (mulberry32) for visual variety that is stable per world seed. */
export function rng32(seed) {
  let a = (seed >>> 0) || 1;
  return () => { a = (a + 0x6D2B79F5) >>> 0; let t = a; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
}

export function disposeGroup(g) {
  while (g.children.length) {
    const c = g.children.pop();
    c.traverse?.((o) => { o.geometry?.dispose?.(); if (o.material) [].concat(o.material).forEach((m) => { m.map?.dispose?.(); m.dispose?.(); }); });
  }
}
