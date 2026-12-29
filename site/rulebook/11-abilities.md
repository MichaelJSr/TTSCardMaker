# Abilities

## INTRODUCTION
- A card's ability is the main chunk of text at the bottom half of a creature that describes the unique function of the card past its basic actions.
- Most abilities are unique, but how and when they can be activated are held together and defined by abbreviations. (See: [“Abbreviations”](#/rules/abbreviations))
- A creature's ability is only active while on the field.

## WHEN ABILITIES CAN BE USED
::: ability
1. (OYT) Spend 3 points to cleanse a 2 star debuff.
2. [(AAT) Spend a point to heal this creature by]{.yellow} [1 HP.]{.green}
:::

Although (OYT) and (AAT) do not often appear on their own, they are the basis of when an ability can activate.
1. This ability can activate “on your turn” (OYT). Meaning you have to wait until the creature with this ability's turn to use it. On an item or a field card, (OYT) means the turn of any of your slots.
2. This ability can be used “at any time” meaning at any point you may use this. These can be used reactively (See: [REACTIONS](#/rules/reactions)). This ability can be used to heal a creature that is about to die from an attack reactively.

![A fox pointing with its sword](fox-pointing.webp){.end width=20}

## BASIC ABILITIES
::: ability
1. (1CD) Summon a Mini Bee.
2. [(1GCD)(2U) Heal a creature by]{.yellow} [2 HP]{.green}[.]{.yellow}
3. (AAT)(3PG)  Spend 7 points to deal 10 piercing damage.
:::

1. (XCD) “Cooldown” is the most common  ability type. (XCD) implies (OYT) “On your turn”. ***X*** is how many turns of charge the ability needs to be used (it can't go over ***X***). Abilities start with no charge. 1 turn of charge is gained at any point during phases 1-3 of the creature's turn, if the ability hasn't gained charge yet that turn and hasn't been fully charged at any point during that turn. ***X*** in this case is 1. So this ability may be performed once on each turn the creature takes.
2. (XGCD) “Global Cooldown” implies (AAT) “At any time”, and gains charge at any point during the global turn, under the same conditions. (XU) is how many uses the ability has when charged. If even one use is spent the ability can gain charge again; charged again without spending every use, it only goes back up to ***X*** uses. No (XU): 1 use per full charge. So this creature can heal twice per full charge, at any point in the global turn. This ability can be used to heal a creature that is about to die from an attack reactively, two times per global turn.
3. (XPG) “***X*** Per Game” means the creature can perform this ability ***X*** times, ever. In this case it's 3 times per game. This kind of ability is always either (AAT) or (OYT). Here it is (AAT), so it can be done at any point during the game.

---

::: row 3 2
> [!eggman top] “(1PG)(AAT) Kill an enemy creature”

![A fox reading a long list](fox-reading.webp){width=80}
:::

## AUTOMATIC
::: ability
1. (BOGT) [+1 SPD]{.yellow}
2. (BOT) [+1 ATK]{.red}
3. (ENDT) [+5 DEF]{.blue} until (ENDGT)
:::

These abilities are non-optional and assumed to happen automatically.
1. (BOGT) “Beginning of Global turn” abilities happen before anything else in the global turn (except negating field cards), right after SP are set to 7. This creature gains SPD, which will likely affect turn order.
2. (BOT) “Beginning of Turn” abilities happen when a creature begins taking its turn, before it does anything else. Here, it gains 1 ATK, so it's strengthened right before every turn it takes.
3. (ENDT) “End of Turn” Effects happen when a creature finishes its turn, after everything else it can do. Here, this effect lasts until “End of Global Turn”, meaning once the global turn finishes, the gained DEF goes away. The SPD from the earlier ability means it'll get this ability earlier and earlier into the global turn, meaning it'll have its defense for longer and longer. “Until (ENDT)” lasts until the end of the affected creature's own turn.

---

::: row 3 2
> [!eggman top] Don't give this ability to sonic.

![A puzzled fox](fox-thinking.webp){width=60}
:::

## MULTI-TURN
::: ability
1. (2CD) Summon a Mega Bee.
2. [(1/2CD) Summon Brombus.]{.yellow}
3. (2GCD) Deal  3 piercing damage.
:::

1. (2CD) The ability needs 2 turns of charge, so the creature can summon a Mega Bee on its  second turn, and every 2 turns after that. (Turns 4, 6, etc.) (These can only be used (OYT) “on your turn”.)
2. (Y/XCD) Appears when an ability starts with an unusual amount of charge. ***Y*** is the charge it starts with. Brombus starts with 1 of 2 turns of charge, so it may be summoned on the first turn, then every 2 turns after. (Turns 3, 5, etc.) This ability happens on turns where the above doesn't.
3. (2GCD) This works the same, but the ability is “at any time” (AAT), gaining charge during the global turn.

---

::: row 3 2
::: stack
> [!sonic top] If you forget to use your time based ability, it's saved so you can use it on the next turn, but its cooldown doesn't reset until it's used!

> [!professor] Abilities do not count time passing while in the hand.
:::
![A confused fox](fox-confused.webp){width=80}
:::

## LIFE AND DEATH
::: ability
1. (OFS) Summon a Koopa.
2. [(P) Declare which slot this creature will be attacking and it will attack all targets in the PF of that slot.]{.yellow}
3. (OD) Deal 5 damage to everything on the PF.
:::

1. (OFS) “On First Summon” abilities activate when a creature first comes out of the hand onto the field. These abilities cannot be negated or true negated, and are forced to happen. They also inherently count as (1PG) abilities. (OFS)/(BOGT) happens only once in the global turn the card is first summoned or played.
2. (P) “Perpetual” abilities inherently activate at (OS) and (BOGT), and inherently wear off at (ENDGT) and at (OS), before being immediately reactivated again. Like in the example, they put the creature in a certain state, and ensure it can enter that state even if it was not on the field at the beginning of the global turn. (OS) “On Summon” abilities happen whenever a creature is summoned onto the field, and can happen an unlimited number of times.
3. (OD) “On Death” abilities activate when a creature dies. This is also forced.

---

::: row 3 2
> [!leeroy] *Summon me any time!*

![Mettaton](mettaton.webp){width=60}
:::

> [!kirby-sleepy] In rare cases some abilities can conflict. If you happen to run into these, here's what to do.

## SAME TIME
![A grey fox sitting](fox-sitting.webp){.right width=11}
- When multiple effects happen simultaneously, such as (BOGT)/(ENDGT)/conditional effects, the creature with higher SPD takes precedence.

- After conflicting creature effects go, the team with the highest cumulative SPD's active items go, field cards are determined in the same way.

- In case of a tie for any of these, use turn order tie breakers.

- If one team has conflicting active item or field card effects on its own side, owner chooses order. (active items still go first).

- If multiple abilities conflict on a single creature (such as multiple on death abilities), the owner may choose the order/which abilities activate.

## CONFLICTION
- If both teams can set the value of the same thing, (such as setting the value of RNG outcomes), it remains random.

- In the case of multiple revives proccing at the same time that set  HP to a specific amount, the HP is combined. (Cannot go above Max unless the card says so)
  Example: Two [[Life Shroom|Life Shrooms]] would revive a creature with 10 HP.

- If two simultaneous effects have directly conflicting effects, such as reviving in your base form or a distinct revive form at the same time, the player can choose.
  Example: a [[Life Shroom]] revives the creature's current form. [[Azamoth the Forgotten King|Azamoth The Forgotten King]] with a Life Shroom can revive as The Forgotten King (the Life Shroom) or as [[Azamoth the Possessed Vessel|Azamoth The Possessed Vessel]] (its own ability). The Possessed Vessel with a Life Shroom revives as The Possessed Vessel.

> [!kirby-sleepy] Here are some specific common abilities in the game and some specifics about them.

## ABILITY COPYING/STEALING/SWAPPING
- Stolen/Swapped abilities start as brand new per creature, if the creature loses that ability then gains it back, it's not reset but instead gains 1 turn of charge.
- “Cannot be copied” and “cannot be stolen” mean the same: no other creature can gain this ability in any way.
- The first time a creature gains an on first summon ability (or if this is the first opportunity that an OFS ability can be procced), proc it now.

::: row 1 3
> [!professor top] *If a healing item is used to deal DMG, it is instead treated as an attack item, and vice versa.*

## MISC
- Abilities that count damage dealt to creatures do not count overkill damage.
- If a healing item deals DMG instead of healing (such as with [[Chef Saltbaker]]), effects that increase healing (such as [[Toy Chica]]) increase that damage.
:::

## PASSIVES
::: row
::: ability {.small}
(WOF) Friendly creatures gain [+1 DEF]{.blue}.
This creature's attacks inflict [[[Burning]]]{.orange}.
:::
::: ability {.small}
This creature is immune to [[[Poison]]]{.green}.
This creature has 2 innate actions.
:::
:::

Passive abilities are abilities that happen automatically, without the player actively choosing to use it.
Most of these are in constant effect (WOF) “while the creature is on the field”. “(WOF)” is often only included when the ability affects other creatures, to signify that it goes away when the creature exits the field.
