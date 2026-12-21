from datetime import datetime
from decimal import Decimal, InvalidOperation
from dao.agritech_service_impl import AgriTechServiceImpl
from dao.mongo_logger import MongoActivityLogger
from entity.models import Farmer, Plot, Crop, CropCycle, CycleInputUsage, ProduceLot, Sale
from exception.custom_exceptions import AgriTechException
from util.db_connection import DBConnection


class MainModule:
    @staticmethod
    def _parse_date(prompt: str):
        raw = input(prompt).strip()
        if not raw:
            raise ValueError("Date cannot be empty.")
        return datetime.strptime(raw, "%Y-%m-%d").date()

    @staticmethod
    def _parse_decimal(prompt: str) -> Decimal:
        raw = input(prompt).strip()
        if not raw:
            raise ValueError("Amount cannot be empty.")
        val = Decimal(raw)
        if val < 0:
            raise ValueError("Value cannot be negative.")
        return val

    @staticmethod
    def _parse_int(prompt: str) -> int:
        raw = input(prompt).strip()
        if not raw:
            raise ValueError("ID cannot be empty.")
        return int(raw)

    @staticmethod
    def _parse_str(prompt: str) -> str:
        raw = input(prompt).strip()
        if not raw:
            raise ValueError("Input text cannot be empty.")
        return raw

    @staticmethod
    def main() -> None:
        service = AgriTechServiceImpl()
        try:
            mongo_logger = MongoActivityLogger(DBConnection.get_mongo_database())
        except Exception:
            mongo_logger = None

        while True:
            print("\n=================================================")
            print("   AGRITECH PRECISION FARMING & MARKET PLATFORM  ")
            print("=================================================")
            print("1.  [FR1] Register Farmer")
            print("2.  [FR1] Register Plot")
            print("3.  [FR1] Register Crop")
            print("4.  [FR2] Plan Crop Cycle")
            print("5.  [FR2] Mark Crop Cycle as Sown")
            print("6.  [FR2] Log Input Usage (Seed/Fertilizer/Pesticide)")
            print("7.  [FR3] Record Harvest")
            print("8.  [FR3] List Produce Lot")
            print("9.  [FR4] Record Produce Sale")
            print("10. [FR5] Analyse Profit for a Crop Cycle")
            print("11. [R1]  Report: Yield per Acre per Crop")
            print("12. [R2]  Report: Cost vs Revenue per Crop Cycle")
            print("13. [R3]  Report: Most Profitable Crops")
            print("14. [Log] View MongoDB Activity Log & Operation Counts")
            print("0.  Exit")
            print("=================================================")

            choice = input("Select an option: ").strip()

            try:
                if choice == "1":
                    name = MainModule._parse_str("Farmer Full Name: ")
                    phone = MainModule._parse_str("Phone Number: ")
                    village = MainModule._parse_str("Village: ")
                    fid = service.register_farmer(Farmer(full_name=name, phone=phone, village=village))
                    print(f"Success: Farmer registered with ID {fid}.")

                elif choice == "2":
                    fid = MainModule._parse_int("Farmer ID: ")
                    pname = MainModule._parse_str("Plot Name: ")
                    acres = MainModule._parse_decimal("Area (Acres): ")
                    pid = service.register_plot(Plot(farmer_id=fid, plot_name=pname, area_acres=acres))
                    print(f"Success: Plot registered with ID {pid}.")

                elif choice == "3":
                    cname = MainModule._parse_str("Crop Name: ")
                    variety = MainModule._parse_str("Variety: ")
                    cid = service.register_crop(Crop(crop_name=cname, variety=variety))
                    print(f"Success: Crop registered with ID {cid}.")

                elif choice == "4":
                    pid = MainModule._parse_int("Plot ID: ")
                    cid = MainModule._parse_int("Crop ID: ")
                    s_date = MainModule._parse_date("Start Date (YYYY-MM-DD): ")
                    e_date = MainModule._parse_date("Expected Harvest Date (YYYY-MM-DD): ")
                    cycle_id = service.plan_crop_cycle(
                        CropCycle(plot_id=pid, crop_id=cid, start_date=s_date, expected_harvest_date=e_date)
                    )
                    print(f"Success: Crop cycle planned with ID {cycle_id}.")

                elif choice == "5":
                    cycle_id = MainModule._parse_int("Crop Cycle ID: ")
                    service.mark_cycle_sown(cycle_id)
                    print(f"Success: Crop cycle {cycle_id} marked as Sown.")

                elif choice == "6":
                    cycle_id = MainModule._parse_int("Crop Cycle ID: ")
                    input_id = MainModule._parse_int("Input ID: ")
                    qty = MainModule._parse_decimal("Quantity Used: ")
                    u_date = MainModule._parse_date("Usage Date (YYYY-MM-DD): ")
                    uid = service.log_input_usage(
                        CycleInputUsage(cycle_id=cycle_id, input_id=input_id, quantity_used=qty, usage_date=u_date)
                    )
                    print(f"Success: Input usage logged with ID {uid}.")

                elif choice == "7":
                    cycle_id = MainModule._parse_int("Crop Cycle ID: ")
                    h_date = MainModule._parse_date("Actual Harvest Date (YYYY-MM-DD): ")
                    qty = MainModule._parse_decimal("Harvested Quantity (kg): ")
                    service.record_harvest(cycle_id, h_date, qty)
                    print(f"Success: Harvest recorded for cycle {cycle_id}.")

                elif choice == "8":
                    cycle_id = MainModule._parse_int("Crop Cycle ID: ")
                    qty = MainModule._parse_decimal("Lot Quantity (kg): ")
                    reserve = MainModule._parse_decimal("Reserve Price per kg: ")
                    lid = service.create_produce_lot(
                        ProduceLot(cycle_id=cycle_id, lot_qty_kg=qty, reserve_price_per_kg=reserve)
                    )
                    print(f"Success: Produce lot created with ID {lid}.")

                elif choice == "9":
                    lot_id = MainModule._parse_int("Produce Lot ID: ")
                    buyer_id = MainModule._parse_int("Buyer ID: ")
                    price = MainModule._parse_decimal("Sale Price per kg: ")
                    comm = MainModule._parse_decimal("Commission Amount: ")
                    s_date = MainModule._parse_date("Sale Date (YYYY-MM-DD): ")
                    res = service.record_sale(
                        Sale(lot_id=lot_id, buyer_id=buyer_id, sale_price_per_kg=price,
                             commission_amount=comm, sale_date=s_date)
                    )
                    print(
                        f"Success: Sale ID {res['sale_id']} recorded | Gross Revenue: {res['gross_revenue']} | "
                        f"Commission: {res['commission']} | Net After Commission: {res['net_after_commission']}"
                    )

                elif choice == "10":
                    cycle_id = MainModule._parse_int("Crop Cycle ID: ")
                    data = service.analyse_cycle_profit(cycle_id)
                    print(
                        f"\nCycle {data['cycle_id']} Profit Breakdown -> "
                        f"Revenue: {data['revenue']} | Input Cost: {data['input_cost']} | "
                        f"Commission: {data['commission']} | Net Profit: {data['net_profit']}"
                    )

                elif choice == "11":
                    rows = service.get_yield_per_acre_report()
                    print("\n--- R1: Yield Per Acre Per Crop ---")
                    for r in rows:
                        print(f"Crop: {r['crop_name']} | Yield/Acre: {r['yield_per_acre']} kg")

                elif choice == "12":
                    rows = service.get_cost_vs_revenue_report()
                    print("\n--- R2: Cost vs Revenue Per Crop Cycle ---")
                    for r in rows:
                        print(
                            f"Cycle {r['cycle_id']} ({r['crop_name']}) -> Cost: {r['input_cost']} | "
                            f"Revenue: {r['revenue']} | Net Profit: {r['net_profit']}"
                        )

                elif choice == "13":
                    rows = service.get_most_profitable_crops_report()
                    print("\n--- R3: Most Profitable Crops ---")
                    for r in rows:
                        print(f"Crop: {r['crop_name']} | Total Profit: {r['total_profit']}")

                elif choice == "14":
                    if mongo_logger is None:
                        print("MongoDB is not connected.")
                    else:
                        print("\n--- MongoDB Operation Counts (Aggregation) ---")
                        for item in mongo_logger.count_by_operation():
                            print(f"{item['_id']}: {item['count']}")
                        print("\n--- Recent Activity Logs ---")
                        for log in mongo_logger.get_all_logs(10):
                            print(log)

                elif choice == "0":
                    DBConnection.close_connections()
                    print("Goodbye!")
                    break
                else:
                    print("Invalid option. Please enter a number from 0 to 14.")

            except AgriTechException as e:
                print(f"\n[Rule / Data Error] {e}")
            except (ValueError, InvalidOperation) as e:
                print(f"\n[Invalid Input] {e} (Use YYYY-MM-DD for dates and valid numbers.)")
            except Exception as e:
                print(f"\n[System Error] {e}")


if __name__ == "__main__":
    MainModule.main()