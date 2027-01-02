# Scorecard for each stage, and what is missing in the data

**Draft for the owner, 31 December 2026, written by Claude.** Based on the owner's PDF, the scripts in the mentor data package and a check of this experiment through the lab's own code. No model was run. Targets are the owner's preference of 98% where the PDF proposed 95%.

## 1. What has to be corrected before any test counts

| No. | What is wrong now | Effect | Correction |
|---|---|---|---|
| 1 | No instructions are sent. The prompt file is registered but nothing uses it | The model is never told the task or the answer format | Send the owner's prompt with every case |
| 2 | Only `decision` is scored | A right decision with a wrong reason and no evidence counts as right | Score every required field |
| 3 | The graph holds only the 4 demo cases | All 100 test questions get the same 23 lines, about other people | Connect the graph that belongs to each case. The package has 240 |
| 4 | Pair numbers were lost, and the group holds the case family | No pair score, and no score for each capability | Take both from the source records |
| 5 | The policy rules stop with an error in a real run, on all 100 cases | That capability cannot be used | Repair it and test it through a real run |
| 6 | The answer checker gives its result in a form the lab does not read, and it checks only the structure (read in the code, not run) | It cannot catch a wrong fact | Repair it, and give it the case records |
| 7 | 11 test cases are conversations with several turns. They are joined into one text | The model does not see a real conversation | Keep the turns |
| 8 | Semantic parsing has no capability here | One of the six is missing | Train and score the interpretation fields |

**In the package but not in this experiment:** the 240 case graphs, the database, the request and criteria formats, the casebook, the distribution, the review sheets, the manifest, the model kit, and all scripts.

## 2. Two different plans exist

| | Stages in this experiment | Stages in the PDF |
|---|---|---|
| 1 | Plain 12B | Plain 12B, E4B **and E2B** |
| 2 | 12B with capabilities **around** it | One **trained adapter** for each model |
| 3 | 12B pruned and compressed | A smaller 12B: distillation or pruning, then 8 and 4 bits |
| 4 | E4B with the same capabilities | E4B and E2B trained directly |

The PDF is the plan that puts the capabilities into the model. The stages here were set up by an agent and should follow the PDF.

## 3. The scorecard

The same 100 test cases for every stage: 50 pairs, 20 cases in each group. Right answers: 51 eligible, 39 ineligible, 6 clarify, 4 insufficient.

| Measure | Plain meaning | Counted on | Target | Role |
|---|---|---|---|---|
| **Fully right** | Interpretation, decision, reason, question back and evidence are all right | 100 | 98% | Goal |
| **Wrong approvals** | Said eligible although it is not | 49 | 0 | Guard |
| Right when it approves | Of all approvals, how many are right (precision) | its approvals | 98% | Goal |
| Finds the eligible ones | Of the 51 eligible cases, how many it approves (recall) | 51 | To be set | Goal |
| Both of a pair right | Both versions of a case are fully right | 50 pairs | To be set | Goal |
| Knows when it cannot decide | Asks back or says that information is missing, with the right reason | 10 | 10 of 10 | Guard |
| Needless refusal | Does not decide although it could | 90 | To be set | Guard |
| Valid answer format | The answer can be read by a program | 100 | 100% | Guard |
| Lost and gained cases | Which cases changed since the previous stage | 100 | No lost critical case | Guard |
| Size, peak memory, time for each answer | | all | To be set | Information |

**Each capability**

| Capability | Measured by | Cases |
|---|---|---|
| Semantic parsing | Mode, industry and market, each on its own | 100 |
| Knowledge graph grounding | Right person, only facts of the right association | 100 |
| Multi-step reasoning | Group *links* | 20 |
| Rule reasoning | Group *policy* | 20 |
| Verification | Accepted evidence, missing or invented references | Cases that need evidence |
| Counterfactual reasoning | Pairs | 50 pairs |

The groups *context*, *uncertainty* and *stability* are reported as well. Retrieval from the graph and the checker always get their own line, never mixed with the score of the model.

**How sure the numbers are.** With 98 of 100 right, the true score probably lies between 93% and 99.4%. In a group of 20, one wrong answer is already 5 points. Ten "cannot decide" cases show problems but prove no reliability. To show more than 98% with confidence, plan at least 149 new cases without an error, or 313 with at most two.

## 4. What each stage needs

| Stage | Done to the model | Data | Compared with | Finished when |
|---|---|---|---|---|
| **1. Plain models** | Nothing. 12B, E4B, E2B | Development to test the setup, then the 100 test cases once | - | The scorecard is filled for all three |
| **2. Adapted models** | One LoRA adapter for each model that needs it | 100 training cases. 20 development cases to choose settings | The same model in stage 1 | Better, and no new wrong approvals |
| **3. A smaller 12B** | Distillation or pruning with training afterwards, then 8 and 4 bits | Training and calibration cases | The adapted 12B | The loss for each measure is known |
| **4. Small models directly** | E4B and E2B adapted, then compressed if useful | Training and development cases | Stages 1 and 3 | The smallest model that meets the targets is named |
| **5. Final comparison** | Nothing | The saved answers | All stages | The report is written |

The test cases are used for the result of a stage, never to choose settings.

**Missing for this:** E2B is not on the model list of this experiment. Whether training the 12B fits this computer has not been tested.

## 5. Which of the owner's scripts belong where

| For every experiment | Only for this one |
|---|---|
| Tables to graph with a check of the allowed links | Roles, years, industries, markets |
| Choosing the facts that belong to one case | The order of the decision rules |
| A typed answer format | The answer fields and reasons |
| A checker that must pass its own exam | The vocabulary |
| Pair check, second calculation, manifest | The synthetic associations and people |
| Seeded test data, audit of a finished run | |
