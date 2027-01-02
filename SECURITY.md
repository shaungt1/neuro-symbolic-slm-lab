# Security

## Reporting a problem

Please do not publish details of a security problem in an issue. If this repository offers **Report a vulnerability** on its Security page, use that. If it does not, open an issue that only says you found a security problem and asks for a private way to send it.

There is no promised response time. Only the newest version on `main` gets fixes.

## What the lab is built for

One person on their own computer. The server accepts connections from that computer only. **Do not make it reachable from a network or the internet.** It has no accounts, and whoever reaches it can read every experiment and start jobs.

## What it protects

- Requests from other websites are refused.
- Saved keys are encrypted for your Windows account and kept outside the project folder, so Git cannot publish them. Pages and logs never show them.
- Model files that contain their own programs are refused.
- Uploaded documents are shown as data and never run.
- Experiments marked local only are not sent to outside services.

The full list is in [Architecture, section 14](docs/ARCHITECTURE.md#14-safety-rules). A comparison with published standards is in [ENTERPRISE.md](docs/vision/ENTERPRISE.md).

## Check it yourself

```bash
./start.sh audit    # known security problems in the packages
./start.sh parts    # lists of everything the lab is made of
```
