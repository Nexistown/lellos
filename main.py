import os
import time
from collections import defaultdict
from contextlib import asynccontextmanager

from datalayer import Connection
from fastapi import FastAPI, Depends, APIRouter, Request, Form
from fastapi.responses import RedirectResponse, JSONResponse
from starlette.middleware.sessions import SessionMiddleware
from starlette.staticfiles import StaticFiles

from source.support.logger import Logger

Logger.setup()

_log = Logger.get(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    _log.info("iniciando pool de conexao com o banco...")
    await Connection.driver()
    _log.info("pool iniciado")
    yield
    _log.info("encerrando pool de conexao...")
    driver = await Connection.driver()
    await driver.disconnect()
    _log.info("pool encerrado")

from source.app.admin.banners import BannersAdmin
from source.app.admin.delivery_zones import DeliveryZones
from source.app.admin.login import Login
from source.app.admin.business_hours import BusinessHours
from source.app.admin.categories import Categories
from source.app.admin.dashboard import Dashboard
from source.app.admin.orders import Orders
from source.app.admin.pizza_edges import PizzaEdges, ProductEdges
from source.app.admin.pizza_sizes import PizzaSizes
from source.app.admin.products import ProductsAdmin
from source.app.admin.report import Report
from source.app.admin.settings import Settings
from source.app.admin.summary import SummaryController
from source.app.banners import BannersPublic
from source.app.delivery_zones import DeliveryZonesPublic
from source.app.neighborhoods import NeighborhoodsPublic
from source.app.health import Health
from source.app.products import Products
from source.app.web import Web
from source.app.webhook import Webhook
from source.boot.config import CONF_SESSION_SECRET_KEY
from source.core.middlewares import auth_middleware
from source.core.security import SecurityHeadersMiddleware, verify_csrf

app = FastAPI(lifespan=lifespan)

_login_attempts: defaultdict = defaultdict(list)

app.add_middleware(SecurityHeadersMiddleware)
# HTTPS redirect handled at proxy level (Fly.io force_https / Caddy) — not in-app
app.add_middleware(SessionMiddleware, secret_key=CONF_SESSION_SECRET_KEY)

app.mount("/shared/assets", StaticFiles(directory="shared/assets"), name="shared.assets")
app.mount("/storage/images", StaticFiles(directory="storage/images"), name="storage.images")
app.mount("/web/assets", StaticFiles(directory="themes/web/assets"), name="web.assets")
app.mount("/admin/assets", StaticFiles(directory="themes/admin/assets"), name="admin.assets")

# --- INFRA ---
app.add_api_route("/healthz", Health.check, methods=["GET"])

# --- WEB ---
web = Web()
app.add_api_route("/", web.index, methods=["GET"])
app.add_api_route("/pedido/confirmado", web.confirm, methods=["GET"])
app.add_api_route("/checkout", web.checkout, methods=["POST"], status_code=201)

# --- API ---
products = Products()
app.add_api_route("/api/products", products.index, methods=["GET"])

delivery_zones_public = DeliveryZonesPublic()
app.add_api_route("/api/delivery-zones", delivery_zones_public.index, methods=["GET"])

neighborhoods_public = NeighborhoodsPublic()
app.add_api_route("/api/neighborhoods", neighborhoods_public.index, methods=["GET"])

banners_public = BannersPublic()
app.add_api_route("/api/banners", banners_public.index, methods=["GET"])

# --- WEBHOOK ---
webhook = Webhook()
app.add_api_route("/webhook/mercadopago", webhook.mercadopago, methods=["POST"])

# --- ADMIN ---
login = Login()
dashboard = Dashboard()
summary = SummaryController()
orders = Orders()
admin_products = ProductsAdmin()
reports = Report()
settings = Settings()
business_hours = BusinessHours()
admin_categories = Categories()
admin_pizza_sizes = PizzaSizes()
admin_pizza_edges = PizzaEdges()
admin_product_edges = ProductEdges()
admin_delivery_zones = DeliveryZones()
admin_banners = BannersAdmin()

async def _admin_login_post(
    request: Request,
    email: str = Form(...),
    password: str = Form(...),
    csrf_token: str = Form(""),
):
    if os.getenv("APP_ENV") != "test":
        ip = (request.headers.get("x-forwarded-for", "") or "").split(",")[0].strip() or (
            request.client.host if request.client else "unknown"
        )
        now = time.monotonic()
        attempts = [t for t in _login_attempts[ip] if now - t < 60]
        if len(attempts) >= 5:
            return JSONResponse({"detail": "Muitas tentativas. Tente novamente em 1 minuto."}, status_code=429)
        _login_attempts[ip] = attempts + [now]
    return await login.login(request, email, password, csrf_token)


app.add_api_route("/admin/login", login.show, methods=["GET"])
app.add_api_route("/admin/login", _admin_login_post, methods=["POST"])
app.add_api_route(
    "/admin/logout",
    login.logout,
    methods=["POST"],
    dependencies=[Depends(verify_csrf)],
)

admin_router = APIRouter(dependencies=[Depends(auth_middleware), Depends(verify_csrf)])

admin_router.add_api_route("/", dashboard.index, methods=["GET"])
admin_router.add_api_route("/api/summary", summary.index, methods=["GET"])
admin_router.add_api_route("/api/change-password", login.change_password, methods=["POST"])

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

admin_router.add_api_route("/api/pizza-sizes", admin_pizza_sizes.index, methods=["GET"])
admin_router.add_api_route("/api/pizza-sizes", admin_pizza_sizes.store, methods=["POST"], status_code=201)
admin_router.add_api_route("/api/pizza-sizes/{id}", admin_pizza_sizes.update, methods=["PATCH"])
admin_router.add_api_route("/api/pizza-sizes/{id}", admin_pizza_sizes.destroy, methods=["DELETE"], status_code=204)

admin_router.add_api_route("/api/pizza-edges", admin_pizza_edges.index, methods=["GET"])
admin_router.add_api_route("/api/pizza-edges", admin_pizza_edges.store, methods=["POST"], status_code=201)
admin_router.add_api_route("/api/pizza-edges/{id}", admin_pizza_edges.update, methods=["PATCH"])
admin_router.add_api_route("/api/pizza-edges/{id}", admin_pizza_edges.destroy, methods=["DELETE"], status_code=204)

admin_router.add_api_route("/api/products/{id}/edges", admin_product_edges.index, methods=["GET"])
admin_router.add_api_route("/api/products/{id}/edges", admin_product_edges.replace, methods=["PUT"])

admin_router.add_api_route("/api/delivery-zones", admin_delivery_zones.index, methods=["GET"])
admin_router.add_api_route("/api/delivery-zones", admin_delivery_zones.store, methods=["POST"], status_code=201)
admin_router.add_api_route("/api/delivery-zones/{id}", admin_delivery_zones.update, methods=["PATCH"])
admin_router.add_api_route("/api/delivery-zones/{id}", admin_delivery_zones.destroy, methods=["DELETE"], status_code=204)

admin_router.add_api_route("/api/banners", admin_banners.index, methods=["GET"])
admin_router.add_api_route("/api/banners", admin_banners.create, methods=["POST"], status_code=201)
admin_router.add_api_route("/api/banners/{id}", admin_banners.update, methods=["PATCH"])
admin_router.add_api_route("/api/banners/{id}", admin_banners.delete, methods=["DELETE"], status_code=204)
admin_router.add_api_route("/api/banners/{id}/image", admin_banners.image, methods=["POST"])

app.include_router(admin_router, prefix="/admin")
