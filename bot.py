import os
import sqlite3
import logging
from datetime import datetime, timezone
from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes

TOKEN = os.environ["TELEGRAM_BOT_TOKEN"]
DB_PATH = os.getenv("DB_PATH", "bacbo.sqlite3")
logging.basicConfig(level=logging.INFO)
log = logging.getLogger("bacbo")

def db():
    conn = sqlite3.connect(DB_PATH)
    conn.execute("""CREATE TABLE IF NOT EXISTS results (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        outcome TEXT NOT NULL CHECK(outcome IN ('DRAGON','TIGER','TIE')),
        created_at TEXT NOT NULL
    )""")
    return conn

def add_result(outcome):
    with db() as conn:
        conn.execute("INSERT INTO results(outcome, created_at) VALUES (?, ?)",
                     (outcome, datetime.now(timezone.utc).isoformat()))

def stats():
    with db() as conn:
        rows = conn.execute(
            "SELECT outcome, COUNT(*) FROM results GROUP BY outcome"
        ).fetchall()
        total = conn.execute("SELECT COUNT(*) FROM results").fetchone()[0]
        recent = conn.execute(
            "SELECT outcome FROM results ORDER BY id DESC LIMIT 10"
        ).fetchall()
    counts = {k: v for k, v in rows}
    return total, counts, [r[0] for r in recent]

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "🎲 BAC BO AI BOT ativo.\\n\\n"
        "Comandos:\\n"
        "/resultado dragon|tiger|tie — registar um resultado\\n"
        "/stats — ver estatísticas\\n"
        "/ultimos — ver os últimos resultados\\n"
        "/ajuda — ajuda\\n\\n"
        "Nota: sem uma fonte de dados autorizada, os resultados têm de ser "
        "introduzidos manualmente. O bot não prevê resultados aleatórios."
    )

async def ajuda(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await start(update, context)

async def resultado(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not context.args:
        await update.message.reply_text("Usa: /resultado dragon, /resultado tiger ou /resultado tie")
        return
    value = context.args[0].strip().upper()
    aliases = {"DRAGON": "DRAGON", "D": "DRAGON",
               "TIGER": "TIGER", "T": "TIGER",
               "TIE": "TIE", "EMPATE": "TIE", "E": "TIE"}
    outcome = aliases.get(value)
    if not outcome:
        await update.message.reply_text("Resultado inválido. Escolhe dragon, tiger ou tie.")
        return
    add_result(outcome)
    total, counts, recent = stats()
    await update.message.reply_text(
        f"✅ Resultado registado: {outcome}\\n"
        f"Total registado: {total}\\n"
        "Estatísticas atualizadas. Isto descreve o histórico, não prevê a próxima ronda."
    )

async def show_stats(update: Update, context: ContextTypes.DEFAULT_TYPE):
    total, counts, recent = stats()
    if not total:
        await update.message.reply_text("Ainda não há resultados registados.")
        return
    lines = [f"📊 Resultados registados: {total}"]
    for key in ("DRAGON", "TIGER", "TIE"):
        n = counts.get(key, 0)
        lines.append(f"{key}: {n} ({n/total*100:.1f}%)")
    await update.message.reply_text("\\n".join(lines) +
        "\\n\\nAs frequências passadas não alteram as probabilidades da próxima ronda.")

async def ultimos(update: Update, context: ContextTypes.DEFAULT_TYPE):
    total, counts, recent = stats()
    if not recent:
        await update.message.reply_text("Ainda não há resultados.")
        return
    await update.message.reply_text("Últimos resultados (mais recente primeiro):\\n" + " → ".join(recent))

def main():
    app = Application.builder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("ajuda", ajuda))
    app.add_handler(CommandHandler("resultado", resultado))
    app.add_handler(CommandHandler("stats", show_stats))
    app.add_handler(CommandHandler("ultimos", ultimos))
    log.info("Bot iniciado; polling Telegram ativo.")
    app.run_polling()

if __name__ == "__main__":
    main()
