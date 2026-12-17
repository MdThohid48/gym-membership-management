USE gym_management;
-- Deterministic teaching dataset. Dates are relative to the import date.
INSERT INTO Admin(username,password_hash) VALUES
('admin','scrypt:32768:8:1$kz6qzh6IEvl3A8q5$55228b8ab217c88c662b542bb4dafa44f90c49bb070dde8673dd71fc5d049de65c2551e5d1d6a0ab93db3db06da7ca07a55499b71ed7a638f2fa85e04d32239f');

INSERT INTO Membership_Plan(plan_name,duration_months,price,description) VALUES
('Monthly',1,1200.00,'Flexible gym access for one month'),
('Quarterly',3,3200.00,'Three-month access with a small saving'),
('Half Year',6,5900.00,'Six-month gym membership'),
('Annual',12,10800.00,'Best value full-year membership');

INSERT INTO Member(full_name,gender,date_of_birth,phone,email,address,join_date,status) VALUES
('Aarav Sharma','Male','1998-02-12','9000000001','aarav@example.com','Pune','2025-04-03','Active'),
('Aisha Khan','Female','2000-07-28','9000000002','aisha@example.com','Pune','2025-05-12','Active'),
('Rohan Patel','Male','1996-11-04','9000000003','rohan@example.com','Mumbai','2025-06-20','Active'),
('Mira Iyer','Female','1999-03-17','9000000004','mira@example.com','Pune','2025-07-05','Active'),
('Kabir Mehta','Male','1997-08-22','9000000005','kabir@example.com','Nashik','2025-07-19','Active'),
('Ananya Das','Female','2001-01-09','9000000006','ananya@example.com','Pune','2025-08-11','Active'),
('Dev Malhotra','Male','1995-12-01','9000000007','dev@example.com','Mumbai','2025-08-30','Active'),
('Sara Thomas','Female','1998-06-14','9000000008','sara@example.com','Pune','2025-09-02','Active'),
('Ishaan Rao','Male','2002-09-26','9000000009','ishaan@example.com','Pune','2025-09-18','Active'),
('Priya Nair','Female','1997-04-06','9000000010','priya@example.com','Thane','2025-09-27','Active'),
('Arjun Verma','Male','1994-10-31','9000000011','arjun@example.com','Pune','2025-10-01','Active'),
('Zoya Siddiqui','Female','2000-02-20','9000000012','zoya@example.com','Mumbai','2025-10-08','Active'),
('Neil Fernandes','Male','1999-05-25','9000000013','neil@example.com','Pune','2025-10-22','Active'),
('Riya Kapoor','Female','2001-11-12','9000000014','riya@example.com','Pune','2025-11-03','Active'),
('Aditya Joshi','Male','1996-01-16','9000000015','aditya@example.com','Nashik','2025-11-21','Active'),
('Tara Bose','Female','1998-08-08','9000000016','tara@example.com','Pune','2025-12-02','Active'),
('Vihaan Shah','Male','2000-03-30','9000000017','vihaan@example.com','Mumbai','2025-12-18','Active'),
('Ira Menon','Female','1995-07-07','9000000018','ira@example.com','Pune','2026-01-04','Active'),
('Reyansh Gupta','Male','1997-09-19','9000000019','reyansh@example.com','Pune','2026-01-16','Active'),
('Meera Kulkarni','Female','2002-04-23','9000000020','meera@example.com','Pune','2026-01-29','Active'),
('Samir Roy','Male','1993-12-15','9000000021','samir@example.com','Mumbai','2026-02-07','Active'),
('Nisha Pillai','Female','1999-10-02','9000000022','nisha@example.com','Pune','2026-02-18','Active'),
('Kunal Bhat','Male','1998-05-11','9000000023','kunal@example.com','Pune','2026-03-01','Active'),
('Diya Sethi','Female','2001-06-03','9000000024','diya@example.com','Thane','2026-03-11','Active'),
('Om Prakash','Male','1996-02-27','9000000025','om@example.com','Pune','2026-03-23','Active'),
('Lavanya Reddy','Female','1997-12-09','9000000026','lavanya@example.com','Pune','2026-04-02','Active'),
('Yash Chawla','Male','2000-08-18','9000000027','yash@example.com','Mumbai','2026-04-16','Active'),
('Pooja Ghosh','Female','1994-09-05','9000000028','pooja@example.com','Pune','2026-05-01','Active'),
('Dhruv Jain','Male','2001-03-13','9000000029','dhruv@example.com','Pune','2026-05-14','Active'),
('Sana Ali','Female','1998-11-21','9000000030','sana@example.com','Pune','2026-06-06','Active');

-- Demo member portal accounts: username is the member phone; change the shared demo password.
INSERT INTO Member_Account(member_id,username,password_hash)
SELECT member_id,phone,'scrypt:32768:8:1$u3Dk2Wh7oPjOtbID$5944862a23d981cb473c70fbe029adf43a3996145cba3ac7541fdfc0b4d8c956fb6055b4e8d59db76b248241a931addd0b9b2dd138638d559b40b722be583fbd'
FROM Member;

-- 40 memberships. Records 1-30 are current or recently expired; 31-40 add history.
INSERT INTO Membership(member_id,plan_id,start_date,end_date,membership_status) VALUES
(1,4,DATE_SUB(CURDATE(),INTERVAL 2 MONTH),DATE_ADD(CURDATE(),INTERVAL 10 MONTH),'Active'),
(2,3,DATE_SUB(CURDATE(),INTERVAL 1 MONTH),DATE_ADD(CURDATE(),INTERVAL 5 MONTH),'Active'),
(3,2,DATE_SUB(CURDATE(),INTERVAL 1 MONTH),DATE_ADD(CURDATE(),INTERVAL 2 MONTH),'Active'),
(4,4,DATE_SUB(CURDATE(),INTERVAL 3 MONTH),DATE_ADD(CURDATE(),INTERVAL 9 MONTH),'Active'),
(5,3,DATE_SUB(CURDATE(),INTERVAL 7 MONTH),DATE_SUB(CURDATE(),INTERVAL 1 MONTH),'Expired'),
(6,4,DATE_SUB(CURDATE(),INTERVAL 5 MONTH),DATE_ADD(CURDATE(),INTERVAL 7 MONTH),'Active'),
(7,2,DATE_SUB(CURDATE(),INTERVAL 2 MONTH),DATE_ADD(CURDATE(),INTERVAL 1 MONTH),'Active'),
(8,3,DATE_SUB(CURDATE(),INTERVAL 4 MONTH),DATE_ADD(CURDATE(),INTERVAL 2 MONTH),'Active'),
(9,1,DATE_SUB(CURDATE(),INTERVAL 2 MONTH),DATE_SUB(CURDATE(),INTERVAL 1 MONTH),'Expired'),
(10,4,DATE_SUB(CURDATE(),INTERVAL 1 MONTH),DATE_ADD(CURDATE(),INTERVAL 11 MONTH),'Active'),
(11,3,DATE_SUB(CURDATE(),INTERVAL 6 MONTH),DATE_SUB(CURDATE(),INTERVAL 0 DAY),'Active'),
(12,2,DATE_SUB(CURDATE(),INTERVAL 1 MONTH),DATE_ADD(CURDATE(),INTERVAL 2 MONTH),'Active'),
(13,4,DATE_SUB(CURDATE(),INTERVAL 2 MONTH),DATE_ADD(CURDATE(),INTERVAL 10 MONTH),'Active'),
(14,1,DATE_SUB(CURDATE(),INTERVAL 20 DAY),DATE_ADD(CURDATE(),INTERVAL 10 DAY),'Active'),
(15,3,DATE_SUB(CURDATE(),INTERVAL 3 MONTH),DATE_ADD(CURDATE(),INTERVAL 3 MONTH),'Active'),
(16,2,DATE_SUB(CURDATE(),INTERVAL 3 MONTH),DATE_ADD(CURDATE(),INTERVAL 0 DAY),'Active'),
(17,4,DATE_SUB(CURDATE(),INTERVAL 4 MONTH),DATE_ADD(CURDATE(),INTERVAL 8 MONTH),'Active'),
(18,3,DATE_SUB(CURDATE(),INTERVAL 1 MONTH),DATE_ADD(CURDATE(),INTERVAL 5 MONTH),'Active'),
(19,2,DATE_SUB(CURDATE(),INTERVAL 5 MONTH),DATE_SUB(CURDATE(),INTERVAL 2 MONTH),'Expired'),
(20,4,DATE_SUB(CURDATE(),INTERVAL 1 MONTH),DATE_ADD(CURDATE(),INTERVAL 11 MONTH),'Active'),
(21,1,DATE_SUB(CURDATE(),INTERVAL 2 MONTH),DATE_SUB(CURDATE(),INTERVAL 1 MONTH),'Expired'),
(22,3,DATE_SUB(CURDATE(),INTERVAL 5 MONTH),DATE_ADD(CURDATE(),INTERVAL 1 MONTH),'Active'),
(23,2,DATE_SUB(CURDATE(),INTERVAL 1 MONTH),DATE_ADD(CURDATE(),INTERVAL 2 MONTH),'Active'),
(24,4,DATE_SUB(CURDATE(),INTERVAL 2 MONTH),DATE_ADD(CURDATE(),INTERVAL 10 MONTH),'Active'),
(25,3,DATE_SUB(CURDATE(),INTERVAL 2 MONTH),DATE_ADD(CURDATE(),INTERVAL 4 MONTH),'Active'),
(26,2,DATE_SUB(CURDATE(),INTERVAL 6 MONTH),DATE_SUB(CURDATE(),INTERVAL 3 MONTH),'Expired'),
(27,4,DATE_SUB(CURDATE(),INTERVAL 1 MONTH),DATE_ADD(CURDATE(),INTERVAL 11 MONTH),'Active'),
(28,1,DATE_SUB(CURDATE(),INTERVAL 1 MONTH),DATE_SUB(CURDATE(),INTERVAL 0 DAY),'Active'),
(29,3,DATE_SUB(CURDATE(),INTERVAL 1 MONTH),DATE_ADD(CURDATE(),INTERVAL 5 MONTH),'Active'),
(30,2,DATE_SUB(CURDATE(),INTERVAL 2 MONTH),DATE_ADD(CURDATE(),INTERVAL 1 MONTH),'Active'),
(1,2,DATE_SUB(CURDATE(),INTERVAL 14 MONTH),DATE_SUB(CURDATE(),INTERVAL 11 MONTH),'Expired'),
(2,1,DATE_SUB(CURDATE(),INTERVAL 15 MONTH),DATE_SUB(CURDATE(),INTERVAL 14 MONTH),'Expired'),
(3,3,DATE_SUB(CURDATE(),INTERVAL 18 MONTH),DATE_SUB(CURDATE(),INTERVAL 12 MONTH),'Expired'),
(4,1,DATE_SUB(CURDATE(),INTERVAL 16 MONTH),DATE_SUB(CURDATE(),INTERVAL 15 MONTH),'Expired'),
(5,4,DATE_SUB(CURDATE(),INTERVAL 24 MONTH),DATE_SUB(CURDATE(),INTERVAL 12 MONTH),'Expired'),
(6,1,DATE_SUB(CURDATE(),INTERVAL 20 MONTH),DATE_SUB(CURDATE(),INTERVAL 19 MONTH),'Expired'),
(7,3,DATE_SUB(CURDATE(),INTERVAL 19 MONTH),DATE_SUB(CURDATE(),INTERVAL 13 MONTH),'Expired'),
(8,2,DATE_SUB(CURDATE(),INTERVAL 16 MONTH),DATE_SUB(CURDATE(),INTERVAL 13 MONTH),'Expired'),
(10,1,DATE_SUB(CURDATE(),INTERVAL 14 MONTH),DATE_SUB(CURDATE(),INTERVAL 13 MONTH),'Expired'),
(12,4,DATE_SUB(CURDATE(),INTERVAL 24 MONTH),DATE_SUB(CURDATE(),INTERVAL 12 MONTH),'Expired');

-- 50 payment records, including pending and failed examples.
INSERT INTO Payment(membership_id,amount,payment_date,payment_method,payment_status,transaction_reference)
SELECT membership_id,CASE plan_id WHEN 1 THEN 1200 WHEN 2 THEN 3200 WHEN 3 THEN 5900 ELSE 10800 END,
       start_date,ELT(MOD(membership_id,4)+1,'Cash','Card','UPI','Bank Transfer'),
       CASE WHEN MOD(membership_id,10)=0 THEN 'Pending' WHEN MOD(membership_id,13)=0 THEN 'Failed' ELSE 'Successful' END,
       CONCAT('GYM-',LPAD(membership_id,5,'0'))
FROM Membership WHERE membership_id<=40;
INSERT INTO Payment(membership_id,amount,payment_date,payment_method,payment_status,transaction_reference) VALUES
(1,500.00,CURDATE(),'UPI','Successful','GYM-EXTRA-01'),(2,1000.00,CURDATE(),'Card','Pending','GYM-EXTRA-02'),
(3,1200.00,CURDATE(),'Cash','Successful','GYM-EXTRA-03'),(4,800.00,CURDATE(),'Bank Transfer','Successful','GYM-EXTRA-04'),
(6,1200.00,CURDATE(),'UPI','Successful','GYM-EXTRA-05'),(7,400.00,CURDATE(),'Card','Failed','GYM-EXTRA-06'),
(8,1000.00,CURDATE(),'Cash','Successful','GYM-EXTRA-07'),(10,1200.00,CURDATE(),'UPI','Successful','GYM-EXTRA-08'),
(12,800.00,CURDATE(),'Card','Successful','GYM-EXTRA-09'),(13,1200.00,CURDATE(),'UPI','Successful','GYM-EXTRA-10');

INSERT INTO Trainer(trainer_name,specialization,phone,salary) VALUES
('Vikram Sinha','Strength and conditioning','9110000001',42000),('Neha Kulkarni','Yoga and mobility','9110000002',38000),
('Rahul Dsouza','Functional training','9110000003',40000),('Kavya Menon','Weight management','9110000004',39000),
('Arif Hussain','Sports performance','9110000005',45000);
INSERT INTO Training_Assignment(member_id,trainer_id,assigned_date,assignment_status) VALUES
(1,1,CURDATE(),'Active'),(2,2,CURDATE(),'Active'),(3,3,CURDATE(),'Active'),(4,4,CURDATE(),'Active'),(5,5,CURDATE(),'Active'),
(6,1,DATE_SUB(CURDATE(),INTERVAL 10 DAY),'Active'),(7,2,DATE_SUB(CURDATE(),INTERVAL 12 DAY),'Active'),(8,3,DATE_SUB(CURDATE(),INTERVAL 14 DAY),'Active'),
(9,4,DATE_SUB(CURDATE(),INTERVAL 20 DAY),'Completed'),(10,5,DATE_SUB(CURDATE(),INTERVAL 25 DAY),'Active'),(11,1,DATE_SUB(CURDATE(),INTERVAL 30 DAY),'Active'),
(12,2,DATE_SUB(CURDATE(),INTERVAL 32 DAY),'Active'),(13,3,DATE_SUB(CURDATE(),INTERVAL 40 DAY),'Completed'),(14,4,DATE_SUB(CURDATE(),INTERVAL 45 DAY),'Active'),(15,5,DATE_SUB(CURDATE(),INTERVAL 50 DAY),'Active');

-- 100 check-in rows over the last eleven months; members 29 and 30 never attended.
INSERT INTO Attendance(member_id,check_in,check_out,attendance_date)
WITH RECURSIVE seq(n) AS (SELECT 1 UNION ALL SELECT n+1 FROM seq WHERE n<100)
SELECT 1+MOD(n*13,28),TIMESTAMP(DATE_SUB(CURDATE(),INTERVAL MOD(n*17,330) DAY),'06:30:00'),
       TIMESTAMP(DATE_SUB(CURDATE(),INTERVAL MOD(n*17,330) DAY),'08:00:00'),
       DATE_SUB(CURDATE(),INTERVAL MOD(n*17,330) DAY)
FROM seq;
