# Gap analysis

What the repository had on 28 December 2026 before this work (commit `f761376`), what was missing against the specification and the optimization list, and what closed each gap. The next steps are in the [plan of action](../Gemma-4-Mentor-Lab-Build-Spec.md#4-plan-of-action).

## Kept as it was

The chat page and its layout, two-model comparison, live trace, model downloads, launcher, and the Atlas demo graph. New controls were added around them.

## Gaps and results

| Gap found | Result |
|---|---|
| E4B ran at 0.5 tokens per second because 28 of its 42 layers were on the processor | All layers fit on the GPU by keeping the large lookup table in system memory. About 10 tokens per second |
| Long "UNEXPECTED" report on every load | Harmless: the vision and audio parts are not used. They are now skipped quietly |
| No mentor use case, data or answer keys | Tables, policies, four demo cases, separate key derivation and symbolic checks |
| Graph context was the Atlas demo only | Each association has its own graph, chosen on the Knowledge graph page |
| No switchable techniques | Eight plug-ins |
| No benchmarks or reports | Repeatable runs, software controls, case-by-case comparison, copy and print |
| No GGUF or llama.cpp | Convert, quantize with optional calibration, run in the same app |
| No ONNX or layer viewer | Graph export, embedded viewer, size and tensors per layer |
| Pruning kept no record | Required reason, exact list of removed channels, rehearsal mode |
| No DoRA, merge, layer removal, validation split or decision distillation | Added |
| Pipelines only ran from a terminal | Forms with a live log and a stop button |
| No tags, notes or parent for variants | Added |

## Faults fixed on the way

| Fault | Effect |
|---|---|
| Saved variants used tensor names that did not match their own settings file | Saved model copies, such as a pruned one, could not be opened again |
| The 12B chat template differs when generating | Every 12B training example would have been refused |
| A chat page effect returned a value that newer browsers changed | The whole page went blank after sending a message |
| llama.cpp fails while fitting Gemma E2B across two GPUs | GGUF models did not start, and calibration stopped |
| The converter expects a setting that newer Transformers versions moved | GGUF conversion stopped |
| The converter did not know the class name of a text-only 12B copy | A pruned or merged 12B could not become a GGUF |
| Channels were ranked by weight size only | A 5% cut left the 12B writing random text. Measured use is now the default. See [the pruning rules](../PRUNING.md#how-channels-are-ranked) |
| Two existing tests failed | Both pass |

## Still open

| Item | Why |
|---|---|
| Reviewed data | Being prepared separately. See the [data guide](../DATA.md) |
| Quality claims about any model | Needs that data |
| LiteRT, ahead-of-time compilation, custom kernels, mixture of experts | [Planned](02-optimizations.md) |
| Reports written by a model | [Proposed](03-automated-reports.md) |
| PyTorch on the GTX 1070 Ti | The installed PyTorch build does not support the card |
