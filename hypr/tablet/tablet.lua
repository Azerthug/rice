-- Réglages du mode tablette, appliqués par-dessus hyprland.lua.
-- Repasser en mode PC recharge la config sans ce fichier : rien à annuler ici.
hl.config({
    general = {
        layout = "monocle",      -- une fenêtre à la fois
        gaps_in = 0,
        -- Les bords gauche et droit servent à glisser d'un espace à l'autre :
        -- la zone tactile a exactement la largeur de ces marges.
        gaps_out = { top = 0, right = 12, bottom = 0, left = 12 },
    },
    decoration = { rounding = 0, inactive_opacity = 1.0 },
    gestures = { workspace_swipe_touch = true },
    cursor = { hide_on_touch = true },
})
