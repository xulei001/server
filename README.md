# SRS WebRTC 流媒体服务器部署包

基于 SRS 6.0 的裸机/非 Docker 部署方案，支持 RTMP 推流、WebRTC 推拉流、HTTP-FLV 播放，通过 Nginx 反向代理统一入口。

## 文件清单

| 文件 | 用途 | 部署目标路径 |
|------|------|-------------|
| `srs-main.conf` | SRS 主配置文件 | `/opt/srs/conf/srs.conf` |
| `nginx-srs.conf` | Nginx 反向代理配置 | `/etc/nginx/conf.d/srs.conf` |
| `index.html` | 首页（导航） | `/opt/srs/objs/nginx/html/index.html` |
| `push.html` | WebRTC/RTMP 推流页面 | `/opt/srs/objs/nginx/html/push.html` |
| `play.html` | WebRTC/HTTP-FLV 播放页面 | `/opt/srs/objs/nginx/html/play.html` |
| `srs.sdk.js` | SRS JavaScript SDK | `/opt/srs/objs/nginx/html/srs.sdk.js` |
| `3e10017492ac4bb9849b3890deb8f1b1.txt` | 微信公众号域名验证文件 | `/opt/srs/objs/nginx/html/3e10017492ac4bb9849b3890deb8f1b1.txt` |

## 前置条件

- Linux 服务器（CentOS 7+/Ubuntu 18.04+）
- 已安装 SRS 6.0（默认安装路径 `/opt/srs`）
- 已安装 Nginx
- 安全组/防火墙已放行以下端口：

| 端口 | 协议 | 用途 |
|------|------|------|
| 80 | TCP | Nginx HTTP 入口（推流/播放页面、WHIP/WHEP 信令） |
| 1935 | TCP | RTMP 推流/拉流 |
| 8000 | UDP | WebRTC 媒体流 |
| 1985 | TCP | SRS HTTP API（仅本机访问，Nginx 反代） |
| 8080 | TCP | SRS HTTP Server（仅本机访问，Nginx 反代） |

## 部署步骤

### 1. 修改 SRS 配置中的公网 IP

**这是最关键的一步**。`candidate` 字段必须填写服务器的**公网 IP**，否则 WebRTC 无法建立连接。

```bash
# 将 47.108.174.149 替换为你的服务器公网 IP
sed -i 's/candidate       47.108.174.149/candidate       <你的公网IP>/' srs-main.conf
```

### 2. 复制文件到目标路径

```bash
# SRS 配置
cp srs-main.conf /opt/srs/conf/srs.conf

# Nginx 配置
cp nginx-srs.conf /etc/nginx/conf.d/srs.conf

# 前端页面和 SDK
cp index.html push.html play.html srs.sdk.js /opt/srs/objs/nginx/html/
```

### 3. 修改 Nginx 配置中的后端地址

当前 `nginx-srs.conf` 中静态文件代理指向 `http://10.255.0.2:8080`，这是原服务器的内网 IP。**新环境需改为 `127.0.0.1`**：

```bash
sed -i 's/proxy_pass http:\/\/10.255.0.2:8080/proxy_pass http:\/\/127.0.0.1:8080/' /etc/nginx/conf.d/srs.conf
```

> ⚠️ 如果 SRS HTTP Server 监听地址不是默认的 `0.0.0.0:8080`，请同步修改此处。

### 4. 测试并重载 Nginx

```bash
nginx -t && nginx -s reload
```

### 5. 重启 SRS

```bash
# systemd 方式
systemctl restart srs

# 或手动启动（前台模式，与配置中 daemon off 一致）
cd /opt/srs && ./objs/srs -c conf/srs.conf
```

## 配置详解

### srs-main.conf 关键参数

```
listen              1935;      # RTMP 监听端口
max_connections     100;       # 最大并发连接数
daemon              off;       # 前台运行（配合 systemd 或容器）
srs_log_tank        console;   # 日志输出到控制台

rtc_server {
    enabled         on;
    listen          8000;      # WebRTC UDP 端口
    candidate       47.108.174.149;  # ⚠️ 必须改为你的公网 IP
}

http_api {
    enabled         on;
    listen          1985;      # HTTP API（WHIP/WHEP 信令）
}

http_server {
    enabled         on;
    listen          8080;      # 静态文件服务（播放器页面）
    dir             ./objs/nginx/html;
}

vhost __defaultVhost__ {
    rtc {
        enabled     on;
        rtmp_to_rtc on;        # RTMP 推流转 WebRTC 播放
        rtc_to_rtmp on;        # WebRTC 推流转 RTMP 播放
    }
    http_remux {
        enabled     on;        # 启用 HTTP-FLV 转封装
    }
    hls {
        enabled     off;       # HLS 已关闭，如需开启改为 on
    }
}
```

### nginx-srs.conf 反向代理逻辑

```
location /rtc/v1/ {
    proxy_pass http://127.0.0.1:1985;   # WHIP/WHEP 信令 → SRS API
    proxy_request_buffering off;         # WebRTC 信令需要关闭缓冲
}

location / {
    proxy_pass http://127.0.0.1:8080;   # 其他请求 → SRS HTTP Server（静态页面）
}
```

> 💡 Nginx 作为统一入口（80 端口），将信令和静态文件分别转发到 SRS 的内部端口，避免直接暴露 1985/8080。

## 使用方式

### 推流

- **WebRTC 推流**：访问 `http://<公网IP>/push.html`，浏览器端 WHIP 推流
- **RTMP 推流**：`rtmp://<公网IP>/live/stream`（OBS、FFmpeg 等）

### 播放

- **WebRTC 播放**：访问 `http://<公网IP>/play.html`，浏览器端 WHEP 播放
- **HTTP-FLV 播放**：`http://<公网IP>/live/stream.flv`
- **首页导航**：访问 `http://<公网IP>/`

## 常见问题排查

| 现象 | 可能原因 | 解决方法 |
|------|----------|----------|
| WebRTC 无法连接 | candidate 未改为公网 IP | 修改 srs.conf 中 candidate 并重启 SRS |
| 页面 502 | Nginx 后端地址错误 | 确认 proxy_pass 指向 127.0.0.1:8080 |
| 推流成功但播放黑屏 | rtmp_to_rtc 未开启 | 检查 vhost 中 rtc.rtmp_to_rtc 为 on |
| 端口不通 | 安全组未放行 | 放行 80/TCP、1935/TCP、8000/UDP |
| SRS 启动失败 | 配置语法错误 | 查看控制台日志，检查 srs.conf 格式 |

## 验证部署

```bash
# 检查 SRS 进程
ps aux | grep srs

# 检查端口监听
ss -tlnp | grep -E '1935|1985|8080|80'
ss -ulnp | grep 8000

# 测试 HTTP API
curl http://127.0.0.1:1985/api/v1/versions

# 测试页面可访问
curl -I http://127.0.0.1/index.html
```
