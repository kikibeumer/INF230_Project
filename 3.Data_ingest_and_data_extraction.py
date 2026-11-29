from pathlib import Path
import sqlite3
import csv
import json


# =========================================================
# File paths
# =========================================================

BASE_DIR = Path(__file__).resolve().parent

DB_PATH = BASE_DIR / "building_energy.db"
SCHEMA_PATH = BASE_DIR / "3.relational_database.sql"

RESEARCHERS_CSV = BASE_DIR / "researchers.csv"
SIMULATION_RUNS_CSV = BASE_DIR / "simulation_runs.csv"
REPRODUCTION_RUNS_CSV = BASE_DIR / "reproduction_runs.csv"
ENERGY_RESULTS_CSV = BASE_DIR / "energy_results.csv"

JSONLD_PATH = BASE_DIR / "building_energy.jsonld"


# =========================================================
# Create a fresh database
# =========================================================

# Delete the previous database so the script can be run
# repeatedly without primary-key conflicts.
if DB_PATH.exists():
    DB_PATH.unlink()

conn = sqlite3.connect(DB_PATH)

# SQLite does not enforce foreign keys unless this is enabled.
conn.execute("PRAGMA foreign_keys = ON;")

cur = conn.cursor()


# =========================================================
# Create tables from the submitted SQL schema
# =========================================================

with open(SCHEMA_PATH, "r", encoding="utf-8") as f:
    schema_sql = f.read()

conn.executescript(schema_sql)


# =========================================================
# Load CSV data into the database
# =========================================================

# ---------------------------------------------------------
# Researchers
# ---------------------------------------------------------

with open(RESEARCHERS_CSV, newline="", encoding="utf-8") as f:
    reader = csv.DictReader(f)

    for row in reader:
        cur.execute(
            """
            INSERT INTO Researcher (
                researcher_id,
                researcher_name
            )
            VALUES (?, ?)
            """,
            (
                row["researcher_id"],
                row["researcher_name"]
            )
        )


# ---------------------------------------------------------
# Simulation runs
# ---------------------------------------------------------

with open(SIMULATION_RUNS_CSV, newline="", encoding="utf-8") as f:
    reader = csv.DictReader(f)

    for row in reader:
        cur.execute(
            """
            INSERT INTO SimulationRun (
                run_id,
                execution_time,
                researcher_id
            )
            VALUES (?, ?, ?)
            """,
            (
                row["run_id"],
                row["execution_time"],
                row["researcher_id"]
            )
        )


# ---------------------------------------------------------
# Reproduction runs
# ---------------------------------------------------------

with open(REPRODUCTION_RUNS_CSV, newline="", encoding="utf-8") as f:
    reader = csv.DictReader(f)

    for row in reader:
        cur.execute(
            """
            INSERT INTO ReproductionRun (
                run_id,
                original_run_id
            )
            VALUES (?, ?)
            """,
            (
                row["run_id"],
                row["original_run_id"]
            )
        )


# ---------------------------------------------------------
# Energy results
# ---------------------------------------------------------

with open(ENERGY_RESULTS_CSV, newline="", encoding="utf-8") as f:
    reader = csv.DictReader(f)

    for row in reader:
        cur.execute(
            """
            INSERT INTO EnergyResult (
                result_id,
                run_id,
                energy_value,
                energy_unit
            )
            VALUES (?, ?, ?, ?)
            """,
            (
                row["result_id"],
                row["run_id"],
                float(row["energy_value"]),
                row["energy_unit"]
            )
        )


conn.commit()


# =========================================================
# Run SELECT queries
# =========================================================

# Retrieve simulation runs together with their researcher
# and energy result.

query_runs = """
SELECT
    s.run_id,
    s.execution_time,
    r.researcher_id,
    r.researcher_name,
    e.result_id,
    e.energy_value,
    e.energy_unit
FROM SimulationRun AS s
JOIN Researcher AS r
    ON s.researcher_id = r.researcher_id
JOIN EnergyResult AS e
    ON s.run_id = e.run_id
ORDER BY s.run_id;
"""

run_rows = cur.execute(query_runs).fetchall()


# Retrieve reproduction relationships.

query_reproductions = """
SELECT
    run_id,
    original_run_id
FROM ReproductionRun;
"""

reproduction_rows = cur.execute(query_reproductions).fetchall()

reproduction_map = {
    run_id: original_run_id
    for run_id, original_run_id in reproduction_rows
}


# =========================================================
# Export database content as JSON-LD
# =========================================================

jsonld = {
    "@context": {
        "tbox": "http://example.org/building-energy/ontology#",
        "abox": "http://example.org/building-energy/data#",

        "performedBy": {
            "@id": "tbox:performedBy",
            "@type": "@id"
        },

        "producesResult": {
            "@id": "tbox:producesResult",
            "@type": "@id"
        },

        "resultOf": {
            "@id": "tbox:resultOf",
            "@type": "@id"
        },

        "reproduces": {
            "@id": "tbox:reproduces",
            "@type": "@id"
        },

        "executionTime": {
            "@id": "tbox:executionTime",
            "@type": "http://www.w3.org/2001/XMLSchema#dateTime"
        },

        "researcherName": "tbox:researcherName",

        "energyValue": {
            "@id": "tbox:energyValue",
            "@type": "http://www.w3.org/2001/XMLSchema#decimal"
        },

        "energyUnit": "tbox:energyUnit"
    },

    "@graph": []
}


# Keep track of researchers already added to avoid duplicates.
added_researchers = set()


for row in run_rows:

    (
        run_id,
        execution_time,
        researcher_id,
        researcher_name,
        result_id,
        energy_value,
        energy_unit
    ) = row


    # -----------------------------------------------------
    # SimulationRun / ReproductionRun individual
    # -----------------------------------------------------

    if run_id in reproduction_map:
        run_type = "tbox:ReproductionRun"
    else:
        run_type = "tbox:SimulationRun"


    simulation = {
        "@id": f"abox:{run_id}",
        "@type": run_type,
        "executionTime": execution_time,
        "performedBy": f"abox:{researcher_id}",
        "producesResult": f"abox:{result_id}"
    }


    # Add reproduces only for reproduction runs.
    if run_id in reproduction_map:
        simulation["reproduces"] = (
            f"abox:{reproduction_map[run_id]}"
        )


    jsonld["@graph"].append(simulation)


    # -----------------------------------------------------
    # Researcher individual
    # -----------------------------------------------------

    if researcher_id not in added_researchers:

        researcher = {
            "@id": f"abox:{researcher_id}",
            "@type": "tbox:Researcher",
            "researcherName": researcher_name
        }

        jsonld["@graph"].append(researcher)

        added_researchers.add(researcher_id)


    # -----------------------------------------------------
    # EnergyResult individual
    # -----------------------------------------------------

    result = {
        "@id": f"abox:{result_id}",
        "@type": "tbox:EnergyResult",
        "energyValue": energy_value,
        "energyUnit": energy_unit,
        "resultOf": f"abox:{run_id}"
    }

    jsonld["@graph"].append(result)


# =========================================================
# Write JSON-LD file
# =========================================================

with open(JSONLD_PATH, "w", encoding="utf-8") as f:
    json.dump(
        jsonld,
        f,
        indent=4,
        ensure_ascii=False
    )


# =========================================================
# Output summary
# =========================================================

print("Database created successfully.")
print(f"Loaded {len(run_rows)} simulation runs.")
print(f"Loaded {len(reproduction_rows)} reproduction relationships.")
print(f"JSON-LD exported to: {JSONLD_PATH.name}")


conn.close()
