/* Stark Pilot · J.A.R.V.I.S. HUD 轻量背景画布
   仅负责视觉绘制，不读接口、不改数据；app.js 通过可选链 SPStark?. 调用。
   严格响应 prefers-reduced-motion：减少动态效果时仅绘制静态 HUD 网格，关闭循环动画。 */
(() => {
  const holder = document.getElementById('stark-scene');
  const canvas = holder?.firstElementChild;
  const ctx = canvas?.getContext('2d');
  if (!holder || !canvas || !ctx) return;

  const reduced = matchMedia('(prefers-reduced-motion: reduce)');
  let theme = document.documentElement.dataset.theme || 'stark-dark';
  let page = document.documentElement.dataset.page || 'home';
  let width = 0;
  let height = 0;
  let rafId = 0;
  let angle = 0;

  function isStark() {
    return theme === 'stark-dark' || theme === 'stark-light';
  }

  function palette() {
    if (theme === 'stark-light') {
      return {
        grid: 'rgba(148, 163, 184, 0.18)',
        gold: 'rgba(176, 131, 18, 0.24)',
        arc: 'rgba(2, 132, 199, 0.24)',
        arcSoft: 'rgba(2, 132, 199, 0.08)',
        crimson: 'rgba(166, 27, 27, 0.14)',
      };
    }
    return {
      grid: 'rgba(56, 189, 248, 0.07)',
      gold: 'rgba(212, 160, 23, 0.20)',
      arc: 'rgba(0, 216, 255, 0.22)',
      arcSoft: 'rgba(0, 216, 255, 0.07)',
      crimson: 'rgba(185, 28, 28, 0.16)',
    };
  }

  function resize() {
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    width = Math.max(320, holder.clientWidth || window.innerWidth);
    height = page === 'home' ? 400 : 210;
    holder.style.height = height + 'px';
    canvas.width = Math.floor(width * dpr);
    canvas.height = Math.floor(height * dpr);
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    draw();
  }

  function draw() {
    ctx.clearRect(0, 0, width, height);
    if (!isStark()) return;
    const p = palette();

    // 1. 细腻战术坐标网格
    const step = 36;
    ctx.strokeStyle = p.grid;
    ctx.lineWidth = 1;
    ctx.beginPath();
    for (let x = (width % step) / 2; x < width; x += step) {
      ctx.moveTo(Math.round(x) + 0.5, 0);
      ctx.lineTo(Math.round(x) + 0.5, height);
    }
    for (let y = 0; y < height; y += step) {
      ctx.moveTo(0, Math.round(y) + 0.5);
      ctx.lineTo(width, Math.round(y) + 0.5);
    }
    ctx.stroke();

    // 2. 右上方舟反应堆 HUD 雷达弧（首页更舒展，其他页收敛为顶栏扫描线）
    const cx = Math.min(width - 140, width * 0.78);
    const cy = page === 'home' ? 168 : 92;
    const outerR = page === 'home' ? 128 : 74;

    const glow = ctx.createRadialGradient(cx, cy, 8, cx, cy, outerR * 1.45);
    glow.addColorStop(0, p.arcSoft);
    glow.addColorStop(0.65, p.crimson);
    glow.addColorStop(1, 'rgba(0, 0, 0, 0)');
    ctx.fillStyle = glow;
    ctx.fillRect(0, 0, width, height);

    ctx.save();
    ctx.translate(cx, cy);

    // 外圈钛金刻度环
    ctx.strokeStyle = p.gold;
    ctx.lineWidth = 1.25;
    ctx.beginPath();
    ctx.arc(0, 0, outerR, 0, Math.PI * 2);
    ctx.stroke();

    for (let i = 0; i < 24; i++) {
      const a = (i * Math.PI) / 12;
      const inner = i % 3 === 0 ? outerR - 10 : outerR - 5;
      ctx.beginPath();
      ctx.moveTo(Math.cos(a) * inner, Math.sin(a) * inner);
      ctx.lineTo(Math.cos(a) * outerR, Math.sin(a) * outerR);
      ctx.stroke();
    }

    // 旋转电光青蓝扫描弧
    ctx.strokeStyle = p.arc;
    ctx.lineWidth = 2;
    ctx.beginPath();
    ctx.arc(0, 0, outerR * 0.76, angle, angle + Math.PI * 0.58);
    ctx.stroke();

    ctx.beginPath();
    ctx.arc(0, 0, outerR * 0.52, -angle * 1.35, -angle * 1.35 + Math.PI * 0.72);
    ctx.stroke();

    // 十字准星
    ctx.strokeStyle = p.grid;
    ctx.lineWidth = 1;
    ctx.beginPath();
    ctx.moveTo(-outerR - 26, 0);
    ctx.lineTo(-outerR * 0.3, 0);
    ctx.moveTo(outerR * 0.3, 0);
    ctx.lineTo(outerR + 26, 0);
    ctx.moveTo(0, -outerR - 18);
    ctx.lineTo(0, -outerR * 0.3);
    ctx.moveTo(0, outerR * 0.3);
    ctx.lineTo(0, outerR + 18);
    ctx.stroke();

    ctx.restore();

    // 3. 顶部左右 HUD 定位角标线
    ctx.strokeStyle = p.gold;
    ctx.lineWidth = 1.5;
    ctx.beginPath();
    ctx.moveTo(20, 38); ctx.lineTo(20, 20); ctx.lineTo(52, 20);
    ctx.moveTo(width - 20, 38); ctx.lineTo(width - 20, 20); ctx.lineTo(width - 52, 20);
    ctx.stroke();
  }

  let lastFrame = 0;
  function tick(now) {
    if (!isStark() || reduced.matches) {
      rafId = 0;
      return;
    }
    if (now - lastFrame > 48) {
      lastFrame = now;
      angle = (angle + 0.012) % (Math.PI * 2);
      draw();
    }
    rafId = requestAnimationFrame(tick);
  }

  function syncLoop() {
    if (rafId) {
      cancelAnimationFrame(rafId);
      rafId = 0;
    }
    draw();
    if (isStark() && !reduced.matches) {
      rafId = requestAnimationFrame(tick);
    }
  }

  window.addEventListener('resize', resize, {passive: true});
  reduced.addEventListener?.('change', syncLoop);
  resize();
  syncLoop();

  globalThis.SPStark = {
    theme(next) {
      theme = next || 'stark-dark';
      syncLoop();
    },
    page(next) {
      page = next || 'home';
      resize();
      syncLoop();
    },
  };
})();
