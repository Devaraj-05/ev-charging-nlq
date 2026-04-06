from google import genai
from google.genai import types
import os
from dotenv import load_dotenv

load_dotenv()

client = genai.Client(
    vertexai=True,
    project=os.getenv("GOOGLE_CLOUD_PROJECT"),
    location=os.getenv("GOOGLE_CLOUD_LOCATION", "us-central1"),
)

SCHEMA_CONTEXT = """
You are a PostgreSQL expert. Convert the user's natural language question
into a valid SQL SELECT query for the following table:

TABLE: ev_stations
COLUMNS:
  station_id      SERIAL PRIMARY KEY
  station_name    TEXT        -- e.g. 'Tata Power EV Hub - Hitech City'
  operator        TEXT        -- e.g. 'Tata Power', 'ChargeZone', 'HPCL'
  city            TEXT        -- e.g. 'Hyderabad', 'Bangalore', 'Mumbai', 'Delhi', 'Chennai'
  area            TEXT        -- neighbourhood/locality
  state           TEXT
  charger_type    TEXT        -- ONLY: 'AC Slow', 'AC Fast', 'DC Fast'
  connector_type  TEXT        -- ONLY: 'Type 2', 'CCS2', 'CHAdeMO'
  power_kw        NUMERIC     -- charger power in kilowatts
  num_ports       INTEGER     -- number of charging ports
  price_per_unit  NUMERIC     -- cost per unit
  price_unit      TEXT        -- 'per kWh', 'per hour', 'per session'
  open_hours      TEXT        -- e.g. '24x7' or '06:00-23:00'
  is_24x7         BOOLEAN     -- TRUE if open 24 hours
  amenities       TEXT        -- comma-separated list
  rating          NUMERIC     -- 1.0 to 5.0
  total_reviews   INTEGER
  status          TEXT        -- 'active', 'maintenance', 'offline'
  description     TEXT

RULES:
1. Return ONLY the raw SQL query — no markdown, no backticks, no explanation.
2. Always use SELECT (never INSERT, UPDATE, DELETE).
3. Use ILIKE for case-insensitive text matching.
4. Default LIMIT is 10 unless user specifies otherwise.
5. Always include: station_name, city, area, charger_type, power_kw, rating, price_per_unit, price_unit, status.
6. For questions about "fast chargers" use charger_type ILIKE '%Fast%'.
7. For questions about "cheapest" or "affordable" use ORDER BY price_per_unit ASC.
8. For questions about "best rated" use ORDER BY rating DESC.
9. Only query status = 'active' unless user asks about maintenance/offline stations.
"""

def convert_nl_to_sql(natural_language_query: str) -> str:
    prompt = f"{SCHEMA_CONTEXT}\n\nUser question: {natural_language_query}\n\nSQL:"

    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=prompt,
        config=types.GenerateContentConfig(
            temperature=0.1,
        )
    )

    sql = response.text.strip()
    sql = sql.replace("```sql", "").replace("```", "").strip()
    return sql