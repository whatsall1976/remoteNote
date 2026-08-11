# 本机部署 (Serve from your Mac, use it on your iPhone)

Run the app on your desktop and open it from your phone over the same Wi-Fi. No VPS,
no domain, nothing to install — macOS already ships with Python.

---

## Quick start

From the project folder:

```bash
# 1. find your Mac's Wi-Fi IP
ipconfig getifaddr en1 || ipconfig getifaddr en0

# 2. start the server (leave this terminal open)
python3 -m http.server 8000 --bind 0.0.0.0
```

Then on the iPhone, open Safari and go to:

```
http://<那个IP>:8000/
```

That's it. The phone must be on the **same Wi-Fi network** as the Mac.

---

## Finding the right IP

⚠️ **On this Mac, Wi-Fi is `en1`, not the usual `en0`.** Don't assume — Macs vary
depending on whether there's a wired/Thunderbolt adapter.

This one-liner always prints the correct address, whichever interface Wi-Fi lives on:

```bash
ipconfig getifaddr $(route -n get default | awk '/interface:/{print $2}')
```

To see it labeled explicitly:

```bash
networksetup -listallhardwareports
```

Look for `Hardware Port: Wi-Fi` and note the `Device:` line under it.

> **This IP will change.** It's handed out by DHCP, so it can differ after a reboot or
> after rejoining the network. If the phone suddenly can't connect, re-check the IP
> first — that's usually all it is. To pin it permanently, reserve the address for your
> Mac's MAC address in your router's DHCP settings.

---

## Starting the server

```bash
cd /Volumes/sandisk/1computer/my_projects/github/GeneralApp/remoteNote
python3 -m http.server 8000 --bind 0.0.0.0
```

`--bind 0.0.0.0` is the part that matters — without it, Python listens only on loopback
and the phone cannot reach it.

Leave that terminal window open. `Ctrl+C` stops the server.

### Verify it's actually serving

In a second terminal:

```bash
curl -I http://127.0.0.1:8000/
```

Expect `HTTP/1.0 200 OK`.

> **Use `127.0.0.1`, not `localhost`, when testing.** `--bind 0.0.0.0` binds IPv4 only,
> but on macOS `localhost` resolves to the IPv6 address `::1` first — so
> `curl http://localhost:8000` fails with a connection error even though the server is
> running perfectly. This is confusing enough that it's worth remembering.

### A note on what gets shared

`python3 -m http.server` serves **the entire folder**, including `.git/`. On your own
home Wi-Fi that's a non-issue. If you're on a network you don't control (café, office,
hotel), serve a clean copy instead:

```bash
mkdir -p /tmp/rn && cp index.html keytest.html /tmp/rn/
python3 -m http.server 8000 --bind 0.0.0.0 --directory /tmp/rn
```

---

## macOS firewall

If the firewall is on, the first launch pops up **"Do you want the application 'Python'
to accept incoming network connections?"** — click **允许 / Allow**. If you miss it or
clicked Deny, fix it in:

设置 → 网络 → 防火墙 → 选项… and allow incoming connections for Python.

Check whether the firewall is even on:

```bash
/usr/libexec/ApplicationFirewall/socketfilterfw --getglobalstate
```

If it says disabled, there's nothing to do.

---

## ⚠️ Plain HTTP disables the screen wake lock

Same caveat as the VPS deployment. The app uses the **Screen Wake Lock API** to keep
your phone awake while the script scrolls, but that API only works in a *secure context*
— `https://` or `localhost`. Over `http://` to a LAN IP it's unavailable.

Nothing breaks and scrolling works normally, but **the phone will dim and lock on its
usual timer** mid-take.

Fix it on the phone side, which is the practical choice for local use:

**设置 → 显示与亮度 → 自动锁定 → 永不**

Remember to set it back afterwards so your battery doesn't suffer.

---

## Add to the Home Screen

Worth doing — it launches without the Safari address bar, so you get the full screen and
no accidental taps on browser chrome.

In Safari: **分享 → 添加到主屏幕**.

---

## Optional: start automatically at login

If you'd rather not run the command every time, register it as a launchd agent — the
macOS equivalent of the systemd unit in `DEPLOY.md`. It starts at login and restarts if
it ever dies.

```bash
mkdir -p ~/Library/LaunchAgents
cat > ~/Library/LaunchAgents/com.local.remotenote.plist <<'EOF'
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN"
  "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>Label</key>
    <string>com.local.remotenote</string>
    <key>ProgramArguments</key>
    <array>
        <string>/usr/bin/python3</string>
        <string>-m</string>
        <string>http.server</string>
        <string>8000</string>
        <string>--bind</string>
        <string>0.0.0.0</string>
        <string>--directory</string>
        <string>/Volumes/sandisk/1computer/my_projects/github/GeneralApp/remoteNote</string>
    </array>
    <key>RunAtLoad</key>
    <true/>
    <key>KeepAlive</key>
    <true/>
    <key>StandardOutPath</key>
    <string>/tmp/remotenote.log</string>
    <key>StandardErrorPath</key>
    <string>/tmp/remotenote.err</string>
</dict>
</plist>
EOF

launchctl load ~/Library/LaunchAgents/com.local.remotenote.plist
```

To stop and remove it:

```bash
launchctl unload ~/Library/LaunchAgents/com.local.remotenote.plist
rm ~/Library/LaunchAgents/com.local.remotenote.plist
```

> Since the project lives on an external volume (`/Volumes/sandisk`), the agent will
> fail at login if that drive isn't mounted yet. If that's annoying, point
> `--directory` at a copy on the internal disk instead.

---

## Troubleshooting

| Symptom | Cause / fix |
|---|---|
| Phone: "Safari cannot open the page" | Wrong IP. Re-run the `ipconfig` one-liner — DHCP changed it. |
| `curl localhost:8000` fails, but server is running | Expected. Use `127.0.0.1` — see the IPv6 note above. |
| Works on Mac, not on phone | You omitted `--bind 0.0.0.0`, or the macOS firewall blocked Python. |
| `Address already in use` | A server is already running on 8000. Reuse it, or `lsof -ti:8000 \| xargs kill` then restart. |
| Phone connects but page is blank/old | Hard-refresh: hold reload in Safari → 请求桌面网站, or close the tab and reopen. |
| Phone on cellular, not Wi-Fi | LAN IPs are unreachable from cellular. Confirm Wi-Fi is actually connected. |
| Guest Wi-Fi network | Many guest networks use AP isolation, which blocks phone→Mac traffic entirely. Use the main network. |
| Mac sleeps, connection dies | Prevent sleep while serving: `caffeinate -i python3 -m http.server 8000 --bind 0.0.0.0` |
| Bluetooth remote works on the desktop but does nothing on the iPad | "Connected" in Bluetooth settings does **not** mean iPadOS bound it as a keyboard. Diagnose in one second: open 备忘录 and tap into a note — if the **full on-screen keyboard appears, no hardware keyboard is bound**. See below. |
| …and the fix for that | Two causes, try in this order. **(1)** Most cheap remotes bond to one host only — turn Bluetooth **off on the desktop**, then retest. **(2)** Put the remote in iOS mode *first*, then on the iPad ⓘ → 忽略此设备 and pair again. Order matters: pairing before switching modes just re-caches the broken binding. |
| Keys show up in `keytest.html` but the player ignores them | Check what each button actually sends. The player only acts on `ArrowUp` (pause/play), `ArrowLeft` (slower), `ArrowRight` (faster) — anything else is dropped. |

---

## Which doc do I want?

- **This file** — testing, rehearsing, or filming at home with the Mac on. Zero setup.
- **`DEPLOY.md`** — always-on VPS you can reach from anywhere, including away from home,
  and the only path that gets you real HTTPS (and therefore a working wake lock).
