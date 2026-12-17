USE gym_management;
-- Basic SELECT, WHERE, ORDER BY and DISTINCT
SELECT DISTINCT gender FROM Member ORDER BY gender;
SELECT member_id,full_name,phone FROM Member WHERE status='Active' ORDER BY full_name;
-- UPDATE and safe logical DELETE/deactivation
UPDATE Member SET address='Updated address' WHERE member_id=1;
UPDATE Member SET status='Inactive' WHERE member_id=1;
-- DELETE example for a disposable assignment row (foreign-key-safe child record)
DELETE FROM Training_Assignment WHERE assignment_id=15;
-- INNER JOIN and multi-table join
SELECT m.full_name,p.plan_name,ms.start_date,ms.end_date
FROM Membership ms INNER JOIN Member m ON m.member_id=ms.member_id
INNER JOIN Membership_Plan p ON p.plan_id=ms.plan_id;
-- LEFT JOIN: members who have never attended
SELECT m.member_id,m.full_name FROM Member m LEFT JOIN Attendance a ON a.member_id=m.member_id WHERE a.attendance_id IS NULL;
-- Members whose attendance is above the average attendance per attending member
SELECT m.member_id,m.full_name,COUNT(*) visits FROM Member m JOIN Attendance a ON a.member_id=m.member_id
GROUP BY m.member_id,m.full_name HAVING COUNT(*)>(SELECT AVG(member_visits) FROM (SELECT COUNT(*) member_visits FROM Attendance GROUP BY member_id) x);
-- Members with membership plans above average plan price
SELECT DISTINCT m.member_id,m.full_name,p.plan_name,p.price FROM Member m
JOIN Membership ms ON ms.member_id=m.member_id JOIN Membership_Plan p ON p.plan_id=ms.plan_id
WHERE p.price>(SELECT AVG(price) FROM Membership_Plan);
-- Membership expiring within seven days
SELECT m.full_name,p.plan_name,ms.end_date FROM Membership ms JOIN Member m ON m.member_id=ms.member_id
JOIN Membership_Plan p ON p.plan_id=ms.plan_id WHERE ms.end_date BETWEEN CURDATE() AND DATE_ADD(CURDATE(),INTERVAL 7 DAY);
-- Aggregates, GROUP BY and HAVING
SELECT plan_id,COUNT(*) membership_count,MIN(start_date) first_start,MAX(end_date) last_end
FROM Membership GROUP BY plan_id HAVING COUNT(*)>=2 ORDER BY membership_count DESC;
SELECT payment_method,SUM(amount) revenue,AVG(amount) average_payment,COUNT(*) payment_count
FROM Payment WHERE payment_status='Successful' GROUP BY payment_method;
-- Views
SELECT * FROM Active_Members_View;
SELECT * FROM Monthly_Attendance_View ORDER BY attendance_period DESC;
SELECT * FROM Membership_Revenue_View ORDER BY revenue_period DESC;
-- Procedures
CALL MonthlyAttendanceReport(YEAR(CURDATE()),MONTH(CURDATE()));
-- Transaction example: all-or-nothing plan assignment and payment
START TRANSACTION;
INSERT INTO Membership(member_id,plan_id,start_date,end_date,membership_status)
VALUES(1,1,CURDATE(),DATE_ADD(CURDATE(),INTERVAL 1 MONTH),'Active');
SET @new_membership_id=LAST_INSERT_ID();
INSERT INTO Payment(membership_id,amount,payment_date,payment_method,payment_status)
VALUES(@new_membership_id,1200.00,CURDATE(),'UPI','Successful');
COMMIT;
-- If any statement fails before COMMIT, execute ROLLBACK instead.
