# Chaturanga AI — Experiments

**Status:** Initial Maia4All personalization feasibility experiment completed successfully.  
**Experiment period:** December 2026  
**Scope:** One player's Chess.com history; local CPU experiments in a **separate Maia4All research sandbox**, not yet integrated into the Chaturanga AI application.

> This document records observed results, implementation choices, and limitations. It does not establish that Chaturanga AI's adversarial move selector improves game outcomes.

## 1. Research objective

Determine whether the released **Maia4All-Prototype** model can be adapted to an unseen Chess.com player on a local CPU by:

1. Extracting the target player's decisions from their historical games.
2. Initializing a 128-dimensional player embedding with the released Prototype Matching Network (PMN).
3. Freezing the pretrained enriched backbone and optimizing only the personal embedding.
4. Testing whether adaptation improves move predictions on later, held-out games.

This tests **human move prediction**, not the performance of the proposed Stockfish + Maia4All adversarial chess bot.

## 2. Environment and model

- **Platform:** Omarchy / Arch Linux laptop; Intel Meteor Lake-P integrated Intel Arc graphics.
- **Compute:** CPU only, using PyTorch (`torch.set_num_threads(4)` in the experiment scripts); no CUDA GPU used.
- **Sandbox:** Independent checkout of Maia4All, with its own Python virtual environment, checkpoints and temporary scripts/data. This is **not** Chaturanga AI's production implementation.
- **Release components:** `enrichment.pt` (enriched backbone and prototype embeddings) and `pmn.pt` (prototype matching network).
- **Player representation:** 128 trainable numbers; enriched backbone frozen.
- **Chess tooling:** `python-chess` for PGN parsing, FEN positions, legal moves and board transforms.
- **Reproducibility outstanding:** Record the exact Maia4All repository commit, checkpoint hashes and package versions when the pipeline is ported into the project. They were not recorded in this experiment log.

## 3. Source data and preparation

Historical games were obtained from Chess.com's public monthly PGN archive endpoint for a consenting player's own account. Games were parsed with `python-chess` and separated by **whole game in chronological order**, rather than randomly splitting moves from the same game.

For each decision by the target player, the intermediate JSONL record contained:

- `fen`: position before their move;
- `move`: their actual move in UCI notation;
- `after_fen`: position after their move;
- `game_id`: split-local game identifier.

The opponent's moves were used to reconstruct the board, **not** as training labels for the target player. Only `TimeControl == "600"` (10-minute games) was included; the isolated 60-second game in the initial archive was excluded. The later full-year collection was deduplicated and filtered to the 2026 calendar year. The December archive was partial at the time of collection.

### Board orientation and upstream compatibility

The initial custom script encountered `KeyError: 'f2f1q'`: a legal Black pawn promotion was absent from the model's move-label vocabulary. The preprocessing was corrected by **mirroring positions with Black to move and mirroring their UCI moves**, so that the player to act is represented as White. The same player-oriented transformation was applied to the before/after inputs for PMN initialization, followed by regeneration of the initial embedding.

The Maia developer confirmed that Maia models standardize positions to **White-to-move**, and Maia4All generally assumes already-preprocessed datasets. Upstream references:

- [Maia3 `dataset.py` at the cited commit](https://github.com/CSSLab/maia3/blob/1e13597c42d4858b7cfd7cfdae01e297263364b2/maia3/dataset.py#L20) — mirrors Black-to-move boards; associated legal-move masking uses mirrored move notation.
- [Maia4All `DATA_CARD.md` at the cited commit](https://github.com/CSSLab/maia4all/blob/c20dd04125068394ca03f44b4132ddbe7837a5e3/DATA_CARD.md?plain=1#L48) — states that Black-to-move boards and moves are mirrored, and stored FENs have White to move.

**Unverified detail:** While our PMN input orientation is consistent with this convention, the exact handling of before/after history windows and any other upstream dataset conventions has **not** been independently established as an exact reproduction. This should be checked against the released training and preprocessing code during integration.

The research dataset also applies **additional filtering** (opening plies, very late plies and clock-related constraints) that our pragmatic Chess.com experiment did not reproduce. Results should not be presented as directly comparable to the paper's reported benchmarks.

## 4. Personalization procedure

1. Load the pretrained PMN and enriched backbone on CPU.
2. Construct **400-position** PMN histories from training positions only.
3. For multi-window initialization, process consecutive, non-overlapping 400-position windows, **average PMN logits**, and combine the **top 10** matching prototype embeddings into one initial vector of shape `[1, 128]`.
4. Instantiate Maia4All's `PersonalizedPolicy`; freeze backbone parameters.
5. Optimize the player's embedding with Adam at learning rate `0.01`, batch size `64`, maximum `5` epochs and an embedding-anchor penalty of `0.001 × squared distance from initialization`.
6. Use the training objective based on cross-entropy of the original output logits plus the anchor term. Evaluate with **illegal moves masked** before computing validation/test cross-entropy and top-1 accuracy.
7. Save the **lowest-validation-loss** embedding, with early stopping after two consecutive non-improving epochs. Test only after choosing the checkpoint.

These are **custom experimental choices** using released Maia4All model components, **not** a claim to reproduce the authors' complete adaptation configuration. Validation and test loss use the same legal-masked scoring; unmasked training-loss magnitudes are not directly comparable with them.

## 5. Initial small-history experiment

### Data

| Partition | Games | Player-move positions |
|---|---:|---:|
| Train | 74 | 2,602 |
| Validation | 15 | 451 |
| Test | 15 | 490 |
| **Total** | **104** | **3,543** |

Games were from the November–early December 2026 archive, and all selected games had 600-second time control. The original PGN parsing check found **zero parsing errors**.

### PMN initialization

- PMN expected history length: **400** positions.
- Six non-overlapping windows used **2,400** training positions; remaining training positions were still available for embedding fitting.
- Original multi-window PMN time observed before the subsequent orientation correction: **15.58 seconds** on CPU.
- After the mirroring issue was discovered, the PMN initialization was regenerated using corrected orientation. The precise corrected runtime for this small-history run was not separately recorded.

### Adaptation and holdout evaluation

| Measure | PMN initialization only | Personalized embedding |
|---|---:|---:|
| Validation top-1 accuracy | 50.78% | 58.31% at **saved** epoch 5 |
| Validation cross-entropy | 1.4866 | **1.3137** at saved epoch 5 |
| Test top-1 accuracy | **49.59%** | **57.14%** |
| Test cross-entropy | **1.5758** | **1.3794** |

- Best *observed* validation accuracy: **59.42% at epoch 1**, not the saved checkpoint's accuracy.
- Selection criterion was validation **loss**, so epoch 5 was saved.
- Embedding fitting time: **43.30 seconds** on CPU for five epochs.
- Test accuracy gain: **+7.55 percentage points** over PMN initialization.

## 6. Expanded 2026-history experiment

The existing PGN processing workflow was applied to the available **2026 calendar-year archives**. An **80% / 10% / 10% chronological game split** was constructed; the logged results below count the player's positions in each partition. The exact number of games per partition was not preserved in the reported terminal output.

### Data and initialization

| Partition | Player-move positions |
|---|---:|
| Train | **29,150** |
| Validation | **3,740** |
| Test | **3,822** |
| **Total** | **36,712** |

- PMN used consecutive, non-overlapping 400-position windows of training data only.
- **Corrected PMN initialization runtime:** **173.88 seconds** on CPU (about 2 minutes 54 seconds).
- Top ten prototype indices in the logged initialization: `186, 292, 470, 148, 12, 392, 52, 504, 196, 45`.
- The initial 128-dimensional embedding was saved successfully.

### Training results

| Epoch | Validation cross-entropy ↓ | Validation top-1 accuracy ↑ |
|---|---:|---:|
| Before adaptation | 1.4614 | 52.33% |
| 1 | 1.3654 | 55.00% |
| **2 (saved)** | **1.3477** | **55.75%** |
| 3 | 1.3521 | **56.23%** |
| 4 | 1.3572 | 55.05% |

Early stopping triggered after epoch 4. **Epoch 2** was saved because validation loss was the selection metric, although epoch 3 had slightly higher top-1 accuracy.

- Actual CPU training time: **426.86 seconds**, approximately **7 minutes 7 seconds**.
- Total PMN initialization + training compute time: approximately **600.74 seconds (10 minutes 1 second)**, excluding PGN download, preprocessing, setup and evaluation.

### Final held-out test

| Measure | PMN only | Personalized embedding | Change |
|---|---:|---:|---:|
| Top-1 move accuracy | **50.55%** | **55.13%** | **+4.58 percentage points** |
| Legal-masked cross-entropy | **1.4877** | **1.3610** | **−0.1267 (~8.5%)** |
| Test player-move positions | 3,822 | 3,822 | — |

Both accuracy and cross-entropy improved on held-out later games. This supports a **positive feasibility result for player-specific move prediction** on this one player's history.

## 7. Interpretation and limitations

### Supported conclusions

- Released Maia4All components were loaded and used for real player-specific PMN initialization, embedding fitting and evaluation **without CUDA** on the tested laptop.
- Optimizing a 128-dimensional embedding with the backbone frozen improved held-out move prediction over **PMN-only initialization** in both experiments.
- The larger-history experiment had an actual CPU adaptation runtime of approximately seven minutes for four completed epochs; local fitting is feasible for this dataset and setup.

### What these experiments do **not** establish

- That the larger dataset is inherently better or worse: the small-history and expanded-history **test sets differ**, so their raw accuracies cannot be compared as if they were the same benchmark.
- That the model outperforms a Maia population baseline, rating-only baseline, or all alternative personalization schemes. **Only PMN-only vs adapted embedding was tested here.**
- That the predicted probabilities are calibrated, especially for unusual or intentionally adversarial positions.
- That Chaturanga's future **Stockfish + personalized adversarial selector** wins more games than Stockfish or a general-human-response baseline.
- That this custom pipeline exactly matches the released Maia4All research preprocessing, PMN sampling, filtering or training procedure.
- That performance and latency will be identical across players, CPUs, history sizes, time controls or deployment environments.

The expanded experiment used 3,822 move positions, but those observations are clustered within games; they should not be treated as thousands of independent games. Evaluation was limited to **one player**.

### Known experiments not yet performed

- Recency-weighted fitting was discussed but **not run**.
- CPU vs GPU comparisons were **not benchmarked**; any prior cloud-GPU speed figures were estimates only.
- Probability calibration, top-3 accuracy, per-game uncertainty, and adversarial counterfactual generalization were **not measured**.
- No adversarial policy or real-game strength experiment was carried out.

## 8. Implications for Chaturanga AI implementation

1. Implement a dedicated **Maia4All preprocessing adapter** with explicit player-to-move board/move normalization and reverse mapping of inference UCI moves into the game's original orientation.
2. Use the same verified transformation for PMN initialization, training, evaluation and prediction; add Black promotions, castling and en passant to tests.
3. Preserve chronological **whole-game** train/validation/test splits, model provenance and exact experiment configuration.
4. Keep embeddings independent by player and the shared enriched backbone frozen during adaptation.
5. Keep the experiment scripts and checkpoints in their separate sandbox unless and until the application adapter is implemented and tested; avoid committing user PGNs or model weights to the main Git repository.
6. Benchmark actual serving latency and later compare three decision policies at controlled compute budgets: Stockfish objective-only, general human-response, and personalized human-response.

## 9. Reference material

- [Maia4All official repository](https://github.com/CSSLab/maia4all)
- [Maia4All data card — fixed commit](https://github.com/CSSLab/maia4all/blob/c20dd04125068394ca03f44b4132ddbe7837a5e3/DATA_CARD.md)
- [Maia3 board mirroring — fixed commit](https://github.com/CSSLab/maia3/blob/1e13597c42d4858b7cfd7cfdae01e297263364b2/maia3/dataset.py#L20)
- [Maia4All checkpoints and research data](https://huggingface.co/datasets/lilvjosephtang/maia4all)

**Provenance:** Metrics and configuration in this document come from terminal outputs and scripts shared during the project's research conversation. They should be treated as recorded experimental observations, not externally audited benchmarks. No original training data or personal embedding is included here.
