import importlib.util
import os
import sys
from werkzeug.middleware.dispatcher import DispatcherMiddleware
from werkzeug.serving import run_simple

BASE_DIR = os.path.abspath(os.path.dirname(__file__))

# Các tên module cục bộ dễ bị trùng giữa các app con (models.py, forms.py...)
LOCAL_MODULE_NAMES = ("app", "config", "models", "forms", "utils")


def load_flask_app(folder_rel_path: str, alias: str):
    """
    Nạp một ứng dụng Flask độc lập từ thư mục con mà không làm xung đột
    sys.modules giữa các bài tập (ví dụ cùng có models.py hoặc app.py).
    """
    app_dir = os.path.join(BASE_DIR, folder_rel_path)
    app_file = os.path.join(app_dir, "app.py")

    # Xóa cache module cục bộ của app trước đó để tránh đụng tên
    for mod_name in LOCAL_MODULE_NAMES:
        sys.modules.pop(mod_name, None)

    sys.path.insert(0, app_dir)
    try:
        spec = importlib.util.spec_from_file_location(f"loaded_{alias}", app_file)
        if spec is None or spec.loader is None:
            raise RuntimeError(f"Không thể nạp file {app_file}")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        flask_app = module.app
        flask_app.root_path = app_dir
        flask_app.__dict__.pop("jinja_loader", None)
        return flask_app
    finally:
        if sys.path and sys.path[0] == app_dir:
            sys.path.pop(0)


# Nạp Portal chính và toàn bộ 7 ứng dụng bài tập
portal_app = load_flask_app("portal", "portal")
chuong03_sodiem_app = load_flask_app("apps/01_chuong03_sodiem", "chuong03_sodiem")
chuong03_libraryms_app = load_flask_app("apps/02_chuong03_libraryms", "chuong03_libraryms")
chuong04_cafe_app = load_flask_app("apps/03_chuong04_cafe", "chuong04_cafe")
chuong05_forms_app = load_flask_app("apps/04_chuong05_forms", "chuong05_forms")
chuong06_sqlite_app = load_flask_app("apps/05_chuong06_sqlite_qlsv", "chuong06_sqlite")
baikiemtra_app = load_flask_app("apps/06_baikiemtra_sach", "baikiemtra")
giohang_nhasach_app = load_flask_app("apps/07_giohang_nhasach", "giohang_nhasach")

# Gắn tất cả vào một ứng dụng WSGI duy nhất qua DispatcherMiddleware
application = DispatcherMiddleware(
    portal_app,
    {
        "/chuong-03": chuong03_sodiem_app,
        "/libraryms": chuong03_libraryms_app,
        "/chuong-04": chuong04_cafe_app,
        "/chuong-05": chuong05_forms_app,
        "/chuong-06": chuong06_sqlite_app,
        "/bai-kiem-tra": baikiemtra_app,
        "/gio-hang": giohang_nhasach_app,
    },
)

if __name__ == "__main__":
    print("============================================================")
    print("  KHO BAI TAP PMNM - NGO LE NAM QUYEN (23T1020436)")
    print("  Portal chinh: http://127.0.0.1:5000/")
    print("============================================================")
    run_simple("127.0.0.1", 5000, application, use_reloader=True, use_debugger=True)
