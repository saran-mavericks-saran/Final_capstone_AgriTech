import pytest
from datetime import date
from decimal import Decimal
from dao.agritech_service_impl import AgriTechServiceImpl
from entity.models import (
    Farmer, Plot, Crop, InputItem, CropCycle,
    CycleInputUsage, ProduceLot, Buyer, Sale,
)
from exception.custom_exceptions import (
    OverlappingCycleException,
    RestrictedPesticideWindowException,
    HarvestQuantityExceededException,
    BelowReservePriceException,
    RecordNotFoundException,
    AgriTechException,
)
from main.main_module import MainModule
from util.db_connection import DBConnection


@pytest.fixture(scope="module")
def service():
    conn = DBConnection.get_connection()
    svc = AgriTechServiceImpl(conn=conn, mongo_logger=None)
    yield svc
    DBConnection.close_connections()


@pytest.fixture
def seed_data(service):
    """Creates isolated master records for each test and cleans them up afterward."""
    conn = DBConnection.get_connection()
    cur = conn.cursor()

    fid = service.register_farmer(
        Farmer(full_name="Test Farmer", phone="9999988888", village="TestVillage")
    )
    pid = service.register_plot(
        Plot(farmer_id=fid, plot_name="North Plot", area_acres=Decimal("5.00"))
    )
    pid2 = service.register_plot(
        Plot(farmer_id=fid, plot_name="South Plot", area_acres=Decimal("3.00"))
    )
    cid = service.register_crop(Crop(crop_name="TestPaddy", variety="Ponni"))

    cur.execute(
        "INSERT INTO Inputs (input_name, category, is_restricted, unit_cost) OUTPUT INSERTED.input_id "
        "VALUES ('SafeUrea', 'Fertilizer', 0, 500.00)"
    )
    safe_input_id = int(cur.fetchone()[0])

    cur.execute(
        "INSERT INTO Inputs (input_name, category, is_restricted, unit_cost) OUTPUT INSERTED.input_id "
        "VALUES ('ToxicSpray', 'Pesticide', 1, 1200.00)"
    )
    restricted_input_id = int(cur.fetchone()[0])

    cur.execute(
        "INSERT INTO Buyers (buyer_name, buyer_email) OUTPUT INSERTED.buyer_id "
        "VALUES ('TestBuyer', 'testbuyer@example.com')"
    )
    buyer_id = int(cur.fetchone()[0])
    conn.commit()

    yield {
        "farmer_id": fid,
        "plot_id": pid,
        "plot_id_2": pid2,
        "crop_id": cid,
        "safe_input_id": safe_input_id,
        "restricted_input_id": restricted_input_id,
        "buyer_id": buyer_id,
    }

    # Cleanup in reverse FK order
    cur.execute("DELETE FROM Sales WHERE buyer_id = ?", (buyer_id,))
    cur.execute(
        "DELETE FROM ProduceLots WHERE cycle_id IN (SELECT cycle_id FROM CropCycles WHERE plot_id IN (?, ?))",
        (pid, pid2),
    )
    cur.execute(
        "DELETE FROM CycleInputUsage WHERE cycle_id IN (SELECT cycle_id FROM CropCycles WHERE plot_id IN (?, ?))",
        (pid, pid2),
    )
    cur.execute("DELETE FROM CropCycles WHERE plot_id IN (?, ?)", (pid, pid2))
    cur.execute("DELETE FROM Buyers WHERE buyer_id = ?", (buyer_id,))
    cur.execute("DELETE FROM Inputs WHERE input_id IN (?, ?)", (safe_input_id, restricted_input_id))
    cur.execute("DELETE FROM Crop WHERE crop_id = ?", (cid,))
    cur.execute("DELETE FROM Plots WHERE plot_id IN (?, ?)", (pid, pid2))
    cur.execute("DELETE FROM Farmers WHERE farmer_id = ?", (fid,))
    conn.commit()
    cur.close()


# ================= 1. REGISTRATION & FK CHECKS (Tests 1–5) =================

def test_01_register_farmer_returns_valid_id(service, seed_data):
    assert seed_data["farmer_id"] > 0


def test_02_register_plot_with_invalid_farmer_raises_not_found(service):
    with pytest.raises(RecordNotFoundException):
        service.register_plot(Plot(farmer_id=999999, plot_name="Ghost", area_acres=Decimal("2.00")))


def test_03_register_crop_returns_valid_id(service, seed_data):
    assert seed_data["crop_id"] > 0


def test_04_plan_cycle_with_invalid_plot_raises_not_found(service, seed_data):
    with pytest.raises(RecordNotFoundException):
        service.plan_crop_cycle(
            CropCycle(plot_id=999999, crop_id=seed_data["crop_id"],
                      start_date=date(2026, 1, 1), expected_harvest_date=date(2026, 4, 1))
        )


def test_05_plan_cycle_with_invalid_crop_raises_not_found(service, seed_data):
    with pytest.raises(RecordNotFoundException):
        service.plan_crop_cycle(
            CropCycle(plot_id=seed_data["plot_id"], crop_id=999999,
                      start_date=date(2026, 1, 1), expected_harvest_date=date(2026, 4, 1))
        )


# ================= 2. BR1: OVERLAPPING CROP CYCLES (Tests 6–10) =================

def test_06_br1_allows_non_overlapping_cycles_same_plot(service, seed_data):
    c1 = service.plan_crop_cycle(
        CropCycle(plot_id=seed_data["plot_id"], crop_id=seed_data["crop_id"],
                  start_date=date(2026, 1, 1), expected_harvest_date=date(2026, 4, 1))
    )
    c2 = service.plan_crop_cycle(
        CropCycle(plot_id=seed_data["plot_id"], crop_id=seed_data["crop_id"],
                  start_date=date(2026, 4, 2), expected_harvest_date=date(2026, 7, 1))
    )
    assert c1 > 0 and c2 > 0


def test_07_br1_allows_overlapping_dates_different_plots(service, seed_data):
    c1 = service.plan_crop_cycle(
        CropCycle(plot_id=seed_data["plot_id"], crop_id=seed_data["crop_id"],
                  start_date=date(2026, 1, 1), expected_harvest_date=date(2026, 4, 1))
    )
    c2 = service.plan_crop_cycle(
        CropCycle(plot_id=seed_data["plot_id_2"], crop_id=seed_data["crop_id"],
                  start_date=date(2026, 1, 1), expected_harvest_date=date(2026, 4, 1))
    )
    assert c1 > 0 and c2 > 0


def test_08_br1_rejects_partial_overlap_cycle(service, seed_data):
    service.plan_crop_cycle(
        CropCycle(plot_id=seed_data["plot_id"], crop_id=seed_data["crop_id"],
                  start_date=date(2026, 1, 1), expected_harvest_date=date(2026, 4, 1))
    )
    with pytest.raises(OverlappingCycleException):
        service.plan_crop_cycle(
            CropCycle(plot_id=seed_data["plot_id"], crop_id=seed_data["crop_id"],
                      start_date=date(2026, 3, 15), expected_harvest_date=date(2026, 6, 1))
        )


def test_09_br1_rejects_exact_boundary_overlap(service, seed_data):
    service.plan_crop_cycle(
        CropCycle(plot_id=seed_data["plot_id"], crop_id=seed_data["crop_id"],
                  start_date=date(2026, 1, 1), expected_harvest_date=date(2026, 4, 1))
    )
    with pytest.raises(OverlappingCycleException):
        service.plan_crop_cycle(
            CropCycle(plot_id=seed_data["plot_id"], crop_id=seed_data["crop_id"],
                      start_date=date(2026, 4, 1), expected_harvest_date=date(2026, 7, 1))
        )


def test_10_plan_cycle_rejects_harvest_before_start(service, seed_data):
    with pytest.raises(AgriTechException):
        service.plan_crop_cycle(
            CropCycle(plot_id=seed_data["plot_id"], crop_id=seed_data["crop_id"],
                      start_date=date(2026, 5, 1), expected_harvest_date=date(2026, 4, 1))
        )


# ================= 3. BR2: RESTRICTED PESTICIDE WINDOW (Tests 11–15) =================

def test_11_br2_allows_restricted_pesticide_exactly_14_days_before(service, seed_data):
    cid = service.plan_crop_cycle(
        CropCycle(plot_id=seed_data["plot_id"], crop_id=seed_data["crop_id"],
                  start_date=date(2026, 1, 1), expected_harvest_date=date(2026, 4, 30))
    )
    uid = service.log_input_usage(
        CycleInputUsage(cycle_id=cid, input_id=seed_data["restricted_input_id"],
                        quantity_used=Decimal("1.00"), usage_date=date(2026, 4, 16))
    )
    assert uid > 0


def test_12_br2_rejects_restricted_pesticide_13_days_before(service, seed_data):
    cid = service.plan_crop_cycle(
        CropCycle(plot_id=seed_data["plot_id"], crop_id=seed_data["crop_id"],
                  start_date=date(2026, 1, 1), expected_harvest_date=date(2026, 4, 30))
    )
    with pytest.raises(RestrictedPesticideWindowException):
        service.log_input_usage(
            CycleInputUsage(cycle_id=cid, input_id=seed_data["restricted_input_id"],
                            quantity_used=Decimal("1.00"), usage_date=date(2026, 4, 17))
        )


def test_13_br2_rejects_restricted_pesticide_5_days_before(service, seed_data):
    cid = service.plan_crop_cycle(
        CropCycle(plot_id=seed_data["plot_id"], crop_id=seed_data["crop_id"],
                  start_date=date(2026, 1, 1), expected_harvest_date=date(2026, 4, 30))
    )
    with pytest.raises(RestrictedPesticideWindowException):
        service.log_input_usage(
            CycleInputUsage(cycle_id=cid, input_id=seed_data["restricted_input_id"],
                            quantity_used=Decimal("1.00"), usage_date=date(2026, 4, 25))
        )


def test_14_br2_allows_non_restricted_input_within_14_days(service, seed_data):
    cid = service.plan_crop_cycle(
        CropCycle(plot_id=seed_data["plot_id"], crop_id=seed_data["crop_id"],
                  start_date=date(2026, 1, 1), expected_harvest_date=date(2026, 4, 30))
    )
    uid = service.log_input_usage(
        CycleInputUsage(cycle_id=cid, input_id=seed_data["safe_input_id"],
                        quantity_used=Decimal("2.00"), usage_date=date(2026, 4, 28))
    )
    assert uid > 0


def test_15_log_input_invalid_input_id_raises_not_found(service, seed_data):
    cid = service.plan_crop_cycle(
        CropCycle(plot_id=seed_data["plot_id"], crop_id=seed_data["crop_id"],
                  start_date=date(2026, 1, 1), expected_harvest_date=date(2026, 4, 30))
    )
    with pytest.raises(RecordNotFoundException):
        service.log_input_usage(
            CycleInputUsage(cycle_id=cid, input_id=999999,
                            quantity_used=Decimal("1.00"), usage_date=date(2026, 2, 1))
        )


# ================= 4. BR3: PRODUCE LOT QUANTITY LIMIT (Tests 16–19) =================

def test_16_br3_allows_lot_equal_to_harvest(service, seed_data):
    cid = service.plan_crop_cycle(
        CropCycle(plot_id=seed_data["plot_id"], crop_id=seed_data["crop_id"],
                  start_date=date(2026, 1, 1), expected_harvest_date=date(2026, 4, 30))
    )
    service.record_harvest(cid, date(2026, 4, 30), Decimal("1000.00"))
    lid = service.create_produce_lot(
        ProduceLot(cycle_id=cid, lot_qty_kg=Decimal("1000.00"), reserve_price_per_kg=Decimal("25.00"))
    )
    assert lid > 0


def test_17_br3_allows_multiple_partial_lots_within_harvest(service, seed_data):
    cid = service.plan_crop_cycle(
        CropCycle(plot_id=seed_data["plot_id"], crop_id=seed_data["crop_id"],
                  start_date=date(2026, 1, 1), expected_harvest_date=date(2026, 4, 30))
    )
    service.record_harvest(cid, date(2026, 4, 30), Decimal("1000.00"))
    l1 = service.create_produce_lot(
        ProduceLot(cycle_id=cid, lot_qty_kg=Decimal("400.00"), reserve_price_per_kg=Decimal("25.00"))
    )
    l2 = service.create_produce_lot(
        ProduceLot(cycle_id=cid, lot_qty_kg=Decimal("600.00"), reserve_price_per_kg=Decimal("25.00"))
    )
    assert l1 > 0 and l2 > 0


def test_18_br3_rejects_second_lot_exceeding_remaining_qty(service, seed_data):
    cid = service.plan_crop_cycle(
        CropCycle(plot_id=seed_data["plot_id"], crop_id=seed_data["crop_id"],
                  start_date=date(2026, 1, 1), expected_harvest_date=date(2026, 4, 30))
    )
    service.record_harvest(cid, date(2026, 4, 30), Decimal("1000.00"))
    service.create_produce_lot(
        ProduceLot(cycle_id=cid, lot_qty_kg=Decimal("700.00"), reserve_price_per_kg=Decimal("25.00"))
    )
    with pytest.raises(HarvestQuantityExceededException):
        service.create_produce_lot(
            ProduceLot(cycle_id=cid, lot_qty_kg=Decimal("400.00"), reserve_price_per_kg=Decimal("25.00"))
        )


def test_19_cannot_create_lot_before_harvest(service, seed_data):
    cid = service.plan_crop_cycle(
        CropCycle(plot_id=seed_data["plot_id"], crop_id=seed_data["crop_id"],
                  start_date=date(2026, 1, 1), expected_harvest_date=date(2026, 4, 30))
    )
    with pytest.raises(AgriTechException):
        service.create_produce_lot(
            ProduceLot(cycle_id=cid, lot_qty_kg=Decimal("100.00"), reserve_price_per_kg=Decimal("20.00"))
        )


# ================= 5. BR4: RESERVE PRICE & SALES (Tests 20–24) =================

def test_20_br4_allows_sale_at_exact_reserve_price(service, seed_data):
    cid = service.plan_crop_cycle(
        CropCycle(plot_id=seed_data["plot_id"], crop_id=seed_data["crop_id"],
                  start_date=date(2026, 1, 1), expected_harvest_date=date(2026, 4, 30))
    )
    service.record_harvest(cid, date(2026, 4, 30), Decimal("500.00"))
    lid = service.create_produce_lot(
        ProduceLot(cycle_id=cid, lot_qty_kg=Decimal("500.00"), reserve_price_per_kg=Decimal("30.00"))
    )
    res = service.record_sale(
        Sale(lot_id=lid, buyer_id=seed_data["buyer_id"], sale_price_per_kg=Decimal("30.00"),
             commission_amount=Decimal("250.00"), sale_date=date(2026, 5, 2))
    )
    assert res["gross_revenue"] == Decimal("15000.00")
    assert res["net_after_commission"] == Decimal("14750.00")


def test_21_br4_rejects_sale_below_reserve_price(service, seed_data):
    cid = service.plan_crop_cycle(
        CropCycle(plot_id=seed_data["plot_id"], crop_id=seed_data["crop_id"],
                  start_date=date(2026, 1, 1), expected_harvest_date=date(2026, 4, 30))
    )
    service.record_harvest(cid, date(2026, 4, 30), Decimal("500.00"))
    lid = service.create_produce_lot(
        ProduceLot(cycle_id=cid, lot_qty_kg=Decimal("500.00"), reserve_price_per_kg=Decimal("30.00"))
    )
    with pytest.raises(BelowReservePriceException):
        service.record_sale(
            Sale(lot_id=lid, buyer_id=seed_data["buyer_id"], sale_price_per_kg=Decimal("29.99"),
                 commission_amount=Decimal("100.00"), sale_date=date(2026, 5, 2))
        )


def test_22_cannot_sell_already_sold_lot(service, seed_data):
    cid = service.plan_crop_cycle(
        CropCycle(plot_id=seed_data["plot_id"], crop_id=seed_data["crop_id"],
                  start_date=date(2026, 1, 1), expected_harvest_date=date(2026, 4, 30))
    )
    service.record_harvest(cid, date(2026, 4, 30), Decimal("500.00"))
    lid = service.create_produce_lot(
        ProduceLot(cycle_id=cid, lot_qty_kg=Decimal("500.00"), reserve_price_per_kg=Decimal("20.00"))
    )
    service.record_sale(
        Sale(lot_id=lid, buyer_id=seed_data["buyer_id"], sale_price_per_kg=Decimal("25.00"),
             commission_amount=Decimal("100.00"), sale_date=date(2026, 5, 2))
    )
    with pytest.raises(AgriTechException):
        service.record_sale(
            Sale(lot_id=lid, buyer_id=seed_data["buyer_id"], sale_price_per_kg=Decimal("28.00"),
                 commission_amount=Decimal("100.00"), sale_date=date(2026, 5, 3))
        )


def test_23_sale_with_invalid_buyer_raises_not_found(service, seed_data):
    cid = service.plan_crop_cycle(
        CropCycle(plot_id=seed_data["plot_id"], crop_id=seed_data["crop_id"],
                  start_date=date(2026, 1, 1), expected_harvest_date=date(2026, 4, 30))
    )
    service.record_harvest(cid, date(2026, 4, 30), Decimal("500.00"))
    lid = service.create_produce_lot(
        ProduceLot(cycle_id=cid, lot_qty_kg=Decimal("500.00"), reserve_price_per_kg=Decimal("20.00"))
    )
    with pytest.raises(RecordNotFoundException):
        service.record_sale(
            Sale(lot_id=lid, buyer_id=999999, sale_price_per_kg=Decimal("25.00"),
                 commission_amount=Decimal("100.00"), sale_date=date(2026, 5, 2))
        )


def test_24_sale_with_invalid_lot_raises_not_found(service, seed_data):
    with pytest.raises(RecordNotFoundException):
        service.record_sale(
            Sale(lot_id=999999, buyer_id=seed_data["buyer_id"], sale_price_per_kg=Decimal("20.00"),
                 commission_amount=Decimal("50.00"), sale_date=date(2026, 5, 1))
        )


# ================= 6. LIFECYCLE & PROFIT CALCULATIONS (Tests 25–29) =================

def test_25_cannot_mark_sown_twice(service, seed_data):
    cid = service.plan_crop_cycle(
        CropCycle(plot_id=seed_data["plot_id"], crop_id=seed_data["crop_id"],
                  start_date=date(2026, 1, 1), expected_harvest_date=date(2026, 4, 30))
    )
    service.mark_cycle_sown(cid)
    with pytest.raises(AgriTechException):
        service.mark_cycle_sown(cid)


def test_26_cannot_log_input_after_harvest(service, seed_data):
    cid = service.plan_crop_cycle(
        CropCycle(plot_id=seed_data["plot_id"], crop_id=seed_data["crop_id"],
                  start_date=date(2026, 1, 1), expected_harvest_date=date(2026, 4, 30))
    )
    service.record_harvest(cid, date(2026, 4, 30), Decimal("500.00"))
    with pytest.raises(AgriTechException):
        service.log_input_usage(
            CycleInputUsage(cycle_id=cid, input_id=seed_data["safe_input_id"],
                            quantity_used=Decimal("1.00"), usage_date=date(2026, 5, 1))
        )


def test_27_profit_calculation_profitable_cycle(service, seed_data):
    cid = service.plan_crop_cycle(
        CropCycle(plot_id=seed_data["plot_id"], crop_id=seed_data["crop_id"],
                  start_date=date(2026, 1, 1), expected_harvest_date=date(2026, 4, 30))
    )
    service.mark_cycle_sown(cid)
    service.log_input_usage(
        CycleInputUsage(cycle_id=cid, input_id=seed_data["safe_input_id"],
                        quantity_used=Decimal("4.00"), usage_date=date(2026, 2, 1))
    )  # Cost = 2000.00
    service.record_harvest(cid, date(2026, 4, 30), Decimal("1000.00"))
    lid = service.create_produce_lot(
        ProduceLot(cycle_id=cid, lot_qty_kg=Decimal("1000.00"), reserve_price_per_kg=Decimal("20.00"))
    )
    service.record_sale(
        Sale(lot_id=lid, buyer_id=seed_data["buyer_id"], sale_price_per_kg=Decimal("25.00"),
             commission_amount=Decimal("1000.00"), sale_date=date(2026, 5, 5))
    )
    profit = service.analyse_cycle_profit(cid)
    assert profit["revenue"] == Decimal("25000.00")
    assert profit["input_cost"] == Decimal("2000.00")
    assert profit["commission"] == Decimal("1000.00")
    assert profit["net_profit"] == Decimal("22000.00")


def test_28_profit_calculation_loss_making_cycle(service, seed_data):
    cid = service.plan_crop_cycle(
        CropCycle(plot_id=seed_data["plot_id"], crop_id=seed_data["crop_id"],
                  start_date=date(2026, 6, 1), expected_harvest_date=date(2026, 9, 30))
    )
    service.log_input_usage(
        CycleInputUsage(cycle_id=cid, input_id=seed_data["restricted_input_id"],
                        quantity_used=Decimal("5.00"), usage_date=date(2026, 7, 1))
    )  # Cost = 6000.00
    service.record_harvest(cid, date(2026, 9, 30), Decimal("100.00"))
    lid = service.create_produce_lot(
        ProduceLot(cycle_id=cid, lot_qty_kg=Decimal("100.00"), reserve_price_per_kg=Decimal("10.00"))
    )
    service.record_sale(
        Sale(lot_id=lid, buyer_id=seed_data["buyer_id"], sale_price_per_kg=Decimal("15.00"),
             commission_amount=Decimal("100.00"), sale_date=date(2026, 10, 2))
    )  # Revenue = 1500.00, Profit = 1500 - 6000 - 100 = -4600.00
    profit = service.analyse_cycle_profit(cid)
    assert profit["net_profit"] == Decimal("-4600.00")


def test_29_profit_analysis_invalid_cycle_raises_not_found(service):
    with pytest.raises(RecordNotFoundException):
        service.analyse_cycle_profit(999999)


# ================= 7. REPORTS R1–R3 (Tests 30–32) =================

def test_30_report_r1_yield_per_acre_returns_list(service):
    rows = service.get_yield_per_acre_report()
    assert isinstance(rows, list)


def test_31_report_r2_cost_vs_revenue_returns_list(service):
    rows = service.get_cost_vs_revenue_report()
    assert isinstance(rows, list)


def test_32_report_r3_most_profitable_crops_returns_list(service):
    rows = service.get_most_profitable_crops_report()
    assert isinstance(rows, list)


# ================= 8. INPUT VALIDATION & ENCAPSULATION (Tests 33–35) =================

def test_33_parse_str_rejects_empty_input(monkeypatch):
    monkeypatch.setattr("builtins.input", lambda _: "   ")
    with pytest.raises(ValueError):
        MainModule._parse_str("Enter name: ")


def test_34_parse_decimal_and_date_reject_invalid_values(monkeypatch):
    monkeypatch.setattr("builtins.input", lambda _: "-25.50")
    with pytest.raises(ValueError):
        MainModule._parse_decimal("Enter amount: ")

    monkeypatch.setattr("builtins.input", lambda _: "18-12-2026")
    with pytest.raises(ValueError):
        MainModule._parse_date("Enter date: ")


def test_35_entity_property_encapsulation():
    farmer = Farmer(farmer_id=1, full_name="Arun", phone="9876543210", village="Salem")
    farmer.village = "Tiruvannamalai"
    assert farmer.village == "Tiruvannamalai"

    item = InputItem(input_id=2, input_name="NeemOil", category="Pesticide",
                     is_restricted=False, unit_cost=Decimal("350.00"))
    assert item.unit_cost == Decimal("350.00")

    buyer = Buyer(buyer_id=3, buyer_name="FreshMart", contact_email="fresh@example.com")
    assert buyer.buyer_name == "FreshMart"