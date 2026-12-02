from fastapi import APIRouter, HTTPException, Response, status
from fastapi.responses import HTMLResponse
from sqlalchemy import select


def create_system_router(
    *,
    engine,
    redis_client,
    auth_rate_limit_require_redis: bool,
    mfa_rate_limit_require_redis: bool,
) -> APIRouter:
    router = APIRouter()

    @router.get("/docs", include_in_schema=False)
    async def swagger_ui():
        """Serve Swagger UI without inline script execution."""
        return HTMLResponse(
            content="""<!doctype html>
    <html lang="en">
    <head>
        <meta charset="utf-8">
        <meta name="viewport" content="width=device-width, initial-scale=1">
        <title>Enterprise Control Center API - Swagger UI</title>
        <link rel="stylesheet" href="/swagger-ui/swagger-ui.css">
        <link rel="icon" type="image/png" href="/swagger-ui/favicon-32x32.png">
    </head>
    <body>
        <div id="swagger-ui"></div>
        <script src="/swagger-ui/swagger-ui-bundle.js" defer></script>
        <script src="/docs/swagger-initializer.js" defer></script>
    </body>
    </html>""",
            media_type="text/html",
        )
    
    
    @router.get("/docs/swagger-initializer.js", include_in_schema=False)
    async def swagger_ui_initializer():
        """Serve the Swagger UI bootstrap as a same-origin external script."""
        return Response(
            content="""window.addEventListener("DOMContentLoaded", () => {
        window.ui = SwaggerUIBundle({
            url: "/openapi.json",
            dom_id: "#swagger-ui",
            deepLinking: true,
            presets: [
                SwaggerUIBundle.presets.apis,
                SwaggerUIBundle.SwaggerUIStandalonePreset,
            ],
            plugins: [SwaggerUIBundle.plugins.DownloadUrl],
            layout: "StandaloneLayout",
        });
    });
    """,
            media_type="application/javascript",
        )

    return router
