/* Stark Pilot · HUD 取页面实际边界，点阵交互沿用已有按钮和提示。 */
(() => {
  const root = document.documentElement;
  const holder = document.getElementById('stark-scene');
  const canvas = holder?.firstElementChild;
  const ctx = canvas?.getContext('2d');
  const bar = document.querySelector('.topbar-row');
  const hero = document.querySelector('.home-hero-copy');
  const actions = hero?.querySelector('.home-actions');
  const agents = document.getElementById('home-agents-sec');
  const main = document.querySelector('.page');
  if (!ctx || !bar || !hero || !actions || !agents || !main) return;

  const reduced = matchMedia('(prefers-reduced-motion: reduce)');
  let theme = root.dataset.theme || 'stark-dark';
  let page = root.dataset.page || 'home';
  let frame = 0;
  let visible = true;

  // 导航用同一副面甲。整幅图是本地绘制的静态装甲，灯带独立于头盔和胸板。
  const mark = document.querySelector('.brand-mark-stark');
  const suit = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
  suit.setAttribute('viewBox', '0 0 460 400');
  suit.setAttribute('class', 'stark-suit');
  suit.setAttribute('focusable', 'false');
  suit.setAttribute('aria-hidden', 'true');
  suit.innerHTML = `
    <defs>
      <linearGradient id="stark-ruby" x1=".16" y1=".9" x2=".83" y2="0">
        <stop stop-color="#260910"/><stop offset=".36" stop-color="#7f0d19"/>
        <stop offset=".67" stop-color="#c32329"/><stop offset=".85" stop-color="#f15a50"/>
        <stop offset="1" stop-color="#ffdbbc"/>
      </linearGradient>
      <linearGradient id="stark-crimson" x1=".1" y1="1" x2=".76" y2=".02">
        <stop stop-color="#220812"/><stop offset=".55" stop-color="#5e0e19"/>
        <stop offset=".79" stop-color="#921724"/><stop offset="1" stop-color="#e53b37"/>
      </linearGradient>
      <linearGradient id="stark-trim" x1="0" y1=".93" x2=".85" y2=".08">
        <stop stop-color="#352622"/><stop offset=".3" stop-color="#92662d"/>
        <stop offset=".64" stop-color="#f4c673"/><stop offset=".92" stop-color="#fff0b6"/>
        <stop offset="1" stop-color="#d78b4d"/>
      </linearGradient>
      <linearGradient id="stark-brow" x1=".28" y1=".93" x2=".58" y2=".03">
        <stop stop-color="#674522"/><stop offset=".4" stop-color="#b27b34"/>
        <stop offset=".61" stop-color="#e5b95f"/><stop offset=".86" stop-color="#fff2b7"/>
        <stop offset="1" stop-color="#c18442"/>
      </linearGradient>
      <linearGradient id="stark-gold" x1=".02" x2="1" y1=".49" y2=".55">
        <stop stop-color="#aa7236"/><stop offset=".28" stop-color="#674425"/>
        <stop offset=".44" stop-color="#71512e"/><stop offset=".52" stop-color="#936733"/>
        <stop offset=".77" stop-color="#d5a058"/><stop offset=".93" stop-color="#ffe4a0"/>
        <stop offset="1" stop-color="#a85b28"/>
      </linearGradient>
      <linearGradient id="stark-steel" x1=".16" x2=".88" y1=".78" y2=".27">
        <stop stop-color="#0b101a"/><stop offset=".46" stop-color="#333c47"/>
        <stop offset=".65" stop-color="#687384"/><stop offset=".73" stop-color="#232c35"/>
        <stop offset=".93" stop-color="#0c1018"/><stop offset="1" stop-color="#81939b"/>
      </linearGradient>
      <radialGradient id="stark-ice">
        <stop stop-color="white"/><stop offset=".64" stop-color="#edffff"/>
        <stop offset=".87" stop-color="#93f1ff"/><stop offset="1" stop-color="#22b9e8"/>
      </radialGradient>
      <radialGradient id="stark-reflect">
        <stop stop-color="#84f4ff" stop-opacity=".68"/>
        <stop offset="1" stop-color="#3573e2" stop-opacity="0"/>
      </radialGradient>
      <linearGradient id="stark-fade" x2="0" y2="1">
        <stop offset=".856" stop-color="white"/><stop offset="1" stop-color="white" stop-opacity="0"/>
      </linearGradient>
      <mask id="stark-crop"><rect width="460" height="400" fill="url(#stark-fade)"/></mask>
      <symbol id="stark-visor" viewBox="128 0 150 205">
        <path fill="#1e0e17" d="M132 90Q125 4 197 3Q280 2 272 98L265 118L260 148L222 187L201 202L155 200L142 178L136 144Z"/>
        <path fill="url(#stark-ruby)" d="M133 90Q128 4 199 5Q277 7 270 96L262 114L226 117L189 95Z"/>
        <path fill="#7d0f1b" d="M143 34Q153 17 168 13L202 31L214 39L172 91Z"/>
        <path fill="url(#stark-ruby)" d="M146 30Q170 1 211 7L222 22L171 77Z"/>
        <path fill="#ffb8a5" opacity=".55" d="M151 26Q173 4 207 8L223 14L198 11Z"/>
        <path fill="url(#stark-crimson)" d="M152 30L171 74L209 34L171 58Z"/>
        <path fill="#5a131d" d="M237 22Q265 50 251 89L265 101L270 93Q271 45 237 22Z"/>
        <path fill="url(#stark-ruby)" d="M237 23Q264 43 268 78L257 91L252 83Q257 51 237 23Z"/>
        <path fill="none" stroke="#ffcfb7" stroke-width="2" d="M191 6Q256 3 270 68"/>
        <path fill="#3a0b15" d="M225 29L234 27Q256 40 250 73L229 94L222 94Z"/>
        <path fill="url(#stark-crimson)" d="M226 31L234 29Q251 45 249 69L229 90Z"/>
        <path fill="url(#stark-ruby)" d="M227 31Q242 40 247 68L227 89Z"/>
        <path fill="#28131a" d="M135 91Q128 61 145 27L170 75L200 36L227 27L229 94L218 114L209 159L193 173L151 174L139 154Z"/>
        <path fill="url(#stark-brow)" d="M135 88Q131 54 145 31L170 80L202 38L224 30L226 90L185 106L169 108L138 98Z"/>
        <path fill="#fff8d7" opacity=".78" d="M170 80L202 38L224 30L203 41L171 84L146 36Z"/>
        <path fill="#774a24" d="M145 32L170 80L166 108L137 98Q131 60 145 32Z" opacity=".54"/>
        <path fill="#f9dc94" opacity=".56" d="M221 32L224 31L226 89L216 94L222 83Z"/>
        <path fill="#1b1014" d="M134 91L169 107L188 104L228 89L222 111L213 127L201 158L189 170L153 170L139 146Z"/>
        <path fill="url(#stark-gold)" d="M137 104L164 117L170 111L184 111L189 121L219 108L207 130L201 150L189 166L154 165L145 146Z"/>
        <path fill="#5d4126" opacity=".62" d="M141 114L155 123L162 159L156 163L149 148Z"/>
        <path fill="url(#stark-trim)" d="M219 107L208 130L201 150L189 165L194 140L210 120Z"/>
        <path fill="#c69153" opacity=".32" d="M174 118L172 164L171 163L173 120Z"/>
        <path fill="#fbd68d" d="M135 91L167 105L184 104L223 90L186 106L168 107Z"/>
        <path fill="#0c2230" d="M136 94L166 106L164 120L140 110ZM182 107L225 91L222 107L184 123Z"/>
        <path fill="url(#stark-reflect)" d="M121 72L250 59L234 145L134 142Z"/>
        <path fill="#2fbdea" d="M138 97L163 108L163 117L142 109ZM185 108L224 93L221 105L186 120Z"/>
        <path fill="#eaffff" d="M139 98L162 109L162 115L143 108ZM186 109L223 95L220 103L187 118Z"/>
        <path fill="#fff7ce" opacity=".72" d="M217 112L208 130L201 151L189 165L199 149L206 129Z"/>
        <path fill="#160f16" d="M225 92L232 97L220 126L209 157L188 171L201 150L209 127L221 106Z"/>
        <path fill="url(#stark-ruby)" d="M231 95L249 74L257 84L241 112L222 146L211 155L216 131Z"/>
        <path fill="#62101d" d="M254 91L267 100L255 141L225 170L212 159L233 131Z"/>
        <path fill="url(#stark-crimson)" d="M262 105L257 145L224 177L217 165L242 129Z"/>
        <path fill="none" stroke="#ed6250" stroke-width="2.3" d="M251 81L233 103L220 134M262 117L257 144L218 182"/>
        <path fill="url(#stark-crimson)" d="M138 132L153 169L190 171L219 153L232 162L201 199L157 198L144 175Z"/>
        <path fill="#480812" d="M148 170L161 178L186 178L197 173L205 177L193 196L158 195Z"/>
        <path fill="url(#stark-crimson)" d="M156 176L192 177L183 193L161 193Z"/>
        <path fill="#e8674a" d="M145 154L154 169L189 170L213 156L191 172L153 171Z"/>
        <path fill="#300e17" d="M201 190L225 166L210 173Z"/>
      </symbol>
    </defs>
    <g mask="url(#stark-crop)">
      <!-- 远肩、背甲与颈部的金属接缝 -->
      <path fill="#1a111b" d="M5 380L14 291Q24 239 78 222L110 178L143 144L232 114L284 147L351 206L361 400H22Z"/>
      <path fill="url(#stark-ruby)" d="M50 246L103 186L139 167L155 221Z"/>
      <path fill="url(#stark-crimson)" d="M6 375L16 292Q25 249 65 231L107 216L92 300L37 332Z"/>
      <path fill="url(#stark-ruby)" d="M20 277Q43 228 110 218L77 237L48 250Z"/>
      <path fill="#971221" d="M91 210L108 180L137 165L123 204Z"/>
      <path fill="url(#stark-steel)" d="M112 217L137 156L217 115L266 115L312 200L213 246Z"/>
      <path fill="url(#stark-ruby)" d="M229 166L266 111L273 150L290 177L282 204L249 214Z"/>
      <path fill="#620714" d="M228 170L270 128L268 156L277 178L261 179Z"/>
      <path fill="url(#stark-crimson)" d="M198 184L243 151L257 211L202 230Z"/>
      <path fill="#161722" d="M139 190L235 172L244 210L195 238L148 213Z"/>
      <path fill="none" stroke="#646571" stroke-width="2" d="M198 217L233 197M202 207L232 190M210 197L230 183"/>
      <path fill="url(#stark-trim)" d="M263 114L270 137L263 137Z"/>
      <path fill="url(#stark-ruby)" d="M272 139L304 146L328 177L282 190Z"/>
      <path fill="#fff7d7" d="M272 140L303 145L322 169L301 150L276 147Z"/>
      <!-- 厚度不同的胸板朝左下方的反应堆汇合 -->
      <path fill="#160f17" d="M16 400L49 273L76 229L125 191L194 229L274 173L329 219L344 400Z"/>
      <path fill="url(#stark-crimson)" d="M25 400L48 287L94 232L291 215L332 400Z"/>
      <path fill="url(#stark-steel)" d="M145 381L246 311L296 255L305 336L258 388L175 401Z"/>
      <path fill="url(#stark-ruby)" d="M154 400L241 353L275 319L277 340L247 374L215 401Z"/>
      <path fill="url(#stark-trim)" d="M220 392L274 345L271 365L239 399Z"/>
      <path fill="url(#stark-crimson)" d="M40 264L61 234L114 213L96 240L83 311L54 377L25 387Z"/>
      <path fill="#aa1723" d="M36 297L52 253L80 235L59 261Z"/>
      <path fill="#e46f58" d="M35 285L58 239L100 218L60 243Z"/>
      <path fill="url(#stark-steel)" d="M102 214L133 185L165 211L194 223L257 184L277 191L230 233L177 249Z"/>
      <path fill="#050e19" d="M126 199L137 189L175 212L198 219L260 189L230 221L170 235Z"/>
      <path fill="url(#stark-crimson)" d="M65 241L121 204L153 223L195 238L263 192L299 208L308 286L252 335L152 371L100 335L90 275Z"/>
      <path fill="url(#stark-ruby)" d="M100 232L120 207L154 224L197 238L252 200L277 202L244 233L176 259L116 251Z"/>
      <path fill="#350812" d="M118 252L186 261L247 238L283 207L296 222L235 275L160 292Z"/>
      <path fill="url(#stark-ruby)" d="M125 252L184 257L243 234L275 204L290 210L278 228L242 257L160 283Z"/>
      <path fill="#fc9680" d="M128 252L184 256L242 233L274 204L244 236L186 259Z"/>
      <path fill="#300b14" d="M160 286L242 260L279 231L295 268L250 310L163 342Z"/>
      <path fill="url(#stark-crimson)" d="M163 288L240 262L280 232L292 265L249 307L164 338Z"/>
      <path fill="#8a1123" d="M174 297L246 268L197 297L170 312Z"/>
      <path fill="#ec6854" d="M219 273L244 263L279 232L245 266Z"/>
      <path fill="#1f0d16" d="M169 349L247 315L286 284L247 329L163 359Z"/>
      <path fill="url(#stark-trim)" d="M174 348L246 318L269 301L243 325Z"/>
      <path fill="#3a0613" d="M223 224L251 205L262 205L232 224Z"/>
      <path fill="none" stroke="#ca5c45" stroke-width="1.8" d="M226 224L232 224L261 206M225 225L233 225L243 218"/>
      <path fill="none" stroke="#1b101a" stroke-width="3" d="M192 296L220 284"/>
      <path fill="none" stroke="#ab4a43" stroke-width="1.8" d="M192 299L220 287"/>
      <!-- 近侧锁骨、肩甲与上臂 -->
      <path fill="url(#stark-steel)" d="M265 183L308 157L356 191L350 360L289 361L273 272L290 227Z"/>
      <path fill="#0c1016" d="M279 198L314 179L337 202L324 302L296 319L289 251Z"/>
      <path fill="none" stroke="#757986" stroke-width="2.5" d="M281 202L308 185M286 210L314 192M288 218L311 203M292 225L312 213"/>
      <path fill="#b7793d" d="M265 183L304 159L319 164L309 183L281 208Z"/>
      <path fill="url(#stark-trim)" d="M269 182L301 163L313 165L304 181L281 200Z"/>
      <path fill="#fff4d8" d="M266 182L300 161L314 163L302 166Z"/>
      <path fill="#160f1b" d="M299 234L411 211L449 284L456 389L295 400L277 354Z"/>
      <path fill="url(#stark-steel)" d="M285 359L329 287L367 309L371 400H281Z"/>
      <path fill="url(#stark-trim)" d="M349 319L421 265L445 310L407 379L315 400L323 354Z"/>
      <path fill="url(#stark-crimson)" d="M372 356L436 289L457 367L448 400H367Z"/>
      <path fill="url(#stark-ruby)" d="M410 388L440 312L452 353L448 391Z"/>
      <path fill="none" stroke="#e2b270" stroke-width="1.7" d="M293 225L306 217M294 231L305 224M294 237L304 231"/>
      <path fill="#270c17" d="M301 182Q360 137 411 185Q452 217 454 295L421 320L338 354L304 323L286 273Z"/>
      <path fill="url(#stark-crimson)" d="M302 189L394 182Q438 202 451 291L417 315L338 348L306 320L290 274Z"/>
      <path fill="url(#stark-ruby)" d="M299 231L336 208L408 199Q435 215 447 267L407 242L330 311L299 297Z"/>
      <path fill="#b01c24" d="M304 265L330 223L392 217L370 229Z"/>
      <path fill="url(#stark-crimson)" d="M302 214L330 205L389 199L350 226L306 253Z"/>
      <path fill="#300b16" d="M299 187Q367 125 426 201L409 231L334 208L293 224Z"/>
      <path fill="url(#stark-ruby)" d="M302 183Q366 133 423 200L408 226L335 204L296 218Z"/>
      <path fill="#ff8a77" d="M302 184Q356 145 398 179L350 170Z"/>
      <path fill="#fff1dc" d="M317 173Q359 146 400 180L373 168L346 166Z"/>
      <path fill="#ffbbae" d="M298 215L334 202L405 224L333 205Z"/>
      <path fill="#ff6e60" d="M313 309L369 263L406 242L432 254L406 246Z"/>
      <path fill="url(#stark-crimson)" d="M312 313L405 249L438 262L393 262L348 303Z"/>
      <path fill="url(#stark-ruby)" opacity=".6" d="M353 288L402 251L427 259L399 257Z"/>
      <path fill="#1c1019" d="M306 313L344 331L424 298L341 338Z"/>
      <path fill="url(#stark-trim)" d="M317 321L343 333L396 311L342 337Z"/>
    </g>
    <use href="#stark-visor" x="128" width="150" height="205"/>
    <g class="stark-glints">
      <path fill="var(--stark-link)" d="M136 95L165 107L164 118L141 110ZM183 107L226 91L222 107L185 122Z"/>
      <path fill="#fff" d="M139 98L162 109L162 115L143 108ZM186 109L223 95L220 103L187 118Z"/>
      <ellipse fill="url(#stark-reflect)" cx="211" cy="103" rx="74" ry="12"/>
      <path fill="#cefcff" d="M83 103L143 103L156 106L144 105ZM199 104L215 101L284 102L218 104Z"/>
      <path fill="#fff" d="M214 93L215 101L225 102L215 104L211 112L212 104L201 103L213 101Z"/>
    </g>
    <g transform="translate(121 305)">
      <path fill="#0c1019" stroke="#30111c" stroke-width="4" d="M-12 -66L-4 -64L48 -7L49 4L-6 64L-17 62L-46 5L-46 -7Z"/>
      <path fill="url(#stark-steel)" stroke="#a67853" stroke-width="2" stroke-linejoin="round" d="M-10 -63L-5 -62L45 -5L45 4L-8 61L-15 60L-44 4L-43 -6Z"/>
      <path class="stark-coupler" pathLength="100" stroke-dasharray="6.5 1.833" stroke-linejoin="round" stroke-width="5" fill="#0a2233"
        d="M-8 -55L39 0L-11 55L-39 0Z"/>
      <path fill="url(#stark-ice)" stroke="#46c9ff" stroke-linejoin="round" stroke-width="2" d="M-8 -44L29 0L-11 44L-31 0Z"/>
      <path class="stark-flux" fill="none" stroke="#c4feff" stroke-linejoin="round" stroke-width="3" pathLength="100" stroke-dasharray="10 40"
        d="M-8 -47L33 0L-11 47L-34 0Z"/>
      <path fill="#79e3ff" stroke="#c7f8ff" stroke-width="2" d="M-8 -36L23 0L-11 35L-26 0Z"/>
      <path fill="#fff" d="M-8 -30L17 0L-11 29L-22 0Z"/>
      <ellipse fill="url(#stark-reflect)" rx="101" ry="80" opacity=".27"/>
    </g>`;
  holder.append(suit);
  if (mark) mark.innerHTML = '<use href="#stark-visor" x="8" width="48" height="64"/>';

  // 眼灯与胸甲跟随卡片的预览色，键盘与指针共用同一反馈。
  const caption = document.getElementById('home-who');
  const heading = document.getElementById('home-hero-title');
  const overviewTitle = heading?.textContent;
  function syncPower() {
    const active = theme.startsWith('stark-') && caption?.querySelector('b');
    const title = active ? '分配预览' : overviewTitle;
    if (heading && heading.textContent !== title) heading.textContent = title;
    const ink = hero.parentElement.style.getPropertyValue('--hit');
    holder.classList.toggle('is-linked', Boolean(active && ink));
    if (active && ink) holder.style.setProperty('--stark-link', ink);
    else holder.style.removeProperty('--stark-link');
  }
  if (caption) new MutationObserver(syncPower).observe(caption, {childList: true});

  // 图例只解释已有的分配状态。切回像素外观时从原位置撤下。
  const legend = document.createElement('span');
  legend.className = 'stark-key';
  for (const [kind, label] of [
    ['many', '多处启用'], ['one', '仅一处启用'],
    ['active', '当前 Agent 已启用'], ['keys', '方向键查看，Esc 返回'],
  ]) {
    const item = document.createElement('span');
    item.className = 'stark-key-' + kind;
    item.textContent = label;
    legend.append(item);
  }
  const idle = document.getElementById('home-idle');

  // 保留分组原来的 Tab 顺序，方向键在组内移动焦点。复用原有悬停提示和按钮。
  const map = document.getElementById('home-map');
  map?.addEventListener('keydown', event => {
    if (!legend.isConnected || event.altKey || event.metaKey || event.ctrlKey || event.shiftKey) return;
    if (!event.key.startsWith('Arrow') && event.key !== 'Escape') return;
    const group = event.target.closest('.home-cluster');
    if (!group) return;
    const label = group.querySelector('.home-cluster-name');
    const dots = [...group.querySelectorAll('.home-dot')];
    const index = dots.indexOf(event.target);
    let next;
    if (event.target === label && event.key === 'ArrowDown') next = dots[0];
    if (index >= 0) {
      if (event.key === 'ArrowRight') next = dots[index + 1];
      if (event.key === 'ArrowLeft') next = dots[index - 1];
      if (event.key === 'Escape') next = label;
      if (event.key === 'ArrowDown' || event.key === 'ArrowUp') {
        const columns = dots.findIndex(dot => dot.offsetTop !== dots[0].offsetTop);
        const stride = columns < 0 ? dots.length : columns;
        next = event.key === 'ArrowDown' ? dots[index + stride] : dots[index - stride] || label;
      }
    }
    if (next || index >= 0) event.preventDefault();
    next?.focus();
  });
  map?.addEventListener('focusin', event => {
    if (legend.isConnected && event.target.matches('.home-dot:focus-visible')) globalThis.homeShowTip?.(event.target);
  });
  map?.addEventListener('focusout', event => {
    if (legend.isConnected && event.target.matches('.home-dot')) globalThis.homeHideTip?.();
  });

  function palette() {
    const style = getComputedStyle(root);
    const color = key => style.getPropertyValue('--stark-' + key).trim();
    return {gold: color('gold'), red: color('red'), grid: color('grid')};
  }

  function line(points, color, alpha, weight = 1) {
    ctx.strokeStyle = color;
    ctx.globalAlpha = alpha;
    ctx.lineWidth = weight;
    ctx.beginPath();
    for (const [x, y] of points) ctx.lineTo(x, y);
    ctx.stroke();
  }

  // 非首页只在导航下的间隙画短标尺，不从表单与文字背后穿过。
  function ruler(left, right, height, p) {
    const y = Math.floor(height / 2) + 0.5;
    line([[left, y], [right, y]], p.grid, 0.22);
    line([[left, y], [left + 30, y]], p.red, 0.87, 2);
    for (const x of [36, 42, 48]) line([[left + x, y + 2.5], [left + x + 3, y - 2.5]], p.gold, 0.85, 2);
    for (let i = 0; i < 14; i++) {
      const x = right - i * 7 - 0.5;
      const tick = i % 4 === 0 ? 3.5 : 1.5;
      line([[x, y - tick], [x, y + tick]], i % 4 === 0 ? p.gold : p.grid, 0.65);
    }
  }

  // 网格向文字和边缘淡出，线路只留在右侧空白内。
  function grid(start, end, height, cx, cy, r, p) {
    const step = Math.max(24, Math.round(r / 3));
    const fade = ctx.createLinearGradient(start, 0, end, 0);
    fade.addColorStop(0, 'transparent');
    fade.addColorStop(0.56, p.grid);
    fade.addColorStop(1, 'transparent');
    const x0 = Math.floor(cx - Math.ceil((cx - start) / step) * step) + 0.5;
    const y0 = Math.floor(cy % step) + 0.5;
    for (let x = x0; x < end; x += step) line([[x, 0], [x, height]], fade, 0.11);
    for (let y = y0; y < height; y += step) line([[start, y], [end, y]], fade, 0.11);

    for (const side of [-1, 1]) {
      const available = side < 0 ? cx - start : end - cx;
      if (available < 2.5 * r) continue;
      ctx.save();
      ctx.translate(cx, cy);
      ctx.scale(side, side);
      const tip = available * 0.98;
      line([[r * 1.86, 0], [tip, 0]], p.grid, 0.5);
      line([[r * 1.96, -r * 0.34], [r * 2.2, -r * 0.58], [tip, -r * 0.58]], p.red, 0.55);
      line([[r * 1.43, r * 0.54], [r * 1.62, r * 0.73], [tip - 16, r * 0.73]], p.gold, 0.48);
      line([[tip - 24, r * 0.73], [tip, r * 0.73]], p.gold, 0.85, 2);
      for (let x = r * 2.02; x < tip - 4; x += 10) line([[x, -2], [x, 2]], p.grid, 0.54);
      ctx.restore();
    }
  }

  function layout() {
    frame = 0;
    holder.classList.remove('is-scanning');
    if (theme !== 'stark-dark' && theme !== 'stark-light') {
      legend.remove();
      syncPower();
      return;
    }
    if (!legend.isConnected) idle?.before(legend);
    const box = bar.getBoundingClientRect();
    const base = document.body.getBoundingClientRect();
    const overview = page === 'home' && hero.offsetHeight > 0;
    const end = overview ? agents.getBoundingClientRect().top
      : main.getBoundingClientRect().top + parseFloat(getComputedStyle(main).paddingTop);
    const width = holder.clientWidth;
    const height = Math.max(0, Math.round(end - box.bottom));
    holder.style.top = Math.round(box.bottom - base.top) + 'px';
    holder.style.height = height + 'px';
    if (!width || height < 8) return;

    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    canvas.width = Math.round(width * dpr);
    canvas.height = Math.round(height * dpr);
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    const p = palette();
    const left = box.left - base.left;
    const right = box.right - base.left;
    if (!overview) {
      ruler(left, right, height, p);
      return;
    }

    // 手机把半身像收在数字右侧，底边不越过操作区。桌面预留整列给图形。
    const stacked = window.innerWidth <= 720;
    const copy = hero.getBoundingClientRect();
    const limit = stacked ? actions.getBoundingClientRect().top - box.bottom : height;
    const start = stacked ? left + box.width * 0.55 : Math.ceil(copy.right - base.left) + 12;
    const scale = Math.min((limit - (stacked ? 12 : 18)) / 400, (right - start - 6) / 460);
    if (scale <= 0) return;
    const cx = Math.round((start + right) / 2);
    const top = Math.round((limit - 400 * scale) / 2);
    if (!stacked) grid(start, right, height, cx, top + 255 * scale, scale * 115, p);
    holder.style.setProperty('--suit-width', (460 * scale) + 'px');
    holder.style.setProperty('--suit-top', top + 'px');
    holder.style.setProperty('--suit-x', cx + 'px');
    syncPower();
    holder.classList.add('has-dial');
    holder.classList.toggle('is-scanning', visible && !document.hidden && !reduced.matches);
  }

  function schedule() {
    if (!frame) frame = requestAnimationFrame(() => {
      holder.classList.remove('has-dial');
      layout();
    });
  }

  // 切页回调早于面板显示，等下一帧读位置。换行和异步加载同样会改变可用高度。
  const size = new ResizeObserver(schedule);
  for (const node of [bar, hero, main, agents]) size.observe(node);
  const visibility = new IntersectionObserver(([entry]) => {
    visible = entry.isIntersecting;
    holder.classList.toggle('is-scanning', visible && !document.hidden && !reduced.matches && holder.classList.contains('has-dial'));
  });
  visibility.observe(holder);
  window.addEventListener('resize', schedule, {passive: true});
  document.addEventListener('visibilitychange', schedule);
  reduced.addEventListener('change', () => {
    schedule();
    if (!reduced.matches || !theme.startsWith('stark-') || page !== 'home') return;
    // 总数的补间独立于应用的入场时间轴，关闭动效时也要让它立即到达终值。
    const total = document.getElementById('home-total');
    const counter = total?._homeCount;
    if (counter) {
      for (const tween of globalThis.gsap?.getTweensOf?.(counter) || []) tween.progress(1).kill();
    }
    // 应用在切换动效时会重置总数。仍指向 Agent 时沿用卡片上已经格式化的数。
    requestAnimationFrame(() => {
      if (!total || !legend.isConnected || !map?.querySelector('.is-hit, .is-dim')) return;
      const card = agents.querySelector('.home-agent:hover') || agents.querySelector('.home-agent:focus');
      const count = card?.querySelector('.home-agent-n')?.firstChild?.textContent;
      if (count) total.textContent = count;
    });
  });
  globalThis.SPStark = {
    theme(next) { theme = next; schedule(); },
    page(next) { page = next; schedule(); },
  };
  schedule();
})();
