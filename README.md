# Sổ hàng — ERP thu nhỏ

Bài tập lớn môn Nhập môn tích hợp hệ thống, chủ đề 08. Ứng dụng theo dõi giao dịch của một cửa hàng văn phòng phẩm từ lúc nhận đơn đến lúc thu đủ tiền. Khách hàng, sản phẩm và chứng từ thu tiền đều là dữ liệu giả lập.

## Chạy trên máy mới

Cần Python 3.12, Node.js 22.12 trở lên và PostgreSQL. Với Docker Desktop đang chạy, mở PowerShell trong thư mục gốc dự án và chạy:

```powershell
docker compose up -d db
docker compose exec db pg_isready -U erp
py -3.12 -m venv .venv
.\.venv\Scripts\python -m pip install -r backend/requirements.txt
cd backend
..\.venv\Scripts\python -m uvicorn main:app --port 18008
```

Nếu dùng PostgreSQL cài trực tiếp, tạo trước database và tài khoản có quyền tạo bảng. Đặt biến môi trường DATABASE_URL theo dạng `postgresql+psycopg://user:password@localhost:5432/erp` trước khi chạy API. Backend tạo bảng lúc khởi động và nạp hai sản phẩm khi danh mục trống.

Mở cửa sổ PowerShell thứ hai tại thư mục `frontend`:

```powershell
cd frontend
npm.cmd ci
npm.cmd run dev -- --host 127.0.0.1 --port 5173 --strictPort
```

Mở [ứng dụng](http://127.0.0.1:5173) hoặc [tài liệu API tương tác](http://127.0.0.1:18008/docs). Lệnh `npm.cmd run build` trong thư mục `frontend` kiểm tra kiểu TSX và tạo bản frontend trong `frontend/dist`.

## Cấu trúc dự án

```text
httt/
├── backend/                # Tầng logic nghiệp vụ & truy cập dữ liệu (FastAPI + SQLAlchemy)
│   ├── main.py             # Khởi tạo ứng dụng FastAPI, lifespan và gắn các router
│   ├── db/                 # Tầng dữ liệu: kết nối (session.py) và lược đồ bảng (models.py)
│   ├── schemas/            # Pydantic schemas kiểm tra đầu vào / chuẩn hóa đầu ra
│   ├── api/                # Router theo phân hệ: sales.py, inventory.py, invoicing.py
│   ├── requirements.txt
│   └── verify.py           # Kiểm thử HTTP tự động trên schema cô lập
├── frontend/               # Tầng trình bày (React + TypeScript + Vite)
│   ├── index.html
│   ├── package.json
│   ├── vite.config.js      # Proxy /api sang http://127.0.0.1:18008
│   └── src/                # Mã nguồn giao diện (main.tsx, style.css)
├── docs/                   # Tài liệu cơ sở dữ liệu, luồng xử lý, tính năng
├── evidence/               # Minh chứng kiểm thử API và giao diện
└── compose.yaml            # PostgreSQL 16 phục vụ demo và kiểm thử
```

## Kiến trúc và nguyên lý tích hợp

```text
Trình duyệt · React / TypeScript
          ↕ HTTP / JSON qua /api
Máy chủ Python · FastAPI
    Bán hàng → Kho → Hóa đơn → Xác nhận thu tiền
          ↕ SQLAlchemy / psycopg
PostgreSQL · sản phẩm, đơn và dòng hàng, phiếu xuất và dòng xuất, hóa đơn, giao dịch thu
```

ERP tổ chức các chức năng chuyên biệt quanh dữ liệu nghiệp vụ dùng chung. Kiểm tra tồn là một chức năng của Kho. Hoàn thành đơn bán là một quy trình liên phân hệ. Tích hợp logic quy định ý nghĩa và điều kiện chuyển dữ liệu. Tích hợp vật lý trong demo sử dụng một máy chủ ứng dụng, HTTP cho giao diện và khóa ngoại trong PostgreSQL để liên kết chứng từ. [Tổng quan ERP](https://www.oracle.com/erp/what-is-erp/) · [Kiến trúc ba tầng](https://www.ibm.com/think/topics/three-tier-architecture)

| Phân hệ | Dữ liệu đầu vào | Kết quả và quy tắc |
|---|---|---|
| Bán hàng | Khách hàng, mã hàng, số lượng nguyên dương | Lưu giá bán tại thời điểm đặt, mỗi sản phẩm có một dòng trên đơn. |
| Kho | Các dòng của đơn | Tạo phiếu xuất và trừ tồn trong một giao dịch. Một dòng thiếu hàng làm hoàn tác cả phiếu. Mỗi đơn chỉ xuất đủ một lần. |
| Hóa đơn | Dòng thực xuất và giá trên đơn gốc | Tổng tiền bằng tổng số lượng thực xuất nhân đơn giá. Mỗi phiếu xuất liên kết tối đa một hóa đơn. |
| Thu tiền | Mã hóa đơn, số tiền và mã xác nhận giả lập | Chỉ chấp nhận khoản thu đủ. Trạng thái đã thanh toán được suy ra từ bản ghi thu tiền. Mã tham chiếu và liên kết tới hóa đơn là duy nhất. |

## Kịch bản bảo vệ và kết quả quan sát

1. Với dữ liệu mới, đặt 3 SP01 cho khách giả lập. Đơn có giá trị 450.000 đồng và tồn thực tế là 10.
2. Xuất kho, kiểm tra tồn còn 7. Lập hóa đơn và quan sát trạng thái chưa thanh toán.
3. Nhập mã giao dịch và thử xác nhận 400.000 đồng. Giao diện báo lỗi. Đổi thành 450.000 đồng và xác nhận. Tải lại trang để truy vết đơn, phiếu xuất, hóa đơn và mã thu tiền.
4. Tạo đơn khác đặt 8 SP01 rồi xuất kho. Hệ thống báo thiếu hàng. Tồn còn 7 và đơn chờ xuất.

[Ảnh giao dịch hoàn tất](evidence/don-da-thanh-toan.png) · [Ảnh vượt tồn trên điện thoại](evidence/loi-vuot-ton.png) · [Kết quả kiểm thử API](evidence/api.txt)

## Chạy lại kiểm thử

Trong môi trường đã cài backend, với cùng `DATABASE_URL`, chạy `.\.venv\Scripts\python backend/verify.py` (hoặc `cd backend; ..\.venv\Scripts\python verify.py`). Tài khoản cần quyền tạo schema trong database. Mỗi lượt tạo schema riêng, khởi động API trên một cổng tạm, gửi yêu cầu HTTP thật và dọn schema khi kết thúc. Có thể chạy lại với tồn đầu 10 mỗi lần.

Kiểm thử đã chạy trên PostgreSQL cục bộ và Chrome. Hai yêu cầu xuất cùng đơn đồng thời trả về một phản hồi thành công và một lỗi 409. Kho chỉ trừ một lần. Thử xuất đơn nhiều dòng có dòng sau thiếu hàng cũng hoàn tác phần đã xử lý của dòng trước. Phạm vi demo gồm một kho, một lần giao và một lần thu đủ cho mỗi đơn. Xác nhận thu tiền được nhập từ chứng từ giả lập trong giao diện.
