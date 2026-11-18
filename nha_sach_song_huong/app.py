import os
from datetime import datetime
from flask import (
    Flask,
    abort,
    flash,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from flask_wtf.csrf import CSRFProtect
from sqlalchemy import or_

from config import Config
from forms import CheckoutForm
from models import Book, Category, Order, OrderItem, db, seed_initial_data
from utils import (
    calculate_shipping,
    get_cart_details,
    get_cart_dict,
    get_cart_total_count,
    vnd_format,
)

app = Flask(__name__)
app.config.from_object(Config)

# Bảo vệ CSRF cho toàn bộ ứng dụng
csrf = CSRFProtect(app)

# Khởi tạo CSDL
db.init_app(app)


# ==============================================================================
# JINJA2 FILTERS & CONTEXT PROCESSORS
# ==============================================================================
@app.template_filter("vnd")
def filter_vnd(value):
    """Định dạng số tiền sang định dạng tiền tệ VNĐ (ví dụ: 95.000 đ)"""
    return vnd_format(value)


@app.context_processor
def inject_global_context():
    """Luôn truyền số lượng sách trong giỏ cho navbar badge cam ở mọi màn hình"""
    return {
        "cart_total_count": get_cart_total_count(),
    }


# ==============================================================================
# KHỞI TẠO CƠ SỞ DỮ LIỆU & NẠP DỮ LIỆU MẪU BAN ĐẦU
# ==============================================================================
with app.app_context():
    os.makedirs(os.path.join(app.root_path, "instance"), exist_ok=True)
    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)
    db.create_all()
    seed_initial_data()


# ==============================================================================
# PHẦN A · TRANG BÁN HÀNG & GIỎ HÀNG
# ==============================================================================

# ------------------------------------------------------------------------------
# ① MÀN HÌNH 1: DANH SÁCH SÁCH (/books hoặc /)
# ------------------------------------------------------------------------------
@app.route("/")
@app.route("/books")
def shop_books():
    """
    Màn hình ①:
    - Tìm theo tên sách hoặc tác giả
    - Lọc theo danh mục
    - Thẻ sách: ảnh bìa, tên (liên kết sang ②), giá, tồn kho
    - Sách hết hàng: nút bị khoá, ghi "Hết hàng"
    """
    search_q = request.args.get("q", "").strip()
    category_id_param = request.args.get("category_id", "").strip()

    stmt = db.select(Book)

    selected_cat_id = None
    if category_id_param.isdigit():
        selected_cat_id = int(category_id_param)
        stmt = stmt.where(Book.category_id == selected_cat_id)

    if search_q:
        stmt = stmt.where(
            or_(
                Book.title.ilike(f"%{search_q}%"),
                Book.author.ilike(f"%{search_q}%"),
            )
        )

    # Sắp xếp mới nhất trước
    stmt = stmt.order_by(Book.id.desc())
    books = db.session.execute(stmt).scalars().all()

    categories = (
        db.session.execute(db.select(Category).order_by(Category.name.asc()))
        .scalars()
        .all()
    )

    return render_template(
        "shop/books.html",
        books=books,
        categories=categories,
        search_q=search_q,
        selected_cat_id=selected_cat_id,
    )


# ------------------------------------------------------------------------------
# ② MÀN HÌNH 2: CHỌN SÁCH & CHI TIẾT (/books/<id>)
# ------------------------------------------------------------------------------
@app.route("/books/<int:book_id>")
def shop_book_detail(book_id):
    """
    Màn hình ②:
    - Hiển thị: ảnh bìa, tên, tác giả, NXB, năm, giá, danh mục, tồn kho, mô tả
    - Ô số lượng mặc định 1, nút - / + thay đổi số
    - Kiểm tra ở server: từ 1 đến (tồn kho - số đã có trong giỏ)
    - Sách không tồn tại: 404
    """
    book = db.session.get(Book, book_id)
    if not book:
        abort(404, description=f"Không tìm thấy sách với mã ID #{book_id}")

    cart = get_cart_dict()
    in_cart_qty = cart.get(str(book_id), 0)

    return render_template(
        "shop/book_detail.html",
        book=book,
        in_cart_qty=in_cart_qty,
    )


# ------------------------------------------------------------------------------
# THAO TÁC THÊM VÀO GIỎ HÀNG (Dùng cho cả Màn hình ① và ②)
# ------------------------------------------------------------------------------
@app.route("/cart/add/<int:book_id>", methods=["POST"])
def cart_add(book_id):
    """
    Thêm sách vào giỏ:
    - Thêm vào giỏ: flash "✓ Đã thêm N × Tên sách vào giỏ hàng.", quay lại đúng trang đang xem (PRG)
    - Sách đã có trong giỏ: cộng dồn số lượng
    - Kiểm tra: không vượt quá tồn kho
    """
    book = db.session.get(Book, book_id)
    if not book:
        abort(404, description="Sách không tồn tại.")

    next_url = request.form.get("next") or url_for("shop_books")

    if book.stock <= 0:
        flash(f"Sách '{book.title}' hiện đã hết hàng trong kho!", "warning")
        return redirect(next_url)

    try:
        qty_to_add = int(request.form.get("quantity", 1))
    except (ValueError, TypeError):
        qty_to_add = 1

    cart = get_cart_dict()
    book_key = str(book_id)
    current_in_cart = cart.get(book_key, 0)

    if qty_to_add < 1:
        flash("Số lượng thêm vào giỏ phải lớn hơn hoặc bằng 1.", "danger")
        return redirect(next_url)

    # Kiểm tra tồn kho trừ số đã có trong giỏ
    if current_in_cart + qty_to_add > book.stock:
        flash(
            f"Không thể thêm. Bạn đã có {current_in_cart} cuốn trong giỏ, kho chỉ còn {book.stock} cuốn.",
            "danger",
        )
        return redirect(next_url)

    # Cập nhật cộng dồn số lượng vào session
    cart[book_key] = current_in_cart + qty_to_add
    session["cart"] = cart
    session.modified = True

    # Flash thông báo chuẩn theo Slide 5
    flash(f"✓ Đã thêm {qty_to_add} × {book.title} vào giỏ hàng.", "success")
    return redirect(next_url)


# ------------------------------------------------------------------------------
# ③ MÀN HÌNH 3: GIỎ HÀNG (/cart)
# ------------------------------------------------------------------------------
@app.route("/cart")
def cart_view():
    """
    Màn hình ③:
    - Hiển thị: ảnh, tên, đơn giá, số lượng, thành tiền từng dòng, tổng cộng
    - Giá lấy MỚI NHẤT từ CSDL, không lưu giá trong session
    - Giỏ rỗng: "Giỏ hàng trống", không có nút Đặt hàng
    """
    items, subtotal, total_qty = get_cart_details()
    return render_template(
        "shop/cart.html",
        items=items,
        subtotal=subtotal,
        total_qty=total_qty,
    )


@app.route("/cart/update/<int:book_id>", methods=["POST"])
def cart_update(book_id):
    """
    Cập nhật số lượng sách trong giỏ:
    - Nút +: tăng 1; bị khoá khi bằng tồn kho
    - Nút -: giảm 1; về 0 thì bỏ khỏi giỏ
    - Chuyển hướng về /cart (PRG)
    """
    action = request.form.get("action")
    cart = get_cart_dict()
    book_key = str(book_id)

    if book_key in cart:
        book = db.session.get(Book, book_id)
        if not book:
            cart.pop(book_key, None)
        else:
            if action == "increase":
                if cart[book_key] < book.stock:
                    cart[book_key] += 1
                else:
                    flash(f"Số lượng sách '{book.title}' đã đạt tối đa tồn kho ({book.stock} cuốn).", "warning")
            elif action == "decrease":
                cart[book_key] -= 1
                if cart[book_key] <= 0:
                    cart.pop(book_key, None)
                    flash(f"Đã bỏ '{book.title}' khỏi giỏ hàng.", "info")

        session["cart"] = cart
        session.modified = True

    return redirect(url_for("cart_view"))


@app.route("/cart/remove/<int:book_id>", methods=["POST"])
def cart_remove(book_id):
    """Xoá bỏ một đầu sách khỏi giỏ hàng"""
    cart = get_cart_dict()
    book_key = str(book_id)
    if book_key in cart:
        book = db.session.get(Book, book_id)
        book_title = book.title if book else f"Mã #{book_id}"
        cart.pop(book_key, None)
        session["cart"] = cart
        session.modified = True
        flash(f"Đã xoá '{book_title}' khỏi giỏ hàng.", "info")

    return redirect(url_for("cart_view"))


@app.route("/cart/clear", methods=["POST"])
def cart_clear():
    """Xoá toàn bộ giỏ hàng (có hộp thoại xác nhận ở client)"""
    session["cart"] = {}
    session.modified = True
    flash("Đã xoá toàn bộ giỏ hàng thành công.", "info")
    return redirect(url_for("cart_view"))


# ------------------------------------------------------------------------------
# ④ MÀN HÌNH 4: THÔNG TIN KHÁCH HÀNG & ĐẶT HÀNG (/checkout)
# ------------------------------------------------------------------------------
@app.route("/checkout", methods=["GET", "POST"])
def checkout_view():
    """
    Màn hình ④:
    - Form Flask-WTF bên trái, tóm tắt đơn bên phải
    - Giỏ rỗng mà vào /checkout: về /cart, flash cảnh báo
    - Phí giao hàng 20.000 đ, miễn phí khi tạm tính từ 200.000 đ
    - Xác nhận:
        + Kiểm tra lại tồn kho: nếu không đủ hàng -> quay về giỏ, báo rõ sách nào
        + Hợp lệ: tạo Order, OrderItem (lưu đơn giá lúc đặt); trừ tồn kho; xoá giỏ; chuyển sang ⑤
    """
    items, subtotal, total_qty = get_cart_details()

    # Giỏ rỗng mà vào /checkout thì chuyển về /cart
    if not items:
        flash("Giỏ hàng của bạn đang trống! Vui lòng chọn sách trước khi đặt hàng.", "warning")
        return redirect(url_for("cart_view"))

    shipping_fee = calculate_shipping(subtotal)
    total_amount = subtotal + shipping_fee

    form = CheckoutForm()

    if form.validate_on_submit():
        # Kiểm tra lại tồn kho của từng cuốn sách trong giỏ
        for item in items:
            fresh_book = db.session.get(Book, item["book"].id)
            if not fresh_book or fresh_book.stock < item["quantity"]:
                available_stock = fresh_book.stock if fresh_book else 0
                flash(
                    f"Rất tiếc! Sách '{item['book'].title}' không đủ số lượng trong kho (chỉ còn {available_stock} cuốn). Vui lòng điều chỉnh lại số lượng trong giỏ hàng.",
                    "danger",
                )
                return redirect(url_for("cart_view"))

        # Tạo đơn hàng mới (trạng thái "Chờ xác nhận")
        new_order = Order(
            customer_name=form.customer_name.data.strip(),
            phone=form.phone.data.strip(),
            email=form.email.data.strip() if form.email.data else None,
            shipping_address=form.shipping_address.data.strip(),
            note=form.note.data.strip() if form.note.data else None,
            payment_method=form.payment_method.data,
            subtotal=subtotal,
            shipping_fee=shipping_fee,
            total_amount=total_amount,
            status="Chờ xác nhận",
            created_at=datetime.now(),
        )
        db.session.add(new_order)
        db.session.flush()  # Lấy new_order.id

        # Tạo các chi tiết đơn hàng (OrderItem) và trừ tồn kho
        for item in items:
            fresh_book = db.session.get(Book, item["book"].id)
            # Lưu đơn giá tại thời điểm đặt (OrderItem.unit_price)
            order_item = OrderItem(
                order_id=new_order.id,
                book_id=fresh_book.id,
                unit_price=fresh_book.price,
                quantity=item["quantity"],
            )
            db.session.add(order_item)

            # Trừ tồn kho thực tế
            fresh_book.stock -= item["quantity"]

        db.session.commit()

        # Xoá sạch giỏ hàng trong session sau khi đặt thành công
        session["cart"] = {}
        session.modified = True

        flash("Đặt hàng thành công! Đơn hàng của bạn đang chờ xác nhận.", "success")
        return redirect(url_for("order_success", order_id=new_order.id))

    return render_template(
        "shop/checkout.html",
        form=form,
        items=items,
        subtotal=subtotal,
        shipping_fee=shipping_fee,
        total_amount=total_amount,
    )


# ------------------------------------------------------------------------------
# ⑤ MÀN HÌNH 5: ĐẶT THÀNH CÔNG (/orders/<id>)
# ------------------------------------------------------------------------------
@app.route("/orders/<int:order_id>")
def order_success(order_id):
    """
    Màn hình ⑤:
    - Hiển thị thông báo đặt hàng thành công
    - Thông tin chi tiết đơn hàng, người nhận và danh sách các cuốn sách đã đặt
    """
    order = db.session.get(Order, order_id)
    if not order:
        abort(404, description=f"Không tìm thấy đơn hàng với mã #{order_id}")

    return render_template("shop/order_success.html", order=order)


# ==============================================================================
# XỬ LÝ LỖI (ERROR HANDLERS)
# ==============================================================================
@app.errorhandler(404)
def page_not_found(error):
    return (
        render_template(
            "404.html",
            error_message=getattr(error, "description", "Địa chỉ trang không tồn tại!"),
        ),
        404,
    )


if __name__ == "__main__":
    app.run(debug=True, port=5000)
