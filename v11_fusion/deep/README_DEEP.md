# Drumul intern al GGUF-ului și încercarea ca organismul să vorbească singur (2026-12-02)

Totul rulat pe CPU, cu Qwen2.5-0.5B-Instruct Q4_K_M rulat exact în numpy (`qwen_all_layers.py`, adaugă blocurile Q4_K/Q6_K la `qwen_core` din Braivour, verificat: continuă corect `…<<3*4=12>>12 apples`), pe GSM8K cu 1–2 pași. Problemele de test nu au fost niciodată trăite.

## 1. Harta lui Qwen (25 de niveluri, toate pozițiile, 400 de probleme) — `lens.py`, `results/lens.json`
Citit cu capul propriu al lui Qwen: cuvântul următor nu se vede deloc la nivelurile 1–15 (<1 %), apare brusc la **17** și crește până la 24.
Teacher-forced, Qwen alege numărul nou corect în 92 % din cazuri, operația doar în 60 % (operația e decizia cea mai grea și pentru el).

## 2. Stația de transfer — `attn.py`, `results/attn.json`
La pozițiile unde începe un număr nou, **capul 0 din stratul 16** pune 66 % din atenție pe numărul corect și îl trage corect în **81–85 %** din cazuri. 82 % din numerele noi există deja în context. Asta e o mutare reală a microlabirintului (ce număr trag), cu loc și rată măsurate.

## 3. Organismul V11 învață mutarea „ce număr trag”, ochi închiși (fără GGUF) — `pulldata.py`, `gpull.py`
531 de decizii din 100 de probleme noi; șansa 30 %, reguli fără învățare 28–29 %, Qwen L16H0 85 %.

| varianta | probleme noi |
|---|---|
| V11, 1 601 decizii | 53–55 % |
| + drumul donorului ca formă (p) | 52 % |
| 58 319 decizii (tot GSM8K train) | 58,6 % |
| + locurile cuvintelor din Qwen (nivel 0/6/9, tabel static) | 54–58 % |
| corp C=48, 6 runde | 58,9 % |
| + organ nou de alegere după conținut (`engine/attn_organ.py`, gradienți verificați exact, `tests/gradcheck_attn.py`) | 57,8 % |
| primind stările lui Qwen până la nivelul 4/8/12/16 (32 sau 128 de dimensiuni) | 55–57 % (antrenament până la 78 %) |
| capul lui Qwen refăcut din aceleași stări salvate | **84,9 %** |

Concluzie măsurată: plafonul ~58 % nu vine din date, mărime sau formă. Înțelegerea stă în greutățile lui Qwen (ce calculează straturile 0–16); organismul nu o reconstruiește din exemple.

## 4. Scrierea liberă a organismului singur (lanțul existent rlive/freerun2, ochi închiși) — 20 de probleme noi
0 răspunsuri finale corecte; text incoerent („clips 8 friends, she sell 48 clips 4 = <<8+4=12>>124 friends…”).

## 5. Calea A: organismul preia părți din corpul GGUF — `body.py`, `translator.py`
30 de probleme noi, scriere liberă (greedy), Qwen întreg: **15/30**.

| ce preia organismul | corect | cum arată textul |
|---|---|---|
| primele 4 straturi, cu memoria proprie (starea medie a fiecărui cuvânt trăit, fără context) | 0/30 | fluent, numere stricate („75 x 7 = 500… 50 liters… 50 liters…”) |
| ultimele 4 straturi (traducător propriu de la nivelul 20, formă închisă) | 2/30 | formă bună, calcule stricate („52 * 5 = 520”) |
| ultimele 2 straturi (traducător de la nivelul 22; 89 % acord cu Qwen pe cuvânt) | **10/30** | coerent („25 * 7 = 175 liters of milk a week. The answer is 175.”) |

Organismul poate prelua ~8 % din corp păstrând textul coerent și 2/3 din răspunsuri; mai mult strică corectitudinea. **Scopul — organismul vorbește singur și coerent — NU a fost atins.**

## 6. Privirea GGUF-ului ca simț al organismului V11 (ochi deschiși) — `look_feats.py`, `look_live.py`, `look_merge.py`, `gguf_prep/freerun_look.py`
GGUF-ul doar citește. Pentru fiecare cuvânt candidat, organismul primește încă 5 cifre: cât din atenția capetelor de la adâncimea 16 cade pe acel cuvânt în text (media capetelor, maximul, capul 0) și pe ce a urmat după aparițiile lui anterioare (media, maximul). În scriere, privirea se citește pas cu pas cu un cache; diferența față de citirea întregului text e 1,5e-6. Același creier V11, aceleași 12 000 de lumi și aceeași sămânță 7, cu și fără privire (`results_f/look/`):

| 100 de probleme noi, fiecare poziție | fără privire | cu privire |
|---|---|---|
| decizia `q` alege cuvântul următor | 76,8 % | **78,3 %** |
| organul formei `p` pune cuvântul următor pe primul loc | 25,5 % | **40,9 %** |

| scriere liberă, 50 de probleme noi, răspuns final corect | fără privire | cu privire |
|---|---|---|
| organismul singur, ochii deschiși | 8/50 | 9/50 |

Când textul de până atunci e cel corect, numerele sunt deja văzute bine: ochii pun numărul corect primul în 90 % din cazuri, privirea capului 0 în 78 %. Scrisul singur rămâne la 8–9/50 din cauza abaterilor proprii, care se adună (Qwen singur: 44/100). Pasul următor e în Braivour, `research/transform_game` (2026-12-03): mutările care depind de context sunt descoperite de organismul original V17/V42 în jocuri de transformări, întâi cu tot spus (100 %), apoi singur (97,5 %).
