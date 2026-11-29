import sqlite3
import csv
import json

# Create/connect to database
conn = sqlite3.connect("building_energy.db")
cur = conn.cursor()

# Create tables
cur.execute("""
CREATE TABLE IF NOT EXISTS Researcher (
    researcher_id TEXT PRIMARY KEY,
    researcher_name TEXT
)
""")

cur.execute("""
CREATE TABLE IF NOT EXISTS SimulationRun (
    run_id TEXT PRIMARY KEY,
    execution_time TEXT,
    researcher_id TEXT,
    FOREIGN KEY (researcher_id) REFERENCES Researcher(researcher_id)
)
""")

cur.execute("""
CREATE TABLE IF NOT EXISTS ReproductionRun (
    run_id TEXT PRIMARY KEY,
    original_run_id TEXT,
    FOREIGN KEY (run_id) REFERENCES SimulationRun(run_id),
    FOREIGN KEY (original_run_id) REFERENCES SimulationRun(run_id)
)
""")

cur.execute("""
CREATE TABLE IF NOT EXISTS EnergyResult (
    result_id TEXT PRIMARY KEY,
    run_id TEXT,
    energy_value REAL,
    energy_unit TEXT,
    FOREIGN KEY (run_id) REFERENCES SimulationRun(run_id)
)
""")

# ---------------------------
# Load data from text files
# ---------------------------

with open("3.Instance_data\\researchers.csv", newline="") as f:
    reader = csv.DictReader(f)
    for row in reader:
        cur.execute(
            "INSERT INTO Researcher VALUES (?, ?)",
            (row["researcher_id"], row["researcher_name"])
        )

with open("3.Instance_data\\simulation_runs.csv", newline="") as f:
    reader = csv.DictReader(f)
    for row in reader:
        cur.execute(
            "INSERT INTO SimulationRun VALUES (?, ?, ?)",
            (
                row["run_id"],
                row["execution_time"],
                row["researcher_id"]
            )
        )

with open("3.Instance_data\\reproduction_runs.csv", newline="") as f:
    reader = csv.DictReader(f)
    for row in reader:
        cur.execute(
            "INSERT INTO ReproductionRun VALUES (?, ?)",
            (
                row["run_id"],
                row["original_run_id"]
            )
        )

with open("3.Instance_data\\energy_results.csv", newline="") as f:
    reader = csv.DictReader(f)
    for row in reader:
        cur.execute(
            "INSERT INTO EnergyResult VALUES (?, ?, ?, ?)",
            (
                row["result_id"],
                row["run_id"],
                row["energy_value"],
                row["energy_unit"]
            )
        )

conn.commit()

# ---------------------------
# Query database
# ---------------------------

query = """
    SELECT
        s.run_id,
        s.execution_time,
        r.researcher_id,
        r.researcher_name,
        e.result_id,
        e.energy_value,
        e.energy_unit
    FROM SimulationRun s
    JOIN Researcher r
        ON s.researcher_id = r.researcher_id
    JOIN EnergyResult e
        ON s.run_id = e.run_id
"""

rows = cur.execute(query).fetchall()

# ---------------------------
# Export JSON-LD
# ---------------------------

jsonld = {
    "@context": {
        "tbox": "http://example.org/building-energy/ontology#",
        "performedBy": {
            "@id": "tbox:performedBy",
            "@type": "@id"
        },
        "producesResult": {
            "@id": "tbox:producesResult",
            "@type": "@id"
        },
        "executionTime": "tbox:executionTime",
        "researcherName": "tbox:researcherName",
        "energyValue": "tbox:energyValue",
        "energyUnit": "tbox:energyUnit"
    },
    "@graph": []
}

for row in rows:
    run_id, exec_time, researcher_id, researcher_name, result_id, value, unit = row

    simulation = {
        "@id": f"http://example.org/building-energy/data#{run_id}",
        "@type": "tbox:SimulationRun",
        "executionTime": exec_time,
        "performedBy": f"http://example.org/building-energy/data#{researcher_id}",
        "producesResult": f"http://example.org/building-energy/data#{result_id}"
    }

    researcher = {
        "@id": f"http://example.org/building-energy/data#{researcher_id}",
        "@type": "tbox:Researcher",
        "researcherName": researcher_name
    }

    result = {
        "@id": f"http://example.org/building-energy/data#{result_id}",
        "@type": "tbox:EnergyResult",
        "energyValue": value,
        "energyUnit": unit
    }

    jsonld["@graph"].append(simulation)
    jsonld["@graph"].append(researcher)
    jsonld["@graph"].append(result)

with open("building_energy.jsonld", "w") as f:
    json.dump(jsonld, f, indent=4)

print("JSON-LD exported successfully!")

conn.close()
