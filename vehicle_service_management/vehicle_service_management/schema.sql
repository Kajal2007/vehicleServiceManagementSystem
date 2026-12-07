-- Vehicle Service Management System - MySQL database script
-- Run:  mysql -u root -p < schema.sql

DROP DATABASE IF EXISTS vehicle_service_db;
CREATE DATABASE vehicle_service_db;
USE vehicle_service_db;

-- 1. Admin table
CREATE TABLE admin (
    admin_id   INT AUTO_INCREMENT PRIMARY KEY,
    username   VARCHAR(50)  NOT NULL UNIQUE,
    password   VARCHAR(64)  NOT NULL,          -- SHA-256 hash, not plain text
    full_name  VARCHAR(100) NOT NULL
);

-- 2. Customer table
CREATE TABLE customer (
    customer_id INT AUTO_INCREMENT PRIMARY KEY,
    name        VARCHAR(100) NOT NULL,
    phone       VARCHAR(15)  NOT NULL,
    email       VARCHAR(100),
    address     VARCHAR(255) NOT NULL
);

-- 3. Vehicle table (each vehicle belongs to one customer)
CREATE TABLE vehicle (
    vehicle_id     INT AUTO_INCREMENT PRIMARY KEY,
    customer_id    INT NOT NULL,
    vehicle_number VARCHAR(15) NOT NULL UNIQUE,
    brand          VARCHAR(50) NOT NULL,
    model          VARCHAR(50) NOT NULL,
    vehicle_type   VARCHAR(20) NOT NULL,
    year           INT NOT NULL,
    FOREIGN KEY (customer_id) REFERENCES customer(customer_id) ON DELETE CASCADE
);

-- 4. Service table (each service booking belongs to one vehicle)
CREATE TABLE service (
    service_id    INT AUTO_INCREMENT PRIMARY KEY,
    vehicle_id    INT NOT NULL,
    service_type  VARCHAR(50) NOT NULL,
    description   VARCHAR(255),
    service_date  DATE NOT NULL,
    status        VARCHAR(20) NOT NULL DEFAULT 'Pending',  -- Pending / In Progress / Completed
    labour_charge DECIMAL(10,2) NOT NULL DEFAULT 0,
    parts_charge  DECIMAL(10,2) NOT NULL DEFAULT 0,
    FOREIGN KEY (vehicle_id) REFERENCES vehicle(vehicle_id) ON DELETE CASCADE
);

-- Sample data
-- Admin login: username = admin, password = admin123
INSERT INTO admin (username, password, full_name)
VALUES ('admin', SHA2('admin123', 256), 'Service Admin');

INSERT INTO customer (name, phone, email, address) VALUES
('Rahul Sharma',  '9876543210', 'rahul@example.com',  'Saheed Nagar, Bhubaneswar'),
('Priya Das',     '9123456780', 'priya@example.com',  'Patia, Bhubaneswar'),
('Amit Patra',    '9988776655', 'amit@example.com',   'Jaydev Vihar, Bhubaneswar'),
('Sneha Mishra',  '9090909090', 'sneha@example.com',  'Khandagiri, Bhubaneswar'),
('Manoj Nayak',   '9812345670', NULL,                 'Nayapalli, Bhubaneswar');

INSERT INTO vehicle (customer_id, vehicle_number, brand, model, vehicle_type, year) VALUES
(1, 'OD02AB1234', 'Maruti',  'Swift',    'Car',     2019),
(1, 'OD02CD5678', 'Honda',   'Activa',   'Scooter', 2021),
(2, 'OD33EF4321', 'Hyundai', 'i20',      'Car',     2020),
(3, 'OD05GH8765', 'Royal Enfield', 'Classic 350', 'Bike', 2022),
(4, 'OD02JK1111', 'Tata',    'Nexon',    'Car',     2023),
(5, 'OD14LM2222', 'Hero',    'Splendor', 'Bike',    2018);

INSERT INTO service (vehicle_id, service_type, description, service_date, status, labour_charge, parts_charge) VALUES
(1, 'General Service',   'Routine 10,000 km service',      '2026-11-10', 'Completed',   800.00, 1200.00),
(2, 'Oil Change',        'Engine oil and filter change',   '2026-11-15', 'Completed',   200.00,  450.00),
(3, 'Brake Repair',      'Front brake pads replacement',   '2026-11-20', 'In Progress', 500.00, 1800.00),
(4, 'Wheel Alignment',   'Vibration at high speed',        '2026-11-24', 'Pending',       0.00,    0.00),
(5, 'AC Service',        'AC not cooling properly',        '2026-11-25', 'Pending',       0.00,    0.00),
(6, 'Battery Replacement','Battery not holding charge',    '2026-11-18', 'Completed',   100.00, 2200.00);
