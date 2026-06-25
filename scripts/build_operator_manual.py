from __future__ import annotations

from pathlib import Path
from typing import Any
from xml.sax.saxutils import escape

from PIL import Image as PILImage
from PIL import ImageDraw, ImageFont
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import LETTER
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import (
    BaseDocTemplate,
    Frame,
    Image,
    KeepTogether,
    PageBreak,
    PageTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
)


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "dist" / "minibot-manual.pdf"
LEGACY_OUT = ROOT / "dist" / "yellow-pro-community-operator-manual.pdf"
ASSET_DIR = ROOT / "dist" / "manual-assets"
IMAGE_1 = Path("/Users/afouren/.codex/attachments/a412298d-e46e-4e4b-b3f8-26842cf7c99f/image-1.png")
IMAGE_2 = Path("/Users/afouren/.codex/attachments/a412298d-e46e-4e4b-b3f8-26842cf7c99f/image-2.png")

DARK = colors.HexColor("#111827")
TEXT = colors.HexColor("#1F2937")
MUTED = DARK
LINE = colors.HexColor("#D0D5DD")
LIGHT = colors.HexColor("#F8FAFC")
WARN_BG = colors.HexColor("#FFF7ED")
WARN_BORDER = colors.HexColor("#F97316")
DANGER_BG = colors.HexColor("#FFF1F2")
DANGER_BORDER = colors.HexColor("#E11D48")


def main() -> int:
    OUT.parent.mkdir(exist_ok=True)
    ASSET_DIR.mkdir(exist_ok=True)
    redacted_1 = ASSET_DIR / "api-keys-redacted.png"
    redacted_2 = ASSET_DIR / "create-api-key-redacted.png"
    make_redacted_screenshots(redacted_1, redacted_2)

    doc = BaseDocTemplate(
        str(OUT),
        pagesize=LETTER,
        leftMargin=0.68 * inch,
        rightMargin=0.68 * inch,
        topMargin=0.72 * inch,
        bottomMargin=0.62 * inch,
        title="MiniBot Manual",
        author="Codex",
    )
    frame = Frame(doc.leftMargin, doc.bottomMargin, doc.width, doc.height, id="normal")
    doc.addPageTemplates([PageTemplate(id="manual", frames=[frame], onPage=draw_footer)])

    styles = build_styles()
    story: list[Any] = []

    add_title_page(story, styles)
    add_overview_and_contents(story, styles)
    add_risk_notice(story, styles)
    add_api_key_section(story, styles, redacted_1, redacted_2)
    add_download_section(story, styles)
    add_security_review_section(story, styles)
    add_run_section(story, styles)
    add_participation_section(story, styles)
    add_appendix(story, styles)

    doc.build(story)
    LEGACY_OUT.write_bytes(OUT.read_bytes())
    print(OUT)
    print(LEGACY_OUT)
    return 0


def build_styles() -> dict[str, ParagraphStyle]:
    base = getSampleStyleSheet()
    return {
        "title": ParagraphStyle(
            "title",
            parent=base["Title"],
            fontName="Helvetica-Bold",
            fontSize=34,
            leading=40,
            textColor=DARK,
            alignment=TA_CENTER,
            spaceAfter=16,
        ),
        "subtitle": ParagraphStyle(
            "subtitle",
            parent=base["BodyText"],
            fontName="Helvetica",
            fontSize=14,
            leading=18,
            textColor=MUTED,
            alignment=TA_CENTER,
            spaceAfter=14,
        ),
        "h1": ParagraphStyle(
            "h1",
            parent=base["Heading1"],
            fontName="Helvetica-Bold",
            fontSize=18,
            leading=22,
            textColor=DARK,
            spaceBefore=11,
            spaceAfter=7,
        ),
        "h2": ParagraphStyle(
            "h2",
            parent=base["Heading2"],
            fontName="Helvetica-Bold",
            fontSize=13,
            leading=16,
            textColor=DARK,
            spaceBefore=9,
            spaceAfter=4,
        ),
        "body": ParagraphStyle(
            "body",
            parent=base["BodyText"],
            fontName="Helvetica",
            fontSize=9.6,
            leading=13.2,
            textColor=TEXT,
            spaceAfter=5,
        ),
        "small": ParagraphStyle(
            "small",
            parent=base["BodyText"],
            fontName="Helvetica",
            fontSize=7.7,
            leading=10,
            textColor=MUTED,
            spaceAfter=4,
        ),
        "code": ParagraphStyle(
            "code",
            parent=base["Code"],
            fontName="Courier",
            fontSize=7.5,
            leading=9.5,
            textColor=colors.HexColor("#111827"),
        ),
        "label": ParagraphStyle(
            "label",
            parent=base["BodyText"],
            fontName="Helvetica-Bold",
            fontSize=8.8,
            leading=11,
            textColor=DARK,
        ),
        "caption": ParagraphStyle(
            "caption",
            parent=base["BodyText"],
            fontName="Helvetica-Oblique",
            fontSize=7.7,
            leading=10,
            textColor=MUTED,
            alignment=TA_CENTER,
        ),
    }


def draw_footer(canvas: Any, doc: Any) -> None:
    canvas.saveState()
    canvas.setStrokeColor(LINE)
    canvas.setLineWidth(0.4)
    canvas.line(doc.leftMargin, 0.48 * inch, LETTER[0] - doc.rightMargin, 0.48 * inch)
    canvas.setFont("Helvetica", 7.4)
    canvas.setFillColor(MUTED)
    canvas.drawString(doc.leftMargin, 0.34 * inch, "MiniBot Manual")
    canvas.drawRightString(LETTER[0] - doc.rightMargin, 0.34 * inch, f"Page {doc.page}")
    canvas.restoreState()


def make_redacted_screenshots(out_1: Path, out_2: Path) -> None:
    redact_image_1(IMAGE_1, out_1)
    redact_image_2(IMAGE_2, out_2)


def redact_image_1(src: Path, dst: Path) -> None:
    im = PILImage.open(src).convert("RGB")
    draw = ImageDraw.Draw(im)
    font = ImageFont.load_default()
    for box in [(315, 848, 830, 912), (315, 928, 830, 992)]:
        draw.rounded_rectangle(box, radius=10, fill=(245, 247, 250), outline=(80, 80, 80), width=2)
        draw.text((box[0] + 22, box[1] + 21), "REDACTED API KEY", fill=(20, 24, 30), font=font)
    dst.parent.mkdir(parents=True, exist_ok=True)
    im.save(dst)


def redact_image_2(src: Path, dst: Path) -> None:
    im = PILImage.open(src).convert("RGB")
    draw = ImageDraw.Draw(im)
    font = ImageFont.load_default()
    boxes = [(118, 294, 1056, 397), (118, 807, 1056, 910)]
    labels = ["REDACTED API KEY - COPY PRIVATELY", "REDACTED SECRET - SHOWN ONLY ONCE"]
    for box, label in zip(boxes, labels, strict=True):
        draw.rounded_rectangle(box, radius=12, fill=(245, 247, 250), outline=(80, 80, 80), width=2)
        draw.text((box[0] + 28, box[1] + 42), label, fill=(20, 24, 30), font=font)
    dst.parent.mkdir(parents=True, exist_ok=True)
    im.save(dst)


def add_title_page(story: list[Any], styles: dict[str, ParagraphStyle]) -> None:
    story.append(Spacer(1, 2.55 * inch))
    story.append(Paragraph("MiniBot Manual", styles["title"]))
    story.append(Paragraph("Bot Setup And Operating Guide", styles["subtitle"]))
    story.append(Spacer(1, 0.18 * inch))
    story.append(Paragraph(
        "Independent community project for learning API trading, automation, and bot development.",
        styles["body"],
    ))
    story.append(PageBreak())


def add_overview_and_contents(story: list[Any], styles: dict[str, ParagraphStyle]) -> None:
    story.append(Paragraph("About this project", styles["h1"]))
    story.append(Paragraph(
        "MiniBot is an independent, community-created educational project. It is not affiliated with or endorsed by Yellow Pro. It is intended to help participants learn API trading, automation, and bot development. You are responsible for reviewing the code and complying with the exchange's rules.",
        styles["body"],
    ))
    story.append(Paragraph(
        "This manual is written for live testing, not for dry-run-only review. Even so, the operator must run tests, preflight checks, and a tiny roundtrip before any longer session.",
        styles["body"],
    ))
    story.append(Paragraph(
        "The goal of MiniBot is not to provide a winning strategy, but to provide a foundation that anyone can inspect, modify, and improve.",
        styles["body"],
    ))
    story.append(Paragraph(
        "The script can place the orders you configure, close positions, and run a timed session. The operator chooses the configuration, decides how much balance to use, and owns every result. If you do not know how to change settings or code, use ChatGPT, Claude, or another coding assistant to help configure it. Do not give that assistant private credentials.",
        styles["body"],
    ))
    story.append(Paragraph("Contents", styles["h1"]))
    story.append(contents_table([
        ["Risk notice", "Money, credentials, and responsibility."],
        ["Section 1", "Generate API key manually."],
        ["Section 2", "Download, install, and use AI for setup."],
        ["Section 3", "Verify the script before running."],
        ["Section 4", "Run the bot live."],
        ["Section 5", "Learning, automation, and strategy prompts."],
        ["Appendix", "Checklist, what to send, and what never to send."],
    ], styles))
    story.append(Paragraph("Basic requirements", styles["h1"]))
    story.append(summary_table([
        ["Account", "An exchange account with a balance. Recommended at the beginning: use a small balance or create an additional account for the first run."],
        ["Computer", "macOS or Windows with terminal access."],
        ["Software", "Python 3.11+, Git or ZIP download, and access to ChatGPT/Claude/Codex if you want faster setup."],
        ["Credentials", "API key and API secret."],
        ["Difficulty", "6/10 with AI help; higher if changing strategy or increasing size."],
    ], styles))
    story.append(PageBreak())
    story.append(Paragraph("Estimated timeline", styles["h1"]))
    story.append(summary_table([
        ["Read this manual", "12-18 minutes."],
        ["Create or locate API credentials", "5-15 minutes."],
        ["Download and install repository", "5-10 minutes."],
        ["Run AI/security review", "10-20 minutes."],
        ["Run tests and preflight", "2-5 minutes."],
        ["Run one tiny live roundtrip", "1-3 minutes."],
        ["Run a short session", "7-8 minutes for a five-minute example, longer if you choose more time."],
    ], styles))
    story.append(PageBreak())


def add_risk_notice(story: list[Any], styles: dict[str, ParagraphStyle]) -> None:
    story.append(Paragraph("Risk Notice", styles["h1"]))
    story.append(Paragraph(
        "This manual is for independent operators. Running the bot can lose money. All orders, losses, fees, liquidation risk, account actions, and rule-compliance decisions belong to the person running the script. This is not financial, legal, or investment advice.",
        styles["body"],
    ))
    story.append(Paragraph(
        "Before running live code, ask ChatGPT, Claude, Codex, or another trusted assistant to verify that the repository does not obviously steal funds, export API keys, call withdrawal endpoints, or send secrets to an unknown server. This is not a professional audit, but it is a practical first check.",
        styles["body"],
    ))
    story.append(Paragraph(
        "This is not a professional market-making platform. It is not a Hummingbot-level tool. It is a compact script that can be modified with AI help if the operator wants a more advanced strategy.",
        styles["body"],
    ))
    story.append(warning_box(
        styles,
        "Warning: credentials",
        "Never paste an API secret, .env file, browser cookie, wallet private key, seed phrase, or account recovery phrase into an AI chat or public channel.",
        danger=True,
    ))
    story.append(PageBreak())


def add_api_key_section(
    story: list[Any],
    styles: dict[str, ParagraphStyle],
    redacted_1: Path,
    redacted_2: Path,
) -> None:
    story.append(Paragraph("Section 1 - Generate API Key (Manual Work Only)", styles["h1"]))
    story.append(Paragraph(
        "Open https://yellow.pro/api-keys manually. Do not ask an AI assistant to log in, click buttons, or create the key for you.",
        styles["body"],
    ))
    story.append(image_block(str(redacted_1), 6.8 * inch, styles))
    story.append(Paragraph(
        "Figure 1. API key management page. The visible key values are redacted in this manual.",
        styles["caption"],
    ))
    story.append(Paragraph("Manual steps", styles["h2"]))
    story.append(bullets([
        "Log in to the account.",
        "Open https://yellow.pro/api-keys.",
        "Click Create.",
        "Copy the API key and API secret immediately.",
        "Store them in a safe place.",
        "Confirm that the key state is Active.",
    ], styles))
    story.append(image_block(str(redacted_2), 5.05 * inch, styles))
    story.append(Paragraph(
        "Figure 2. Create API Key dialog. The secret is shown only once; store it immediately.",
        styles["caption"],
    ))
    story.append(warning_box(
        styles,
        "Warning: secret shown once",
        "If the secret is lost, create a new key and disable the old one. Do not try to recover it from screenshots, chat logs, browser history, or terminal history.",
        danger=True,
    ))
    story.append(PageBreak())


def add_download_section(story: list[Any], styles: dict[str, ParagraphStyle]) -> None:
    story.append(Paragraph("Section 2 - Download And Install", styles["h1"]))
    story.append(Paragraph(
        "Download link: https://github.com/afouren-agent/MiniBot",
        styles["body"],
    ))
    story.append(Paragraph(
        "Recommended first option: use ChatGPT, Claude, or Codex as a setup assistant. It can adapt commands for Windows or macOS and explain errors. It must not receive private credentials.",
        styles["body"],
    ))
    story.append(Paragraph("Prompt for AI setup helper", styles["h2"]))
    story.append(code_block([
        "I need help installing a Python trading-bot repository on my computer.",
        "Repository: https://github.com/afouren-agent/MiniBot",
        "Ask me whether I am using Windows or macOS, then give exact commands for that system.",
        "Help me install Python, Git, create a virtual environment, and run the repository.",
        "Do not ask for my API key, API secret, .env file, wallet private key, seed phrase, or browser cookies.",
        "If something fails, explain the error in simple language and give the next safe command.",
    ], styles))
    story.append(Paragraph("Manual alternative: macOS", styles["h2"]))
    story.append(code_block([
        "git clone https://github.com/afouren-agent/MiniBot.git",
        "cd MiniBot",
        "python3 -m venv .venv",
        "source .venv/bin/activate",
        "python3 -m pip install -r requirements.txt",
    ], styles))
    story.append(Paragraph("Manual alternative: Windows PowerShell", styles["h2"]))
    story.append(code_block([
        "git clone https://github.com/afouren-agent/MiniBot.git",
        "cd MiniBot",
        "py -m venv .venv",
        ".\\.venv\\Scripts\\Activate.ps1",
        "py -m pip install -r requirements.txt",
    ], styles))
    story.append(Paragraph("Manual alternative: ZIP download", styles["h2"]))
    story.append(code_block([
        "Download ZIP: https://github.com/afouren-agent/MiniBot/archive/refs/heads/main.zip",
        "Extract the ZIP.",
        "Open Terminal or PowerShell inside the extracted folder.",
        "Create and activate a Python virtual environment.",
        "Install requirements with pip.",
    ], styles))
    story.append(warning_box(
        styles,
        "Warning: unknown ZIP files",
        "Do not run a random ZIP from an unknown person. Use a repository or release link you trust.",
    ))
    story.append(PageBreak())


def add_security_review_section(story: list[Any], styles: dict[str, ParagraphStyle]) -> None:
    story.append(Paragraph("Section 3 - Verify The Script Before Running", styles["h1"]))
    story.append(Paragraph(
        "The easiest review path is to ask an AI assistant to inspect the repository. The assistant does not need your credentials. It only needs the source files or a GitHub link.",
        styles["body"],
    ))
    story.append(Paragraph("Simple AI review prompt", styles["h2"]))
    story.append(code_block([
        "Review this repository before I run it with live exchange credentials.",
        "Do not ask for secrets.",
        "Tell me if you find any code that:",
        "- sends API keys or .env contents to another server",
        "- calls withdrawal endpoints",
        "- uses unknown network hosts",
        "- hides code through eval, exec, base64, obfuscation, or suspicious subprocess commands",
        "- disables safety limits or closes positions incorrectly",
        "Give me a short pass/fail summary and the exact files I should inspect.",
    ], styles))
    story.append(Paragraph("Manual check if no AI is available", styles["h2"]))
    story.append(bullets([
        "Open yellow_client.py and check which websites it contacts.",
        "Search the folder for words such as withdraw, private_key, seed, webhook, discord, telegram, eval, exec, and subprocess.",
        "Open bot.py and check that live mode requires LIVE_TRADING=true and CONFIRM_LIVE_TRADING=I_ACCEPT_FULL_LOSS.",
        "Check that reports and logs do not intentionally print the API secret.",
        "Run python3 -m unittest and python3 bot.py --preflight before any live session.",
    ], styles))
    story.append(warning_box(
        styles,
        "Warning: AI review is not an audit",
        "AI review is useful, but it is not a formal security audit. If using serious funds, pay for a professional review or use a mature trading system.",
    ))
    story.append(PageBreak())


def add_run_section(story: list[Any], styles: dict[str, ParagraphStyle]) -> None:
    story.append(Paragraph("Section 4 - How To Run", styles["h1"]))
    story.append(warning_box(
        styles,
        "Important",
        "Use AI help here if terminal commands are unfamiliar. The operator can change market, size, duration, and loss limits; the risk belongs to the operator.",
    ))
    story.append(Paragraph("Create .env", styles["h2"]))
    story.append(code_block([
        "cp .env.example .env",
        "# Windows PowerShell alternative:",
        "copy .env.example .env",
    ], styles))
    story.append(Paragraph("Fill credentials", styles["h2"]))
    story.append(code_block([
        "YELLOW_API_KEY=YOUR_API_KEY",
        "YELLOW_API_SECRET=YOUR_API_SECRET",
    ], styles))
    story.append(Paragraph("Starter live settings", styles["h2"]))
    story.append(code_block([
        "LIVE_TRADING=true",
        "CONFIRM_LIVE_TRADING=I_ACCEPT_FULL_LOSS",
        "MARKET=ETHUSDT-PERP",
        "SIDE=buy",
        "DIRECTION=long",
        "ORDER_TYPE=market",
        "LEVERAGE=1",
        "MARGIN_PER_TRADE_USDT=2",
        "MAX_POSITION_USDT=2",
        "MAX_DAILY_LOSS_USDT=1",
        "MAX_TRADES_PER_DAY=1",
        "REQUIRE_FLAT=true",
        "REDUCE_ONLY=false",
    ], styles))
    story.append(warning_box(
        styles,
        "Warning: live mode",
        "CONFIRM_LIVE_TRADING=I_ACCEPT_FULL_LOSS means the operator accepts that live trading can lose money.",
        danger=True,
    ))
    story.append(Paragraph(
        "The bot discovers the trading account from the API key. If the account has multiple trading accounts, ask an AI helper or developer to configure the advanced account override.",
        styles["body"],
    ))
    story.append(Paragraph("Preflight", styles["h2"]))
    story.append(code_block([
        "python3 -m unittest",
        "python3 bot.py --preflight",
    ], styles))
    story.append(Paragraph("First live roundtrip", styles["h2"]))
    story.append(code_block(["python3 bot.py --live-roundtrip-test --roundtrip-wait-seconds 3"], styles))
    story.append(Paragraph(
        "Expected result: the bot opens according to the configured settings, then sends a reduce-only close order. Final positions should be empty.",
        styles["body"],
    ))
    story.append(PageBreak())
    story.append(Paragraph("Timed session example", styles["h2"]))
    story.append(code_block([
        "python3 live_volume_session.py \\",
        "  --duration-seconds 300 \\",
        "  --roundtrip-wait-seconds 2 \\",
        "  --pause-seconds 2 \\",
        "  --max-roundtrips 60 \\",
        "  --max-loss-usdt 0.15",
    ], styles))
    story.append(Paragraph(
        "The duration can be minutes or hours. Ask AI to adjust duration, max-loss, pause time, and size. Longer sessions and larger balances increase risk.",
        styles["body"],
    ))
    story.append(Paragraph("Emergency close", styles["h2"]))
    story.append(code_block(["python3 bot.py --close-position"], styles))
    story.append(PageBreak())


def add_participation_section(story: list[Any], styles: dict[str, ParagraphStyle]) -> None:
    story.append(Paragraph("Section 5 - Learning, Automation, And Strategy", styles["h1"]))
    story.append(Paragraph(
        "MiniBot works best as a base for learning, automation, and strategy development. The practical path is to use the bot as a starting point, then ask AI to help tune the configuration, improve safety checks, or modify the strategy. Keep exchange rules first.",
        styles["body"],
    ))
    story.append(Paragraph("Useful strategy directions", styles["h2"]))
    story.append(summary_table([
        ["Short live sessions", "Run controlled sessions with a strict max-loss. Useful for learning behavior before increasing duration."],
        ["Grid trading", "Use staggered buy/sell levels around price. Useful for experimentation, but it can lose in strong trends."],
        ["Maker-style orders", "Use limit orders instead of market orders to reduce cost, but fills are not guaranteed."],
        ["Inventory control", "Keep exposure close to flat so the bot does not accidentally become a directional bet."],
        ["Fee and fill tracking", "Record actual fills, fees, and slippage so activity, cost, and behavior are measured instead of guessed."],
    ], styles))
    story.append(warning_box(
        styles,
        "Warning: wash trading and rule violations",
        "Do not assume wash trading, self-trading, artificial volume, or manipulative activity is allowed. This manual does not instruct evasion or prohibited trading.",
        danger=True,
    ))
    story.append(Paragraph("Prompts that can help", styles["h2"]))
    story.append(code_block([
        "Prompt 1 - safer session config:",
        "Read this bot config and suggest safer values for a short live session.",
        "Keep max loss low, keep exposure small, and explain every changed value in simple language.",
    ], styles))
    story.append(code_block([
        "Prompt 2 - grid strategy idea:",
        "Help me design a simple grid-trading version of this bot.",
        "Do not remove safety locks. Include max inventory, max loss, order timeout, and emergency close behavior.",
    ], styles))
    story.append(code_block([
        "Prompt 3 - rules review:",
        "Given the exchange rules I paste below, tell me what this bot is allowed to do and what it must avoid.",
        "Flag any behavior that could look like wash trading, self-trading, or artificial volume.",
    ], styles))
    story.append(code_block([
        "Prompt 4 - session analysis:",
        "Analyze live-volume-session-summary.json.",
        "Summarize session activity, loss, failed roundtrips, final positions, and what to adjust before the next run.",
    ], styles))
    story.append(Paragraph("Upgrade path", styles["h2"]))
    story.append(bullets([
        "Add confirmed fill tracking before trusting reported volume.",
        "Add exact fee reporting.",
        "Add persistent daily loss locks.",
        "Add monitoring for failed closes and open positions.",
        "Use a mature system such as Hummingbot if the goal becomes serious market making with larger capital.",
    ], styles))
    story.append(PageBreak())


def add_appendix(story: list[Any], styles: dict[str, ParagraphStyle]) -> None:
    story.append(Paragraph("Appendix - Checklist", styles["h1"]))
    story.append(Paragraph("Before live run", styles["h2"]))
    story.append(bullets([
        "The API key and secret are stored privately.",
        "The .env file is local and not shared.",
        "An AI or manual review found no obvious secret stealing or withdrawal logic.",
        "python3 -m unittest works.",
        "python3 bot.py --preflight works.",
        "python3 bot.py --close-position is understood before running a session.",
        "The operator accepts the possibility of loss.",
    ], styles))
    story.append(Paragraph("Send back after a run", styles["h2"]))
    story.append(bullets([
        "live-volume-session-summary.md",
        "live-volume-session-summary.json",
        "Error messages with secrets removed.",
        "Optional final position screenshot with identifiers redacted.",
    ], styles))
    story.append(Paragraph("Never send", styles["h2"]))
    story.append(bullets([
        ".env file.",
        "API key or API secret.",
        "Wallet private key or seed phrase.",
        "Browser cookies or recovery phrases.",
    ], styles))
    story.append(Paragraph("References", styles["h2"]))
    story.append(bullets([
        "API key page: https://yellow.pro/api-keys",
        "API documentation: https://docs.yellow.pro/api-and-programmatic-access/getting-started-with-api",
        "API key management: https://docs.yellow.pro/api-and-programmatic-access/api-key-management",
        "API signing: https://docs.yellow.pro/api-and-programmatic-access/signing-requests-with-api-keys",
    ], styles))


def bullets(items: list[str], styles: dict[str, ParagraphStyle]) -> Table:
    rows = [[Paragraph("-", styles["body"]), Paragraph(escape(item), styles["body"])] for item in items]
    table = Table(rows, colWidths=[0.18 * inch, 6.05 * inch], hAlign="LEFT")
    table.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 3),
        ("TOPPADDING", (0, 0), (-1, -1), 0),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
    ]))
    return table


def code_block(lines: list[str], styles: dict[str, ParagraphStyle]) -> Table:
    text = "<br/>".join(escape(line) for line in lines)
    table = Table([[Paragraph(text, styles["code"])]], colWidths=[6.45 * inch], hAlign="LEFT")
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#F3F4F6")),
        ("BOX", (0, 0), (-1, -1), 0.45, LINE),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
        ("RIGHTPADDING", (0, 0), (-1, -1), 8),
        ("TOPPADDING", (0, 0), (-1, -1), 7),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
    ]))
    return table


def warning_box(
    styles: dict[str, ParagraphStyle],
    title: str,
    body: str,
    *,
    danger: bool = False,
) -> Table:
    bg = DANGER_BG if danger else WARN_BG
    border = DANGER_BORDER if danger else WARN_BORDER
    table = Table(
        [[Paragraph(escape(title), styles["label"])], [Paragraph(escape(body), styles["body"])]],
        colWidths=[6.45 * inch],
        hAlign="LEFT",
    )
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), bg),
        ("BOX", (0, 0), (-1, -1), 0.7, border),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
        ("RIGHTPADDING", (0, 0), (-1, -1), 8),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
    ]))
    return table


def summary_table(rows: list[list[Any]], styles: dict[str, ParagraphStyle]) -> Table:
    body_rows = []
    for label, value in rows:
        body_rows.append([
            Paragraph(escape(str(label)), styles["label"]),
            Paragraph(escape(str(value)), styles["body"]),
        ])
    table = Table(body_rows, colWidths=[2.25 * inch, 4.25 * inch], hAlign="LEFT")
    table.setStyle(TableStyle([
        ("GRID", (0, 0), (-1, -1), 0.45, LINE),
        ("BACKGROUND", (0, 0), (0, -1), LIGHT),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]))
    return table


def contents_table(rows: list[list[str]], styles: dict[str, ParagraphStyle]) -> Table:
    return summary_table(rows, styles)


def image_block(path: str, max_width: float, styles: dict[str, ParagraphStyle]) -> KeepTogether:
    pil = PILImage.open(path)
    width, height = pil.size
    ratio = max_width / width
    img = Image(path, width=max_width, height=height * ratio)
    frame = Table([[img]], colWidths=[max_width], hAlign="CENTER")
    frame.setStyle(TableStyle([
        ("BOX", (0, 0), (-1, -1), 0.45, LINE),
        ("BACKGROUND", (0, 0), (-1, -1), colors.white),
        ("LEFTPADDING", (0, 0), (-1, -1), 2),
        ("RIGHTPADDING", (0, 0), (-1, -1), 2),
        ("TOPPADDING", (0, 0), (-1, -1), 2),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
    ]))
    return KeepTogether([frame, Spacer(1, 0.04 * inch)])


if __name__ == "__main__":
    raise SystemExit(main())
