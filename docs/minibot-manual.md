# MiniBot Manual

Bot Setup And Operating Guide

Independent community project for learning API trading, automation, and bot development.

Download:

- GitHub: https://github.com/afouren-agent/MiniBot
- ZIP: https://github.com/afouren-agent/MiniBot/archive/refs/heads/main.zip
- PDF version: [../dist/minibot-manual.pdf](../dist/minibot-manual.pdf)

## Overview

About this project:

MiniBot is an independent, community-created educational project. It is not affiliated with or endorsed by Yellow Pro. It is intended to help participants learn API trading, automation, and bot development. You are responsible for reviewing the code and complying with the exchange’s rules.

This manual is written for live testing, not for dry-run-only review. Even so, the operator must run tests, preflight checks, and a tiny roundtrip before any longer session.

The goal of MiniBot is not to provide a winning strategy, but to provide a foundation that anyone can inspect, modify, and improve.

The script can place the orders you configure, close positions, and run a timed session. The operator chooses the configuration, decides how much balance to use, and owns every result. If you do not know how to change settings or code, use ChatGPT, Claude, or another coding assistant to help configure it. Do not give that assistant private credentials.

## Contents

- Risk notice
- Section 1 - Generate API key manually
- Section 2 - Download, install, and use AI for setup
- Section 3 - Verify the script before running
- Section 4 - Run the bot live
- Section 5 - Learning, automation, and strategy prompts
- Appendix - Checklist, what to send, and what never to send

## Basic Requirements

| Item | Requirement |
| --- | --- |
| Account | An exchange account with a balance. Recommended at the beginning: use a small balance or create an additional account for the first run. |
| Computer | macOS or Windows with terminal access. |
| Software | Python 3.11+, Git or ZIP download, and access to ChatGPT/Claude/Codex if you want faster setup. |
| Credentials | API key and API secret. |
| Difficulty | 6/10 with AI help; higher if changing strategy or increasing size. |

## Estimated Timeline

| Step | Time |
| --- | --- |
| Read this manual | 12-18 minutes. |
| Create or locate API credentials | 5-15 minutes. |
| Download and install repository | 5-10 minutes. |
| Run AI/security review | 10-20 minutes. |
| Run tests and preflight | 2-5 minutes. |
| Run one tiny live roundtrip | 1-3 minutes. |
| Run a short session | 7-8 minutes for a five-minute example, longer if you choose more time. |

## Risk Notice

This manual is for independent operators. Running the bot can lose money. All orders, losses, fees, liquidation risk, account actions, and rule-compliance decisions belong to the person running the script. This is not financial, legal, or investment advice.

Before running live code, ask ChatGPT, Claude, Codex, or another trusted assistant to verify that the repository does not obviously steal funds, export API keys, call withdrawal endpoints, or send secrets to an unknown server. This is not a professional audit, but it is a practical first check.

This is not a professional market-making platform. It is not a Hummingbot-level tool. It is a compact script that can be modified with AI help if the operator wants a more advanced strategy.

Warning: never paste an API secret, `.env` file, browser cookie, wallet private key, seed phrase, or account recovery phrase into an AI chat or public channel.

## Section 1 - Generate API Key

Open https://yellow.pro/api-keys manually. Do not ask an AI assistant to log in, click buttons, or create the key for you.

![API key management page](../dist/manual-assets/api-keys-redacted.png)

Manual steps:

- Log in to the account.
- Open https://yellow.pro/api-keys.
- Click Create.
- Copy the API key and API secret immediately.
- Store them in a safe place.
- Confirm that the key state is Active.

![Create API key dialog](../dist/manual-assets/create-api-key-redacted.png)

Warning: if the secret is lost, create a new key and disable the old one. Do not try to recover it from screenshots, chat logs, browser history, or terminal history.

## Section 2 - Download And Install

Download link: https://github.com/afouren-agent/MiniBot

Recommended first option: use ChatGPT, Claude, or Codex as a setup assistant. It can adapt commands for Windows or macOS and explain errors. It must not receive private credentials.

Prompt for AI setup helper:

```text
I need help installing a Python trading-bot repository on my computer.
Repository: https://github.com/afouren-agent/MiniBot
Ask me whether I am using Windows or macOS, then give exact commands for that system.
Help me install Python, Git, create a virtual environment, and run the repository.
Do not ask for my API key, API secret, .env file, wallet private key, seed phrase, or browser cookies.
If something fails, explain the error in simple language and give the next safe command.
```

Manual alternative: macOS

```bash
git clone https://github.com/afouren-agent/MiniBot.git
cd MiniBot
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -r requirements.txt
```

Manual alternative: Windows PowerShell

```powershell
git clone https://github.com/afouren-agent/MiniBot.git
cd MiniBot
py -m venv .venv
.\.venv\Scripts\Activate.ps1
py -m pip install -r requirements.txt
```

Manual alternative: ZIP download

```text
Download ZIP: https://github.com/afouren-agent/MiniBot/archive/refs/heads/main.zip
Extract the ZIP.
Open Terminal or PowerShell inside the extracted folder.
Create and activate a Python virtual environment.
Install requirements with pip.
```

Warning: do not run a random ZIP from an unknown person. Use a repository or release link you trust.

## Section 3 - Verify The Script Before Running

The easiest review path is to ask an AI assistant to inspect the repository. The assistant does not need your credentials. It only needs the source files or a GitHub link.

Simple AI review prompt:

```text
Review this repository before I run it with live exchange credentials.
Do not ask for secrets.
Tell me if you find any code that:
- sends API keys or .env contents to another server
- calls withdrawal endpoints
- uses unknown network hosts
- hides code through eval, exec, base64, obfuscation, or suspicious subprocess commands
- disables safety limits or closes positions incorrectly
Give me a short pass/fail summary and the exact files I should inspect.
```

Manual check if no AI is available:

- Open `yellow_client.py` and check which websites it contacts.
- Search the folder for words such as `withdraw`, `private_key`, `seed`, `webhook`, `discord`, `telegram`, `eval`, `exec`, and `subprocess`.
- Open `bot.py` and check that live mode requires `LIVE_TRADING=true` and `CONFIRM_LIVE_TRADING=I_ACCEPT_FULL_LOSS`.
- Check that reports and logs do not intentionally print the API secret.
- Run `python3 -m unittest` and `python3 bot.py --preflight` before any live session.

Warning: AI review is useful, but it is not a formal security audit. If using serious funds, pay for a professional review or use a mature trading system.

## Section 4 - How To Run

Important: use AI help here if terminal commands are unfamiliar. The operator can change market, size, duration, and loss limits; the risk belongs to the operator.

Create `.env`:

```bash
cp .env.example .env
```

Windows PowerShell:

```powershell
copy .env.example .env
```

Fill credentials:

```env
YELLOW_API_KEY=YOUR_API_KEY
YELLOW_API_SECRET=YOUR_API_SECRET
```

Starter live settings:

```env
LIVE_TRADING=true
CONFIRM_LIVE_TRADING=I_ACCEPT_FULL_LOSS
MARKET=ETHUSDT-PERP
SIDE=buy
DIRECTION=long
ORDER_TYPE=market
LEVERAGE=1
MARGIN_PER_TRADE_USDT=2
MAX_POSITION_USDT=2
MAX_DAILY_LOSS_USDT=1
MAX_TRADES_PER_DAY=1
REQUIRE_FLAT=true
REDUCE_ONLY=false
```

Warning: `CONFIRM_LIVE_TRADING=I_ACCEPT_FULL_LOSS` means the operator accepts that live trading can lose money.

The bot discovers the trading account from the API key. If the account has multiple trading accounts, ask an AI helper or developer to configure the advanced account override.

Preflight:

```bash
python3 -m unittest
python3 bot.py --preflight
```

First live roundtrip:

```bash
python3 bot.py --live-roundtrip-test --roundtrip-wait-seconds 3
```

Expected result: the bot opens according to the configured settings, then sends a reduce-only close order. Final positions should be empty.

Timed session example:

```bash
python3 live_volume_session.py \
  --duration-seconds 300 \
  --roundtrip-wait-seconds 2 \
  --pause-seconds 2 \
  --max-roundtrips 60 \
  --max-loss-usdt 0.15
```

The duration can be minutes or hours. Ask AI to adjust duration, max-loss, pause time, and size. Longer sessions and larger balances increase risk.

Emergency close:

```bash
python3 bot.py --close-position
```

## Section 5 - Learning, Automation, And Strategy

MiniBot works best as a base for learning, automation, and strategy development. The practical path is to use the bot as a starting point, then ask AI to help tune the configuration, improve safety checks, or modify the strategy. Keep exchange rules first.

Useful strategy directions:

| Direction | Notes |
| --- | --- |
| Short live sessions | Run controlled sessions with a strict max-loss. Useful for learning behavior before increasing duration. |
| Grid trading | Use staggered buy/sell levels around price. Useful for experimentation, but it can lose in strong trends. |
| Maker-style orders | Use limit orders instead of market orders to reduce cost, but fills are not guaranteed. |
| Inventory control | Keep exposure close to flat so the bot does not accidentally become a directional bet. |
| Fee and fill tracking | Record actual fills, fees, and slippage so activity, cost, and behavior are measured instead of guessed. |

Warning: do not assume wash trading, self-trading, artificial volume, or manipulative activity is allowed. This manual does not instruct evasion or prohibited trading.

Prompts that can help:

```text
Prompt 1 - safer session config:
Read this bot config and suggest safer values for a short live session.
Keep max loss low, keep exposure small, and explain every changed value in simple language.
```

```text
Prompt 2 - grid strategy idea:
Help me design a simple grid-trading version of this bot.
Do not remove safety locks. Include max inventory, max loss, order timeout, and emergency close behavior.
```

```text
Prompt 3 - rules review:
Given the exchange rules I paste below, tell me what this bot is allowed to do and what it must avoid.
Flag any behavior that could look like wash trading, self-trading, or artificial volume.
```

```text
Prompt 4 - session analysis:
Analyze live-volume-session-summary.json.
Summarize session activity, loss, failed roundtrips, final positions, and what to adjust before the next run.
```

Upgrade path:

- Add confirmed fill tracking before trusting reported volume.
- Add exact fee reporting.
- Add persistent daily loss locks.
- Add monitoring for failed closes and open positions.
- Use a mature system such as Hummingbot if the goal becomes serious market making with larger capital.

## Appendix - Checklist

Before live run:

- The API key and secret are stored privately.
- The `.env` file is local and not shared.
- An AI or manual review found no obvious secret stealing or withdrawal logic.
- `python3 -m unittest` works.
- `python3 bot.py --preflight` works.
- `python3 bot.py --close-position` is understood before running a session.
- The operator accepts the possibility of loss.

Send back after a run:

- `live-volume-session-summary.md`
- `live-volume-session-summary.json`
- Error messages with secrets removed.
- Optional final position screenshot with identifiers redacted.

Never send:

- `.env` file.
- API key or API secret.
- Wallet private key or seed phrase.
- Browser cookies or recovery phrases.

References:

- API key page: https://yellow.pro/api-keys
- API documentation: https://docs.yellow.pro/api-and-programmatic-access/getting-started-with-api
- API key management: https://docs.yellow.pro/api-and-programmatic-access/api-key-management
- API signing: https://docs.yellow.pro/api-and-programmatic-access/signing-requests-with-api-keys
