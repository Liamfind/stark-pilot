# Stark Pilot 完整改造设计文档

日期：2026-12-30  
仓库：`Liamfind/stark-pilot`（基于 `Simonlau4/skill-pilot` 的公开 Fork）  
状态：待用户审阅确认

---

## 1. 目标与总体架构原则

### 1.1 核心目标
在完整保留上游 Skill Pilot 全部核心能力（多 Agent 技能托管、依赖管理、团队商店、项目技能、诊断与撤销）的前提下，打造个人与团队可用的定制版 **Stark Pilot**：

1. **品牌独立化与原版共存**：独立桌面应用 `Stark Pilot.app` 与命令行 `stark-pilot`，与原版 `Skill Pilot.app` 并行共存且共享本机 `~/.skill-pilot/` 技能库，避免软链接冲突；自更新源切换至 `Liamfind/stark-pilot`。
2. **钢铁侠主题皮肤（Stark HUD Theme）**：融合「暗红金装甲主色 + 电光青蓝 HUD 指示灯」，支持 **Stark Dark（默认） / Stark Light / 原版像素** 三档无闪烁切换，配备方舟反应堆（Arc Reactor）图标与轻量 HUD 画布动效。
3. **分阶段远程 Team Hub 基座**：支持 **Phase 3A（MBP 本地基座快速试跑与备份）** → **Phase 3B（独立云端 Linux 节点 + 自有域名 HTTPS 常驻，彻底脱离 MBP 依赖，同事随时远程访问）**，两阶段数据目录 100% 同构、无缝迁移。
4. **可持续同步上游**：坚持「插件式叠层（Thin Fork Overlay）」原则，不重命名内部 `skill_pilot` 包名，将自定义代码集中在新增独立文件中，把对上游文件的修改压到最小。

### 1.2 明确的非目标
- 不重写或分叉 `~/.skill-pilot/` 数据目录格式与 Team Hub HTTP API v2 协议，保证与原版看板、已有技能库 100% 互通。
- 不引入任何第三方 Python 运行时依赖或外部前端 CDN/字体（严格延续纯 Python 3.11.4+ 标准库约束）。
- 不在公开仓库的代码、脚本或文档中写入任何真实个人域名、服务器 IP、成员口令或本机用户名路径。

---

## 2. 模块一：品牌独立化与原版共存（Milestone 1）

### 2.1 单点品牌配置（新增 `skill_pilot/brand.py`）
集中管理所有对外品牌与更新源常量，避免在业务代码中散落硬编码：

- `APP_NAME = 'Stark Pilot'`
- `CLI_NAME = 'stark-pilot'`
- `BUNDLE_ID = 'local.stark-pilot.dashboard'`
- `ICON_NAME = 'StarkPilot'`
- `UPDATE_REPO = 'Liamfind/stark-pilot'`
- `UPDATE_SOURCE = 'https://github.com/Liamfind/stark-pilot.git'`
- `UPDATE_API = 'https://api.github.com/repos/Liamfind/stark-pilot/'`

### 2.2 独立桌面端与 CLI 共存
改动点限定在 `scripts/install.py` 与 `scripts/launch.py`：
- macOS 安装器生成：
  - `~/Applications/Stark Pilot.app`（`CFBundleName` / `CFBundleDisplayName` 为 `Stark Pilot`，`CFBundleIdentifier` 为 `local.stark-pilot.dashboard`，图标指向 `assets/StarkPilot.icns`）
  - `~/.local/bin/stark-pilot`（指向当前 `stark-pilot` 仓库目录，使用当前验证过的 Python 3.11.4+）
- 原版 `~/Applications/Skill Pilot.app` 与 `~/.local/bin/skill-pilot` 保持原样，不覆盖、不删除。
- **共享技能库策略**：两者共同读写 `~/.skill-pilot/`（`store/`、`registry.json`、`backups/`、`look.json` 等）。
  - `look.json` 向下兼容：原版 `look.load()` 只读取自身已知的 `festival` 与 `pets` 字段，自动忽略 Stark Pilot 新增的 `theme` 字段；Stark Pilot 也完整保留原版字段。
  - 若同一时刻先后打开两版看板，端口彼此独立；日常使用建议以一版为主，避免并发写入同一技能状态。

### 2.3 自更新保护
改动点限定在 `skill_pilot/self_update.py`（及对应版本号校验文件 `skill_pilot/version.py`）：
- 将 `SOURCE`、`OFFICIAL_API` 读取自 `brand.UPDATE_SOURCE` / `brand.UPDATE_API`，防止在 Stark Pilot 看板点击「检查更新 / 安装新版」时误拉取上游 `Simonlau4/skill-pilot` 覆盖自有定制。
- `OFFICIAL_DIRS` 已包含 `skill_pilot`、`scripts`、`assets`、`skill`、`tests`、`.github`，新增的 Stark 模块、脚本与资产自动纳入正式版本清单；更新 `REQUIRED_FILES` 时保持现有 `assets/SkillPilot.icns` 不删或同步校验 `assets/StarkPilot.icns`，确保现有测试与版本哈希计算稳定。

### 2.4 验收标准（Milestone 1）
- 在系统临时模拟 `HOME`（路径含空格）中运行安装器测试，确认生成 `Stark Pilot.app` 与 `stark-pilot` 且不覆盖同名原版入口。
- `self_update` 单元测试确认检查源指向 `Liamfind/stark-pilot`。
- 原有全量单元测试与 `tests/test_governance_lints.py` 全部通过。

---

## 3. 模块二：钢铁侠皮肤系统（Milestone 2）

### 3.1 外观状态模型与零闪烁加载
1. **扩展 `skill_pilot/look.py`**：
   - 在 `CHOICES` 中新增：
     ```python
     'theme': ('stark-dark', 'stark-light', 'pixel')
     ```
   - 默认值为 `stark-dark`；旧 `look.json` 缺少 `theme` 字段时平滑回落到 `stark-dark`。
2. **模板预注入（`skill_pilot/web/assets.py` + `skill_pilot/web/static/index.html`）**：
   - `STATIC_TYPES` 注册 `/stark.css`、`/stark.js`、`/favicon-stark.svg`。
   - `index.html` 根元素扩展为：
     ```html
     <html lang="zh-CN" data-theme="__THEME__" data-festival-choice="__FESTIVAL__" data-pets="__PETS__">
     ```
   - 样式与脚本加载顺序：
     1. `/app.css`（基础组件骨架与默认 `:root` 变量）
     2. `/pixel.css`（原版像素层，**原样保留不改动**，保持上游零冲突与 `test_pixel_static.py` 全绿）
     3. `/stark.css`（钢铁侠覆盖层，作用于 `html[data-theme="stark-dark"]` 与 `html[data-theme="stark-light"]`，以更高选择器优先级精准覆盖变量、切角与画布显示；在 Stark 模式下隐藏 `.pixel-scene` 与 `#team-pets`）
     4. `/vendor/gsap.min.js` → `/diagnostics.js` → `/pixel.js` → `/stark.js` → `/app.js`
   - 后端注入 `data-theme` 保证首帧即渲染目标主题，无白屏闪烁。

### 3.2 视觉设计规范（暗红金 + 电光青蓝 HUD + 深/浅双模式）

#### Stark Dark（默认 · Mark 战甲暗夜 HUD）
- **背景与层级**：
  - `--ground: #0B0E14`（深钛碳黑）
  - `--panel: #121722`（装甲主面板）
  - `--panel-soft: #171E2C`（次级区块）
  - `--panel-deep: #1E2738`（悬浮/按钮底面）
  - `--line: rgba(212, 160, 23, 0.22)`（细钛金暗边）
  - `--line-strong: #3E4C63`（强分隔与输入框边）
- **文字层级**（确保 WCAG AA ≥ 4.5:1）：
  - `--ink: #F1F5F9`、`--ink-2: #CBD5E1`、`--muted: #94A3B8`
- **品牌主色（战甲暗红 + 钛合金金）**：
  - `--shell: #991B1B`（主操作按钮、选中导航胶囊）
  - `--shell-2: #B91C1C`（主按钮悬停）
  - `--shell-ink: #FFFDF8`
  - `--stark-gold: #D4A017` / `--stark-gold-soft: rgba(212, 160, 23, 0.16)`（装甲角标、金属边线、激活徽章高亮）
- **HUD 科技色（方舟电光青蓝）**：
  - `--focus: #38BDF8`（键盘焦点框与 HUD 激活边）
  - `--stark-arc: #00D8FF`（开关开启态、活跃运行指示灯、连接正常呼吸点、扫描线微光）
- **状态色**：
  - 正常：`--ok-bg: #0D2B22` / `--ok-ink: #4ADE80`
  - 提醒/待应用：`--pending: #F59E0B`、`--warn-bg: #2E210A` / `--warn-ink: #FBBF24`
  - 危险/报错：`--danger-bg: #321216` / `--danger-ink: #F87171`
  - 信息/HUD 提示：`--info-bg: #0D2234` / `--info-ink: #38BDF8` / `--info-line: rgba(56, 189, 248, 0.35)`
- **工业几何造型**：
  - 用 45° 斜切角（`clip-path: polygon(...)`）替代像素台阶缺角，主面板 10px 切角、小按钮/标签 5px 切角；浮层保留清晰金属边线与轻微青蓝外缘提示。

#### Stark Light（Stark Lab 亮色模式）
- **背景与层级**：`--ground: #F1F3F7`、`--panel: #FFFFFF`、`--panel-soft: #F7F8FB`、`--panel-deep: #E5E9F0`
- **文字层级**：`--ink: #141923`、`--ink-2: #3B4556`、`--muted: #5C677A`
- **品牌主色**：`--shell: #A61B1B`（战甲暗红）+ `--stark-gold: #B08312`（收敛深金，保证白底清晰度）
- **HUD 科技色**：`--focus: #0284C7` / `--stark-arc: #0284C7`（白底高对比度电光蓝）
- 同样采用 45° 工业切角与细金属描边，与深色模式共享同一套几何语言。

#### 原版像素风（`pixel`）
- 完整保留 `pixel.css` 与 `pixel.js` 体验（含海底风景、小宠物与节日装扮）；仅在选中 `pixel` 时显示「节日装扮」与「团队页小宠物」开关，在 Stark 模式下自动隐藏或灰显提示「仅原版像素外观生效」，保持界面克制。

### 3.3 专属资产与 HUD 动效
1. **方舟反应堆（Arc Reactor）图标生成器（`scripts/make-stark-logo.py`）**：
   - 使用纯 Python 生成同源矢量 SVG（暗红金外环 + 电光青蓝核心与 10 段能量格），一键输出：
     - `skill_pilot/web/static/favicon-stark.svg`
     - `assets/StarkPilot.svg`
     - `assets/StarkPilot.icns`（通过 macOS `iconutil` 或内置 PNG 生成流程打包）
   - 保留原版 `scripts/make-pixel-logo.py` 与 `assets/SkillPilot.*` 不动，确保 `test_pixel_static.py` 零回归。
2. **轻量 HUD 画布（`skill_pilot/web/static/stark.js`）**：
   - 与 `pixel.js` 采用相同解耦原则：只画视觉，不调业务接口、不改数据；主逻辑 `app.js` 仅通过可选链调用。
   - 在 `data-theme^="stark-"` 时：
     - 页头与首页背景绘制极低透明度战术网格 + 缓慢移动的青蓝扫描弧线/角标刻度。
     - 首页与左侧栏的 Agent 图标呈现为「几何能量核徽章」（保留各 Agent 品牌色，点击/悬停有轻快能量脉冲）。
     - 严格响应 `prefers-reduced-motion: reduce`：减少动态效果时仅渲染静态 HUD 网格与刻度，完全关闭动画循环。
3. **设置页外观入口**：
   - 在「设置 → 外观」新增「界面主题」三选一分段控件：`钢铁侠深色` / `钢铁侠浅色` / `原版像素`，实时通过既有 `/api/look` 接口保存并立即切换 `document.documentElement.dataset.theme` 与页面标题/favicon。

### 3.4 治理合规与验证（Milestone 2）
- 新增 `tests/test_stark_theme_static.py` 覆盖：
  - `/stark.css`、`/stark.js`、`/favicon-stark.svg` 已注册并按正确顺序加载；
  - `look.py` 支持 `theme` 三个合法值、非法值报错、旧文件平滑兼容；
  - `stark.js` 响应 `prefers-reduced-motion` 且不依赖外部资源；
  - `make-stark-logo.py` 产出与静态资源一致。
- 全量通过 `tests/test_governance_lints.py`（无 emoji、无禁词、保留 `:root` 核心变量与 `tabular-nums`、无本机路径、JS 语法无错）与 `tests/test_pixel_static.py`。
- 浏览器实测 `stark-dark`、`stark-light`、`pixel` 三种模式在 1024 / 1280 / 1440 宽度下首页、技能页、清理页、团队页、设置页无横向溢出、无控制台报错。

---

## 4. 模块三：分阶段远程 Team Hub 基座（Milestone 3）

围绕「**其他人可远程访问 + 不依赖 MBP + 分阶段落地**」，拆分 **Phase 3A（本地验证）** 与 **Phase 3B（独立云端上线）**，所有部署脚本放入新增目录 `scripts/hub/`。

### 4.1 通用安全与脱敏红线（两阶段共用）
1. **强制成员口令模式**：严禁对公网开启 `--open`；所有成员通过管理员命令 `hub add-member "<姓名>" --data "<数据目录>"` 生成独立口令，点对点私发。
2. **仅绑定回环地址**：Team Hub Python 进程只监听 `127.0.0.1:8765`，所有公网 HTTPS 请求必须经过反向代理（Caddy / Nginx）或安全隧道进入。
3. **单文件上传放行**：反向代理明确允许请求体至少 **55 MB**（覆盖 Team Hub 单文件 50 MB + 清单 20 MB 上限），透传 `Authorization` 与 `X-Skill-Pilot-Skill-Files` 请求头。
4. **配置与代码彻底分离**：公开仓库只存放参数化脚本与 `.env.example` 模板（域名占位 `hub.example.com`）；真实子域名、端口、备份路径与可选飞书反馈 Webhook 只存在运行机器本地的忽略文件（权限 `600`）中。

### 4.2 Phase 3A：MBP 本地试跑与备份演练（快速验证闭环）
在 `scripts/hub/` 提供 macOS 本地试跑工具包：
- `scripts/hub/mbp-hub.sh`（支持 `install` / `start` / `stop` / `status` / `logs` / `uninstall`）：
  - 生成并加载 `~/Library/LaunchAgents/local.stark-pilot.hub.plist`
  - 使用当前仓库的 Python 3.11.4+ 运行 `python3 -m skill_pilot hub serve --data "$HUB_DATA_DIR" --host 127.0.0.1 --port "$HUB_PORT"`（默认数据目录 `~/StarkPilotHubData`，端口 `8765`）
  - 配置 `RunAtLoad` 与 `KeepAlive`（异常退出后 5 秒重启），标准输出与错误日志写入 `~/Library/Logs/stark-pilot-hub/`
- `scripts/hub/backup-hub.sh`：
  - 安全打包整个 `$HUB_DATA_DIR`（含 `members.json`、`listings/`、`packs/`、`packages/`、`ratings.json`、`deliverables/`、`activity.json`、`feedback.json`）为带时间戳的 `.tar.gz`，自动清理过期备份并支持恢复校验。

### 4.3 Phase 3B：云端独立上线（脱离 MBP，随时远程访问）
Team Hub 常驻内存 < 50 MB、CPU 近乎 0%，且与 macOS 数据目录 100% 同构。在 `scripts/hub/cloud/` 提供开箱即用的 Linux 云端部署资产：

1. **云端节点选型参考（基于已有自有域名 + AWS 账号）**：
   - **优先推荐（最稳且与个人敏感节点隔离）**：在 AWS 账号下新开一台 **AWS Lightsail Linux 1 GB RAM / 2 vCPU / 40 GB SSD（含公网 IPv4，约 \$7/月，新加坡或东京区）**，或复用一台**国内可直连、非个人代理专用**的现有 AWS Linux 节点（新增费用 ¥0）。
   - **低成本备选**：阿里云 / 腾讯云中国香港或新加坡 2核2G 轻量应用服务器（约 ¥24–¥39/月，免 ICP 备案且直连 GitHub 顺畅）。
2. **标准云端架构**：
   ```
   同事本机 Stark Pilot / Skill Pilot
        │  HTTPS (443) + Authorization: Bearer <口令>
        ▼
   自有域名子域 (如 hub.example.com)
        │  DNS A 记录指向云主机公网 IP
        ▼
   云端 Linux (Caddy 自动申请/续期 Let's Encrypt 证书)
        │  反向代理 → 127.0.0.1:8765 (允许 55MB 上传)
        ▼
   systemd: stark-pilot-hub.service (普通账号运行)
        │
        ▼
   /srv/stark-pilot-hub-data/  ◄── rsync 定期拉回 MBP 冷备
   ```
3. **随仓提供的部署模板与迁移工具（`scripts/hub/cloud/`）**：
   - `stark-pilot-hub.service.template`：systemd 服务单元模板（普通用户运行、`Restart=always`、`EnvironmentFile` 注入可选配置）
   - `Caddyfile.template`：Caddy 反向代理配置模板（自动 HTTPS、强制安全响应头、`request_body { max_size 55MB }`、只暴露 `/api/*`）
   - `migrate-to-cloud.sh`：将 Phase 3A 在 MBP 上试跑积累的 `StarkPilotHubData` 停服打包并 `rsync` 同步至云主机，成员口令、已上架技能与成品无缝继承
   - `pull-backup.sh`：从云端将 `hub-data` 增量拉回 MBP 本地做异地冷备
   - `docs/stark-hub-deploy.md`：从 DNS 解析、云主机初始化、Caddy HTTPS、成员口令发放、到 MBP 迁移与灾备恢复的完整操作手册（全脱敏占位符）

### 4.4 验收标准（Milestone 3）
- 所有 shell 脚本通过 `bash -n` 语法检查，无硬编码真实域名、IP 或个人路径（通过治理 lint 校验）。
- 在模拟数据目录跑通「启动 Hub → `add-member` → 无口令访问返回 401 → 持口令 `/api/me` 返回 200 → 备份与恢复后原口令仍可用」。
- `docs/stark-hub-deploy.md` 覆盖 Phase 3A 与 Phase 3B 的端到端操作与故障排查。

---

## 5. 模块四：上游同步策略与仓库治理

### 5.1 最小侵入改动边界
为保证后续合并 `Simonlau4/skill-pilot` 时冲突率最低，明确划分「新增独立文件」与「上游挂接点」：

| 类别 | 文件清单 | 说明 |
| --- | --- | --- |
| **新增独立文件（零上游冲突）** | `skill_pilot/brand.py`<br>`skill_pilot/web/static/stark.css`<br>`skill_pilot/web/static/stark.js`<br>`skill_pilot/web/static/favicon-stark.svg`<br>`scripts/make-stark-logo.py`<br>`assets/StarkPilot.svg` / `assets/StarkPilot.icns`<br>`scripts/hub/*`<br>`docs/stark-hub-deploy.md`<br>`tests/test_brand.py` / `tests/test_stark_theme_static.py` | Stark Pilot 专属逻辑与资产全部收拢于此 |
| **上游挂接点（尽量控制在极小修改面）** | `skill_pilot/look.py`（加 `theme` 选项）<br>`skill_pilot/web/assets.py`（注册 3 个静态资源）<br>`skill_pilot/web/static/index.html`（根属性 + 引入 `stark.css`/`stark.js` + 设置页主题切换）<br>`skill_pilot/web/static/app.js`（联动 `theme` 切换与 `SPStark` 可选链钩子）<br>`skill_pilot/self_update.py`（引用 `brand.py` 更新源）<br>`scripts/install.py` / `scripts/launch.py`（引用 `brand.py` 生成独立入口） | 改动集中且语义清晰，合并上游时易于肉眼复核 |

### 5.2 分支与日常同步流程
1. **分支角色**：
   - `upstream/main`：只读追踪 `Simonlau4/skill-pilot`
   - `main`：Stark Pilot 稳定主线（推至 `origin/main`）
   - `feat/<topic>`：每个 Milestone 在独立分支/worktree 开发，全量测试通过后再合入 `main`
2. **定期同步上游标准动作**：
   ```bash
   git fetch upstream
   git checkout main
   git merge upstream/main
   PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -q
   node --check skill_pilot/web/static/app.js
   node --check skill_pilot/web/static/pixel.js
   node --check skill_pilot/web/static/stark.js
   git push origin main
   ```

---

## 6. 实施里程碑排期

| 阶段 | 核心交付 | 依赖 |
| --- | --- | --- |
| **Milestone 1：品牌底座与共存** | `brand.py` + `self_update.py` 切源 + 独立 `Stark Pilot.app` / `stark-pilot` 安装器 + 单元测试 | 无 |
| **Milestone 2：钢铁侠皮肤** | `make-stark-logo.py` + `look.py` 扩展 + `stark.css`（Dark/Light）+ `stark.js` HUD + 静态/浏览器验证 | Milestone 1 |
| **Milestone 3A：MBP 本地试跑** | `scripts/hub/mbp-hub.sh`（`launchd`）+ `backup-hub.sh` + 本地端到端验证 | Milestone 1 |
| **Milestone 3B：云端远程上线** | `scripts/hub/cloud/`（systemd + Caddy HTTPS + 迁云/冷备脚本）+ `docs/stark-hub-deploy.md` + 实机部署协助 | Milestone 3A |
