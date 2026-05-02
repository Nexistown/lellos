from datalayer import DataLayer


class Order(DataLayer):
    def __init__(self) -> None:
        super().__init__("orders", ["customer_id", "subtotal", "total"])

    async def fetch_today_summary(self):
        return await self.find("DATE(created_at) = CURDATE()").columns("""
            COUNT(*) AS orders_count,
            COALESCE(SUM(CASE WHEN status = 'cancelado' THEN 0 ELSE total END), 0) AS revenue,
            SUM(CASE WHEN status IN ('aguardando','preparo') THEN 1 ELSE 0 END) AS pending,
            SUM(CASE WHEN status = 'entrega' THEN 1 ELSE 0 END) AS in_delivery,
            SUM(CASE WHEN status = 'entregue' THEN 1 ELSE 0 END) AS delivered,
            SUM(CASE WHEN status = 'cancelado' THEN 1 ELSE 0 END) AS cancelled
        """).fetch()

    async def fetch_month_summary(self):
        return await self.find("created_at >= DATE_FORMAT(CURDATE(), '%%Y-%%m-01')").columns("""
            COUNT(*) AS orders_count,
            COALESCE(SUM(CASE WHEN status = 'cancelado' THEN 0 ELSE total END), 0) AS revenue
        """).fetch()

    async def fetch_week_summary(self):
        return await self.find("created_at >= DATE_SUB(CURDATE(), INTERVAL 6 DAY)").columns("""
            DATE(created_at) AS d,
            ((WEEKDAY(created_at)) ) AS weekday_idx,
            COALESCE(SUM(CASE WHEN status='cancelado' THEN 0 ELSE total END),0) AS revenue,
            COUNT(*) AS orders
        """).group("DATE(created_at), WEEKDAY(created_at)").order("d ASC").fetch(True)
