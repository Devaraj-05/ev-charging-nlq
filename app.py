import os
import psycopg2
import psycopg2.extras
from flask import Flask, request, jsonify, render_template_string
from dotenv import load_dotenv
from nl_to_sql import convert_nl_to_sql

load_dotenv()

app = Flask(__name__)

def get_db_connection():
    return psycopg2.connect(
        host=os.getenv("DB_HOST"),
        port=int(os.getenv("DB_PORT", 5432)),
        dbname=os.getenv("DB_NAME"),
        user=os.getenv("DB_USER"),
        password=os.getenv("DB_PASS"),
        connect_timeout=10
    )

HTML_PAGE = """
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>EV Charging Station Finder</title>
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  body { font-family: system-ui, sans-serif; background: #f5f7fa; color: #1a1a2e; min-height: 100vh; }
  .hero { background: #0f3460; color: white; padding: 32px 24px; text-align: center; }
  .hero h1 { font-size: 26px; font-weight: 600; margin-bottom: 6px; }
  .hero p { font-size: 14px; opacity: 0.75; }
  .container { max-width: 860px; margin: 0 auto; padding: 28px 20px; }
  .search-box { background: white; border-radius: 12px; padding: 20px; box-shadow: 0 1px 4px rgba(0,0,0,0.08); margin-bottom: 20px; }
  .search-box label { font-size: 13px; font-weight: 500; color: #555; display: block; margin-bottom: 8px; }
  .search-row { display: flex; gap: 10px; }
  textarea { flex: 1; border: 1px solid #dde; border-radius: 8px; padding: 10px 14px; font-size: 14px; resize: none; font-family: inherit; outline: none; }
  textarea:focus { border-color: #0f3460; }
  button { background: #16c79a; color: white; border: none; border-radius: 8px; padding: 10px 22px; font-size: 14px; font-weight: 500; cursor: pointer; white-space: nowrap; }
  button:hover { background: #0fa882; }
  .examples { display: flex; gap: 8px; flex-wrap: wrap; margin-top: 12px; }
  .chip { font-size: 12px; background: #eef2ff; color: #0f3460; border-radius: 20px; padding: 4px 12px; cursor: pointer; border: 1px solid #d0d8ff; }
  .chip:hover { background: #dde5ff; }
  .sql-box { background: #1e1e2e; color: #a6e3a1; border-radius: 8px; padding: 12px 16px; font-family: monospace; font-size: 13px; margin-bottom: 16px; word-break: break-all; }
  .sql-label { font-size: 12px; color: #888; margin-bottom: 6px; }
  table { width: 100%; border-collapse: collapse; background: white; border-radius: 10px; overflow: hidden; box-shadow: 0 1px 4px rgba(0,0,0,0.08); font-size: 13px; }
  th { background: #0f3460; color: white; padding: 10px 14px; text-align: left; font-weight: 500; }
  td { padding: 9px 14px; border-bottom: 1px solid #f0f0f0; }
  tr:last-child td { border: none; }
  tr:nth-child(even) td { background: #fafafa; }
  .badge { display: inline-block; padding: 2px 8px; border-radius: 12px; font-size: 11px; font-weight: 500; }
  .badge-dc { background: #fde8e8; color: #c0392b; }
  .badge-ac-fast { background: #e8f4fd; color: #1a6fa8; }
  .badge-ac-slow { background: #e8fdf0; color: #1a7a42; }
  .badge-active { background: #e8fdf0; color: #1a7a42; }
  .badge-maint { background: #fef3e8; color: #c07a1a; }
  .no-results { text-align: center; padding: 40px; color: #888; }
  .error { background: #fde8e8; color: #c0392b; border-radius: 8px; padding: 12px 16px; margin-bottom: 16px; font-size: 13px; }
  .count { font-size: 13px; color: #666; margin-bottom: 10px; }
</style>
</head>
<body>
<div class="hero">
  <h1>⚡ EV Charging Station Finder</h1>
  <p>Powered by AlloyDB AI — Ask in plain English, get real results</p>
</div>
<div class="container">
  <div class="search-box">
    <label>Ask anything about EV charging stations across India:</label>
    <div class="search-row">
      <textarea id="query" rows="2" placeholder="e.g. Show me DC Fast chargers in Hyderabad with rating above 4.3"></textarea>
      <button onclick="search()">Search</button>
    </div>
    <div class="examples">
      <span class="chip" onclick="fill('Find all DC Fast chargers in Hyderabad with rating above 4.3')">DC Fast in Hyderabad</span>
      <span class="chip" onclick="fill('Show cheapest EV stations in Bangalore')">Cheapest in Bangalore</span>
      <span class="chip" onclick="fill('Which stations are open 24x7 in Mumbai?')">24x7 in Mumbai</span>
      <span class="chip" onclick="fill('Show top rated stations with WiFi and café')">Top rated with amenities</span>
      <span class="chip" onclick="fill('Find Tata Power stations with more than 4 ports')">Tata Power stations</span>
      <span class="chip" onclick="fill('Which stations in Chennai are currently under maintenance?')">Maintenance in Chennai</span>
    </div>
  </div>
  <div id="results"></div>
</div>
<script>
function fill(text) {
  document.getElementById('query').value = text;
  search();
}

async function search() {
  const q = document.getElementById('query').value.trim();
  if (!q) return;
  document.getElementById('results').innerHTML = '<div class="no-results">Searching...</div>';
  try {
    const resp = await fetch('/query', {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({query: q})
    });
    const data = await resp.json();
    if (data.error) {
      document.getElementById('results').innerHTML = `<div class="error">Error: ${data.error}</div>`;
      return;
    }
    let html = `<div class="sql-label">Generated SQL:</div><div class="sql-box">${data.sql}</div>`;
    if (!data.rows || data.rows.length === 0) {
      html += '<div class="no-results">No stations found matching your query.</div>';
    } else {
      html += `<div class="count">${data.rows.length} station(s) found</div>`;
      const cols = Object.keys(data.rows[0]);
      html += '<table><thead><tr>' + cols.map(c => `<th>${c.replace(/_/g,' ')}</th>`).join('') + '</tr></thead><tbody>';
      data.rows.forEach(row => {
        html += '<tr>' + cols.map(c => {
          let val = row[c] ?? '—';
          if (c === 'charger_type') {
            const cls = val.includes('DC') ? 'badge-dc' : val.includes('AC Fast') ? 'badge-ac-fast' : 'badge-ac-slow';
            val = `<span class="badge ${cls}">${val}</span>`;
          }
          if (c === 'status') {
            val = `<span class="badge ${val === 'active' ? 'badge-active' : 'badge-maint'}">${val}</span>`;
          }
          return `<td>${val}</td>`;
        }).join('') + '</tr>';
      });
      html += '</tbody></table>';
    }
    document.getElementById('results').innerHTML = html;
  } catch(e) {
    document.getElementById('results').innerHTML = `<div class="error">Request failed: ${e.message}</div>`;
  }
}
</script>
</body>
</html>
"""

@app.route("/")
def index():
    return render_template_string(HTML_PAGE)

@app.route("/query", methods=["POST"])
def query():
    data = request.get_json()
    natural_query = data.get("query", "").strip()

    if not natural_query:
        return jsonify({"error": "Query cannot be empty"}), 400

    # Step 1: Convert NL → SQL using Gemini
    try:
        sql = convert_nl_to_sql(natural_query)
    except Exception as e:
        return jsonify({"error": f"Failed to generate SQL: {str(e)}"}), 500

    # Step 2: Execute SQL on AlloyDB
    try:
        conn = get_db_connection()
        cur = conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        cur.execute(sql)
        rows = cur.fetchall()
        cur.close()
        conn.close()
        # Convert to plain dicts (RealDictRow isn't JSON serializable directly)
        rows = [dict(r) for r in rows]
        return jsonify({"sql": sql, "rows": rows, "count": len(rows)})
    except Exception as e:
        return jsonify({"error": f"SQL execution failed: {str(e)}", "sql": sql}), 500

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8080))
    app.run(host="0.0.0.0", port=port, debug=False)
