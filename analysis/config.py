# /*
#  * @Author: galhkoernia 
#  * @Date: 2026-12-02 19:35:17 
#  * @Last Modified by:   galhkoernia 
#  * @Last Modified time: 2026-12-02 19:35:17 
#  */

from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent.parent

RAW_DIR = PROJECT_DIR / "data" / "raw"
PROCESSED_DIR = PROJECT_DIR / "data" / "processed"
RESULTS_DIR = PROJECT_DIR / "results"
TABLES_DIR = RESULTS_DIR / "tables"
FIGURES_DIR = RESULTS_DIR / "figures"
REPORTS_DIR = RESULTS_DIR / "reports"


# Beban referensi
REFERENCE_MASS = {
    "100gram": 100.0,
    "200gram": 200.0,
    "300gram": 300.0,
    "400gram": 400.0,
    "500gram": 500.0,
}


# Kolom
REQUIRED_COLUMNS = [
    "timestamp",
    "adc_counts",
    "mass_g",
    "spread_counts",
]


# Batas minimal data yang dianggap layak dianalisis
MIN_VALID_ROWS = 5