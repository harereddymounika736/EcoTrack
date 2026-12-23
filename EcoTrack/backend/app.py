"""EcoTrack Flask API entry point."""

import logging
from flask import Flask, jsonify
from flask_cors import CORS

from config import Config
from routes.ai_routes import ai_bp
from routes.analytics_routes import analytics_bp
from routes.auth_routes import auth_bp
from routes.budget_routes import budget_bp
from routes.emission_routes import emissions_bp
from services import ai_recommendations, carbon_interface
from services.database import db_manager

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)


def create_app():
    """Application factory configuring CORS, routes, and JSON error handlers."""
    app = Flask(__name__)
    app.config["JSON_SORT_KEYS"] = False
    logging.getLogger(__name__).info(
        "EcoTrack API starting (database=%s, auth=%s, groq_configured=%s, groq_model=%s)",
        db_manager.mode,
        db_manager.auth_mode,
        ai_recommendations.is_configured(),
        Config.GROQ_MODEL if ai_recommendations.is_configured() else None,
    )

    CORS(
        app,
        resources={r"/api/*": {"origins": Config.CORS_ORIGINS}},
        supports_credentials=True,
    )

    # Register REST API blueprints
    app.register_blueprint(auth_bp)
    app.register_blueprint(emissions_bp)
    app.register_blueprint(budget_bp)
    app.register_blueprint(analytics_bp)
    app.register_blueprint(ai_bp)

    @app.route("/api/health", methods=["GET"])
    def health_check():
        """Return API health and integration status (never exposes secret keys)."""
        return jsonify({
            "status": "ok",
            "service": "EcoTrack API",
            "database": db_manager.get_status(),
            "integrations": {
                "groq_ai_configured": ai_recommendations.is_configured(),
                "carbon_interface_configured": carbon_interface.is_configured(),
                "groq_model": Config.GROQ_MODEL if ai_recommendations.is_configured() else None,
            },
        }), 200

    @app.errorhandler(404)
    def handle_not_found(_err):
        return jsonify({"error": "The requested API endpoint does not exist."}), 404

    @app.errorhandler(405)
    def handle_method_not_allowed(_err):
        return jsonify({"error": "HTTP method not allowed for this endpoint."}), 405

    @app.errorhandler(500)
    def handle_server_error(_err):
        return jsonify({"error": "An unexpected server error occurred."}), 500

    return app


app = create_app()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=Config.PORT, debug=Config.DEBUG)
