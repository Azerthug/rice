-- ───────────────────────────────────────────────
--  Hyprland rice (Lua) for the Framework Laptop 12
--  Colors: scripts/theme.sh (SUPER + W)
-- ───────────────────────────────────────────────

local terminal = "kitty"
local menu     = "~/.config/hypr/scripts/launcher.sh"   -- rofi; at the top of the screen in tablet mode
local files    = "nautilus"
local browser  = "flatpak run app.zen_browser.zen"
local scripts  = "~/.config/hypr/scripts"
local mainMod  = "SUPER"

-- ── Theme colors ───────────────────────────────
-- Written by theme.sh; Bubblegum values if the file doesn't exist yet.
local ok, colors = pcall(dofile, os.getenv("HOME") .. "/.local/state/rice/colors.lua")
if not ok or type(colors) ~= "table" then
    colors = { accent = "rgba(ffbddbff)", accent2 = "rgba(cdb9f5ff)", inactive = "rgba(3f2e39ff)" }
end

-- ── Screen ─────────────────────────────────────
-- FW12: 1920x1200 on 12.2". Scale 1.25 = comfortable.
-- rice_rotate(n) rotates the screen, touch and stylus together (0, 1, 2, 3 = quarter turns).
-- Also called by scripts/autorotate.sh.
function rice_rotate(n)
    hl.monitor({ output = "", mode = "preferred", position = "auto", scale = 1.25, transform = n })
    hl.config({ input = {
        touchdevice = { transform = n, output = "eDP-1" },
        tablet      = { transform = n, output = "eDP-1" },
    } })
end

-- In tablet mode, keep the current rotation when the config is reloaded
local run = os.getenv("XDG_RUNTIME_DIR") or "/tmp"
local function read_state(name)
    local f = io.open(run .. "/" .. name, "r")
    if not f then return nil end
    local s = f:read("*a")
    f:close()
    return s
end
local tablet = read_state("rice-tablet") ~= nil
-- Stylus mode: touch stays off after a reload
hl.config({ input = { touchdevice = { enabled = not (tablet and read_state("rice-stylus") ~= nil) } } })
rice_rotate(tablet and tonumber(read_state("rice-rotation") or "") or 0)

-- ── Environment variables ──────────────────────
hl.env("XCURSOR_SIZE", "24")
hl.env("QT_QPA_PLATFORM", "wayland")
hl.env("MOZ_ENABLE_WAYLAND", "1")
-- SSH keys unlocked once per session (ssh-agent user service, enabled by install.sh)
hl.env("SSH_AUTH_SOCK", run .. "/ssh-agent.socket")
hl.env("XDG_CURRENT_DESKTOP", "Hyprland", true)

-- ── Autostart ──────────────────────────────────
hl.on("hyprland.start", function()
    hl.exec_cmd(scripts .. "/waybar-autohide.sh")      -- also starts Waybar
    hl.exec_cmd(scripts .. "/power-key.sh")            -- the power button goes through the settings below
    hl.exec_cmd(os.getenv("HOME") .. "/.config/hypr/osd/osd.py")   -- volume / brightness bubble
    hl.exec_cmd(scripts .. "/battery-watch.sh")        -- low battery warnings
    hl.exec_cmd(os.getenv("HOME") .. "/.config/hypr/typeahead/typeahead.py")   -- type on an empty workspace = search
    hl.exec_cmd(scripts .. "/nightlight.sh watch")     -- warmer colors in the evening
    hl.exec_cmd("mako")
    hl.exec_cmd("systemctl --user start hyprpolkitagent")  -- admin password windows
    hl.exec_cmd("hypridle")
    hl.exec_cmd(scripts .. "/wallpaper.sh restore")
    hl.exec_cmd(os.getenv("HOME") .. "/.config/hypr/heart/withings.py watch")   -- ScanWatch pulse → beating wallpaper
    hl.exec_cmd("nm-applet --indicator")
    hl.exec_cmd("blueman-applet")      -- Bluetooth pairing and notifications (icon in the bar)
    hl.exec_cmd(scripts .. "/tablet.sh sync")
    hl.exec_cmd("wl-paste --type text --watch cliphist store")
    hl.exec_cmd("wl-paste --type image --watch cliphist store")
    hl.exec_cmd(scripts .. "/autorotate.sh")
end)

-- ── Look and behavior ──────────────────────────
hl.config({
    general = {
        gaps_in = 5,
        gaps_out = 10,
        border_size = 2,
        layout = "dwindle",
        resize_on_border = true,
        col = {
            active_border = { colors = { colors.accent, colors.accent2 }, angle = 45 },
            inactive_border = colors.inactive,
        },
    },

    decoration = {
        rounding = 12,
        active_opacity = 1.0,
        inactive_opacity = 0.94,
        blur = { enabled = true, size = 6, passes = 2, vibrancy = 0.15 },
        shadow = { enabled = true, range = 12, render_power = 3, color = 0x55000000 },
    },

    dwindle = { preserve_split = true },

    misc = {
        force_default_wallpaper = 0,
        disable_hyprland_logo = true,
    },

    input = {
        kb_layout = "fr",
        follow_mouse = 1,
        sensitivity = 0,
        touchpad = {
            natural_scroll = true,
            tap_to_click = true,
            disable_while_typing = true,
            -- false: pressing the bottom-right corner = right click (bottom middle = middle click).
            -- A two-finger tap is a right click too (tap_to_click).
            clickfinger_behavior = false,
        },
    },
})

-- ── Animations ─────────────────────────────────
hl.curve("ease",      { type = "bezier", points = { {0.25, 0.1}, {0.25, 1.0} } })
hl.curve("overshoot", { type = "bezier", points = { {0.05, 0.9}, {0.1, 1.05} } })

hl.animation({ leaf = "windows",    enabled = true, speed = 5, bezier = "overshoot" })
hl.animation({ leaf = "windowsOut", enabled = true, speed = 4, bezier = "ease" })
hl.animation({ leaf = "fade",       enabled = true, speed = 5, bezier = "ease" })
hl.animation({ leaf = "workspaces", enabled = true, speed = 5, bezier = "ease" })
hl.animation({ leaf = "border",     enabled = true, speed = 8, bezier = "ease" })

-- Waybar: soft appearance, sliding in from the top
hl.curve("bar", { type = "bezier", points = { {0.22, 1.0}, {0.36, 1.0} } })
hl.animation({ leaf = "layersIn",  enabled = true, speed = 3, bezier = "bar" })
hl.animation({ leaf = "layersOut", enabled = true, speed = 2, bezier = "bar" })
hl.layer_rule({ name = "waybar-anim", match = { namespace = "^(mini|full)$" }, animation = "slide top" })
-- Wallpaper transition: it animates itself
hl.layer_rule({ name = "bubble", match = { namespace = "^(rice-transition|hyprpaper|mpvpaper)$" }, no_anim = true })

-- ── Touch gestures ─────────────────────────────
-- 3 fingers horizontally: change workspace
hl.gesture({ fingers = 3, direction = "horizontal", action = "workspace" })

-- ── Shortcuts: apps ────────────────────────────
hl.bind(mainMod .. " + Return", hl.dsp.exec_cmd(terminal))
hl.bind(mainMod .. " + space",  hl.dsp.exec_cmd(menu))
hl.bind(mainMod .. " + E",      hl.dsp.exec_cmd(files))
hl.bind(mainMod .. " + B",      hl.dsp.exec_cmd(browser))
hl.bind(mainMod .. " + S",      hl.dsp.exec_cmd(scripts .. "/localsend.sh"))
hl.bind(mainMod .. " + W",      hl.dsp.exec_cmd(scripts .. "/wallpaper-menu.sh"))
hl.bind(mainMod .. " + L",      hl.dsp.exec_cmd(scripts .. "/lock.sh"))
hl.bind(mainMod .. " + Escape", hl.dsp.exec_cmd(scripts .. "/powermenu.sh"))
hl.bind(mainMod .. " + SHIFT + V",
    hl.dsp.exec_cmd("cliphist list | fuzzel --dmenu | cliphist decode | wl-copy"))

-- ── Shortcuts: windows ─────────────────────────
hl.bind(mainMod .. " + Q", hl.dsp.window.close())
hl.bind(mainMod .. " + F", hl.dsp.window.fullscreen({ mode = "fullscreen", action = "toggle" }))
hl.bind(mainMod .. " + V", hl.dsp.window.float({ action = "toggle" }))
hl.bind(mainMod .. " + P", hl.dsp.window.pseudo())
hl.bind(mainMod .. " + J", hl.dsp.layout("togglesplit"))

-- Focus
hl.bind(mainMod .. " + CTRL + left",  hl.dsp.focus({ direction = "left" }))
hl.bind(mainMod .. " + CTRL + right", hl.dsp.focus({ direction = "right" }))
hl.bind(mainMod .. " + CTRL + up",    hl.dsp.focus({ direction = "up" }))
hl.bind(mainMod .. " + CTRL + down",  hl.dsp.focus({ direction = "down" }))
-- Same thing with Alt, easier to reach
for _, dir in ipairs({ "left", "right", "up", "down" }) do
    hl.bind(mainMod .. " + ALT + " .. dir, hl.dsp.focus({ direction = dir }))
end

-- Move the window
hl.bind(mainMod .. " + CTRL + SHIFT + left",  hl.dsp.window.move({ direction = "left" }))
hl.bind(mainMod .. " + CTRL + SHIFT + right", hl.dsp.window.move({ direction = "right" }))
hl.bind(mainMod .. " + CTRL + SHIFT + up",    hl.dsp.window.move({ direction = "up" }))
hl.bind(mainMod .. " + CTRL + SHIFT + down",  hl.dsp.window.move({ direction = "down" }))

-- ── Workspaces ─────────────────────────────────
-- AZERTY keyboard: the number row needs Shift, so we use key codes
-- (code:10 = key "1", up to code:18 = "9").
for i = 1, 9 do
    local key = "code:" .. (9 + i)
    hl.bind(mainMod .. " + " .. key,             hl.dsp.focus({ workspace = i }))
    hl.bind(mainMod .. " + SHIFT + " .. key,     hl.dsp.window.move({ workspace = i }))
end

hl.bind(mainMod .. " + mouse_down", hl.dsp.focus({ workspace = "e+1" }))
hl.bind(mainMod .. " + mouse_up",   hl.dsp.focus({ workspace = "e-1" }))

-- ── 3x3 workspace grid ─────────────────────────
-- SUPER + arrows: right/left = +1/-1, up/down = -3/+3
-- SUPER + SHIFT + arrows: moves the active window with the same logic
-- (Window focus is on SUPER + CTRL + arrows, above.)
local gridMod = "SUPER"
hl.bind(gridMod .. " + right", hl.dsp.exec_cmd(scripts .. "/ws-grid.sh go right"))
hl.bind(gridMod .. " + left",  hl.dsp.exec_cmd(scripts .. "/ws-grid.sh go left"))
hl.bind(gridMod .. " + up",    hl.dsp.exec_cmd(scripts .. "/ws-grid.sh go up"))
hl.bind(gridMod .. " + down",  hl.dsp.exec_cmd(scripts .. "/ws-grid.sh go down"))
hl.bind(gridMod .. " + SHIFT + right", hl.dsp.exec_cmd(scripts .. "/ws-grid.sh move right"))
hl.bind(gridMod .. " + SHIFT + left",  hl.dsp.exec_cmd(scripts .. "/ws-grid.sh move left"))
hl.bind(gridMod .. " + SHIFT + up",    hl.dsp.exec_cmd(scripts .. "/ws-grid.sh move up"))
hl.bind(gridMod .. " + SHIFT + down",  hl.dsp.exec_cmd(scripts .. "/ws-grid.sh move down"))

-- ── Mouse ──────────────────────────────────────
hl.bind(mainMod .. " + mouse:272", hl.dsp.window.drag(),   { mouse = true })
hl.bind(mainMod .. " + mouse:273", hl.dsp.window.resize(), { mouse = true })

-- ── Tablet mode ────────────────────────────────
hl.bind(mainMod .. " + K",         hl.dsp.exec_cmd(scripts .. "/osk.sh"))
hl.bind(mainMod .. " + R",         hl.dsp.exec_cmd(scripts .. "/rotate-lock.sh"))
hl.bind(mainMod .. " + SHIFT + B", hl.dsp.exec_cmd(scripts .. "/waybar-autohide.sh pin"))
hl.bind(mainMod .. " + SHIFT + G", hl.dsp.exec_cmd(scripts .. "/switch-session.sh gnome"))

-- Framework 12 switch: screen folded = tablet mode. SUPER + T to force it.
hl.bind("switch:on:gpio-keys",     hl.dsp.exec_cmd(scripts .. "/tablet.sh on"),  { locked = true })
hl.bind("switch:off:gpio-keys",    hl.dsp.exec_cmd(scripts .. "/tablet.sh off"), { locked = true })
hl.bind(mainMod .. " + T",         hl.dsp.exec_cmd(scripts .. "/tablet.sh toggle"))

-- The on-screen keyboard stays usable on the lock screen
hl.layer_rule({ name = "osk-above-lock", match = { namespace = "osk" }, above_lock = 2 })

-- ── Overview of the 9 workspaces ───────────────
-- Double press on SUPER. hyprexpo plugin, built by hypr/expo/build.sh;
-- only loaded if it was built for this Hyprland version.
local expo = os.getenv("HOME") .. "/.local/state/rice/bin/hyprexpo"
local f = io.open(expo .. ".version", "r")
local built = f and f:read("l") or ""
if f then f:close() end
if built == hl.version() then
    hl.plugin.load(expo .. ".so")
    hl.config({ plugin = { hyprexpo = {
        columns = 3, rows = 3,
        workspace_method = "first 1",         -- always 1 to 9, like the SUPER + arrows grid
        skip_empty = 0, dynamic_grid = 0,
        gaps_in = 10, gaps_out = 40,
        bg_col = colors.inactive,
        border_color_current = colors.accent,
        keynav_enable = 1,
    } } })
    -- SUPER released alone: a first press arms, a second one within 0.4 s opens the view
    local armed = false
    hl.bind("SUPER + Super_L", function()
        if armed then
            armed = false
            hl.plugin.hyprexpo.expo("toggle")
        else
            armed = true
            hl.timer(function() armed = false end, { timeout = 400, type = "oneshot" })
        end
    end, { release = true })
end

-- ── Power button ───────────────────────────────
-- One press: menu. Two presses: restart.
-- The long press (shut down) is handled by hypr/power: this button doesn't tell Hyprland when it is released.
local DOUBLE = 400   -- delay between two presses, in milliseconds
rice_power = { presses = 0, run = function(cmd) hl.exec_cmd(cmd) end }
function rice_power.press()
    local p = rice_power
    p.presses = p.presses + 1
    if p.presses >= 2 then
        p.presses = 0
        p.run("systemctl reboot")
        return
    end
    hl.timer(function()
        if p.presses == 1 then
            p.run("pidof hyprlock || " .. scripts .. "/powermenu.sh")   -- nothing if the screen is locked
        end
        p.presses = 0
    end, { timeout = DOUBLE, type = "oneshot" })
end
-- dont_inhibit: works even when an app (game, virtual machine) has asked for all the shortcuts
hl.bind("XF86PowerOff", function() rice_power.press() end, { locked = true, dont_inhibit = true })

-- ── Screenshots ────────────────────────────────
hl.bind(mainMod .. " + SHIFT + C", hl.dsp.exec_cmd(scripts .. "/colorpick.sh"))     -- color picker
hl.bind(mainMod .. " + SHIFT + S", hl.dsp.exec_cmd(scripts .. "/screenshot.sh"))   -- area right away, options panel on the left
hl.bind("Print",         hl.dsp.exec_cmd('grim -g "$(slurp)" - | wl-copy'))
hl.bind("SHIFT + Print", hl.dsp.exec_cmd('grim ~/Images/capture-$(date +%F-%H%M%S).png'))

-- ── Media keys ─────────────────────────────────
local hold = { locked = true, repeating = true }
-- osd.sh changes the value and shows the bubble (hypr/osd/osd.py)
local osd = scripts .. "/osd.sh "
hl.bind("XF86AudioRaiseVolume",  hl.dsp.exec_cmd(osd .. "volume up"), hold)
hl.bind("XF86AudioLowerVolume",  hl.dsp.exec_cmd(osd .. "volume down"), hold)
hl.bind("XF86AudioMute",         hl.dsp.exec_cmd(osd .. "volume mute"), { locked = true })
hl.bind("XF86AudioMicMute",      hl.dsp.exec_cmd(osd .. "mic mute"), { locked = true })
hl.bind("XF86MonBrightnessUp",   hl.dsp.exec_cmd(osd .. "brightness up"), hold)
hl.bind("XF86MonBrightnessDown", hl.dsp.exec_cmd(osd .. "brightness down"), hold)
hl.bind("XF86AudioPlay",         hl.dsp.exec_cmd("playerctl play-pause"), { locked = true })
hl.bind("XF86AudioNext",         hl.dsp.exec_cmd("playerctl next"), { locked = true })
hl.bind("XF86AudioPrev",         hl.dsp.exec_cmd("playerctl previous"), { locked = true })

-- ── Window rules ───────────────────────────────
hl.window_rule({
    name = "suppress-maximize",
    match = { class = ".*" },
    suppress_event = "maximize",
})
hl.window_rule({
    name = "float-pavucontrol",
    match = { class = "^(org.pulseaudio.pavucontrol)$" },
    float = true,
    size = "800 500",
})
hl.window_rule({
    name = "float-blueman",
    match = { class = "^(blueman-manager)$" },
    float = true,
    size = "720 480",
})
hl.window_rule({
    name = "float-localsend",
    match = { class = "(?i).*localsend.*" },
    float = true,
    size = "900 640",
    center = true,
})
hl.window_rule({
    name = "float-nm-editor",
    match = { class = "^(nm-connection-editor)$" },
    float = true,
})
-- With the mouse captured, Greenlight takes every shortcut and never gives them back
hl.window_rule({
    name = "greenlight-keeps-shortcuts",
    match = { class = "(?i).*greenlight.*" },
    no_shortcuts_inhibit = true,
})

-- Lid: closing it locks and turns the screen off, without suspending (lid.sh).
-- logind must ignore the lid for that, see the README, "Closing the lid".
hl.bind("switch:on:Lid Switch",   hl.dsp.exec_cmd(scripts .. "/lid.sh close"), { locked = true })
hl.bind("switch:off:Lid Switch",  hl.dsp.exec_cmd(scripts .. "/lid.sh open"),  { locked = true })

-- ── Single window = edge to edge ───────────────
-- Alone on its workspace, a window fills the whole screen (no gaps, no border,
-- no rounded corners). As soon as a second one arrives, back to normal tiling.
-- SUPER + F stays the real fullscreen. In tablet mode, the side margins are used
-- for gestures: the rule only applies in laptop mode.
if not tablet then
    hl.workspace_rule({ workspace = "w[tv1]", gaps_out = 0, gaps_in = 0 })
    hl.window_rule({
        name = "seule-bord-a-bord",
        match = { float = false, workspace = "w[tv1]" },
        border_size = 0,
        rounding = 0,
    })
end

-- ── Tablet mode ────────────────────────────────
-- Last, so it overrides the laptop-mode settings.
if tablet then dofile(os.getenv("HOME") .. "/.config/hypr/tablet/tablet.lua") end
