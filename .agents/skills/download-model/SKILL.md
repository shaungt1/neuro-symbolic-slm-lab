---
name: download-model
description: Find and download a model from Hugging Face for this lab, or add one by hand. Use when a model is missing.
---

# Download a model

1. Search: `./start.sh search WORDS`.
2. Tell the person the size, licence and free disk space, and get their permission. `.venv/Scripts/python -m lab.hub details --repo OWNER/NAME` shows them. On Linux the path is `.venv/bin/python`.
3. Download: `./start.sh download OWNER/NAME`. The pinned Gemma 4 models are `e2b`, `e4b` and `12b`. If it stops, run the same command to continue.
4. Check with `./start.sh status`.

If the licence must be accepted, the person does that on the website and adds a Hugging Face key in Settings, on the Keys tab. Never ask them to send you the key.

The lab refuses models without safetensors weights or with their own Python code. Do not work around that.

By hand: copy `config.json`, all tokenizer files and all `.safetensors` files into `models/NAME/`. Models on another drive can stay there: `./start.sh folders add "D:/AI models"`. To download onto another drive, choose that folder first: `./start.sh folders downloads "D:/AI models"`.
