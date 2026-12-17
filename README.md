# Saadm Bot

Discord bot. Set the token as an environment variable (never commit it):

    export DISCORD_TOKEN=your_token
    pip install -r requirements.txt
    python bot.py

AI: set `ANTHROPIC_API_KEY` too. The system prompt is `prompts/8cord.txt`.
The bot answers when mentioned, in DMs, or with `!ask <text>`. `!reset` clears the channel history.
