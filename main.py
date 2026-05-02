from fastapi import FastAPI, Depends, APIRouter
from starlette.middleware.sessions import SessionMiddleware
from starlette.staticfiles import StaticFiles

from source.app.admin.auth import Auth
from source.app.admin.business_hour import BusinessHour
from source.app.admin.categories import Categories
from source.app.admin.dashboard import Dashboard
from source.app.admin.orders import Orders
from source.app.admin.products import Products as AdminProductController
from source.app.admin.report import Report
from source.app.admin.settings import Settings
from source.app.admin.summary import SummaryController
from source.app.product import Product
from source.app.web import Web
from source.app.webhook import Webhook
from source.boot.config import CONF_SESSION_SECRET_KEY
from source.core.middlewares import auth_middleware

app = FastAPI()

app.add_middleware(SessionMiddleware, secret_key=CONF_SESSION_SECRET_KEY)

app.mount("/shared/assets", StaticFiles(directory="shared/assets"), name="shared.assets")
app.mount("/storage/images", StaticFiles(directory="storage/images"), name="storage.images")
app.mount("/web/assets", StaticFiles(directory="themes/web/assets"), name="web.assets")
app.mount("/admin/assets", StaticFiles(directory="themes/admin/assets"), name="admin.assets")

# --- WEB ---
web = Web()
app.add_api_route("/", web.index, methods=["GET"])
app.add_api_route("/pedido/confirmado", web.confirm, methods=["GET"])
app.add_api_route("/checkout", web.checkout, methods=["POST"], status_code=201)

# --- API ---
products = Product()
app.add_api_route("/api/products", products.index, methods=["GET"])

# --- WEBHOOK ---
webhook = Webhook()
app.add_api_route("/webhook/mercadopago", webhook.mercadopago, methods=["POST"])

# --- ADMIN ---
auth = Auth()
dashboard = Dashboard()
summary = SummaryController()
orders = Orders()
admin_products = AdminProductController()
reports = Report()
settings = Settings()
business_hours = BusinessHour()
admin_categories = Categories()

app.add_api_route("/admin/login", auth.show, methods=["GET"])
app.add_api_route("/admin/login", auth.login, methods=["POST"])
app.add_api_route("/admin/logout", auth.logout, methods=["POST"])

admin_router = APIRouter(dependencies=[Depends(auth_middleware)])

admin_router.add_api_route("/", dashboard.index, methods=["GET"])
admin_router.add_api_route("/api/summary", summary.index, methods=["GET"])

admin_router.add_api_route("/api/orders", orders.index, methods=["GET"])
admin_router.add_api_route("/api/orders/{id}", orders.show, methods=["GET"])
admin_router.add_api_route("/api/orders/{id}", orders.update, methods=["PATCH"])

admin_router.add_api_route("/api/products", admin_products.index, methods=["GET"])
admin_router.add_api_route("/api/products", admin_products.store, methods=["POST"], status_code=201)
admin_router.add_api_route("/api/products/{id}", admin_products.update, methods=["PATCH"])
admin_router.add_api_route("/api/products/{id}", admin_products.destroy, methods=["DELETE"], status_code=204)
admin_router.add_api_route("/api/products/{id}/image", admin_products.image, methods=["POST"])

admin_router.add_api_route("/api/reports/weekly", reports.weekly, methods=["GET"])
admin_router.add_api_route("/api/reports/categories", reports.categories, methods=["GET"])
admin_router.add_api_route("/api/reports/top", reports.top, methods=["GET"])

admin_router.add_api_route("/api/settings", settings.show, methods=["GET"])
admin_router.add_api_route("/api/settings", settings.update, methods=["PATCH"])

admin_router.add_api_route("/api/business-hours", business_hours.index, methods=["GET"])
admin_router.add_api_route("/api/business-hours", business_hours.update, methods=["PUT"])

admin_router.add_api_route("/api/categories", admin_categories.index, methods=["GET"])

app.include_router(admin_router, prefix="/admin")
