vYou want to build the pipeline yourself, so I'll check the exact conversion options and what hooks the browser engine offers for symbolic tools.

**Keep the symbolic part outside the model's weights, as ordinary code the model calls, and fine-tune the model to call it well.** Rules baked into weights only become tendencies. Rules in code run the same way every time, and you can change them without retraining.

## Where each piece goes

| Piece | Where it lives | Example |
|---|---|---|
| Language understanding | Model | Turning a messy request into structured facts |
| Domain habits and tool use | Fine-tuned weights | Knowing when to call a rule |
| Rules, logic, math | JavaScript or WASM | Rules engine, logic solver, calculator |
| Exact facts | Database or knowledge graph | Policies, product data |
| Output format | Constrained decoding | Only valid tool calls allowed |
| Final check | Your code | Reject answers that break a rule |

## Build it: start with E2B
The steps carry over to bigger models, but mistakes cost much less here. I checked the exporter and browser package code, but haven't run this pipeline.

**1. Write the symbolic tools first.** Their names and inputs define your training data.

**2. Create training examples.** Include requests that need a tool, requests that don't, missing information, and tool results that contradict the user. A few hundred good ones is a reasonable first try. Hold some back for testing.

**3. Fine-tune with QLoRA.** [Google's guide](https://gemma.ai/tuning/qlora/) has a full notebook, and its E2B run peaks under 10 GB of GPU memory. It suggests rank 32 for tool use.

**4. Merge the adapter** into the 16-bit model, not the 4-bit one, to avoid rounding errors.

**5. Convert and quantize:**

```bash
uv tool install litert-torch
```

```bash
litert-torch export_hf --model=./merged_model --output_dir=./out --externalize_embedder --quantization_recipe=dynamic_wi4b32_afp32
```

This step does most of your earlier list:
- **`dynamic_wi4b32_afp32`** stores weights in 4 bits, with a separate scale for each block of 32. The exporter warns that the similar `dynamic_wi4_afp32` can badly hurt small models.
- **`--externalize_embedder`** splits out the large embedding tables to save GPU memory.
- **Graph optimization and GPU-friendly fused operations** are applied automatically.

**6. Test at each stage:** base, fine-tuned, merged, then converted. If quality drops, you'll know which step caused it.

**7. Connect it in the browser.** Put your exported file beside the page as `model.litertlm`:

```js
import { Engine } from 'https://cdn.jsdelivr.net/npm/@litert-lm/core@0.21.0/+esm';

// Symbolic part: plain, testable rules
function checkRefund({ days_since_purchase, opened }) {
  if (days_since_purchase > 30) return { allowed: false, rule: 'returned after 30 days' };
  if (opened) return { allowed: false, rule: 'item was opened' };
  return { allowed: true, rule: 'within the policy' };
}

const engine = await Engine.create({ model: './model.litertlm', maxNumTokens: 4096 });

const chat = await engine.createConversation({
  systemMessage: 'Use check_refund for every refund decision. Never decide yourself.',
  tools: [{
    name: 'check_refund',
    description: 'Applies the refund policy.',
    parameters: {
      type: 'object',
      properties: {
        days_since_purchase: { type: 'integer' },
        opened: { type: 'boolean' },
      },
      required: ['days_since_purchase', 'opened'],
    },
    execute: checkRefund,
  }],
  enableConstrainedDecoding: true,
});

const reply = await chat.sendMessage('I bought this 12 days ago, unopened. Refund?');
console.log(reply.content);
```

The model extracts the facts, your code decides, and the model explains the decision.

## Limits to know
- **Valid format isn't valid meaning.** Constrained decoding ensures a well-formed call, but the model can still extract the wrong number or skip the tool. For critical decisions, have your code run the check and show its result directly.
- **Custom grammars aren't exposed in the browser API.** The [C++ version](https://github.com/google-ai-edge/LiteRT-LM/blob/main/docs/api/cpp/constrained-decoding.md) accepts regex, JSON Schema and grammars. The JavaScript version I checked (0.21.0) only has an on/off switch.
- **Conversion can need a lot of RAM.** One person converting E4B used a machine with 62 GB plus swap.
- **The 26B is a later step.** Google lists about 21 GB of GPU memory for QLoRA on it, and its expert-routing layer must stay frozen.

**Correction to my earlier page:** `mainExecutorSettings` is now ignored, so put `maxNumTokens` directly in `Engine.create`, as above. `sendMessageStreaming` still works but is being replaced by `sendMessageStream`.

## A good learning order
1. Run the code above with Google's ready-made E2B and your own tool.
2. Convert the **unmodified** E2B yourself and swap it in.
3. Fine-tune, convert again and compare.

That way, if something breaks, you'll know whether the tools, the conversion or the training caused it.
