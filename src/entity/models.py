from datetime import date
from decimal import Decimal


class Farmer:
    def __init__(self, farmer_id: int = 0, full_name: str = "", phone: str = "", village: str = ""):
        self._farmer_id = farmer_id
        self._full_name = full_name
        self._phone = phone
        self._village = village

    @property
    def farmer_id(self) -> int:
        return self._farmer_id

    @farmer_id.setter
    def farmer_id(self, value: int) -> None:
        self._farmer_id = value

    @property
    def full_name(self) -> str:
        return self._full_name

    @full_name.setter
    def full_name(self, value: str) -> None:
        self._full_name = value

    @property
    def phone(self) -> str:
        return self._phone

    @phone.setter
    def phone(self, value: str) -> None:
        self._phone = value

    @property
    def village(self) -> str:
        return self._village

    @village.setter
    def village(self, value: str) -> None:
        self._village = value


class Plot:
    def __init__(self, plot_id: int = 0, farmer_id: int = 0, plot_name: str = "",
                 area_acres: Decimal = Decimal("0.00")):
        self._plot_id = plot_id
        self._farmer_id = farmer_id
        self._plot_name = plot_name
        self._area_acres = area_acres

    @property
    def plot_id(self) -> int:
        return self._plot_id

    @plot_id.setter
    def plot_id(self, value: int) -> None:
        self._plot_id = value

    @property
    def farmer_id(self) -> int:
        return self._farmer_id

    @farmer_id.setter
    def farmer_id(self, value: int) -> None:
        self._farmer_id = value

    @property
    def plot_name(self) -> str:
        return self._plot_name

    @plot_name.setter
    def plot_name(self, value: str) -> None:
        self._plot_name = value

    @property
    def area_acres(self) -> Decimal:
        return self._area_acres

    @area_acres.setter
    def area_acres(self, value: Decimal) -> None:
        self._area_acres = value


class Crop:
    def __init__(self, crop_id: int = 0, crop_name: str = "", variety: str = ""):
        self._crop_id = crop_id
        self._crop_name = crop_name
        self._variety = variety

    @property
    def crop_id(self) -> int:
        return self._crop_id

    @crop_id.setter
    def crop_id(self, value: int) -> None:
        self._crop_id = value

    @property
    def crop_name(self) -> str:
        return self._crop_name

    @crop_name.setter
    def crop_name(self, value: str) -> None:
        self._crop_name = value

    @property
    def variety(self) -> str:
        return self._variety

    @variety.setter
    def variety(self, value: str) -> None:
        self._variety = value


class InputItem:
    def __init__(self, input_id: int = 0, input_name: str = "", category: str = "",
                 is_restricted: bool = False, unit_cost: Decimal = Decimal("0.00")):
        self._input_id = input_id
        self._input_name = input_name
        self._category = category
        self._is_restricted = is_restricted
        self._unit_cost = unit_cost

    @property
    def input_id(self) -> int:
        return self._input_id

    @input_id.setter
    def input_id(self, value: int) -> None:
        self._input_id = value

    @property
    def input_name(self) -> str:
        return self._input_name

    @input_name.setter
    def input_name(self, value: str) -> None:
        self._input_name = value

    @property
    def category(self) -> str:
        return self._category

    @category.setter
    def category(self, value: str) -> None:
        self._category = value

    @property
    def is_restricted(self) -> bool:
        return self._is_restricted

    @is_restricted.setter
    def is_restricted(self, value: bool) -> None:
        self._is_restricted = value

    @property
    def unit_cost(self) -> Decimal:
        return self._unit_cost

    @unit_cost.setter
    def unit_cost(self, value: Decimal) -> None:
        self._unit_cost = value


class CropCycle:
    def __init__(self, cycle_id: int = 0, plot_id: int = 0, crop_id: int = 0,
                 start_date: date | None = None, expected_harvest_date: date | None = None,
                 actual_harvest_date: date | None = None,
                 harvested_qty_kg: Decimal = Decimal("0.00"), status: str = "Planned"):
        self._cycle_id = cycle_id
        self._plot_id = plot_id
        self._crop_id = crop_id
        self._start_date = start_date
        self._expected_harvest_date = expected_harvest_date
        self._actual_harvest_date = actual_harvest_date
        self._harvested_qty_kg = harvested_qty_kg
        self._status = status

    @property
    def cycle_id(self) -> int:
        return self._cycle_id

    @cycle_id.setter
    def cycle_id(self, value: int) -> None:
        self._cycle_id = value

    @property
    def plot_id(self) -> int:
        return self._plot_id

    @plot_id.setter
    def plot_id(self, value: int) -> None:
        self._plot_id = value

    @property
    def crop_id(self) -> int:
        return self._crop_id

    @crop_id.setter
    def crop_id(self, value: int) -> None:
        self._crop_id = value

    @property
    def start_date(self) -> date | None:
        return self._start_date

    @start_date.setter
    def start_date(self, value: date | None) -> None:
        self._start_date = value

    @property
    def expected_harvest_date(self) -> date | None:
        return self._expected_harvest_date

    @expected_harvest_date.setter
    def expected_harvest_date(self, value: date | None) -> None:
        self._expected_harvest_date = value

    @property
    def actual_harvest_date(self) -> date | None:
        return self._actual_harvest_date

    @actual_harvest_date.setter
    def actual_harvest_date(self, value: date | None) -> None:
        self._actual_harvest_date = value

    @property
    def harvested_qty_kg(self) -> Decimal:
        return self._harvested_qty_kg

    @harvested_qty_kg.setter
    def harvested_qty_kg(self, value: Decimal) -> None:
        self._harvested_qty_kg = value

    @property
    def status(self) -> str:
        return self._status

    @status.setter
    def status(self, value: str) -> None:
        self._status = value


class CycleInputUsage:
    def __init__(self, usage_id: int = 0, cycle_id: int = 0, input_id: int = 0,
                 quantity_used: Decimal = Decimal("0.00"), total_cost: Decimal = Decimal("0.00"),
                 usage_date: date | None = None):
        self._usage_id = usage_id
        self._cycle_id = cycle_id
        self._input_id = input_id
        self._quantity_used = quantity_used
        self._total_cost = total_cost
        self._usage_date = usage_date

    @property
    def usage_id(self) -> int:
        return self._usage_id

    @usage_id.setter
    def usage_id(self, value: int) -> None:
        self._usage_id = value

    @property
    def cycle_id(self) -> int:
        return self._cycle_id

    @cycle_id.setter
    def cycle_id(self, value: int) -> None:
        self._cycle_id = value

    @property
    def input_id(self) -> int:
        return self._input_id

    @input_id.setter
    def input_id(self, value: int) -> None:
        self._input_id = value

    @property
    def quantity_used(self) -> Decimal:
        return self._quantity_used

    @quantity_used.setter
    def quantity_used(self, value: Decimal) -> None:
        self._quantity_used = value

    @property
    def total_cost(self) -> Decimal:
        return self._total_cost

    @total_cost.setter
    def total_cost(self, value: Decimal) -> None:
        self._total_cost = value

    @property
    def usage_date(self) -> date | None:
        return self._usage_date

    @usage_date.setter
    def usage_date(self, value: date | None) -> None:
        self._usage_date = value


class ProduceLot:
    def __init__(self, lot_id: int = 0, cycle_id: int = 0,
                 lot_qty_kg: Decimal = Decimal("0.00"),
                 reserve_price_per_kg: Decimal = Decimal("0.00"), is_sold: bool = False):
        self._lot_id = lot_id
        self._cycle_id = cycle_id
        self._lot_qty_kg = lot_qty_kg
        self._reserve_price_per_kg = reserve_price_per_kg
        self._is_sold = is_sold

    @property
    def lot_id(self) -> int:
        return self._lot_id

    @lot_id.setter
    def lot_id(self, value: int) -> None:
        self._lot_id = value

    @property
    def cycle_id(self) -> int:
        return self._cycle_id

    @cycle_id.setter
    def cycle_id(self, value: int) -> None:
        self._cycle_id = value

    @property
    def lot_qty_kg(self) -> Decimal:
        return self._lot_qty_kg

    @lot_qty_kg.setter
    def lot_qty_kg(self, value: Decimal) -> None:
        self._lot_qty_kg = value

    @property
    def reserve_price_per_kg(self) -> Decimal:
        return self._reserve_price_per_kg

    @reserve_price_per_kg.setter
    def reserve_price_per_kg(self, value: Decimal) -> None:
        self._reserve_price_per_kg = value

    @property
    def is_sold(self) -> bool:
        return self._is_sold

    @is_sold.setter
    def is_sold(self, value: bool) -> None:
        self._is_sold = value


class Buyer:
    def __init__(self, buyer_id: int = 0, buyer_name: str = "", contact_email: str = ""):
        self._buyer_id = buyer_id
        self._buyer_name = buyer_name
        self._contact_email = contact_email

    @property
    def buyer_id(self) -> int:
        return self._buyer_id

    @buyer_id.setter
    def buyer_id(self, value: int) -> None:
        self._buyer_id = value

    @property
    def buyer_name(self) -> str:
        return self._buyer_name

    @buyer_name.setter
    def buyer_name(self, value: str) -> None:
        self._buyer_name = value

    @property
    def contact_email(self) -> str:
        return self._contact_email

    @contact_email.setter
    def contact_email(self, value: str) -> None:
        self._contact_email = value


class Sale:
    def __init__(self, sale_id: int = 0, lot_id: int = 0, buyer_id: int = 0,
                 sale_price_per_kg: Decimal = Decimal("0.00"),
                 commission_amount: Decimal = Decimal("0.00"), sale_date: date | None = None):
        self._sale_id = sale_id
        self._lot_id = lot_id
        self._buyer_id = buyer_id
        self._sale_price_per_kg = sale_price_per_kg
        self._commission_amount = commission_amount
        self._sale_date = sale_date

    @property
    def sale_id(self) -> int:
        return self._sale_id

    @sale_id.setter
    def sale_id(self, value: int) -> None:
        self._sale_id = value

    @property
    def lot_id(self) -> int:
        return self._lot_id

    @lot_id.setter
    def lot_id(self, value: int) -> None:
        self._lot_id = value

    @property
    def buyer_id(self) -> int:
        return self._buyer_id

    @buyer_id.setter
    def buyer_id(self, value: int) -> None:
        self._buyer_id = value

    @property
    def sale_price_per_kg(self) -> Decimal:
        return self._sale_price_per_kg

    @sale_price_per_kg.setter
    def sale_price_per_kg(self, value: Decimal) -> None:
        self._sale_price_per_kg = value

    @property
    def commission_amount(self) -> Decimal:
        return self._commission_amount

    @commission_amount.setter
    def commission_amount(self, value: Decimal) -> None:
        self._commission_amount = value

    @property
    def sale_date(self) -> date | None:
        return self._sale_date

    @sale_date.setter
    def sale_date(self, value: date | None) -> None:
        self._sale_date = value