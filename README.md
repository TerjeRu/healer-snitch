# Healer Snitch

Healer Snitch is a battleground addon for World of Warcraft: Forever. It does two things:

1. **It marks the enemy healer to kill first.** A large orange icon with a 1 beside it sits above the enemy who has healed the most in this match.
2. **It shows who keeps you alive.** When a teammate keeps healing you, their name appears on screen. A red "too far" warns you the moment you leave their range.

Both show up right where you're already looking.

![A warrior charges at the enemy druid marked with the orange icon and a 1, interrupts the heal and chases the druid off.](images/charge.gif)

## What you see

![A fight at the farm in Arathi Basin. Enemy healers have orange and white icons above their nameplates, and a line of text says who is healing the player.](images/farm-fight.png)

There are four icons, and four sets of shapes to choose from:

![The four icons in each of the four icon sets. Healer plus, the default, uses triangles and a plus in a circle. Target and heart uses crosshairs, a ring and a heart. Arrows and shield uses chevrons and a shield. Skull and heart uses skulls and a heart. The top healer icon is the largest and has a 1 beside it, and the might-be-a-healer icon is the smallest.](images/icon-guide.png)

| Icon | Who gets it |
| --- | --- |
| Top healer (large, orange, with a 1) | The enemy with the most healing in this match |
| Enemy healer (orange) | The next top enemy healers, an enemy who healed in an earlier match, or a player you marked yourself |
| Might be a healer (small, white) | An enemy priest, druid, paladin or shaman who could be healing |
| Heals you (blue) | A teammate who keeps healing you. Turn on friendly nameplates to see it. |

The ranking starts two minutes into the match and updates every 15 seconds. Healers you've met in earlier matches and players you've marked get their orange icon from the start.

Your healers are also listed on screen, up to two at a time: "Anna heals you". A healer leaves the list after a minute without a heal on you.

Healer Snitch works with the game's own nameplates and with Plater.

## Install

1. Download the zip file from the [latest release](https://github.com/TerjeRu/healer-snitch/releases/latest).
2. Unzip it into `World of Warcraft\_forever_\Interface\AddOns`. You now have a `HealerSnitch` folder there.
3. Restart the game.
4. Turn on enemy nameplates. If you forget, Healer Snitch gives you a button for it when you enter a battleground. Turn on friendly nameplates too if you want the blue icon above your healer.
5. Join a battleground. The top healers are marked after two minutes.

## Settings

Type `/healersnitch options` or click the minimap button.

![The Healer Snitch settings page: icon sets, colours, size and position on the left, and switches for enemy healers, your healers and the minimap button on the right.](images/settings.png)

- Choose an icon set, and any colour for each kind of icon.
- Switch off the half you don't need.
- Mark only the top healer, or put a number on every top healer.
- Change the size and height of the icons, and put them above, left or right of the nameplate.
- Move the list of healers and change its size.
- Get a chat message when a teammate keeps healing you.
- Switch off the messages at the start of a match, or hide the minimap button.

| Command | What it does |
| --- | --- |
| `/healersnitch yes` | Marks the player under your mouse, or your target, as a healer |
| `/healersnitch no` | Hides the icon for that player |
| `/healersnitch auto` | Removes your own mark |
| `/healersnitch status` | Lists the top enemy healers and who is healing you |
| `/healersnitch test` | Shows the icon on every enemy, to try out the size and colour |
| `/healersnitch size 28` | Sets the icon size, from 12 to 64 |
| `/healersnitch height 22` | Sets how high the icon sits, from -60 to 100 |
| `/healersnitch move` | Lets you drag the list of healers |

You can bind keys for `yes`, `no` and `auto` under Options, Keybindings, Healer Snitch. The keys work on your target.

Healer Snitch is in English, German, French, Spanish and Russian.

## Why I made it

I made it because my warrior deals low damage. Not because I'm bad at PvP (I am, but that's beside the point here).

I plan to be the main tank in a raiding guild. In TBC I ran a ton of dungeons from level 30 and up, and that's where I made friends and learned to tank. In my opinion, taking the low levels seriously is what makes a good player later. So this time I level as Protection too. I also go above and beyond for gear like the Defiler's Talisman from Arathi Basin, with its sweet +6 stamina and damage reduction.

![The Defiler's Talisman tooltip: +6 Stamina, absorbs 347 to 423 physical damage for 15 seconds, requires The Defilers at Friendly.](images/talisman.png)

*My precious. Three days and 14 Arathi Basin runs so far, and still not Friendly.*

I play battlegrounds the same way. When I join, I commit to the team, because a won match is worth more than any personal kill. I avoid fights on the roads when I can, and I stay close to the flag. When a cheap rogue saps me there, I put a quick warning in chat so the team knows.

Low damage aside, my class is very survivable and has some nice tricks up its sleeve. I can survive a long time if I glue myself to a healer on my team. And I can actually turn the tide by harassing enemy healers. Tanks are perfect for this job. So I go for the healer who keeps the other team standing, and I stay in range of the one who keeps me standing.

![An enemy druid running up a hill with the orange enemy healer icon above its nameplate.](images/chase.png)

## How it works

**Enemy healers.** Forever hides the healing numbers from addons until the match is over, but an addon can still sort the scoreboard by healing. So every 15 seconds Healer Snitch sorts it and reads the names from the top. The top three priests, druids, paladins and shamans on the other team get marked, or the top six when the match has 32 players or more. If the other team has only one or two real healers, a damage dealer of those classes can get an orange icon too.

This is why your scoreboard is sorted by healing when you open it. The ranking waits while you have it open.

When the match ends, the real numbers come out. A priest, druid, paladin or shaman who healed more than they damaged is remembered as a healer for 14 days, and is marked from the first second the next time you meet. One who did some healing gets the white icon.

**Your healers.** The game won't tell an addon who cast a heal. It does say when a teammate finishes a cast, and when a heal lands on you. If those two keep happening at the same moment, that teammate is healing you. Heals over time tick on their own schedule, so this works from direct heals.

## Privacy

Everything stays on your computer. After a match, Healer Snitch saves the names of the enemy priests, druids, paladins and shamans it met, and whether they mostly healed. It forgets them after 14 days. Players you marked yourself stay until you unmark them. **Forget saved players** in the settings wipes the lot.

## Development

The addon is plain Lua without libraries. The tests run the real addon code against a simulated game client:

```sh
pip install lupa
python -m unittest discover -s tests
```

| File | Responsibility |
| --- | --- |
| `HealerSnitch/Core.lua` | Ranks enemy healers, draws the icons, handles commands |
| `HealerSnitch/Helpers.lua` | Finds the teammates who heal you |
| `HealerSnitch/Options.lua` | The settings page |
| `HealerSnitch/Icons.lua` | Icon sets and colours |
| `HealerSnitch/Locale.lua` | Translations |
| `HealerSnitch/Bindings.xml` | Key bindings |
| `scripts/icons.py` | Draws the icons, and the icon guide in this README |
| `scripts/package.py` | Builds the zip |

## License

[MIT](LICENSE)
