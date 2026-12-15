"""Settings read from the environment."""

import os

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql+psycopg://leadpilot:leadpilot@localhost:5432/leadpilot",
)
