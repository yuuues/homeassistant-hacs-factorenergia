"""Constants for the Factor Energia integration."""

DOMAIN = "factorenergia"
PLATFORMS: list[str] = ["sensor"]

CONF_MARCA = "marca"
CONF_RECAPTCHA_TOKEN = "recaptcha_token"
CONF_UPDATE_INTERVAL = "update_interval"

DEFAULT_BRAND = "FCT"
DEFAULT_UPDATE_INTERVAL = 3600  # seconds

INVOICE_SERVICE = "download_invoice"