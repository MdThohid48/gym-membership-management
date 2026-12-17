# Gym Membership Management and Attendance Analytics System

A teaching project built with Flask, MySQL 8, Bootstrap 5 and Chart.js. It demonstrates a normalized relational design and database-backed member, plan, membership, payment, attendance and trainer workflows. Charts and dashboard totals are queried from MySQL on each request.

## Requirements

- Python 3.10 or newer
- MySQL Server 8.0
- VS Code (recommended)
- Internet access for the Bootstrap, Chart.js and Google Fonts CDN assets (the Flask/MySQL features work locally)

## Setup and run

1. Install MySQL Server 8.0 and MySQL Workbench. In Windows, check that the **MySQL80** service is running in the Services app; start it if needed. Open this project folder in VS Code.
2. In MySQL Workbench, connect to your local server. Use **File → Open SQL Script** to open `sql/schema.sql`, then click the lightning bolt to run it. This creates the `gym_management` database, tables, constraints, procedures, triggers and views. Run `sql/sample_data.sql` the same way. The sample script inserts 30 members, 4 plans, 40 memberships, 50 payments, 100 attendance rows, 5 trainers and 15 trainer assignments. Run these scripts once on an empty project database.
3. Create a separate application account in Workbench using a new query tab. Replace the example password with one you choose:

   ```sql
   CREATE USER 'gym_app'@'localhost' IDENTIFIED BY 'Choose-A-Strong-Local-Password';
   GRANT SELECT, INSERT, UPDATE, DELETE, EXECUTE ON gym_management.* TO 'gym_app'@'localhost';
   ```

   If you have already created `gym_app`, use `ALTER USER 'gym_app'@'localhost' IDENTIFIED BY 'your-password';` instead.

4. If `.env` does not exist, copy `.env.example` to `.env` in this project folder. If it already exists, edit it in place and keep any working values. Set `DB_HOST=localhost`, `DB_PORT=3306`, `DB_NAME=gym_management`, `DB_USER=gym_app`, `DB_PASSWORD` to the password from step 3, and replace `FLASK_SECRET_KEY` with a long random value. Keep `.env` private; it is excluded by `.gitignore`.
5. Create and activate a virtual environment:

   ```powershell
   py -m venv .venv
   .\.venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```

6. Start Flask:

   ```powershell
   py app.py
   ```

7. Open `http://127.0.0.1:5000/login`.

**Sample administrator:** username `admin`, password `GymAdmin2026!`. Change this before using real member records. The password is stored as a Werkzeug scrypt hash.

**Sample member:** use any seeded member phone number, such as `9000000001`, with password `MemberGym2026!`. Members land on the read-only `/my-account` portal for profile, membership, payment and attendance history. The public **Create member account** form can create a new profile and hashed portal credential together, or attach a credential to a matching active profile already entered by staff. A membership and payment are never created by sign-up; staff assign those separately.

### Database setup checks

In Workbench, select `gym_management` in the SCHEMAS pane and refresh. The Tables list should show `Admin`, `Member`, `Member_Account`, `Membership_Plan`, `Membership`, `Payment`, `Attendance`, `Trainer` and `Training_Assignment`. Run `SELECT COUNT(*) FROM Member;` and confirm it returns `30` after loading the sample data. If Workbench reports error 1045, check the MySQL username/password and the host in `.env`; if it reports error 2003, start the MySQL80 service; if it reports error 1049, run `sql/schema.sql` first.

## Project structure

```text
app.py                       Flask routes, authentication and parameterized SQL
templates/                   Jinja pages for dashboard and all modules
static/css/app.css           Responsive application styles
static/js/analytics.js       Chart.js views populated by the analytics endpoint
static/js/forms.js           Prevents duplicate submissions and shows saving feedback
sql/schema.sql               Database, tables, indexes, checks, routines, views, triggers
sql/sample_data.sql          Required deterministic sample dataset
sql/queries.sql              Viva queries and transaction example
docs/PROJECT_REPORT.md       Report content and observations
docs/Gym_Membership_Management_Project_Report.docx  Formatted lab report
docs/ER_DIAGRAM.svg          Entity relationship diagram
docs/RELATIONAL_SCHEMA.md    Relational schema and normalization
scripts/capture_screenshots.py  Optional genuine browser screenshot capture
requirements-evidence.txt    Optional Playwright dependency for screenshots
```

## Pages and behavior

- Dashboard: database counts, active/expired/expiring memberships, check-ins and successful revenue.
- Members: create, search, list and deactivate (records are retained for referential integrity).
- Member self-service: members sign in with their phone or email and view their own profile, current membership, payment history and attendance. Sign-up creates a new profile plus credential atomically, or links to an exact matching active profile created by staff.
- Plans: list and create plans.
- Memberships: assign/renew plans and filter upcoming, active, expired and cancelled terms. Effective status is derived from the start/end dates.
- Payments: record successful, pending or failed payments and inspect history.
- Attendance: stored-procedure check-in, checkout, and one visit per member per date.
- Trainers: create trainers and member assignments.
- Analytics: monthly attendance and revenue, plan distribution, active/expired membership charts, activity lists.
- Reports: expiring memberships, above-average attendance, never-attended members and monthly revenue.

## Database concepts to demonstrate

Run the examples in `sql/queries.sql`. They cover CRUD, filters, sorting, distinct values, INNER and LEFT JOIN, multi-table JOIN, subqueries, aggregates, GROUP BY/HAVING, views, stored procedures, and a transaction with COMMIT/ROLLBACK. `schema.sql` includes primary/foreign keys, unique and check constraints, indexes, views, procedures and triggers.

## Capture lab screenshots

Install the optional browser capture tool and run it against your local sample database:

```powershell
pip install -r requirements-evidence.txt
playwright install chromium
py scripts/capture_screenshots.py
```

The script prompts for the local admin password (and optionally a member login) without echoing it, captures the public login/register pages and database-backed admin pages, then writes PNGs to `screenshots/`. Use synthetic sample records only and review the images before sharing. For query-execution and `DESC`/`SELECT *` result grids, run the read-only/demo statements in `sql/queries.sql` and capture the MySQL Workbench result grid; the app screenshot script does not invent query results.

## Notes

- MySQL connector queries are parameterized. The small dynamic `ORDER BY` clauses are not user-controlled.
- Session authentication uses Flask sessions and Werkzeug password hashing.
- Member registration writes a `Member` profile when needed and a password hash in `Member_Account` in one transaction. When an exact active profile already exists, sign-up links that profile instead. It does not create or alter a membership.
- The app runs with Flask debug mode off by default. Set `FLASK_DEBUG=1` in your local `.env` only when you need the development debugger.
- The demo uses a seeded administrator credential. Configure a new admin hash for deployment and set a strong secret key.
- Membership start/end dates are stored per term. The UI and analytics derive `Upcoming`, `Active`, `Expired`, and `Cancelled` effective status from those dates and the cancellation flag, so a date passing does not depend on a background scheduler. The trigger also recalculates the stored Active/Expired state when a membership row is updated.
- For a production deployment, add CSRF protection, role separation, stronger audit logging, HTTPS, admin account management and pagination.
