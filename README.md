# 遥控提示词 · remoteNote

A teleprompter that runs in your phone's browser and is driven by a cheap Bluetooth
remote — so you can pause and reposition your script without reaching for the screen
while you're on camera.

Two static HTML files. No build step, no dependencies, no backend, no tracking.

> **Heads up:** the app's interface is in **Simplified Chinese**. The code and these docs
> are in English. Nothing else is localised yet.

---

## Why this exists

Phone teleprompter apps mostly want you to tap the screen to pause — which is exactly the
thing you can't do when you're framed in a shot and holding a pose. Those ¥20 Bluetooth
camera-shutter / page-turner remotes show up to the OS as a plain keyboard, so a web page
can just listen for arrow keys. That's the whole idea.

---

## What it does

- **Write visually or paste HTML** — the minimal editor supports bold, italic, text
  colour and font size, with an HTML tab for direct markup and inline images.
- **Fullscreen scrolling player** with a large, readable type scale that adapts to the
  viewport.
- **9 editor-selectable speed steps**, ×0.1 through ×2. At ×1 the script advances 10%
  of the screen height per second.
- **Remote control** for pause and manual up/down scrolling, so your hands stay out of
  frame.
- **Screen wake lock** so the phone doesn't sleep mid-take (see the caveat below).
- **Your script never leaves the device.** It lives in `localStorage`; the server only
  ever sends the page itself.

---

## Try it

It's a static file. Open `index.html` in a browser and it works.

### Editor workflow

1. Write in the **编辑** tab. Select text to make it bold or italic, change its size,
   or choose a colour from the compact toolbar.
2. Switch to **HTML** when you need to edit the generated markup directly or add markup
   such as headings and images. The visual and HTML views stay in sync.
3. Choose a **播放速度** from ×0.1 to ×2. This setting is saved on the device and shown
   in the player, but it is changed from the editor screen.
4. Press **播放** to enter the fullscreen teleprompter. Use the pause and up/down buttons
   on screen, or the equivalent remote keys below.

Both the formatted script and selected speed are restored the next time the page is
opened on the same device.

To use it on your phone, it needs to be served over the network — the two deployment
guides cover that:

| Guide | For |
|---|---|
| [`LOCAL-DEPLOY.md`](LOCAL-DEPLOY.md) | Serve from your own machine over Wi-Fi. Zero setup, uses the Python that already ships with macOS. Best for rehearsing at home. |
| [`DEPLOY.md`](DEPLOY.md) | Always-on VPS, reachable anywhere. Also the only path to real HTTPS. |

---

## Remote control

| Key | Action |
|---|---|
| `↑` `ArrowUp` | pause / resume |
| `←` `ArrowLeft` | scroll up |
| `→` `ArrowRight` | scroll down |

Left and right move the script by a small fixed step without changing the selected
autoplay speed. The player also includes matching ↑ and ↓ buttons for touch control;
speed is deliberately configured on the editor page instead of with the remote.

Remotes vary a lot in what they actually transmit, and many have separate iOS/Android
modes that send **different key codes**. Open **`keytest.html`** and press each button —
it logs the real `key`, `code` and `keyCode`, so you can confirm what you've got before
blaming the app. If your remote sends something other than the three keys above, edit the
`switch` in `index.html` to match.

There's no key binding for exit — leave the player with the ✕ button.

### If the remote does nothing on an iPad or iPhone

Worth knowing before you go hunting through JavaScript: **"Connected" in Bluetooth
settings does not mean iOS bound the device as a keyboard.** The one-second test is to
open Notes and tap into a note — if the *full on-screen keyboard appears*, no hardware
keyboard is bound, and no web page will ever see those keys.

Usual causes: the remote is still bonded to a nearby desktop (most support only one host
at a time), or it's in a host mode iOS won't accept. Full walkthrough in the
[troubleshooting table](LOCAL-DEPLOY.md#troubleshooting).

---

## Caveats worth knowing

- **The wake lock needs a secure context.** The Screen Wake Lock API is unavailable over
  plain `http://` to a bare IP. Everything else still works, but your screen will dim on
  its normal timer. Either set the phone to never auto-lock while filming, or set up
  HTTPS — `DEPLOY.md` shows how to get a real certificate without buying a domain.
- **Your script is per-device and not backed up.** `localStorage` is not synced. Clearing
  site data wipes it. Keep the master copy of anything important somewhere else.
- **The script pane renders raw HTML**, by design. Don't paste markup you don't trust.

---

## Files

| File | Size (gzipped) | |
|---|---|---|
| `index.html` | 14.0 KB (4.4 KB) | The whole app — editor and player |
| `keytest.html` | 6.2 KB (2.7 KB) | Bluetooth remote key inspector |
| `DEPLOY.md` | — | VPS deployment |
| `LOCAL-DEPLOY.md` | — | Local-network deployment + troubleshooting |

One request per page load; everything is inlined. No CDN, no fonts, no analytics.

---

## Browser support

Built for **Safari on iOS/iPadOS** and Chrome on Android, which is where a phone
teleprompter actually gets used. Works in any modern desktop browser too. Wake lock is
Chromium and Safari 16.4+; where it's missing the app degrades quietly.
