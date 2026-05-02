import os

# --- UPLOAD ---
CONF_UPLOAD_DIR = "storage"
CONF_UPLOAD_IMAGE_DIR = "images"
CONF_IMAGE_SIZE = 1600
CONF_IMAGE_QUALITY = {"jpg": 75, "png": 5}

# --- VIEW ---
CONF_VIEW_PATH = "themes"

# --- SESSION ---
CONF_SESSION_SECRET_KEY = os.getenv("SESSION_SECRET_KEY", "session_secret_key")
CONF_SESSION_COOKIE = "admin_session"
CONF_SESSION_MAX_AGE = 60 * 60 * 8  # 8h

# --- PASSWORD ---
CONF_PASSWD_ROUNDS = 12

# Paletas de cores fallback para placeholders de imagem dos produtos.
IMAGE_PALETTES: dict[str, dict[str, str]] = {
    "esfiha-carne":        {"bg": "#8B4513", "fg": "#D2691E", "label": "Esfiha de Carne"},
    "esfiha-frango":       {"bg": "#B8860B", "fg": "#FFD700", "label": "Esfiha de Frango"},
    "esfiha-queijo":       {"bg": "#DAA520", "fg": "#FFF8DC", "label": "Esfiha de Queijo"},
    "esfiha-calabresa":    {"bg": "#8B0000", "fg": "#DC143C", "label": "Esfiha de Calabresa"},
    "esfiha-atum":         {"bg": "#4682B4", "fg": "#87CEEB", "label": "Esfiha de Atum"},
    "esfiha-palmito":      {"bg": "#228B22", "fg": "#90EE90", "label": "Esfiha de Palmito"},
    "esfiha-bacon":        {"bg": "#A0522D", "fg": "#CD853F", "label": "Esfiha de Bacon"},
    "esfiha-ricota":       {"bg": "#708090", "fg": "#B0C4DE", "label": "Esfiha de Ricota"},
    "esfiha-doce":         {"bg": "#6B3A2A", "fg": "#D2691E", "label": "Esfiha Doce"},
    "pizza-margherita":    {"bg": "#C8151B", "fg": "#FF6B6B", "label": "Pizza Margherita"},
    "pizza-calabresa":     {"bg": "#8B0000", "fg": "#C8151B", "label": "Pizza Calabresa"},
    "pizza-frango":        {"bg": "#B8860B", "fg": "#FFD700", "label": "Pizza de Frango"},
    "pizza-portuguesa":    {"bg": "#9B2335", "fg": "#D4596A", "label": "Pizza Portuguesa"},
    "pizza-queijos":       {"bg": "#DAA520", "fg": "#FFE066", "label": "Pizza 4 Queijos"},
    "pizza-pepperoni":     {"bg": "#A0200F", "fg": "#D4451C", "label": "Pizza Pepperoni"},
    "pizza-brocolis":      {"bg": "#2D6A2D", "fg": "#5EAD5E", "label": "Pizza Brócolis"},
    "pizza-atum":          {"bg": "#1B5E8A", "fg": "#4A9ECC", "label": "Pizza de Atum"},
    "pizza-veggie":        {"bg": "#4A7C59", "fg": "#7EBC8A", "label": "Pizza Veggie"},
    "pizza-doce":          {"bg": "#7B3F6E", "fg": "#C47DB5", "label": "Pizza Doce"},
    "combo-familia":       {"bg": "#C8151B", "fg": "#E85D60", "label": "Combo Família"},
    "combo-casal":         {"bg": "#E67E22", "fg": "#F5A623", "label": "Combo Casal"},
    "combo-esfihas":       {"bg": "#8B4513", "fg": "#CD853F", "label": "Combo Esfihas"},
    "combo-doce":          {"bg": "#7B3F6E", "fg": "#C47DB5", "label": "Combo Doce"},
    "bebida-refrigerante": {"bg": "#C8151B", "fg": "#E85D60", "label": "Refrigerante"},
    "bebida-suco":         {"bg": "#E67E22", "fg": "#F5A623", "label": "Suco"},
    "bebida-agua":         {"bg": "#1B5E8A", "fg": "#4A9ECC", "label": "Água"},
    "bebida-cerveja":      {"bg": "#5C4A00", "fg": "#B8860B", "label": "Cerveja"},
}
