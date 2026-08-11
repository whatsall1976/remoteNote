# 遥控提示词 · remoteNote

A teleprompter that runs in your phone's browser and is driven by a cheap Bluetooth
remote — so you can start, pause and re-pace your script without ever reaching for the
screen while you're on camera.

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

- **Write or paste HTML** — the script pane accepts real markup, so bold, headings and
  inline images all render in the prompter. Source/preview tabs let you check it first.
- **Fullscreen scrolling player** with a large, readable type scale that adapts to the
  viewport.
- **9 speed steps**, ×0.1 through ×2. At ×1 the script advances 10% of the screen height
  per second.
- **Remote control** for pause and speed, so your hands stay out of frame.
- **Screen wake lock** so the phone doesn't sleep mid-take (see the caveat below).
- **Your script never leaves the device.** It lives in `localStorage`; the server only
  ever sends the page itself.

---

## Try it

It's a static file. Open `index.html` in a browser and it works.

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
| `←` `ArrowLeft` | slower |
| `→` `ArrowRight` | faster |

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
| `index.html` | 9.9 KB (3.4 KB) | The whole app — editor and player |
| `keytest.html` | 6.2 KB (2.7 KB) | Bluetooth remote key inspector |
| `DEPLOY.md` | — | VPS deployment |
| `LOCAL-DEPLOY.md` | — | Local-network deployment + troubleshooting |

One request per page load; everything is inlined. No CDN, no fonts, no analytics.

---

## Browser support

Built for **Safari on iOS/iPadOS** and Chrome on Android, which is where a phone
teleprompter actually gets used. Works in any modern desktop browser too. Wake lock is
Chromium and Safari 16.4+; where it's missing the app degrades quietly.
