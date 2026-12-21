from datetime import date
from decimal import Decimal
from dao.agritech_service import IAgriTechService
from dao.mongo_logger import MongoActivityLogger
from entity.models import Farmer, Plot, Crop, CropCycle, CycleInputUsage, ProduceLot, Sale
from exception.custom_exceptions import (
    AgriTechException,
    OverlappingCycleException,
    RestrictedPesticideWindowException,
    HarvestQuantityExceededException,
    BelowReservePriceException,
    RecordNotFoundException,
)
from util.db_connection import DBConnection


class AgriTechServiceImpl(IAgriTechService):
    _conn = None

    def __init__(self, conn=None, mongo_logger: MongoActivityLogger | None = None):
        if conn is not None:
            AgriTechServiceImpl._conn = conn
        elif AgriTechServiceImpl._conn is None:
            AgriTechServiceImpl._conn = DBConnection.get_connection()

        self._mongo = mongo_logger
        if self._mongo is None:
            try:
                mongo_db = DBConnection.get_mongo_database()
                self._mongo = MongoActivityLogger(mongo_db)
            except Exception:
                self._mongo = None

    def _log_mongo(self, operation: str, record_id: int, actor: str, details: dict) -> None:
        if self._mongo is not None:
            try:
                self._mongo.log_operation(operation, record_id, actor, details)
            except Exception:
                pass

    # ================= FR1: REGISTER ENTITIES =================

    def register_farmer(self, farmer: Farmer) -> int:
        cursor = self._conn.cursor()
        try:
            cursor.execute(
                "INSERT INTO Farmers (farmer_name, phone_number, village) OUTPUT INSERTED.farmer_id VALUES (?, ?, ?)",
                (farmer.full_name, farmer.phone, farmer.village),
            )
            new_id = int(cursor.fetchone()[0])
            self._conn.commit()
            self._log_mongo("REGISTER_FARMER", new_id, "Farmer", {"name": farmer.full_name})
            return new_id
        finally:
            cursor.close()

    def register_plot(self, plot: Plot) -> int:
        cursor = self._conn.cursor()
        try:
            cursor.execute("SELECT 1 FROM Farmers WHERE farmer_id = ?", (plot.farmer_id,))
            if not cursor.fetchone():
                raise RecordNotFoundException(f"Farmer ID {plot.farmer_id} not found.")

            cursor.execute(
                "INSERT INTO Plots (farmer_id, plot_name, area_acers) OUTPUT INSERTED.plot_id VALUES (?, ?, ?)",
                (plot.farmer_id, plot.plot_name, plot.area_acres),
            )
            new_id = int(cursor.fetchone()[0])
            self._conn.commit()
            self._log_mongo("REGISTER_PLOT", new_id, "Farmer", {"plot_name": plot.plot_name})
            return new_id
        finally:
            cursor.close()

    def register_crop(self, crop: Crop) -> int:
        cursor = self._conn.cursor()
        try:
            cursor.execute(
                "INSERT INTO Crop (crop_name, variety) OUTPUT INSERTED.crop_id VALUES (?, ?)",
                (crop.crop_name, crop.variety),
            )
            new_id = int(cursor.fetchone()[0])
            self._conn.commit()
            self._log_mongo("REGISTER_CROP", new_id, "Agronomist", {"crop_name": crop.crop_name})
            return new_id
        finally:
            cursor.close()

    # ================= FR2: CROP CYCLES & INPUTS =================

    def plan_crop_cycle(self, cycle: CropCycle) -> int:
        cursor = self._conn.cursor()
        try:
            cursor.execute("SELECT 1 FROM Plots WHERE plot_id = ?", (cycle.plot_id,))
            if not cursor.fetchone():
                raise RecordNotFoundException(f"Plot ID {cycle.plot_id} not found.")

            cursor.execute("SELECT 1 FROM Crop WHERE crop_id = ?", (cycle.crop_id,))
            if not cursor.fetchone():
                raise RecordNotFoundException(f"Crop ID {cycle.crop_id} not found.")

            if cycle.expected_harvest_date < cycle.start_date:
                raise AgriTechException("Expected harvest date cannot be earlier than start date.")

            # BR1: A plot cannot have overlapping crop cycles
            cursor.execute(
                """
                SELECT COUNT(*) FROM CropCycles
                WHERE plot_id = ?
                  AND status IN ('Planned', 'Sown')
                  AND ? <= expected_harvest_date
                  AND ? >= start_date
                """,
                (cycle.plot_id, cycle.start_date, cycle.expected_harvest_date),
            )
            if cursor.fetchone()[0] > 0:
                raise OverlappingCycleException(
                    f"BR1 Violation: Plot {cycle.plot_id} already has an overlapping active cycle."
                )

            cursor.execute(
                """
                INSERT INTO CropCycles (plot_id, crop_id, start_date, expected_harvest_date, status)
                OUTPUT INSERTED.cycle_id
                VALUES (?, ?, ?, ?, 'Planned')
                """,
                (cycle.plot_id, cycle.crop_id, cycle.start_date, cycle.expected_harvest_date),
            )
            new_id = int(cursor.fetchone()[0])
            self._conn.commit()
            self._log_mongo("PLAN_CROP_CYCLE", new_id, "Farmer", {"plot_id": cycle.plot_id})
            return new_id
        finally:
            cursor.close()

    def mark_cycle_sown(self, cycle_id: int) -> None:
        cursor = self._conn.cursor()
        try:
            cursor.execute("SELECT status FROM CropCycles WHERE cycle_id = ?", (cycle_id,))
            row = cursor.fetchone()
            if not row:
                raise RecordNotFoundException(f"Crop cycle ID {cycle_id} not found.")
            if row[0] != "Planned":
                raise AgriTechException(f"Cannot mark cycle as Sown from current status '{row[0]}'.")

            cursor.execute("UPDATE CropCycles SET status = 'Sown' WHERE cycle_id = ?", (cycle_id,))
            self._conn.commit()
            self._log_mongo("MARK_CYCLE_SOWN", cycle_id, "Farmer", {"status": "Sown"})
        finally:
            cursor.close()

    def log_input_usage(self, usage: CycleInputUsage) -> int:
        cursor = self._conn.cursor()
        try:
            cursor.execute(
                "SELECT expected_harvest_date, status FROM CropCycles WHERE cycle_id = ?",
                (usage.cycle_id,),
            )
            cycle_row = cursor.fetchone()
            if not cycle_row:
                raise RecordNotFoundException(f"Crop cycle ID {usage.cycle_id} not found.")

            expected_harvest, status = cycle_row[0], cycle_row[1]
            if status in ("Harvested", "Sold"):
                raise AgriTechException(f"Cannot log inputs on a cycle that is already {status}.")

            cursor.execute(
                "SELECT is_restricted, unit_cost, input_name FROM Inputs WHERE input_id = ?",
                (usage.input_id,),
            )
            input_row = cursor.fetchone()
            if not input_row:
                raise RecordNotFoundException(f"Input ID {usage.input_id} not found.")

            is_restricted = bool(input_row[0])
            unit_cost = Decimal(str(input_row[1]))

            # BR2: A restricted pesticide cannot be used within 14 days before expected harvest
            days_before_harvest = (expected_harvest - usage.usage_date).days
            if is_restricted and days_before_harvest < 14:
                raise RestrictedPesticideWindowException(
                    f"BR2 Violation: Restricted pesticide '{input_row[2]}' cannot be used "
                    f"{days_before_harvest} days before expected harvest ({expected_harvest})."
                )

            total_cost = (usage.quantity_used * unit_cost).quantize(Decimal("0.01"))
            cursor.execute(
                """
                INSERT INTO CycleInputUsage (cycle_id, input_id, quantity_used, total_cost, usage_date)
                OUTPUT INSERTED.usage_id
                VALUES (?, ?, ?, ?, ?)
                """,
                (usage.cycle_id, usage.input_id, usage.quantity_used, total_cost, usage.usage_date),
            )
            new_id = int(cursor.fetchone()[0])
            self._conn.commit()
            self._log_mongo(
                "LOG_INPUT_USAGE",
                new_id,
                "Agronomist",
                {"cycle_id": usage.cycle_id, "total_cost": str(total_cost)},
            )
            return new_id
        finally:
            cursor.close()

    # ================= FR3: HARVEST & PRODUCE LOTS =================

    def record_harvest(self, cycle_id: int, actual_harvest_date: date, harvested_qty_kg: Decimal) -> None:
        cursor = self._conn.cursor()
        try:
            cursor.execute("SELECT status FROM CropCycles WHERE cycle_id = ?", (cycle_id,))
            row = cursor.fetchone()
            if not row:
                raise RecordNotFoundException(f"Crop cycle ID {cycle_id} not found.")
            if row[0] not in ("Planned", "Sown"):
                raise AgriTechException(f"Cycle {cycle_id} is already in '{row[0]}' status.")

            cursor.execute(
                """
                UPDATE CropCycles
                SET actual_harvest_date = ?, harvested_qty_kg = ?, status = 'Harvested'
                WHERE cycle_id = ?
                """,
                (actual_harvest_date, harvested_qty_kg, cycle_id),
            )
            self._conn.commit()
            self._log_mongo(
                "RECORD_HARVEST",
                cycle_id,
                "Farmer",
                {"harvested_qty_kg": str(harvested_qty_kg)},
            )
        finally:
            cursor.close()

    def create_produce_lot(self, lot: ProduceLot) -> int:
        cursor = self._conn.cursor()
        try:
            cursor.execute(
                "SELECT harvested_qty_kg, status FROM CropCycles WHERE cycle_id = ?",
                (lot.cycle_id,),
            )
            row = cursor.fetchone()
            if not row:
                raise RecordNotFoundException(f"Crop cycle ID {lot.cycle_id} not found.")

            harvested_qty = Decimal(str(row[0]))
            status = row[1]
            if status not in ("Harvested", "Sold"):
                raise AgriTechException("Cannot create produce lots before recording the harvest.")

            cursor.execute(
                "SELECT ISNULL(SUM(lot_qty_kg), 0) FROM ProduceLots WHERE cycle_id = ?",
                (lot.cycle_id,),
            )
            already_listed = Decimal(str(cursor.fetchone()[0]))

            # BR3: A produce lot cannot be larger than the quantity harvested
            if (already_listed + lot.lot_qty_kg) > harvested_qty:
                available = harvested_qty - already_listed
                raise HarvestQuantityExceededException(
                    f"BR3 Violation: Requested {lot.lot_qty_kg} kg exceeds remaining "
                    f"harvested quantity ({available} kg available)."
                )

            cursor.execute(
                """
                INSERT INTO ProduceLots (cycle_id, lot_qty_kg, reserve_price_per_kg, is_sold)
                OUTPUT INSERTED.lot_id
                VALUES (?, ?, ?, 0)
                """,
                (lot.cycle_id, lot.lot_qty_kg, lot.reserve_price_per_kg),
            )
            new_id = int(cursor.fetchone()[0])
            self._conn.commit()
            self._log_mongo(
                "CREATE_PRODUCE_LOT",
                new_id,
                "Farmer",
                {"cycle_id": lot.cycle_id, "lot_qty_kg": str(lot.lot_qty_kg)},
            )
            return new_id
        finally:
            cursor.close()

    # ================= FR4: RECORD SALE (MULTI-TABLE TRANSACTION) =================

    def record_sale(self, sale: Sale) -> dict:
        cursor = self._conn.cursor()
        try:
            self._conn.autocommit = False

            cursor.execute(
                "SELECT cycle_id, lot_qty_kg, reserve_price_per_kg, is_sold FROM ProduceLots WHERE lot_id = ?",
                (sale.lot_id,),
            )
            lot_row = cursor.fetchone()
            if not lot_row:
                raise RecordNotFoundException(f"Produce lot ID {sale.lot_id} not found.")

            cycle_id = int(lot_row[0])
            lot_qty = Decimal(str(lot_row[1]))
            reserve_price = Decimal(str(lot_row[2]))
            is_sold = bool(lot_row[3])

            if is_sold:
                raise AgriTechException(f"Produce lot {sale.lot_id} has already been sold.")

            cursor.execute("SELECT 1 FROM Buyers WHERE buyer_id = ?", (sale.buyer_id,))
            if not cursor.fetchone():
                raise RecordNotFoundException(f"Buyer ID {sale.buyer_id} not found.")

            # BR4: A sale price cannot be lower than the reserve price of the lot
            if sale.sale_price_per_kg < reserve_price:
                raise BelowReservePriceException(
                    f"BR4 Violation: Sale price ({sale.sale_price_per_kg}/kg) is lower than "
                    f"reserve price ({reserve_price}/kg)."
                )

            # 1. Insert into Sales
            cursor.execute(
                """
                INSERT INTO Sales (lot_id, buyer_id, sale_price_per_kg, commission_amount, sale_date)
                OUTPUT INSERTED.sale_id
                VALUES (?, ?, ?, ?, ?)
                """,
                (sale.lot_id, sale.buyer_id, sale.sale_price_per_kg, sale.commission_amount, sale.sale_date),
            )
            sale_id = int(cursor.fetchone()[0])

            # 2. Mark ProduceLot as sold
            cursor.execute("UPDATE ProduceLots SET is_sold = 1 WHERE lot_id = ?", (sale.lot_id,))

            # 3. Update CropCycle status to 'Sold' if no unsold lots remain
            cursor.execute(
                "SELECT COUNT(*) FROM ProduceLots WHERE cycle_id = ? AND is_sold = 0",
                (cycle_id,),
            )
            if cursor.fetchone()[0] == 0:
                cursor.execute("UPDATE CropCycles SET status = 'Sold' WHERE cycle_id = ?", (cycle_id,))

            self._conn.commit()

            gross_revenue = (lot_qty * sale.sale_price_per_kg).quantize(Decimal("0.01"))
            net_sale = (gross_revenue - sale.commission_amount).quantize(Decimal("0.01"))

            self._log_mongo(
                "RECORD_SALE",
                sale_id,
                "Buyer",
                {"lot_id": sale.lot_id, "gross_revenue": str(gross_revenue)},
            )
            return {
                "sale_id": sale_id,
                "gross_revenue": gross_revenue,
                "commission": sale.commission_amount,
                "net_after_commission": net_sale,
            }
        except Exception:
            self._conn.rollback()
            raise
        finally:
            self._conn.autocommit = True
            cursor.close()

    # ================= FR5: PROFIT ANALYSIS =================

    def analyse_cycle_profit(self, cycle_id: int) -> dict:
        cursor = self._conn.cursor()
        try:
            cursor.execute("SELECT status FROM CropCycles WHERE cycle_id = ?", (cycle_id,))
            if not cursor.fetchone():
                raise RecordNotFoundException(f"Crop cycle ID {cycle_id} not found.")

            cursor.execute(
                "SELECT ISNULL(SUM(total_cost), 0) FROM CycleInputUsage WHERE cycle_id = ?",
                (cycle_id,),
            )
            input_cost = Decimal(str(cursor.fetchone()[0])).quantize(Decimal("0.01"))

            cursor.execute(
                """
                SELECT 
                    ISNULL(SUM(s.sale_price_per_kg * pl.lot_qty_kg), 0),
                    ISNULL(SUM(s.commission_amount), 0)
                FROM Sales s
                JOIN ProduceLots pl ON s.lot_id = pl.lot_id
                WHERE pl.cycle_id = ?
                """,
                (cycle_id,),
            )
            rev_row = cursor.fetchone()
            revenue = Decimal(str(rev_row[0])).quantize(Decimal("0.01"))
            commission = Decimal(str(rev_row[1])).quantize(Decimal("0.01"))
            profit = (revenue - input_cost - commission).quantize(Decimal("0.01"))

            return {
                "cycle_id": cycle_id,
                "revenue": revenue,
                "input_cost": input_cost,
                "commission": commission,
                "net_profit": profit,
            }
        finally:
            cursor.close()

    # ================= REPORTS R1–R3 =================

    def get_yield_per_acre_report(self) -> list[dict]:
        cursor = self._conn.cursor()
        try:
            cursor.execute(
                """
                SELECT c.crop_name,
                       SUM(cc.harvested_qty_kg) / NULLIF(SUM(p.area_acers), 0) AS yield_per_acre
                FROM CropCycles cc
                JOIN Crop c ON cc.crop_id = c.crop_id
                JOIN Plots p ON cc.plot_id = p.plot_id
                WHERE cc.status IN ('Harvested', 'Sold')
                GROUP BY c.crop_name
                """
            )
            return [
                {"crop_name": row[0], "yield_per_acre": Decimal(str(row[1] or 0)).quantize(Decimal("0.01"))}
                for row in cursor.fetchall()
            ]
        finally:
            cursor.close()

    def get_cost_vs_revenue_report(self) -> list[dict]:
        cursor = self._conn.cursor()
        try:
            cursor.execute(
                """
                SELECT cycle_id, crop_name, total_input_cost, total_revenue,
                       (total_revenue - total_input_cost - total_commission) AS net_profit
                FROM vw_CycleFinancials
                """
            )
            return [
                {
                    "cycle_id": int(row[0]),
                    "crop_name": row[1],
                    "input_cost": Decimal(str(row[2])).quantize(Decimal("0.01")),
                    "revenue": Decimal(str(row[3])).quantize(Decimal("0.01")),
                    "net_profit": Decimal(str(row[4])).quantize(Decimal("0.01")),
                }
                for row in cursor.fetchall()
            ]
        finally:
            cursor.close()

    def get_most_profitable_crops_report(self) -> list[dict]:
        cursor = self._conn.cursor()
        try:
            cursor.execute(
                """
                SELECT crop_name,
                       SUM(total_revenue - total_input_cost - total_commission) AS total_profit
                FROM vw_CycleFinancials
                GROUP BY crop_name
                ORDER BY total_profit DESC
                """
            )
            return [
                {"crop_name": row[0], "total_profit": Decimal(str(row[1])).quantize(Decimal("0.01"))}
                for row in cursor.fetchall()
            ]
        finally:
            cursor.close()