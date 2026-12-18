
from pathlib import Path
import shutil
import kagglehub

# Find the Fraudex project directory
PROJECT_ROOT = Path(__file__).resolve().parents[1]

# Create raw data directory
RAW_DATA_DIR = PROJECT_ROOT / "data" / "raw"
RAW_DATA_DIR.mkdir(parents=True, exist_ok=True)

print("Downloading PaySim dataset...")

# Download dataset from Kaggle
dataset_path = kagglehub.dataset_download("ealaxi/paysim1")

print("Downloaded dataset to:", dataset_path)

# Find CSV files
csv_files = list(Path(dataset_path).glob("*.csv"))

if not csv_files:
    raise FileNotFoundError("No CSV file found in downloaded dataset.")

# Copy CSV into Fraudex
source_file = csv_files[0]
destination_file = RAW_DATA_DIR / "paysim.csv"

shutil.copy2(source_file, destination_file)

print("Dataset copied to:", destination_file)
print("Download completed successfully!")
