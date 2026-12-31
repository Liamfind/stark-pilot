# Cindy · Design Buddy 协作与视觉评审简报（Stark Pilot）

本文件用于在 **Cindy.app** 中打开本仓库目录后，交给 **Design Buddy（原型开发伙伴 / 设计搭档）** 直接审阅并迭代 Stark Pilot 的钢铁侠皮肤。

---

## 1. 当前已落地的钢铁侠皮肤骨架（v1 基线）

- **设计规范**：`docs/superpowers/specs/2026-12-30-stark-pilot-design.md`
- **皮肤样式层（可放心深度打磨）**：`skill_pilot/web/static/stark.css`
- **HUD 画布动效层（可放心深度打磨）**：`skill_pilot/web/static/stark.js`
- **方舟反应堆图标生成器**：`scripts/make-stark-logo.py`（产出 `favicon-stark.svg`、`assets/StarkPilot.svg`、`assets/StarkPilot.icns`）
- **主题切换状态持久化**：`skill_pilot/look.py`（`theme`: `stark-dark` / `stark-light` / `pixel`）

### 必须遵守的仓库硬约束（避免破坏自动测试与上游同步）
1. **不要改动 `pixel.css` 和 `pixel.js`**：所有钢铁侠视觉改动严格写在 `stark.css`（作用域 `html[data-theme^="stark-"]`）与 `stark.js` 中，确保 `tests/test_pixel_static.py` 全绿且后续同步上游零冲突。
2. **不要引入外网字体、CDN 或 emoji 图标**：全部使用系统字体栈、SVG `<symbol>` 与 `:root` 语义变量。
3. **保留 `app.css` 核心 `:root` 变量与 `tabular-nums`**：`tests/test_governance_lints.py` 会强制校验。
4. **必须同时验证 `stark-dark`（默认）与 `stark-light` 两种模式**，覆盖 1024 / 1280 / 1440 宽度，无横向滚动、对比度满足 WCAG AA，且在 `prefers-reduced-motion: reduce` 下动画完全静止。

---

## 2. 本地一键启动隔离预览（不碰真实 `~/.skill-pilot`）

在终端中用只读模式或模拟临时目录启动看板，即可在浏览器中实时查看并截图验收：

```bash
# 只读预览当前真实技能库（绝不写入任何文件）
SKILL_PILOT_READ_ONLY=1 python3 -B -m skill_pilot ui
```

修改 `stark.css` 或 `stark.js` 后，直接刷新浏览器即可生效（`assets.py` 按文件修改时间自动刷新缓存）。改动后必跑校验：

```bash
node --check skill_pilot/web/static/stark.js
node --check skill_pilot/web/static/app.js
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest tests/test_stark_theme_static.py tests/test_pixel_static.py tests/test_governance_lints.py tests/test_look.py -q
```

---

## 3. 可直接复制发给 Cindy Design Buddy 的提示词

> 请基于当前项目目录里的 Stark Pilot 看板，帮我一起优化钢铁侠主题皮肤（`stark-dark` 与 `stark-light` 双模式）。
>
> 请先阅读 `docs/design-buddy-brief.md`、`skill_pilot/web/static/stark.css` 和 `skill_pilot/web/static/stark.js`，并用 `SKILL_PILOT_READ_ONLY=1 python3 -B -m skill_pilot ui`（或在临时模拟目录里）打开真实页面检查首页、技能页、团队页和设置页。
>
> 视觉方向：**Mark 战甲暗红金品牌主色 + 方舟电光青蓝 HUD 状态指示灯 + 浅/深双模式可切**，追求克制、锐利、高信息密度的工业仪表盘质感（不要廉价荧光过曝，不要牺牲正文可读性）。
>
> 重点请帮我诊断并优化：
> 1. 深/浅模式下层次对比、暗红/钛金/电光青蓝的比例克制与焦点层次；
> 2. 首页大数字、Agent 卡片、技能矩阵点阵和技能页列表的精致度与微交互；
> 3. 顶部 HUD 画布（`stark.js`）的构图留白与不同页面高度适配；
> 4. 严格遵守 `docs/design-buddy-brief.md` 的四条硬约束，改动后跑完里面的静态和治理测试并附深/浅模式前后对比说明。
