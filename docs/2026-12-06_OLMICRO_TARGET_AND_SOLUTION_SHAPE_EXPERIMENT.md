# Olmicro — target shape before path shape, versus joint shape (2026-12-06)

**Status: PARTIAL, NOT READY FOR THE 1,707-CHECKPOINT RUN.** The three supplied checkpoint files were used; no additional checkpoints requested. No whole learned checkpoint or native multi-step path for weights has been demonstrated.

## User direction
> ok,esti gata? daca nu merge asa,poti trata forma solutiei si forma targetului la fel dar separat,in ordinea descrisa de mine,forma targetului pe care o prezice intai fara sa vada targetul,doar labirintele,apoi forma solutiei pentru fiecare labirint in parte. sa nu te astepti sa fie o singura forma a solutiei de la un checkpoint la altul,cred ca se face pentru fiecare weight in parte,sau poate chiar altfel
> am zis ca poti incerca si ca mine si ca tine
> lucreaza cu checkpointurile pe care le ai pana esti gata si sigur sa-ti dau urmatoarele 3,apoi deja ar trebuii sa fie gata si sigur sa rulez eu pe pc pentru restul

## Input and source
Re-extracted the three supplied multipart RAR volumes with libarchive. Inputs: step0, step1000, step2000 safetensors, each 551009096 bytes, 192 tensors, 275493760 BF16 parameters. Prior experiment already opened Step2000, so no result here is a fresh independent temporal blind test.

Native starting point: Braivour commit 535c1e0dfe5444ffa29d4a87788de90ecbb5b5ca, organism_any_world/organism.mjs, blob e8131eb6d05fb952454ac18309891de992fe1412. The executed generic metric-law extension is now saved at commit c25a6e0ed2e063bc09e0d6d977ce5e06696c84d7, blob ee4d71f5d968eb4c436171408e682e5bdec36966, branch research/olmicro-target-shape-20261206. Exact source was fetched and verified against the tested patch construction. Original branches remain intact.

Each experiment trains the original maze protocol (seed 12, 60 episodes), then introduces endpoint and displacement observations into that SAME Organism instance's moves Law via feel(). Each alternative starts from an equivalent maze-trained state. Fifteen original held-out maze traces were measured on clones before/after; all solved optimally with the complete predicted shape, traces identical. This is limited maze regression, not full cross-world retention or native V17/V42 Brain parity.

## Operational distinction
The observed interval is one macro-transition, not a fully observed optimizer trajectory. Both endpoint and displacement distributions are read from the same existing Law.ranked(), filtered by observation role. Target-first chooses an endpoint first and checks the corresponding displacement's support, abstaining if unsupported. Joint ranks compatible endpoint/displacement candidates by product of their learned scores. Direct displacement is an additional comparison. There are no separate fitted target or path organs. However these fixed readout rules are authored, and neither is the original multi-step shape() over weight states. Exact path reconstruction cannot be claimed.

## A. Fixed coordinate diagnostic
Seed 20261207. Sorted tensor names. Select min(n,69) distinct positions per tensor, current-state RMS defines scale. Last five selected positions: first three training observations on Step0->1000, fourth spatial test on same interval, fifth temporal development observation Step1000->2000. Coordinate q=clip(round(2*value/scale),-8,8), plus left/right raw-value order signs, no crossing the last-axis row boundary. 576 training positions across all 192 tensors, 192 positions per evaluation split. Raw target values not given during the first learning interval. Native moves log 903->2055 (two observations per training position).

All 275493760 parameter positions were subsequently evaluated via frozen native predictions for the 153 distinct possible perception triples. The transported compact lookup had a duplicate run of six entries when copied; removing it reproduced all sample accuracy/coverage/MAE values exactly. Full-table exactness was not independently re-run and this transfer caveat applies to the full evaluation of A.

| method | raw full-model RMSE | correct interval (%) |
|---|---:|---:|
| identity | .1073446604 | 17.85966 |
| target independent | .1366344737 | 3.41764 |
| target-first (abstention uses identity) | .1151691957 | 3.27443 |
| joint | .1205263346 | 5.61375 |
| effect direct | .1135615063 | 12.69781 |
| prior repeat-delta control | .1051075897 | not comparable |

153174735 target positions were at the outer bins, exposing a deficient fixed coordinate frame. No learned method beat raw identity or prior repeat-delta. The target-first RMSE is partly affected by abstention/fallback (230820823 covered). The full-model results do not mean every weight was independently learned in this diagnostic.

## B. Adaptive coordinate frame and history
Seed 20261208; select min(n,67) distinct positions per tensor. For each of the two transitions, current-state RMS and prior displacement RMS (if present) determine scale; last three selected positions, two training and one spatial holdout. 1152 total observations, 768 training, 192 held-out per interval. No target information used for normalization. Quantized past displacement can be included as perception h. This is training on both intervals with disjoint weight positions, NOT forecasting an unseen interval.
- Target outer-bin fractions on the equal-per-tensor sample: 7.9861% and 7.8125%.
- Step1000->2000 held-out bin accuracy: identity 26/192; no-history target-first and joint 80/192; with-history 79/192. Both versions retained 15/15 optimal mazes.
- Law did not select history in this categorical diagnostic.

## C. Generic metric consequence grounding in the native Law
Same native class; no auxiliary model. Exact categorical equality remains the score for ordinary symbols. A generic reserved consequence encoding represents a numeric space and coordinate; a candidate consequence can receive graded credit 1/(1+(difference)^2) within its space. Existing leave-episode-out grounding chooses a representative by weighted mean for a predominant numeric space, then scores candidate perceptions with this continuous quality. No separate fitting state. The original grouping, tree, replay and relation construction remain.

Reuse B's first training and third held-out coordinate per tensor per interval, 768 observations total (384 training), 192 spatial holdout per interval. Normalized values transported as float16, history as bin. Packed sample SHA256 0ca726bdbe4145cef177dcbe77ea3c75a68e7327351ae080dfc475d68b5c9d8e. Both old and modified Law evaluated on the same observations. The evaluator reads means/variances of native ranked evidence. Target-first accepts endpoint mean if its corresponding displacement is within observed support; joint uses inverse-variance weighted combination of endpoint mean and source plus displacement mean. These are authored diagnostic readouts, not learned path search.

| held-out normalized RMSE | Step0->1000 | Step1000->2000 |
|---|---:|---:|
| identity | 1.9759978681 | 1.7076730954 |
| prior categorical joint | 1.9823183606 | 1.8697330558 |
| metric target-first | 1.9711795887 | 1.8327229966 |
| metric joint | 1.9537997884 | 1.6841468586 |

For second interval MAE: identity 1.1703092257; metric joint 1.0610000398. Metric Law rank evolved from out to out,a,h. No additional learned constructed relations selected. Both versions retained 15/15 optimal maze traces. Modest single-split gain; no independent temporal or statistical proof. No raw-model RMSE claim from normalized sample.

## D. Full-weight assimilation in a lossy scalar projection
ALL 275493760 weights of Step0->1000 contributed to exact frequencies, not just a sample. Generic numerical projection q=clip(round(2*asinh(value/scale)),-8,8) with current source scale as in A; four index-modulo groups preserve group identity, not weight identity. Exact aggregate counts over (group,source bin,target bin) have 566 nonzero entries, varint transport 2035 bytes, SHA256 a45301fe64069a170f2230815b623b6f08f209888db87c7760aa2bfa8d6fd368. 57 target values at outer bins, zero source. The existing native feel(F,c,n,ep) receives each observed frequency in both endpoint and displacement views; rerank deferred until the end of batch, then original rerank executed. Same Organism moves log 903->2035. No weight-specific auxiliary learner. This exact frequency aggregation is not lossless parameter assimilation; individual coordinates and cross-weight dependencies are lost.

Evaluate frozen 17 source-bin predictions on all 275493760 Step1000->2000 positions, with scale computed from current/prior observed values at the same calibration indices. 578 targets at outer bins, zero source. No target enters inference. Both categorical and metric Law gave identical predictions; categorical rank empty, metric rank out only. 15/15 original maze optimal before and after in both.

| method | correct target bin (%) | raw RMSE | raw MAE |
|---|---:|---:|---:|
| identity | 15.279237 | .1073446604 | .0830146167 |
| target-first | 12.779885 | .1823299282 | .1467798957 |
| joint | 19.792731 | .1297936575 | .1022912613 |
| direct effect | 15.869219 | .1145655063 | .0890538204 |

Joint correct-bin count improves 29.54% relative to identity, but its raw error is worse. This demonstrates that more observations and a better numeric frame alone are insufficient without contextual relationships. No exact BF16 checkpoint forecast or functional improvement.

## Readiness decision
Do not start a 1707-checkpoint production run on this implementation. Do not equate exact count aggregation or sample improvements with learned target shape/solution shape. The next development gate is continuous relational perception with identities preserved, progressively constructing context from contradictions, and genuine native shape over candidate transformations. Need frozen independent temporal evaluation with later checkpoints after the method is fixed, plus raw numerical and functional benchmarks. No full model generated here; no save/wake, full cross-world retention, CUDA, or long-stream performance validation. No uploaded checkpoint binaries published. No main modifications.
