"""Platform figures in kopecks, excluding demo events."""
def overview(db):
    sales=dict(db.execute("""SELECT count(*) AS sold,coalesce(sum(s.gross),0) AS gross,
     coalesce(sum(CASE WHEN s.status='refunded' THEN coalesce(p.rub*100,s.gross) ELSE 0 END),0) AS returned,
     sum(s.status='refunded') AS refunds,
     coalesce(sum(CASE WHEN s.status='paid' AND s.refund!=1 THEN s.fee ELSE 0 END),0) AS fees,
     coalesce(sum(CASE WHEN s.status='paid' AND s.refund=1 THEN s.gross ELSE 0 END),0) AS disputed
     FROM settlement_sales s LEFT JOIN partial_returns p ON s.id=p.sale""").fetchone())
    sales['subscriptions']=db.execute("SELECT coalesce(sum(amount),0)*100 FROM orders WHERE event IS NULL AND status='paid'").fetchone()[0]
    sales['cities']=[dict(x) for x in db.execute("""SELECT coalesce(nullif(trim(city),''),'Не указан') city,count(*) n
      FROM users WHERE email IS NOT NULL AND NOT blocked AND NOT admin GROUP BY 1 ORDER BY 2 DESC,1""")]
    sales['risks']=[dict(x) for x in db.execute("""SELECT e.id,e.title,e.price,u.trusted,
      (SELECT count(*) FROM reports WHERE event=e.id AND NOT closed) complaints,
      (SELECT count(*) FROM orders WHERE event=e.id AND refund=1) disputes
      FROM events e JOIN users u ON e.owner=u.id WHERE NOT e.demo AND e.status IN ('approved','pending','scheduled')
      AND (complaints>0 OR disputes>0 OR (e.price>0 AND NOT u.trusted) OR e.price>=20000)
      ORDER BY complaints DESC,disputes DESC,e.date DESC""")]
    return sales
