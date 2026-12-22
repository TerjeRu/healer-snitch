-- The page under Options, AddOns.
local addonName, ns = ...
local L = ns.L
local ROW = 36
local RIGHT = 330
-- One group for each half of the addon. A switch "under" another only works while that one is on.
local SWITCHES = {
    { heading = "Enemy healers" },
    { field = "markEnemies", name = "Mark enemy healers",
        tip = "Shows an icon above enemy healers in battlegrounds. Two minutes into the match, the top healers get the large icon. Needs enemy nameplates." },
    { field = "onlyTop", name = "Only mark the top healer", under = "markEnemies",
        tip = "Shows only one icon: the enemy with the most healing in this match. Players you marked yourself keep their icon." },
    { field = "numberAll", name = "Number every top healer", under = "markEnemies",
        tip = "Shows the rank (1, 2, 3) next to every top enemy healer. Without this, only the top healer gets a number." },
    { field = "matchNotice", name = "Start-of-match reminder", under = "markEnemies",
        tip = "Shows a short message when a battleground starts: the first marks come about two minutes in." },
    { field = "plateWarning", name = "Warn when enemy nameplates are off", under = "markEnemies",
        tip = "Shows a warning with a button that turns enemy nameplates on, when you enter a battleground with them off." },
    { heading = "Your healers" },
    { field = "showHelpers", name = "Show who keeps healing you",
        tip = "Shows a blue icon above teammates who keep healing you, and a list of their names. A red label shows when you are out of their range. The blue icon needs friendly nameplates." },
    { field = "chatHelpers", name = "Chat message when a teammate heals you", under = "showHelpers",
        tip = "Writes one line in your chat window when a teammate starts to heal you often. Only you see it." },
    { button = "move" },
    { heading = "General" },
    { field = "minimapButton", name = "Show the minimap button",
        tip = "Shows the Healer Snitch button at the minimap. Click it to open these settings." },
}
local NAMES = {}
for _, entry in ipairs(SWITCHES) do
    if entry.field then NAMES[entry.field] = entry.name end
end
local NUMBERS = {
    { field = "size", name = "Icon size: %d", step = 2 },
    { field = "height", name = "Icon height: %d", step = 2 },
    { field = "listScale", name = "List size: %d%%", step = 10 },
}
local SIDES = { "above", "left", "right" }
local SIDE_NAMES = { above = "Above", left = "Left", right = "Right" }
local page, category, minimapButton
local setRows, swatches, switches, numbers, sides = {}, {}, {}, {}, {}
local move

-- Translations can be longer than the English text, so a button grows to fit its text.
local function Fit(button, width)
    button:SetWidth(math.max(width, button:GetFontString():GetStringWidth() + 24))
end

local function Refresh()
    if not page then return end
    local db = HealerSnitchDB
    local chosen = ns.IconSet()
    for _, row in ipairs(setRows) do
        row:SetChecked(row.set == chosen)
        for kind, picture in pairs(row.pictures) do ns.PaintPicture(picture, kind, row.set) end
    end
    for _, switch in ipairs(switches) do
        switch:SetChecked(db[switch.field])
        local on = not switch.under or db[switch.under]
        switch:SetEnabled(on)
        switch.label:SetTextColor(on and 1 or 0.5, on and 1 or 0.5, on and 1 or 0.5)
    end
    for _, number in ipairs(numbers) do number.label:SetText(L[number.name]:format(db[number.field])) end
    for _, choice in ipairs(sides) do choice:SetChecked(choice.side == (SIDE_NAMES[db.iconSide] and db.iconSide or "above")) end
    move:SetText(L[ns.IsMoving() and "Lock the list" or "Move the list"])
    Fit(move, 180)
    for _, swatch in ipairs(swatches) do swatch.fill:SetColorTexture(ns.IconColor(swatch.kind)) end
end

ns.RefreshOptions = Refresh

local function Changed()
    Refresh()
    ns.UpdateAll()
    ns.RefreshPanel()
end

local function SetColor(kind, r, g, b)
    HealerSnitchDB.colors = HealerSnitchDB.colors or {}
    HealerSnitchDB.colors[kind] = { r, g, b }
    Changed()
end

local function PickColor(kind)
    local colors = HealerSnitchDB.colors
    local before = colors and colors[kind]
    local r, g, b = ns.IconColor(kind)
    ColorPickerFrame:SetupColorPickerAndShow({
        r = r, g = g, b = b, hasOpacity = false,
        swatchFunc = function() SetColor(kind, ColorPickerFrame:GetColorRGB()) end,
        cancelFunc = function()
            if HealerSnitchDB.colors then HealerSnitchDB.colors[kind] = before end
            Changed()
        end,
    })
end

local function Label(text, font, x, y)
    local label = page:CreateFontString(nil, "ARTWORK", font)
    label:SetPoint("TOPLEFT", page, "TOPLEFT", x, y)
    label:SetText(L[text])
    return label
end

-- The tooltip sits beside the page, so it never covers the settings next to the one it explains.
local function Tip(frame, text, needs)
    frame:SetScript("OnEnter", function()
        local body = L[text]
        if needs then body = body .. " " .. L["Needs %s."]:format(L[needs]) end
        GameTooltip:SetOwner(frame, "ANCHOR_NONE")
        GameTooltip:SetPoint("LEFT", frame, "LEFT", page:GetRight() - frame:GetLeft() + 12, 0)
        GameTooltip:SetText(body, 1, 1, 1, 1, true)
        GameTooltip:Show()
    end)
    frame:SetScript("OnLeave", function() GameTooltip:Hide() end)
end

local function Button(text, width, x, y, onClick)
    local button = CreateFrame("Button", nil, page, "UIPanelButtonTemplate")
    button:SetSize(width, 24)
    button:SetPoint("TOPLEFT", page, "TOPLEFT", x, y)
    button:SetText(L[text])
    Fit(button, width)
    button:SetScript("OnClick", onClick)
    return button
end

local function Nudge(field, by)
    local limit = ns.LIMITS[field]
    ns.Set(field, math.max(limit[1], math.min(limit[2], HealerSnitchDB[field] + by)))
end

-- The Options window opens over the middle of the screen, where the list starts.
local function MoveList()
    ns.MovePanel()
    if ns.IsMoving() and not InCombatLockdown() then HideUIPanel(SettingsPanel) end
end

local function BuildIcons()
    for i, kind in ipairs(ns.ICON_KINDS) do
        local heading = Label(kind.name, "GameFontHighlightSmall", 0, 0)
        heading:ClearAllPoints()
        heading:SetPoint("CENTER", page, "TOPLEFT", 160 + i * 130, -64)
    end
    for i, set in ipairs(ns.ICON_SETS) do
        local y = -36 - i * ROW
        local row = CreateFrame("CheckButton", nil, page, "UIRadioButtonTemplate")
        row:SetPoint("LEFT", page, "TOPLEFT", 16, y - ROW / 2)
        row:SetHitRectInsets(0, -530, -12, -12)
        row:SetScript("OnClick", function()
            HealerSnitchDB.iconSet = set.id
            Changed()
        end)
        row.set, row.pictures = set, {}
        local label = row:CreateFontString(nil, "ARTWORK", "GameFontHighlight")
        label:SetPoint("LEFT", row, "RIGHT", 8, 0)
        label:SetText(L[set.name])
        for n, kind in ipairs(ns.ICON_KINDS) do
            local spot = CreateFrame("Frame", nil, row)
            spot:SetSize(28, 28)
            spot:SetPoint("CENTER", page, "TOPLEFT", 160 + n * 130, y - ROW / 2)
            row.pictures[kind.id] = ns.CreatePicture(spot)
        end
        setRows[i] = row
    end
end

local function BuildColours(top)
    Label("Colours", "GameFontNormalLarge", 16, top)
    for i, kind in ipairs(ns.ICON_KINDS) do
        local swatch = CreateFrame("Button", nil, page)
        swatch:SetSize(22, 22)
        swatch:SetPoint("TOPLEFT", page, "TOPLEFT", 16, top - i * 30)
        swatch:SetHitRectInsets(0, -200, -3, -3)
        local border = swatch:CreateTexture(nil, "BACKGROUND")
        border:SetAllPoints()
        border:SetColorTexture(0.6, 0.6, 0.6)
        swatch.fill = swatch:CreateTexture(nil, "ARTWORK")
        swatch.fill:SetPoint("TOPLEFT", 2, -2)
        swatch.fill:SetPoint("BOTTOMRIGHT", -2, 2)
        local label = swatch:CreateFontString(nil, "ARTWORK", "GameFontHighlight")
        label:SetPoint("LEFT", swatch, "RIGHT", 10, 0)
        label:SetText(L[kind.name])
        swatch.kind = kind.id
        swatch:SetScript("OnClick", function() PickColor(kind.id) end)
        swatches[i] = swatch
    end
    Button("Reset colours", 140, 16, top - (#ns.ICON_KINDS + 1) * 30 - 4, function()
        ColorPickerFrame:Hide()
        HealerSnitchDB.colors = nil
        Changed()
    end)
end

local function BuildSizes(top)
    Label("Size and position", "GameFontNormalLarge", 16, top)
    for i, entry in ipairs(NUMBERS) do
        local y = top - i * 28
        numbers[i] = { field = entry.field, name = entry.name, label = Label("", "GameFontHighlight", 16, y - 5) }
        Button("-", 28, 200, y, function() Nudge(entry.field, -entry.step) end)
        Button("+", 28, 232, y, function() Nudge(entry.field, entry.step) end)
    end
    local y = top - (#NUMBERS + 1) * 28
    Label("Icon position", "GameFontHighlight", 16, y - 5)
    for i, id in ipairs(SIDES) do
        local choice = CreateFrame("CheckButton", nil, page, "UIRadioButtonTemplate")
        choice:SetPoint("TOPLEFT", page, "TOPLEFT", 16 + (i - 1) * 95, y - 26)
        choice:SetHitRectInsets(0, -70, -4, -4)
        choice:SetScript("OnClick", function() ns.Set("iconSide", id) end)
        local label = choice:CreateFontString(nil, "ARTWORK", "GameFontHighlight")
        label:SetPoint("LEFT", choice, "RIGHT", 4, 0)
        label:SetText(L[SIDE_NAMES[id]])
        choice.side = id
        Tip(choice, "Where the icon sits on the nameplate. Use Left or Right when the space above the nameplate is full.")
        sides[i] = choice
    end
end

local function BuildSettings(top)
    local y = top + 26
    for _, entry in ipairs(SWITCHES) do
        if entry.heading then
            if y < top then y = y - 8 end
            Label(entry.heading, "GameFontNormalLarge", RIGHT, y - 26)
            y = y - 30
        elseif entry.button then
            y = y - 30
            move = Button("Move the list", 180, RIGHT, y, MoveList)
            Tip(move, "Shows the list so that you can drag it. Click Done when it is in place.")
        else
            y = y - 26
            local x = entry.under and RIGHT + 18 or RIGHT
            local switch = CreateFrame("CheckButton", nil, page, "UICheckButtonTemplate")
            switch:SetSize(24, 24)
            switch:SetPoint("TOPLEFT", page, "TOPLEFT", x - 4, y + 2)
            switch:SetHitRectInsets(0, -260, 0, 0)
            switch:SetScript("OnClick", function() ns.Set(entry.field, not HealerSnitchDB[entry.field]) end)
            switch.field, switch.under = entry.field, entry.under
            switch:SetMotionScriptsWhileDisabled(true)
            Tip(switch, entry.tip, entry.under and NAMES[entry.under])
            switches[#switches + 1] = switch
            switch.label = Label(entry.name, "GameFontHighlight", x + 24, y - 3)
        end
    end
end

-- Buttons for the whole page sit at the top right and grow to the left.
local function BuildPageButtons()
    StaticPopupDialogs.HEALERSNITCH_FORGET = {
        text = L["Forget all saved players? This also removes your own marks."],
        button1 = L["Forget"], button2 = CANCEL, OnAccept = ns.ForgetPlayers,
        timeout = 0, whileDead = true, hideOnEscape = true,
    }
    local reset = Button("Reset all settings", 150, 0, 0, ns.ResetAll)
    reset:ClearAllPoints()
    reset:SetPoint("TOPRIGHT", page, "TOPRIGHT", -16, -16)
    Tip(reset, "Sets all options on this page back to the defaults. Saved players stay.")
    local forget = Button("Forget saved players", 150, 0, 0, function() StaticPopup_Show("HEALERSNITCH_FORGET") end)
    forget:ClearAllPoints()
    forget:SetPoint("TOPRIGHT", reset, "TOPLEFT", -6, 0)
    Tip(forget, "Deletes the healers Healer Snitch remembers from earlier matches, and the players you marked yourself.")
end

local function Build()
    local title = Label("Healer Snitch", "GameFontNormalHuge", 16, -16)
    local version = page:CreateFontString(nil, "ARTWORK", "GameFontDisableSmall")
    version:SetPoint("BOTTOMLEFT", title, "BOTTOMRIGHT", 8, 2)
    version:SetText(L["Version %s"]:format(C_AddOns.GetAddOnMetadata(addonName, "Version") or "?"))
    Label("Icons", "GameFontNormalLarge", 16, -56)
    BuildIcons()
    local top = -36 - (#ns.ICON_SETS + 1) * ROW - 16
    BuildColours(top)
    BuildSizes(top - (#ns.ICON_KINDS + 2) * 30 - 16)
    BuildSettings(top)
    BuildPageButtons()
end

-- Named so that minimap button collectors pick it up.
local function CreateMinimapButton()
    local button = CreateFrame("Button", "HealerSnitchMinimapButton", Minimap)
    button:SetSize(31, 31)
    button:SetFrameStrata("MEDIUM")
    button:SetFrameLevel(8)
    button:RegisterForClicks("AnyUp")
    button:RegisterForDrag("LeftButton")
    button:SetHighlightTexture("Interface\\Minimap\\UI-Minimap-ZoomButton-Highlight")
    local back = button:CreateTexture(nil, "BACKGROUND")
    back:SetTexture("Interface\\Minimap\\UI-Minimap-Background")
    back:SetSize(20, 20)
    back:SetPoint("CENTER", button, "CENTER", 0, 0)
    local icon = button:CreateTexture(nil, "ARTWORK")
    icon:SetTexture("Interface\\AddOns\\HealerSnitch\\icons\\logo.tga")
    icon:SetSize(18, 18)
    icon:SetPoint("CENTER", button, "CENTER", 0, 0)
    local border = button:CreateTexture(nil, "OVERLAY")
    border:SetTexture("Interface\\Minimap\\MiniMap-TrackingBorder")
    border:SetSize(53, 53)
    border:SetPoint("TOPLEFT", button, "TOPLEFT", 0, 0)
    button:SetScript("OnClick", ns.OpenOptions)
    button:SetScript("OnEnter", function()
        GameTooltip:SetOwner(button, "ANCHOR_LEFT")
        GameTooltip:SetText("Healer Snitch")
        GameTooltip:AddLine(L["Click to open the settings. Drag to move it."], 1, 1, 1)
        GameTooltip:Show()
    end)
    button:SetScript("OnLeave", function() GameTooltip:Hide() end)
    button:SetScript("OnDragStart", function()
        button:SetScript("OnUpdate", function()
            local x, y = GetCursorPosition()
            local scale = Minimap:GetEffectiveScale()
            local cx, cy = Minimap:GetCenter()
            HealerSnitchDB.minimapAngle = math.deg(math.atan2(y / scale - cy, x / scale - cx))
            ns.UpdateMinimapButton()
        end)
    end)
    button:SetScript("OnDragStop", function() button:SetScript("OnUpdate", nil) end)
    return button
end

function ns.UpdateMinimapButton()
    if not minimapButton then return end
    local angle = math.rad(HealerSnitchDB.minimapAngle)
    local radius = Minimap:GetWidth() / 2 + 5
    minimapButton:ClearAllPoints()
    minimapButton:SetPoint("CENTER", Minimap, "CENTER", math.cos(angle) * radius, math.sin(angle) * radius)
    -- Button collectors only notice Show and Hide.
    if HealerSnitchDB.minimapButton then minimapButton:Show() else minimapButton:Hide() end
end

function ns.CreateOptions()
    minimapButton = CreateMinimapButton()
    ns.UpdateMinimapButton()
    local canvas = CreateFrame("Frame")
    canvas:Hide()
    canvas:SetScript("OnShow", function()
        if not page then
            page = canvas
            Build()
        end
        Refresh()
    end)
    category = Settings.RegisterCanvasLayoutCategory(canvas, "Healer Snitch")
    Settings.RegisterAddOnCategory(category)
end

-- The game refuses to open its Options window for an addon during combat.
function ns.OpenOptions()
    if InCombatLockdown() then return ns.Say("The options open after combat.") end
    Settings.OpenToCategory(category:GetID())
end

-- The entry in the game's addon menu next to the minimap.
function HealerSnitch_OnAddonCompartmentClick()
    ns.OpenOptions()
end
