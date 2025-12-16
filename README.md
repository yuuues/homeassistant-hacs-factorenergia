# Factor Energia Home Assistant Integration (Custom Component)

Integración personalizada para Home Assistant/HACS que permite:

- Autenticarse en `https://customerservices.factorenergia.com` usando usuario, contraseña, marca (por defecto `FCT`) y **token de reCAPTCHA opcional** (proporcionado por el usuario).
- Obtener el listado de CUPS asociados a la cuenta.
- Obtener y contar facturas por CUPS.
- Descargar facturas individuales (PDF) mediante servicio administrativo.

## Instalación rápida

1. Copia la carpeta `custom_components/factorenergia` dentro de tu instalación de Home Assistant (`config/custom_components`).
2. Reinicia Home Assistant.
3. Añade la integración desde *Ajustes > Dispositivos y servicios* y busca “Factor Energia”.

## Configuración

Campos solicitados en el flujo de configuración:

- `username`: email de acceso.
- `password`: contraseña.
- `marca`: opcional, por defecto `FCT`.
- `recaptcha_token`: opcional. Si el login requiere resolver reCAPTCHA, pega aquí el token generado externamente.
- `verify_ssl`: verificar certificados TLS (recomendado dejar en `true`).
- `update_interval`: intervalo de actualización en segundos (por defecto 3600).

## Entidades

- Sensor por cada CUPS: `invoice_count` — número de facturas disponibles según la última actualización.

## Servicios

- `factorenergia.download_invoice` (solo administradores):
  - `entry_id`: ID de la configuración (opcional; por defecto la actual).
  - `pdf_name`: nombre del PDF (campo `PDF` devuelto por la API). Se guarda en `config/www/factorenergia/<pdf_name>`.

## Notas sobre reCAPTCHA

La API requiere un token `recaptcha_token` para iniciar sesión. Esta integración permite que el usuario lo introduzca manualmente. No se implementa bypass automático.

## Limitaciones / Pendientes

- No se incluye UI para mostrar/descargar PDF; se guarda en `www` para ser servido por el frontend de HA.
- Solo sensor de conteo de facturas; se pueden ampliar entidades (importe último, estado, etc.).
- No hay pruebas automatizadas en este esqueleto inicial.

## Desarrollo

Estructura principal:

- `custom_components/factorenergia/api.py`: cliente asíncrono (login, CUPS, facturas, descarga de PDF).
- `custom_components/factorenergia/__init__.py`: setup, coordinador de datos, servicio de descarga.
- `custom_components/factorenergia/config_flow.py`: flujo de configuración.
- `custom_components/factorenergia/sensor.py`: sensores de conteo.
- `custom_components/factorenergia/services.yaml`: esquema de servicios.
- `custom_components/factorenergia/translations/en.json`: traducciones mínimas.
