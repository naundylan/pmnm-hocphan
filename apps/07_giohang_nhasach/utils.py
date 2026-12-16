import os
import uuid
from flask import current_app, session
from werkzeug.utils import secure_filename
from models import Book, db

def vnd_format(value):
    """Định dạng tiền tệ Việt Nam (Ví dụ: 95.000 đ)"""
    try:
        val = int(value or 0)
        return f"{val:,} đ".replace(",", ".")
    except (ValueError, TypeError):
        return f"{value} đ"


def allowed_file(filename):
    """Kiểm tra đuôi file hợp lệ"""
    if "." not in filename:
        return False
    ext = filename.rsplit(".", 1)[1].lower()
    return ext in current_app.config["ALLOWED_EXTENSIONS"]


def save_cover_image(file_storage):
    """Lưu ảnh bìa tải lên với tên ngẫu nhiên an toàn"""
    if not file_storage or not file_storage.filename:
        return None
    
    ext = file_storage.filename.rsplit(".", 1)[1].lower()
    random_filename = f"{uuid.uuid4().hex[:16]}.{ext}"
    upload_path = os.path.join(current_app.config["UPLOAD_FOLDER"], random_filename)
    
    os.makedirs(current_app.config["UPLOAD_FOLDER"], exist_ok=True)
    file_storage.save(upload_path)
    return random_filename


def delete_cover_image(filename):
    """Xóa file ảnh cũ khi đổi ảnh mới hoặc xóa sách"""
    if not filename:
        return
    file_path = os.path.join(current_app.config["UPLOAD_FOLDER"], filename)
    if os.path.exists(file_path):
        try:
            os.remove(file_path)
        except OSError:
            pass


def get_cart_dict():
    """Lấy dictionary giỏ hàng từ session: {str(book_id): int(qty)}"""
    if "cart" not in session:
        session["cart"] = {}
    return session["cart"]


def get_cart_total_count():
    """Tính tổng số lượng cuốn sách có trong giỏ hàng (hiển thị trên badge cam)"""
    cart = session.get("cart", {})
    return sum(int(qty) for qty in cart.values())


def get_cart_details():
    """
    Truy vấn CSDL để lấy thông tin và đơn giá MỚI NHẤT cho các sách trong giỏ.
    Tuyệt đối không lưu đơn giá trong session.
    """
    cart = session.get("cart", {})
    if not cart:
        return [], 0, 0

    book_ids = [int(bid) for bid in cart.keys() if str(bid).isdigit()]
    if not book_ids:
        return [], 0, 0

    books = db.session.execute(db.select(Book).where(Book.id.in_(book_ids))).scalars().all()
    book_map = {b.id: b for b in books}

    items = []
    subtotal = 0
    total_qty = 0

    # Lọc lại cart để xóa các book_id không còn tồn tại trong DB
    valid_cart = {}
    for bid_str, qty in cart.items():
        bid = int(bid_str)
        if bid in book_map:
            book = book_map[bid]
            line_total = book.price * qty
            subtotal += line_total
            total_qty += qty
            valid_cart[bid_str] = qty
            items.append({
                "book": book,
                "quantity": qty,
                "line_total": line_total,
                "max_allowed": book.stock,
            })
    session["cart"] = valid_cart
    session.modified = True

    return items, subtotal, total_qty


def calculate_shipping(subtotal):
    """
    Phí giao hàng 20.000 đ, miễn phí khi tạm tính từ 200.000 đ
    """
    if subtotal >= current_app.config["FREE_SHIPPING_THRESHOLD"]:
        return 0
    return current_app.config["DEFAULT_SHIPPING_FEE"]
