import os

DISCORD_TOKEN = os.getenv("DISCORD_TOKEN")
GUILD_ID = int(os.getenv("GUILD_ID"))

VULTUS_ISSUER = "rN6yfVAaZpzSG1RK5A38HxZGRya3JvKY6N"
VULTUS_THRESHOLDS = {
    "The Veiled": 1,
    "The Mirrorbound": 77_700_000,
    "The Masked": 388_500_000,
    "The Reflectionless": 777_000_000,
    # The XIII is dynamic and handled separately
}
