# Relational schema and normalization

## Relations

- **Admin**(`admin_id` PK, `username` UQ, `password_hash`, `created_at`)
- **Member**(`member_id` PK, `full_name`, `gender`, `date_of_birth`, `phone` UQ, `email` UQ, `address`, `join_date`, `status`)
- **Member_Account**(`member_id` PK/FK → Member, `username` UQ, `password_hash`): optional 1:1 login credentials, separated from profile data.
- **Membership_Plan**(`plan_id` PK, `plan_name` UQ, `duration_months`, `price`, `description`)
- **Membership**(`membership_id` PK, `member_id` FK → Member, `plan_id` FK → Membership_Plan, `start_date`, `end_date`, `membership_status`)
- **Payment**(`payment_id` PK, `membership_id` FK → Membership, `amount`, `payment_date`, `payment_method`, `payment_status`, `transaction_reference` UQ)
- **Attendance**(`attendance_id` PK, `member_id` FK → Member, `check_in`, `check_out`, `attendance_date`; UQ(`member_id`,`attendance_date`))
- **Trainer**(`trainer_id` PK, `trainer_name`, `specialization`, `phone` UQ, `salary`)
- **Training_Assignment**(`assignment_id` PK, `member_id` FK → Member, `trainer_id` FK → Trainer, `assigned_date`, `assignment_status`)

## Relationship cardinalities

- Member 1 — 0..N Membership: each membership term belongs to exactly one member; a member can renew over time.
- Membership_Plan 1 — 0..N Membership: a plan can be reused by many membership records.
- Membership 1 — 0..N Payment: partial, pending and repeat payments are separate transactions.
- Member 1 — 0..N Attendance: one row per member and calendar day, enforced with a unique key.
- Member 1 — 0..N Training_Assignment and Trainer 1 — 0..N Training_Assignment: the bridge relation records historical assignments.

## Normalization example

Suppose a single `GymRecord` table stored member name, phone, plan name, plan price, membership dates, payment amount, trainer name and attendance date on every row. Repeating a member across visits would duplicate their phone and plan facts. Changing a phone number would require many updates, and deleting the last visit could accidentally erase member details.

**1NF:** Store one value per field and one event per row. Payments and attendance are separate rows instead of comma-separated lists or repeated columns.

**2NF:** Every table uses a single-column surrogate primary key; non-key values depend on that table's complete key. The attendance uniqueness rule is an additional business key, not a composite primary key with partial dependencies.

**3NF:** Member facts live in `Member`, reusable plan facts live in `Membership_Plan`, and trainer details live in `Trainer`. Membership references a plan by key instead of copying its name and price. Payment references a membership rather than repeating member and plan attributes. Thus non-key attributes depend on the key, the whole key, and nothing but the key.

Calculated counts and revenues are not persisted in base tables. Views and aggregate queries derive them from attendance and successful payment records.
