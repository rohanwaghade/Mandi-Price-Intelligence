"""Day 3 SQL analytics v1 against local star schema (SQLite mirror of PostgreSQL).
Outputs dashboard/dashboard_data.json + docs/day3_analytics.md.
Every figure carries reporting-market coverage. Momentum/volatility labelled needs-more-pulls."""
import sqlite3, json, statistics, pathlib
root=pathlib.Path(__file__).resolve().parent.parent
con=sqlite3.connect(root/'data/mandi.db'); con.row_factory=sqlite3.Row
def q(sql): return [dict(r) for r in con.execute(sql)]
onion=q("SELECT market_name,focus_mandi,variety,modal_price,min_price,max_price,date_key FROM vw_clean_prices WHERE commodity='Onion' ORDER BY modal_price DESC")
tomato=q("SELECT market_name,focus_mandi,variety,modal_price,min_price,max_price,date_key FROM vw_clean_prices WHERE commodity='Tomato' ORDER BY modal_price DESC")
soy=q("SELECT * FROM vw_clean_prices WHERE commodity='Soybean'")
dates=q("SELECT DISTINCT date_key FROM vw_clean_prices ORDER BY date_key")
focus_all=['Lasalgaon','Pimpalgaon Baswant','Nashik','Ahilyanagar','Kopargaon','Pune','Mumbai','Solapur']
reported=sorted({r['focus_mandi'] for r in onion+tomato if r['focus_mandi']})
def med(rows): return statistics.median([r['modal_price'] for r in rows]) if rows else None
pune=[r for r in onion if r['focus_mandi']=='Pune']
data={
 'as_of': dates[-1]['date_key'] if dates else None,
 'pull_days': len(dates),
 'onion':{'markets_reporting':len(onion),'median_modal':med(onion),'best':onion[0] if onion else None,'worst':onion[-1] if onion else None,
          'spread_best_worst':(onion[0]['modal_price']-onion[-1]['modal_price']) if onion else None,'rows':onion},
 'tomato':{'markets_reporting':len(tomato),'median_modal':med(tomato),'best':tomato[0] if tomato else None,'worst':tomato[-1] if tomato else None,'rows':tomato},
 'soybean':{'markets_reporting':len(soy),'note':'0 rows in 20 Dec pull; recheck in 22 Dec evening pull'},
 'pune_onion_spread':{'markets':pune,'spread':(max(r['modal_price'] for r in pune)-min(r['modal_price'] for r in pune)) if pune else None},
 'focus_coverage':{'reported':reported,'missing':[f for f in focus_all if f not in reported],'of':len(focus_all)},
 'momentum_volatility':'needs more pulls — only %d pull day(s) so far; no trend claimed'%len(dates),
}
(root/'dashboard').mkdir(exist_ok=True)
(root/'dashboard/dashboard_data.json').write_text(json.dumps(data,indent=2))
md=f"""# Day 3 Analytics v1 — {data['as_of']}

Hero-clean only (Onion Green / unit-suspect excluded). Coverage stated beside every figure.

- Onion median modal: Rs {data['onion']['median_modal']:,.0f}/quintal across {len(onion)} markets. Best {onion[0]['market_name']} Rs {onion[0]['modal_price']:,.0f}; worst {onion[-1]['market_name']} Rs {onion[-1]['modal_price']:,.0f}; spread Rs {data['onion']['spread_best_worst']:,.0f}.
- Pune internal onion spread: Rs {data['pune_onion_spread']['spread']:,.0f} ({', '.join(r['market_name']+' Rs '+format(r['modal_price'],',.0f') for r in pune)}).
- Tomato median modal: Rs {data['tomato']['median_modal']:,.0f}/quintal across {len(tomato)} markets.
- Soybean: 0 rows — recheck 22 Dec evening pull.
- Focus mandi coverage: {len(reported)}/{len(focus_all)} reported ({', '.join(reported) or 'none'}); missing {', '.join(data['focus_coverage']['missing'])}.
- Momentum/volatility: needs more pulls ({len(dates)} pull day so far) — no trend claimed.
"""
(root/'docs/day3_analytics.md').write_text(md)
print(md)
