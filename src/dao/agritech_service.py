from abc import ABC, abstractmethod
from datetime import date
from decimal import Decimal
from entity.models import Farmer, Plot, Crop, CropCycle, CycleInputUsage, ProduceLot, Sale


class IAgriTechService(ABC):
    # FR1: Register farmers, plots and crops
    @abstractmethod
    def register_farmer(self, farmer: Farmer) -> int:
        pass

    @abstractmethod
    def register_plot(self, plot: Plot) -> int:
        pass

    @abstractmethod
    def register_crop(self, crop: Crop) -> int:
        pass

    # FR2: Plan crop cycles, update status to Sown, and log input usage
    @abstractmethod
    def plan_crop_cycle(self, cycle: CropCycle) -> int:
        pass

    @abstractmethod
    def mark_cycle_sown(self, cycle_id: int) -> None:
        pass

    @abstractmethod
    def log_input_usage(self, usage: CycleInputUsage) -> int:
        pass

    # FR3: Record harvest and list produce lots
    @abstractmethod
    def record_harvest(self, cycle_id: int, actual_harvest_date: date, harvested_qty_kg: Decimal) -> None:
        pass

    @abstractmethod
    def create_produce_lot(self, lot: ProduceLot) -> int:
        pass

    # FR4: Record sales of lots to buyers with commission
    @abstractmethod
    def record_sale(self, sale: Sale) -> dict:
        pass

    # FR5: Analyse profit for each crop cycle
    @abstractmethod
    def analyse_cycle_profit(self, cycle_id: int) -> dict:
        pass

    # Reports R1–R3
    @abstractmethod
    def get_yield_per_acre_report(self) -> list[dict]:
        pass

    @abstractmethod
    def get_cost_vs_revenue_report(self) -> list[dict]:
        pass

    @abstractmethod
    def get_most_profitable_crops_report(self) -> list[dict]:
        pass