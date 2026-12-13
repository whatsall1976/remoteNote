# 遥控提示词 · remoteNote

A teleprompter that runs in your phone's browser and is driven by a cheap Bluetooth
remote — so you can pause and reposition your script without reaching for the screen
while you're on camera.

Two standalone HTML pages and an optional workspace server using Python's standard
library. No build step or tracking.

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
- **Browser drafts** are restored on the same device. The workspace server adds a
  library of named HTML files under the repo's gitignored `.prompts/` directory.

---

## Try it

Open `index.html` directly for the editor and player. For the workspace prompt library,
run `python3 server.py` from the repo and open `http://127.0.0.1:8000/`.

**新建** starts a blank draft. **保存** names a new prompt or updates the one you're
editing. Select a saved prompt and press **加载** to open it or **删除** to remove it.
If you delete the prompt you're editing, its content stays in the editor as an unnamed
draft. The server creates `.prompts/` on the first save.

### Editor workflow

1. Write in the **编辑** tab. Select text to make it bold or italic, change its size,
   or choose a colour from the compact toolbar.
2. Switch to **HTML** when you need to edit the generated markup directly or add markup
   such as headings and images. The visual and HTML views stay in sync.
3. Choose a **播放速度** from ×0.1 to ×2. This setting is saved on the device and shown
   in the player, but it is changed from the editor screen.
4. Press **播放** to enter the fullscreen teleprompter. Use the pause and up/down buttons
   on screen, or the equivalent remote keys below.

The current draft and selected speed are restored the next time the same browser opens
the same address.

To use it on your phone, it needs to be served over the network — the two deployment
guides cover that:

| Guide | For |
|---|---|
| [`LOCAL-DEPLOY.md`](LOCAL-DEPLOY.md) | Serve from your own machine over Wi-Fi with the workspace prompt library. |
| [`DEPLOY.md`](DEPLOY.md) | Deploy the static editor and player on an always-on VPS. |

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
- Clearing browser site data removes the current draft. Named workspace prompts live
  on the machine running `server.py`; back up `.prompts/` separately from Git.
- **The script pane renders raw HTML**, by design. Don't paste markup you don't trust.

---

## Files

| File | Purpose |
|---|---|
| `index.html` | Editor and player |
| `keytest.html` | Bluetooth remote key inspector |
| `server.py` | Local HTTP server for the workspace prompt library |
| `DEPLOY.md` | VPS deployment |
| `LOCAL-DEPLOY.md` | Local-network deployment and troubleshooting |

---

## Browser support

Built for **Safari on iOS/iPadOS** and Chrome on Android, which is where a phone
teleprompter actually gets used. Works in any modern desktop browser too. Wake lock is
Chromium and Safari 16.4+; where it's missing the app degrades quietly.
