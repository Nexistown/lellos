from fastapi import FastAPI
from starlette.staticfiles import StaticFiles

from source.app.admin.auth import AuthController
from source.app.admin.business_hour import BusinessHourController
from source.app.admin.dashboard import DashboardController
from source.app.admin.order import OrderController
from source.app.admin.product import ProductController as AdminProductController
from source.app.admin.report import ReportController
from source.app.admin.setting import SettingController
from source.app.admin.summary import SummaryController
from source.app.menu import MenuController
from source.app.product import ProductController
from source.app.web import Web
from source.app.webhook import WebhookController

app = FastAPI()

app.mount("/shared/assets", StaticFiles(directory="shared/assets"), name="shared.assets")
app.mount("/web/assets", StaticFiles(directory="themes/web/assets"), name="web.assets")
app.mount("/admin/assets", StaticFiles(directory="themes/admin/assets"), name="admin.assets")

# --- WEB ---
web = Web()
app.add_api_route("/", web.index, methods=["GET"])
app.add_api_route("/pedido/confirmado", web.confirm, methods=["GET"])
app.add_api_route("/checkout", web.checkout, methods=["POST"], status_code=201)

# --- API ---
menu = MenuController()
products = ProductController()
app.add_api_route("/api/menu", menu.index, methods=["GET"])
app.add_api_route("/api/products", products.index, methods=["GET"])

# --- WEBHOOK ---
webhook = WebhookController()
app.add_api_route("/webhook/mercadopago", webhook.mercadopago, methods=["POST"])

# --- ADMIN ---
auth = AuthController()
dashboard = DashboardController()
summary = SummaryController()
orders = OrderController()
admin_products = AdminProductController()
reports = ReportController()
settings = SettingController()
business_hours = BusinessHourController()

app.add_api_route("/admin/login", auth.show, methods=["GET"])
app.add_api_route("/admin/login", auth.login, methods=["POST"])
app.add_api_route("/admin/logout", auth.logout, methods=["POST"])

app.add_api_route("/admin", dashboard.index, methods=["GET"])
app.add_api_route("/admin/api/summary", summary.index, methods=["GET"])

app.add_api_route("/admin/api/orders", orders.index, methods=["GET"])
app.add_api_route("/admin/api/orders/{id}", orders.show, methods=["GET"])
app.add_api_route("/admin/api/orders/{id}", orders.update, methods=["PATCH"])

app.add_api_route("/admin/api/products", admin_products.index, methods=["GET"])
app.add_api_route("/admin/api/products", admin_products.store, methods=["POST"], status_code=201)
app.add_api_route("/admin/api/products/{id}", admin_products.update, methods=["PATCH"])
app.add_api_route("/admin/api/products/{id}", admin_products.destroy, methods=["DELETE"], status_code=204)
app.add_api_route("/admin/api/products/{id}/image", admin_products.image, methods=["POST"])

app.add_api_route("/admin/api/reports/weekly", reports.weekly, methods=["GET"])
app.add_api_route("/admin/api/reports/categories", reports.categories, methods=["GET"])
app.add_api_route("/admin/api/reports/top", reports.top, methods=["GET"])

app.add_api_route("/admin/api/settings", settings.show, methods=["GET"])
app.add_api_route("/admin/api/settings", settings.update, methods=["PATCH"])

app.add_api_route("/admin/api/business-hours", business_hours.index, methods=["GET"])
app.add_api_route("/admin/api/business-hours", business_hours.update, methods=["PUT"])
