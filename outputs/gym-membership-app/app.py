"""GymDesk: Gym Membership Management and Attendance Analytics System."""
from datetime import date, datetime, timedelta
from decimal import Decimal, InvalidOperation
from functools import wraps
import hmac
import logging
import os
import re
import secrets

from dotenv import load_dotenv
from flask import (
    Flask,
    abort,
    flash,
    jsonify,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
import mysql.connector
from mysql.connector import pooling
from werkzeug.security import check_password_hash, generate_password_hash

load_dotenv()

app = Flask(__name__)

_raw_secret = os.getenv("FLASK_SECRET_KEY", "").strip()
if not _raw_secret or _raw_secret in {"dev-only-change-me", "replace-with-a-long-random-secret"}:
    app.logger.warning("FLASK_SECRET_KEY is missing or using a placeholder; generating an ephemeral key.")
    _raw_secret = secrets.token_hex(32)

app.secret_key = _raw_secret
app.config.update(
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    SESSION_COOKIE_SECURE=os.getenv("SESSION_COOKIE_SECURE", "0").lower() in {"1", "true", "yes"},
    PERMANENT_SESSION_LIFETIME=timedelta(hours=8),
)

logging.basicConfig(level=logging.INFO)

VALID_GENDERS = {"Female", "Male", "Non-binary", "Prefer not to say"}
VALID_MEMBER_STATUS = {"Active", "Inactive"}
VALID_PAYMENT_METHODS = {"Cash", "Card", "UPI", "Bank Transfer"}
VALID_PAYMENT_STATUS = {"Successful", "Pending", "Failed"}
VALID_ASSIGNMENT_STATUS = {"Active", "Completed", "Cancelled"}

_pool = None


def _get_pool():
    """Lazily initialize and return the MySQL connection pool."""
    global _pool
    if _pool is None:
        _pool = pooling.MySQLConnectionPool(
            pool_name="gymdesk_pool",
            pool_size=int(os.getenv("DB_POOL_SIZE", "10")),
            pool_reset_session=True,
            host=os.getenv("DB_HOST", "localhost"),
            port=int(os.getenv("DB_PORT", "3306")),
            user=os.getenv("DB_USER", "root"),
            password=os.getenv("DB_PASSWORD", ""),
            database=os.getenv("DB_NAME", "gym_management"),
            connection_timeout=10,
        )
    return _pool


def get_db():
    """Return a pooled MySQL connection."""
    return _get_pool().get_connection()


def query(sql, params=(), one=False):
    conn = get_db()
    cur = conn.cursor(dictionary=True)
    try:
        cur.execute(sql, params)
        return cur.fetchone() if one else cur.fetchall()
    finally:
        cur.close()
        conn.close()


def execute(sql, params=()):
    conn = get_db()
    cur = conn.cursor()
    try:
        cur.execute(sql, params)
        conn.commit()
        return cur.lastrowid, cur.rowcount
    except Exception:
        conn.rollback()
        raise
    finally:
        cur.close()
        conn.close()


def get_csrf_token():
    """Return the per-session CSRF token, creating one if absent."""
    token = session.get("csrf_token")
    if not token:
        token = secrets.token_urlsafe(32)
        session["csrf_token"] = token
    return token


app.jinja_env.globals["csrf_token"] = get_csrf_token


@app.context_processor
def template_dates():
    today_obj = date.today()
    return {
        "today": today_obj.isoformat(),
        "now": today_obj,
        "now_label": today_obj.strftime("%a, %d %b %Y").upper(),
    }


@app.before_request
def verify_csrf():
    """Require a valid CSRF token on all state-changing requests."""
    if request.method in {"POST", "PUT", "PATCH", "DELETE"}:
        session_token = session.get("csrf_token")
        form_token = request.form.get("csrf_token") or request.headers.get("X-CSRF-Token")
        if not session_token or not form_token or not hmac.compare_digest(session_token, form_token):
            if request.path.startswith("/api/"):
                return jsonify({"error": "Invalid or missing CSRF token."}), 403
            flash("Your session expired or the form submission was invalid. Please try again.", "warning")
            return redirect(request.referrer or url_for("login"))


@app.after_request
def add_security_headers(response):
    """Attach standard security headers to all HTTP responses."""
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "SAMEORIGIN")
    response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    if session.get("user_id"):
        response.headers.setdefault("Cache-Control", "no-store")
    return response


def login_required(fn):
    @wraps(fn)
    def wrapped(*args, **kwargs):
        if not session.get("user_id") or session.get("role") != "admin":
            return redirect(url_for("login"))
        return fn(*args, **kwargs)

    return wrapped


def member_required(fn):
    @wraps(fn)
    def wrapped(*args, **kwargs):
        if not session.get("user_id") or session.get("role") != "member":
            return redirect(url_for("login"))
        return fn(*args, **kwargs)

    return wrapped


# ---------------------------------------------------------------------------
# Validation & Error Mapping Helpers
# ---------------------------------------------------------------------------


def clean_text(value):
    return " ".join((value or "").split())


def validate_required_text(value, label, max_len=120):
    text = clean_text(value)
    if not text:
        raise ValueError(f"{label} is required.")
    if len(text) > max_len:
        raise ValueError(f"{label} must be at most {max_len} characters.")
    return text


def validate_phone(value):
    phone = (value or "").strip()
    if not re.fullmatch(r"[+0-9() .-]{7,20}", phone) or sum(c.isdigit() for c in phone) < 7:
        raise ValueError("Enter a valid phone number (7–20 digits/characters).")
    return phone


def validate_email(value, required=False):
    email = (value or "").strip().lower()
    if not email:
        if required:
            raise ValueError("Email address is required.")
        return None
    if len(email) > 150 or not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", email):
        raise ValueError("Enter a valid email address.")
    return email


def validate_date_str(value, label, required=False, allow_future=True):
    raw = (value or "").strip()
    if not raw:
        if required:
            raise ValueError(f"{label} is required.")
        return None
    try:
        parsed = datetime.strptime(raw, "%Y-%m-%d").date()
    except ValueError as exc:
        raise ValueError(f"{label} must be a valid date (YYYY-MM-DD).") from exc
    if not allow_future and parsed > date.today():
        raise ValueError(f"{label} cannot be in the future.")
    return parsed


def validate_int_val(value, label, min_val=1, max_val=None):
    try:
        num = int(str(value).strip())
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{label} must be a whole number.") from exc
    if num < min_val or (max_val is not None and num > max_val):
        bound = f"between {min_val} and {max_val}" if max_val is not None else f"at least {min_val}"
        raise ValueError(f"{label} must be {bound}.")
    return num


def validate_decimal_val(value, label, min_val=Decimal("0.00"), max_val=Decimal("9999999.99"), exclusive_min=False):
    try:
        dec = Decimal(str(value).strip())
    except (InvalidOperation, AttributeError) as exc:
        raise ValueError(f"{label} must be a valid number.") from exc
    if (exclusive_min and dec <= min_val) or (not exclusive_min and dec < min_val) or dec > max_val:
        op = "greater than" if exclusive_min else "at least"
        raise ValueError(f"{label} must be {op} {min_val} and at most {max_val}.")
    return dec.quantize(Decimal("0.01"))


def validate_enum(value, allowed, label):
    val = (value or "").strip()
    if val not in allowed:
        raise ValueError(f"Invalid {label.lower()} selected.")
    return val


def friendly_db_error(err):
    """Translate MySQL error codes into safe, user-friendly messages."""
    errno = getattr(err, "errno", None)
    msg = getattr(err, "msg", "") or ""
    if errno == 1062:
        lower = msg.lower()
        if "phone" in lower:
            return "A record with this phone number already exists."
        if "email" in lower:
            return "A record with this email address already exists."
        if "plan_name" in lower:
            return "A membership plan with this name already exists."
        if "transaction_reference" in lower:
            return "This transaction reference has already been recorded."
        if "uq_attendance_member_day" in lower:
            return "This member already has an attendance record for today."
        if "username" in lower:
            return "That username is already in use."
        return "A duplicate record already exists."
    if errno == 1452:
        return "The selected member, plan, or reference record does not exist."
    if errno == 1644:
        return msg or "Operation rejected by database rule."
    if errno == 3819:
        return "One or more values violate the allowed range or format."
    app.logger.exception("Database error (%s): %s", errno, msg)
    return "A database error occurred. Please check your input and try again."


# ---------------------------------------------------------------------------
# Authentication & Member Self-Service
# ---------------------------------------------------------------------------


@app.route("/login", methods=["GET", "POST"])
def login():
    if session.get("role") == "admin":
        return redirect(url_for("dashboard"))
    if session.get("role") == "member":
        return redirect(url_for("member_portal"))

    if request.method == "POST":
        identity = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        if not identity or not password:
            flash("Enter your username/email/phone and password.", "danger")
            return render_template("login.html")
        try:
            conn = get_db()
            cur = conn.cursor(dictionary=True)
            try:
                cur.execute(
                    "SELECT admin_id, username, password_hash FROM Admin WHERE username=%s",
                    (identity,),
                )
                user = cur.fetchone()
                if user and check_password_hash(user["password_hash"], password):
                    csrf_tok = secrets.token_urlsafe(32)
                    session.clear()
                    session.permanent = True
                    session["csrf_token"] = csrf_tok
                    session["user_id"] = user["admin_id"]
                    session["username"] = user["username"]
                    session["role"] = "admin"
                    return redirect(url_for("dashboard"))

                cur.execute(
                    """SELECT ma.member_id, ma.username, ma.password_hash, m.full_name
                       FROM Member_Account ma
                       JOIN Member m ON m.member_id = ma.member_id
                       WHERE (ma.username = %s OR m.phone = %s OR m.email = %s)
                         AND m.status = 'Active'
                       LIMIT 1""",
                    (identity, identity, identity.lower()),
                )
                member = cur.fetchone()
                if member and check_password_hash(member["password_hash"], password):
                    csrf_tok = secrets.token_urlsafe(32)
                    session.clear()
                    session.permanent = True
                    session["csrf_token"] = csrf_tok
                    session["user_id"] = member["member_id"]
                    session["username"] = member["full_name"]
                    session["role"] = "member"
                    return redirect(url_for("member_portal"))
            finally:
                cur.close()
                conn.close()
            flash("We couldn't sign you in with those details. Check them and try again.", "danger")
        except mysql.connector.Error:
            app.logger.exception("Login database error")
            flash("Could not connect to MySQL. Check the database setup and .env settings.", "danger")

    return render_template("login.html")


@app.route("/member/register", methods=["GET", "POST"])
def member_register():
    """Create a member profile and portal account in one transaction.

    If staff already entered the same active profile, registration links the
    credential to it. Otherwise a new active profile is created. Memberships
    and payments remain separate administrator-managed records.
    """
    if session.get("role") == "member":
        return redirect(url_for("member_portal"))

    if request.method == "POST":
        name = clean_text(request.form.get("full_name", ""))
        email = request.form.get("email", "").strip().lower()
        phone = request.form.get("phone", "").strip()
        gender = request.form.get("gender", "Prefer not to say").strip()
        date_of_birth_raw = request.form.get("date_of_birth", "").strip()
        address = clean_text(request.form.get("address", "")) or None
        password = request.form.get("password", "")
        confirmation = request.form.get("confirm_password", "")
        try:
            name = validate_required_text(name, "Full name", 120)
            email = validate_email(email, required=True)
            phone = validate_phone(phone)
            gender = validate_enum(gender, VALID_GENDERS, "Gender")
            date_of_birth = validate_date_str(
                date_of_birth_raw, "Date of birth", allow_future=False
            )
            if address and len(address) > 255:
                raise ValueError("Address must be at most 255 characters.")
            if len(password) < 8:
                raise ValueError("Choose a password with at least 8 characters.")
            if password != confirmation:
                raise ValueError("The passwords do not match.")
        except ValueError as err:
            flash(str(err), "danger")
        else:
            conn = None
            cur = None
            try:
                conn = get_db()
                conn.start_transaction()
                cur = conn.cursor(dictionary=True)
                # Reuse a profile previously added by staff when the submitted
                # identity matches; otherwise create a profile for walk-in signup.
                cur.execute(
                    """SELECT member_id FROM Member
                       WHERE full_name=%s AND LOWER(email)=LOWER(%s) AND phone=%s
                       AND status='Active' FOR UPDATE""",
                    (name, email, phone),
                )
                member = cur.fetchone()
                if member:
                    member_id = member["member_id"]
                    cur.execute(
                        "SELECT member_id FROM Member_Account WHERE member_id=%s OR username=%s",
                        (member_id, phone),
                    )
                    if cur.fetchone():
                        conn.rollback()
                        flash("A portal account already exists for this member. Sign in or ask staff for help.", "warning")
                        return render_template("member_register.html")
                else:
                    cur.execute(
                        """INSERT INTO Member
                           (full_name, gender, date_of_birth, phone, email, address, join_date, status)
                           VALUES(%s, %s, %s, %s, %s, %s, CURDATE(), 'Active')""",
                        (name, gender, date_of_birth, phone, email, address),
                    )
                    member_id = cur.lastrowid

                cur.execute(
                    "INSERT INTO Member_Account(member_id, username, password_hash) VALUES(%s, %s, %s)",
                    (member_id, phone, generate_password_hash(password)),
                )
                conn.commit()
                flash("Your member profile and login are ready. Sign in to continue.", "success")
                return redirect(url_for("login"))
            except mysql.connector.Error as err:
                if conn:
                    conn.rollback()
                app.logger.exception("Member registration error")
                flash(friendly_db_error(err), "danger")
            finally:
                if cur:
                    cur.close()
                if conn:
                    conn.close()
    return render_template("member_register.html")


@app.route("/logout", methods=["GET", "POST"])
def logout():
    session.clear()
    return redirect(url_for("login"))


@app.get("/my-account")
@member_required
def member_portal():
    member_id = session["user_id"]
    conn = get_db()
    cur = conn.cursor(dictionary=True)
    try:
        cur.execute(
            "SELECT member_id, full_name, gender, phone, email, address, join_date FROM Member WHERE member_id=%s",
            (member_id,),
        )
        profile = cur.fetchone()
        if not profile:
            session.clear()
            return redirect(url_for("login"))
        cur.execute(
            """SELECT p.plan_name, ms.start_date, ms.end_date,
                      CASE
                        WHEN ms.membership_status = 'Cancelled' THEN 'Cancelled'
                         WHEN ms.start_date > CURDATE() THEN 'Upcoming'
                        WHEN ms.end_date < CURDATE() THEN 'Expired'
                        ELSE 'Active'
                      END effective_status
               FROM Membership ms
               JOIN Membership_Plan p ON p.plan_id = ms.plan_id
               WHERE ms.member_id = %s
               ORDER BY ms.end_date DESC
               LIMIT 1""",
            (member_id,),
        )
        term = cur.fetchone()
        cur.execute(
            """SELECT t.trainer_name, t.specialization, t.phone, ta.assigned_date
               FROM Training_Assignment ta
               JOIN Trainer t ON t.trainer_id = ta.trainer_id
               WHERE ta.member_id = %s AND ta.assignment_status = 'Active'
               ORDER BY ta.assigned_date DESC
               LIMIT 1""",
            (member_id,),
        )
        trainer = cur.fetchone()
        cur.execute(
            """SELECT p.payment_date, p.amount, p.payment_method, p.payment_status,
                      p.transaction_reference, pl.plan_name
               FROM Payment p
               JOIN Membership ms ON p.membership_id = ms.membership_id
               JOIN Membership_Plan pl ON pl.plan_id = ms.plan_id
               WHERE ms.member_id = %s
               ORDER BY p.payment_date DESC""",
            (member_id,),
        )
        payment_rows = cur.fetchall()
        cur.execute(
            """SELECT attendance_date, check_in, check_out
               FROM Attendance
               WHERE member_id = %s
               ORDER BY attendance_date DESC
               LIMIT 60""",
            (member_id,),
        )
        visits = cur.fetchall()
    finally:
        cur.close()
        conn.close()
    return render_template(
        "member_portal.html",
        profile=profile,
        term=term,
        trainer=trainer,
        payments=payment_rows,
        visits=visits,
    )


# ---------------------------------------------------------------------------
# Admin Dashboard & Core Modules
# ---------------------------------------------------------------------------


@app.get("/")
def home():
    if session.get("role") == "admin":
        return redirect(url_for("dashboard"))
    if session.get("role") == "member":
        return redirect(url_for("member_portal"))
    return _render_home()


@app.get("/home")
def home_public():
    return _render_home()


def _render_home():
    plans_list = []
    trainers_list = []
    stats = {"member_count": 0, "trainer_count": 0, "plan_count": 0}
    try:
        conn = get_db()
        cur = conn.cursor(dictionary=True)
        try:
            cur.execute("SELECT plan_id, plan_name, duration_months, price, description FROM Membership_Plan ORDER BY price")
            plans_list = cur.fetchall()
            cur.execute("SELECT trainer_id, trainer_name, specialization FROM Trainer ORDER BY trainer_name LIMIT 4")
            trainers_list = cur.fetchall()
            cur.execute(
                """SELECT
                    (SELECT COUNT(*) FROM Member WHERE status='Active') member_count,
                    (SELECT COUNT(*) FROM Trainer) trainer_count,
                    (SELECT COUNT(*) FROM Membership_Plan) plan_count"""
            )
            stats = cur.fetchone() or stats
        finally:
            cur.close()
            conn.close()
    except mysql.connector.Error:
        app.logger.warning("Could not load live plans/trainers for home page")
    return render_template("home.html", plans=plans_list, trainers=trainers_list, stats=stats)


@app.get("/dashboard")
@login_required
def dashboard():
    stats = query(
        """SELECT
          (SELECT COUNT(*) FROM Member) total_members,
          (SELECT COUNT(DISTINCT member_id) FROM Membership
           WHERE membership_status='Active' AND CURDATE() BETWEEN start_date AND end_date) active_members,
          (SELECT COUNT(*) FROM Membership WHERE end_date < CURDATE() AND membership_status <> 'Cancelled') expired_members,
          (SELECT COUNT(*) FROM Membership
           WHERE membership_status='Active' AND start_date <= CURDATE()
             AND end_date BETWEEN CURDATE() AND DATE_ADD(CURDATE(), INTERVAL 7 DAY)) expiring_soon,
          (SELECT COUNT(*) FROM Attendance WHERE attendance_date = CURDATE()) today_attendance,
          (SELECT COALESCE(SUM(amount), 0) FROM Payment WHERE payment_status='Successful') total_revenue,
          (SELECT COALESCE(SUM(amount), 0) FROM Payment
           WHERE payment_status='Successful'
             AND YEAR(payment_date)=YEAR(CURDATE())
             AND MONTH(payment_date)=MONTH(CURDATE())) monthly_revenue""",
        one=True,
    )
    return render_template("dashboard.html", stats=stats)


@app.get("/members")
@login_required
def members():
    term = request.args.get("q", "").strip()
    status_filter = request.args.get("status", "all").strip()
    conditions = []
    params = []
    if term:
        like_term = f"%{term}%"
        conditions.append("(full_name LIKE %s OR phone LIKE %s OR email LIKE %s OR CAST(member_id AS CHAR) LIKE %s)")
        params.extend([like_term, like_term, like_term, like_term])
    if status_filter in VALID_MEMBER_STATUS:
        conditions.append("status = %s")
        params.append(status_filter)

    where_sql = f"WHERE {' AND '.join(conditions)}" if conditions else ""
    rows = query(f"SELECT * FROM Member {where_sql} ORDER BY member_id DESC", tuple(params))
    return render_template("members.html", members=rows, q=term, status_filter=status_filter)


@app.post("/members/add")
@login_required
def add_member():
    try:
        full_name = validate_required_text(request.form.get("full_name"), "Full name", 120)
        gender = validate_enum(request.form.get("gender"), VALID_GENDERS, "Gender")
        phone = validate_phone(request.form.get("phone"))
        email = validate_email(request.form.get("email"), required=False)
        dob = validate_date_str(request.form.get("date_of_birth"), "Date of birth", required=False, allow_future=False)
        address = clean_text(request.form.get("address", ""))[:255] or None

        execute(
            """INSERT INTO Member(full_name, gender, date_of_birth, phone, email, address, join_date, status)
               VALUES(%s, %s, %s, %s, %s, %s, %s, 'Active')""",
            (full_name, gender, dob, phone, email, address, date.today()),
        )
        flash("Member added.", "success")
    except ValueError as e:
        flash(str(e), "danger")
    except mysql.connector.Error as e:
        flash(friendly_db_error(e), "danger")
    return redirect(url_for("members"))


@app.post("/members/<int:member_id>/update")
@login_required
def update_member(member_id):
    conn = None
    cur = None
    try:
        full_name = validate_required_text(request.form.get("full_name"), "Full name", 120)
        gender = validate_enum(request.form.get("gender"), VALID_GENDERS, "Gender")
        phone = validate_phone(request.form.get("phone"))
        email = validate_email(request.form.get("email"), required=False)
        dob = validate_date_str(request.form.get("date_of_birth"), "Date of birth", required=False, allow_future=False)
        address = clean_text(request.form.get("address", ""))[:255] or None
        status = validate_enum(request.form.get("status"), VALID_MEMBER_STATUS, "Status")

        conn = get_db()
        conn.start_transaction()
        cur = conn.cursor(dictionary=True)
        cur.execute("SELECT phone FROM Member WHERE member_id=%s FOR UPDATE", (member_id,))
        existing = cur.fetchone()
        if not existing:
            conn.rollback()
            flash("Member not found.", "danger")
            return redirect(url_for("members"))

        old_phone = existing["phone"]
        cur.execute(
            """UPDATE Member
               SET full_name=%s, gender=%s, date_of_birth=%s, phone=%s, email=%s, address=%s, status=%s
               WHERE member_id=%s""",
            (full_name, gender, dob, phone, email, address, status, member_id),
        )
        if old_phone != phone:
            cur.execute(
                "UPDATE Member_Account SET username=%s WHERE member_id=%s AND username=%s",
                (phone, member_id, old_phone),
            )
        conn.commit()
        flash("Member updated.", "success")
    except ValueError as e:
        if conn:
            conn.rollback()
        flash(str(e), "danger")
    except mysql.connector.Error as e:
        if conn:
            conn.rollback()
        flash(friendly_db_error(e), "danger")
    finally:
        if cur:
            cur.close()
        if conn:
            conn.close()
    return redirect(url_for("members"))


@app.post("/members/<int:member_id>/deactivate")
@login_required
def deactivate_member(member_id):
    try:
        _, rowcount = execute("UPDATE Member SET status='Inactive' WHERE member_id=%s AND status='Active'", (member_id,))
        if rowcount:
            flash("Member deactivated.", "success")
        else:
            flash("Member was not found or is already inactive.", "warning")
    except mysql.connector.Error as e:
        flash(friendly_db_error(e), "danger")
    return redirect(url_for("members"))


@app.post("/members/<int:member_id>/activate")
@login_required
def activate_member(member_id):
    try:
        _, rowcount = execute("UPDATE Member SET status='Active' WHERE member_id=%s AND status='Inactive'", (member_id,))
        if rowcount:
            flash("Member reactivated.", "success")
        else:
            flash("Member was not found or is already active.", "warning")
    except mysql.connector.Error as e:
        flash(friendly_db_error(e), "danger")
    return redirect(url_for("members"))


@app.get("/plans")
@login_required
def plans():
    return render_template("plans.html", plans=query("SELECT * FROM Membership_Plan ORDER BY price"))


@app.post("/plans/add")
@login_required
def add_plan():
    try:
        plan_name = validate_required_text(request.form.get("plan_name"), "Plan name", 80)
        duration = validate_int_val(request.form.get("duration_months"), "Duration (months)", min_val=1, max_val=36)
        price = validate_decimal_val(request.form.get("price"), "Price", min_val=Decimal("0.00"), exclusive_min=True)
        description = clean_text(request.form.get("description", ""))[:255] or None
        execute(
            "INSERT INTO Membership_Plan(plan_name, duration_months, price, description) VALUES(%s, %s, %s, %s)",
            (plan_name, duration, price, description),
        )
        flash("Plan created.", "success")
    except ValueError as e:
        flash(str(e), "danger")
    except mysql.connector.Error as e:
        flash(friendly_db_error(e), "danger")
    return redirect(url_for("plans"))


@app.post("/plans/<int:plan_id>/update")
@login_required
def update_plan(plan_id):
    try:
        plan_name = validate_required_text(request.form.get("plan_name"), "Plan name", 80)
        duration = validate_int_val(request.form.get("duration_months"), "Duration (months)", min_val=1, max_val=36)
        price = validate_decimal_val(request.form.get("price"), "Price", min_val=Decimal("0.00"), exclusive_min=True)
        description = clean_text(request.form.get("description", ""))[:255] or None
        _, rowcount = execute(
            "UPDATE Membership_Plan SET plan_name=%s, duration_months=%s, price=%s, description=%s WHERE plan_id=%s",
            (plan_name, duration, price, description, plan_id),
        )
        if rowcount:
            flash("Plan updated.", "success")
        else:
            flash("Plan not found.", "warning")
    except ValueError as e:
        flash(str(e), "danger")
    except mysql.connector.Error as e:
        flash(friendly_db_error(e), "danger")
    return redirect(url_for("plans"))


@app.get("/memberships")
@login_required
def memberships():
    status_filter = request.args.get("status", "all").strip()
    term = request.args.get("q", "").strip()
    conn = get_db()
    cur = conn.cursor(dictionary=True)
    try:
        conditions = []
        params = []
        if term:
            like = f"%{term}%"
            conditions.append("(m.full_name LIKE %s OR p.plan_name LIKE %s OR CAST(ms.membership_id AS CHAR) LIKE %s)")
            params.extend([like, like, like])
        if status_filter == "Active":
            conditions.append("ms.membership_status <> 'Cancelled' AND ms.start_date <= CURDATE() AND ms.end_date >= CURDATE()")
        elif status_filter == "Expired":
            conditions.append("ms.membership_status <> 'Cancelled' AND ms.end_date < CURDATE()")
        elif status_filter == "Upcoming":
            conditions.append("ms.membership_status <> 'Cancelled' AND ms.start_date > CURDATE()")
        elif status_filter == "Cancelled":
            conditions.append("ms.membership_status = 'Cancelled'")
        where_sql = f"WHERE {' AND '.join(conditions)}" if conditions else ""

        cur.execute(
            f"""SELECT ms.*,
                       CASE
                         WHEN ms.membership_status = 'Cancelled' THEN 'Cancelled'
                         WHEN ms.start_date > CURDATE() THEN 'Upcoming'
                         WHEN ms.end_date < CURDATE() THEN 'Expired'
                         ELSE 'Active'
                       END effective_status,
                       m.full_name, p.plan_name, p.price
                FROM Membership ms
                JOIN Member m ON ms.member_id = m.member_id
                JOIN Membership_Plan p ON ms.plan_id = p.plan_id
                {where_sql}
                ORDER BY ms.start_date DESC, ms.membership_id DESC""",
            tuple(params),
        )
        rows = cur.fetchall()
        cur.execute("SELECT member_id, full_name FROM Member WHERE status='Active' ORDER BY full_name")
        active_members = cur.fetchall()
        cur.execute("SELECT plan_id, plan_name, price, duration_months FROM Membership_Plan ORDER BY price")
        plan_rows = cur.fetchall()
    finally:
        cur.close()
        conn.close()
    return render_template(
        "memberships.html",
        memberships=rows,
        members=active_members,
        plans=plan_rows,
        q=term,
        status_filter=status_filter,
    )


@app.post("/memberships/add")
@login_required
def add_membership():
    try:
        member_id = validate_int_val(request.form.get("member_id"), "Member")
        plan_id = validate_int_val(request.form.get("plan_id"), "Plan")
        start_date = validate_date_str(request.form.get("start_date"), "Start date", required=True)

        member = query("SELECT status FROM Member WHERE member_id=%s", (member_id,), one=True)
        if not member:
            raise ValueError("Selected member does not exist.")
        if member["status"] != "Active":
            raise ValueError("Cannot assign a membership to an inactive member.")

        _, rowcount = execute(
            """INSERT INTO Membership(member_id, plan_id, start_date, end_date, membership_status)
               SELECT %s, plan_id, %s, DATE_ADD(%s, INTERVAL duration_months MONTH), 'Active'
               FROM Membership_Plan WHERE plan_id=%s""",
            (member_id, start_date, start_date, plan_id),
        )
        if not rowcount:
            raise ValueError("Selected membership plan does not exist.")
        flash("Membership assigned.", "success")
    except ValueError as e:
        flash(str(e), "danger")
    except mysql.connector.Error as e:
        flash(friendly_db_error(e), "danger")
    return redirect(url_for("memberships"))


@app.post("/memberships/<int:membership_id>/cancel")
@login_required
def cancel_membership(membership_id):
    try:
        _, rowcount = execute(
            "UPDATE Membership SET membership_status='Cancelled' WHERE membership_id=%s AND membership_status <> 'Cancelled'",
            (membership_id,),
        )
        if rowcount:
            flash("Membership cancelled.", "success")
        else:
            flash("Membership not found or already cancelled.", "warning")
    except mysql.connector.Error as e:
        flash(friendly_db_error(e), "danger")
    return redirect(url_for("memberships"))


@app.get("/payments")
@login_required
def payments():
    status_filter = request.args.get("status", "all").strip()
    conn = get_db()
    cur = conn.cursor(dictionary=True)
    try:
        params = ()
        where_sql = ""
        if status_filter in VALID_PAYMENT_STATUS:
            where_sql = "WHERE p.payment_status = %s"
            params = (status_filter,)

        cur.execute(
            f"""SELECT p.*, m.full_name, pl.plan_name
                FROM Payment p
                JOIN Membership ms ON p.membership_id = ms.membership_id
                JOIN Member m ON ms.member_id = m.member_id
                JOIN Membership_Plan pl ON ms.plan_id = pl.plan_id
                {where_sql}
                ORDER BY p.payment_date DESC, p.payment_id DESC""",
            params,
        )
        rows = cur.fetchall()
        cur.execute(
            """SELECT ms.membership_id, m.full_name, p.plan_name, p.price
               FROM Membership ms
               JOIN Member m ON ms.member_id = m.member_id
               JOIN Membership_Plan p ON ms.plan_id = p.plan_id
               ORDER BY ms.membership_id DESC"""
        )
        membership_rows = cur.fetchall()
    finally:
        cur.close()
        conn.close()
    return render_template("payments.html", payments=rows, memberships=membership_rows, status_filter=status_filter)


@app.post("/payments/add")
@login_required
def add_payment():
    try:
        membership_id = validate_int_val(request.form.get("membership_id"), "Membership")
        amount = validate_decimal_val(request.form.get("amount"), "Amount", min_val=Decimal("0.00"), exclusive_min=True)
        payment_date = validate_date_str(request.form.get("payment_date"), "Payment date", required=True)
        payment_method = validate_enum(request.form.get("payment_method"), VALID_PAYMENT_METHODS, "Payment method")
        payment_status = validate_enum(request.form.get("payment_status"), VALID_PAYMENT_STATUS, "Payment status")
        tx_ref = clean_text(request.form.get("transaction_reference", ""))[:100] or None

        execute(
            """INSERT INTO Payment(membership_id, amount, payment_date, payment_method, payment_status, transaction_reference)
               VALUES(%s, %s, %s, %s, %s, %s)""",
            (membership_id, amount, payment_date, payment_method, payment_status, tx_ref),
        )
        flash("Payment recorded.", "success")
    except ValueError as e:
        flash(str(e), "danger")
    except mysql.connector.Error as e:
        flash(friendly_db_error(e), "danger")
    return redirect(url_for("payments"))


@app.post("/payments/<int:payment_id>/status")
@login_required
def update_payment_status(payment_id):
    try:
        new_status = validate_enum(request.form.get("payment_status"), VALID_PAYMENT_STATUS, "Payment status")
        _, rowcount = execute(
            "UPDATE Payment SET payment_status=%s WHERE payment_id=%s",
            (new_status, payment_id),
        )
        if rowcount:
            flash(f"Payment marked as {new_status}.", "success")
        else:
            flash("Payment record not found.", "warning")
    except ValueError as e:
        flash(str(e), "danger")
    except mysql.connector.Error as e:
        flash(friendly_db_error(e), "danger")
    return redirect(url_for("payments"))


@app.get("/attendance")
@login_required
def attendance():
    term = request.args.get("q", "").strip()
    date_filter = request.args.get("date", "").strip()
    conn = get_db()
    cur = conn.cursor(dictionary=True)
    try:
        conditions = []
        params = []
        if term:
            like = f"%{term}%"
            conditions.append("(m.full_name LIKE %s OR CAST(m.member_id AS CHAR) LIKE %s)")
            params.extend([like, like])
        if date_filter:
            try:
                parsed_date = datetime.strptime(date_filter, "%Y-%m-%d").date()
                conditions.append("a.attendance_date = %s")
                params.append(parsed_date)
            except ValueError:
                date_filter = ""
        where_sql = f"WHERE {' AND '.join(conditions)}" if conditions else ""
        cur.execute(
            f"""SELECT a.*, m.full_name
                FROM Attendance a
                JOIN Member m ON a.member_id = m.member_id
                {where_sql}
                ORDER BY a.attendance_date DESC, a.check_in DESC
                LIMIT 300""",
            tuple(params),
        )
        rows = cur.fetchall()
        cur.execute("SELECT member_id, full_name FROM Member WHERE status='Active' ORDER BY full_name")
        active_members = cur.fetchall()
    finally:
        cur.close()
        conn.close()
    return render_template("attendance.html", attendance=rows, members=active_members, q=term, date_filter=date_filter)


@app.post("/attendance/checkin")
@login_required
def checkin():
    try:
        member_id = validate_int_val(request.form.get("member_id"), "Member")
        member = query("SELECT status FROM Member WHERE member_id=%s", (member_id,), one=True)
        if not member:
            raise ValueError("Selected member does not exist.")
        if member["status"] != "Active":
            raise ValueError("Inactive members cannot be checked in.")
        execute("CALL RecordAttendance(%s)", (member_id,))
        flash("Check-in recorded.", "success")
    except ValueError as e:
        flash(str(e), "danger")
    except mysql.connector.Error as e:
        flash(friendly_db_error(e), "danger")
    return redirect(url_for("attendance"))


@app.post("/attendance/<int:attendance_id>/checkout")
@login_required
def checkout(attendance_id):
    try:
        _, rowcount = execute(
            "UPDATE Attendance SET check_out=NOW() WHERE attendance_id=%s AND check_out IS NULL",
            (attendance_id,),
        )
        if rowcount:
            flash("Check-out recorded.", "success")
        else:
            flash("Attendance record not found or already checked out.", "warning")
    except mysql.connector.Error as e:
        flash(friendly_db_error(e), "danger")
    return redirect(url_for("attendance"))


@app.get("/trainers")
@login_required
def trainers():
    conn = get_db()
    cur = conn.cursor(dictionary=True)
    try:
        cur.execute("SELECT * FROM Trainer ORDER BY trainer_name")
        trainer_rows = cur.fetchall()
        cur.execute("SELECT member_id, full_name FROM Member WHERE status='Active' ORDER BY full_name")
        active_members = cur.fetchall()
        cur.execute(
            """SELECT ta.*, m.full_name, t.trainer_name
               FROM Training_Assignment ta
               JOIN Member m ON ta.member_id = m.member_id
               JOIN Trainer t ON ta.trainer_id = t.trainer_id
               ORDER BY ta.assigned_date DESC, ta.assignment_id DESC"""
        )
        assignments = cur.fetchall()
    finally:
        cur.close()
        conn.close()
    return render_template("trainers.html", trainers=trainer_rows, members=active_members, assignments=assignments)


@app.post("/trainers/add")
@login_required
def add_trainer():
    try:
        trainer_name = validate_required_text(request.form.get("trainer_name"), "Trainer name", 120)
        specialization = validate_required_text(request.form.get("specialization"), "Specialization", 120)
        phone = validate_phone(request.form.get("phone"))
        salary = validate_decimal_val(request.form.get("salary"), "Salary", min_val=Decimal("0.00"))
        execute(
            "INSERT INTO Trainer(trainer_name, specialization, phone, salary) VALUES(%s, %s, %s, %s)",
            (trainer_name, specialization, phone, salary),
        )
        flash("Trainer added.", "success")
    except ValueError as e:
        flash(str(e), "danger")
    except mysql.connector.Error as e:
        flash(friendly_db_error(e), "danger")
    return redirect(url_for("trainers"))


@app.post("/trainers/<int:trainer_id>/update")
@login_required
def update_trainer(trainer_id):
    try:
        trainer_name = validate_required_text(request.form.get("trainer_name"), "Trainer name", 120)
        specialization = validate_required_text(request.form.get("specialization"), "Specialization", 120)
        phone = validate_phone(request.form.get("phone"))
        salary = validate_decimal_val(request.form.get("salary"), "Salary", min_val=Decimal("0.00"))
        _, rowcount = execute(
            "UPDATE Trainer SET trainer_name=%s, specialization=%s, phone=%s, salary=%s WHERE trainer_id=%s",
            (trainer_name, specialization, phone, salary, trainer_id),
        )
        if rowcount:
            flash("Trainer updated.", "success")
        else:
            flash("Trainer not found.", "warning")
    except ValueError as e:
        flash(str(e), "danger")
    except mysql.connector.Error as e:
        flash(friendly_db_error(e), "danger")
    return redirect(url_for("trainers"))


@app.post("/trainers/assign")
@login_required
def assign_trainer():
    try:
        member_id = validate_int_val(request.form.get("member_id"), "Member")
        trainer_id = validate_int_val(request.form.get("trainer_id"), "Trainer")
        member = query("SELECT status FROM Member WHERE member_id=%s", (member_id,), one=True)
        if not member or member["status"] != "Active":
            raise ValueError("Only active members can be assigned a trainer.")
        execute(
            "INSERT INTO Training_Assignment(member_id, trainer_id, assigned_date, assignment_status) VALUES(%s, %s, CURDATE(), 'Active')",
            (member_id, trainer_id),
        )
        flash("Trainer assigned.", "success")
    except ValueError as e:
        flash(str(e), "danger")
    except mysql.connector.Error as e:
        flash(friendly_db_error(e), "danger")
    return redirect(url_for("trainers"))


@app.post("/trainers/assignments/<int:assignment_id>/status")
@login_required
def update_assignment_status(assignment_id):
    try:
        status = validate_enum(request.form.get("assignment_status"), VALID_ASSIGNMENT_STATUS, "Assignment status")
        _, rowcount = execute(
            "UPDATE Training_Assignment SET assignment_status=%s WHERE assignment_id=%s",
            (status, assignment_id),
        )
        if rowcount:
            flash(f"Assignment marked as {status}.", "success")
        else:
            flash("Training assignment not found.", "warning")
    except ValueError as e:
        flash(str(e), "danger")
    except mysql.connector.Error as e:
        flash(friendly_db_error(e), "danger")
    return redirect(url_for("trainers"))


@app.get("/analytics")
@login_required
def analytics():
    return render_template("analytics.html")


@app.get("/api/analytics")
@login_required
def analytics_api():
    conn = None
    cur = None
    try:
        conn = get_db()
        cur = conn.cursor(dictionary=True)

        cur.execute(
            """SELECT DATE_FORMAT(attendance_date, '%Y-%m') label, COUNT(*) value
               FROM Attendance
               WHERE attendance_date >= DATE_SUB(CURDATE(), INTERVAL 11 MONTH)
               GROUP BY label ORDER BY label"""
        )
        att_rows = cur.fetchall()

        cur.execute(
            """SELECT DATE_FORMAT(payment_date, '%Y-%m') label, SUM(amount) value
               FROM Payment
               WHERE payment_status = 'Successful'
                 AND payment_date >= DATE_SUB(CURDATE(), INTERVAL 11 MONTH)
               GROUP BY label ORDER BY label"""
        )
        rev_rows = [
            {"label": r["label"], "value": float(r["value"] or 0)}
            for r in cur.fetchall()
        ]

        cur.execute(
            """SELECT p.plan_name label, COUNT(ms.membership_id) value
               FROM Membership_Plan p
               LEFT JOIN Membership ms ON p.plan_id = ms.plan_id
               GROUP BY p.plan_id, p.plan_name
               ORDER BY value DESC"""
        )
        plan_rows = cur.fetchall()

        cur.execute(
            """SELECT CASE
                        WHEN membership_status = 'Cancelled' THEN 'Cancelled'
                        WHEN start_date > CURDATE() THEN 'Upcoming'
                        WHEN end_date < CURDATE() THEN 'Expired'
                        WHEN membership_status = 'Active' THEN 'Active'
                        ELSE 'Expired'
                      END label,
                      COUNT(*) value
               FROM Membership
               GROUP BY label"""
        )
        status_rows = cur.fetchall()

        cur.execute(
            """SELECT p.plan_name, COUNT(*) subscriptions
               FROM Membership ms
               JOIN Membership_Plan p ON ms.plan_id = p.plan_id
               GROUP BY p.plan_id, p.plan_name
               ORDER BY subscriptions DESC
               LIMIT 1"""
        )
        popular = cur.fetchone()

        cur.execute(
            """SELECT m.full_name, COUNT(a.attendance_id) visits
               FROM Member m
               JOIN Attendance a ON m.member_id = a.member_id
               GROUP BY m.member_id, m.full_name
               ORDER BY visits DESC
               LIMIT 5"""
        )
        most_active = cur.fetchall()

        cur.execute(
            """SELECT m.full_name, COUNT(a.attendance_id) visits
               FROM Member m
               LEFT JOIN Attendance a ON m.member_id = a.member_id
                 AND a.attendance_date >= DATE_SUB(CURDATE(), INTERVAL 30 DAY)
               WHERE m.status = 'Active'
               GROUP BY m.member_id, m.full_name
               HAVING visits <= 2
               ORDER BY visits, m.full_name
               LIMIT 10"""
        )
        low_attendance = cur.fetchall()

        cur.execute(
            """SELECT COUNT(*) total
               FROM Attendance
               WHERE YEAR(attendance_date) = YEAR(CURDATE())
                 AND MONTH(attendance_date) = MONTH(CURDATE())"""
        )
        monthly_total = cur.fetchone()["total"]

        return jsonify(
            {
                "attendance": att_rows,
                "revenue": rev_rows,
                "plans": plan_rows,
                "status": status_rows,
                "popular": popular,
                "most_active": most_active,
                "low_attendance": low_attendance,
                "monthly_attendance": monthly_total,
            }
        )
    except mysql.connector.Error:
        app.logger.exception("Analytics API query failed")
        return jsonify({"error": "Could not load analytics from MySQL."}), 500
    finally:
        if cur:
            cur.close()
        if conn:
            conn.close()


@app.get("/reports")
@login_required
def reports():
    conn = get_db()
    cur = conn.cursor(dictionary=True)
    try:
        cur.execute(
            """SELECT m.full_name, p.plan_name, ms.end_date, DATEDIFF(ms.end_date, CURDATE()) days_left
               FROM Membership ms
               JOIN Member m ON ms.member_id = m.member_id
               JOIN Membership_Plan p ON ms.plan_id = p.plan_id
               WHERE ms.membership_status = 'Active'
                 AND ms.end_date BETWEEN CURDATE() AND DATE_ADD(CURDATE(), INTERVAL 7 DAY)
                 AND ms.start_date <= CURDATE()
               ORDER BY ms.end_date"""
        )
        expiring = cur.fetchall()

        cur.execute(
            """SELECT m.member_id, m.full_name
               FROM Member m
               LEFT JOIN Attendance a ON m.member_id = a.member_id
               WHERE a.attendance_id IS NULL
               ORDER BY m.full_name"""
        )
        never = cur.fetchall()

        cur.execute(
            """SELECT m.full_name, COUNT(a.attendance_id) visits
               FROM Member m
               JOIN Attendance a ON m.member_id = a.member_id
               GROUP BY m.member_id, m.full_name
               HAVING visits > (
                 SELECT AVG(member_visits)
                 FROM (SELECT COUNT(*) member_visits FROM Attendance GROUP BY member_id) x
               )
               ORDER BY visits DESC"""
        )
        above_average = cur.fetchall()

        cur.execute(
            """SELECT DATE_FORMAT(payment_date, '%Y-%m') month, SUM(amount) revenue
               FROM Payment
               WHERE payment_status = 'Successful'
               GROUP BY month
               ORDER BY month DESC
               LIMIT 12"""
        )
        revenue = cur.fetchall()
    finally:
        cur.close()
        conn.close()
    return render_template(
        "reports.html",
        expiring=expiring,
        never=never,
        above_average=above_average,
        revenue=revenue,
    )


# ---------------------------------------------------------------------------
# Error Handlers
# ---------------------------------------------------------------------------


@app.errorhandler(404)
def not_found(_err):
    if request.path.startswith("/api/"):
        return jsonify({"error": "Endpoint not found."}), 404
    return render_template("error.html", code=404, title="Page not found", message="The page you requested does not exist."), 404


@app.errorhandler(403)
def forbidden(_err):
    if request.path.startswith("/api/"):
        return jsonify({"error": "Forbidden."}), 403
    return render_template("error.html", code=403, title="Access denied", message="You do not have permission to perform this action."), 403


@app.errorhandler(500)
def server_error(err):
    app.logger.exception("Unhandled server error: %s", err)
    if request.path.startswith("/api/"):
        return jsonify({"error": "Internal server error."}), 500
    return render_template("error.html", code=500, title="Something went wrong", message="An unexpected error occurred. Please try again."), 500


if __name__ == "__main__":
    app.run(debug=os.getenv("FLASK_DEBUG", "0").lower() in {"1", "true", "yes"})
