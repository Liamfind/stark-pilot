# Stark Pilot · Team Hub 分阶段部署指南（MBP 本地试跑 → 云端远程常驻）

本指南面向希望**先在 MBP 本地快速试跑验证、再平滑上线至独立云端 Linux 服务器（不依赖 MBP 开机、同事随时远程访问）**的团队。所有脚本均不包含硬编码域名、IP 或口令，部署时在各自机器注入实际配置。

> **公网安全红线**
> 1. 公网环境**严禁使用 `--open`**，必须走成员口令模式（管理员逐人 `add-member` 发放口令）。
> 2. Team Hub Python 进程只绑定 `127.0.0.1:8765`，公网流量一律经由 HTTPS 反向代理（Caddy / Nginx）进入。
> 3. 反向代理必须允许至少 **55 MB** 请求体，以支持单文件 50 MB 技能/成品上传。

---

## Phase 3A：MBP 本地基座试跑与备份演练

### 1. 安装并启动本地常驻服务
```bash
sh scripts/hub/mbp-hub.sh install
sh scripts/hub/mbp-hub.sh status
```
默认监听 `http://127.0.0.1:8765`，数据保存在 `~/StarkPilotHubData`，日志位于 `~/Library/Logs/stark-pilot-hub/`。如需自定义端口或数据目录，可在本机创建权限为 `600` 的 `~/.stark-pilot-hub.env`（不要提交进 Git）：

```bash
HUB_DATA_DIR="$HOME/StarkPilotHubData"
HUB_PORT="8765"
```

### 2. 创建首个成员并验证接口
```bash
sh scripts/hub/mbp-hub.sh add-member "团队成员一"
sh scripts/hub/mbp-hub.sh members
```
口令只显示一次。在 Stark Pilot 看板「设置 → 团队分享」填入 `http://127.0.0.1:8765` 与口令即可完成本地闭环验收。

### 3. 本地快照备份
```bash
sh scripts/hub/backup-hub.sh
```
默认在 `~/StarkPilotHubBackups/` 生成 `600` 权限压缩包，自动保留最近 14 份。

---

## Phase 3B：独立云端上线（脱离 MBP 依赖，同事随时远程访问）

### 1. 云主机规格参考
Team Hub 仅依赖 Python 3.11.4+ 标准库，常驻内存 **< 50 MB**、平时 CPU 占用接近 0%，核心诉求是稳定直连 GitHub 公开 API 与磁盘空间：
- **AWS Lightsail（Linux）**：1 GB RAM / 2 vCPU / 40 GB SSD（含 IPv4）已绰绰有余，推荐新加坡或东京区。
- **其他免备案轻量主机**：中国香港或新加坡 2核2G 轻量应用服务器同样开箱即用。

### 2. 配置自有域名 DNS
在域名控制台（如 Route 53 / Cloudflare）添加一条 `A` 记录，将你的专用子域名（本文用 `hub.example.com` 占位）指向云主机公网 IP，并放行云主机安全组的 **80 / 443（TCP）** 端口（**无需放行 8765**）。

### 3. 初始化云端代码与数据目录
在云端 Linux 主机执行：
```bash
sudo useradd --system --create-home --shell /usr/sbin/nologin starkhub || true
sudo git clone https://github.com/Liamfind/stark-pilot.git /opt/stark-pilot
sudo mkdir -p /srv/stark-pilot-hub-data /etc/stark-pilot
sudo chown -R starkhub:starkhub /srv/stark-pilot-hub-data
```
如需启用飞书多维表格署名反馈，可将接收地址写入 `/etc/stark-pilot/hub.env`（权限 `600`，属主 `starkhub`）：
```bash
SKILL_PILOT_HUB_FEEDBACK_WEBHOOK='https://your-feishu-webhook-endpoint'
```

### 4. 启动 systemd 常驻服务
```bash
sudo cp /opt/stark-pilot/scripts/hub/cloud/stark-pilot-hub.service.template \
  /etc/systemd/system/stark-pilot-hub.service
sudo systemctl daemon-reload
sudo systemctl enable --now stark-pilot-hub
sudo systemctl status stark-pilot-hub
```

### 5. 配置 Caddy 自动 HTTPS
安装 Caddy 后，套用模板并替换 `hub.example.com` 为你的真实子域名：
```bash
sudo cp /opt/stark-pilot/scripts/hub/cloud/Caddyfile.template /etc/caddy/Caddyfile
sudo sed -i 's/hub.example.com/你的真实子域名/g' /etc/caddy/Caddyfile
sudo systemctl reload caddy
```

### 6. 从 MBP 无损迁云（继承全部成员口令与已上架内容）
如果 Phase 3A 已在 MBP 录入成员或上架技能，先在云端执行 `sudo systemctl stop stark-pilot-hub`，然后在 MBP 运行：
```bash
sh scripts/hub/cloud/migrate-to-cloud.sh user@your-cloud-host /srv/stark-pilot-hub-data
```
随后在云端修复属主并启动服务：
```bash
sudo chown -R starkhub:starkhub /srv/stark-pilot-hub-data
sudo systemctl start stark-pilot-hub
```

### 7. 给同事发放接入信息与日常冷备
- 云端新增成员：
  ```bash
  sudo -u starkhub python3 -B -m skill_pilot hub add-member "同事姓名" --data /srv/stark-pilot-hub-data
  ```
- 将 `https://<你的子域名>` 和对应口令点对点私发给同事，在 Stark Pilot / Skill Pilot 的「设置 → 团队分享」填写即可连接（不依赖你的 MBP 开机）。
- 定期从云端拉回一份冷备到本机 MBP：
  ```bash
  sh scripts/hub/cloud/pull-backup.sh user@your-cloud-host /srv/stark-pilot-hub-data
  ```
