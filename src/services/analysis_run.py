"""Nhớ tạm các phép tính lặp lại trong MỘT lượt phân tích.

Mỗi dòng công đều cần danh sách người gửi và các câu báo công của cả kỳ. Tính lại từ đầu cho từng dòng thì một tháng nhiều
tin rất chậm. Ở đây mỗi kết quả chỉ được tính một lần trong lượt, và hết lượt là xóa sạch: nội dung tin nhắn không ở lại
trong bộ nhớ của máy chủ. Ngoài một lượt phân tích thì mọi hàm chạy như không có bộ nhớ tạm này.
"""
from contextlib import contextmanager
from contextvars import ContextVar

_RESULTS = ContextVar('attendsift_analysis_run', default=None)


@contextmanager
def analysis_run():
    """Dùng làm ``with analysis_run():`` hoặc trang trí một hàm. Lượt lồng nhau dùng chung lượt ngoài."""
    if _RESULTS.get() is not None:
        yield
        return
    results = {}
    token = _RESULTS.set(results)
    try:
        yield
    finally:
        _RESULTS.reset(token)
        results.clear()


def once(compute, name, *key, owner=None):
    """Kết quả của ``compute()``, tính một lần cho mỗi khóa trong lượt. Nơi gọi chỉ được đọc kết quả, không được sửa.

    ``owner``: danh sách tin mà kết quả phụ thuộc vào; được giữ lại tới hết lượt nên định danh của nó không bị dùng lại.
    """
    results = _RESULTS.get()
    if results is None:
        return compute()
    full_key = (name, id(owner), *key)
    if full_key not in results:
        results[full_key] = (compute(), owner)
    return results[full_key][0]
