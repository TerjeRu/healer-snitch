-- Shows which friendly healers keep healing the player in a battleground.
-- The game hides who cast a heal, but not when a teammate finishes a cast or when a heal lands on the player.
local _, ns = ...
local L = ns.L
-- Seconds between a cast and a heal that belong together. In recorded matches they were at most 0.02 apart.
local TOGETHER = 0.05
local WINDOW, MIN_HITS, MIN_SHARE = 30, 3, 0.4
-- Another healer's ticks land next to some casts by accident. This many standard deviations above that is no accident.
local CLEAR = 4
local KEEP = 60
local ROWS = 2

local people, watchers, heals, recent = {}, {}, {}, {}
local panel, ticker
local active, moving = false, false

local function Prune(times, oldest)
    while times[1] and times[1] < oldest do table.remove(times, 1) end
    return #times
end

local function Helpers()
    local list = {}
    for _, person in pairs(people) do
        if person.helper and person.unit then list[#list + 1] = person end
    end
    table.sort(list, function(a, b) return a.lastHit > b.lastHit end)
    return list
end

-- The position is saved in screen units, so a new list size keeps the list where it was.
function ns.ResetPanel()
    if not panel then return end
    local scale = HealerSnitchDB.listScale / 100
    local at = HealerSnitchDB.panel or { "CENTER", "CENTER", 0, 160 }
    panel:SetScale(scale)
    panel:ClearAllPoints()
    panel:SetPoint(at[1], UIParent, at[2], at[3] / scale, at[4] / scale)
end

local function CreatePanel()
    panel = CreateFrame("Frame", nil, UIParent)
    panel:SetSize(260, ROWS * 24)
    ns.ResetPanel()
    panel:SetMovable(true)
    panel:SetClampedToScreen(true)
    panel:RegisterForDrag("LeftButton")
    panel:SetScript("OnDragStart", panel.StartMoving)
    panel:SetScript("OnDragStop", function()
        panel:StopMovingOrSizing()
        local point, _, relative, x, y = panel:GetPoint()
        local scale = panel:GetScale()
        HealerSnitchDB.panel = { point, relative, x * scale, y * scale }
    end)
    panel.back = panel:CreateTexture(nil, "BACKGROUND")
    panel.back:SetAllPoints()
    panel.back:SetColorTexture(0, 0, 0, 0.6)
    panel.done = CreateFrame("Button", nil, panel, "UIPanelButtonTemplate")
    panel.done:SetSize(70, 22)
    panel.done:SetPoint("BOTTOMRIGHT", panel, "BOTTOMRIGHT", -2, 2)
    panel.done:SetText(L["Done"])
    panel.done:SetScript("OnClick", function() ns.MovePanel() end)
    panel.rows = {}
    for i = 1, ROWS do
        local row = CreateFrame("Frame", nil, panel)
        row:SetSize(260, 24)
        row:SetPoint("TOPLEFT", panel, "TOPLEFT", 0, (1 - i) * 24)
        local spot = CreateFrame("Frame", nil, row)
        spot:SetSize(16, 16)
        spot:SetPoint("CENTER", row, "LEFT", 12, 0)
        row.picture = ns.CreatePicture(spot)
        row.name = row:CreateFontString(nil, "OVERLAY", "GameFontNormalLarge")
        row.name:SetPoint("LEFT", row, "LEFT", 28, 0)
        row.far = row:CreateFontString(nil, "OVERLAY", "GameFontNormalLarge")
        row.far:SetPoint("LEFT", row.name, "RIGHT", 10, 0)
        row.far:SetText(L["too far"])
        row.far:SetTextColor(1, 0.25, 0.2)
        panel.rows[i] = row
    end
end

local function ShowPanel()
    local list = Helpers()
    if not moving and (#list == 0 or ns.Readable(UnitIsDeadOrGhost("player"))) then
        if panel then panel:Hide() end
        return
    end
    if not panel then CreatePanel() end
    for i, row in ipairs(panel.rows) do
        ns.PaintPicture(row.picture, "helper")
        local person = list[i]
        if person then
            row.name:SetText(L["%s heals you"]:format(person.name))
            -- The game hides whether someone is in range, but it will fade a label by it.
            row.far:SetAlphaFromBoolean(UnitInRange(person.unit), 0, 1)
            row:Show()
        elseif moving and i == 1 then
            row.name:SetText(L["Drag me"])
            row.far:SetAlpha(1)
            row:Show()
        else
            row:Hide()
        end
    end
    panel:EnableMouse(moving)
    panel:SetFrameStrata(moving and "DIALOG" or "MEDIUM")
    panel.back:SetShown(moving)
    panel.done:SetShown(moving)
    panel:Show()
end

local function KeepsHealing(person, now)
    local hits, casts = Prune(person.hits, now - WINDOW), Prune(person.casts, now - WINDOW)
    local chance = casts * math.min(1, Prune(recent, now - WINDOW) * 2 * TOGETHER / WINDOW)
    return hits >= MIN_HITS and hits / casts >= MIN_SHARE and hits >= chance + CLEAR * math.sqrt(chance)
end

local function Hit(person, now)
    person.hits[#person.hits + 1] = now
    if not KeepsHealing(person, now) then return end
    person.lastHit = now
    if person.helper then return end
    person.helper = true
    if not person.told then
        person.told = true
        if HealerSnitchDB.chatHelpers then ns.Say(L["%s keeps healing you. Stay close."]:format(person.name)) end
    end
    ns.UpdateAll()
    ShowPanel()
end

local function OnCast(person)
    local now = GetTime()
    person.casts[#person.casts + 1] = now
    Prune(person.casts, now - WINDOW)
    Prune(heals, now - TOGETHER)
    local heal = table.remove(heals)
    person.open = not heal and now or nil
    if heal then Hit(person, now) end
end

local function OnHeal()
    local now, best = GetTime(), nil
    recent[#recent + 1] = now
    for _, person in pairs(people) do
        if person.open and now - person.open <= TOGETHER and (not best or person.open > best.open) then best = person end
    end
    if best then
        best.open = nil
        Hit(best, now)
    else
        heals[#heals + 1] = now
    end
end

local function Watch(unit)
    local watcher = watchers[unit]
    if not watcher then
        watcher = CreateFrame("Frame")
        watcher:SetScript("OnEvent", function() if watcher.person then OnCast(watcher.person) end end)
        watchers[unit] = watcher
    end
    watcher:RegisterUnitEvent("UNIT_SPELLCAST_SUCCEEDED", unit)
    return watcher
end

local function ReadGroup()
    for _, watcher in pairs(watchers) do
        watcher:UnregisterAllEvents()
        watcher.person = nil
    end
    for _, person in pairs(people) do person.unit = nil end
    if not active then return end
    local me = ns.NameKey("player")
    for i = 1, 40 do
        local unit = "raid" .. i
        local _, class = UnitClass(unit)
        class = ns.Readable(class)
        local key, name = ns.NameKey(unit), ns.Readable((UnitName(unit)))
        if class and ns.HEALER_CLASSES[class] and key and name and key ~= me then
            local person = people[key]
            if not person then
                person = { name = name, casts = {}, hits = {} }
                people[key] = person
            end
            person.unit = unit
            Watch(unit).person = person
        end
    end
end

local function Tick()
    local now, changed = GetTime(), false
    for _, person in pairs(people) do
        if person.helper and now - person.lastHit > KEEP then
            person.helper, changed = nil, true
        end
    end
    if changed then ns.UpdateAll() end
    ShowPanel()
end

function ns.IsHelper(unit)
    if not active or not ns.Readable(UnitIsPlayer(unit)) then return false end
    local person = people[ns.NameKey(unit) or ""]
    return person and person.helper and person.unit ~= nil
end

function ns.HelperStatus()
    if not active then return L["Friendly healers are watched in battlegrounds."] end
    local names = {}
    for _, person in ipairs(Helpers()) do names[#names + 1] = person.name end
    return L["Healing you: %s."]:format(#names > 0 and table.concat(names, ", ") or L["no one steady"])
end

ns.RefreshPanel = ShowPanel

function ns.IsMoving() return moving end

function ns.MovePanel()
    moving = not moving
    ShowPanel()
    ns.Say(moving and "Drag the healer list where you want it, then click Done." or "Healer list saved.")
    ns.RefreshOptions()
end

local me = CreateFrame("Frame")
me:SetScript("OnEvent", function(_, _, _, kind)
    if active and ns.Readable(kind) == "HEAL" then OnHeal() end
end)

function ns.StartHelpers()
    wipe(people)
    wipe(heals)
    wipe(recent)
    if ticker then ticker:Cancel() end
    ticker = nil
    me:UnregisterAllEvents()
    active = ns.InBattleground() and HealerSnitchDB.showHelpers
    if active then
        me:RegisterUnitEvent("UNIT_COMBAT", "player")
        ticker = C_Timer.NewTicker(0.5, Tick)
    end
    ReadGroup()
    ShowPanel()
end

local group = CreateFrame("Frame")
group:RegisterEvent("PLAYER_ENTERING_WORLD")
group:RegisterEvent("GROUP_ROSTER_UPDATE")
group:RegisterEvent("UNIT_NAME_UPDATE")
group:SetScript("OnEvent", function(_, event, unit)
    if event == "PLAYER_ENTERING_WORLD" then ns.StartHelpers()
    elseif event == "GROUP_ROSTER_UPDATE" then ReadGroup()
    elseif event == "UNIT_NAME_UPDATE" and type(unit) == "string" and unit:match("^raid%d+$") then ReadGroup() end
end)
