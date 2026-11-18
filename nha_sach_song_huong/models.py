from datetime import datetime
from typing import List, Optional
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import CheckConstraint, ForeignKey, Integer, String, Text, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship

class Base(DeclarativeBase):
    pass

db = SQLAlchemy(model_class=Base)

class Category(db.Model):
    __tablename__ = "categories"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(120), unique=True, nullable=False, index=True)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True, default="")
    created_at: Mapped[datetime] = mapped_column(default=datetime.utcnow)

    # Quan hệ 1-N với Book (Không cascade delete tự do để bảo toàn tính toàn vẹn)
    books: Mapped[List["Book"]] = relationship(
        "Book", back_populates="category", lazy="select"
    )

    def __repr__(self) -> str:
        return f"<Category {self.id}: {self.name}>"


class Book(db.Model):
    __tablename__ = "books"

    __table_args__ = (
        CheckConstraint("price >= 1000", name="check_min_price"),
        CheckConstraint("stock >= 0", name="check_non_negative_stock"),
    )

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    title: Mapped[str] = mapped_column(String(250), unique=True, nullable=False, index=True)
    author: Mapped[str] = mapped_column(String(150), nullable=False, index=True)
    publisher: Mapped[Optional[str]] = mapped_column(String(150), nullable=True, default="NXB Trẻ")
    published_year: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    price: Mapped[int] = mapped_column(Integer, nullable=False, default=1000)
    stock: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    cover_image: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True, default="")

    category_id: Mapped[int] = mapped_column(ForeignKey("categories.id"), nullable=False, index=True)
    created_at: Mapped[datetime] = mapped_column(default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(default=datetime.utcnow, onupdate=datetime.utcnow)

    # Quan hệ
    category: Mapped["Category"] = relationship("Category", back_populates="books")
    order_items: Mapped[List["OrderItem"]] = relationship("OrderItem", back_populates="book")

    @property
    def is_available(self) -> bool:
        return (self.stock or 0) > 0

    def has_orders(self) -> bool:
        """Kiểm tra sách đã từng được mua trong đơn hàng nào chưa"""
        return len(self.order_items) > 0

    def __repr__(self) -> str:
        return f"<Book {self.id}: {self.title}>"


class Order(db.Model):
    __tablename__ = "orders"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    customer_name: Mapped[str] = mapped_column(String(120), nullable=False)
    phone: Mapped[str] = mapped_column(String(15), nullable=False, index=True)
    email: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    shipping_address: Mapped[str] = mapped_column(Text, nullable=False)
    note: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    payment_method: Mapped[str] = mapped_column(String(30), default="cod")  # "cod" hoặc "banking"

    subtotal: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    shipping_fee: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    total_amount: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    # Trạng thái: "Chờ xác nhận" | "Đang giao" | "Hoàn tất" | "Đã huỷ"
    status: Mapped[str] = mapped_column(String(50), default="Chờ xác nhận", index=True)
    created_at: Mapped[datetime] = mapped_column(default=datetime.utcnow)

    # Quan hệ
    items: Mapped[List["OrderItem"]] = relationship(
        "OrderItem", back_populates="order", cascade="all, delete-orphan"
    )
    history: Mapped[List["OrderStatusHistory"]] = relationship(
        "OrderStatusHistory", back_populates="order", cascade="all, delete-orphan", order_by="OrderStatusHistory.created_at.asc()"
    )

    def is_terminal(self) -> bool:
        """Kiểm tra đơn hàng đã hoàn tất hoặc huỷ hay chưa (không thể sửa đổi nữa)"""
        return self.status in ["Hoàn tất", "Đã huỷ"]

    def __repr__(self) -> str:
        return f"<Order #{self.id}: {self.customer_name} - {self.status}>"


class OrderItem(db.Model):
    __tablename__ = "order_items"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    order_id: Mapped[int] = mapped_column(ForeignKey("orders.id"), nullable=False, index=True)
    book_id: Mapped[int] = mapped_column(ForeignKey("books.id"), nullable=False, index=True)
    unit_price: Mapped[int] = mapped_column(Integer, nullable=False)  # Đơn giá tại thời điểm đặt hàng
    quantity: Mapped[int] = mapped_column(Integer, nullable=False, default=1)

    # Quan hệ
    order: Mapped["Order"] = relationship("Order", back_populates="items")
    book: Mapped["Book"] = relationship("Book", back_populates="order_items")

    @property
    def line_total(self) -> int:
        return self.unit_price * self.quantity

    def __repr__(self) -> str:
        return f"<OrderItem #{self.id} for Order #{self.order_id}>"


class OrderStatusHistory(db.Model):
    __tablename__ = "order_status_history"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    order_id: Mapped[int] = mapped_column(ForeignKey("orders.id"), nullable=False, index=True)
    status: Mapped[str] = mapped_column(String(50), nullable=False)
    created_at: Mapped[datetime] = mapped_column(default=datetime.utcnow)
    note: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)

    order: Mapped["Order"] = relationship("Order", back_populates="history")

    def __repr__(self) -> str:
        return f"<OrderStatusHistory #{self.id} Order #{self.order_id} -> {self.status}>"


def seed_initial_data():
    """Khởi tạo dữ liệu mẫu chuẩn theo bài giảng slide của thầy Dũng"""
    if db.session.scalar(db.select(func.count(Category.id))) > 0:
        return  # Đã có dữ liệu

    # 1. Danh mục
    cat_names = [
        ("Lập trình", "Sách về các ngôn ngữ lập trình và phát triển phần mềm"),
        ("Cơ sở dữ liệu", "Hệ quản trị CSDL, thiết kế và tối ưu dữ liệu"),
        ("Công cụ", "Git, Docker, Linux và các công cụ phát triển"),
        ("Mạng", "Mạng máy tính, an ninh mạng và giao thức truyền thông"),
        ("Kỹ năng lập trình", "Clean Code, Refactoring, kiến trúc phần mềm"),
        ("Thiết kế", "UI/UX, Design Systems và đồ hoạ máy tính"),
    ]
    categories = {}
    for name, desc in cat_names:
        c = Category(name=name, description=desc)
        db.session.add(c)
        categories[name] = c
    db.session.commit()

    # 2. Sách mẫu (khớp slide)
    books_data = [
        {
            "title": "Lập trình Python cơ bản",
            "author": "Nguyễn Văn A",
            "publisher": "NXB Đại học Huế",
            "published_year": 2024,
            "price": 95000,
            "stock": 28,  # Ban đầu 30, đã trừ 2 cuốn của đơn #12
            "category": categories["Lập trình"],
            "description": "Giáo trình nhập môn Python chuẩn giảng dạy cho sinh viên đại học.",
            "cover_image": "python_co_ban.png",
        },
        {
            "title": "Giáo trình Flask",
            "author": "Miguel Grinberg",
            "publisher": "NXB Khoa học",
            "published_year": 2023,
            "price": 120000,
            "stock": 19,  # Ban đầu 20, đã trừ 1 cuốn của đơn #12
            "category": categories["Lập trình"],
            "description": "Phát triển ứng dụng Web hoàn chỉnh từ cơ bản đến nâng cao với Flask framework.",
            "cover_image": "giao_trinh_flask.png",
        },
        {
            "title": "Cơ sở dữ liệu",
            "author": "Trần Văn B",
            "publisher": "NXB Giáo dục",
            "published_year": 2022,
            "price": 85000,
            "stock": 0,  # Hết hàng
            "category": categories["Cơ sở dữ liệu"],
            "description": "Lý thuyết cơ sở dữ liệu quan hệ, đại số quan hệ và chuẩn hoá.",
            "cover_image": "co_so_du_lieu.png",
        },
        {
            "title": "Pro Git",
            "author": "Scott Chacon",
            "publisher": "NXB Thông tin & Truyền thông",
            "published_year": 2021,
            "price": 150000,
            "stock": 14,  # Ban đầu 15, đã trừ 1 cuốn của đơn #12
            "category": categories["Công cụ"],
            "description": "Hướng dẫn chi tiết toàn bộ tính năng và kỹ thuật làm việc với Git chuyên nghiệp.",
            "cover_image": "pro_git.png",
        },
        {
            "title": "Mạng máy tính",
            "author": "Lê Văn C",
            "publisher": "NXB Đại học Quốc gia",
            "published_year": 2022,
            "price": 110000,
            "stock": 12,
            "category": categories["Mạng"],
            "description": "Kiến trúc mạng TCP/IP, định tuyến và các tầng giao thức mạng.",
            "cover_image": "mang_may_tinh.png",
        },
        {
            "title": "Clean Code",
            "author": "Robert C. Martin",
            "publisher": "NXB Thanh Niên",
            "published_year": 2008,
            "price": 180000,
            "stock": 5,  # Sắp hết hàng
            "category": categories["Kỹ năng lập trình"],
            "description": "Nghệ thuật viết mã nguồn sạch, dễ đọc, dễ bảo trì cho lập trình viên.",
            "cover_image": "clean_code.png",
        },
    ]

    saved_books = {}
    for b in books_data:
        bk = Book(
            title=b["title"],
            author=b["author"],
            publisher=b["publisher"],
            published_year=b["published_year"],
            price=b["price"],
            stock=b["stock"],
            category=b["category"],
            description=b["description"],
            cover_image=b["cover_image"],
        )
        db.session.add(bk)
        saved_books[b["title"]] = bk
    db.session.commit()

    # 3. Đơn hàng mẫu (khớp slide 9, 13, 14)
    # Đơn #12
    order_12 = Order(
        id=12,
        customer_name="Nguyễn Văn An",
        phone="0912345678",
        email="an.nguyen@example.com",
        shipping_address="12 Lê Lợi, phường Thuận Hoá, Huế",
        note="Giao giờ hành chính",
        payment_method="cod",
        subtotal=460000,
        shipping_fee=0,
        total_amount=460000,
        status="Chờ xác nhận",
        created_at=datetime(2026, 11, 17, 9, 15),
    )
    db.session.add(order_12)
    db.session.flush()

    # Items của đơn #12
    item1 = OrderItem(order_id=order_12.id, book_id=saved_books["Lập trình Python cơ bản"].id, unit_price=95000, quantity=2)
    item2 = OrderItem(order_id=order_12.id, book_id=saved_books["Giáo trình Flask"].id, unit_price=120000, quantity=1)
    item3 = OrderItem(order_id=order_12.id, book_id=saved_books["Pro Git"].id, unit_price=150000, quantity=1)
    db.session.add_all([item1, item2, item3])

    # Lịch sử đơn #12
    h12 = OrderStatusHistory(order_id=order_12.id, status="Chờ xác nhận", created_at=datetime(2026, 11, 17, 9, 15), note="Khách đặt hàng trực tuyến")
    db.session.add(h12)

    # Các đơn demo khác để có số liệu đẹp cho Dashboard & Tabs đơn hàng
    demo_orders = [
        Order(
            id=11, customer_name="Trần Thị Bình", phone="0987654321", shipping_address="45 Đống Đa, Huế",
            subtotal=215000, shipping_fee=0, total_amount=215000, status="Đang giao",
            created_at=datetime(2026, 11, 16, 14, 20)
        ),
        Order(
            id=10, customer_name="Lê Hoàng Cường", phone="0935123456", shipping_address="78 Bến Nghé, Huế",
            subtotal=160000, shipping_fee=20000, total_amount=180000, status="Hoàn tất",
            created_at=datetime(2026, 11, 15, 10, 0)
        ),
        Order(
            id=9, customer_name="Phạm Minh Dũng", phone="0905987654", shipping_address="102 Hùng Vương, Huế",
            subtotal=75000, shipping_fee=20000, total_amount=95000, status="Đã huỷ",
            created_at=datetime(2026, 11, 14, 16, 45)
        ),
        Order(
            id=8, customer_name="Hoàng Thu Hà", phone="0987654321", shipping_address="33 Nguyễn Huệ, Huế",
            subtotal=300000, shipping_fee=0, total_amount=300000, status="Chờ xác nhận",
            created_at=datetime(2026, 11, 16, 11, 30)
        ),
        Order(
            id=5, customer_name="Võ Quốc Khánh", phone="0901234567", shipping_address="15 Phan Bội Châu, Huế",
            subtotal=195000, shipping_fee=20000, total_amount=215000, status="Chờ xác nhận",
            created_at=datetime(2026, 11, 15, 8, 45)
        ),
    ]
    for o in demo_orders:
        db.session.add(o)
        h = OrderStatusHistory(order_id=o.id, status=o.status, created_at=o.created_at, note="Khởi tạo đơn hàng")
        db.session.add(h)

    db.session.commit()
