# Gym Membership Management and Attendance Analytics System

**DBMS Micro Project Report**  
Student: ____________________  
Roll number: ____________________  
Course / department: ____________________  
Institution: ____________________  
Academic year: 2026–27

## 1. Abstract

This project implements a small gym operations system using Flask, MySQL 8, Bootstrap 5 and Chart.js. It provides administrator login and workflows for member profiles, membership plans and terms, payment records, attendance and trainer assignments. Summary cards, charts and reports are computed from relational records at request time. The schema demonstrates normalization through 3NF, integrity constraints, joins, subqueries, aggregate functions, views, procedures, triggers, indexes and transaction control.

## 2. Introduction

Gyms manage data that naturally spans people, subscriptions, payments, visits and coaching assignments. Keeping these records in disconnected files can produce duplicate data and unreliable counts. This project uses a relational database to keep each fact in its appropriate relation and connects those records through primary and foreign keys.

## 3. Problem statement

The administrator needs a consistent way to maintain member and plan data, record subscription and payment events, prevent duplicate daily visits, and answer operational questions such as which plans are popular, who has not visited, and how much successful revenue was collected.

## 4. Objectives

- Build a functional full-stack application with Flask and MySQL.
- Apply normalized relational modelling and referential integrity.
- Provide CRUD-oriented gym management pages and secure password hashing.
- Demonstrate core DBMS query and programming concepts.
- Generate reports and charts from database records rather than fixed dashboard values.

## 5. Scope

The prototype is designed for one gym and one administrator interface. It includes member, plan, membership, payment, attendance and trainer records. Member self-service login, online payment processing, access-control hardware, multi-branch operations and deployment hardening are outside this teaching implementation.

## 6. Existing and proposed systems

An informal spreadsheet workflow makes relationships and duplicate rules difficult to enforce. The proposed system stores each subject in a separate related table, validates values at the database boundary, and offers a web interface for common operations and reports.

## 7. System architecture

The browser renders responsive Jinja templates styled with Bootstrap. Flask validates requests, manages an administrator session and executes parameterized SQL using `mysql-connector-python`. MySQL 8 stores records and enforces constraints. Chart.js renders data returned by a protected analytics endpoint.

```text
Browser (HTML / Bootstrap / Chart.js)
             ⇅ HTTP / JSON
Flask routes, validation, session
             ⇅ parameterized SQL
MySQL 8 tables, views, procedures, triggers
```

## 8. ER diagram

See `ER_DIAGRAM.svg` in this report folder. It shows the entities, key attributes and one-to-many links. The `Training_Assignment` relation resolves the member-to-trainer history as an associative entity.

## 9. Relational schema

See `RELATIONAL_SCHEMA.md` for PK/FK notation, cardinalities, and design decisions. The executable DDL is `../sql/schema.sql`.

## 10. Normalization

The schema is designed to 3NF. In 1NF, values are atomic and repeating events are rows. In 2NF, non-key fields depend on their relation's complete primary key. In 3NF, member, plan, trainer, membership, payment and attendance facts do not depend transitively on unrelated non-key attributes. For example, plan price is stored once in `Membership_Plan`, not copied into every membership or payment row. This avoids update anomalies and prevents an event deletion from erasing a member or plan.

## 11. Database implementation

Nine tables represent Admin, Member, Member_Account, Membership_Plan, Membership, Payment, Attendance, Trainer and Training_Assignment. `Member_Account` stores the optional member portal login as a one-to-one relation. The schema uses primary keys, foreign keys, unique constraints, enums, checks and indexes. Foreign keys use restrictive deletes for operational records so history cannot be removed accidentally. Member deactivation is a logical status change.

Three views provide active membership details, monthly attendance totals and successful monthly revenue. Procedures register a member, record attendance and produce a monthly report. Triggers reject nonpositive payment values, guard duplicate attendance and recalculate membership status during updates. A unique attendance key provides a second, concurrency-safe duplicate check.

## 12. SQL queries

`../sql/queries.sql` demonstrates SELECT, WHERE, ORDER BY, DISTINCT, UPDATE, joins, anti-join for never-attended members, average-based subqueries, expiry search, COUNT/SUM/AVG/MIN/MAX, GROUP BY/HAVING, views, stored procedure calls and a transaction with COMMIT. If any transactional write fails before COMMIT, ROLLBACK restores the prior state.

## 13. Frontend and backend implementation

The Flask application includes role-aware sign-in, a member registration flow, dashboard, members, plans, memberships, payments, attendance, trainers, analytics and reports. Registration creates a new `Member` profile and Werkzeug password hash in `Member_Account` within one transaction, or links a credential to an exact matching active profile already entered by staff. Memberships and payments remain staff-managed. Forms submit to Flask routes; values are passed as SQL parameters. Database credentials are loaded from `.env`. The responsive interface uses a warm editorial palette with clear keyboard focus and reduced-motion support. Bootstrap modals support data entry and Chart.js draws four visualizations from the analytics endpoint.

## 14. Analytics and results

The demo dataset contains at least 30 members, 4 plans, 40 membership terms, 50 payments, 100 attendance records, 5 trainers and 15 assignments. It includes successful, pending and failed payments, active and expired terms, frequent and low-frequency attendees, and two members with no visits. On import, dashboard figures reflect the date of import because sample event dates use `CURDATE()` offsets. Reports calculate above-average attendance and identify membership terms expiring within seven days.

## 15. Testing

The local configured database was checked during an earlier implementation. Admin and member sign-in succeeded; admin pages and the analytics endpoint returned; the member portal rendered; duplicate registration and password-mismatch validation were checked; and MySQL views returned. At that earlier check the attendance table contained 102 rows (the seed script inserts 100, with two additional rows already present locally). The new public-profile registration branch and the screenshot capture script have not been live-verified because MySQL is currently unavailable. Desktop and mobile breakpoints, keyboard focus, and reduced-motion rules are defined in the stylesheet.

## 16. Screenshots

After following `README.md`, run `pip install -r requirements-evidence.txt`, `playwright install chromium`, then `py scripts/capture_screenshots.py` to capture login, member registration, dashboard, members, plans, memberships, payments, attendance, trainers, analytics, reports, and optionally the member portal. Capture query output and `DESC`/`SELECT *` result grids from MySQL Workbench after import. The capture utility does not fabricate results; screenshots are omitted until the local database is available.

## 17. Conclusion

The project demonstrates how relational modelling and database constraints support practical gym operations. The web interface connects common administrative workflows to normalized MySQL records, while views, stored routines and aggregate SQL power analytics and reports.

## 18. Future enhancements

Useful next steps include email verification for public registration, pagination, admin account management, richer audit history, scheduled renewal reminders, CSV/PDF export, online payment integration, and multi-branch support.

## 19. References

- MySQL 8.0 Reference Manual, https://dev.mysql.com/doc/refman/8.0/en/
- Flask Documentation, https://flask.palletsprojects.com/
- Bootstrap 5 Documentation, https://getbootstrap.com/docs/5.3/
- Chart.js Documentation, https://www.chartjs.org/docs/latest/
- Python `mysql-connector-python` documentation, https://dev.mysql.com/doc/connector-python/en/
