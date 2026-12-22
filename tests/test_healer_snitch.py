"""Runs the real HealerSnitch code in Lua 5.1 against a fake client."""
import random
import re
import unittest
from pathlib import Path

from lupa.lua51 import LuaRuntime

ROOT = Path(__file__).resolve().parent.parent
ADDON = ROOT / "HealerSnitch"
FILES = [line.strip() for line in (ADDON / "HealerSnitch.toc").read_text("utf8").splitlines() if line.strip().endswith(".lua")]

CLIENT = r"""
local W = { units = {}, scores = {}, plates = {}, chat = {}, zone = "pvp", now = 5000000, requests = 0, clock = 100, timers = {}, complete = false, duration = 300, sorts = 0, handlers = {} }
local SECRET = setmetatable({}, { __add = function() error("secret used") end, __lt = function() error("secret used") end,
    __concat = function() error("secret used") end })
W.SECRET = SECRET
local function widget()
    local f = { shown = true }
    for _, n in ipairs({ "SetFrameStrata", "ClearAllPoints", "RegisterEvent" }) do f[n] = function() end end
    function f:SetSize(w) self.w = w end
    function f:SetWidth(w) self.w = w end
    function f:SetScale(s) self.scale = s end
    for _, n in ipairs({ "SetFrameLevel", "RegisterForClicks", "SetHighlightTexture", "SetOwner", "AddLine" }) do f[n] = function() end end
    function f:GetWidth() return 140 end
    function f:GetEffectiveScale() return 1 end
    function f:GetCenter() return 1000, 600 end
    function f:GetScale() return self.scale or 1 end
    function f:GetFontString() return self end
    function f:SetPoint(point, _, _, x, y) self.point, self.x, self.y = point, x, y end
    function f:SetColorTexture(r, g, b) self.r, self.g, self.b = r, g, b end
    function f:Show() self.shown = true end
    function f:Hide() self.shown = false end
    function f:SetShown(on) self.shown = on end
    function f:SetEnabled(on) self.enabled = on end
    function f:SetMotionScriptsWhileDisabled() end
    function f:GetRight() return 900 end
    function f:GetLeft() return 400 end
    function f:IsShown() return self.shown end
    for _, n in ipairs({ "SetMovable", "SetClampedToScreen", "RegisterForDrag", "EnableMouse", "SetTextColor", "StartMoving", "StopMovingOrSizing", "SetHitRectInsets", "SetAllPoints" }) do f[n] = function() end end
    function f:SetScript(kind, fn)
        if kind == "OnEvent" then W.handlers[#W.handlers + 1] = { f, fn } else f[kind] = fn end
    end
    function f:RegisterUnitEvent(event, unit) f.unitEvents = f.unitEvents or {} f.unitEvents[event] = unit end
    function f:UnregisterAllEvents() f.unitEvents = {} end
    function f:GetStringWidth() return #(self.text or "") * 8 end
    function f:CreateTexture() return widget() end
    function f:CreateFontString() local s = widget() W.frames[#W.frames + 1] = s return s end
    function f:SetText(t) f.text = t end
    function f:SetTexture(t) f.texture = t end
    function f:SetVertexColor(r, g, b) assert(r and g and b) f.r, f.g, f.b = r, g, b end
    function f:SetChecked(on) f.checked = on end
    function f:SetAlpha(a) f.alpha = a end
    function f:SetAlphaFromBoolean(b, yes, no) assert(b == SECRET) f.alpha = W.inRange and yes or no end
    function f:GetPoint() return "TOP", nil, "TOP", 5, -50 end
    return f
end
local api = { SlashCmdList = {} }
api.print = function(t) W.chat[#W.chat + 1] = t end
api.time = function() return W.now end
api.issecretvalue = function(v) return v == SECRET end
api.GetLocale = function() return W.locale or "enUS" end
api.C_AddOns = { GetAddOnMetadata = function(name, field) assert(name == "HealerSnitch" and field == "Version") return "1.0.0" end }
W.setRows, W.switches, W.frames, W.named = {}, {}, {}, {}
function W.button(text) for _, f in ipairs(W.frames) do if f.text == text then return f end end end
function W.canvas_swatch(kind) for _, f in ipairs(W.frames) do if f.kind == kind then return f end end end
api.CreateFrame = function(_, name, parent, template)
    local f = widget()
    if name then W.named[name] = f end
    if parent == api.UIParent then W.panel = f elseif parent and parent ~= api.Minimap then parent.icon = f end
    if template == "UIRadioButtonTemplate" then W.setRows[#W.setRows + 1] = f
    elseif template == "UICheckButtonTemplate" then W.switches[#W.switches + 1] = f
    elseif template then assert(template == "UIPanelButtonTemplate") end
    W.frames[#W.frames + 1] = f
    return f
end
api.UIParent = widget()
api.Minimap = widget()
api.GameTooltip = widget()
function api.GameTooltip:SetText(t) self.text, self.shown = t, false end
api.GetCursorPosition = function() return W.cursor[1], W.cursor[2] end
W.enemyPlates = "1"
api.GetCVar = function(name) assert(name == "nameplateShowEnemies") return W.enemyPlates end
api.SetCVar = function(name, value) assert(name == "nameplateShowEnemies" and not W.combat, "blocked in combat") W.enemyPlates = value end
api.SettingsPanel = widget()
api.HideUIPanel = function(f) assert(not W.combat, "blocked in combat") f:Hide() end
api.Settings = {
    RegisterCanvasLayoutCategory = function(canvas) W.canvas = canvas return { GetID = function() return 7 end } end,
    RegisterAddOnCategory = function() end,
    OpenToCategory = function(id) assert(id == 7 and not W.combat) W.canvas.OnShow(W.canvas) W.opened = true api.SettingsPanel:Show() end,
}
api.ColorPickerFrame = { Hide = function() W.picker = nil end, SetupColorPickerAndShow = function(_, info) W.picker = info end, GetColorRGB = function() return W.picked[1], W.picked[2], W.picked[3] end }
W.inRange = true
api.UnitInRange = function(u) assert(W.units[u]) return SECRET, SECRET end
api.IsInInstance = function() return W.zone ~= "none", W.zone end
api.UnitExists = function(u) return W.units[u] ~= nil end
api.UnitIsPlayer = function(u) return W.units[u].player end
api.UnitCanAttack = function(_, u) return W.units[u].enemy end
api.UnitClass = function(u) if not W.units[u] then return end return W.units[u].class, W.units[u].class end
api.UnitName = function(u) return W.units[u] and W.units[u].pvpName end
api.GetTime = function() return W.clock end
api.wipe = function(t) for k in pairs(t) do t[k] = nil end end
api.C_Timer = { After = function(_, f) W.timers[#W.timers + 1] = f end,
    NewTimer = function(_, f) W.noticeEnd = f return { Cancel = function() W.noticeEnd = nil end } end }
api.SetBattlefieldScoreFaction = function(f) W.faction = f end
api.StaticPopupDialogs, api.CANCEL = {}, "Cancel"
api.StaticPopup_Show = function(name) W.popup = assert(api.StaticPopupDialogs[name]) end
api.UnitFullName = function(u) if not W.units[u] then return end return W.units[u].name, W.units[u].server end
api.GetUnitName = function(u) local x = W.units[u] if not x or not x.name then return end if x.name == SECRET then return SECRET end return x.name .. (x.server and "-" .. x.server or "") end
api.C_NamePlate = { GetNamePlateForUnit = function(u) return W.plates[u] end }
local function Rows()
    local rows = {}
    for _, row in ipairs(W.scores) do
        if (W.faction or -1) == -1 or row.faction == W.faction then rows[#rows + 1] = row end
    end
    return rows
end
api.GetNumBattlefieldScores = function() return #Rows() end
api.C_PvP = { IsMatchComplete = function() return W.complete end, GetScoreInfo = function(i) return Rows()[i] end }
api.RequestBattlefieldScoreData = function() W.requests = W.requests + 1 end
api.C_Timer.NewTicker = function(every, f)
    local name = every == 0.5 and "helperTick" or "tick"
    W[name] = f
    return { Cancel = function() W[name] = nil end }
end
api.C_PvP.GetActiveMatchDuration = function() return W.duration end
api.InCombatLockdown = function() return W.combat or false end
W.units.player = { class = "WARRIOR" }
api.UnitIsDeadOrGhost = function(u) assert(u == "player") return W.dead or false end
api.GetBattlefieldArenaFaction = function() return W.team or 0 end
api.UnitFactionGroup = function() return "Horde", "Horde" end
api.SortBattlefieldScoreData = function(kind) assert(kind == "healing") W.sorts = W.sorts + 1 end
local writable = { HealerSnitchDB = true, SLASH_HEALERSNITCH1 = true, PVPMatchScoreboard = true, PVPMatchResults = true,
    BINDING_NAME_HEALERSNITCH_YES = true, BINDING_NAME_HEALERSNITCH_NO = true, BINDING_NAME_HEALERSNITCH_AUTO = true,
    HealerSnitch_Mark = true, HealerSnitch_OnAddonCompartmentClick = true }
local env = setmetatable({}, {
    __index = function(_, k)
        if api[k] ~= nil then return api[k] end
        if _G[k] ~= nil then return _G[k] end
        if not writable[k] then error("unknown global: " .. k, 2) end
    end,
    __newindex = function(t, k, v) if not writable[k] then error("accidental global: " .. k, 2) end rawset(t, k, v) end,
})
W.env = env
function W.load(src, name) local c = assert(loadstring(src, "@" .. name)) setfenv(c, env) W.ns = W.ns or {} c("HealerSnitch", W.ns) end
function W.fire(e, ...)
    for _, h in ipairs(W.handlers) do if not h[1].unitEvents then h[2](h[1], e, ...) end end
end
-- Like the game in a match: only the registration tells whose cast it was, the rest is hidden.
function W.unit(e, unit, ...)
    for _, h in ipairs(W.handlers) do
        if h[1].unitEvents and h[1].unitEvents[e] == unit then h[2](h[1], e, SECRET, ...) end
    end
end
function W.add(u, d) W.units[u] = d W.plates[u] = W.plates[u] or {} W.fire("NAME_PLATE_UNIT_ADDED", u) end
function W.remove(u) W.fire("NAME_PLATE_UNIT_REMOVED", u) W.units[u] = nil end
function W.slash(t) api.SlashCmdList.HEALERSNITCH(t) end
function W.see(u)
    local i = W.plates[u].icon
    if not i or not i.shown then return nil end
    local kind
    for _, entry in ipairs(W.ns.ICON_KINDS) do
        local r, g, b = W.ns.IconColor(entry.id)
        if i.picture.r == r and i.picture.g == g and i.picture.b == b then kind = entry.id end
    end
    assert(i.picture.texture == "Interface\\AddOns\\HealerSnitch\\icons\\" .. W.ns.IconSet()[kind] .. ".tga")
    local first = i.number.text == "1"
    local scale = first and 1.3 or kind == "possible" and 0.65 or 1
    assert(math.abs(i.w - W.env.HealerSnitchDB.size * scale) < 0.001)
    return first and "first" or kind
end
return W
"""


class HealerSnitch(unittest.TestCase):
    def setUp(self, locale=None):
        self.lua = LuaRuntime()
        self.w = self.lua.execute(CLIENT)
        self.w.locale = locale
        for name in FILES:
            self.w.load((ADDON / name).read_text("utf8"), name)
        self.w.fire("PLAYER_LOGIN")
        self.w.fire("PLAYER_ENTERING_WORLD")

    def add(self, unit, name="Anna", cls="PRIEST", server="Smith", enemy=True, player=True):
        self.w.add(unit, self.lua.table(name=name, server=server, enemy=enemy, player=player, **{"class": cls}))
        return self.w.see(unit)

    def finish(self, *rows):
        for i, (name, cls, healing, damage) in enumerate(rows, 1):
            self.w.scores[i] = self.lua.table(name=name, classToken=cls, faction=1, healingDone=healing, damageDone=damage)

    def test_classes(self):
        for n, cls in enumerate(["PRIEST", "DRUID", "PALADIN", "SHAMAN"], 1):
            self.assertEqual(self.add(f"nameplate{n}", f"P{n}", cls), "possible")
        self.assertIsNone(self.add("nameplate5", "Rog", "ROGUE"))
        self.assertIsNone(self.add("nameplate6", "Friend", enemy=False))
        self.assertIsNone(self.add("nameplate7", "Guard", player=False))

    def test_only_in_battlegrounds(self):
        for zone in ("none", "party", "raid"):
            self.w.zone = zone
            self.assertIsNone(self.add("nameplate1"))

    def test_recycled_plate_drops_the_icon(self):
        self.add("nameplate1")
        self.w.remove("nameplate1")
        self.assertIsNone(self.w.see("nameplate1"))
        self.assertIsNone(self.add("nameplate1", "Rog", "ROGUE"))

    def test_hidden_values_are_never_used(self):
        s = self.w.SECRET
        self.assertEqual(self.add("nameplate1", s, "PRIEST", s), "possible")
        self.assertIsNone(self.add("nameplate2", "Anna", s))
        self.assertIsNone(self.add("nameplate3", enemy=s))
        self.finish(("Anna-Smith", "PRIEST", s, s))
        self.w.complete = True
        self.w.fire("PVP_MATCH_COMPLETE")
        self.w.fire("UPDATE_BATTLEFIELD_SCORE")
        self.assertEqual(self.add("nameplate4"), "possible")

    def test_learns_after_the_match_only(self):
        self.finish(("Anna-Smith", "PRIEST", 9000, 500), ("Bo Berg", "DRUID", 100, 8000), ("Cy-Dahl", "PALADIN", 10, 10))
        self.w.fire("UPDATE_BATTLEFIELD_SCORE")
        self.assertEqual(self.add("nameplate1"), "possible")
        before = self.w.requests
        self.w.faction = 0
        self.w.complete = True
        self.w.fire("PVP_MATCH_COMPLETE")
        self.assertEqual(self.w.requests, before + 1)
        self.assertEqual(self.w.faction, -1)
        self.w.fire("UPDATE_BATTLEFIELD_SCORE")
        self.assertEqual(self.w.see("nameplate1"), "healer")
        self.assertIsNone(self.add("nameplate2", "Bo", "DRUID", "Berg"))
        self.assertEqual(self.add("nameplate3", "Cy", "PALADIN", "Dahl"), "possible")

    def test_scores_that_unlock_late_are_still_learned(self):
        s = self.w.SECRET
        self.w.complete = True
        self.finish(("Anna-Smith", "PRIEST", s, s))
        self.w.fire("PVP_MATCH_COMPLETE")
        self.w.fire("UPDATE_BATTLEFIELD_SCORE")
        self.assertEqual(self.add("nameplate1"), "possible")
        before = self.w.requests
        for timer in list(self.w.timers.values()):
            timer()
        self.w.fire("ADDON_RESTRICTION_STATE_CHANGED")
        self.assertEqual(self.w.requests, before + 2)
        self.finish(("Anna-Smith", "PRIEST", 9000, 500))
        self.w.fire("UPDATE_BATTLEFIELD_SCORE")
        self.assertEqual(self.w.see("nameplate1"), "healer")

    def test_hidden_class_comes_from_the_scoreboard(self):
        s = self.w.SECRET
        self.finish(("Anna Smith", "PRIEST", s, s), ("Rog Berg", "ROGUE", s, s))
        self.assertIsNone(self.add("nameplate1", "Anna", s))
        self.assertIsNone(self.add("nameplate2", "Rog", s, "Berg"))
        self.w.fire("UPDATE_BATTLEFIELD_SCORE")
        self.assertEqual(self.w.see("nameplate1"), "possible")
        self.assertIsNone(self.w.see("nameplate2"))

    def test_score_requests_are_limited(self):
        self.w.clock = 200
        before = self.w.requests
        for n in range(1, 11):
            self.add(f"nameplate{n}", f"P{n}", self.w.SECRET)
        self.assertEqual(self.w.requests, before + 1)

    # The enemy team, then some of ours, sorted by healing.
    MATCH = [("Ada Northwind", "DRUID", 1), ("Bea Goldleaf", "PRIEST", 0), ("Cleo Goldleaf", "DRUID", 0),
             ("Dina Oakes", "PRIEST", 1), ("Edda Brook", "PRIEST", 1), ("Finn Ashdown", "WARLOCK", 0),
             ("Greta Hill", "PALADIN", 1), ("Hugo Vale", "ROGUE", 1), ("Ivan Hill", "HUNTER", 1),
             ("Jonas Reed", "HUNTER", 0), ("Kurt Stone", "WARRIOR", 0), ("Liam Stone", "WARRIOR", 0)]

    MIXED = list(map(MATCH.__getitem__, (0, 10, 1, 8, 3, 9, 4, 7, 2, 11, 6, 5)))

    def rank(self, rows):
        s = self.w.SECRET
        self.w.scores = self.lua.table(*[self.lua.table(name=n, classToken=c, faction=f, healingDone=s, damageDone=s) for n, c, f in rows])
        self.w.timers = self.lua.table()
        self.w.tick()
        done = 1
        while done <= len(self.w.timers):
            self.w.timers[done]()
            done += 1

    def top(self):
        self.w.slash("status")
        return self.w.chat[len(self.w.chat) - 1]

    def test_top_healers_get_the_big_icon_during_the_match(self):
        for rows in (self.MATCH, self.MATCH[::-1]):
            self.setUp()
            self.assertEqual(self.add("nameplate1", "Dina", "PRIEST", "Oakes"), "possible")
            self.add("nameplate2", "Greta", "PALADIN", "Hill")
            self.add("nameplate3", "Hugo", "ROGUE", "Vale")
            self.rank(rows)
            self.assertIn("Ada Northwind, Dina Oakes, Edda Brook.", self.top())
            self.assertEqual(self.w.see("nameplate1"), "healer")
            self.assertEqual(self.w.see("nameplate2"), "possible")
            self.assertIsNone(self.w.see("nameplate3"))

    def test_the_number_one_stands_out_and_follows_the_ranking(self):
        seen = self.w.env.HealerSnitchDB.seen
        seen.adanorthwind = self.lua.table(healer=False, some=False, at=self.w.now)
        self.add("nameplate1", "Ada", "DRUID", "Northwind")
        self.add("nameplate2", "Dina", "PRIEST", "Oakes")
        self.rank(self.MATCH)
        self.assertEqual([self.w.see(f"nameplate{n}") for n in (1, 2)], ["first", "healer"])
        self.rank([self.MATCH[3], *self.MATCH[1:3], self.MATCH[0], *self.MATCH[4:]])
        self.assertEqual([self.w.see(f"nameplate{n}") for n in (1, 2)], ["possible", "first"])
        self.w.units.target = self.w.units.nameplate2
        for command, expected in (("no", None), ("yes", "first"), ("auto", "first")):
            self.w.slash(command)
            self.assertEqual(self.w.see("nameplate2"), expected)
        self.w.remove("nameplate2")
        self.assertEqual(self.add("nameplate2", "Edda", "PRIEST", "Brook"), "healer")
        self.w.fire("PLAYER_ENTERING_WORLD")
        self.assertEqual(self.w.see("nameplate2"), "possible")

    def test_heals_well_after_a_cast_do_not_count(self):
        self.raid(*self.TEAM)
        for _ in range(6):
            self.cast("raid1", heals=False)
            self.w.clock += 0.1
            self.w.unit("UNIT_COMBAT", "player", "HEAL", "", self.w.SECRET, 2)
        self.assertIn("no one steady", self.helpers())

    def test_a_damage_dealer_from_an_earlier_match_stays_small(self):
        self.w.env.HealerSnitchDB.seen.eddabrook = self.lua.table(healer=False, some=True, at=self.w.now)
        self.rank(self.MATCH)
        self.assertEqual(self.add("nameplate1", "Edda", "PRIEST", "Brook"), "possible")

    def test_mixed_order_is_not_trusted(self):
        self.assertIn("No healing ranks", self.top())
        self.rank(self.MIXED)
        self.assertIn("does not show clearly", self.top())

    def test_an_old_ranking_is_dropped_when_it_stays_unclear(self):
        self.rank(self.MATCH)
        for _ in range(3):
            self.rank(self.MIXED)
        self.assertIn("Ada Northwind", self.top())
        self.rank(self.MATCH)
        for _ in range(4):
            self.assertIn("Ada Northwind", self.top())
            self.rank(self.MIXED)
        self.assertIn("does not show clearly", self.top())
        self.w.fire("PLAYER_ENTERING_WORLD")
        self.assertIn("No healing ranks", self.top())

    def test_ranking_waits_and_leaves_an_open_scoreboard_alone(self):
        self.w.duration = 60
        self.rank(self.MATCH)
        self.w.duration = 300
        self.w.env.PVPMatchScoreboard = self.lua.eval("{ IsShown = function() return true end }")
        self.rank(self.MATCH)
        self.assertEqual(self.w.sorts, 0)

    def board(self, selected, shown="false"):
        return self.lua.eval("{ selectedTab = %d, shown = %s, hooks = {}, IsShown = function(self) return self.shown end, "
                             "HookScript = function(self, name, f) self.hooks[name] = f end, Tabs = { { factionEnum = -1 }, { factionEnum = 1 }, { factionEnum = 0 } } }" % (selected, shown))

    def toggle(self, board, shown):
        board.shown = shown
        board.hooks["OnShow" if shown else "OnHide"]()

    def test_the_scoreboard_opens_on_the_tab_the_player_chose(self):
        board = self.w.env.PVPMatchScoreboard = self.board(3)
        self.w.fire("PLAYER_LOGIN")
        self.w.faction = 0
        self.w.fire("PLAYER_ENTERING_WORLD")
        self.assertEqual(self.w.faction, -1)
        self.rank(self.MATCH)
        self.assertIn("Ada Northwind", self.top())
        self.w.timers = self.lua.table()
        self.w.tick()
        sorts = self.w.sorts
        self.toggle(board, True)
        self.w.timers[1]()
        self.assertEqual((self.w.faction, self.w.sorts), (0, sorts))
        self.toggle(board, False)
        self.assertEqual(self.w.faction, -1)
        self.w.zone = "none"
        self.w.fire("PLAYER_ENTERING_WORLD")
        self.toggle(board, True)
        self.assertEqual(self.w.faction, 0)
        self.toggle(board, False)
        self.assertEqual(self.w.faction, 0)

    def test_hidden_classes_are_known_with_the_own_team_tab_selected(self):
        self.w.env.PVPMatchScoreboard = self.board(3)
        self.w.fire("PLAYER_LOGIN")
        self.w.faction = 0
        self.w.fire("PLAYER_ENTERING_WORLD")
        self.finish(("Anna-Smith", "PRIEST", self.w.SECRET, self.w.SECRET))
        self.w.fire("UPDATE_BATTLEFIELD_SCORE")
        self.assertEqual(self.add("nameplate1", cls=self.w.SECRET), "possible")

    def test_the_results_screen_is_left_alone_once_the_scores_are_read(self):
        self.w.env.PVPMatchResults = self.board(3)
        self.finish(("Anna-Smith", "PRIEST", 100, 50))
        self.w.timers = self.lua.table()
        self.w.complete = True
        self.w.fire("PVP_MATCH_COMPLETE")
        # An answer from just before the end must not count as the final one.
        self.w.fire("UPDATE_BATTLEFIELD_SCORE")
        self.assertEqual(self.w.faction, -1)
        self.finish(("Anna-Smith", "PRIEST", 9000, 500))
        requests = self.w.requests
        self.w.timers[1]()
        self.assertEqual(self.w.requests, requests + 1)
        self.w.fire("UPDATE_BATTLEFIELD_SCORE")
        self.assertTrue(self.w.env.HealerSnitchDB.seen.annasmith.healer)
        self.assertEqual(self.w.faction, 0)
        requests = self.w.requests
        self.w.faction = 1
        self.w.fire("ADDON_RESTRICTION_STATE_CHANGED")
        self.w.fire("UPDATE_BATTLEFIELD_SCORE")
        self.assertEqual((self.w.faction, self.w.requests), (1, requests))

    def test_teammates_are_not_saved(self):
        self.w.team = 0
        self.w.complete = True
        self.w.scores = self.lua.table(*[self.lua.table(name=n, classToken="PRIEST", faction=f, healingDone=9000, damageDone=5)
                                         for n, f in (("Mate One", 0), ("Foe Two", 1))])
        self.w.fire("UPDATE_BATTLEFIELD_SCORE")
        self.assertEqual(list(self.w.env.HealerSnitchDB.seen.keys()), ["foetwo"])

    def test_a_mark_that_cannot_show_yet_says_so(self):
        self.add("nameplate1")
        self.w.units.target = self.w.units.nameplate1
        self.switch("markEnemies")
        self.w.slash("yes")
        self.assertIn("when Mark enemy healers is on", self.w.chat[len(self.w.chat)])
        self.switch("markEnemies")
        self.assertEqual(self.w.see("nameplate1"), "healer")
        self.w.slash("yes")
        self.assertIn("Marked as healer.", self.w.chat[len(self.w.chat)])
        self.w.zone = "none"
        self.w.slash("yes")
        self.assertIn("shows in battlegrounds", self.w.chat[len(self.w.chat)])

    def test_ranks_are_cleared_for_the_next_match(self):
        self.rank(self.MATCH)
        self.w.fire("PLAYER_ENTERING_WORLD")
        self.assertIn("No healing ranks", self.top())
        self.w.zone = "none"
        self.w.fire("PLAYER_ENTERING_WORLD")
        self.assertIsNone(self.w.tick)

    def test_part_time_healers_keep_the_small_icon(self):
        self.finish(("Edda Brook", "PRIEST", 9200, 24000), ("Phil Shadow", "PRIEST", 500, 24000))
        self.w.complete = True
        self.w.fire("UPDATE_BATTLEFIELD_SCORE")
        self.assertEqual(self.add("nameplate1", "Edda", "PRIEST", "Brook"), "possible")
        self.assertIsNone(self.add("nameplate2", "Phil", "PRIEST", "Shadow"))

    def raid(self, *members):
        for i in range(1, 41):
            self.w.units[f"raid{i}"] = None
        for i, (name, cls) in enumerate(members, 1):
            first, last = name.split()
            self.w.units[f"raid{i}"] = self.lua.table(name=first, server=last, pvpName=first, player=True, enemy=False, **{"class": cls})
        self.w.fire("GROUP_ROSTER_UPDATE")

    def cast(self, unit, heals=True, every=3, heal_first=False):
        self.w.clock += every
        if heals and heal_first:
            self.w.unit("UNIT_COMBAT", "player", "HEAL", "", self.w.SECRET, 2)
        self.w.unit("UNIT_SPELLCAST_SUCCEEDED", unit, self.w.SECRET, self.w.SECRET)
        if heals and not heal_first:
            self.w.clock += 0.02
            self.w.unit("UNIT_COMBAT", "player", "HEAL", "", self.w.SECRET, 2)

    def helpers(self):
        self.w.slash("status")
        return self.w.chat[len(self.w.chat)]

    TEAM = [("Maja Lund", "PRIEST"), ("Nils Borg", "ROGUE"), ("Olga Field", "DRUID")]

    def test_a_healer_who_keeps_healing_gets_an_icon(self):
        for heal_first in (False, True):
            self.setUp()
            self.raid(*self.TEAM)
            self.assertIsNone(self.add("nameplate1", "Maja", "PRIEST", "Lund", enemy=False))
            self.cast("raid1", heal_first=heal_first)
            self.cast("raid1", heal_first=heal_first)
            self.assertIn("no one steady", self.helpers())
            self.cast("raid1", heal_first=heal_first)
            self.assertIn("Maja", self.helpers())
            self.assertEqual(self.w.see("nameplate1"), "helper")
            self.assertEqual(self.w.panel.rows[1].name.text, "Maja heals you")
            self.assertTrue(self.w.panel.shown)
            self.assertFalse(self.w.panel.rows[2].shown)
            self.assertFalse(any("Stay close" in t for t in self.w.chat.values()))

    def test_the_far_label_follows_the_hidden_range(self):
        self.raid(*self.TEAM)
        for _ in range(3):
            self.cast("raid1")
        self.assertEqual(self.w.panel.rows[1].far.alpha, 0)
        self.w.inRange = False
        self.w.helperTick()
        self.assertEqual(self.w.panel.rows[1].far.alpha, 1)

    def test_healers_of_other_people_do_not_count(self):
        self.raid(*self.TEAM)
        for n in range(30):
            self.cast("raid3", heals=n % 4 == 0)
        self.assertIn("no one steady", self.helpers())

    def play(self, seed, seconds, cast_gap, ticks, aimed=0.0):
        """Random play by raid3 while others' heals tick on the player. Returns when raid3 first counted as a helper."""
        rng = random.Random(seed)
        self.setUp()
        self.raid(*self.TEAM)
        start, events = self.w.clock, []
        for every in ticks:
            t = rng.uniform(0, every)
            while t < seconds:
                events.append((t, "heal"))
                t += every
        t = cast_gap
        while t < seconds:
            events.append((t, "cast"))
            if rng.random() < aimed:
                events.append((t + rng.uniform(0, 0.02), "heal"))
            t += cast_gap * rng.uniform(0.7, 1.3)
        for t, kind in sorted(events):
            self.w.clock = start + t
            if kind == "heal":
                self.w.unit("UNIT_COMBAT", "player", "HEAL", "", self.w.SECRET, 2)
            else:
                self.w.unit("UNIT_SPELLCAST_SUCCEEDED", "raid3", self.w.SECRET, self.w.SECRET)
                if self.w.ns.IsHelper("raid3"):
                    return t
            if kind == "heal" and self.w.ns.IsHelper("raid3"):
                return t
        return None

    def test_someone_elses_ticks_rarely_make_a_helper(self):
        for gap in (2, 3, 5):
            for ticks in ((3,), (3, 3)):
                wrong = sum(self.play(seed, 300, gap, ticks) is not None for seed in range(20))
                self.assertLessEqual(wrong, 2, (gap, ticks))

    def test_a_real_helper_is_found_through_the_ticks(self):
        for gap in (2, 3):
            for ticks in ((), (3,)):
                found = [self.play(seed, 60, gap, ticks, aimed=0.8) for seed in range(20)]
                self.assertGreaterEqual(sum(t is not None for t in found), 18, (gap, ticks))

    def test_the_player_is_never_their_own_helper(self):
        self.raid(*self.TEAM)
        self.w.units.player = self.w.units.raid1
        self.w.fire("GROUP_ROSTER_UPDATE")
        for _ in range(5):
            self.cast("raid1")
        self.assertIn("no one steady", self.helpers())

    def test_done_goes_away_when_a_healer_is_listed(self):
        self.raid(*self.TEAM)
        self.w.slash("move")
        self.w.slash("move")
        for _ in range(3):
            self.cast("raid1")
        self.assertTrue(self.w.panel.shown)
        self.assertFalse(self.w.panel.done.shown)
        self.assertFalse(self.w.panel.back.shown)

    def test_only_healing_classes_and_only_heals_count(self):
        self.raid(*self.TEAM)
        for _ in range(5):
            self.cast("raid2")
            self.w.clock += 3
            self.w.unit("UNIT_SPELLCAST_SUCCEEDED", "raid1", self.w.SECRET)
            self.w.unit("UNIT_COMBAT", "player", "WOUND", "", self.w.SECRET, 1)
        self.assertIn("no one steady", self.helpers())

    def test_a_helper_moves_with_the_raid_order_and_fades(self):
        self.raid(*self.TEAM)
        self.add("nameplate1", "Maja", "PRIEST", "Lund", enemy=False)
        for _ in range(3):
            self.cast("raid1")
        self.raid(self.TEAM[2], self.TEAM[0])
        self.assertTrue(self.w.ns.IsHelper("raid2"))
        self.assertFalse(self.w.ns.IsHelper("raid1"))
        self.w.clock += 61
        self.w.helperTick()
        self.assertIsNone(self.w.see("nameplate1"))
        self.assertFalse(self.w.panel.shown)

    def test_a_helper_who_leaves_is_dropped(self):
        self.raid(*self.TEAM)
        for _ in range(3):
            self.cast("raid1")
        self.raid(self.TEAM[1])
        self.w.helperTick()
        self.assertFalse(self.w.panel.shown)

    def test_helpers_are_for_battlegrounds_and_reset_each_match(self):
        self.raid(*self.TEAM)
        for _ in range(3):
            self.cast("raid1")
        self.w.fire("PLAYER_ENTERING_WORLD")
        self.assertIn("no one steady", self.helpers())
        self.w.zone = "none"
        self.w.fire("PLAYER_ENTERING_WORLD")
        self.assertIsNone(self.w.helperTick)
        for _ in range(3):
            self.cast("raid1")
        self.assertIn("in battlegrounds", self.helpers())

    def test_the_list_can_be_moved(self):
        self.w.slash("move")
        self.assertEqual(self.w.panel.rows[1].name.text, "Drag me")
        self.w.panel.OnDragStop()
        self.assertEqual(list(self.w.env.HealerSnitchDB.panel.values()), ["TOP", "TOP", 5, -50])
        self.w.slash("move")
        self.assertFalse(self.w.panel.shown)

    def test_old_results_are_forgotten(self):
        seen = self.w.env.HealerSnitchDB.seen
        seen.annasmith = self.lua.table(healer=True, at=self.w.now - 15 * 86400)
        seen.boberg = self.lua.table(healer=True, at=self.w.now - 86400)
        self.w.fire("PLAYER_LOGIN")
        self.assertIsNone(seen.annasmith)
        self.assertIsNotNone(seen.boberg)

    def test_manual_marks_win(self):
        self.add("nameplate1")
        self.w.units.target = self.w.units.nameplate1
        for command, expected in (("yes", "healer"), ("no", None), ("auto", "possible")):
            self.w.slash(command)
            self.assertEqual(self.w.see("nameplate1"), expected)

    def test_mark_does_not_spread_to_the_same_first_name(self):
        self.w.add("target", self.lua.table(name="Anna", server="Smith", pvpName="Anna", enemy=True, player=True, **{"class": "PRIEST"}))
        self.w.slash("yes")
        self.w.add("nameplate2", self.lua.table(name="Anna", server="Berg", pvpName="Anna", enemy=True, player=True, **{"class": "PRIEST"}))
        self.assertEqual(self.w.see("nameplate2"), "possible")

    def test_mark_without_a_player(self):
        self.w.slash("yes")
        self.assertIn("first", self.w.chat[len(self.w.chat)])

    def test_teammates_cannot_be_marked(self):
        self.w.units.target = self.lua.table(name="Clay", server="Smith", pvpName="Clay", enemy=False, player=True, **{"class": "PRIEST"})
        for mark in (lambda: self.w.slash("yes"), lambda: self.w.env.HealerSnitch_Mark(False)):
            mark()
            self.assertIn("players you can attack", self.w.chat[len(self.w.chat)])
        self.w.units.target.enemy = self.w.SECRET
        self.w.slash("yes")
        self.assertIn("players you can attack", self.w.chat[len(self.w.chat)])
        self.assertEqual(len(list(self.w.env.HealerSnitchDB.manual.keys())), 0)
        self.w.units.target.enemy = False
        self.w.env.HealerSnitchDB.manual.claysmith = True
        self.w.env.HealerSnitch_Mark(None)
        self.assertIn("Back to automatic.", self.w.chat[len(self.w.chat)])
        self.assertIsNone(self.w.env.HealerSnitchDB.manual.claysmith)

    def test_the_icon_sits_lower_on_the_games_own_nameplates(self):
        self.add("nameplate1")
        self.assertEqual(self.w.plates.nameplate1.icon.y, 22)
        own = self.lua.eval("{ visible = true, IsVisible = function(self) return self.visible end, GetParent = function(self) return self.parent end }")
        own.parent = self.w.plates.nameplate1
        self.w.plates.nameplate1.UnitFrame = own
        self.add("nameplate1")
        self.assertEqual(self.w.plates.nameplate1.icon.y, 0)
        own.visible = False
        self.w.timers[len(self.w.timers)]()
        self.assertEqual(self.w.plates.nameplate1.icon.y, 22)
        self.w.slash("height 30")
        own.visible = True
        self.add("nameplate1")
        self.assertEqual(self.w.plates.nameplate1.icon.y, 8)
        own.parent = None
        self.add("nameplate1")
        self.assertEqual(self.w.plates.nameplate1.icon.y, 30)

    def test_test_mode_and_numbers(self):
        self.w.zone = "none"
        self.assertIsNone(self.add("nameplate1", "Boar", "WARRIOR", player=False))
        self.w.slash("test")
        self.add("nameplate2", "Wolf", "WARRIOR", player=False)
        self.assertEqual(self.w.see("nameplate1"), "first")
        self.assertEqual(self.w.see("nameplate2"), "healer")
        self.w.slash("size 40")
        self.assertEqual(self.w.plates.nameplate1.icon.w, 52)
        self.assertEqual(self.w.plates.nameplate2.icon.w, 40)
        for bad in ("size 900", "size", "height x"):
            self.w.slash(bad)
        self.assertEqual(self.w.env.HealerSnitchDB.size, 40)
        self.w.slash("test")
        self.assertIsNone(self.w.see("nameplate1"))

    def picture(self, unit="nameplate1"):
        picture = self.w.plates[unit].icon.picture
        return picture.texture.split("\\")[-1], [round(picture[c], 2) for c in "rgb"]

    def test_every_icon_file_exists(self):
        used = {s[kind] for s in self.w.ns.ICON_SETS.values() for kind in ("healer", "possible", "helper")}
        self.assertEqual({f.stem for f in (ADDON / "icons").iterdir()}, used | {"logo"})
        for name in used:
            head = (ADDON / "icons" / f"{name}.tga").read_bytes()[:18]
            self.assertEqual((head[2], head[12], head[14], head[16]), (2, 64, 64, 32), name)

    def test_the_plus_is_the_default_and_the_set_can_be_changed(self):
        self.add("nameplate1")
        self.assertEqual(self.picture()[0], "plus-possible.tga")
        self.w.slash("options")
        self.assertEqual([row.checked for row in self.w.setRows.values() if row.set], [True, False, False, False])
        self.w.setRows[2].OnClick()
        self.assertEqual(self.picture()[0], "target-possible.tga")
        self.assertEqual([row.checked for row in self.w.setRows.values() if row.set], [False, True, False, False])
        self.w.fire("PLAYER_LOGIN")
        self.assertEqual(self.w.ns.IconSet().id, "target")

    def test_an_unknown_saved_set_falls_back_to_the_default(self):
        self.w.env.HealerSnitchDB.iconSet = "gone"
        self.add("nameplate1")
        self.assertEqual(self.picture()[0], "plus-possible.tga")

    def test_colours_change_at_once_and_can_be_cancelled_and_reset(self):
        self.w.slash("test")
        self.add("nameplate1")
        before = self.picture()
        self.w.slash("options")
        swatch = self.w.canvas_swatch("healer")
        for choice, after in (("cancel", before), ("keep", ("plus-healer.tga", [0.1, 0.2, 0.3]))):
            swatch.OnClick()
            self.assertEqual([round(self.w.picker[c], 2) for c in "rgb"], before[1])
            self.w.picked = self.lua.table(0.1, 0.2, 0.3)
            self.w.picker.swatchFunc()
            self.assertEqual(self.picture()[1], [0.1, 0.2, 0.3])
            if choice == "cancel":
                self.w.picker.cancelFunc()
            self.assertEqual(self.picture(), after)
        self.w.picked = self.lua.table(0.9, 0.9, 0.9)
        swatch.OnClick()
        self.w.picker.swatchFunc()
        self.w.picker.cancelFunc()
        self.assertEqual(self.picture()[1], [0.1, 0.2, 0.3])
        self.w.button("Reset colours").OnClick()
        self.assertIsNone(self.w.picker)
        self.assertEqual(self.picture(), before)

    def test_the_list_uses_the_chosen_icon(self):
        self.w.slash("move")
        self.w.slash("options")
        self.assertIn("plus-helper", self.w.panel.rows[1].picture.texture)
        self.w.setRows[3].OnClick()
        self.assertIn("shield", self.w.panel.rows[1].picture.texture)

    def test_options_wait_for_combat_to_end(self):
        self.w.combat = True
        self.w.slash("options")
        self.assertIsNone(self.w.opened)
        self.assertIn("after combat", self.w.chat[len(self.w.chat)])

    def switch(self, field):
        self.w.slash("options")
        next(s for s in self.w.switches.values() if s.field == field).OnClick()

    def test_marking_can_be_switched_off(self):
        self.add("nameplate1")
        self.switch("markEnemies")
        self.assertIsNone(self.w.see("nameplate1"))
        self.rank(self.MATCH)
        self.assertEqual(self.w.sorts, 0)
        self.w.fire("PLAYER_LOGIN")
        self.assertFalse(self.w.env.HealerSnitchDB.markEnemies)
        self.switch("markEnemies")
        self.assertEqual(self.w.see("nameplate1"), "possible")

    def test_helpers_can_be_switched_off(self):
        self.raid(*self.TEAM)
        self.add("nameplate1", "Maja", "PRIEST", "Lund", enemy=False)
        for _ in range(3):
            self.cast("raid1")
        self.assertEqual(self.w.see("nameplate1"), "helper")
        self.switch("showHelpers")
        self.assertIsNone(self.w.see("nameplate1"))
        self.assertFalse(self.w.panel.shown)
        self.assertIsNone(self.w.helperTick)
        for _ in range(3):
            self.cast("raid1")
        self.assertIsNone(self.w.see("nameplate1"))
        self.switch("showHelpers")
        for _ in range(3):
            self.cast("raid1")
        self.assertEqual(self.w.see("nameplate1"), "helper")

    def test_the_chat_line_is_off_until_switched_on_and_says_it_once(self):
        self.assertFalse(self.w.env.HealerSnitchDB.chatHelpers)
        self.switch("chatHelpers")
        self.raid(*self.TEAM)
        for _ in range(6):
            self.cast("raid1")
        self.assertTrue(self.w.panel.shown)
        self.assertEqual(sum("Stay close" in t for t in self.w.chat.values()), 1)

    def test_the_list_hides_while_dead(self):
        self.raid(*self.TEAM)
        for _ in range(3):
            self.cast("raid1")
        self.w.dead = True
        self.w.helperTick()
        self.assertFalse(self.w.panel.shown)
        self.w.dead = False
        self.w.helperTick()
        self.assertTrue(self.w.panel.shown)

    def test_the_buttons_on_the_page(self):
        self.add("nameplate1")
        self.w.env.HealerSnitchDB.seen.annasmith = self.lua.table(healer=True, some=True, at=self.w.now)
        self.w.slash("options")
        self.assertEqual(self.w.button("Icon size: 28").text, "Icon size: 28")
        for _ in range(40):
            self.w.button("+").OnClick()
        self.assertEqual(self.w.env.HealerSnitchDB.size, 64)
        self.assertEqual(self.w.see("nameplate1"), "healer")
        self.w.button("Move the list").OnClick()
        self.assertEqual(self.w.panel.rows[1].name.text, "Drag me")
        self.assertFalse(self.w.env.SettingsPanel.shown)
        self.assertTrue(self.w.panel.done.shown)
        self.w.panel.done.OnClick()
        self.assertFalse(self.w.panel.shown)
        self.w.slash("options")
        self.w.combat = True
        self.w.button("Move the list").OnClick()
        self.assertTrue(self.w.env.SettingsPanel.shown)
        self.w.button("Lock the list").OnClick()
        self.assertFalse(self.w.panel.shown)
        self.w.combat = False
        self.w.button("Forget saved players").OnClick()
        self.assertEqual(self.w.see("nameplate1"), "healer")
        self.assertIn("own marks", self.w.popup.text)
        self.w.popup.OnAccept()
        self.assertEqual(self.w.see("nameplate1"), "possible")

    def notice(self):
        frame = next((f for f in self.w.frames.values() if isinstance(f.text, str) and f.text.startswith(("Healer Snitch needs", "Enemy nameplates"))), None)
        return frame.text if frame and self.w.noticeEnd else None

    def start(self, duration=0):
        self.w.duration = duration
        self.w.fire("PLAYER_ENTERING_WORLD")

    def test_the_reminder_shows_once_and_leaves(self):
        self.start()
        self.assertIn("two minutes", self.notice())
        self.w.noticeEnd()
        self.assertIsNone(self.notice())
        self.start(300)
        self.assertIsNone(self.notice())

    def test_the_warning_turns_nameplates_on(self):
        self.w.enemyPlates = "0"
        self.start(300)
        self.assertIn("nameplates are off", self.notice())
        button = self.w.button("Turn them on")
        self.assertTrue(button.shown)
        self.w.combat = True
        button.OnClick()
        self.assertEqual(self.w.enemyPlates, "0")
        self.assertIn("after it", self.w.chat[len(self.w.chat)])
        self.w.combat = False
        button.OnClick()
        self.assertEqual(self.w.enemyPlates, "1")
        self.assertIsNone(self.notice())
        self.w.enemyPlates = "0"
        self.start(300)
        self.w.fire("CVAR_UPDATE", "nameplateShowEnemies", "1")
        self.assertIsNotNone(self.notice())
        self.w.enemyPlates = "1"
        self.w.fire("CVAR_UPDATE", "nameplateShowEnemies", "1")
        self.assertIsNone(self.notice())
        self.start()
        self.assertIn("two minutes", self.notice())
        self.assertFalse(button.shown)

    def test_the_reminder_can_be_switched_off_and_stays_out_of_the_open_world(self):
        self.start()
        self.switch("matchNotice")
        self.assertIsNone(self.notice())
        self.start()
        self.assertIsNone(self.notice())
        self.switch("matchNotice")
        self.assertIn("two minutes", self.notice())
        self.switch("markEnemies")
        self.assertIsNone(self.notice())
        self.switch("markEnemies")
        self.w.zone = "none"
        self.start()
        self.assertIsNone(self.notice())

    def test_the_warning_has_its_own_switch(self):
        self.w.enemyPlates = "0"
        self.switch("plateWarning")
        self.start()
        self.assertIn("two minutes", self.notice())
        self.assertFalse(self.w.button("Turn them on").shown)
        self.start(300)
        self.assertIsNone(self.notice())
        self.switch("plateWarning")
        self.assertIn("nameplates are off", self.notice())
        self.switch("matchNotice")
        self.start()
        self.assertIn("nameplates are off", self.notice())
        self.w.enemyPlates = "1"
        self.start()
        self.assertIsNone(self.notice())

    def test_only_the_top_healer_mode(self):
        seen = self.w.env.HealerSnitchDB.seen
        seen.dinaoakes = self.lua.table(healer=True, some=True, at=self.w.now)
        self.add("nameplate1", "Ada", "DRUID", "Northwind")
        self.add("nameplate2", "Dina", "PRIEST", "Oakes")
        self.add("nameplate3", "Greta", "PALADIN", "Hill")
        self.rank(self.MATCH)
        self.switch("onlyTop")
        self.assertEqual([self.w.see(f"nameplate{n}") for n in (1, 2, 3)], ["first", None, None])
        self.w.units.target = self.w.units.nameplate3
        self.w.slash("yes")
        self.assertEqual(self.w.see("nameplate3"), "healer")
        self.switch("onlyTop")
        self.assertEqual(self.w.see("nameplate2"), "healer")

    def test_every_top_healer_can_get_a_number(self):
        self.add("nameplate1", "Ada", "DRUID", "Northwind")
        self.add("nameplate2", "Dina", "PRIEST", "Oakes")
        self.add("nameplate3", "Greta", "PALADIN", "Hill")
        self.rank(self.MATCH)
        numbers = lambda: [self.w.plates[f"nameplate{n}"].icon.number.text for n in (1, 2, 3)]
        self.assertEqual(numbers(), ["1", "", ""])
        self.switch("numberAll")
        self.assertEqual(numbers(), ["1", "2", ""])
        self.assertEqual(self.w.see("nameplate2"), "healer")

    def test_the_icon_can_sit_beside_the_nameplate(self):
        self.add("nameplate1")
        icon = self.w.plates.nameplate1.icon
        self.assertEqual((icon.point, icon.y), ("BOTTOM", 22))
        self.w.slash("options")
        sides = {row.side: row for row in self.w.setRows.values() if row.side}
        checked = lambda: [s for s in ("above", "left", "right") if sides[s].checked]
        self.assertEqual(checked(), ["above"])
        sides["left"].OnClick()
        self.assertEqual((icon.point, icon.y, checked()), ("RIGHT", 0, ["left"]))
        self.w.slash("height 30")
        self.assertEqual(icon.y, 8)
        sides["right"].OnClick()
        self.assertEqual((icon.point, checked()), ("LEFT", ["right"]))
        sides["above"].OnClick()
        self.assertEqual((icon.point, checked()), ("BOTTOM", ["above"]))

    def test_the_list_size_changes_at_once(self):
        self.raid(*self.TEAM)
        for _ in range(3):
            self.cast("raid1")
        self.assertEqual(self.w.panel.scale, 1)
        self.w.slash("options")
        plus = [f for f in self.w.frames.values() if f.text == "+"]
        for _ in range(20):
            plus[2].OnClick()
        self.assertEqual(self.w.env.HealerSnitchDB.listScale, 200)
        self.assertEqual(self.w.panel.scale, 2)
        self.assertIn("List size: 200%", [f.text for f in self.w.frames.values()])

    def test_the_list_stays_put_when_its_size_changes(self):
        self.raid(*self.TEAM)
        for _ in range(3):
            self.cast("raid1")
        panel = self.w.panel
        self.assertEqual(panel.y, 160)
        panel.OnDragStop()
        self.assertEqual(list(self.w.env.HealerSnitchDB.panel.values()), ["TOP", "TOP", 5, -50])
        self.w.ns.Set("listScale", 200)
        self.assertEqual((panel.scale, panel.y), (2, -25))
        panel.OnDragStop()
        self.assertEqual(self.w.env.HealerSnitchDB.panel[4], -100)
        self.w.ns.ResetAll()
        self.assertEqual((panel.scale, panel.y), (1, 160))

    def test_reset_all_settings_keeps_saved_players(self):
        db = self.w.env.HealerSnitchDB
        db.seen.annasmith = self.lua.table(healer=True, some=True, at=self.w.now)
        self.add("nameplate1")
        self.w.slash("options")
        self.w.button("+").OnClick()
        next(row for row in self.w.setRows.values() if row.side == "right").OnClick()
        for field in ("markEnemies", "onlyTop"):
            next(s for s in self.w.switches.values() if s.field == field).OnClick()
        db.colors = self.lua.table(healer=self.lua.table(1, 1, 1))
        db.panel = self.lua.table("TOP", "TOP", 5, -50)
        self.assertIsNone(self.w.see("nameplate1"))
        self.w.button("Reset all settings").OnClick()
        self.assertEqual((db.size, db.iconSide, db.markEnemies, db.onlyTop, db.colors, db.panel), (28, "above", True, False, None, None))
        self.assertTrue(db.seen.annasmith)
        self.assertEqual(self.w.see("nameplate1"), "healer")
        self.assertTrue(next(s for s in self.w.switches.values() if s.field == "markEnemies").checked)

    def test_version_menu_entry_and_key_bindings(self):
        self.w.slash("options")
        self.assertIn("Version 1.0.0", [f.text for f in self.w.frames.values()])
        self.w.opened = None
        self.w.env.HealerSnitch_OnAddonCompartmentClick()
        self.assertTrue(self.w.opened)
        self.add("nameplate1", "Rog", "ROGUE")
        self.add("nameplate2", "Ulf", "WARRIOR", "Dale")
        self.w.units.target = self.w.units.nameplate1
        self.w.units.mouseover = self.w.units.nameplate2
        self.w.env.HealerSnitch_Mark(True)
        self.assertEqual(self.w.see("nameplate1"), "healer")
        self.assertIsNone(self.w.see("nameplate2"))
        self.w.units.target = None
        self.w.env.HealerSnitch_Mark(True)
        self.assertIn("Target a player first.", self.w.chat[len(self.w.chat)])
        self.w.units.target = self.w.units.nameplate1
        self.w.env.HealerSnitch_Mark(None)
        self.assertIsNone(self.w.see("nameplate1"))
        bindings = (ADDON / "Bindings.xml").read_text("utf8")
        for name in ("YES", "NO", "AUTO"):
            self.assertIn(f'name="HEALERSNITCH_{name}"', bindings)
            self.assertTrue(self.w.env[f"BINDING_NAME_HEALERSNITCH_{name}"])
        self.assertIn("## AddonCompartmentFunc: HealerSnitch_OnAddonCompartmentClick", (ADDON / "HealerSnitch.toc").read_text("utf8"))

    def test_the_minimap_button(self):
        button = self.w.named.HealerSnitchMinimapButton
        self.assertTrue(button.shown)
        self.assertEqual((round(button.x), round(button.y)), (-70, -26))
        self.w.opened = None
        button.OnClick()
        self.assertTrue(self.w.opened)
        self.w.cursor = self.lua.table(1000, 700)
        button.OnDragStart()
        button.OnUpdate()
        button.OnDragStop()
        self.assertIsNone(button.OnUpdate)
        self.assertEqual(self.w.env.HealerSnitchDB.minimapAngle, 90)
        self.assertEqual((round(button.x), round(button.y)), (0, 75))
        self.switch("minimapButton")
        self.assertFalse(button.shown)
        self.w.button("Reset all settings").OnClick()
        self.assertTrue(button.shown)
        self.assertEqual(self.w.env.HealerSnitchDB.minimapAngle, 200)

    def test_the_chat_message_is_a_choice_under_the_healer_list(self):
        self.w.slash("options")
        chat = next(s for s in self.w.switches.values() if s.field == "chatHelpers")
        self.assertEqual((chat.checked, chat.enabled), (False, True))
        self.switch("showHelpers")
        self.assertFalse(chat.enabled)
        self.switch("showHelpers")
        self.assertTrue(chat.enabled)
        subs = [s for s in self.w.switches.values() if s.under == "markEnemies"]
        self.assertEqual(sorted(s.field for s in subs), ["matchNotice", "numberAll", "onlyTop", "plateWarning"])
        self.switch("markEnemies")
        self.assertFalse(any(s.enabled for s in subs))
        subs[0].OnEnter()
        self.assertIn("Needs Mark enemy healers.", self.w.env.GameTooltip.text)
        texts = [f.text for f in self.w.frames.values()]
        for heading in ("Enemy healers", "Your healers", "General"):
            self.assertIn(heading, texts)

    def test_settings_explain_themselves_on_hover(self):
        self.w.slash("options")
        tip = self.w.env.GameTooltip
        for switch in self.w.switches.values():
            switch.OnEnter()
            self.assertTrue(tip.shown and len(tip.text) > 40, switch.field)
            switch.OnLeave()
            self.assertFalse(tip.shown)
        self.w.button("Reset all settings").OnEnter()
        self.assertIn("Saved players stay", tip.text)
        next(row for row in self.w.setRows.values() if row.side == "left").OnEnter()
        self.assertIn("space above the nameplate", tip.text)
        self.setUp("deDE")
        self.w.slash("options")
        next(s for s in self.w.switches.values() if s.field == "onlyTop").OnEnter()
        self.assertIn("nur ein Symbol", self.w.env.GameTooltip.text)

    def test_the_addon_speaks_the_clients_language(self):
        self.setUp("deDE")
        self.w.slash("options")
        texts = [f.text for f in self.w.frames.values() if isinstance(f.text, str)]
        self.assertIn("Gegnerische Heiler markieren", texts)
        self.assertIn("Symbolgröße: 28", texts)
        self.w.slash("status")
        self.assertIn("Noch keine Heilungsränge", self.w.chat[len(self.w.chat) - 1])
        self.start()
        self.assertTrue(self.w.noticeEnd)
        self.assertTrue(any("zwei Minuten" in t for t in (f.text for f in self.w.frames.values()) if isinstance(t, str)))
        self.setUp("ptBR")
        self.w.slash("options")
        self.assertIn("Mark enemy healers", [f.text for f in self.w.frames.values()])

    def test_every_text_is_translated_with_the_same_placeholders(self):
        source = "\n".join((ADDON / f).read_text("utf8") for f in FILES if f != "Locale.lua")
        locale = (ADDON / "Locale.lua").read_text("utf8")
        shown = set(re.findall(r'(?:L\[|Say\()"((?:[^"\\]|\\.)+)"', source))
        shown |= set(re.findall(r'(?:Label|Button)\("([^"]+)"', source)) - {"", "-", "+", "Healer Snitch"}
        shown |= set(re.findall(r'(?:name|tip|heading) = "([^"]+)"', source)) - {"Healer Snitch"}
        shown |= set(re.findall(r'Tip\(\w+, "([^"]+)"\)', source))
        shown |= set(re.findall(r'\),\s*\n\s*"([^"]+)"\)', source))
        shown |= set(re.findall(r'(?:and|or|return) "([A-Z][^"]*[a-z][^"]*)"', source))
        shown |= set(re.findall(r'(?:above|left|right) = "([^"]+)"', source))
        shown |= set(re.findall(r'L\["([^"]+)"\]', locale))
        blocks = re.split(r"\nTRANSLATIONS\.(\w+) = \{", locale)[1:]
        self.assertEqual([blocks[i] for i in range(0, len(blocks), 2)], ["deDE", "frFR", "esES", "ruRU"])
        for name, body in zip(blocks[::2], blocks[1::2]):
            pairs = dict(re.findall(r'\["((?:[^"\\]|\\.)+)"\] = "((?:[^"\\]|\\.)*)"', body.split("\n}")[0]))
            self.assertEqual(sorted(shown - set(pairs)), [], name)
            self.assertEqual(sorted(set(pairs) - shown), [], name)
            for english, text in pairs.items():
                self.assertEqual(re.findall(r"%[sd%]", english), re.findall(r"%[sd%]", text), (name, english))

    def test_the_welcome_shows_once(self):
        def welcome():
            before, waiting = len(self.w.chat), len(self.w.timers)
            self.w.fire("PLAYER_LOGIN")
            for timer in list(self.w.timers.values())[waiting:]:
                timer()
            return len(self.w.chat) - before
        self.assertEqual(welcome(), 2)
        self.assertEqual(welcome(), 0)

    def test_large_battlegrounds_mark_more_healers(self):
        classes = ["PRIEST"] * 8 + ["WARRIOR"] * 12
        rows = [(f"Foe {team}{n}", cls, team) for n, cls in enumerate(classes) for team in (1, 0)]
        self.rank(rows)
        self.assertEqual(self.top().count("Foe"), 6)

    def test_forgotten_players_stay_forgotten_for_the_rest_of_the_match(self):
        self.finish(("Anna-Smith", "PRIEST", 9000, 500))
        self.w.complete = True
        self.w.fire("UPDATE_BATTLEFIELD_SCORE")
        self.assertIsNotNone(self.w.env.HealerSnitchDB.seen.annasmith)
        self.w.slash("options")
        self.w.button("Forget saved players").OnClick()
        self.w.popup.OnAccept()
        self.w.fire("UPDATE_BATTLEFIELD_SCORE")
        self.assertIsNone(self.w.env.HealerSnitchDB.seen.annasmith)
        self.w.fire("PLAYER_ENTERING_WORLD")
        self.w.fire("UPDATE_BATTLEFIELD_SCORE")
        self.assertIsNotNone(self.w.env.HealerSnitchDB.seen.annasmith)

    def test_the_other_team_is_the_enemy_for_both_sides(self):
        for team, enemy in ((0, "Ada Northwind"), (1, "Kurt Healer")):
            self.setUp()
            self.w.team = team
            self.rank([*self.MATCH, ("Kurt Healer", "SHAMAN", 0)] if team == 0 else [("Kurt Healer", "SHAMAN", 0), *self.MATCH])
            self.assertIn(f"Top enemy healers: {enemy}", self.top())


if __name__ == "__main__":
    unittest.main()
