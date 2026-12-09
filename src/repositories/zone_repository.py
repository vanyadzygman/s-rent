from sqlalchemy import text

ZONE_REVENUE = text("""
select
  z.address,
  to_char(r.start_time,'YYYY-MM') as month,
  count(*) as rides,
  sum(p.amount) as revenue
from payments p
join rentals r on r.rental_id = p.rental_id
join parking_zones z on z.parking_zone_id = r.start_zone_id
where p.payment_type = 'rental_charge'
group by z.address,month
having sum(p.amount) >= :min_revenue
order by month,revenue desc
""")


def zone_revenue(conn, min_revenue):
    return conn.execute(ZONE_REVENUE, {"min_revenue": min_revenue}).mappings().all()
