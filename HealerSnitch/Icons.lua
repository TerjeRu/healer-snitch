-- The icon sets and their colours. The pictures are white with a black outline, so tinting leaves the outline black.
local name, ns = ...
local PATH = "Interface\\AddOns\\" .. name .. "\\icons\\"
-- The outline reaches this far outside the icon's size.
local EDGE = 2

ns.ICON_SETS = {
    { id = "plus", name = "Healer plus", healer = "plus-healer", possible = "plus-possible", helper = "plus-helper" },
    { id = "target", name = "Target and heart", healer = "target-healer", possible = "target-possible", helper = "heart" },
    { id = "arrows", name = "Arrows and shield", healer = "arrows-healer", possible = "arrows-possible", helper = "shield" },
    { id = "skull", name = "Skull and heart", healer = "skull", possible = "skull", helper = "heart" },
}
ns.ICON_KINDS = {
    { id = "healer", name = "Enemy healer", color = { 1, 0.48, 0.12 } },
    { id = "possible", name = "Might be a healer", color = { 0.96, 0.95, 0.91 } },
    { id = "helper", name = "Heals you", color = { 0.3, 0.76, 1 } },
}

function ns.IconSet()
    for _, set in ipairs(ns.ICON_SETS) do
        if set.id == HealerSnitchDB.iconSet then return set end
    end
    return ns.ICON_SETS[1]
end

function ns.IconColor(kind)
    local own = HealerSnitchDB.colors and HealerSnitchDB.colors[kind]
    if own then return own[1], own[2], own[3] end
    for _, entry in ipairs(ns.ICON_KINDS) do
        if entry.id == kind then return unpack(entry.color) end
    end
end

function ns.CreatePicture(frame)
    local picture = frame:CreateTexture(nil, "OVERLAY")
    picture:SetPoint("TOPLEFT", frame, "TOPLEFT", -EDGE, EDGE)
    picture:SetPoint("BOTTOMRIGHT", frame, "BOTTOMRIGHT", EDGE, -EDGE)
    return picture
end

function ns.PaintPicture(picture, kind, set)
    picture:SetTexture(PATH .. (set or ns.IconSet())[kind] .. ".tga")
    picture:SetVertexColor(ns.IconColor(kind))
end
