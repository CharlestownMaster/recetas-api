# RecetasAPI

API REST desacoplada construida con **FastAPI** y **MySQL** (SQL directo, sin ORM) para gestionar recetas, categorías, unidades e importación masiva desde Excel, pensada para múltiples clientes (Web Django, scripts CLI y Bot de Telegram).

## Características principales

- **Autenticación JWT stateless**: tokens de acceso con TTL de 60 minutos (`Authorization: Bearer <token>`).
- **Rutas públicas de consulta**: listado, búsqueda, detalle de receta, categorías, ingredientes y unidades.
- **Rutas protegidas**: creación, edición y borrado de recetas (`POST /recipes/`, `PUT /recipes/{id}`, `DELETE /recipes/{id}`) e importación Excel (`POST /recipes/import-excel`).
- **Verificación de sesión**: `GET /users/me/` para validar identidad y vigencia del token desde los clientes.
- **Importación Excel**: recepción `multipart/form-data` en `POST /recipes/import-excel` con reporte de totales, importadas, avisos y errores.

## Estructura sugerida

```text
RecetasAPI/
├── app/
│   ├── main.py
│   ├── core/          # configuración, seguridad JWT
│   ├── db/            # conexión MySQL y consultas SQL
│   ├── routers/       # users, recipes, categories, units
│   └── schemas/       # modelos Pydantic
├── requirements.txt
└── .env.example