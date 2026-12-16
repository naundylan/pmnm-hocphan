from flask import Flask, render_template, request

app = Flask(__name__)


@app.template_filter("vnd")
def vnd_format(value):
    try:
        return f"{int(value):,} đ".replace(",", ".")
    except (ValueError, TypeError):
        return f"{value} đ"


# ==============================================================================
# 1. TRANG CHỦ CHƯƠNG 05
# ==============================================================================
@app.route("/")
def home():
    return render_template("index.html")


# ==============================================================================
# 2. BÀI 1: MÁY TÍNH (/calc/)
# ==============================================================================
@app.route("/calc/", methods=["GET", "POST"])
def tinh_toan():
    a = ""
    b = ""
    op = "+"
    result = None
    errors: dict[str, str | None] = {"a": None, "b": None, "op": None}

    if request.method == "POST":
        a = request.form.get("a", "").strip()
        b = request.form.get("b", "").strip()
        op = request.form.get("op", "+")

        values = {}
        for name, raw in (("a", a), ("b", b)):
            try:
                values[name] = float(raw.replace(",", "."))
            except ValueError:
                errors[name] = "Vui lòng nhập số hợp lệ."

        if op not in ("+", "-", "*", "/", "%"):
            errors["op"] = "Phép toán không hợp lệ."

        if not errors["a"] and not errors["b"] and not errors["op"]:
            left, right = values["a"], values["b"]
            if op == "/" and right == 0:
                errors["b"] = "Không thể chia cho 0."
            elif op == "%" and right == 0:
                errors["b"] = "Không thể chia lấy dư cho 0."
            else:
                calculated = {
                    "+": left + right,
                    "-": left - right,
                    "*": left * right,
                    "/": left / right if right != 0 else 0,
                    "%": left % right if right != 0 else 0,
                }[op]
                display = (
                    str(int(calculated))
                    if isinstance(calculated, float) and calculated.is_integer()
                    else str(round(calculated, 6) if isinstance(calculated, float) else calculated)
                )
                result = f"{a} {op} {b} = {display}"

    return render_template("calc.html", result=result, a=a, b=b, op=op, errors=errors)


# ==============================================================================
# 3. BÀI 2: TÍNH ĐIỂM HỌC PHẦN (/diem-hoc-phan/)
# ==============================================================================
def kiem_tra_diem(raw: str) -> tuple[float | None, str | None]:
    value = raw.strip().replace(",", ".")
    if not value:
        return None, "Vui lòng nhập điểm."
    try:
        score = float(value)
    except ValueError:
        return None, "Vui lòng nhập một số."
    if not 0 <= score <= 10:
        return None, "Điểm phải từ 0 đến 10."
    return score, None


@app.route("/diem-hoc-phan/", methods=["GET", "POST"])
def tinh_diem():
    raw_scores = {name: "" for name in ("cc", "gk", "ck")}
    errors: dict[str, str | None] = {name: None for name in raw_scores}
    total = None
    grade = None
    ghi_chu = None

    if request.method == "POST":
        scores: dict[str, float] = {}
        for name in raw_scores:
            raw_scores[name] = request.form.get(name, "")
            score, err = kiem_tra_diem(raw_scores[name])
            if err:
                errors[name] = err
            else:
                scores[name] = score  # type: ignore[assignment]

        if not any(errors.values()):
            total = round(scores["cc"] * 0.1 + scores["gk"] * 0.3 + scores["ck"] * 0.6, 2)
            if total >= 8.5:
                grade, ghi_chu = "A", "Giỏi"
            elif total >= 7.0:
                grade, ghi_chu = "B", "Khá"
            elif total >= 5.5:
                grade, ghi_chu = "C", "Trung bình"
            elif total >= 4.0:
                grade, ghi_chu = "D", "Trung bình yếu (Đạt)"
            else:
                grade, ghi_chu = "F", "Không đạt (Học lại)"

    return render_template(
        "diemhocphan.html",
        scores=raw_scores,
        errors=errors,
        total=total,
        grade=grade,
        ghi_chu=ghi_chu,
    )


# ==============================================================================
# 4. BÀI 3: TÍNH CHỈ SỐ BMI (/bmi/)
# ==============================================================================
def kiem_tra_so_do(
    raw: str, ten: str, don_vi: str, toi_thieu: float, toi_da: float
) -> tuple[float | None, str | None]:
    value = raw.strip().replace(",", ".")
    if not value:
        return None, f"Vui lòng nhập {ten.lower()}."
    try:
        number = float(value)
    except ValueError:
        return None, "Vui lòng nhập một số."
    if not toi_thieu <= number <= toi_da:
        return None, f"Giá trị phải từ {toi_thieu:g} đến {toi_da:g} {don_vi}."
    return number, None


@app.route("/bmi/", methods=["GET", "POST"])
def tinh_bmi():
    raw = {"chieu_cao": "", "can_nang": ""}
    errors: dict[str, str | None] = {"chieu_cao": None, "can_nang": None}
    bmi = None
    phan_loai = None
    mau = None
    can_nang_ly_tuong = None

    if request.method == "POST":
        raw["chieu_cao"] = request.form.get("chieu_cao", "")
        raw["can_nang"] = request.form.get("can_nang", "")

        chieu_cao_cm, errors["chieu_cao"] = kiem_tra_so_do(
            raw["chieu_cao"], "Chiều cao", "cm", 50, 250
        )
        can_nang_kg, errors["can_nang"] = kiem_tra_so_do(
            raw["can_nang"], "Cân nặng", "kg", 10, 300
        )

        if chieu_cao_cm is not None and can_nang_kg is not None:
            chieu_cao_m = chieu_cao_cm / 100
            bmi = round(can_nang_kg / (chieu_cao_m**2), 1)
            can_nang_ly_tuong = (
                round(18.5 * (chieu_cao_m**2), 1),
                round(22.9 * (chieu_cao_m**2), 1),
            )
            if bmi < 18.5:
                phan_loai, mau = "Thiếu cân (Gầy)", "text-sky-700 bg-sky-50 border-sky-200"
            elif bmi < 23.0:
                phan_loai, mau = "Bình thường", "text-emerald-700 bg-emerald-50 border-emerald-200"
            elif bmi < 25.0:
                phan_loai, mau = "Thừa cân", "text-amber-700 bg-amber-50 border-amber-200"
            else:
                phan_loai, mau = "Béo phì", "text-rose-700 bg-rose-50 border-rose-200"

    return render_template(
        "bmi.html",
        raw=raw,
        errors=errors,
        bmi=bmi,
        phan_loai=phan_loai,
        mau=mau,
        can_nang_ly_tuong=can_nang_ly_tuong,
    )


if __name__ == "__main__":
    app.run(debug=True)
