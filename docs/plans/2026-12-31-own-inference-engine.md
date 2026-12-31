# Future project: choose your own inference engine

**Status: future work, written 31 December 2026. Not approved and not started.** Nothing in the app depends on it.

An inference engine is the program that loads a model file and writes its answers. This lab uses two: **llama.cpp** for compressed GGUF files, and **PyTorch** for the original weights.

## The wish

Use your own builds of llama.cpp, for example one that is made for a certain card or one that runs a model larger than memory from the SSD. Choose the build for each experiment, and compare builds.

## What the lab does today

| Point | Today | Where |
|---|---|---|
| Which program | The first `llama-server` that Windows finds. There is no choice | [lab/llama.py](../../lab/llama.py) |
| Settings | Fixed: 8,192 word pieces of context, one question at a time, no saved context in memory | [lab/llama.py](../../lab/llama.py) |
| Which card | The lab decides, from the free memory | [lab/llama.py](../../lab/llama.py) |
| Models larger than memory | Refused. The lab counts the whole file and keeps 6 GB free | [lab/guard.py](../../lab/guard.py) |

## What to build

1. **A list of engines** in Settings. Each entry has a name, the path of the program, the version it reports, and its fingerprint. The lab starts it once to check that it works.
2. **A choice for each experiment and each test.** The report names the engine and its version, because another build can give other answers.
3. **Your own start options,** as fields for the common ones and one text line for the rest. Options that would open the server to the network are refused.
4. **A comparison of engines:** the same model and the same questions, with speed, time to the first word, memory, and how many answers differ.
5. **Running from the SSD** as an explicit choice with a warning. The memory guard then counts what must stay in memory, not the whole file. The limit that protects the computer stays.

## Open questions, to research first

- How fast is a model that is read from this computer's SSD? This has not been measured.
- Which builds report their options in a form that the lab can read?
- Does a build change answers at temperature 0? This has to be measured for each build.

## Done when

- Two builds are registered, the same test runs on both, and the report shows both versions.
- A wrong path or a build that crashes gives a clear message, and the standard engine still works.
- A model larger than memory either runs within the set limit or is refused with the reason. The computer never freezes.
