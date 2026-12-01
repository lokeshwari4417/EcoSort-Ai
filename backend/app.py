"""Flask application for EcoSort AI Waste Classification & Smart Disposal."""
from flask import Flask, jsonify, request, send_from_directory
from flask_cors import CORS

from backend.config import (
    ALLOWED_ORIGINS,
    DATASET_REPORT_PATH,
    DEBUG,
    EVALUATION_REPORT_PATH,
    FRONTEND_DIR,
    HOST,
    IS_SERVERLESS,
    MAX_UPLOAD_BYTES,
    MODEL_METADATA_PATH,
    PORT,
    REPORTS_DIR,
    TARGET_CLASSES,
)
from backend.services.disposal_guide import (
    get_all_disposal_guides,
    get_disposal_guide_for_category,
)
from backend.services.image_validator import ImageValidationError, validate_uploaded_image
from backend.services.prediction import prediction_service
from backend.utils.helpers import get_logger, read_json

logger = get_logger(__name__)


def create_app() -> Flask:
    """Create and configure the Flask application."""
    app = Flask(
        __name__,
        static_folder=str(FRONTEND_DIR),
        static_url_path="",
    )
    app.config["MAX_CONTENT_LENGTH"] = MAX_UPLOAD_BYTES + 65536
    CORS(
        app,
        resources={
            r"/api/*": {
                "origins": ALLOWED_ORIGINS,
                "methods": ["GET", "POST", "OPTIONS"],
                "allow_headers": ["Content-Type"],
            }
        },
    )

    # Pre-load trained model locally; lazy-load on first prediction in serverless
    if not IS_SERVERLESS and prediction_service.is_model_available():
        try:
            prediction_service.load_model()
        except Exception as exc:
            logger.error("Failed to preload model at startup: %s", exc)

    # ------------------------------------------------------------------
    # Frontend Static Routes
    # ------------------------------------------------------------------
    @app.route("/")
    def index():
        return send_from_directory(FRONTEND_DIR, "index.html")

    @app.route("/<path:path>", methods=["GET", "POST", "PUT", "DELETE", "PATCH"])
    def static_proxy(path: str):
        if path.startswith("api/"):
            return jsonify({"error": "API endpoint not found."}), 404
        target = FRONTEND_DIR / path
        if target.is_file():
            return send_from_directory(FRONTEND_DIR, path)
        return send_from_directory(FRONTEND_DIR, "index.html")

    # ------------------------------------------------------------------
    # Health & Model Status
    # ------------------------------------------------------------------
    @app.route("/api/health", methods=["GET"])
    def health():
        return jsonify(
            {
                "status": "ok",
                "service": "EcoSort AI Backend",
                "model_available": prediction_service.is_model_available(),
                "model_loaded": prediction_service.is_model_loaded(),
            }
        )

    @app.route("/api/model/status", methods=["GET"])
    def model_status():
        return jsonify(prediction_service.get_model_status())

    @app.route("/api/model/classes", methods=["GET"])
    def model_classes():
        status = prediction_service.get_model_status()
        return jsonify(
            {
                "classes": status.get("classes", TARGET_CLASSES),
                "num_classes": status.get("num_classes", len(TARGET_CLASSES)),
            }
        )

    @app.route("/api/model/metrics", methods=["GET"])
    def model_metrics():
        metadata = read_json(MODEL_METADATA_PATH)
        eval_report = read_json(EVALUATION_REPORT_PATH)
        dataset_report = read_json(DATASET_REPORT_PATH)

        if not metadata and not eval_report:
            return (
                jsonify(
                    {
                        "available": False,
                        "message": "No model evaluation metrics found. Train the model first.",
                    }
                ),
                404,
            )

        return jsonify(
            {
                "available": True,
                "model_name": metadata.get("model_name", "EcoSort AI MobileNetV2"),
                "architecture": metadata.get("architecture", "MobileNetV2"),
                "version": metadata.get("version", "1.0.0"),
                "trained_at": metadata.get("trained_at"),
                "classes": metadata.get("classes", TARGET_CLASSES),
                "hyperparameters": metadata.get("hyperparameters", {}),
                "dataset": metadata.get("dataset", dataset_report or {}),
                "evaluation": eval_report or metadata.get("evaluation", {}),
                "training_history": metadata.get("training_history", {}),
                "charts": {
                    "confusion_matrix_url": "/api/reports/confusion_matrix.png"
                    if (REPORTS_DIR / "confusion_matrix.png").exists()
                    else None,
                    "training_history_url": "/api/reports/training_history.png"
                    if (REPORTS_DIR / "training_history.png").exists()
                    else None,
                },
            }
        )

    @app.route("/api/reports/<path:filename>", methods=["GET"])
    def get_report_asset(filename: str):
        allowed_files = {"confusion_matrix.png", "training_history.png"}
        if filename not in allowed_files or not (REPORTS_DIR / filename).exists():
            return jsonify({"error": "Report artifact not found."}), 404
        return send_from_directory(REPORTS_DIR, filename)

    # ------------------------------------------------------------------
    # Prediction Endpoint (No permanent image storage)
    # ------------------------------------------------------------------
    @app.route("/api/predict", methods=["POST"])
    def predict():
        if "image" not in request.files:
            return (
                jsonify(
                    {
                        "error": "No image file provided. Send multipart/form-data with field 'image'."
                    }
                ),
                400,
            )

        file = request.files["image"]
        raw_bytes = file.read()

        try:
            pil_image, img_info = validate_uploaded_image(file.filename or "", raw_bytes)
        except ImageValidationError as exc:
            return jsonify({"error": str(exc)}), 400

        try:
            result = prediction_service.predict(pil_image)
        except FileNotFoundError as exc:
            return jsonify({"error": str(exc)}), 503
        except Exception as exc:
            logger.exception("Prediction failed: %s", exc)
            return jsonify({"error": "Internal error during classification."}), 500
        finally:
            pil_image.close()

        result["image_info"] = img_info
        result["quality_warnings"] = img_info.get("quality_warnings", [])
        return jsonify(result)

    # ------------------------------------------------------------------
    # Disposal Guide & Category Analytics Endpoints
    # ------------------------------------------------------------------
    @app.route("/api/disposal-guide", methods=["GET"])
    def disposal_guide():
        category = request.args.get("category")
        if category:
            guide = get_disposal_guide_for_category(category)
            if not guide:
                return jsonify({"error": f"Unknown category '{category}'."}), 404
            return jsonify(guide)
        return jsonify({"categories": get_all_disposal_guides()})

    @app.route("/api/analytics/categories", methods=["GET"])
    def analytics_categories():
        dataset_report = read_json(DATASET_REPORT_PATH, {})
        eval_report = read_json(EVALUATION_REPORT_PATH, {})
        guides = get_all_disposal_guides()

        categories = []
        per_class_totals = dataset_report.get("per_class_totals", {})
        per_class_eval = eval_report.get("per_class", {})

        for g in guides:
            name = g["category"]
            categories.append(
                {
                    "category": name,
                    "recyclability": g["recyclability"],
                    "recyclable_status": g["recyclable_status"],
                    "dataset_samples": per_class_totals.get(name, 0),
                    "model_f1_score": per_class_eval.get(name, {}).get("f1_score"),
                    "model_precision": per_class_eval.get(name, {}).get("precision"),
                    "model_recall": per_class_eval.get(name, {}).get("recall"),
                }
            )

        return jsonify(
            {
                "categories": categories,
                "total_dataset_images": dataset_report.get("total_valid_images", 0),
                "sources": dataset_report.get("sources", []),
            }
        )

    # ------------------------------------------------------------------
    # Global Error Handlers
    # ------------------------------------------------------------------
    @app.errorhandler(413)
    def too_large(_err):
        return jsonify({"error": "Uploaded file is too large."}), 413

    @app.errorhandler(500)
    def server_error(_err):
        return jsonify({"error": "An unexpected server error occurred."}), 500

    return app


app = create_app()

if __name__ == "__main__":
    app.run(host=HOST, port=PORT, debug=DEBUG)
