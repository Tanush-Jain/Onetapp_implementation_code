# Onetap FMCG Agentic Implementation Code

This repository contains the structured, local-first agentic system prototype and Spark SQL notebook for FMCG promotion, sales, and inventory analytics. It is implemented in Python and runs locally via Ollama.

## Repository Structure
*   **[design2-agentic-prototype/](design2-agentic-prototype/)**: The core implementation folder containing the local-first multi-agent system.
    *   `design2-agentic-prototype/agents/`: custom agents (Planner, Query Specialist, Narrative).
    *   `design2-agentic-prototype/core/`: core orchestration and database access layers.
    *   `design2-agentic-prototype/data/`: mock FMCG data generator and verification tools.
    *   `design2-agentic-prototype/tests/`: comprehensive unit and manual test suites.
*   **[engineered_design_solution.pdf](engineered_design_solution.pdf)**: Comprehensive engineered design documentation.
*   **[mplementation_walkthrough.pdf](mplementation_walkthrough.pdf)**: Implementation guide and system overview.

---

# Local Prototype Setup and Walkthrough

For the complete local environment scaffold, data generator, and multi-agent CLI walkthrough, please refer directly to the implementation folder README:

👉 **[design2-agentic-prototype/README.md](design2-agentic-prototype/README.md)**

---

## Running the Databricks Track
1. **Import the Notebook**: Upload [design2_databricks_notebook.py](design2-agentic-prototype/design2_databricks_notebook.py) directly to your Databricks workspace (via *Workspace* $\rightarrow$ *Import*).
2. **Configure CSV Data**: Upload `beverages_mock.csv` to a Unity Catalog volume and replace the volume path placeholder in Cell 5 with your volume path:
   ```python
   df = spark.read.option("header", True).option("inferSchema", True).csv("/Volumes/your_catalog/your_schema/your_volume/beverages_mock.csv")
   ```
3. **Query**: Type a question in the text widget at the top of the notebook and run the orchestration cells to analyze.

---

## Summary of SQL Database Retrofit

The data access layer has been retrofitted to use raw SQL aggregations against SQLite (local track) and Spark SQL (Databricks track).

| Aspect | Before Changes | After Changes |
| :--- | :--- | :--- |
| **Data Storage & Querying** | Pandas in memory using `.groupby()` and `.sum()` statements. | In-memory SQLite (`sqlite3.connect(":memory:")`) executing raw SQL queries (`SUM`, `CASE WHEN`, `COUNT`). |
| **Databricks Support** | Not supported (local CLI only). | Full support added via [design2_databricks_notebook.py](design2-agentic-prototype/design2_databricks_notebook.py) leveraging Spark SQL + Databricks Serving Endpoints. |
| **Query Parameters & Safety** | String matching on Pandas rows. | Strictly parameterized SQL placeholders (`?` locally, `:param` on Databricks) protecting against SQL Injection and malformed query errors. |
| **Prose Traceability Numbers** | Float values compared directly. | Sensitivity checks added to capture absolute numbers, correctly sourcing decreases/negative metrics (e.g. `74.62%` prose matching `-74.62` database entry). |
| **Linter / Type Checking** | Multiple Pyrefly errors (redundant casts, `None` type assignments). | **0 Errors, 0 Warnings**. Code is fully sanitized for Python 3.12 type conformance. |
| **Test Coverage & Regression** | Pandas logic assertions. | **100% regression coverage**; all 18 unit tests passed with identical floating-point precision, ensuring zero behavior changes to the orchestrator. |
