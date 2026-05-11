# LomwongCafe AI Labs

## S2: Sales Logger + Morning Report

Install dependencies:

```bash
pip install -r requirements.txt
```

Create a local `.env` from `.env.example`, then set:

- `GOOGLE_SHEET_ID`
- `GOOGLE_APPLICATION_CREDENTIALS` or `GOOGLE_SERVICE_ACCOUNT_JSON`
- `TELEGRAM_BOT_TOKEN`
- `TELEGRAM_CHAT_ID`

Log a sale:

```bash
python sales_logger.py "latte:5:65"
```

Or:

```bash
python sales_logger.py --menu "latte" --quantity 5 --price 65
```

Preview the morning report without sending Telegram:

```bash
python morning_report.py --dry-run
```

Find your Telegram chat ID after sending one message to the bot:

```bash
python telegram_chat_id.py
```

Send the report to Telegram:

```bash
python morning_report.py --date 2026-05-11
```

Run tests:

```bash
python -m unittest discover -s tests
```

## S2.5: Agent Harness

Run the agent harness with deterministic planning:

```bash
python agent_harness.py --no-llm --dry-run "ช่วยจดลาเต้น้ำผึ้งเย็น 5 แก้ว แก้วละ 65"
```

Run with Gemini planning when `GEMINI_API_KEY` is configured:

```bash
python agent_harness.py --dry-run "บันทึกชาไทย 3 แก้ว ราคา 55"
```

Every run appends a trace record to `agent_trace.log` with `user_input`, `plan`, and `result`.
