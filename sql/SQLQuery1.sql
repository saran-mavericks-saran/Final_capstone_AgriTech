create database AgriTech
use AgriTech
create table Farmers(
farmer_id int primary key identity(1,1),
farmer_name varchar(50) not null,
phone_number varchar(15) unique not null,
village varchar(50) not null
)

create table Plots(
plot_id int primary key identity(1,1),
farmer_id int foreign key references Farmers(farmer_id),
plot_name varchar (50) not null,
area_acers decimal(10, 2) not null check (area_acers > 0)
)

create table Crop(
crop_id int identity(1,1) primary key, 
crop_name varchar(40) not null,
variety varchar(40) not null
)

create table Inputs(
input_id int primary key identity(1,1),
input_name varchar(40) not null,
category varchar(40) not null,
is_restricted BIT not null default 0,
unit_cost decimal(12, 2) not null,
);


create table Buyers(
buyer_id int identity(1,1) primary key,
buyer_name varchar(50) not null,
buyer_email varchar(200) not null unique
);

CREATE TABLE CropCycles (
    cycle_id INT IDENTITY(1,1) PRIMARY KEY,
    plot_id INT NOT NULL FOREIGN KEY REFERENCES Plots(plot_id),
    crop_id INT NOT NULL FOREIGN KEY REFERENCES Crop(crop_id),
    start_date DATE NOT NULL,
    expected_harvest_date DATE NOT NULL,
    actual_harvest_date DATE NULL,
    harvested_qty_kg DECIMAL(12, 2) DEFAULT 0,
    status VARCHAR(20) NOT NULL DEFAULT 'Planned' -- Planned, Sown, Harvested, Sold
);

CREATE TABLE CycleInputUsage (
    usage_id INT IDENTITY(1,1) PRIMARY KEY,
    cycle_id INT NOT NULL FOREIGN KEY REFERENCES CropCycles(cycle_id),
    input_id INT NOT NULL FOREIGN KEY REFERENCES Inputs(input_id),
    quantity_used DECIMAL(10, 2) NOT NULL,
    total_cost DECIMAL(12, 2) NOT NULL,
    usage_date DATE NOT NULL
);

CREATE TABLE ProduceLots (
    lot_id INT IDENTITY(1,1) PRIMARY KEY,
    cycle_id INT NOT NULL FOREIGN KEY REFERENCES CropCycles(cycle_id),
    lot_qty_kg DECIMAL(12, 2) NOT NULL,
    reserve_price_per_kg DECIMAL(12, 2) NOT NULL,
    is_sold BIT NOT NULL DEFAULT 0
);

CREATE TABLE Sales (
    sale_id INT IDENTITY(1,1) PRIMARY KEY,
    lot_id INT UNIQUE NOT NULL FOREIGN KEY REFERENCES ProduceLots(lot_id),
    buyer_id INT NOT NULL FOREIGN KEY REFERENCES Buyers(buyer_id),
    sale_price_per_kg DECIMAL(12, 2) NOT NULL,
    commission_amount DECIMAL(12, 2) NOT NULL,
    sale_date DATE NOT NULL
);

--USE AgriTech;
--GO

CREATE OR ALTER VIEW dbo.vw_CycleFinancials AS
SELECT
    cc.cycle_id,
    c.crop_name,
    p.area_acers,
    cc.harvested_qty_kg,
    ISNULL((SELECT SUM(ciu.total_cost)
            FROM dbo.CycleInputUsage ciu
            WHERE ciu.cycle_id = cc.cycle_id), 0) AS total_input_cost,
    ISNULL((SELECT SUM(s.sale_price_per_kg * pl.lot_qty_kg)
            FROM dbo.Sales s
            JOIN dbo.ProduceLots pl ON s.lot_id = pl.lot_id
            WHERE pl.cycle_id = cc.cycle_id), 0) AS total_revenue,
    ISNULL((SELECT SUM(s.commission_amount)
            FROM dbo.Sales s
            JOIN dbo.ProduceLots pl ON s.lot_id = pl.lot_id
            WHERE pl.cycle_id = cc.cycle_id), 0) AS total_commission
FROM dbo.CropCycles cc
JOIN dbo.Crop c ON cc.crop_id = c.crop_id
JOIN dbo.Plots p ON cc.plot_id = p.plot_id;
--GO


-- ============================================================
-- 1. MASTER TABLES (5+ rows each)
-- ============================================================

-- Farmers (5 rows)
INSERT INTO dbo.Farmers (farmer_name, phone_number, village) VALUES
('Karthik Raja',   '9876543210', 'Chengam'),
('Senthil Kumar',  '9876543211', 'Polur'),
('Meena Devi',     '9876543212', 'Tiruvannamalai'),
('Muruganandam S', '9876543213', 'Pudhupalayam'),
('Lakshmi Narayanan', '9876543214', 'Vellore');

-- Crop (5 rows - note singular table name dbo.Crop)
INSERT INTO dbo.Crop (crop_name, variety) VALUES
('Paddy',     'Ponni'),
('Groundnut', 'TMV-7'),
('Sugarcane', 'Co-86032'),
('Turmeric',  'Erode Local'),
('Tomato',    'PKM-1');

-- Inputs (6 rows - 2 are restricted pesticides for BR2 / Demo A1)
INSERT INTO dbo.Inputs (input_name, category, is_restricted, unit_cost) VALUES
('Ponni Certified Seed', 'Seed',       0,  450.00),
('Urea Fertilizer',      'Fertilizer', 0,  320.00),
('Neem Oil Organic',     'Pesticide',  0,  380.00),
('DAP Granules',         'Fertilizer', 0,  650.00),
('Chlorpyrifos 20% EC',  'Pesticide',  1,  950.00), -- Restricted (BR2)
('Monocrotophos 36%',    'Pesticide',  1, 1100.00); -- Restricted (BR2)

-- Buyers (5 rows)
INSERT INTO dbo.Buyers (buyer_name, buyer_email) VALUES
('Kaveri Agro Exports',  'orders@kaveriagro.in'),
('FreshMart Wholesale',  'buying@freshmart.in'),
('GreenLeaf Organics',   'procurement@greenleaf.in'),
('Southern Grain Mills', 'supply@southerngrains.in'),
('Tamil Nadu Mandi Co',  'trade@tnmandi.in');

-- Plots (6 rows - note exact spelling area_acers)
INSERT INTO dbo.Plots (farmer_id, plot_name, area_acers) VALUES
(1, 'East River Field',  4.50),
(1, 'West Hill Plot',    2.50),
(2, 'North Canal Farm',  5.00),
(3, 'Red Soil Block A',  3.00),
(4, 'South Garden Plot', 2.00),
(5, 'Valley Acreage',    6.00);

-- ============================================================
-- 2. CROP CYCLES (6 rows across Planned, Sown, Harvested, Sold)
-- ============================================================
INSERT INTO dbo.CropCycles (plot_id, crop_id, start_date, expected_harvest_date, actual_harvest_date, harvested_qty_kg, status) VALUES
(1, 1, '2026-01-10', '2026-04-20', '2026-04-18', 4200.00, 'Sold'),       -- Cycle 1 (Paddy)
(2, 2, '2026-02-01', '2026-05-15', '2026-05-14', 1800.00, 'Sold'),       -- Cycle 2 (Groundnut)
(3, 3, '2026-01-05', '2026-06-30', '2026-06-28', 8500.00, 'Sold'),       -- Cycle 3 (Sugarcane)
(4, 4, '2026-03-01', '2026-08-20', '2026-08-18', 2100.00, 'Harvested'),  -- Cycle 4 (Turmeric - ready for Demo A2)
(5, 5, '2026-10-01', '2026-12-25', NULL,            0.00, 'Sown'),       -- Cycle 5 (Tomato - active for Demo A1)
(6, 1, '2026-11-01', '2027-02-20', NULL,            0.00, 'Planned');    -- Cycle 6 (Paddy - planned)

-- ============================================================
-- 3. TRANSACTION TABLES (15+ rows combined across usage/lots/sales)
-- ============================================================

-- CycleInputUsage (9 rows - junction table between CropCycles & Inputs)
INSERT INTO dbo.CycleInputUsage (cycle_id, input_id, quantity_used, total_cost, usage_date) VALUES
(1, 1, 10.00, 4500.00, '2026-01-12'),
(1, 2,  8.00, 2560.00, '2026-02-10'),
(1, 3,  4.00, 1520.00, '2026-03-15'),
(2, 4,  5.00, 3250.00, '2026-02-20'),
(2, 5,  2.00, 1900.00, '2026-04-20'), -- Safe (>14 days before 2026-05-15)
(3, 2, 15.00, 4800.00, '2026-02-15'),
(3, 4, 10.00, 6500.00, '2026-04-01'),
(4, 3,  6.00, 2280.00, '2026-05-10'),
(5, 2,  3.00,  960.00, '2026-10-20');

-- ProduceLots (5 rows)
INSERT INTO dbo.ProduceLots (cycle_id, lot_qty_kg, reserve_price_per_kg, is_sold) VALUES
(1, 2500.00, 24.00, 1), -- Lot 1 (Sold)
(1, 1700.00, 22.00, 1), -- Lot 2 (Sold)
(2, 1800.00, 58.00, 1), -- Lot 3 (Sold)
(3, 8500.00,  4.00, 1), -- Lot 4 (Sold)
(4, 1000.00, 85.00, 0); -- Lot 5 (Unsold - ready to sell in demo!)

-- Sales (4 rows)
INSERT INTO dbo.Sales (lot_id, buyer_id, sale_price_per_kg, commission_amount, sale_date) VALUES
(1, 1, 28.00, 1500.00, '2026-04-22'),
(2, 4, 25.00,  850.00, '2026-04-25'),
(3, 2, 65.00, 2000.00, '2026-05-18'),
(4, 5,  5.20, 1200.00, '2026-07-02');
GO

