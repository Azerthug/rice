-- ───────────────────────────────────────────────
--  Hyprland rice (Lua) pour Framework Laptop 12
--  Couleurs : scripts/theme.sh (SUPER + W)
-- ───────────────────────────────────────────────

local terminal = "kitty"
local menu     = "rofi -show drun -theme ~/.config/rofi/launcher.rasi"
local files    = "nautilus"
local browser  = "flatpak run app.zen_browser.zen"
local scripts  = "~/.config/hypr/scripts"
local mainMod  = "SUPER"

-- ── Couleurs du thème ──────────────────────────
-- Écrites par theme.sh ; valeurs Bubblegum si le fichier n'existe pas encore.
local ok, colors = pcall(dofile, os.getenv("HOME") .. "/.local/state/rice/colors.lua")
if not ok or type(colors) ~= "table" then
    colors = { accent = "rgba(ffbddbff)", accent2 = "rgba(cdb9f5ff)", inactive = "rgba(3f2e39ff)" }
end

-- ── Écran ──────────────────────────────────────
-- FW12 : 1920x1200 sur 12,2". Échelle 1.25 = confortable.
-- rice_rotate(n) tourne l'écran, le tactile et le stylet ensemble (0, 1, 2, 3 = quarts de tour).
-- Appelée aussi par scripts/autorotate.sh.
function rice_rotate(n)
    hl.monitor({ output = "", mode = "preferred", position = "auto", scale = 1.25, transform = n })
    hl.config({ input = {
        touchdevice = { transform = n, output = "eDP-1" },
        tablet      = { transform = n, output = "eDP-1" },
    } })
end

-- En mode tablette, on garde la rotation en cours quand la config est rechargée
local run = os.getenv("XDG_RUNTIME_DIR") or "/tmp"
local function read_state(name)
    local f = io.open(run .. "/" .. name, "r")
    if not f then return nil end
    local s = f:read("*a")
    f:close()
    return s
end
local tablet = read_state("rice-tablet") ~= nil
-- Mode stylet : le tactile reste coupé après un rechargement
hl.config({ input = { touchdevice = { enabled = not (tablet and read_state("rice-stylus") ~= nil) } } })
rice_rotate(tablet and tonumber(read_state("rice-rotation") or "") or 0)

-- ── Variables d'environnement ──────────────────
hl.env("XCURSOR_SIZE", "24")
hl.env("QT_QPA_PLATFORM", "wayland")
hl.env("MOZ_ENABLE_WAYLAND", "1")
hl.env("XDG_CURRENT_DESKTOP", "Hyprland", true)

-- ── Autostart ──────────────────────────────────
hl.on("hyprland.start", function()
    hl.exec_cmd(scripts .. "/waybar-autohide.sh")      -- lance aussi Waybar
    hl.exec_cmd(scripts .. "/power-key.sh")            -- le bouton d'alimentation passe par les réglages plus bas
    hl.exec_cmd("mako")
    hl.exec_cmd("systemctl --user start hyprpolkitagent")  -- fenêtres de mot de passe admin
    hl.exec_cmd("hypridle")
    hl.exec_cmd(scripts .. "/wallpaper.sh restore")
    hl.exec_cmd(os.getenv("HOME") .. "/.config/hypr/heart/withings.py watch")   -- pouls ScanWatch → fond qui bat
    hl.exec_cmd("nm-applet --indicator")
    hl.exec_cmd("blueman-applet")      -- appairage et notifications Bluetooth (icône dans la barre)
    hl.exec_cmd(scripts .. "/tablet.sh sync")
    hl.exec_cmd("wl-paste --type text --watch cliphist store")
    hl.exec_cmd("wl-paste --type image --watch cliphist store")
    hl.exec_cmd(scripts .. "/autorotate.sh")
end)

-- ── Apparence et comportement ──────────────────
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
            clickfinger_behavior = true,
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

-- Barre Waybar : apparition douce, en glissement depuis le haut
hl.curve("bar", { type = "bezier", points = { {0.22, 1.0}, {0.36, 1.0} } })
hl.animation({ leaf = "layersIn",  enabled = true, speed = 3, bezier = "bar" })
hl.animation({ leaf = "layersOut", enabled = true, speed = 2, bezier = "bar" })
hl.layer_rule({ name = "waybar-anim", match = { namespace = "^(mini|full)$" }, animation = "slide top" })
-- Transition de fond d'écran : elle s'anime elle-même
hl.layer_rule({ name = "bulle", match = { namespace = "^(rice-transition|hyprpaper|mpvpaper)$" }, no_anim = true })

-- ── Gestes tactiles ────────────────────────────
-- 3 doigts horizontalement : changer d'espace de travail
hl.gesture({ fingers = 3, direction = "horizontal", action = "workspace" })

-- ── Raccourcis : applis ────────────────────────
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

-- ── Raccourcis : fenêtres ──────────────────────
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
-- Même chose avec Alt, plus facile à atteindre
for _, dir in ipairs({ "left", "right", "up", "down" }) do
    hl.bind(mainMod .. " + ALT + " .. dir, hl.dsp.focus({ direction = dir }))
end

-- Déplacer la fenêtre
hl.bind(mainMod .. " + CTRL + SHIFT + left",  hl.dsp.window.move({ direction = "left" }))
hl.bind(mainMod .. " + CTRL + SHIFT + right", hl.dsp.window.move({ direction = "right" }))
hl.bind(mainMod .. " + CTRL + SHIFT + up",    hl.dsp.window.move({ direction = "up" }))
hl.bind(mainMod .. " + CTRL + SHIFT + down",  hl.dsp.window.move({ direction = "down" }))

-- ── Espaces de travail ─────────────────────────
-- Clavier AZERTY : la rangée de chiffres demande Maj, donc on passe par
-- les codes de touches (code:10 = touche "1", jusqu'à code:18 = "9").
for i = 1, 9 do
    local key = "code:" .. (9 + i)
    hl.bind(mainMod .. " + " .. key,             hl.dsp.focus({ workspace = i }))
    hl.bind(mainMod .. " + SHIFT + " .. key,     hl.dsp.window.move({ workspace = i }))
end

hl.bind(mainMod .. " + mouse_down", hl.dsp.focus({ workspace = "e+1" }))
hl.bind(mainMod .. " + mouse_up",   hl.dsp.focus({ workspace = "e-1" }))

-- ── Grille 3x3 d'espaces de travail ────────────
-- SUPER + flèches : droite/gauche = +1/-1, haut/bas = -3/+3
-- SUPER + MAJ + flèches : déplace la fenêtre active en suivant la même logique
-- (Le focus des fenêtres est sur SUPER + CTRL + flèches, plus haut.)
local gridMod = "SUPER"
hl.bind(gridMod .. " + right", hl.dsp.exec_cmd(scripts .. "/ws-grid.sh go right"))
hl.bind(gridMod .. " + left",  hl.dsp.exec_cmd(scripts .. "/ws-grid.sh go left"))
hl.bind(gridMod .. " + up",    hl.dsp.exec_cmd(scripts .. "/ws-grid.sh go up"))
hl.bind(gridMod .. " + down",  hl.dsp.exec_cmd(scripts .. "/ws-grid.sh go down"))
hl.bind(gridMod .. " + SHIFT + right", hl.dsp.exec_cmd(scripts .. "/ws-grid.sh move right"))
hl.bind(gridMod .. " + SHIFT + left",  hl.dsp.exec_cmd(scripts .. "/ws-grid.sh move left"))
hl.bind(gridMod .. " + SHIFT + up",    hl.dsp.exec_cmd(scripts .. "/ws-grid.sh move up"))
hl.bind(gridMod .. " + SHIFT + down",  hl.dsp.exec_cmd(scripts .. "/ws-grid.sh move down"))

-- ── Souris ─────────────────────────────────────
hl.bind(mainMod .. " + mouse:272", hl.dsp.window.drag(),   { mouse = true })
hl.bind(mainMod .. " + mouse:273", hl.dsp.window.resize(), { mouse = true })

-- ── Mode tablette ──────────────────────────────
hl.bind(mainMod .. " + K",         hl.dsp.exec_cmd(scripts .. "/osk.sh"))
hl.bind(mainMod .. " + R",         hl.dsp.exec_cmd(scripts .. "/rotate-lock.sh"))
hl.bind(mainMod .. " + SHIFT + B", hl.dsp.exec_cmd(scripts .. "/waybar-autohide.sh pin"))
hl.bind(mainMod .. " + SHIFT + G", hl.dsp.exec_cmd(scripts .. "/switch-session.sh gnome"))

-- Interrupteur du Framework 12 : écran replié = mode tablette. SUPER + T pour forcer.
hl.bind("switch:on:gpio-keys",     hl.dsp.exec_cmd(scripts .. "/tablet.sh on"),  { locked = true })
hl.bind("switch:off:gpio-keys",    hl.dsp.exec_cmd(scripts .. "/tablet.sh off"), { locked = true })
hl.bind(mainMod .. " + T",         hl.dsp.exec_cmd(scripts .. "/tablet.sh toggle"))

-- Le clavier virtuel reste utilisable sur l'écran de verrouillage
hl.layer_rule({ name = "osk-above-lock", match = { namespace = "osk" }, above_lock = 2 })

-- ── Vue d'ensemble des 9 espaces ───────────────
-- Double appui sur SUPER. Module hyprexpo, compilé par hypr/expo/build.sh ;
-- chargé seulement s'il a été compilé pour cette version de Hyprland.
local expo = os.getenv("HOME") .. "/.local/state/rice/bin/hyprexpo"
local f = io.open(expo .. ".version", "r")
local built = f and f:read("l") or ""
if f then f:close() end
if built == hl.version() then
    hl.plugin.load(expo .. ".so")
    hl.config({ plugin = { hyprexpo = {
        columns = 3, rows = 3,
        workspace_method = "first 1",         -- toujours 1 à 9, comme la grille SUPER + flèches
        skip_empty = 0, dynamic_grid = 0,
        gaps_in = 10, gaps_out = 40,
        bg_col = colors.inactive,
        border_color_current = colors.accent,
        keynav_enable = 1,
    } } })
    -- SUPER relâché seul : un premier appui arme, un second dans les 0,4 s ouvre la vue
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

-- ── Bouton d'alimentation ──────────────────────
-- Un appui : menu. Deux appuis : redémarrer.
-- L'appui long (éteindre) est géré par hypr/power : ce bouton n'indique pas à Hyprland quand il est relâché.
local DOUBLE = 400   -- délai entre deux appuis, en millisecondes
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
            p.run("pidof hyprlock || " .. scripts .. "/powermenu.sh")   -- rien si l'écran est verrouillé
        end
        p.presses = 0
    end, { timeout = DOUBLE, type = "oneshot" })
end
hl.bind("XF86PowerOff", function() rice_power.press() end, { locked = true })

-- ── Captures d'écran ───────────────────────────
hl.bind(mainMod .. " + SHIFT + S", hl.dsp.exec_cmd(scripts .. "/screenshot.sh"))   -- zone : copiée et enregistrée
hl.bind("Print",         hl.dsp.exec_cmd('grim -g "$(slurp)" - | wl-copy'))
hl.bind("SHIFT + Print", hl.dsp.exec_cmd('grim ~/Images/capture-$(date +%F-%H%M%S).png'))

-- ── Touches multimédia ─────────────────────────
local hold = { locked = true, repeating = true }
hl.bind("XF86AudioRaiseVolume",  hl.dsp.exec_cmd("wpctl set-volume -l 1.0 @DEFAULT_AUDIO_SINK@ 5%+"), hold)
hl.bind("XF86AudioLowerVolume",  hl.dsp.exec_cmd("wpctl set-volume @DEFAULT_AUDIO_SINK@ 5%-"), hold)
hl.bind("XF86AudioMute",         hl.dsp.exec_cmd("wpctl set-mute @DEFAULT_AUDIO_SINK@ toggle"), { locked = true })
hl.bind("XF86MonBrightnessUp",   hl.dsp.exec_cmd("brightnessctl set 5%+"), hold)
hl.bind("XF86MonBrightnessDown", hl.dsp.exec_cmd("brightnessctl set 5%-"), hold)
hl.bind("XF86AudioPlay",         hl.dsp.exec_cmd("playerctl play-pause"), { locked = true })
hl.bind("XF86AudioNext",         hl.dsp.exec_cmd("playerctl next"), { locked = true })
hl.bind("XF86AudioPrev",         hl.dsp.exec_cmd("playerctl previous"), { locked = true })

-- ── Règles de fenêtres ─────────────────────────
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

-- Capot : géré par logind (suspend par défaut) + hypridle (verrouille avant la veille).

-- ── Fenêtre seule = bord à bord ────────────────
-- Seule dans son espace, une fenêtre occupe tout l'écran (ni marges, ni bordure,
-- ni coins arrondis). Dès qu'une deuxième arrive, retour aux tuiles normales.
-- SUPER + F reste le vrai plein écran. En mode tablette, les marges latérales
-- servent aux gestes : la règle ne s'applique qu'en mode PC.
if not tablet then
    hl.workspace_rule({ workspace = "w[tv1]", gaps_out = 0, gaps_in = 0 })
    hl.window_rule({
        name = "seule-bord-a-bord",
        match = { float = false, workspace = "w[tv1]" },
        border_size = 0,
        rounding = 0,
    })
end

-- ── Mode tablette ──────────────────────────────
-- En dernier, pour passer par-dessus les réglages du mode PC.
if tablet then dofile(os.getenv("HOME") .. "/.config/hypr/tablet/tablet.lua") end
