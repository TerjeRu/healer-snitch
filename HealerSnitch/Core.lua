local _, ns = ...
local L = ns.L
local HEALER_CLASSES = { PRIEST = true, DRUID = true, PALADIN = true, SHAMAN = true }
-- Classes with next to no healing. They show which end of the sorted scoreboard is the top.
local OTHER_CLASSES = { WARRIOR = true, ROGUE = true, MAGE = true, HUNTER = true }
-- How many enemy healers count as top healers, and how many from this many players on, both teams together.
local TOP, TOP_LARGE, LARGE = 3, 6, 32
local FIRST_SCALE, POSSIBLE_SCALE = 1.3, 0.65
local RANK_EVERY, RANK_AFTER = 15, 120
-- Seconds the reminder stays on screen when a match starts, and the warning about nameplates.
local NOTICE_FOR, PLATES_FOR = 10, 30
local MIN_TOTAL = 1000
-- A ranking is dropped after this many unclear readings in a row, about a minute.
local MAX_UNCLEAR = 4
local KEEP_SECONDS = 14 * 24 * 60 * 60
local DEFAULTS = { size = 28, height = 22, markEnemies = true, showHelpers = true, chatHelpers = false, matchNotice = true, plateWarning = true,
    listScale = 100, onlyTop = false, numberAll = false, iconSide = "above", minimapButton = true, minimapAngle = 200 }
local LIMITS = { size = { 12, 64 }, height = { -60, 100 }, listScale = { 60, 200 } }

local db
local icons = {}
local roster = {}
local testing = false
-- Set when the player clears the saved names, so the same match does not save them again.
local forgotten = false
local lastRequest = 0
local top, topNames = {}, {}
local unclear = 0
-- borrowed: the scoreboard shows both teams for the addon. settled: the match ended long enough ago for the final
-- scores to have arrived. finished: they are read.
local borrowed, settled, finished = false, false, false
local ticker
local notice, noticeTimer

local function Say(text)
    print("|cff6fc3a0Healer Snitch:|r " .. L[text])
end

-- The client hides some values from addons during a match. Using one raises an error.
local function Readable(value)
    if issecretvalue and issecretvalue(value) then return nil end
    return value
end

-- The scoreboard and the unit functions separate surname and realm differently.
local function Key(...)
    local out = ""
    for i = 1, select("#", ...) do
        local part = Readable((select(i, ...)))
        if type(part) == "string" then out = out .. part:gsub("[%s%-]", "") end
    end
    return out ~= "" and out:lower() or nil
end

local function UnitKeys(unit)
    local keys = {}
    keys[#keys + 1] = Key(UnitFullName(unit))
    keys[#keys + 1] = Key((GetUnitName(unit, true)))
    keys[#keys + 1] = Key(UnitName(unit))
    return keys
end

local function Lookup(list, unit)
    for _, key in ipairs(UnitKeys(unit)) do
        if list[key] ~= nil then return list[key] end
    end
end

-- The longest key includes the surname, so players who share a first name stay apart.
local function NameKey(unit)
    local longest
    for _, key in pairs(UnitKeys(unit)) do
        if not longest or #key > #longest then longest = key end
    end
    return longest
end

local function RequestScores()
    lastRequest = GetTime()
    RequestBattlefieldScoreData()
end

-- The scoreboard shows every player's class during a match, even where the unit functions hide it.
local function ClassOf(unit)
    local _, class = UnitClass(unit)
    class = Readable(class) or Lookup(roster, unit)
    if not class and GetTime() - lastRequest > 5 then RequestScores() end
    return class
end

local function InBattleground()
    local _, kind = IsInInstance()
    return kind == "pvp"
end

-- The second result is the place on this match's list of top healers, if any.
local function Verdict(unit)
    if not Readable(UnitCanAttack("player", unit)) then return ns.IsHelper(unit) and "helper" or nil end
    if testing then return "healer", unit == "nameplate1" and 1 or nil end
    if not db.markEnemies or not InBattleground() or not Readable(UnitIsPlayer(unit)) then return nil end
    local manual = Lookup(db.manual, unit)
    if manual == false then return nil end
    local rank, seen = Lookup(top, unit), Lookup(db.seen, unit)
    if rank == 1 then return "healer", 1 end
    if db.onlyTop then return manual and "healer" or nil end
    if manual or seen and seen.healer then return "healer", rank end
    if rank then return seen and "possible" or "healer", rank end
    if seen then return seen.some and "possible" or nil end
    local class = ClassOf(unit)
    return class and HEALER_CLASSES[class] and "possible" or nil
end

local function CreateIcon(plate)
    local icon = CreateFrame("Frame", nil, plate)
    icon:SetFrameStrata("LOW")
    icon.picture = ns.CreatePicture(icon)
    icon.number = icon:CreateFontString(nil, "OVERLAY", "NumberFontNormalLarge")
    return icon
end

-- The game's own nameplates keep a row for debuffs at the top, so the icon already sits high enough there.
local function Height(plate)
    local own = plate.UnitFrame
    local inUse = own and own:GetParent() == plate and own:IsVisible()
    return inUse and db.height - DEFAULTS.height or db.height
end

local function Draw(plate, verdict, rank)
    local icon = icons[plate]
    if not verdict then
        if icon then icon:Hide() end
        return
    end
    if not icon then
        icon = CreateIcon(plate)
        icons[plate] = icon
    end
    local first = rank == 1
    local size = db.size * (first and FIRST_SCALE or verdict == "possible" and POSSIBLE_SCALE or 1)
    icon:SetSize(size, size)
    icon:ClearAllPoints()
    icon.number:ClearAllPoints()
    -- Beside the nameplate the height setting moves the icon up or down from the middle.
    if db.iconSide == "left" then
        icon:SetPoint("RIGHT", plate, "LEFT", -2, db.height - DEFAULTS.height)
        icon.number:SetPoint("RIGHT", icon, "LEFT", -2, 0)
    elseif db.iconSide == "right" then
        icon:SetPoint("LEFT", plate, "RIGHT", 2, db.height - DEFAULTS.height)
        icon.number:SetPoint("LEFT", icon, "RIGHT", 2, 0)
    else
        icon:SetPoint("BOTTOM", plate, "TOP", 0, Height(plate))
        icon.number:SetPoint("LEFT", icon, "RIGHT", 2, 0)
    end
    ns.PaintPicture(icon.picture, verdict)
    icon.number:SetText((first or db.numberAll and rank) and tostring(rank) or "")
    icon:Show()
end

local function Update(unit)
    local plate = C_NamePlate.GetNamePlateForUnit(unit)
    if plate then Draw(plate, Verdict(unit)) end
end

local function UpdateAll()
    for i = 1, 40 do
        local unit = "nameplate" .. i
        if UnitExists(unit) then Update(unit) end
    end
end

-- The scoreboard calls the Horde team 0 and the Alliance team 1.
local function MyTeam()
    local team = GetBattlefieldArenaFaction and Readable(GetBattlefieldArenaFaction())
    return team or UnitFactionGroup("player") == "Horde" and 0 or 1
end

-- The scoreboard's team tabs also filter what addons can read.
local function ShowBothTeams()
    borrowed = true
    SetBattlefieldScoreFaction(-1)
    RequestScores()
end

local function RestoreTab()
    if not borrowed then return end
    borrowed = false
    local board = C_PvP.IsMatchComplete() and PVPMatchResults or PVPMatchScoreboard
    local tab = board and board.Tabs and board.Tabs[board.selectedTab]
    if tab and tab.factionEnum then SetBattlefieldScoreFaction(tab.factionEnum) end
end

local function ReadScores()
    local complete, mine = C_PvP.IsMatchComplete(), MyTeam()
    for i = 1, GetNumBattlefieldScores() do
        local info = C_PvP.GetScoreInfo(i)
        local class = info and Readable(info.classToken)
        local healing, damage = info and Readable(info.healingDone), info and Readable(info.damageDone)
        local key = info and Key(info.name)
        if key and class then roster[key] = class end
        if complete and healing and damage and Readable(info.faction) ~= mine then
            finished = settled
            if not forgotten and key and class and HEALER_CLASSES[class] and healing + damage >= MIN_TOTAL then
                db.seen[key] = { healer = healing > damage, some = healing >= (healing + damage) / 4, at = time() }
            end
        end
    end
    if complete and settled then RestoreTab() end
    UpdateAll()
end

local function ReadFinalScores()
    if finished or not InBattleground() or not C_PvP.IsMatchComplete() then return end
    ShowBothTeams()
end

local function Unclear()
    unclear = unclear + 1
    if unclear < MAX_UNCLEAR or #topNames == 0 then return end
    wipe(top)
    wipe(topNames)
    UpdateAll()
end

-- Healing numbers are hidden during a match, but the order of the sorted scoreboard is not.
local function ReadRanks()
    local rows, mine = {}, MyTeam()
    local healers, others = { sum = 0, count = 0 }, { sum = 0, count = 0 }
    for i = 1, GetNumBattlefieldScores() do
        local info = C_PvP.GetScoreInfo(i)
        local class, name = info and Readable(info.classToken), info and Readable(info.name)
        if class and name then
            rows[#rows + 1] = { class = class, name = name, enemy = Readable(info.faction) ~= mine }
            local group = HEALER_CLASSES[class] and healers or OTHER_CLASSES[class] and others
            if group then
                group.sum, group.count = group.sum + #rows, group.count + 1
            end
        end
    end
    if healers.count < 3 or others.count < 3 then return Unclear() end
    local gap = others.sum / others.count - healers.sum / healers.count
    if math.abs(gap) < #rows / 5 then return Unclear() end
    unclear = 0
    wipe(top)
    wipe(topNames)
    local most = #rows >= LARGE and TOP_LARGE or TOP
    local first, last, step = 1, #rows, 1
    if gap < 0 then first, last, step = #rows, 1, -1 end
    for i = first, last, step do
        local row = rows[i]
        if row.enemy and HEALER_CLASSES[row.class] and #topNames < most then
            topNames[#topNames + 1] = row.name
            top[Key(row.name)] = #topNames
        end
    end
    UpdateAll()
end

-- Sorting also changes the player's own view, so leave the scoreboard alone while it is open.
local function CanSort()
    return db.markEnemies and InBattleground() and not C_PvP.IsMatchComplete() and not (PVPMatchScoreboard and PVPMatchScoreboard:IsShown())
end

local function RankHealers()
    if not CanSort() or C_PvP.GetActiveMatchDuration() < RANK_AFTER then return end
    ShowBothTeams()
    C_Timer.After(1, function()
        if not CanSort() then return end
        SortBattlefieldScoreData("healing")
        C_Timer.After(0.5, function()
            if CanSort() then ReadRanks() end
        end)
    end)
end

-- Both teams stay readable while the scoreboard is closed. Opening it brings back the player's own tab.
local function WatchScoreboard()
    if not PVPMatchScoreboard then return end
    PVPMatchScoreboard:HookScript("OnShow", RestoreTab)
    PVPMatchScoreboard:HookScript("OnHide", function()
        if CanSort() then ShowBothTeams() end
    end)
end

local function PlatesOff()
    return Readable(GetCVar("nameplateShowEnemies")) == "0"
end

local function CreateNotice()
    notice = CreateFrame("Frame", nil, UIParent)
    notice:SetPoint("TOP", UIParent, "TOP", 0, -190)
    local back = notice:CreateTexture(nil, "BACKGROUND")
    back:SetAllPoints()
    back:SetColorTexture(0, 0, 0, 0.6)
    notice.text = notice:CreateFontString(nil, "OVERLAY", "GameFontNormalLarge")
    notice.text:SetPoint("LEFT", notice, "LEFT", 12, 0)
    notice.button = CreateFrame("Button", nil, notice, "UIPanelButtonTemplate")
    notice.button:SetSize(120, 22)
    notice.button:SetPoint("RIGHT", notice, "RIGHT", -6, 0)
    notice.button:SetText(L["Turn them on"])
end

local function StopNotice()
    if noticeTimer then noticeTimer:Cancel() end
    noticeTimer = nil
    if notice then notice:Hide() end
end

local function TurnOnPlates()
    if InCombatLockdown() then return Say("The game blocks this during a fight. Try again after it.") end
    SetCVar("nameplateShowEnemies", "1")
    StopNotice()
end

local function StartNotice()
    StopNotice()
    if not InBattleground() or not db.markEnemies then return end
    local off = db.plateWarning and PlatesOff()
    if not off and (not db.matchNotice or C_PvP.GetActiveMatchDuration() >= RANK_AFTER) then return end
    if not notice then
        CreateNotice()
        notice.button:SetScript("OnClick", TurnOnPlates)
    end
    notice.text:SetText(L[off and "Enemy nameplates are off, so Healer Snitch has nowhere to put its icons."
        or "Healer Snitch needs about two minutes of fighting to find the top healers."])
    notice.button:SetShown(off)
    notice:SetSize(notice.text:GetStringWidth() + (off and 150 or 24), 30)
    notice:Show()
    noticeTimer = C_Timer.NewTimer(off and PLATES_FOR or NOTICE_FOR, StopNotice)
end

local function Welcome()
    if db.welcomed then return end
    db.welcomed = true
    Say("Installed and ready for your next battleground. The top enemy healers are marked two minutes into the match.")
    Say("Type /healersnitch options to choose icons, colours and messages.")
end

local function Forget()
    local oldest = time() - KEEP_SECONDS
    for key, entry in pairs(db.seen) do
        if entry.at < oldest then db.seen[key] = nil end
    end
end

local function Mark(value, targetOnly)
    local unit = not targetOnly and UnitExists("mouseover") and "mouseover" or "target"
    if not UnitExists(unit) or not Readable(UnitIsPlayer(unit)) then
        return Say(targetOnly and "Target a player first." or "Point at or target a player first.")
    end
    if value ~= nil and not Readable(UnitCanAttack("player", unit)) then return Say("Marks are only for players you can attack.") end
    local key = NameKey(unit)
    if not key then return Say("The game hides this player's name.") end
    db.manual[key] = value
    UpdateAll()
    if value and Verdict(unit) ~= "healer" then return Say("Saved. The icon shows in battlegrounds when Mark enemy healers is on.") end
    Say(value == nil and "Back to automatic." or value and "Marked as healer." or "Marked as not a healer.")
end

function ns.Set(field, value)
    db[field] = value
    if field == "showHelpers" then ns.StartHelpers()
    elseif field == "listScale" then ns.ResetPanel()
    elseif field == "minimapButton" or field == "minimapAngle" then ns.UpdateMinimapButton()
    elseif field == "markEnemies" or field == "matchNotice" or field == "plateWarning" then StartNotice() end
    UpdateAll()
    ns.RefreshOptions()
end

function ns.ResetAll()
    for field, value in pairs(DEFAULTS) do db[field] = value end
    db.colors, db.iconSet, db.panel = nil, nil, nil
    testing = false
    ns.ResetPanel()
    ns.UpdateMinimapButton()
    ns.StartHelpers()
    StartNotice()
    UpdateAll()
    ns.RefreshOptions()
    Say("All settings are back to their defaults. Saved players are kept.")
end

function ns.ForgetPlayers()
    wipe(db.seen)
    wipe(db.manual)
    forgotten = true
    UpdateAll()
    Say("Saved players and your own marks are cleared.")
end

local function SetNumber(field, text)
    local number, limit = tonumber(text), LIMITS[field]
    if not number or number < limit[1] or number > limit[2] then
        return Say(L["Use a number from %d to %d."]:format(limit[1], limit[2]))
    end
    ns.Set(field, number)
    Say(L["Set to %d."]:format(number))
end

local function Command(text)
    local command, value = text:lower():match("^%s*(%S*)%s*(.-)%s*$")
    if command == "yes" then Mark(true)
    elseif command == "no" then Mark(false)
    elseif command == "auto" then Mark(nil)
    elseif command == "size" or command == "height" then SetNumber(command, value)
    elseif command == "status" then
        Say(#topNames > 0 and L["Top enemy healers: %s."]:format(table.concat(topNames, ", "))
            or unclear > 0 and "The scoreboard does not show clearly who heals yet. Healer Snitch keeps checking."
            or "No healing ranks yet. They start two minutes into a match.")
        Say(ns.HelperStatus())
    elseif command == "move" then ns.MovePanel()
    elseif command == "options" then ns.OpenOptions()
    elseif command == "test" then
        testing = not testing
        UpdateAll()
        Say(testing and "Test on: every enemy nameplate gets the icon." or "Test off.")
    else
        Say("/healersnitch options opens the settings.")
        Say("/healersnitch yes, no or auto marks the player under the mouse, or your target.")
        Say("/healersnitch status lists the top enemy healers in this match and who is healing you.")
        Say("/healersnitch move lets you drag the list of teammates healing you.")
        Say("/healersnitch test shows the icon everywhere. /healersnitch size 28 and /healersnitch height 22 adjust it.")
    end
end

-- Called by the key bindings in Bindings.xml.
function HealerSnitch_Mark(value)
    if db then Mark(value, true) end
end

ns.LIMITS = LIMITS
ns.HEALER_CLASSES, ns.Say, ns.Readable = HEALER_CLASSES, Say, Readable
ns.NameKey, ns.InBattleground, ns.UpdateAll = NameKey, InBattleground, UpdateAll

local frame = CreateFrame("Frame")
for _, event in ipairs({ "PLAYER_LOGIN", "PLAYER_ENTERING_WORLD", "NAME_PLATE_UNIT_ADDED", "NAME_PLATE_UNIT_REMOVED",
    "UNIT_NAME_UPDATE", "PVP_MATCH_COMPLETE", "UPDATE_BATTLEFIELD_SCORE", "ADDON_RESTRICTION_STATE_CHANGED", "CVAR_UPDATE" }) do
    frame:RegisterEvent(event)
end

frame:SetScript("OnEvent", function(_, event, unit)
    if event == "PLAYER_LOGIN" then
        HealerSnitchDB = HealerSnitchDB or {}
        db = HealerSnitchDB
        db.seen, db.manual = db.seen or {}, db.manual or {}
        for field, value in pairs(DEFAULTS) do
            if db[field] == nil then db[field] = value end
        end
        Forget()
        SLASH_HEALERSNITCH1 = "/healersnitch"
        SlashCmdList.HEALERSNITCH = Command
        ns.CreateOptions()
        WatchScoreboard()
        C_Timer.After(8, Welcome)
    elseif not db then
        return
    elseif event == "PLAYER_ENTERING_WORLD" then
        forgotten, finished, settled = false, false, C_PvP.IsMatchComplete()
        unclear = 0
        wipe(roster)
        wipe(top)
        wipe(topNames)
        if ticker then
            ticker:Cancel()
            ticker = nil
        end
        if InBattleground() then
            if CanSort() then ShowBothTeams() else RequestScores() end
            ticker = C_Timer.NewTicker(RANK_EVERY, RankHealers)
        end
        StartNotice()
        UpdateAll()
        ReadFinalScores()
    elseif event == "CVAR_UPDATE" then
        if unit == "nameplateShowEnemies" and notice and notice.button:IsShown() and not PlatesOff() then StopNotice() end
    elseif event == "NAME_PLATE_UNIT_ADDED" then
        Update(unit)
        -- Nameplate addons hide the game's own nameplate around now, which changes the icon's height.
        C_Timer.After(0, function()
            if UnitExists(unit) then Update(unit) end
        end)
    elseif event == "NAME_PLATE_UNIT_REMOVED" then
        local plate = C_NamePlate.GetNamePlateForUnit(unit)
        if plate then Draw(plate, nil) end
    elseif event == "UNIT_NAME_UPDATE" then
        if type(unit) == "string" and unit:match("^nameplate%d+$") then Update(unit) end
    elseif event == "PVP_MATCH_COMPLETE" then
        ReadFinalScores()
        C_Timer.After(1.5, function()
            settled = true
            ReadFinalScores()
        end)
    elseif event == "ADDON_RESTRICTION_STATE_CHANGED" then
        ReadFinalScores()
    elseif event == "UPDATE_BATTLEFIELD_SCORE" then
        if InBattleground() then ReadScores() end
    end
end)
