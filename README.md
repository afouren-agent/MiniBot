# MiniBot

Small Python bot package for faster exchange trading automation.

Download:

- GitHub: https://github.com/afouren-agent/MiniBot
- PDF manual: [dist/minibot-manual.pdf](dist/minibot-manual.pdf)
- Markdown manual: [docs/minibot-manual.md](docs/minibot-manual.md)

## Warning

Live trading can lose money. The operator owns all orders, losses, fees, liquidation risk, and rule-compliance decisions. Do not share API secrets, `.env`, wallet private keys, seed phrases, browser cookies, or recovery phrases.

## Fast Start

Recommended first path: open the manual and use ChatGPT, Claude, or Codex to help with setup commands for your operating system. Do not give the AI private credentials.

```bash
git clone https://github.com/afouren-agent/MiniBot.git
cd MiniBot
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -r requirements.txt
```

Windows PowerShell:

```powershell
git clone https://github.com/afouren-agent/MiniBot.git
cd MiniBot
py -m venv .venv
.\.venv\Scripts\Activate.ps1
py -m pip install -r requirements.txt
```

## Configure

```bash
cp .env.example .env
```

Fill:

```env
YELLOW_API_KEY=YOUR_API_KEY
YELLOW_API_SECRET=YOUR_API_SECRET
```

The bot discovers the trading account from the API key. Most operators do not need extra credential fields.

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

## Run

```bash
python3 -m unittest
python3 bot.py --preflight
python3 bot.py --live-roundtrip-test --roundtrip-wait-seconds 3
```

Timed session example:

```bash
python3 live_volume_session.py \
  --duration-seconds 300 \
  --roundtrip-wait-seconds 2 \
  --pause-seconds 2 \
  --max-roundtrips 60 \
  --max-loss-usdt 0.15
```

Emergency close:

```bash
python3 bot.py --close-position
```

## Manuals And Docs

- [MiniBot Manual PDF](dist/minibot-manual.pdf)
- [MiniBot Manual Markdown](docs/minibot-manual.md)

## Current Example Result

One prior five-minute ETHUSDT-PERP session produced:

- Completed roundtrips: `34`
- Failed roundtrips: `0`
- Total estimated roundtrip volume: `113.71980 USDT`
- Start balance: `9.998491588 USDT`
- Final balance: `9.910612132 USDT`
- Loss: `0.087879456 USDT`
- Final positions: `[]`

Past results do not predict future results.
