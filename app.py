
import os
import secrets
import pyodbc

from datetime import date

from flask import (
    Flask, render_template, request,
    redirect, url_for, flash, session, abort
)

from database import (
    fetch_all, fetch_one,
    execute_query, get_connection
)

app = Flask(__name__)

app.secret_key = os.getenv(
    "SECRET_KEY", os.urandom(32)
)


# =====================================
# حماية نماذج الإضافة والتعديل والحذف
# =====================================

@app.context_processor
def inject_token():

    if "csrf_token" not in session:
        session["csrf_token"] = secrets.token_hex(32)

    return dict(csrf_token=session["csrf_token"])


@app.before_request
def check_token():

    if request.method == "POST":

        token = request.form.get("csrf_token", "")

        expected = session.get("csrf_token", "")

        if not expected or not secrets.compare_digest(
            token, expected
        ):
            abort(400)


# =====================================
# إعدادات الجداول والحقول
# =====================================

PAGES = {

    "books": {
        "title": "إدارة الكتب",
        "single": "كتاب",
        "table": "Books",
        "pk": "BookID",
        "fields": [
            ("Title", "اسم الكتاب", "text", True, 100),
            ("Author", "المؤلف", "text", True, 60),
            ("PublishYear", "سنة النشر", "number", False, 9999),
            ("ISBN", "الرقم الدولي ISBN", "text", False, 13),
            ("Copies", "إجمالي النسخ", "number", True, 2147483647),
            ("CategoryID", "التصنيف", "select", True, None)
        ],
        "query": """
            SELECT B.*, C.CategoryName,
            B.Copies - (
                SELECT COUNT(*)
                FROM Borrowing R
                WHERE R.BookID = B.BookID
                AND R.ReturnDate IS NULL
            ) AS Available
            FROM Books B
            JOIN Categories C
            ON B.CategoryID = C.CategoryID
        """,
        "columns": [
            ("BookID", "الكود"),
            ("Title", "اسم الكتاب"),
            ("Author", "المؤلف"),
            ("PublishYear", "سنة النشر"),
            ("ISBN", "ISBN"),
            ("CategoryName", "التصنيف"),
            ("Copies", "النسخ"),
            ("Available", "المتاح")
        ]
    },

    "categories": {
        "title": "إدارة التصنيفات",
        "single": "تصنيف",
        "table": "Categories",
        "pk": "CategoryID",
        "fields": [
            ("CategoryName", "اسم التصنيف", "text", True, 50),
            ("Description", "الوصف", "textarea", False, 200)
        ],
        "query": """
            SELECT C.*,
            (SELECT COUNT(*) FROM Books B
             WHERE B.CategoryID = C.CategoryID)
             AS BookCount
            FROM Categories C
        """,
        "columns": [
            ("CategoryID", "الكود"),
            ("CategoryName", "اسم التصنيف"),
            ("Description", "الوصف"),
            ("BookCount", "عدد الكتب")
        ]
    },

    "members": {
        "title": "إدارة الأعضاء",
        "single": "عضو",
        "table": "Members",
        "pk": "MemberID",
        "fields": [
            ("MemberName", "اسم العضو", "text", True, 60),
            ("Phone", "رقم الهاتف", "tel", False, 15),
            ("Email", "البريد الإلكتروني", "email", False, 60),
            ("BirthDate", "تاريخ الميلاد", "date", False, None),
            ("JoinDate", "تاريخ الانضمام", "date", True, None)
        ],
        "query": "SELECT * FROM Members",
        "columns": [
            ("MemberID", "الكود"),
            ("MemberName", "اسم العضو"),
            ("Phone", "الهاتف"),
            ("Email", "البريد الإلكتروني"),
            ("BirthDate", "تاريخ الميلاد"),
            ("JoinDate", "تاريخ الانضمام")
        ]
    },

    "cards": {
        "title": "بطاقات العضوية",
        "single": "بطاقة",
        "table": "MembershipCards",
        "pk": "CardID",
        "fields": [
            ("MemberID", "اسم العضو", "select", True, None),
            ("IssueDate", "تاريخ الإصدار", "date", True, None),
            ("ExpiryDate", "تاريخ الانتهاء", "date", True, None)
        ],
        "query": """
            SELECT C.*, M.MemberName,
            CASE
                WHEN C.ExpiryDate < CAST(GETDATE() AS DATE)
                THEN N'منتهية'
                ELSE N'سارية'
            END AS CardStatus
            FROM MembershipCards C
            JOIN Members M
            ON C.MemberID = M.MemberID
        """,
        "columns": [
            ("CardID", "كود البطاقة"),
            ("MemberName", "اسم العضو"),
            ("IssueDate", "تاريخ الإصدار"),
            ("ExpiryDate", "تاريخ الانتهاء"),
            ("CardStatus", "الحالة")
        ]
    },

    "librarians": {
        "title": "أمناء المكتبة",
        "single": "أمين مكتبة",
        "table": "Librarians",
        "pk": "LibrarianID",
        "fields": [
            ("LibrarianName", "الاسم", "text", True, 60),
            ("Phone", "رقم الهاتف", "tel", False, 15),
            ("HireDate", "تاريخ التعيين", "date", False, None)
        ],
        "query": "SELECT * FROM Librarians",
        "columns": [
            ("LibrarianID", "الكود"),
            ("LibrarianName", "اسم أمين المكتبة"),
            ("Phone", "رقم الهاتف"),
            ("HireDate", "تاريخ التعيين")
        ]
    }

}


# =====================================
# استعلام الإعارات
# =====================================

BORROW_QUERY = """
    SELECT
        B.*,
        M.MemberName,
        K.Title,
        L.LibrarianName,

        CASE
            WHEN B.ReturnDate IS NOT NULL
            THEN 'returned'

            WHEN B.DueDate < CAST(GETDATE() AS DATE)
            THEN 'overdue'

            ELSE 'active'

        END AS Status

    FROM Borrowing B

    JOIN Members M
    ON B.MemberID = M.MemberID

    JOIN Books K
    ON B.BookID = K.BookID

    JOIN Librarians L
    ON B.LibrarianID = L.LibrarianID
"""


# =====================================
# تنسيق التواريخ
# =====================================

@app.template_filter("format_date")
def format_date(value):

    if value is None:
        return ""

    if hasattr(value, "strftime"):
        return value.strftime("%Y-%m-%d")

    return str(value)


# =====================================
# الصفحة الرئيسية
# =====================================

@app.route("/")
def home():

    stats = fetch_one("""
        SELECT
        (SELECT COUNT(*) FROM Books) AS books,
        (SELECT COUNT(*) FROM Members) AS members,
        (SELECT COUNT(*) FROM Categories) AS categories,
        (SELECT COUNT(*) FROM MembershipCards) AS cards,
        (SELECT COUNT(*) FROM Librarians) AS librarians,
        (SELECT COUNT(*) FROM Borrowing) AS borrowing,

        (SELECT COUNT(*) FROM Borrowing
         WHERE ReturnDate IS NULL) AS active,

        (SELECT COUNT(*) FROM Borrowing
         WHERE ReturnDate IS NULL
         AND DueDate < CAST(GETDATE() AS DATE))
         AS overdue
    """)

    recent = fetch_all(
        BORROW_QUERY.replace(
            "SELECT", "SELECT TOP 5", 1
        ) + " ORDER BY B.BorrowID DESC"
    )

    return render_template(
        "index.html",
        stats=stats,
        recent=recent
    )


# =====================================
# تجهيز القوائم المنسدلة
# =====================================

def get_options():

    return {

        "CategoryID": fetch_all("""
            SELECT CategoryID AS id,
                   CategoryName AS name
            FROM Categories
            ORDER BY CategoryName
        """),

        "MemberID": fetch_all("""
            SELECT MemberID AS id,
                   MemberName AS name
            FROM Members
            ORDER BY MemberName
        """),

        "BookID": fetch_all("""
            SELECT BookID AS id,
                   Title AS name
            FROM Books
            ORDER BY Title
        """),

        "LibrarianID": fetch_all("""
            SELECT LibrarianID AS id,
                   LibrarianName AS name
            FROM Librarians
            ORDER BY LibrarianName
        """)

    }


# =====================================
# قراءة البيانات والتحقق منها
# =====================================

def read_fields(fields):

    values = []

    for name, label, kind, required, limit in fields:

        value = request.form.get(name, "").strip()

        if not value:

            if required:
                raise ValueError(
                    f"يجب إدخال {label}"
                )

            values.append(None)
            continue

        if kind in ("number", "select"):

            value = int(value)

            if value < 0:
                raise ValueError(
                    f"قيمة {label} غير صحيحة"
                )

            if limit is not None and value > limit:
                raise ValueError(
                    f"قيمة {label} أكبر من الحد المسموح"
                )

        elif kind == "date":

            value = date.fromisoformat(value)

        elif limit is not None and len(value) > limit:

            raise ValueError(
                f"عدد حروف {label} أكبر من المسموح"
            )

        values.append(value)

    return values


# =====================================
# التحقق من قواعد البيانات
# =====================================

def validate_data(page, data):

    if page == "members":

        birth = data.get("BirthDate")

        if birth and birth >= date.today():
            raise ValueError(
                "تاريخ الميلاد يجب أن يكون في الماضي"
            )

    if page == "cards":

        if data["ExpiryDate"] <= data["IssueDate"]:

            raise ValueError(
                "تاريخ الانتهاء يجب أن يكون بعد الإصدار"
            )


# =====================================
# عرض صفحات الإدارة
# =====================================

@app.route("/<page>")
def manage(page):

    if page not in PAGES:
        abort(404)

    config = PAGES[page]

    rows = fetch_all(config["query"])

    return render_template(
        page + ".html",
        page=page,
        config=config,
        rows=rows,
        options=get_options(),
        today=date.today().isoformat()
    )


# =====================================
# إضافة سجل جديد
# =====================================

@app.route("/<page>/add", methods=["POST"])
def add_record(page):

    if page not in PAGES:
        abort(404)

    config = PAGES[page]

    try:

        fields = config["fields"]

        columns = [field[0] for field in fields]

        values = read_fields(fields)

        validate_data(
            page, dict(zip(columns, values))
        )

        placeholders = ", ".join(
            ["?"] * len(columns)
        )

        sql = (
            f"INSERT INTO {config['table']} "
            f"({', '.join(columns)}) "
            f"VALUES ({placeholders})"
        )

        execute_query(sql, values)

        flash("تمت الإضافة بنجاح", "success")

    except ValueError as error:

        flash(str(error), "danger")

    except pyodbc.Error:

        flash(
            "تعذرت الإضافة. تأكد من البيانات وعدم تكرار بطاقة العضوية.",
            "danger"
        )

    return redirect(
        url_for("manage", page=page)
    )


# =====================================
# تعديل سجل
# =====================================

@app.route(
    "/<page>/edit/<int:record_id>",
    methods=["POST"]
)
def edit_record(page, record_id):

    if page not in PAGES:
        abort(404)

    config = PAGES[page]

    conn = None

    try:

        fields = config["fields"]

        columns = [field[0] for field in fields]

        values = read_fields(fields)

        data = dict(zip(columns, values))

        validate_data(page, data)

        assignments = ", ".join(
            f"{column} = ?" for column in columns
        )

        sql = (
            f"UPDATE {config['table']} "
            f"SET {assignments} "
            f"WHERE {config['pk']} = ?"
        )

        conn = get_connection()
        cursor = conn.cursor()

        if page == "books":

            cursor.execute("""
                SELECT BookID FROM Books
                WITH (UPDLOCK, HOLDLOCK)
                WHERE BookID = ?
            """, record_id)

            if not cursor.fetchone():
                raise ValueError("الكتاب غير موجود")

            cursor.execute("""
                SELECT COUNT(*)
                FROM Borrowing
                WHERE BookID = ?
                AND ReturnDate IS NULL
            """, record_id)

            active = cursor.fetchone()[0]

            if data["Copies"] < active:
                raise ValueError(
                    "عدد النسخ لا يمكن أن يقل عن النسخ المستعارة"
                )

        cursor.execute(
            sql, values + [record_id]
        )

        if cursor.rowcount == 0:
            raise ValueError("السجل غير موجود")

        conn.commit()

        flash("تم تعديل البيانات بنجاح", "success")

    except ValueError as error:

        if conn:
            conn.rollback()

        flash(str(error), "danger")

    except pyodbc.Error:

        if conn:
            conn.rollback()

        flash("تعذر تعديل البيانات", "danger")

    finally:

        if conn:
            conn.close()

    return redirect(
        url_for("manage", page=page)
    )


# =====================================
# حذف سجل
# =====================================

@app.route(
    "/<page>/delete/<int:record_id>",
    methods=["POST"]
)
def delete_record(page, record_id):

    if page not in PAGES:
        abort(404)

    config = PAGES[page]

    try:

        affected = execute_query(
            f"DELETE FROM {config['table']} "
            f"WHERE {config['pk']} = ?",
            (record_id,)
        )

        if affected == 0:
            flash("السجل غير موجود", "warning")

        else:
            flash("تم الحذف بنجاح", "success")

    except pyodbc.Error:

        flash(
            "لا يمكن حذف السجل إذا كان مرتبطاً ببيانات أخرى.",
            "danger"
        )

    return redirect(
        url_for("manage", page=page)
    )


# =====================================
# صفحة الإعارات
# =====================================

@app.route("/borrowing")
def borrowing():

    rows = fetch_all(
        BORROW_QUERY +
        " ORDER BY B.BorrowID DESC"
    )

    books = fetch_all("""
        SELECT B.BookID, B.Title,

        B.Copies - (
            SELECT COUNT(*)
            FROM Borrowing R
            WHERE R.BookID = B.BookID
            AND R.ReturnDate IS NULL
        ) AS Available

        FROM Books B
        ORDER BY B.Title
    """)

    return render_template(
        "borrowing.html",
        rows=rows,
        books=books,
        options=get_options(),
        today=date.today().isoformat()
    )


# =====================================
# إضافة عملية إعارة
# =====================================

@app.route("/borrowing/add", methods=["POST"])
def add_borrowing():

    conn = None

    try:

        member_id = int(request.form["MemberID"])

        book_id = int(request.form["BookID"])

        librarian_id = int(
            request.form["LibrarianID"]
        )

        borrow_date = date.fromisoformat(
            request.form["BorrowDate"]
        )

        due_date = date.fromisoformat(
            request.form["DueDate"]
        )

        if due_date <= borrow_date:
            raise ValueError(
                "موعد الإرجاع يجب أن يكون بعد تاريخ الإعارة"
            )

        if borrow_date > date.today():
            raise ValueError(
                "تاريخ الإعارة لا يمكن أن يكون في المستقبل"
            )

        conn = get_connection()

        cursor = conn.cursor()

        # منع استعارة نسخة غير متاحة

        cursor.execute("""
            SELECT Copies
            FROM Books WITH (UPDLOCK, HOLDLOCK)
            WHERE BookID = ?
        """, book_id)

        book = cursor.fetchone()

        if not book:
            raise ValueError("الكتاب غير موجود")

        cursor.execute("""
            SELECT COUNT(*)
            FROM Borrowing
            WHERE BookID = ?
            AND ReturnDate IS NULL
        """, book_id)

        borrowed = cursor.fetchone()[0]

        if book[0] <= borrowed:
            raise ValueError(
                "لا توجد نسخ متاحة من هذا الكتاب"
            )

        cursor.execute("""
            INSERT INTO Borrowing
            (
                MemberID,
                BookID,
                LibrarianID,
                BorrowDate,
                DueDate,
                ReturnDate
            )
            VALUES (?, ?, ?, ?, ?, NULL)
        """, (
            member_id,
            book_id,
            librarian_id,
            borrow_date,
            due_date
        ))

        conn.commit()

        flash(
            "تم تسجيل الإعارة بنجاح",
            "success"
        )

    except (ValueError, KeyError) as error:

        if conn:
            conn.rollback()

        flash(str(error), "danger")

    except pyodbc.Error:

        if conn:
            conn.rollback()

        flash("تعذر تسجيل الإعارة", "danger")

    finally:

        if conn:
            conn.close()

    return redirect(url_for("borrowing"))


# =====================================
# إرجاع كتاب
# =====================================

@app.route(
    "/borrowing/return/<int:borrow_id>",
    methods=["POST"]
)
def return_book(borrow_id):

    try:

        affected = execute_query("""
            UPDATE Borrowing
            SET ReturnDate = GETDATE()
            WHERE BorrowID = ?
            AND ReturnDate IS NULL
            AND BorrowDate <= GETDATE()
        """, (borrow_id,))

        if affected:

            flash(
                "تم إرجاع الكتاب بنجاح",
                "success"
            )

        else:

            flash(
                "الإعارة غير موجودة أو تم إرجاعها بالفعل",
                "warning"
            )

    except pyodbc.Error:

        flash("تعذر إرجاع الكتاب", "danger")

    return redirect(url_for("borrowing"))


# =====================================
# تعديل موعد إرجاع الإعارة
# =====================================

@app.route(
    "/borrowing/edit/<int:borrow_id>",
    methods=["POST"]
)
def edit_borrowing(borrow_id):

    try:

        due_date = date.fromisoformat(
            request.form["DueDate"]
        )

        affected = execute_query("""
            UPDATE Borrowing
            SET DueDate = ?
            WHERE BorrowID = ?
            AND ReturnDate IS NULL
            AND BorrowDate < ?
        """, (
            due_date,
            borrow_id,
            due_date
        ))

        if affected:

            flash("تم تعديل موعد الإرجاع", "success")

        else:

            flash(
                "التاريخ غير صالح أو الإعارة مغلقة",
                "warning"
            )

    except (ValueError, pyodbc.Error):

        flash("تعذر تعديل الإعارة", "danger")

    return redirect(url_for("borrowing"))


# =====================================
# حذف عملية إعارة
# =====================================

@app.route(
    "/borrowing/delete/<int:borrow_id>",
    methods=["POST"]
)
def delete_borrowing(borrow_id):

    try:

        affected = execute_query("""
            DELETE FROM Borrowing
            WHERE BorrowID = ?
            AND ReturnDate IS NOT NULL
        """, (borrow_id,))

        if affected:

            flash("تم حذف الإعارة", "success")

        else:

            flash(
                "يجب إرجاع الكتاب قبل حذف الإعارة",
                "warning"
            )

    except pyodbc.Error:

        flash("تعذر حذف الإعارة", "danger")

    return redirect(url_for("borrowing"))


# =====================================
# التقارير
# =====================================

@app.route("/reports")
def reports():

    rows = fetch_all(
        BORROW_QUERY +
        " ORDER BY B.DueDate"
    )

    active = [
        row for row in rows
        if row["Status"] != "returned"
    ]

    overdue = [
        row for row in rows
        if row["Status"] == "overdue"
    ]

    returned = [
        row for row in rows
        if row["Status"] == "returned"
    ]

    books = fetch_all("""
        SELECT
            B.Title,
            B.Author,
            B.Copies,

            COUNT(R.BorrowID) AS BorrowCount,

            SUM(
                CASE
                    WHEN R.BorrowID IS NOT NULL
                    AND R.ReturnDate IS NULL
                    THEN 1
                    ELSE 0
                END
            ) AS Borrowed

        FROM Books B

        LEFT JOIN Borrowing R
        ON B.BookID = R.BookID

        GROUP BY
            B.BookID,
            B.Title,
            B.Author,
            B.Copies

        ORDER BY BorrowCount DESC
    """)

    return render_template(
        "reports.html",
        active=active,
        overdue=overdue,
        returned=returned,
        books=books,
        today=date.today()
    )


# =====================================
# تشغيل البرنامج
# =====================================

if __name__ == "__main__":

    app.run(
        host="127.0.0.1",
        port=5000,
        debug=False
    )
