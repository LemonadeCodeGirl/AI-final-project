from flask import Flask, render_template
from flasgger import Swagger, LazyJSONEncoder
from .config import configure_app
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent.parent
TEMPLATES_DIR = BASE_DIR / "templates"
STATIC_DIR = BASE_DIR / "static"


def create_app():
    app = Flask(
        __name__,
        template_folder=str(TEMPLATES_DIR),
        static_folder=str(STATIC_DIR),
        static_url_path="/static",
    )

    configure_app(app)
    app.json_encoder = LazyJSONEncoder
    swagger_template = {
        "swagger": "2.0",
        "info": {
            "title": "BuildBot API",
            "description": "Endpoints for uploads.",
            "version": "0.1.0",
        },
        "basePath": "/",
        "schemes": ["http", "https"],
        "consumes": ["application/json", "multipart/form-data"],
        "produces": ["application/json"],
    }
    swagger_config = {
        "headers": [],
        "specs": [
            {
                "endpoint": "apispec_1",
                "route": "/apispec_1.json",
                "rule_filter": lambda rule: True,
                "model_filter": lambda tag: True,
            }
        ],
        "static_url_path": "/flasgger_static",
        "swagger_ui": True,
        "specs_route": "/docs/",
    }

    Swagger(app, template=swagger_template, config=swagger_config)

    from .routes.uploads import bp as uploads_bp

    app.register_blueprint(uploads_bp)

    @app.get("/")
    def index():
        return render_template("index.html")

    @app.get("/healthz")
    def healthz():
        return {"ok": True}

    return app
