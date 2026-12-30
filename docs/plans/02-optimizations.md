# Optimization coverage and what comes next

Your list of eleven, with what runs today. The same table is live on the Pipelines page.

| Optimization | Status | Here |
|---|---|---|
| Quantization | Ready | NF4 and INT8 in PyTorch. Q8_0, Q6_K, Q5_K_M, Q4_K_M and Q3_K_M in GGUF |
| Model conversion | Ready | GGUF to run, ONNX to inspect |
| Weight sharding | Ready | `--shard-size` for saved files. GGUF layers split over two GPUs only when needed |
| Memory reuse | Built in | llama.cpp plans its buffers. PyTorch reuses its allocator |
| KV cache optimization | Ready | 8-bit cache switch for GGUF. Gemma's own sliding window and shared layers already limit it |
| Compute kernel optimization | Planned | See below |
| Operator fusion | Ready | One RMSNorm call instead of six operations, as a switch for PyTorch models |
| Mixed-precision quantization | Ready | The K-quant formats mix bit widths. Calibration text can guide them |
| Graph optimization | Ready | Applied during ONNX export |
| Ahead-of-time compilation | Planned | See below |
| Fused dequantization | Built in | Done inside llama.cpp's matrix kernels |

Two more were added because they mattered most on this machine: **memory placement** (E2B and E4B lookup tables stay in system memory) and **one-GPU placement** for GGUF.

## Order of work

Each item needs a before and after benchmark. Drop it if the gain is small.

### 1. Speculative decoding

A small model drafts tokens and the large one checks them. Output stays the same as the large model alone. Try it first, because it needs no training. Both models must fit in GPU memory together.

- **E4B drafting for 12B:** the vocabularies are identical. The two Q4 files need about 11 GB together, which is tight on this card.
- **E2B drafting for 12B:** needs about 9.6 GB. Its vocabulary differs in one unused token (249788), so check first that llama.cpp accepts the pair.

Neither pair has been run yet.

**Built without a second model:** the switch **Guess ahead from the text** lets llama.cpp guess from words that are already in the chat. Measured on 29 December 2026 with SmolLM2-135M as GGUF on the RTX 4070, three runs each:

| Task | Off | On |
|---|---|---|
| Repeat a list of ten JSON rows | about 560 tokens per second | about 3,770, the same words |
| Explain why the sky is blue | about 570 | about 570, the same words |

Two other guessing methods of llama.cpp changed a few words of the second answer, so the lab does not use them.

### 2. Prompt caching

Every question in a benchmark repeats the same instructions. Reusing that part of the cache would shorten the wait for the first token. It is off today so that timings are independent.

### 3. LiteRT for browsers and phones

[Your notes](../optimization-approaches-.md) describe `litert-torch export_hf`, an externalized embedder and block-32 4-bit weights. That is the route to a browser demo. It has not been run here. It needs its own environment, like ONNX has.

**Done when** an exported E2B gives the same decisions as its parent on the development set.

### 4. Ahead-of-time compilation

`torch.compile` failed on this Windows setup in the tests recorded in the [workbench roadmap](03-Browser-Model-Workbench-Roadmap.md): no C++ compiler for the CPU and no Triton for the GPU. Linux through WSL is untested. GGUF is already much faster here, so this only matters for training or for models that cannot be converted.

### 5. Compute kernels

Writing kernels makes sense only when profiling shows one operation dominating and no upstream version fixes it. Start by measuring the CUDA build of llama.cpp against the installed Vulkan build on the RTX 4070.

### 6. Mixture of experts

**Built, not yet tried on a real task.** The lab can measure which experts a model uses, remove unused ones, and combine two to four models of the same shape into one with a trained router. It cannot train a new expert model from nothing.

**First trial, 29 December 2026.** SmolLM2-135M was trained twice from the same original, once on small sums and once on capital cities, 60 rows each. Every score is on a third of the same training rows, so it shows what is kept, not what was learned in general.

| Model | Sums | Capitals | Parameters |
|---|---|---|---|
| Trained on sums | 19 of 20 | 0 of 20 | 135M |
| Trained on capitals | 0 of 20 | 20 of 20 | 135M |
| Both combined into experts | 19 of 20 | 20 of 20 | 214M |
| Both averaged, no experts | 20 of 20 | 20 of 20 | 135M |

- **The plain average did as well, in a smaller file.** Try Average models first. Experts can only pay off when averaging loses something.
- **Train on all_linear.** With the default, LoRA changes only attention. Both experts were then the same, and the first version of the tool lost one subject without a word. It now refuses such models.
- The router found the right model for about 7 of 10 words. The rest are words that both subjects share.
- As GGUF the combined model gave 10 of 10 right on reworded questions, at 71 tokens per second.

There are two simpler steps to try first:

1. **Routing:** send easy requests to E2B and hard ones to 12B. The symbolic checks already give a signal for "hard".
2. **Several adapters** on one base model, chosen per request.

Combine models only if both fall short.

## Using the GTX 1070 Ti

The installed PyTorch build no longer supports that card, so it cannot train or run PyTorch models. llama.cpp can use it. Splitting one model across both cards was far slower than using the RTX 4070 alone (about 2 against 100 tokens per second in a short E2B test), so the lab splits only when a model does not fit. A better use for it is running a second, smaller model, such as a drafting model or a judge.
