import os
from flask import (
    Flask,
    abort,
    flash,
    jsonify,
    redirect,
    render_template,
    request,
    url_for,
)
from sqlalchemy import func, or_
from models import Book, Category, db, seed_sample_data

app = Flask(__name__)
app.config["SECRET_KEY"] = "baikiemtra-secret-key-pmnm-2026"
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///baikiemtra.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
app.json.ensure_ascii = False  # type: ignore

db.init_app(app)


# ==============================================================================
# JINJA TEMPLATE FILTERS
# ==============================================================================
@app.template_filter("vnd")
def vnd_format(value):
    """Định dạng số tiền sang định dạng tiền tệ Việt Nam (Ví dụ: 150.000 đ)"""
    try:
        val = int(value or 0)
        return f"{val:,} đ".replace(",", ".")
    except (ValueError, TypeError):
        return f"{value} đ"


# ==============================================================================
# KHỞI TẠO CSDL VÀ DỮ LIỆU MẪU KHI KHỞI ĐỘNG
# ==============================================================================
with app.app_context():
    os.makedirs(app.instance_path, exist_ok=True)
    db.create_all()
    seed_sample_data()


# ==============================================================================
# 1. DASHBOARD QUẢN LÝ TỔNG QUAN
# ==============================================================================
@app.route("/")
@app.route("/dashboard")
def dashboard():
    """Trang Dashboard tổng quan: số liệu thống kê, phân bố danh mục và sách mới nhất."""
    total_categories = db.session.scalar(db.select(func.count(Category.id))) or 0
    total_books = db.session.scalar(db.select(func.count(Book.id))) or 0
    total_copies = db.session.scalar(db.select(func.sum(Book.quantity))) or 0
    total_inventory_value = (
        db.session.scalar(db.select(func.sum(Book.price * Book.quantity))) or 0
    )
    avg_price = db.session.scalar(db.select(func.avg(Book.price))) or 0

    available_books = (
        db.session.scalar(db.select(func.count(Book.id)).where(Book.quantity > 0))
        or 0
    )
    out_of_stock = (
        db.session.scalar(db.select(func.count(Book.id)).where(Book.quantity == 0))
        or 0
    )

    # Thống kê phân bố theo danh mục
    categories_query = (
        db.session.execute(
            db.select(
                Category,
                func.count(Book.id).label("book_count"),
                func.coalesce(func.sum(Book.quantity), 0).label("total_stock"),
                func.coalesce(func.sum(Book.price * Book.quantity), 0).label(
                    "category_value"
                ),
            )
            .outerjoin(Category.books)
            .group_by(Category.id)
            .order_by(func.count(Book.id).desc())
        )
        .all()
    )

    category_stats = []
    for cat, b_count, stock, cat_val in categories_query:
        pct = round((b_count / total_books * 100), 1) if total_books > 0 else 0
        category_stats.append(
            {
                "category": cat,
                "book_count": b_count,
                "total_stock": stock,
                "category_value": cat_val,
                "percentage": pct,
            }
        )

    # 5 sách mới nhất
    recent_books = (
        db.session.execute(
            db.select(Book).order_by(Book.id.desc()).limit(5)
        )
        .scalars()
        .all()
    )

    return render_template(
        "dashboard.html",
        total_categories=total_categories,
        total_books=total_books,
        total_copies=total_copies,
        total_inventory_value=total_inventory_value,
        avg_price=avg_price,
        available_books=available_books,
        out_of_stock=out_of_stock,
        category_stats=category_stats,
        recent_books=recent_books,
    )


# ==============================================================================
# 2. WEB UI: CRUD DANH MỤC SÁCH
# ==============================================================================
@app.route("/categories")
def category_list():
    """Xem danh sách tất cả các danh mục sách."""
    search_q = request.args.get("q", "").strip()
    stmt = db.select(Category).order_by(Category.id.asc())
    if search_q:
        stmt = stmt.where(Category.name.ilike(f"%{search_q}%"))

    categories = db.session.execute(stmt).scalars().all()
    return render_template(
        "categories.html", categories=categories, search_q=search_q
    )


@app.route("/categories", methods=["POST"])
def category_create():
    """Thêm mới danh mục sách."""
    name = request.form.get("name", "").strip()
    description = request.form.get("description", "").strip()

    if not name:
        flash("Tên danh mục không được để trống!", "danger")
        return redirect(url_for("category_list"))

    # Kiểm tra trùng tên danh mục
    existing = db.session.scalar(
        db.select(Category).where(func.lower(Category.name) == name.lower())
    )
    if existing:
        flash(f"Danh mục '{name}' đã tồn tại!", "warning")
        return redirect(url_for("category_list"))

    new_cat = Category(name=name, description=description)
    db.session.add(new_cat)
    db.session.commit()
    flash(f"Thêm danh mục '{name}' thành công!", "success")
    return redirect(url_for("category_list"))


@app.route("/categories/<int:category_id>/edit", methods=["POST"])
def category_update(category_id):
    """Cập nhật thông tin danh mục sách."""
    cat = db.session.get(Category, category_id)
    if not cat:
        abort(404, description=f"Không tìm thấy danh mục ID = {category_id}")

    name = request.form.get("name", "").strip()
    description = request.form.get("description", "").strip()

    if not name:
        flash("Tên danh mục không được để trống!", "danger")
        return redirect(url_for("category_list"))

    # Kiểm tra trùng tên với danh mục khác
    existing = db.session.scalar(
        db.select(Category).where(
            func.lower(Category.name) == name.lower(), Category.id != category_id
        )
    )
    if existing:
        flash(f"Danh mục có tên '{name}' đã tồn tại!", "warning")
        return redirect(url_for("category_list"))

    cat.name = name
    cat.description = description
    db.session.commit()
    flash(f"Cập nhật danh mục '{cat.name}' thành công!", "success")
    return redirect(url_for("category_list"))


@app.route("/categories/<int:category_id>/delete", methods=["POST"])
def category_delete(category_id):
    """Xóa danh mục sách và tự động xóa sách con theo ràng buộc Cascade."""
    cat = db.session.get(Category, category_id)
    if not cat:
        abort(404, description=f"Không tìm thấy danh mục ID = {category_id}")

    name = cat.name
    book_count = len(cat.books)
    db.session.delete(cat)
    db.session.commit()
    flash(
        f"Đã xóa danh mục '{name}' và {book_count} cuốn sách liên quan!",
        "info",
    )
    return redirect(url_for("category_list"))


# ==============================================================================
# 3. WEB UI: CRUD SÁCH THEO DANH MỤC
# ==============================================================================
@app.route("/books")
def book_list():
    """Xem danh sách sách với bộ lọc theo danh mục, tìm kiếm và phân trang."""
    category_id_param = request.args.get("category_id", "").strip()
    search_q = request.args.get("q", "").strip()
    status_filter = request.args.get("status", "").strip()  # 'available' hoặc 'out'
    sort_by = request.args.get("sort", "newest").strip()
    page_param = request.args.get("page", "1").strip()

    try:
        page = max(1, int(page_param))
    except ValueError:
        page = 1

    stmt = db.select(Book)

    selected_category = None
    if category_id_param.isdigit():
        cat_id = int(category_id_param)
        selected_category = db.session.get(Category, cat_id)
        if selected_category:
            stmt = stmt.where(Book.category_id == cat_id)

    if search_q:
        stmt = stmt.where(
            or_(
                Book.title.ilike(f"%{search_q}%"),
                Book.author.ilike(f"%{search_q}%"),
            )
        )

    if status_filter == "available":
        stmt = stmt.where(Book.quantity > 0)
    elif status_filter == "out":
        stmt = stmt.where(Book.quantity == 0)

    # Sắp xếp
    if sort_by == "price_asc":
        stmt = stmt.order_by(Book.price.asc())
    elif sort_by == "price_desc":
        stmt = stmt.order_by(Book.price.desc())
    elif sort_by == "title":
        stmt = stmt.order_by(Book.title.asc())
    elif sort_by == "year":
        stmt = stmt.order_by(Book.published_year.desc().nullslast())
    else:  # 'newest'
        stmt = stmt.order_by(Book.id.desc())

    # Phân trang
    per_page = 6
    total_matching_books = db.session.scalar(
        db.select(func.count()).select_from(stmt.subquery())
    ) or 0
    pages = max(1, (total_matching_books + per_page - 1) // per_page)
    if page > pages:
        page = pages

    books = (
        db.session.execute(stmt.offset((page - 1) * per_page).limit(per_page))
        .scalars()
        .all()
    )

    all_categories = (
        db.session.execute(db.select(Category).order_by(Category.name.asc()))
        .scalars()
        .all()
    )

    return render_template(
        "books.html",
        books=books,
        categories=all_categories,
        selected_category=selected_category,
        search_q=search_q,
        status_filter=status_filter,
        sort_by=sort_by,
        page=page,
        pages=pages,
        total_items=total_matching_books,
    )


@app.route("/books/new", methods=["GET", "POST"])
def book_create():
    """Giao diện & xử lý thêm sách mới."""
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        author = request.form.get("author", "").strip()
        price_val = request.form.get("price", "0").strip()
        quantity_val = request.form.get("quantity", "1").strip()
        year_val = request.form.get("published_year", "").strip()
        category_id_val = request.form.get("category_id", "").strip()
        description = request.form.get("description", "").strip()

        # Validation
        errors = []
        if not title:
            errors.append("Tiêu đề sách không được để trống!")
        if not author:
            errors.append("Tác giả không được để trống!")

        try:
            price = max(0, int(price_val))
        except ValueError:
            errors.append("Giá tiền phải là số nguyên không âm!")
            price = 0

        try:
            quantity = max(0, int(quantity_val))
        except ValueError:
            errors.append("Số lượng phải là số nguyên không âm!")
            quantity = 1

        published_year = None
        if year_val:
            try:
                published_year = int(year_val)
            except ValueError:
                errors.append("Năm xuất bản phải là số nguyên hợp lệ!")

        category = None
        if category_id_val.isdigit():
            category = db.session.get(Category, int(category_id_val))
        if not category:
            errors.append("Vui lòng chọn danh mục hợp lệ!")

        if errors:
            for err in errors:
                flash(err, "danger")
            all_categories = (
                db.session.execute(db.select(Category).order_by(Category.name.asc()))
                .scalars()
                .all()
            )
            return render_template(
                "book_form.html",
                action="create",
                categories=all_categories,
                form_data=request.form,
            )

        new_book = Book(
            title=title,
            author=author,
            price=price,
            quantity=quantity,
            published_year=published_year,
            description=description,
            category=category,
        )
        db.session.add(new_book)
        db.session.commit()
        flash(f"Thêm sách '{new_book.title}' thành công!", "success")
        return redirect(url_for("book_list", category_id=category.id))

    # GET request
    preselected_cat_id = request.args.get("category_id", "")
    all_categories = (
        db.session.execute(db.select(Category).order_by(Category.name.asc()))
        .scalars()
        .all()
    )
    return render_template(
        "book_form.html",
        action="create",
        categories=all_categories,
        preselected_cat_id=preselected_cat_id,
        form_data={},
    )


@app.route("/books/<int:book_id>")
def book_detail(book_id):
    """Xem chi tiết một cuốn sách."""
    book = db.session.get(Book, book_id)
    if not book:
        abort(404, description=f"Không tìm thấy sách với ID = {book_id}")

    # Lấy các sách liên quan cùng danh mục
    related_books = (
        db.session.execute(
            db.select(Book)
            .where(Book.category_id == book.category_id, Book.id != book.id)
            .limit(3)
        )
        .scalars()
        .all()
    )

    return render_template("book_detail.html", book=book, related_books=related_books)


@app.route("/books/<int:book_id>/edit", methods=["GET", "POST"])
def book_update(book_id):
    """Giao diện & xử lý cập nhật thông tin sách."""
    book = db.session.get(Book, book_id)
    if not book:
        abort(404, description=f"Không tìm thấy sách với ID = {book_id}")

    if request.method == "POST":
        title = request.form.get("title", "").strip()
        author = request.form.get("author", "").strip()
        price_val = request.form.get("price", "0").strip()
        quantity_val = request.form.get("quantity", "1").strip()
        year_val = request.form.get("published_year", "").strip()
        category_id_val = request.form.get("category_id", "").strip()
        description = request.form.get("description", "").strip()

        errors = []
        if not title:
            errors.append("Tiêu đề sách không được để trống!")
        if not author:
            errors.append("Tác giả không được để trống!")

        try:
            price = max(0, int(price_val))
        except ValueError:
            errors.append("Giá tiền phải là số nguyên không âm!")
            price = book.price

        try:
            quantity = max(0, int(quantity_val))
        except ValueError:
            errors.append("Số lượng phải là số nguyên không âm!")
            quantity = book.quantity

        published_year = None
        if year_val:
            try:
                published_year = int(year_val)
            except ValueError:
                errors.append("Năm xuất bản không hợp lệ!")

        category = None
        if category_id_val.isdigit():
            category = db.session.get(Category, int(category_id_val))
        if not category:
            errors.append("Vui lòng chọn danh mục hợp lệ!")

        if errors:
            for err in errors:
                flash(err, "danger")
            all_categories = (
                db.session.execute(db.select(Category).order_by(Category.name.asc()))
                .scalars()
                .all()
            )
            return render_template(
                "book_form.html",
                action="update",
                book=book,
                categories=all_categories,
                form_data=request.form,
            )

        book.title = title
        book.author = author
        book.price = price
        book.quantity = quantity
        book.published_year = published_year
        book.description = description
        book.category = category

        db.session.commit()
        flash(f"Cập nhật sách '{book.title}' thành công!", "success")
        return redirect(url_for("book_detail", book_id=book.id))

    # GET request
    all_categories = (
        db.session.execute(db.select(Category).order_by(Category.name.asc()))
        .scalars()
        .all()
    )
    return render_template(
        "book_form.html",
        action="update",
        book=book,
        categories=all_categories,
        form_data={},
    )


@app.route("/books/<int:book_id>/delete", methods=["POST"])
def book_delete(book_id):
    """Xóa sách khỏi CSDL."""
    book = db.session.get(Book, book_id)
    if not book:
        abort(404, description=f"Không tìm thấy sách với ID = {book_id}")

    title = book.title
    cat_id = book.category_id
    db.session.delete(book)
    db.session.commit()
    flash(f"Đã xóa cuốn sách '{title}'!", "info")
    return redirect(url_for("book_list", category_id=cat_id))


# ==============================================================================
# 4. RESTFUL API ENDPOINTS (Chuẩn RESTful API Principles)
# ==============================================================================
@app.route("/api/stats", methods=["GET"])
def api_stats():
    """API Thống kê Dashboard (JSON)"""
    total_categories = db.session.scalar(db.select(func.count(Category.id))) or 0
    total_books = db.session.scalar(db.select(func.count(Book.id))) or 0
    total_copies = db.session.scalar(db.select(func.sum(Book.quantity))) or 0
    total_inventory_value = (
        db.session.scalar(db.select(func.sum(Book.price * Book.quantity))) or 0
    )
    avg_price = db.session.scalar(db.select(func.avg(Book.price))) or 0
    available_books = (
        db.session.scalar(db.select(func.count(Book.id)).where(Book.quantity > 0))
        or 0
    )
    out_of_stock = (
        db.session.scalar(db.select(func.count(Book.id)).where(Book.quantity == 0))
        or 0
    )

    return jsonify(
        {
            "status": "success",
            "data": {
                "total_categories": total_categories,
                "total_books": total_books,
                "total_copies": total_copies,
                "total_inventory_value": total_inventory_value,
                "avg_price": round(float(avg_price), 2),
                "available_books": available_books,
                "out_of_stock": out_of_stock,
            },
        }
    )


# --- API Danh mục Sách ---
@app.route("/api/categories", methods=["GET"])
def api_get_categories():
    """Lấy danh sách tất cả các danh mục sách."""
    categories = (
        db.session.execute(db.select(Category).order_by(Category.id.asc()))
        .scalars()
        .all()
    )
    return jsonify({"status": "success", "data": [c.to_dict() for c in categories]}), 200


@app.route("/api/categories", methods=["POST"])
def api_create_category():
    """Tạo mới danh mục sách."""
    payload = request.get_json(silent=True) or {}
    name = payload.get("name", "").strip()
    description = payload.get("description", "").strip()

    if not name:
        return (
            jsonify({"status": "error", "message": "Tên danh mục không được để trống"}),
            400,
        )

    existing = db.session.scalar(
        db.select(Category).where(func.lower(Category.name) == name.lower())
    )
    if existing:
        return (
            jsonify({"status": "error", "message": f"Danh mục '{name}' đã tồn tại"}),
            409,
        )

    cat = Category(name=name, description=description)
    db.session.add(cat)
    db.session.commit()
    return jsonify({"status": "success", "data": cat.to_dict()}), 201


@app.route("/api/categories/<int:category_id>", methods=["GET"])
def api_get_category_detail(category_id):
    """Chi tiết danh mục cùng danh sách sách thuộc danh mục đó."""
    cat = db.session.get(Category, category_id)
    if not cat:
        return (
            jsonify(
                {
                    "status": "error",
                    "message": f"Không tìm thấy danh mục ID = {category_id}",
                }
            ),
            404,
        )

    data = cat.to_dict()
    data["books"] = [b.to_dict() for b in cat.books]
    return jsonify({"status": "success", "data": data}), 200


@app.route("/api/categories/<int:category_id>", methods=["PUT", "PATCH"])
def api_update_category(category_id):
    """Cập nhật thông tin danh mục sách."""
    cat = db.session.get(Category, category_id)
    if not cat:
        return (
            jsonify(
                {
                    "status": "error",
                    "message": f"Không tìm thấy danh mục ID = {category_id}",
                }
            ),
            404,
        )

    payload = request.get_json(silent=True) or {}
    name = payload.get("name")
    description = payload.get("description")

    if name is not None:
        name = name.strip()
        if not name:
            return (
                jsonify(
                    {"status": "error", "message": "Tên danh mục không được để trống"}
                ),
                400,
            )
        existing = db.session.scalar(
            db.select(Category).where(
                func.lower(Category.name) == name.lower(), Category.id != category_id
            )
        )
        if existing:
            return (
                jsonify(
                    {"status": "error", "message": f"Danh mục '{name}' đã tồn tại"}
                ),
                409,
            )
        cat.name = name

    if description is not None:
        cat.description = description.strip()

    db.session.commit()
    return jsonify({"status": "success", "data": cat.to_dict()}), 200


@app.route("/api/categories/<int:category_id>", methods=["DELETE"])
def api_delete_category(category_id):
    """Xóa danh mục sách (Cascade xóa các sách liên quan)."""
    cat = db.session.get(Category, category_id)
    if not cat:
        return (
            jsonify(
                {
                    "status": "error",
                    "message": f"Không tìm thấy danh mục ID = {category_id}",
                }
            ),
            404,
        )

    db.session.delete(cat)
    db.session.commit()
    return jsonify({"status": "success", "message": "Đã xóa danh mục thành công"}), 200


# --- API Sách theo Danh mục ---
@app.route("/api/categories/<int:category_id>/books", methods=["GET"])
def api_get_books_by_category(category_id):
    """Lấy danh sách sách của một danh mục cụ thể."""
    cat = db.session.get(Category, category_id)
    if not cat:
        return (
            jsonify(
                {
                    "status": "error",
                    "message": f"Không tìm thấy danh mục ID = {category_id}",
                }
            ),
            404,
        )

    return (
        jsonify(
            {
                "status": "success",
                "category": cat.name,
                "data": [b.to_dict() for b in cat.books],
            }
        ),
        200,
    )


@app.route("/api/categories/<int:category_id>/books", methods=["POST"])
def api_create_book_in_category(category_id):
    """Thêm trực tiếp một cuốn sách mới vào danh mục cụ thể."""
    cat = db.session.get(Category, category_id)
    if not cat:
        return (
            jsonify(
                {
                    "status": "error",
                    "message": f"Không tìm thấy danh mục ID = {category_id}",
                }
            ),
            404,
        )

    payload = request.get_json(silent=True) or {}
    title = payload.get("title", "").strip()
    author = payload.get("author", "").strip()

    if not title or not author:
        return (
            jsonify(
                {
                    "status": "error",
                    "message": "Tiêu đề ('title') và tác giả ('author') là bắt buộc",
                }
            ),
            400,
        )

    book = Book(
        title=title,
        author=author,
        price=max(0, int(payload.get("price", 0))),
        quantity=max(0, int(payload.get("quantity", 1))),
        published_year=payload.get("published_year"),
        description=payload.get("description", "").strip(),
        category=cat,
    )
    db.session.add(book)
    db.session.commit()
    return jsonify({"status": "success", "data": book.to_dict()}), 201


# --- API Quản lý Sách toàn cục ---
@app.route("/api/books", methods=["GET"])
def api_get_books():
    """Lấy danh sách sách có hỗ trợ lọc query params: category_id, q, available."""
    category_id = request.args.get("category_id")
    search_q = request.args.get("q")
    available_param = request.args.get("available")

    stmt = db.select(Book)
    if category_id and category_id.isdigit():
        stmt = stmt.where(Book.category_id == int(category_id))
    if search_q:
        stmt = stmt.where(
            or_(
                Book.title.ilike(f"%{search_q}%"),
                Book.author.ilike(f"%{search_q}%"),
            )
        )
    if available_param == "true":
        stmt = stmt.where(Book.quantity > 0)
    elif available_param == "false":
        stmt = stmt.where(Book.quantity == 0)

    stmt = stmt.order_by(Book.id.desc())
    books = db.session.execute(stmt).scalars().all()
    return jsonify({"status": "success", "data": [b.to_dict() for b in books]}), 200


@app.route("/api/books", methods=["POST"])
def api_create_book():
    """Tạo mới một cuốn sách."""
    payload = request.get_json(silent=True) or {}
    title = payload.get("title", "").strip()
    author = payload.get("author", "").strip()
    category_id = payload.get("category_id")

    if not title or not author or not category_id:
        return (
            jsonify(
                {
                    "status": "error",
                    "message": "Thiếu thông tin bắt buộc: title, author, category_id",
                }
            ),
            400,
        )

    cat = db.session.get(Category, category_id)
    if not cat:
        return (
            jsonify(
                {
                    "status": "error",
                    "message": f"Danh mục với ID = {category_id} không tồn tại",
                }
            ),
            404,
        )

    book = Book(
        title=title,
        author=author,
        price=max(0, int(payload.get("price", 0))),
        quantity=max(0, int(payload.get("quantity", 1))),
        published_year=payload.get("published_year"),
        description=payload.get("description", "").strip(),
        category=cat,
    )
    db.session.add(book)
    db.session.commit()
    return jsonify({"status": "success", "data": book.to_dict()}), 201


@app.route("/api/books/<int:book_id>", methods=["GET"])
def api_get_book_detail(book_id):
    """Lấy chi tiết một cuốn sách."""
    book = db.session.get(Book, book_id)
    if not book:
        return (
            jsonify(
                {
                    "status": "error",
                    "message": f"Không tìm thấy sách với ID = {book_id}",
                }
            ),
            404,
        )
    return jsonify({"status": "success", "data": book.to_dict()}), 200


@app.route("/api/books/<int:book_id>", methods=["PUT", "PATCH"])
def api_update_book(book_id):
    """Cập nhật thông tin cuốn sách."""
    book = db.session.get(Book, book_id)
    if not book:
        return (
            jsonify(
                {
                    "status": "error",
                    "message": f"Không tìm thấy sách với ID = {book_id}",
                }
            ),
            404,
        )

    payload = request.get_json(silent=True) or {}
    if "title" in payload:
        book.title = payload["title"].strip()
    if "author" in payload:
        book.author = payload["author"].strip()
    if "price" in payload:
        book.price = max(0, int(payload["price"]))
    if "quantity" in payload:
        book.quantity = max(0, int(payload["quantity"]))
    if "published_year" in payload:
        book.published_year = payload["published_year"]
    if "description" in payload:
        book.description = payload["description"].strip()
    if "category_id" in payload:
        cat = db.session.get(Category, payload["category_id"])
        if not cat:
            return (
                jsonify(
                    {
                        "status": "error",
                        "message": f"Danh mục với ID = {payload['category_id']} không tồn tại",
                    }
                ),
                404,
            )
        book.category = cat

    db.session.commit()
    return jsonify({"status": "success", "data": book.to_dict()}), 200


@app.route("/api/books/<int:book_id>", methods=["DELETE"])
def api_delete_book(book_id):
    """Xóa cuốn sách khỏi CSDL."""
    book = db.session.get(Book, book_id)
    if not book:
        return (
            jsonify(
                {
                    "status": "error",
                    "message": f"Không tìm thấy sách với ID = {book_id}",
                }
            ),
            404,
        )

    db.session.delete(book)
    db.session.commit()
    return jsonify({"status": "success", "message": "Đã xóa sách thành công"}), 200


# ==============================================================================
# 5. XỬ LÝ LỖI (ERROR HANDLERS)
# ==============================================================================
@app.errorhandler(404)
def handle_not_found(error):
    if request.path.startswith("/api/"):
        return (
            jsonify(
                {
                    "status": "error",
                    "message": getattr(error, "description", "Resource not found"),
                }
            ),
            404,
        )
    return (
        render_template(
            "404.html",
            error_message=getattr(error, "description", "Địa chỉ trang không tồn tại!"),
        ),
        404,
    )


@app.errorhandler(500)
def handle_server_error(error):
    if request.path.startswith("/api/"):
        return (
            jsonify({"status": "error", "message": "Internal Server Error"}),
            500,
        )
    return (
        render_template(
            "404.html",
            error_message="Đã xảy ra lỗi máy chủ! Vui lòng thử lại sau.",
        ),
        500,
    )


if __name__ == "__main__":
    app.run(debug=True, port=5000)
