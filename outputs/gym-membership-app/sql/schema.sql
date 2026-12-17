-- Gym Membership Management and Attendance Analytics System
-- MySQL 8.0 schema. Run this file first.
CREATE DATABASE IF NOT EXISTS gym_management CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci;
USE gym_management;

DROP VIEW IF EXISTS Active_Members_View;
DROP VIEW IF EXISTS Monthly_Attendance_View;
DROP VIEW IF EXISTS Membership_Revenue_View;
DROP PROCEDURE IF EXISTS RegisterMember;
DROP PROCEDURE IF EXISTS RecordAttendance;
DROP PROCEDURE IF EXISTS MonthlyAttendanceReport;
DROP TRIGGER IF EXISTS before_payment_insert;
DROP TRIGGER IF EXISTS before_payment_update;
DROP TRIGGER IF EXISTS before_attendance_insert;
DROP TRIGGER IF EXISTS before_membership_update;

CREATE TABLE Admin (
  admin_id INT AUTO_INCREMENT PRIMARY KEY,
  username VARCHAR(60) NOT NULL UNIQUE,
  password_hash VARCHAR(255) NOT NULL,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE Member (
  member_id INT AUTO_INCREMENT PRIMARY KEY,
  full_name VARCHAR(120) NOT NULL,
  gender ENUM('Female','Male','Non-binary','Prefer not to say') NOT NULL DEFAULT 'Prefer not to say',
  date_of_birth DATE NULL,
  phone VARCHAR(20) NOT NULL UNIQUE,
  email VARCHAR(150) NULL UNIQUE,
  address VARCHAR(255) NULL,
  join_date DATE NOT NULL DEFAULT (CURRENT_DATE),
  status ENUM('Active','Inactive') NOT NULL DEFAULT 'Active',
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  INDEX idx_member_name (full_name), INDEX idx_member_status (status)
);
-- Separate 1:1 credential relation keeps authentication data out of the profile row.
CREATE TABLE Member_Account (
  member_id INT PRIMARY KEY,
  username VARCHAR(60) NOT NULL UNIQUE,
  password_hash VARCHAR(255) NOT NULL,
  CONSTRAINT fk_member_account_member FOREIGN KEY(member_id) REFERENCES Member(member_id) ON UPDATE CASCADE ON DELETE CASCADE
);
CREATE TABLE Membership_Plan (
  plan_id INT AUTO_INCREMENT PRIMARY KEY,
  plan_name VARCHAR(80) NOT NULL UNIQUE,
  duration_months TINYINT UNSIGNED NOT NULL,
  price DECIMAL(10,2) NOT NULL,
  description VARCHAR(255) NULL,
  CONSTRAINT chk_plan_duration CHECK (duration_months BETWEEN 1 AND 36),
  CONSTRAINT chk_plan_price CHECK (price > 0)
);
CREATE TABLE Membership (
  membership_id INT AUTO_INCREMENT PRIMARY KEY,
  member_id INT NOT NULL,
  plan_id INT NOT NULL,
  start_date DATE NOT NULL,
  end_date DATE NOT NULL,
  membership_status ENUM('Active','Expired','Cancelled') NOT NULL DEFAULT 'Active',
  CONSTRAINT fk_membership_member FOREIGN KEY(member_id) REFERENCES Member(member_id) ON UPDATE CASCADE ON DELETE RESTRICT,
  CONSTRAINT fk_membership_plan FOREIGN KEY(plan_id) REFERENCES Membership_Plan(plan_id) ON UPDATE CASCADE ON DELETE RESTRICT,
  CONSTRAINT chk_membership_dates CHECK (end_date >= start_date),
  INDEX idx_membership_dates (start_date,end_date), INDEX idx_membership_end_date (end_date), INDEX idx_membership_status_end (membership_status,end_date), INDEX idx_membership_member (member_id), INDEX idx_membership_plan (plan_id)
);
CREATE TABLE Payment (
  payment_id INT AUTO_INCREMENT PRIMARY KEY,
  membership_id INT NOT NULL,
  amount DECIMAL(10,2) NOT NULL,
  payment_date DATE NOT NULL DEFAULT (CURRENT_DATE),
  payment_method ENUM('Cash','Card','UPI','Bank Transfer') NOT NULL,
  payment_status ENUM('Successful','Pending','Failed') NOT NULL DEFAULT 'Pending',
  transaction_reference VARCHAR(100) NULL UNIQUE,
  CONSTRAINT fk_payment_membership FOREIGN KEY(membership_id) REFERENCES Membership(membership_id) ON UPDATE CASCADE ON DELETE RESTRICT,
  CONSTRAINT chk_payment_amount CHECK (amount > 0),
  INDEX idx_payment_date_status (payment_date,payment_status), INDEX idx_payment_status_date (payment_status,payment_date)
);
CREATE TABLE Attendance (
  attendance_id INT AUTO_INCREMENT PRIMARY KEY,
  member_id INT NOT NULL,
  check_in DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  check_out DATETIME NULL,
  attendance_date DATE NOT NULL DEFAULT (CURRENT_DATE),
  CONSTRAINT fk_attendance_member FOREIGN KEY(member_id) REFERENCES Member(member_id) ON UPDATE CASCADE ON DELETE RESTRICT,
  CONSTRAINT uq_attendance_member_day UNIQUE(member_id,attendance_date),
  CONSTRAINT chk_attendance_times CHECK (check_out IS NULL OR check_out >= check_in),
  INDEX idx_attendance_date (attendance_date)
);
CREATE TABLE Trainer (
  trainer_id INT AUTO_INCREMENT PRIMARY KEY,
  trainer_name VARCHAR(120) NOT NULL,
  specialization VARCHAR(120) NOT NULL,
  phone VARCHAR(20) NOT NULL UNIQUE,
  salary DECIMAL(10,2) NOT NULL,
  CONSTRAINT chk_trainer_salary CHECK (salary >= 0)
);
CREATE TABLE Training_Assignment (
  assignment_id INT AUTO_INCREMENT PRIMARY KEY,
  member_id INT NOT NULL,
  trainer_id INT NOT NULL,
  assigned_date DATE NOT NULL DEFAULT (CURRENT_DATE),
  assignment_status ENUM('Active','Completed','Cancelled') NOT NULL DEFAULT 'Active',
  CONSTRAINT fk_assignment_member FOREIGN KEY(member_id) REFERENCES Member(member_id) ON UPDATE CASCADE ON DELETE RESTRICT,
  CONSTRAINT fk_assignment_trainer FOREIGN KEY(trainer_id) REFERENCES Trainer(trainer_id) ON UPDATE CASCADE ON DELETE RESTRICT,
  INDEX idx_assignment_member (member_id), INDEX idx_assignment_trainer (trainer_id), INDEX idx_assignment_status_date (assignment_status,assigned_date)
);

DELIMITER $$
CREATE TRIGGER before_payment_insert BEFORE INSERT ON Payment FOR EACH ROW
BEGIN IF NEW.amount <= 0 THEN SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='Payment amount must be positive'; END IF; END$$
CREATE TRIGGER before_payment_update BEFORE UPDATE ON Payment FOR EACH ROW
BEGIN IF NEW.amount <= 0 THEN SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='Payment amount must be positive'; END IF; END$$
CREATE TRIGGER before_attendance_insert BEFORE INSERT ON Attendance FOR EACH ROW
BEGIN
  IF EXISTS(SELECT 1 FROM Attendance WHERE member_id=NEW.member_id AND attendance_date=NEW.attendance_date) THEN
    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT='Member already has an attendance record for this date';
  END IF;
END$$
CREATE TRIGGER before_membership_update BEFORE UPDATE ON Membership FOR EACH ROW
BEGIN
  IF NEW.membership_status <> 'Cancelled' THEN
    SET NEW.membership_status = IF(NEW.end_date < CURDATE(),'Expired','Active');
  END IF;
END$$
CREATE PROCEDURE RegisterMember(
  IN p_name VARCHAR(120), IN p_gender VARCHAR(30), IN p_dob DATE,
  IN p_phone VARCHAR(20), IN p_email VARCHAR(150), IN p_address VARCHAR(255),
  OUT p_member_id INT
)
BEGIN
  INSERT INTO Member(full_name,gender,date_of_birth,phone,email,address,join_date,status)
  VALUES(p_name,p_gender,p_dob,p_phone,p_email,p_address,CURDATE(),'Active');
  SET p_member_id=LAST_INSERT_ID();
END$$
CREATE PROCEDURE RecordAttendance(IN p_member_id INT)
BEGIN
  INSERT INTO Attendance(member_id,check_in,attendance_date) VALUES(p_member_id,NOW(),CURDATE());
END$$
CREATE PROCEDURE MonthlyAttendanceReport(IN p_year INT, IN p_month INT)
BEGIN
  SELECT m.member_id,m.full_name,COUNT(a.attendance_id) visit_count
  FROM Member m LEFT JOIN Attendance a ON a.member_id=m.member_id
    AND YEAR(a.attendance_date)=p_year AND MONTH(a.attendance_date)=p_month
  GROUP BY m.member_id,m.full_name ORDER BY visit_count DESC,m.full_name;
END$$
DELIMITER ;

CREATE OR REPLACE VIEW Active_Members_View AS
SELECT m.member_id,m.full_name,m.phone,m.email,ms.membership_id,p.plan_name,ms.start_date,ms.end_date
FROM Member m JOIN Membership ms ON ms.member_id=m.member_id
JOIN Membership_Plan p ON p.plan_id=ms.plan_id
WHERE m.status='Active' AND ms.membership_status='Active' AND CURDATE() BETWEEN ms.start_date AND ms.end_date;

CREATE OR REPLACE VIEW Monthly_Attendance_View AS
SELECT YEAR(attendance_date) attendance_year,MONTH(attendance_date) attendance_month,
  DATE_FORMAT(attendance_date,'%Y-%m') AS attendance_period,COUNT(*) AS attendance_count,
  COUNT(DISTINCT member_id) AS unique_member_count
FROM Attendance GROUP BY YEAR(attendance_date),MONTH(attendance_date),DATE_FORMAT(attendance_date,'%Y-%m');

CREATE OR REPLACE VIEW Membership_Revenue_View AS
SELECT YEAR(payment_date) revenue_year,MONTH(payment_date) revenue_month,
  DATE_FORMAT(payment_date,'%Y-%m') AS revenue_period,SUM(amount) AS revenue,
  COUNT(*) AS successful_payment_count
FROM Payment WHERE payment_status='Successful'
GROUP BY YEAR(payment_date),MONTH(payment_date),DATE_FORMAT(payment_date,'%Y-%m');
