# AgriTech Precision Farming & Farm-to-Market Platform

A layered, database-backed Python console application that manages the complete farm-to-market lifecycle—from registering farmers, plots, and crops to planning crop cycles, logging inputs, recording harvests, listing produce lots, selling to buyers, analysing profitability, and auditing operations in MongoDB.

---

## Table of Contents

- [Features](#features)
- [Tech Stack](#tech-stack)
- [Project Structure](#project-structure)
- [Agile Sprint Plan (8-Day Breakdown)](#agile-sprint-plan-8-day-breakdown)
- [Database Design (SQL Server)](#database-design-sql-server)
- [MongoDB Activity Logging](#mongodb-activity-logging)
- [Business Rules & Custom Exceptions](#business-rules--custom-exceptions)
- [Setup & Installation](#setup--installation)
- [Running the Application](#running-the-application)
- [Console Menu Guide (Options 0–14)](#console-menu-guide-options-014)
- [Running Automated Tests](#running-automated-tests)
- [Sample Demo Scenarios](#sample-demo-scenarios)
- [Notes & Assumptions](#notes--assumptions)

---

## Features

- **FR1 — Master Registration:** Register Farmers, Plots, and Crops with foreign-key validation.
- **FR2 — Crop Cycle & Input Tracking:** Plan crop cycles per plot, mark cycles as `Sown`, and log input usage (seeds, fertilizers, pesticides) with exact `Decimal` cost calculation.
- **FR3 — Harvest & Produce Lots:** Record actual harvests and list sellable produce lots with reserve prices.
- **FR4 — Produce Sales (Atomic Transaction):** Record sales to buyers inside a multi-table SQL transaction (`INSERT` into `Sales`, update `ProduceLots.is_sold = 1`, and mark `CropCycles.status = 'Sold'` when all lots are sold).
- **FR5 — Profit Analysis:** Compute exact net profit per crop cycle using `Revenue - (Input Cost + Commission)`.
- **Analytics & Reporting (R1–R3):**
  - **R1:** Yield per Acre per Crop
  - **R2:** Cost vs Revenue per Crop Cycle (via SQL view `dbo.vw_CycleFinancials`)
  - **R3:** Most Profitable Crops (aggregated descending profit)
- **Audit Logging (MongoDB):** Logs every successful write operation to `agritech_logs.activity_log` and displays operation counts (`$group` aggregation) and recent logs from the console menu.
- **Crash-Proof Validation:** Input parsers validate strings, positive IDs, `Decimal` amounts, and `YYYY-MM-DD` dates; custom exceptions are caught cleanly in the menu loop.

---

## Tech Stack

- **Language:** Python 3.13+ (`snake_case`, `abc.ABC`, `decimal.Decimal` for all money values)
- **Relational Database:** Microsoft SQL Server (`AgriTech` DB) via `pyodbc` (ODBC Driver 17)
- **NoSQL Audit Database:** MongoDB (`agritech_logs` DB, `activity_log` collection) via `pymongo`
- **Architecture:** 3-Tier Layered OOP (`main`, `dao`, `entity`, `exception`, `util`)
- **Testing:** `pytest` (35 automated unit tests)
- **Configuration:** `config.ini` (externalized database settings)

---

## Project Structure

```text
Final_Capstone_AgriTech/
├── config.ini                         # SQL Server & MongoDB connection settings
├── pytest.ini                         # pytest config (pythonpath = src)
├── requirements.txt                   # Python package dependencies
├── README.md                          # Project documentation
├── sql/
│   ├── Agri_Tech.drawio               # ER diagram (9 entities & relationships)
│   └── SQLQuery1.sql                  # Schema, vw_CycleFinancials view, and sample data
├── src/
│   ├── dao/
│   │   ├── agritech_service.py        # Abstract base class (IAgriTechService)
│   │   ├── agritech_service_impl.py   # Service logic, parameterized SQL, BR1–BR4, transactions
│   │   └── mongo_logger.py            # MongoActivityLogger (insert, find, $group aggregate)
│   ├── entity/
│   │   └── models.py                  # 9 encapsulated entity classes (_private + @property)
│   ├── exception/
│   │   └── custom_exceptions.py       # AgriTechException hierarchy (BR1–BR4 & lookups)
│   ├── main/
│   │   └── main_module.py             # Console menu (Options 0–14) & input validation
│   └── util/
│       ├── db_connection.py           # Static SQL Server & MongoDB connection manager
│       └── property_reader.py         # Reads config.ini
└── tests/
    └── test_agritech.py               # 35 pytest unit tests
```

---

## Agile Sprint Plan (8-Day Breakdown)

The project was delivered iteratively across **4 two-day sprints (8 days total)**, with continuous testing and validation at the end of every sprint.

| Sprint | Days | Focus Area | Key Deliverables |
| :--- | :--- | :--- | :--- |
| **Sprint 1** | **Day 1–2** | Requirements, ER Design & Database Schema | • Analysed FR1–FR5, BR1–BR4, and R1–R3 requirements.<br>• Designed 3NF ER diagram (`sql/Agri_Tech.drawio`) covering all 9 entities.<br>• Built `AgriTech` SQL Server database, constraints, and `sql/SQLQuery1.sql`.<br>• Configured `config.ini`, `PropertyReader`, and `DBConnection`. |
| **Sprint 2** | **Day 3–4** | Core Entities, Exceptions & Master/Cycle DAO | • Implemented 9 encapsulated entity classes in `src/entity/models.py` (`@property`).<br>• Created custom exception hierarchy in `src/exception/custom_exceptions.py`.<br>• Defined `IAgriTechService` ABC and built FR1–FR2 (`register_farmer`, `register_plot`, `register_crop`, `plan_crop_cycle`, `mark_cycle_sown`, `log_input_usage`).<br>• Enforced **BR1** (overlapping cycles) and **BR2** (14-day restricted pesticide window). |
| **Sprint 3** | **Day 5–6** | Harvest, Sales Transaction, Profit & MongoDB Audit | • Built FR3–FR5 (`record_harvest`, `create_produce_lot`, `record_sale`, `analyse_cycle_profit`) using `decimal.Decimal`.<br>• Enforced **BR3** (harvest quantity limit) and **BR4** (reserve price) with atomic `commit`/`rollback` transaction.<br>• Created `dbo.vw_CycleFinancials` view and implemented Reports **R1–R3**.<br>• Integrated `MongoActivityLogger` (`agritech_logs.activity_log`) with `$group` aggregation. |
| **Sprint 4** | **Day 7–8** | Console UI, 35 Unit Tests & Deployment | • Built crash-proof console menu (`src/main/main_module.py`, Options 0–14) with input parsers.<br>• Resolved SQL column/table mismatches (`farmer_name`, `phone_number`, `area_acers`, `dbo.Crop`).<br>• Authored and verified **35 `pytest` unit tests** (`tests/test_agritech.py`).<br>• Seeded sample data, wrote `README.md`, prepared presentation deck, and pushed to GitHub. |

---

## Database Design (SQL Server)

Database Name: **`AgriTech`**

The 3NF relational schema consists of **9 tables** and **1 view**:

| Table | Columns |
| :--- | :--- |
| **`dbo.Farmers`** | `farmer_id`, `farmer_name`, `phone_number`, `village` |
| **`dbo.Plots`** | `plot_id`, `farmer_id`, `plot_name`, `area_acers` |
| **`dbo.Crop`** | `crop_id`, `crop_name`, `variety` |
| **`dbo.Inputs`** | `input_id`, `input_name`, `category`, `is_restricted`, `unit_cost` |
| **`dbo.Buyers`** | `buyer_id`, `buyer_name`, `buyer_email` |
| **`dbo.CropCycles`** | `cycle_id`, `plot_id`, `crop_id`, `start_date`, `expected_harvest_date`, `actual_harvest_date`, `harvested_qty_kg`, `status` |
| **`dbo.CycleInputUsage`** | `usage_id`, `cycle_id`, `input_id`, `quantity_used`, `total_cost`, `usage_date` |
| **`dbo.ProduceLots`** | `lot_id`, `cycle_id`, `lot_qty_kg`, `reserve_price_per_kg`, `is_sold` |
| **`dbo.Sales`** | `sale_id`, `lot_id`, `buyer_id`, `sale_price_per_kg`, `commission_amount`, `sale_date` |

### View: `dbo.vw_CycleFinancials`
Aggregates `total_input_cost`, `total_revenue`, and `total_commission` per crop cycle by joining `CropCycles`, `Crop`, `Plots`, `CycleInputUsage`, `ProduceLots`, and `Sales`. Used directly by **Reports R2 and R3**.

---

## MongoDB Activity Logging

- **Database:** `agritech_logs`
- **Collection:** `activity_log`
- **Document Structure:**

```json
{
  "operation": "RECORD_SALE",
  "record_id": 11,
  "performed_by": "Buyer",
  "timestamp": "2026-12-20T09:41:27.452Z",
  "details": {
    "lot_id": 25,
    "gross_revenue": "1500.00"
  }
}
```

- **Why MongoDB?** Stores varying `details` payloads per action without modifying relational tables, keeps append-only audit logs separate from ACID transactions in SQL Server, and supports fast `$group` aggregation counts for **Option 14**.

---

## Business Rules & Custom Exceptions

| Rule | Exception Class | Enforcement |
| :--- | :--- | :--- |
| **BR1** | `OverlappingCycleException` | A plot cannot have overlapping active (`Planned` or `Sown`) crop cycles. |
| **BR2** | `RestrictedPesticideWindowException` | Restricted pesticides cannot be used within **14 days** before the expected harvest date. |
| **BR3** | `HarvestQuantityExceededException` | Total produce lot quantity cannot exceed the remaining harvested quantity of the cycle. |
| **BR4** | `BelowReservePriceException` | Sale price per kg cannot be lower than the lot's reserve price. |
| **Lookup** | `RecordNotFoundException` | Raised when a referenced Farmer, Plot, Crop, Input, Cycle, Lot, or Buyer ID does not exist. |
| **Base** | `AgriTechException` | Base exception caught cleanly in `MainModule` so invalid operations never crash the menu. |

---

## Setup & Installation

### 1. Clone the Repository

```powershell
git clone [https://github.com/saran-mavericks-saran/Final_capstone_AgriTech.git](https://github.com/saran-mavericks-saran/Final_capstone_AgriTech.git)
cd Final_capstone_AgriTech
```

### 2. Create a Virtual Environment & Install Dependencies

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

### 3. Set Up SQL Server (`AgriTech`)
1. Open **SQL Server Management Studio (SSMS)**.
2. Create a database named `AgriTech`.
3. Execute `sql/SQLQuery1.sql` to create all 9 tables, the `dbo.vw_CycleFinancials` view, and sample data.

### 4. Set Up MongoDB
Ensure the local **MongoDB Server** service is running on `mongodb://localhost:27017/`. The `agritech_logs` database and `activity_log` collection are created automatically on the first insert.

### 5. Configure `config.ini`
Update `config.ini` in the project root with your local connection details:

```ini
[database]
server = localhost\SQLEXPRESS
database = AgriTech
driver = ODBC Driver 17 for SQL Server
trusted_connection = yes

[mongodb]
uri = mongodb://localhost:27017/
database = agritech_logs
```

---

## Running the Application

From the project root directory (with `.venv` activated):

```powershell
python -m main.main_module
```

---

## Console Menu Guide (Options 0–14)

| Option | Label | Requirement | Description |
| :--- | :--- | :--- | :--- |
| **1** | Register Farmer | FR1 | Adds a new farmer (`farmer_name`, `phone_number`, `village`). |
| **2** | Register Plot | FR1 | Links a new plot (`plot_name`, `area_acers`) to an existing farmer. |
| **3** | Register Crop | FR1 | Adds a new crop (`crop_name`, `variety`) to the catalog. |
| **4** | Plan Crop Cycle | FR2 | Schedules a crop cycle (status `Planned`), enforcing **BR1**. |
| **5** | Mark Crop Cycle as Sown | FR2 | Transitions a `Planned` cycle to `Sown`. |
| **6** | Log Input Usage | FR2 | Logs input quantity & exact cost, enforcing **BR2**. |
| **7** | Record Harvest | FR3 | Records actual harvest date & kg; status becomes `Harvested`. |
| **8** | List Produce Lot | FR3 | Lists a sellable lot with reserve price, enforcing **BR3**. |
| **9** | Record Produce Sale | FR4 | Sells a lot in an atomic transaction, enforcing **BR4**. |
| **10** | Analyse Profit | FR5 | Shows `Revenue`, `Input Cost`, `Commission`, and `Net Profit`. |
| **11** | Yield per Acre per Crop | R1 | Shows harvested yield per acre grouped by crop. |
| **12** | Cost vs Revenue per Cycle | R2 | Queries `dbo.vw_CycleFinancials` for per-cycle financials. |
| **13** | Most Profitable Crops | R3 | Ranks crops by total net profit descending. |
| **14** | MongoDB Activity Log | Audit | Prints `$group` operation counts and the 10 latest logs. |
| **0** | Exit | — | Closes SQL Server and MongoDB connections cleanly. |

---

## Running Automated Tests

Run the full **35-test `pytest` suite** from the project root:

```powershell
pytest -v
```

Test coverage includes:
- Entity registration & missing foreign-key checks (`RecordNotFoundException`)
- **BR1–BR4** boundary, valid, and rejection scenarios (exact 14-day gap, 13-day reject, partial lots, exact reserve price)
- Lifecycle state-transition guards (double-sown, input after harvest, reselling sold lot)
- Exact `Decimal` profit calculations (profitable & loss-making cycles)
- Reports **R1–R3** execution checks
- Console input validation & `@property` encapsulation checks

*(Unit tests pass `mongo_logger=None` so test runs do not pollute the MongoDB `activity_log` collection.)*

---

## Sample Demo Scenarios

- **Demo A1 (BR2 Rejection):** Select Option **6** (*Log Input Usage*) on an active cycle using a restricted pesticide within 14 days of expected harvest → cleanly rejected with `RestrictedPesticideWindowException`.
- **Demo A2 (BR3 Rejection & Valid Sale):** Select Option **8** (*List Produce Lot*) with quantity greater than remaining harvest → rejected with `HarvestQuantityExceededException`. Then record a valid sale via Option **9** to see exact `Decimal` gross revenue and net profit.
- **Audit Check:** Select Option **14** to display live MongoDB operation counts and recent documents.

---

## Notes & Assumptions

- Table and column names match the deployed SQL Server schema (`dbo.Crop` singular, `area_acers`, `farmer_name`, `phone_number`, `buyer_email`).
- All monetary values use `decimal.Decimal` (no floating-point arithmetic) to avoid rounding drift.
- If MongoDB is temporarily stopped, the console app continues operating without crashing and resumes logging automatically once MongoDB is available.
- Keep `config.ini` credentials, `.venv/`, and `__pycache__/` out of public repositories using `.gitignore`.
