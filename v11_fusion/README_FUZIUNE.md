# V11 + GGUF: fuziunea (2026-12-01)

Organismul din MagicPerspective V11 e o singură rețea abstractă, cu o regulă locală învățată, care trăiește mai multe
lumi: labirinturi 2D, 3D și cu uși, graf de stări, 3-SAT, simboluri, mașină, text pe caractere, voter. Aici primește
**textul citit de un GGUF ca lume nouă**, construită ca joc de același fel. Metoda vine din Braivour (`organism_app/eyes_life.py`):

- **GGUF-ul nu scrie niciodată.** Doar citește întrebarea și ce s-a scris, și dă starea lui la o adâncime (ochii).
  Hărțile ochilor, podul (care învață să vadă ca GGUF-ul din ochii organismului) și ochii proprii sunt învățate pe un set
  de texte separat. V11 nu vede niciodată acel set.
- **Lumea `gtext` / `gtextc`** (`worlds/gguftext.py`):
  - **nodurile** sunt cuvintele candidate: ce pun sus ochii, podul și ochii proprii, plus cuvintele din întrebare;
  - **fiecare cuvânt e un nod-etichetă al grafului persistent** („word: apples”), născut cu un vector aleatoriu și
    învățat. Cuvintele trăiesc în spațiul organismului, nu în al vreunui GGUF;
  - **trăsăturile** sunt dovezile vederilor: ce văd ochii GGUF, podul și ochii proprii, cât de sus e cuvântul la
    fiecare, dacă e în întrebare, cât de recent a apărut, dacă e cifră;
  - **forma soluției** sunt cuvintele pe care le va conține restul răspunsului;
  - **q** e cuvântul următor;
  - `gtextc` e cu **ochii închiși**: fără nicio trăsătură a GGUF-ului și fără cuvintele aduse doar de ochii lui.
- **Organe care se formează singure** (`engine/organs.py`): regula locală devine M reguli. Fiecare nod le amestecă
  printr-o poartă învățată din etichetele lui (ce este). Gradienți exacți, scriși de mână, verificați numeric
  (`tests/gradcheck_organs.py`: eroare relativă 0.0 în float64).
- **Canale de simțuri** (`GW_XOFF=10`, `--F 20`): textul își are trăsăturile pe coloanele lui, nu pe cele pe care
  celelalte lumi le folosesc pentru altceva.

## Cifre măsurate

**Datele:** GSM8K, SmolLM2-135M ca ochi. 600 de texte pentru hărțile ochilor, 2000 pentru viața V11, iar **100 de
probleme noi** pentru test (10 292 de cuvinte), nevăzute de nimic.

**Cuvântul următor pe problemele noi, fiecare vedere singură:** ochi deschiși 65.2%, ochi închiși (pod) 37.8%.

**V11 doar pe lumea de text** (specialist, ochi închiși): 41.9% (1 200 de episoade), 44.5% (6 000), **45.2%**
(12 000, C=32). Cu ochii deschiși: 68.1% (1 200).

**Un singur creier pentru toate cele 11 lumi.** Lumile vechi au câte 300 de episoade; lumile text au 300 în prima
coloană și câte 1 200 în rest. Procente rezolvate pe lumi nevăzute (16 pe lume), semințele 7 / 8:

| lumea | doar cele 9 lumi | + text, nimic schimbat (s7) | + text, organe | + text, canale | **+ text, canale + organe** |
|---|---|---|---|---|---|
| 3-SAT | 100 / 100 | 100 (300 text), **0** (6 000 text) | 94 / 81 | 100 / 69 | **100 / 100** |
| labirint 2D / 3D / uși | 100 / 100 / 100 | 100 / 100 / 100 | 100 / 94–100 / 100 | 100 / 100 / 100 | 94–100 / 100 / 100 |
| graf | 81 / 88 | 75 | 88 / 75 | 88 / 62 | 69 / 56 |
| simboluri | 50 / 56 | 44 | 44 / 38 | 50 / 38 | 31 / 44 |
| mașină | 56 / 0 | 56 | 6 / 44 | 38 / 0 | 0 / 56 |
| voter | 62 / 62 | 38 | 62 / 62 | 62 / 38 | 62 / 56 |
| text pe caractere (acuratețe) | 25 / 22 | 25 | 30 / 28 | 28 / 27 | 28 / 29 |
| **GGUF, ochi deschiși** (hartă 65.2) | – | 60.5 | 66.9 / 67.4 | 68.1 / 66.6 | 66.9 / 67.3 |
| **GGUF, ochi închiși** (hartă 37.8) | – | 39.4 | 40.3 / 41.8 | 41.6 / 41.0 | 40.8 / 41.3 |

Cu organe, fără text (s7): SAT 100, graf 81, **mașină 88**, text pe caractere 30.

Cu canale + 6 organe + 4 000 de episoade pe fiecare lume text (s7): SAT 100, graf 88, ochi deschiși 67.4%, ochi
închiși 41.8%.

**Ce arată:**
- **Interferența a avut o cauză de design.** Textul folosea aceleași canale de simțuri ca restul și le suprascria.
  Cu mult text pe canale comune, SAT a căzut la 0%. Cu canalele lui proprii plus organe, SAT rămâne 100% pe ambele
  semințe, labirinturile rămân la ~100%, iar textul GGUF trece de fiecare hartă luată singură (+2 puncte cu ochii
  deschiși, +3–4 cu ochii închiși).
- **Organele s-au împărțit singure** (porțile medii, `org_s7`):
  - un organ comun pentru labirinturi, graf și mașină;
  - un organ aproape propriu pentru textul pe caractere;
  - voter-ul și SAT au amestecul lor;
  - textul GGUF își face propriul amestec.
- **Mașina și simbolurile variază foarte mult** de la o sămânță la alta, chiar fără text (mașina are 56% și 0% în
  același experiment). La 16 lumi de test, diferențe de 1–3 lumi sunt zgomot.

**Ce nu e rezolvat:**
1. **Graful scade** în toate variantele cu text pe canale + organe: 69 / 56 față de 81 / 88.
2. **Scrisul singur**, cu ochii închiși și mișcarea aritmetică (`gguf_prep/freerun.py`): 0 / 100 soluții întregi, și
   pentru hartă, și pentru V11. V11 scrie mai aproape de întrebare („Natal … May … clips”), dar 41% pe cuvânt nu
   ajunge pentru o soluție întreagă.
3. **Ochii închiși** folosesc încă locurile cuvintelor văzute de primul GGUF ca simț, adică pentru pod. Identitatea
   cuvintelor e a organismului (nodurile V11), dar simțul nu încă.

## Rulare

Datele ochilor (au nevoie de `organism_app` din Braivour, de llama.cpp și de un GGUF). Căile din scripturi sunt cele din
spațiul meu de lucru, deci schimbă-le:

```
python gguf_prep/prep2.py <model.gguf> gw2.npz        # scrie gw2.pkl
python gguf_prep/cq.py <model.gguf> gw2.pkl
```

Viața și măsurarea:

```
set FUSION_GW=...\gw2.pkl
set GW_XOFF=10
python fusion.py --families maze2d,maze3d,dynamic,graph,sat,symbols,car,text,voter --extra gtext:1200,gtextc:1200 --episodes 2700 --parallel 4 --seed 7 --F 20 --organs 4 --save results_f/orgch_s7.npz --out results_f/orgch_s7.json
```

Toate rulările de mai sus au jurnalele și cifrele lor în `results_f/`. Creierele `.npz` nu sunt incluse.

## Descompunerea: planul soluției ca joc de transformări (2026-12-01, seara)

Lumea `plan` (`worlds/plan.py`) e problema GSM8K ca joc de transformări:
- **starea:** numerele pe care le are organismul: ale întrebării (cu cuvintele din jurul lor ca etichete), câteva
  constante și rezultatele lui;
- **o mișcare:** trei jocuri mici în ordine: primul număr, operația (sau STOP), al doilea număr. Lumea calculează
  rezultatul și îl pune în graf;
- **forma soluției:** numerele și operațiile pe care le va folosi restul planului.

**Datele:** 2 956 de probleme pentru viață, 336 noi pentru test (`gguf_prep/plans.py`: 3 779 de soluții GSM8K sunt
jocuri închise de pași binari).

Probleme noi, 30 000 de episoade:

| | răspuns final corect, planificând singur | mișcări mici corecte (lumea corectează fiecare mișcare) |
|---|---|---|
| la întâmplare | 0.6 % | 6.8 % |
| organismul (cuvintele din jurul numerelor) | 2.7 % | 46.6 % |
| același organism, C=32, cu 4 organe | 2.7 % | 46.6 % |
| + ochii SmolLM2-135M ca etichete | 2.4 % | 45.8 % |
| + ochii Qwen2.5-0.5B ca etichete și 8 trăsături | 3.3 % (vârf 5.6 %) | 47.8 % |

Chiar și pe problemele trăite, mișcările mici sunt corecte doar ~60 %. **Lipsește înțelegerea relațiilor din
întrebare, nu capacitatea.** SmolLM nu rezolvă GSM8K nici singur, așa că nu are ce să dea. Ochii lui Qwen, citind doar
întrebarea, ajută puțin și instabil.

Pasul următor: ochii care citesc **planul scris până acum** (nu doar întrebarea), ca la lumea text, unde cuvântul
următor ajunge la 65–72 %. Planul aduce mișcările legale și calculul exact, iar ochii aduc ce urmează.

## Ochi care știu: Qwen 0.5B, probleme de 1–2 pași (2026-12-01, noaptea)

**Ce știe fiecare GGUF singur** (few-shot, greedy, 100 de probleme noi de 1–2 pași, `gguf_prep/donor_cap.py`):
- SmolLM2-135M: 1/100;
- Qwen2.5-0.5B: 44/100.

Până acum organismul învățase de la ochi care nu știau. Datele noi: 500 de texte pentru hărțile ochilor, 900 pentru viața
V11, 100 de probleme noi de 1–2 pași (`gguf_prep/prep3.py`, ochii Qwen la adâncimea 20/24).

**Cuvântul următor pe problemele noi** (lumea corectează fiecare cuvânt):

| vederea | harta singură | V11 alegând (12 000 de episoade) |
|---|---|---|
| ochi deschiși | 71.0 % | **76.1 %** |
| ochi închiși | 38.9 % | **45.5 %** |

**Scris singur, cu mișcarea aritmetică** (`gguf_prep/freerun2.py`). GGUF-ul doar citește întrebarea și ce a scris
organismul; nu scrie nimic. Măsura e răspunsul final corect:

| | răspuns final corect |
|---|---|
| ochi deschiși, harta singură | 1/50 |
| **ochi deschiși, V11 alegând** | **8/50 (16 %)** |
| ochi închiși, harta / V11 | 0/100 / 0/100 |
| Qwen singur, scriind el (referință) | 44/100 |

**Prima oară când organismul, scriind singur, rezolvă probleme noi:** 16 % cu ochii deschiși, față de 2 % pentru harta
fără V11. Formularea diferă de soluția de referință, deci soluții întregi identice: 0.

Cu ochii închiși, tot 0.

## R și pereții (Octopus) adus în lumea text a lui V11 — 2026-12-02

Cerut: „Si nu ar trebuii să folosești R si forma soluției să își îmbunătățească predicția învățând din greșeli ?ca în octopus v7-v8 sau v12? Concept flow dynamics etc? ... din greșeli sau "pereți" învăța cel mai mult” / „trebuie sa cauți si sa studiezi mecanismele”.

Mecanismele găsite (sursa lor, nu altele):
- **R (OctopusV2 `RECURSIVE-SELF-FOCUS-V2-SERIOUS-TRAINING-20261003`, `src/r/base-r-learning-adapter.js`)**: orice experiență e dovadă; *surpriza* = cât se abate eroarea de cea așteptată (EMA medie/varianță) → crește plasticitatea (`correctionGain = 0.70 + 0.90·surpriză`), „surprise changes plasticity, never acceptance”; „Failure can teach more than success” (`V7_COMPLETION_MATRIX.md`).
- **V7 RVSI-SEIL / BRSI1 (Octopus `v8_QandA_BRSI1`, `EGO_V7_*_CONTRACT.md`)**: stările eșuate puse lângă stări reușite asemănătoare, mutarea reușită devine ținta; mutările respinse luate cu încredere mare = diagnosticul; challenger vs control cu același calcul; succesorul își strânge propriile dovezi noi (recursia).
- **Concept Flow Dynamics (OctopusV2 `Concept-Flow-Dynamics`, `medium.js`)**: rezistență contextuală a tranziției învățată din rezultate (fără `if wall`), canale: succesul sapă canal, peretele îl ridică.
- **Text Organism V1**: „wall / blocked move → low-support / wrong continuation”; Token Swarm: ramurile greșite clasate sub cea adevărată, normalizat.

Ce am construit (opt-in, nimic vechi schimbat): organismul **scrie singur** probleme de antrenament cu ochii Qwen deschiși (`gguf_prep/rlive.py`), lovește pereți, iar stările trăite de el (pe care antrenamentul cu textul adevărat nu i le arată niciodată) devin lumea `glived` (`worlds/lived.py`, `FUSION_LIVED=...`); plasticitatea R pe fiecare pas (`life.py`: o lume își poate da propria greutate per pas).

Rezultate (aceleași 50 probleme noi, scris singur, ochi deschiși; baza `qopen` = 8/50, reprodus exact și cu scrierea în paralel):
| varianta | final corect /50 |
|---|---|
| control: +8000 episoade text adevărat (același calcul) | 7 |
| perete = abatere de la textul referinței, +R | 6 |
| la fel, fără ponderile R | 6 |
| perete real (număr/operație care nu e în forma soluției, cerc, oprire devreme), ținta = toate mutările care nu sunt pereți, +R | 5 |
| mediul de rezistență CFD învățat trăind 100 probleme, frânează alegerea | 0 |

**Niciuna nu bate baza** (diferențele 5–8 sunt în zgomotul a 50 de probleme, mediul CFD strică clar: oprește organismul să termine). Concluzia măsurată: cu percepția actuală (10 trăsături pe cuvânt candidat) organismul nu poate *vedea* diferența dintre un perete și o mutare bună (un cerc, un număr nevăzut), deci peretele nu are de unde să-l învețe; R amplifică o eroare pe care corpul nu o poate reprezenta. Rezultatele: `results_f/r_walls/`.

### Runda 2: peretele aflat din greșeală, devenit parte din combinația care a dus la el — 2026-12-02

Cerut: „pe parcursul in care isi modifica credintele, credea ca poate sa puna x ca urmatorul token si a dat eroare? atunci peretele a devenit o parte din combinatia/miscarile/transformarile pe care le-a facut pana a dat acest next token incorect ... mai multe reguli sunt ascunse in umbra a ce greseste” + „să pun în graf, ca noduri, ce lipsește”.

- `GTextMind3` (`gtext3`): graful vede ce îi lipsea — noduri de relație: număr din întrebare / rezultat calculat / număr deja scris / număr nevăzut, „m-aș repeta” (cerc), etapa (câte expresii, în expresie, după ####).
- `LivedMind3` + `gguf_prep/credit.py`: la perete ținta e drumul (cuvântul soluției dacă nu e el însuși perete, altfel o mutare din forma soluției care nu e perete); cele 3 mutări dinainte primesc și ele ținta drumului, cu plasticitate care scade cu distanța (combinația care a dus în perete); mutările libere: propria mutare, plasticitate mică.

| varianta (aceleași 50) | final | pereți reali |
|---|---|---|
| baza qopen | 8 | — |
| v3 doar percepție (text adevărat) | 4 | 1655 |
| v3 + pereți, ținta „orice nu e perete” | 4 | **859** |
| v3 + pereți, ținta = drumul / forma | 2 | 1038 (a găsit o portiță: închide expresia cu `>>` fără `=`) |
| portița închisă, pereți noi pe alte 130 de probleme, mai puțină lume trăită | 3 | 1573 |

Ce s-a văzut: învățarea din pereți **funcționează ca descoperire de reguli** — pereții reali s-au înjumătățit, și a găsit singur o portiță din umbra regulilor mele. Dar ce pune în locul peretelui nu e drumul bun: acolo nu știe numărul corect, pentru că ochii (o hartă liniară a stării Qwen) nu i-l dau. Finalul corect nu a depășit baza.
