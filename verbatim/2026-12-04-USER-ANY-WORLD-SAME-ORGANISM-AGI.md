# ⛔ 2026-12-04 USER DIRECTIVE — NOTHING IS SOLVED UNTIL THE ORGANISM WORKS THE SAME WAY FOR ANY WORLD (AGI)

## The USER's exact words (2026-12-04 10:25, Europe/Bucharest) — these govern, not any summary

> "Scrii clar ca nu e nimic rezolvat până când organismul nu funcționează la fel pentru orice lume întâmpină ,fără organe
> auxiliare pentru fiecare lume în parte . Strict interzis . Strict interzis lăsarea organismului MagicPerspective în spate
> si strict interzis adăugarea de organe daca scopul este de a rezolva altă lume noua, scopul de adăugare organe este
> permis doar dacă organismul le folosește în mod general . Acesta este un AGI ."

Earlier the same morning (03:29): *"NU TREBUIA SA LUCRAȚI PE PIESE SEPARATE ! TOTUL TREBUIA SĂ FUNCTIONEZE ÎNTR-UN SINGUR
ORGANISM IMBUNATATIT ! DECI NU ADĂUGARE DE ORGANE AUXILIARE CI FUZIUNE"*; 10:20, on per-world code: *"Adica fix 100% exact
ce ti am interzis"*.

## The rules (English rendering; the Romanian above is the source)

1. **NOTHING IS SOLVED** until the organism works **the same way for ANY world it meets**. A result obtained with code
   written for one world does not count as the organism's result, however high it is.
2. **STRICTLY FORBIDDEN: auxiliary organs for each world separately.** No per-world encoder, per-world "retina"/ground
   definition, per-world answer scorer, per-world search wrapper, per-world network, per-world memory.
3. **STRICTLY FORBIDDEN: leaving the MagicPerspective organism behind.** The organism is the one that solves the
   labyrinths and the transformation games (V17/V42 Brain + Discoverer: self, learned action effects, resistance,
   attraction, the shape of the solution seen before the first move). Every new ability must come from improving THAT
   organism, never from a separate system next to it.
4. **STRICTLY FORBIDDEN: adding an organ whose purpose is to solve a new world.** Adding an organ is allowed **only if
   the organism uses it in a general way** — for every world, not for the one it was written for.
5. **This is an AGI.** The test of any change: given a world it has never met, does the organism handle it with the SAME
   mechanism, without anyone writing code for that world?

## What this means for existing work (honest status, 2026-12-04)

- `braivour` branch `organism/ONE-BRAIN-20261204`, `research/one_organism/`: the Discoverer got ONE memory and ONE rule,
  and the labyrinths/games are unchanged — BUT every word/number world (forms, reading, grammar, DEX, numbers, WordNet
  things) is lived and answered through **code written by the assistant for that world** (`worlds.mjs`: which grounds to
  perceive, which consequence frames, how to score answers, the path search over the relation graph), and the shape of the
  solution is NOT used in those worlds. **This is exactly what the USER forbade. Those results (92.5 % forms, 99.98 %
  numbers, 12.1 % things, …) are NOT the organism's results and NOTHING there is solved.**
- Same verdict for: univ.py and every `UNIVERSAL-ORGAN-*` network, `organism_words` (`wordMoves`), the composition rows
  of game level 2, the subclass chain of levels 1/3, the kidney search wrapper of `MAGIC-NATIVE-UNIFIED-LIFE`: pieces
  built for one world each.
- The only results that are the organism's own are where it gets the world raw and finds the rest itself: the 2D
  labyrinths (and the game levels insofar as their perception is the general one).

## Required of every agent before claiming anything

- Name the world-specific code in the change. If there is any, the claim is **NOT SOLVED**.
- Show the SAME organism (same Brain, same mechanism, no code switched by world) on the labyrinths AND on the new world,
  with the labyrinth results not degraded.
- Never present per-world code, a separate network or an attached organ as "the organism", "fusion" or "one brain".
