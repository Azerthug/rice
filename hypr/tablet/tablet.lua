-- Tablet mode settings, applied on top of hyprland.lua.
-- Going back to laptop mode reloads the config without this file: nothing to undo here.
hl.config({
    general = {
        layout = "monocle",      -- one window at a time
        gaps_in = 0,
        -- The left and right edges are for swiping from one workspace to another:
        -- the touch area is exactly as wide as these margins.
        gaps_out = { top = 0, right = 12, bottom = 0, left = 12 },
    },
    decoration = { rounding = 0, inactive_opacity = 1.0 },
    gestures = { workspace_swipe_touch = true },
    cursor = { hide_on_touch = true },
})
