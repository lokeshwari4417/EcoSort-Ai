"""CLI script to run automatic dataset download, preparation, and model training."""
import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from backend.training.train import run_training_pipeline


def main() -> None:
    parser = argparse.ArgumentParser(description="Train EcoSort AI Waste Classifier")
    parser.add_argument(
        "--force-resplit",
        action="store_true",
        help="Re-scan and re-split downloaded datasets before training.",
    )
    args = parser.parse_args()

    metadata = run_training_pipeline(force_resplit=args.force_resplit)
    eval_metrics = metadata.get("evaluation", {})
    print("\n=== Training Complete ===")
    print(f"Test Accuracy: {eval_metrics.get('test_accuracy', 0):.2%}")
    print(f"Weighted F1:   {eval_metrics.get('weighted_f1', 0):.4f}")
    print(f"Model Saved:   backend/model/waste_classifier.keras")


if __name__ == "__main__":
    main()
