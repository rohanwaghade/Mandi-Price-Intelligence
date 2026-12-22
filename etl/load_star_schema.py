"""Load cleaned Agmarknet CSVs into the star schema.

Local/dev load uses SQLite (data/mandi.db, git-ignored) with the same
tables/views as sql/01_star_schema.sql; production target is PostgreSQL
with the identical grain: market x commodity x variety x grade x day.
Flagged rows are loaded, never dropped; analysis uses is_hero_clean.
"""
import glob, sqlite3, sys
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
DB = ROOT / "data" / "mandi.db"

DDL = """
CREATE TABLE IF NOT EXISTS dim_date(date_key TEXT PRIMARY KEY, day INT, month INT, month_name TEXT, year INT, week_of_year INT, day_of_week INT, is_weekend INT);
CREATE TABLE IF NOT EXISTS dim_market(market_key INTEGER PRIMARY KEY AUTOINCREMENT, market_name TEXT, district TEXT, state TEXT, focus_mandi TEXT, is_focus_mandi INT, UNIQUE(market_name,district,state));
CREATE TABLE IF NOT EXISTS dim_commodity(commodity_key INTEGER PRIMARY KEY AUTOINCREMENT, commodity TEXT, variety TEXT, grade TEXT, is_hero INT, UNIQUE(commodity,variety,grade));
CREATE TABLE IF NOT EXISTS fact_prices(date_key TEXT, market_key INT, commodity_key INT, min_price REAL, max_price REAL, modal_price REAL, price_range REAL, spread_pct_of_modal REAL, flag_missing_price INT, flag_modal_outside_range INT, flag_wide_range INT, flag_duplicate_key INT, flag_unit_suspect INT, flag_non_hero_variety INT, is_hero_clean INT, is_clean INT, source_file TEXT, PRIMARY KEY(date_key,market_key,commodity_key));
CREATE VIEW IF NOT EXISTS vw_clean_prices AS
SELECT f.date_key,m.market_name,m.district,m.focus_mandi,m.is_focus_mandi,c.commodity,c.variety,c.grade,f.min_price,f.max_price,f.modal_price,f.spread_pct_of_modal
FROM fact_prices f JOIN dim_market m ON m.market_key=f.market_key JOIN dim_commodity c ON c.commodity_key=f.commodity_key
WHERE f.is_hero_clean=1;
"""

def main():
    files = sys.argv[1:] or sorted(glob.glob(str(ROOT/"data/processed/maharashtra_*_clean.csv")))
    con = sqlite3.connect(DB); con.executescript(DDL)
    total=0
    for f in files:
        df = pd.read_csv(f, parse_dates=["Arrival_Date"])
        for _,r in df.iterrows():
            d=r.Arrival_Date
            con.execute("INSERT OR IGNORE INTO dim_date VALUES (?,?,?,?,?,?,?,?)",(d.strftime("%Y-%m-%d"),d.day,d.month,d.strftime("%B"),d.year,int(d.strftime("%U")),d.weekday(),int(d.weekday()>=5)))
            # Upsert so a corrected focus-mandi mapping (e.g. APMC Nasik ->
            # Nashik) updates markets already loaded with a null focus.
            con.execute("INSERT INTO dim_market(market_name,district,state,focus_mandi,is_focus_mandi) VALUES (?,?,?,?,?) ON CONFLICT(market_name,district,state) DO UPDATE SET focus_mandi=excluded.focus_mandi, is_focus_mandi=excluded.is_focus_mandi",(r.Market,r.District,r.State,None if pd.isna(r.focus_mandi) else r.focus_mandi,int(r.is_focus_mandi)))
            mk=con.execute("SELECT market_key FROM dim_market WHERE market_name=? AND district=? AND state=?",(r.Market,r.District,r.State)).fetchone()[0]
            con.execute("INSERT OR IGNORE INTO dim_commodity(commodity,variety,grade,is_hero) VALUES (?,?,?,?)",(r.Commodity,r.Variety,r.Grade,int(str(r.Commodity).lower()=="onion")))
            ck=con.execute("SELECT commodity_key FROM dim_commodity WHERE commodity=? AND variety=? AND grade=?",(r.Commodity,r.Variety,r.Grade)).fetchone()[0]
            con.execute("INSERT OR REPLACE INTO fact_prices VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",(d.strftime("%Y-%m-%d"),mk,ck,r.Min_Price,r.Max_Price,r.Modal_Price,r.price_range,r.spread_pct_of_modal,int(r.flag_missing_price),int(r.flag_modal_outside_range),int(r.flag_wide_range),int(r.flag_duplicate_key),int(r.flag_unit_suspect),int(r.flag_non_hero_variety),int(r.is_hero_clean),int(r.is_clean),r.source_file))
            total+=1
    con.commit()
    for q,label in [("SELECT commodity,COUNT(*),COUNT(DISTINCT market_name) FROM vw_clean_prices GROUP BY commodity","hero-clean by commodity"),
                    ("SELECT market_name,variety,modal_price FROM vw_clean_prices WHERE commodity='Onion' ORDER BY modal_price DESC","onion spread")]:
        print(label); [print(" ",row) for row in con.execute(q)]
    print(f"Loaded {total} fact rows into {DB.relative_to(ROOT)}")

if __name__=="__main__": main()
