# 部署指南 (Deploy on a VPS, IP only, no domain / no SSL)

## Resource footprint — the short answer

This guide deploys the static editor and player. The workspace prompt library is
available with the separate [local server](LOCAL-DEPLOY.md).

| | |
|---|---|
| `index.html` | 21 KB (6.3 KB gzipped) |
| `keytest.html` | 6.2 KB (2.7 KB gzipped) |
| Requests per editor load | 2, including workspace server detection |
| Editor HTML transfer | ~6.3 KB with gzip |
| Server CPU while you use it | **zero** |
| Server RAM | ~3–10 MB (one nginx worker) |
| Disk for the two pages | ~27 KB |

The important part: **your script text never touches the server.** It's stored in the
browser's `localStorage`, and all scrolling/timing runs in your phone's JS. After the
page loads, a two-hour teleprompter session generates **no server traffic at
all**. You could serve a thousand people a day off the cheapest VPS tier and not notice.

It will not meaningfully affect anything else running on that box.

---

## ⚠️ Read this first: plain HTTP disables the screen wake lock

The app calls the **Screen Wake Lock API** to stop your phone from sleeping mid-take.
That API is *secure-context only* — it exists on `https://` and on `localhost`, and is
**silently unavailable over `http://` to a bare IP address**.

The app degrades gracefully (nothing crashes, scrolling still works), but **your phone
screen will dim and lock on its normal timer** while you're filming. For your use case
that matters.

Pick one:

- **Simplest:** set the phone to never auto-lock while filming.
  iOS: 设置 → 显示与亮度 → 自动锁定 → 永不.
  Android: 设置 → 显示 → 息屏时间 → 最长 (or enable developer "stay awake").
- **Proper fix, still no domain purchase:** use a free wildcard-DNS hostname that
  resolves to your IP, then get a real Let's Encrypt cert for it. See
  [Optional: real HTTPS without buying a domain](#optional-real-https-without-buying-a-domain)
  at the bottom. Takes about 5 minutes.

Everything else — fullscreen, `localStorage`, the Bluetooth arrow keys — works fine
over plain HTTP.

---

## Before you start: check what's already on port 80

You said this is a production server, so **don't assume port 80 is free.** Check:

```bash
sudo ss -tlnp | grep -E ':(80|8080)\s'
```

- **Nothing returned** → port 80 is free, use Option A below.
- **nginx already running** → skip the install, just add the site config in Option A.
- **Apache / something else owns port 80** → do *not* install nginx on top of it.
  Use Option B, or serve nginx on port 8080.

---

## Option A — nginx (recommended for a production box)

nginx is already a systemd service, so persistence and restart-on-boot come free.

### 1. Install

```bash
sudo apt update && sudo apt install -y nginx     # Debian/Ubuntu
# sudo dnf install -y nginx                      # RHEL/Rocky/Alma
```

### 2. Put the files somewhere nginx can read

Deploy to a dedicated directory — **not** the git checkout, so the `.git` folder is
never web-exposed.

```bash
sudo mkdir -p /var/www/remotenote
sudo git clone https://github.com/whatsall1976/remoteNote.git /opt/remoteNote
sudo cp /opt/remoteNote/index.html /opt/remoteNote/keytest.html /var/www/remotenote/
sudo chown -R www-data:www-data /var/www/remotenote     # nginx:nginx on RHEL
```

### 3. Site config

```bash
sudo tee /etc/nginx/sites-available/remotenote >/dev/null <<'EOF'
server {
    listen 8080 default_server;
    listen [::]:8080 default_server;

    root /var/www/remotenote;
    index index.html;

    # HTML changes often and is tiny — don't let phones cache a stale copy
    location ~* \.html$ {
        add_header Cache-Control "no-cache";
    }

    location / {
        try_files $uri $uri/ =404;
    }

    gzip on;
    gzip_types text/html text/css application/javascript;

    access_log /var/log/nginx/remotenote.access.log;
}
EOF

sudo ln -s /etc/nginx/sites-available/remotenote /etc/nginx/sites-enabled/
```

> Change `8080` to `80` **only** if nothing else is using port 80. If you use `80`,
> also run `sudo rm /etc/nginx/sites-enabled/default` first, or you'll get a
> `duplicate default server` error.
>
> On RHEL/Rocky there is no `sites-available`; write the file to
> `/etc/nginx/conf.d/remotenote.conf` and skip the symlink.

### 4. Test the config, then reload

```bash
sudo nginx -t          # must say "syntax is ok" / "test is successful"
sudo systemctl reload nginx
sudo systemctl enable nginx     # survive reboot
```

### 5. Verify

```bash
curl -I http://127.0.0.1:8080/
```

Expect `HTTP/1.1 200 OK`.

---

## Option B — standalone systemd unit (no nginx)

Use this if port 80 is taken by something you don't want to touch, or you'd rather not
add nginx to the box at all. This runs Python's built-in static server under systemd.

**Be honest about the tradeoff:** `python3 -m http.server` is single-threaded and has no
hardening or rate limiting. For one person driving a teleprompter it is completely fine.
Do not put it in front of untrusted public traffic if you can use nginx instead.

### 1. Files

```bash
sudo mkdir -p /var/www/remotenote
sudo git clone https://github.com/whatsall1976/remoteNote.git /opt/remoteNote
sudo cp /opt/remoteNote/index.html /opt/remoteNote/keytest.html /var/www/remotenote/
```

The `--directory` flag below confines the server to that folder. This matters: pointing
it at the git checkout instead would serve your entire `.git/` directory over the web.

### 2. The unit file

```bash
sudo tee /etc/systemd/system/remotenote.service >/dev/null <<'EOF'
[Unit]
Description=遥控提示词 static site
After=network.target

[Service]
ExecStart=/usr/bin/python3 -m http.server 8080 --bind 0.0.0.0 --directory /var/www/remotenote
Restart=always
RestartSec=3

# run as an ephemeral unprivileged user, no account to manage
DynamicUser=yes

# hardening: it only ever needs to read one folder
ProtectSystem=strict
ProtectHome=yes
PrivateTmp=yes
PrivateDevices=yes
NoNewPrivileges=yes
ReadOnlyPaths=/var/www/remotenote

[Install]
WantedBy=multi-user.target
EOF
```

### 3. Enable and start

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now remotenote
```

`enable` makes it start on boot; `Restart=always` brings it back if it ever dies. Those
two together are what "persistent" means here.

### 4. Verify it's actually up

```bash
systemctl status remotenote --no-pager
curl -I http://127.0.0.1:8080/
```

Check the logs any time with:

```bash
journalctl -u remotenote -f
```

> **Ports below 1024:** `DynamicUser=yes` runs unprivileged, so binding port 80 will
> fail with `Permission denied`. If you truly need port 80, add
> `AmbientCapabilities=CAP_NET_BIND_SERVICE` to the `[Service]` block. Port 8080 avoids
> the whole issue.

---

## Open the firewall

```bash
sudo ufw allow 8080/tcp && sudo ufw reload            # Ubuntu/Debian
# sudo firewall-cmd --add-port=8080/tcp --permanent \
#   && sudo firewall-cmd --reload                     # RHEL/Rocky
```

If your VPS provider has its own firewall / security group (AWS, Aliyun, Tencent, DO,
Hetzner), you must open the port **there as well** — this is the single most common
reason "it works with curl on the server but not from my phone."

---

## Use it

On your phone:

```
http://YOUR_SERVER_IP:8080/            → the teleprompter
http://YOUR_SERVER_IP:8080/keytest.html → the remote key inspector
```

Open `keytest.html` whenever a remote misbehaves — it logs the real `key` / `code` /
`keyCode` for every button, which is the only reliable way to tell "the OS isn't
delivering anything" apart from "it sends keys the player doesn't map." The
troubleshooting table in [`LOCAL-DEPLOY.md`](LOCAL-DEPLOY.md#troubleshooting) covers the
iPadOS pairing trap in particular: **"Connected" in Bluetooth settings does not mean the
remote is bound as a keyboard.**

Add it to your home screen so it opens without browser chrome:
Safari 分享 → 添加到主屏幕.

Remember your script lives in that browser's `localStorage` — it's per-device, and it's
not synced or backed up anywhere. Keep the master copy of anything important elsewhere.

---

## Updating after you change the code

```bash
sudo git -C /opt/remoteNote pull
sudo cp /opt/remoteNote/*.html /var/www/remotenote/
```

Static files, so **no restart is needed** for either option — nginx and the Python
server both read from disk per request. Just hard-refresh the phone.

---

## Optional: real HTTPS without buying a domain

This restores the screen wake lock. `sslip.io` is free wildcard DNS: any hostname of the
form `<your-ip>.sslip.io` resolves to that IP, and Let's Encrypt will issue a normal
cert for it.

With **Option A (nginx)** running on port **80**:

```bash
sudo apt install -y certbot python3-certbot-nginx
sudo certbot --nginx -d 203.0.113.45.sslip.io      # ← your real IP, dots and all
```

Certbot edits the nginx config, gets the cert, and installs a systemd timer for renewal.
Then use `https://203.0.113.45.sslip.io/` on the phone — no warnings, wake lock active.

Requires port 80 reachable from the internet for the ACME challenge, and only works with
Option A. Skip it if the auto-lock setting is good enough for you.
