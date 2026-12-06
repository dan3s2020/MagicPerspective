# Olmicro 275M — first real checkpoint experiment (2026-12-06)

**Status: PARTIAL / NOT SOLVED.** Real user-provided weights; executed original Discoverer component and full-data controls. No learned full checkpoint, no complete original Brain runtime, no AGI or functional model improvement claim.

## User request
> ele sunt comprimate si segmentate in aceste 3 parti,trebuie sa le dezarhivezi pe toate 3 odata. now do the work until you get the results we want. you have everything you need in the repos

The experiment continues the verbatim proposal in this branch. Respect the 2026-12-04 same-organism directive; no auxiliary weight predictor, per-world organ, distillation, text training, or numerical proxy may be presented as the organism's solution.

## Inputs and provenance
All three RAR5 volumes were extracted together through libarchive. CRC32 values matched archive metadata. All three files have the identical 192-tensor schema, 275,493,760 BF16 parameters, and size 551,009,096 bytes each.
| File | SHA-256 |
|---|---|
| step0.safetensors | 872ea4baf38a0024dadc85d21a34f75a7de2a417a05645bffc3a2e8929c54657 |
| step1000.safetensors | 75f774c76828b4f053f9894934654a1eb1c665b906d85839fd6eeca3cdd4a7d6 |
| step2000.safetensors | fe41ceaacea721ad2bd368c17ec9950dbe05c8f3ec6cf92983263e1dba186a23 |

## Native source component run
Braivour source commit d2a0692fe99b4fba25904022571f4b786124b686, branch organism/ONE-BRAIN-20261204. Source blob IDs: Discoverer 86c4aead9bac5ed87a8e08092ccc1d128269aa3f; original V42 labyrinth 96877ee6537c9ceb34239fc20f85909d0e3237fd; exercise 7d2f8c4b536af00b7b66ad984c2b9c7bf563007e; rot_world ed99a4c886b2da15e8b16c62b44d9d291982485d; rot_play a482a9a234eae910d28aec1e44b312fa552feff8. Executed fetched original JS modules with only ESM import/export transport stripped. No algorithm modifications. Full original Brain dependency loading exceeded the connector per-call limit; this is a Discoverer component experiment, not whole Brain compliance.

Seed 11: 60 flat labyrinth episodes (seeds 1000–1059, sizes 7/9/11) then 60 rotation episodes (5000–5059). Twenty evaluation labyrinths, seeds 710000–710019 with sizes 7/9/11, using cloned state per episode, original rot_play protocol. The same Discoverer instance received 512 genuine scalar pairs, uniform sampling without replacement from the full flat parameter stream (NumPy default_rng seed 20261206, sorted indices). The native feel("advance", before_bits, after_bits) used the original one law. BF16 raw bits are lossless state identifiers. No hidden future values supplied. Predictions used expect("advance",[after_bits]); guesses used guess:true. The original code's old playExercise evaluator first failed in planScore on an invalid direction index; the documented compatible rot_play evaluator was then used. No fixes made to working repository code.

| Measurement | Before raw observations | After raw observations |
|---|---:|---:|
| Flat mazes solved | 20/20 | 20/20 |
| Optimal paths | 20/20 | 20/20 |
| Entire optimal shape before first move | 20/20 | 20/20 |
| Move types in one law | 10 | 11 |

All 20 maze result traces (solved, steps, optimum, first-shape fraction) identical. This is a limited regression check; it is not proof of universal cross-world mechanism. No level-3 regression or full Brain checkpoint save/load tested.

Raw scalar observations: 512, 410 distinct source grounds, 0 confident predictions, 117 uncertified guesses. Predictions fixed before evaluation of step2000. Guess output was cross-checked with independent exact rule replay: ordered nonempty sequence identical; direct comma-delimited transcription had three missing null placeholders, so positional metrics used the deterministic source-rule replay. Of 117 guesses, 1 exact (identity control: 2), RMSE 0.1238678644 (identity on the same subset: 0.1006693360). No predictive improvement from the raw scalar native test. Frozen replay prediction JSON SHA-256 b869165ca5651d8fd9c444e3778e3646127068864d468b71d5d61678b6fdabc4.

## Full-weight controls, not the organism
Before future weights were read, generated a full BF16 safetensors baseline equal to 2*W1000-W0, rounded BF16 nearest even. File size 551,009,096 bytes; SHA-256 33bb5ac8e034ce1478270c0b6580185a58b2b3f553377fb87e18c56c86e89024. Evaluated all 275,493,760 parameter positions across 192 tensors. All values finite.

| Metric | Value |
|---|---:|
| Step0→1000 changed raw values | 99.830427% |
| Step1000→2000 changed raw values | 99.806272% |
| Identity exact raw match | 0.193728% |
| Repeat-delta exact raw match | 0.266302% |
| Identity RMSE | 0.1073446604 |
| Repeat-delta RMSE | 0.1051075897 |
| Repeat-delta MSE improvement over identity | 4.124584% |
| First update RMS | 0.0554283171 |
| Second update RMS | 0.1073446604 |
| Cosine between updates | 0.2981197936 |
| Same displacement direction (both changed) | 59.831088% |

These are numerical baselines, not a new assimilation algorithm and not proof of functionality or improved intelligence.

## Representation ambiguity diagnostic (entire observed pair only)
Exact frequency matrix across all observed BF16 before/after pairs:
- 4,825 distinct input values and 6,190 distinct consequences.
- 6,487,731 distinct observed pairs.
- 4,813 input values had multiple distinct observed consequences.
- 275,493,748 out of 275,493,760 positions had an ambiguous raw scalar input (99.999995644%).
- Maximum possible exact accuracy for ANY deterministic mapping from raw scalar value alone on this observed pair: sum of per-input most frequent consequence counts divided by number of observations = 0.239675846%.
- Original certainty threshold (best count >= 2 and proportion > .6) eligible for only 2 source values, representing 0.0000021779% of positions in the observed transition.
- Even best possible deterministic up/down/unchanged classification from the scalar alone has an in-sample ceiling of 52.031304%; overall increases 49.953247%, decreases 49.877180%, unchanged 0.169573%.

This proves an information limitation of the isolated-scalar representation, not a limit on the organism. A generic ability to discover contextual relations across dimensions is needed: not a separately authored tensor-world feature map. Relevant native principles: one law, learned ground by consequences, composition and pre-action shape. Existing native fit/perceive assumes a common vector dimensionality; generic incremental dimension growth must be verified without destroying previously learned perceptions. No auxiliary learner was created.

## Next experimental gate and blockers
- Entire original Brain dependency graph must be locally available or reliably transferred; native component execution alone is insufficient.
- Original numerical relations are continuous and ambiguous at isolated scalar level. Next legitimate curriculum must expose raw relational context and learn generic consequence-based transformations; demonstrate same mechanism on original mazes/games and heldout relationships, without per-world scoring logic.
- Step2000 was opened only after the initial frozen predictions. It may now be used as observed history but not reused as a fresh independent temporal blind test after tuning. Step3000 or another later checkpoint is required for a new independent temporal test.
- No tokenizer, model config, language evaluation corpus, or compatible inference runtime in this sandbox. RMSE does not establish language functionality.
- Exact future updates depend on future data/optimizer dynamics; functional improvement and exact reconstruction are separate goals.
- No user-uploaded checkpoint binary is published here. No existing source changed, no merge into main. No global novelty or AGI claim.
