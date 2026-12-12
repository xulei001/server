# SRS Docker 部署包（含每日自动鉴权）

基于 SRS 6.0 的完整流媒体服务器 Docker 部署方案，内置 HTTP Callback 推流鉴权，鉴权码每日自动更新为当天日期的平方。

## 快速启动

```bash
# 1. 修改配置中的公网 IP（替换为新机器的公网 IP）
sed -i 's/candidate 47.108.67.242/candidate <你的公网IP>/' srs/conf/srs.conf

# 2. 构建并启动
docker compose up -d --build

# 3. 查看日志确认启动成功
docker logs srs-server
```

## 目录结构

| 文件/目录 | 说明 |
|-----------|------|
| `Dockerfile` | 基于 CentOS 7，包含 Python3 + SRS 6.0 |
| `docker-compose.yml` | 容器编排配置，默认 host 网络模式 |
| `auth_callback.py` | 推流鉴权回调服务，实时计算当天日期平方作为有效 key |
| `srs/` | SRS 6.0 完整程序、配置及自带播放器页面 |
| `mp.html` | 自定义播放页面 |
| `srswebrtc/` | 当前服务器 SRS WebRTC 配置及页面（非 Docker，直接从运行实例导出） |

## 端口说明

| 端口 | 协议 | 用途 |
|------|------|------|
| 1935 | TCP | RTMP 推流/拉流 |
| 8080 | TCP | HTTP Server（播放器页面、HLS） |
| 1985 | TCP | HTTP API（WHEP/WHIP 信令） |
| 8000 | UDP | WebRTC 媒体流 |

## 推流鉴权

- **鉴权规则**：鉴权码 = 当天日期（YYYYMMDD）的平方
- **今日示例**：20261210² = `410516630664100`
- **推流地址**：`rtmp://<IP>/live/stream?key=410516630664100`
- 鉴权服务在容器内自动运行，每日零点后自动使用新鉴权码，无需手动更新或重启

## srswebrtc 目录说明
该目录包含从当前运行服务器导出的 SRS WebRTC 相关文件，适用于裸机或非 Docker 部署场景：

| 文件 | 来源路径 | 说明 |
|------|----------|------|
| `srs-main.conf` | `/opt/srs/conf/srs.conf` | SRS 主配置文件 |
| `nginx-srs.conf` | `/etc/nginx/conf.d/srs.conf` | Nginx 反向代理配置（WHIP/WHEP → SRS API，静态文件 → SRS HTTP） |
| `index.html` | `/opt/srs/objs/nginx/html/index.html` | 首页 |
| `push.html` | `/opt/srs/objs/nginx/html/push.html` | 推流页面 |
| `play.html` | `/opt/srs/objs/nginx/html/play.html` | 播放页面 |
| `srs.sdk.js` | `/opt/srs/objs/nginx/html/srs.sdk.js` | SRS JavaScript SDK，被上述页面依赖 |

> ⚠️ 注意：此目录文件来自实际运行实例，与根目录 Docker 部署方案相互独立。如用于新环境部署，需根据目标机器 IP 修改 `srs-main.conf` 中的 `candidate` 字段，并确保 Nginx 已正确配置反向代理。

## 注意事项

- 默认使用 `network_mode: host`，无需端口映射，WebRTC 可直接访问宿主机网络
- 如改用 bridge 网络，需取消 `docker-compose.yml` 中 ports 注释，并确保安全组/防火墙放行上述端口
- 修改 `srs/conf/srs.conf` 后重启容器：`docker compose restart`
- 确保目标机器已安装 Docker 和 Docker Compose
