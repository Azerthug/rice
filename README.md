<p align="center">
  <img src="docs/banner.svg" alt="bubblegum — Hyprland rice for the Framework Laptop 12" width="100%">
</p>

<p align="center">
  <b>A soft, unobtrusive Hyprland desktop, designed for a convertible.</b><br>
  Nothing on screen when idle · colors that follow the wallpaper · a tablet mode that starts by itself
</p>

<p align="center">
  <a href="#-installation">Installation</a> ·
  <a href="#-shortcuts">Shortcuts</a> ·
  <a href="#-tablet-mode">Tablet</a> ·
  <a href="#-wallpapers-and-themes">Wallpapers</a> ·
  <a href="#-a-wallpaper-that-beats-with-your-heart">Pulse</a> ·
  <a href="#-language">Language</a> ·
  <a href="#-troubleshooting">Troubleshooting</a>
</p>

---

## ✨ At a glance

| | |
|---|---|
| 🫧 **Invisible bar** | No bar when idle. The workspace grid shows for a moment when you switch workspaces, the whole bar when you touch the top of the screen. |
| 🎨 **Living theme** | Colors come from the wallpaper (*Auto*) or from the fixed *Bubblegum* palette, matching the pink Framework 12. Everything follows: bar, terminal, launcher, notifications, lock screen, on-screen keyboard. |
| 🫧 **Bubble transition** | The new wallpaper opens like a soap bubble, from the cursor. |
| 📱 **Tablet mode** | Screen folded back: touch gestures, an island-style keyboard laid over the windows, auto-rotation, stylus. |
| 💓 **Beating wallpaper** | *SKIPPED A BEAT* beats with your pulse, read from a Withings watch. |
| 🌍 **English or French** | Every on-screen text of the rice, switchable from the launcher. |
| 🔀 **GNOME within reach** | One shortcut to go from Hyprland to GNOME, and back. |

### The Bubblegum palette

<p align="center"><img src="docs/palette.svg" alt="Bubblegum palette" width="100%"></p>

### What runs underneath

| Role | Tool |
|---|---|
| Window manager | [Hyprland](https://hyprland.org) (**Lua** config) |
| Bar | Waybar (two bars: `mini` and `full`) |
| Launcher · menus | rofi · fuzzel |
| Terminal | kitty |
| Notifications | mako |
| Lock · idle | hyprlock · hypridle |
| Wallpapers | hyprpaper (images) · mpvpaper (videos) |
| Auto colors | matugen |
| Files | Nautilus, in the theme colors |
| On-screen keyboard | squeekboard |
| Bluetooth | bluez · blueman |
| Panels (quick panel, capture) | python-gobject · gtk3 · gtk-layer-shell (already needed by tablet mode) |

---

## 📦 Installation

On Arch Linux, with an account that can use `sudo`:

```bash
git clone https://github.com/Azerthug/rice.git ~/dotfiles
cd ~/dotfiles && bash install.sh
```

The script:

1. installs the packages with `pacman`;
2. links `~/.config/{hypr,waybar,kitty,fuzzel,mako,rofi}` to this folder with **symlinks**. Editing one edits the other. Existing configs are kept as `*.bak-DATE`;
3. turns Bluetooth on, puts GTK apps in dark mode, applies the Bubblegum theme and sets the language to English.

Then, by hand:

```bash
yay -S mpvpaper                          # animated wallpapers (AUR)
sudo pacman -S rnote                     # stylus notes (optional)
flatpak install flathub org.localsend.localsend_app   # file sharing (SUPER + S)
bash ~/dotfiles/hypr/wallpapers/build.sh # the six wallpapers made with code
bash ~/dotfiles/hypr/goldfish/build.sh   # GOLDFISH
bash ~/dotfiles/hypr/skipped/build.sh    # SKIPPED A BEAT
bash ~/dotfiles/hypr/axolotl/build.sh    # AXOLOTLS
bash ~/dotfiles/hypr/expo/build.sh       # workspace overview (SUPER twice)
```

Log out, then pick **Hyprland** in GDM. The Zen browser (Flatpak `app.zen_browser.zen`) is installed separately.

> [!TIP]
> Never run `yay` with `sudo`: it asks for the password itself when it needs it.

---

## ⌨️ Shortcuts

`SUPER` = the Windows key.

### Apps

| Shortcut | Action |
|---|---|
| <kbd>SUPER</kbd> + <kbd>Enter</kbd> | Terminal |
| <kbd>SUPER</kbd> + <kbd>Space</kbd> | Launcher (rofi: icons in the theme colors, on the right) |
| <kbd>SUPER</kbd> + <kbd>E</kbd> / <kbd>B</kbd> | Files / Browser |
| <kbd>SUPER</kbd> + <kbd>S</kbd> | LocalSend: send files to your phone or another PC |
| <kbd>SUPER</kbd> + <kbd>W</kbd> | Wallpapers and themes |
| <kbd>SUPER</kbd> + <kbd>Shift</kbd> + <kbd>V</kbd> | Clipboard history |
| <kbd>SUPER</kbd> + <kbd>Shift</kbd> + <kbd>C</kbd> | Color picker: click anywhere, the color code (`#ffbddb`) is copied |
| <kbd>SUPER</kbd> + <kbd>L</kbd> | Lock |
| <kbd>SUPER</kbd> + <kbd>Esc</kbd> | Power menu |

### Windows

| Shortcut | Action |
|---|---|
| <kbd>SUPER</kbd> + <kbd>Q</kbd> | Close |
| <kbd>SUPER</kbd> + <kbd>F</kbd> / <kbd>V</kbd> | Fullscreen / Floating |
| *(automatic)* | A window alone on its workspace fills the whole screen, edge to edge; from the second one on, back to tiling |
| <kbd>SUPER</kbd> + <kbd>J</kbd> / <kbd>P</kbd> | Flip the split / Pseudo-tiling |
| <kbd>SUPER</kbd> + <kbd>Alt</kbd> + arrows | Switch window within the workspace |
| <kbd>SUPER</kbd> + <kbd>Ctrl</kbd> + arrows | Switch window (with <kbd>Shift</kbd>: move it) |
| <kbd>SUPER</kbd> + left / right click | Move / Resize with the mouse |

### Workspaces

The workspaces form a **3 × 3 grid**:

```
 1 │ 2 │ 3
───┼───┼───
 4 │ 5 │ 6
───┼───┼───
 7 │ 8 │ 9
```

| Shortcut | Action |
|---|---|
| <kbd>SUPER</kbd> + arrows | Move around the grid (with <kbd>Shift</kbd>: take the window along) |
| <kbd>SUPER</kbd> + <kbd>1</kbd>…<kbd>9</kbd> | Go to a workspace (with <kbd>Shift</kbd>: send the window there) |
| <kbd>SUPER</kbd> twice | Overview of the 9 workspaces (click, or arrows + Enter to pick, Esc to close) |
| <kbd>SUPER</kbd> + scroll wheel | Next / previous workspace |
| 3 fingers on the touchpad | Switch workspace |
| Touchpad right click | Press the bottom-right corner, or tap with two fingers |

The number keys use key codes: on an AZERTY keyboard, no need for <kbd>Shift</kbd>.

### System

| Shortcut | Action |
|---|---|
| <kbd>SUPER</kbd> + <kbd>T</kbd> | Tablet mode (force / leave) |
| <kbd>SUPER</kbd> + <kbd>K</kbd> | On-screen keyboard |
| <kbd>SUPER</kbd> + <kbd>R</kbd> | Lock rotation |
| <kbd>SUPER</kbd> + <kbd>Shift</kbd> + <kbd>B</kbd> | Pin / unpin the bar |
| <kbd>SUPER</kbd> + <kbd>Shift</kbd> + <kbd>G</kbd> | Switch to GNOME |
| Power button | One press: power menu · two presses: restart · long press: shut down (see below) |
| <kbd>SUPER</kbd> + <kbd>Shift</kbd> + <kbd>S</kbd> | Capture: you select an area right away. A thin strip on the left edge of the screen unfolds on hover (or on tap): photo or video, area, window (click on it) or the whole screen. Photos are copied and saved in `~/Images`, videos in `~/Videos` (needs `wf-recorder`). During a video, the same shortcut stops it. Esc cancels |
| <kbd>Print</kbd> | Capture an area, copied to the clipboard |
| <kbd>Shift</kbd> + <kbd>Print</kbd> | Capture the whole screen into `~/Images` |
| Type on an empty workspace | The launcher opens with what you typed already in the search (`hypr/typeahead/typeahead.py`; not in tablet mode) |
| Volume, brightness, media keys | They work, even with the screen locked, and show a small bubble at the bottom of the screen (`hypr/osd/osd.py`) |

The long press needs a small service, installed once. The script tests the button first, and installs nothing if it doesn't work:

```bash
sudo bash ~/dotfiles/hypr/power/install.sh          # add "remove" at the end to uninstall
```

---

## 🩺 Health check

Something stopped working, or you just updated the system? In a terminal:

```bash
ricecheck          # what should run, runs? anything left over?
ricecheck --fix    # also restarts what is missing and removes forgotten copies
```

It checks the Hyprland config, the bar, each background program, leftover copies and a few system settings (disk, charge limit, lid), and says what to do for each problem (`hypr/scripts/doctor.sh`).

## 🫧 The top bar

Hidden by default, it takes **no space** on screen.

- **Switching workspace** shows the grid and the window name for a moment.
- **Touching the top edge** with the mouse, or opening the launcher, shows the whole bar. It stays while the mouse is on it.
- <kbd>SUPER</kbd> + <kbd>Shift</kbd> + <kbd>B</kbd> keeps it shown.
- **Event-driven**: while hidden, the bar uses no CPU. An invisible 1-pixel strip at the top (`hypr/scripts/top-edge.py`) reports the mouse, and Hyprland reports workspace changes and open panels; the cursor is only followed while the whole bar is shown.
- **Only the islands catch the mouse**: a click in the gaps between them reaches the window below. Waybar's window is as wide as the screen, so a small GTK plugin (`waybar/islands.c`, compiled by `waybar-autohide.sh` when it changes) limits its clickable area to the islands.

**Quick panel** (`hypr/quick/quick.py`): a click on sound, brightness, Wi-Fi, Bluetooth, the battery or the bell opens a panel in the theme colors, on the right tab. Clicking again, clicking outside or <kbd>Esc</kbd> closes it.

| Tab | What it does |
|---|---|
| 󰕾 Sound | Volume and microphone (click the icon: mute), choice of output and input: speakers, headphone jack, Bluetooth headphones. Paired headphones that are switched off connect in one click |
| 󰃠 Brightness | Slider (never below 3 %, so the screen never goes black); scrolling on the icon still works |
| 󰤨 Wi-Fi | On/off, networks around (2.4 or 5 GHz band), one-click connection; the password is asked for in the panel |
| 󰂯 Bluetooth | On/off, connect or disconnect, battery, search and pairing of new devices |
| 󰁹 Battery | Charge and time left, power mode (saver / balanced / performance), battery health, **charge limit at 80 %** |
| 󰂚 Notifications | The 30 latest notifications, and **do not disturb** (urgent warnings still show) |

The brightness tab also has the **night light** (`scripts/nightlight.sh`, with hyprsunset): warmer colors right now, or automatically from 21:00 to 7:00. Hours and warmth: `~/.config/rice/nightlight` (`EVENING=21 MORNING=7 TEMP=4000`; 6500 = neutral, lower = warmer). A manual choice stays until the next scheduled change.

The **charge limit** needs a one-time step with sudo (Linux's charge driver refuses to load on Framework laptops unless asked): `sudo bash ~/dotfiles/hypr/power/charge-install.sh` (`remove` at the end to undo).

**Battery warnings** (`scripts/battery-watch.sh`), since the bar is hidden: a short note when you plug in or unplug, "battery low" at 15 %, and an urgent warning at 5 % that stays until you plug in.

On the **lock screen**, what is playing shows at the bottom (only while it plays).

**Closing the lid** locks the session and turns the screen off, **without suspending**: music, downloads and SSH sessions keep going (`hypr/scripts/lid.sh`). Opening it brings back the lock screen. Linux suspends on lid close by default, so it needs a one-time step with sudo:

```bash
sudo mkdir -p /etc/systemd/logind.conf.d
printf '[Login]\nHandleLidSwitch=ignore\nHandleLidSwitchExternalPower=ignore\nHandleLidSwitchDocked=ignore\n' | sudo tee /etc/systemd/logind.conf.d/rice-lid.conf
sudo systemctl kill -s HUP systemd-logind
```

The last line makes logind reread its settings (never `restart` it: that closes the session). To go back to suspending, delete that file and rerun the last line. **Safety net**: if the lid stays closed **10 minutes on battery**, the laptop suspends anyway (so it doesn't drain and warm up in a bag); on the charger it never does. Type `lidsleep` in a terminal to turn the safety net off / on (a notification says which). The delay is `SAFETY_MIN` at the top of `lid.sh`.

"Full settings", at the bottom of the panel, opens the classic app; per-app volume is there (pavucontrol). Right-click on the icon: pavucontrol (sound), nm-connection-editor (Wi-Fi), on/off (Bluetooth); middle-click on Bluetooth: blueman.

### 🎵 The music player

When something plays (Deezer, a YouTube video in Zen or a web app, mpv…), a pill shows the title and the artist next to the clock. Left-click opens the **player** under the clock; right-click is play/pause, middle-click skips to the next track.

The player shows the cover, the title, the progress (when the app gives it: Deezer doesn't), and the controls. With several apps playing, chips at the top switch between them. Keys: <kbd>Space</kbd> play/pause, <kbd>←</kbd>/<kbd>→</kbd> previous/next, <kbd>Esc</kbd> closes.

Under the cover, a **visualizer** listens to what the speakers play and draws its bars with the letters of the song title, while a small axolotl surfs on them and flaps its gills on the bass 🦎. It only listens while the panel is open. Everything is in `hypr/music/`: `bar.py` for the pill, `music.py` for the panel (bar count and size: `COLS, ROWS` at the top of the `Visualizer` class; the axolotl's faces: `draw_axolotl`).

---

## 📱 Tablet mode

It turns on by itself when the screen is folded back, and off when it is unfolded.

| Gesture | Action |
|---|---|
| Swipe from the **top** | Panel: volume, brightness, playback, Bluetooth, tools |
| Swipe from the **bottom** | Leave fullscreen, otherwise open the apps. To leave fullscreen it also reads the touchscreen directly, so it works even in stylus mode (needs `tactile-install.sh`, below) |
| Swipe from the **left / right** | Switch workspace |

- **One window at a time.** The bottom bar gives access to the apps, the windows, the workspaces and the keyboard.
- **Rotation**: the screen, touch and stylus rotate together. Rotation can be locked from the panel.
- **Stylus**: the stylus icon turns touch off so your palm doesn't get in the way. Tap it with the stylus to turn touch back on, or with a short finger tap after running `sudo bash ~/dotfiles/hypr/tablet/tactile-install.sh` once.
- **Keyboard**: island-style keys, laid **over** the windows without squashing them. It also works on the lock screen.
- **Launcher** (Apps button, or SUPER + Space): opens at the top of the screen with big rows, and the keyboard opens below it to search (`hypr/scripts/launcher.sh`).
- **Notes**: if `rnote` or `xournalpp` is installed, a Notes button shows up.

---

## 🎨 Wallpapers and themes

<kbd>SUPER</kbd> + <kbd>W</kbd> opens the menu. It has three tabs; <kbd>Shift</kbd> + <kbd>←</kbd>/<kbd>→</kbd> moves between them.

| Tab | Content |
|---|---|
| **Static** | the images in `~/Pictures/Wallpapers/static` |
| **Animated** | the videos in `~/Pictures/Wallpapers/animated` (needs `mpvpaper`) |
| **Theme** | *Auto* (colors taken from the wallpaper) or *Bubblegum* (fixed palette) |

To add a wallpaper, just drop the file in the right folder.

### The file manager

Files (Nautilus) follows the theme: translucent, blurred background, pill-shaped sidebar, folders in the current color. The style lives in `gtk/style.css`; run `theme.sh apply` afterwards. A window that is already open keeps its old colors until it is reopened.

The launcher (<kbd>SUPER</kbd> + <kbd>Space</kbd>, `rofi/launcher.rasi`) shows each app with its icon **on the far right**, recolored in the theme colors: `hypr/scripts/app-icons.py` turns the usual icons into a gradient (dark → *overlay* color, light → accent) and stores them in a separate icon theme, `Rice-apps`, that only the launcher uses. `theme.sh` runs it again on every color change. After installing a new app, run `~/dotfiles/hypr/scripts/app-icons.py` so it gets a recolored icon too (otherwise it keeps the original one). For more contrasted icons, change `overlay` to `surface` in that script.

The colors also apply to other recent GNOME apps, including in the GNOME session. To go back to the original style, delete the link `~/.config/gtk-4.0/gtk.css`, then run `gsettings reset org.gnome.desktop.interface icon-theme`.

### The Zen browser

Zen's interface and internal pages (settings, new tab) also take the theme colors, **the next time it starts**. Websites and private windows don't change. The style is in `zen/chrome.css` and `zen/content.css`.

These colors take priority over the ones chosen in Zen for each workspace. To remove them, delete the `zen/apply.sh` line from `hypr/scripts/theme.sh`, then delete the `rice-*.css` files from the `chrome` folder of your profile.

### Mail (Thunderbird)

Thunderbird's interface (sidebar, folders, message list, buttons, selection) takes the theme colors, **the next time it starts**. The panes are **translucent** (the wallpaper shows behind, blurred, like in kitty) and the start page (a donation appeal) is replaced by a plain background. The compose window follows the theme too, writing area included (`thunderbird/content.css` only targets that area: this style is never sent with the mail). When the mail dark mode is on (the moon in the message header), received mails are translucent, on a theme veil. With the moon off, they get their original colors back, on a white page. The style is in `thunderbird/chrome.css`: it replaces Thunderbird's color variables rather than each element, to survive its updates better. To remove it: same method as for Zen, with `thunderbird/apply.sh`.

**Translucent mails: one step with sudo.** The frame that shows mails paints an opaque background that no style can remove. A small script that Thunderbird reads at startup (`thunderbird/autoconfig/mozilla.cfg`) gives it the attribute that makes it transparent. It is installed in the program's folder:

```bash
sudo install -m 644 ~/dotfiles/thunderbird/autoconfig/autoconfig.js /usr/lib/thunderbird/defaults/pref/autoconfig.js
sudo install -m 644 ~/dotfiles/thunderbird/autoconfig/mozilla.cfg /usr/lib/thunderbird/mozilla.cfg
```

These are copies (not links): only root can edit them, since this script runs with full rights inside Thunderbird. Thunderbird updates don't erase them. After changing the script in the repo, run these two commands again. To remove everything: `sudo rm /usr/lib/thunderbird/mozilla.cfg /usr/lib/thunderbird/defaults/pref/autoconfig.js`.

### The bubble transition

When you change wallpaper, the new one opens like a **soap bubble** from the cursor. Its highlight takes the theme colors. The program (`hypr/transition/bubble.c`) builds itself the first time.

To change wallpaper without the transition:

```bash
RICE_NO_TRANSITION=1 ~/.config/hypr/scripts/wallpaper.sh set FILE
```

### Wallpapers made with code

Six images generated by `hypr/wallpapers/make.py`: `jellyfish`, `dunes`, `moon`, `attractor`, `relief` and `penrose`.

```bash
bash ~/dotfiles/hypr/wallpapers/build.sh
```

### AXOLOTLS 🦎

A school of ASCII axolotls swimming **in 3D** in the dark, as a perfect 40-second loop: an original creation of the rice, in the same mood as GOLDFISH, but without a single line of its code. `hypr/axolotl/render.py` models each axolotl as a volume (wide flat head, shiny eyes, smile, feathery gills, legs, fins, grooves on the flanks, freckles) and films it with a perspective camera: they come towards you, drift away into the fog, lean into turns and swim in bursts. Their skin is written with the letters of the word "axolotl".

```bash
bash ~/dotfiles/hypr/axolotl/build.sh      # 2 to 5 minutes; creates axolotls.mp4 and axolotls.png
```

To change their colors, size, path or number: the `SCHOOL` list at the end of `render.py` (one line per axolotl: color, size, center and radii of its elliptical path, laps per loop), and the shades in `SKINS` (`pink`, `peach`, `lilac`, `gold`). The smaller `z` is, the closer it passes to the camera.

### JIN2's works

**GOLDFISH** and **SKIPPED A BEAT** are animated ASCII artworks by **JIN2** ([@jin_22ee](https://instagram.com/jin_22ee)). All credit goes to them.

Their licence forbids redistributing them: they are **not** in this repo. The scripts download them from the artist and make the video on your machine.

| Work | Source | Command |
|---|---|---|
| GOLDFISH | [source code](https://github.com/JIN2-ASCII/-JIN2-ASCII/tree/main/GOLDFISH) | `bash ~/dotfiles/hypr/goldfish/build.sh` |
| SKIPPED A BEAT | [source code](https://github.com/JIN2-ASCII/-JIN2-ASCII/tree/main/SKIPPED-A-BEAT) | `bash ~/dotfiles/hypr/skipped/build.sh` |

Both run as perfect loops, with no visible cut.

---

## 💓 A wallpaper that beats with your heart

*SKIPPED A BEAT* comes in two versions:

- **`skipped-a-beat-calm`** always beats at the original speed;
- **`skipped-a-beat`** follows your pulse.

By hand, `heartbeat.sh 72` sets it to 72 beats per minute. The speed changes smoothly and the loop stays perfect.

With a **Withings** watch (ScanWatch 2), `hypr/heart/withings.py` does it by itself: it reads your latest pulse every 10 minutes.

<details>
<summary><b>Connecting your Withings watch (only once)</b></summary>

1. Create an app on [developer.withings.com](https://developer.withings.com). As the callback address, use a page of your own, for example your GitHub page.
2. Put its credentials in `~/.config/rice/withings.json`:
   ```json
   {
     "client_id": "…",
     "client_secret": "…",
     "redirect_uri": "https://…"
   }
   ```
   then protect the file: `chmod 600 ~/.config/rice/withings.json`.
3. Run `~/.config/hypr/heart/withings.py login`, log in, then **copy the address** of the page you land on. The script reads it from the clipboard by itself.
4. To check: `~/.config/hypr/heart/withings.py bpm`.

> [!IMPORTANT]
> This file holds a secret: it stays out of the repo. Never commit it.

The pulse only reaches Withings after the watch **syncs** with the phone app. So the wallpaper follows your recent rhythm, not every single beat.

</details>

---

## 🎮 Playing your Xbox remotely

The console runs the game, the PC displays it. The app is [Greenlight](https://github.com/unknownskl/greenlight), unofficial and open source:

```bash
bash ~/dotfiles/hypr/xbox/install.sh
```

1. On the Xbox, turn on *Settings → Devices & connections → Remote features*.
2. Open **Xbox (Greenlight)** in the launcher and sign in with the same Microsoft account.
3. Plug in or pair a controller, then pick your console.

For less latency: console on Ethernet, PC on 5 GHz Wi-Fi. `hypr/scripts/xbox.sh` works around the package's graphics drivers, which crash on this PC.

### With a keyboard and mouse

Only for games that accept them on Xbox. In *Settings → Input*, turn on **Enable Mouse & Keyboard** and turn off **Enable Keyboard to Gamepad**, then click on the video to capture the mouse (hold `Esc` to release it).

- **Too fast or too slow?** Change `MOUSE_SPEED` at the top of `hypr/xbox/patch.py` (1 to 10), then restart Greenlight.
- `xbox.sh` starts a patched copy of the app (`~/.local/share/rice/greenlight`), rebuilt after each update: slower mouse, and no top bar while the game holds the mouse. The installed app is not modified. If the patch no longer fits a new version, the original app starts instead.
- Greenlight takes all the shortcuts while it holds the mouse, and keeps them afterwards. A window rule in `hypr/hyprland.lua` (`greenlight-keeps-shortcuts`) prevents that, so `SUPER` keeps working. The power button works whatever the app.

---

## 🪟 Websites as apps

A website in its own window, with its icon in the launcher. The login is kept, and links to other sites open in Zen:

```bash
~/dotfiles/webapps/add.sh duolingo https://www.duolingo.com Duolingo \
    https://d35aaqx5ub95lt.cloudfront.net/images/duolingo-touch-icon2.png
~/dotfiles/webapps/add.sh --remove duolingo      # remove it
```

**Ad blocker** (`webapps/adblock.py`), active in all these apps:
- the ad and tracking servers of [Peter Lowe's list](https://pgl.yoyo.org/adservers/) are blocked. The list is downloaded to the PC and refreshed every week;
- on YouTube, whose ads come from its own servers, `youtube.css` hides the banners and `youtube.js` skips video ads, muted while the ad lasts. YouTube changes its site often: if ads come back, these two files need updating.

To run an app without the blocker: `RICE_NO_ADBLOCK=1 ~/dotfiles/webapps/webapp.py NAME ADDRESS`.

**Notifications**: a site can show notifications (WhatsApp messages…) if it asks for them for itself; they go through mako like the others.

Installed here: Duolingo, YouTube, TikTok, Chess.com, Instagram, WhatsApp (`add.sh whatsapp https://web.whatsapp.com WhatsApp https://web.whatsapp.com/apple-touch-icon.png`).

If a site rejects the browser (Outlook on the web shows "OwaBasicUnsupportedException"): add `RICE_WEBAPP_UA=safari` in front of the command (in the `Exec=env RICE_WEBAPP_UA=safari …` line of the app's `.desktop` file). The app then introduces itself as Safari on Mac, which uses the same engine.

In the window: <kbd>Ctrl</kbd> + <kbd>R</kbd> reloads, <kbd>Alt</kbd> + <kbd>←</kbd> goes back. The microphone is allowed for the site itself (pronunciation exercises).

---

## 🌍 Language

The rice speaks **English** by default, or **French**. Open **Language** in the launcher (<kbd>SUPER</kbd> + <kbd>Space</kbd>, type "lang") and pick one. Panels, menus, notifications, the bar and the lock screen follow; a panel that is already open changes the next time it opens.

How it works, to translate something new:

- every on-screen text is written in English in the code and goes through a small `t()` function: `hypr/lib/i18n.py` for Python, `hypr/lib/i18n.sh` for shell scripts;
- the French translations are in `hypr/lib/fr.json`, as `"English text": "French text"`. A text that isn't in the table simply shows in English;
- the choice is stored in `~/.config/rice/lang` (`en` or `fr`); `hypr/scripts/language.sh en|fr` switches from a terminal;
- Waybar can't call `t()`: its few texts go into `~/.local/state/rice/waybar-texts.json`, written by `language.sh`.

Apps (Zen, Thunderbird, Files…) and dates follow the **system** language instead, which is set with `localectl` (sudo).

---

## 🔀 Switching from Hyprland to GNOME

<kbd>SUPER</kbd> + <kbd>Shift</kbd> + <kbd>G</kbd> asks GDM to preselect GNOME, then logs out. Just type your password again.

From GNOME, the command `switch-session hyprland` goes the other way. To make it a shortcut, go to *Settings → Keyboard → Custom Shortcuts*.

---

## 🗂️ What's in the repo

```
dotfiles/
├── install.sh              full installation
├── hypr/
│   ├── hyprland.lua        main config: shortcuts, rules, startup
│   ├── hyprlock.conf       lock screen
│   ├── hypridle.conf       idle and sleep
│   ├── scripts/            bar, theme, wallpapers, tablet, Bluetooth, language…
│   ├── lib/                on-screen texts: t() and the French translations
│   ├── quick/              the bar's quick panel: sound, brightness, Wi-Fi, Bluetooth
│   ├── osd/                volume / brightness bubble
│   ├── typeahead/          typing on an empty workspace opens the launcher
│   ├── music/              the music player: bar pill, panel, visualizer
│   ├── capture/            capture tool: area right away, hidden panel on the left (photo/video)
│   ├── tablet/             tablet mode: interface, gestures, keyboard
│   ├── transition/         the bubble between two wallpapers (C + OpenGL)
│   ├── expo/               workspace overview (hyprexpo plugin)
│   ├── power/              long press on the power button
│   ├── xbox/               Greenlight: play your Xbox remotely
│   ├── heart/              reading the pulse from Withings
│   ├── wallpapers/         the six wallpapers made with code
│   ├── axolotl/            the AXOLOTLS animated wallpaper
│   ├── goldfish/           local render of GOLDFISH
│   └── skipped/            local render of SKIPPED A BEAT
├── waybar/                 the two bars, their style, and islands.c (click-through gaps)
├── webapps/                websites as apps (Duolingo…)
├── thunderbird/            Thunderbird's style (mail)
├── zen/                    the Zen browser's style
├── gtk/                    the file manager's style
├── kitty/ fuzzel/ mako/ rofi/
│   └── kitty/rice.bash     # terminal functions (cmatrix without a rectangle), loaded by ~/.bashrc
└── docs/                   images for this README
```

Generated colors, compiled programs and secrets live **outside the repo**, in `~/.local/state/rice` and `~/.config/rice`.

To retouch the Bubblegum palette, edit `hypr/scripts/theme.sh`.

---

## 💾 Saving a change

After changing the config, send it to GitHub:

```bash
cd ~/dotfiles
git status                          # see what changed
git add -A                          # take everything
git commit -m "what I changed"      # save a version
git push                            # send it to GitHub
```

To undo changes to a file that isn't committed yet: `git restore FILE`.


---

## 🩹 Troubleshooting

<details>
<summary><b>Double-pressing SUPER does nothing anymore</b></summary>

After a Hyprland update, the plugin turns itself off. Rebuild it:

```bash
bash ~/dotfiles/hypr/expo/build.sh
```

If it says no version is checked, the new Hyprland version isn't in the script yet: the compatible commit of [hyprexpo](https://github.com/sandwichfarm/hyprexpo) has to be added to it.
</details>

<details>
<summary><b>A red bar shows up at the top of the screen</b></summary>

Hyprland's Lua config is recent, and an option may have been renamed. The error bar gives the faulty line. You can also run:

```bash
hyprctl configerrors
```

The options that move most often are the touchpad ones (`tap_to_click`, etc.). Check their exact name in the [Hyprland wiki](https://wiki.hyprland.org).
</details>

<details>
<summary><b>The screen rotates the wrong way</b></summary>

In `hypr/scripts/autorotate.sh`, swap the values `1` and `3`.
</details>

<details>
<summary><b>The bar doesn't show anymore</b></summary>

```bash
pkill -f waybar-autohide.sh; pkill waybar
hyprctl dispatch 'hl.dsp.exec_cmd("~/.config/hypr/scripts/waybar-autohide.sh")'
```
</details>

<details>
<summary><b>The wallpaper doesn't beat with my heart anymore</b></summary>

- Check that the watch synced recently with the Withings app.
- Try `~/.config/hypr/heart/withings.py bpm`. If it complains about the login, run `withings.py login` again.
</details>

<details>
<summary><b>What about closing the lid?</b></summary>

No special shortcut: the system goes to sleep, and hypridle locks just before.
</details>

---

## 📄 Licence

The code in this repo is under the [MIT licence](LICENSE): you can copy, change and share it, as long as you keep the licence notice. It doesn't cover what comes from elsewhere:
- JIN2's works, which are not in this repo and stay under their licence;
- `hypr/transition/wlr-layer-shell-unstable-v1.xml`, under its own licence (stated in the file);
- the hyprexpo plugin, downloaded at build time (BSD-3 licence).

---

<p align="center">
  <sub>Made with 🩷 on a Framework Laptop 12 Bubblegum · ASCII works by <a href="https://instagram.com/jin_22ee">JIN2</a></sub>
</p>
