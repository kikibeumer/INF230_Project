PRAGMA foreign_keys = ON;

-- Researchers who perform simulation runs
CREATE TABLE Researcher (
    researcher_id VARCHAR(10) PRIMARY KEY,
    researcher_name VARCHAR(100) NOT NULL
);

-- All simulation runs, including reproduction runs
CREATE TABLE SimulationRun (
    run_id VARCHAR(10) PRIMARY KEY,
    execution_time DATETIME NOT NULL,
    researcher_id VARCHAR(10) NOT NULL,

    FOREIGN KEY (researcher_id)
        REFERENCES Researcher(researcher_id)
);

-- A reproduction run is a SimulationRun that reproduces an earlier run
CREATE TABLE ReproductionRun (
    run_id VARCHAR(10) PRIMARY KEY,
    original_run_id VARCHAR(10) NOT NULL,

    FOREIGN KEY (run_id)
        REFERENCES SimulationRun(run_id),

    FOREIGN KEY (original_run_id)
        REFERENCES SimulationRun(run_id),

    CHECK (run_id <> original_run_id)
);

-- Energy results produced by simulation runs
CREATE TABLE EnergyResult (
    result_id VARCHAR(10) PRIMARY KEY,
    run_id VARCHAR(10) NOT NULL UNIQUE,
    energy_value DECIMAL(10,2) NOT NULL,
    energy_unit VARCHAR(10) NOT NULL,

    FOREIGN KEY (run_id)
        REFERENCES SimulationRun(run_id)
);
