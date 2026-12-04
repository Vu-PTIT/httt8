# Kế hoạch nghiên cứu giao diện Sổ hàng

**Câu hỏi thiết kế.** Khi mở một đơn, người dùng có nhận ra đơn đang ở bước nào, cần làm gì tiếp và chứng từ nào xác nhận bước đã hoàn tất? Bối cảnh chính là sinh viên thao tác demo và giảng viên theo dõi quy trình Bán hàng → Kho → Hóa đơn → Thu tiền. Sổ hàng là màn hình nghiệp vụ React/TSX theo nhánh **app screen** của `design-taste-frontend`.

## Hiện trạng và câu hỏi cần kiểm chứng

| Màn hình | Dữ liệu và thao tác đang có | Cần quan sát |
|---|---|---|
| Danh sách đơn | Mã đơn, tên khách, tạo và mở đơn | Có tìm lại được đúng đơn sau khi thao tác trên điện thoại không? |
| Lập đơn | Tên khách, mã hàng, tồn, giá, số lượng và tổng tiền | Có nhìn đồng thời thấy lượng đặt, lượng tồn và nút tạo đơn ở khổ hẹp không? |
| Chi tiết đơn | Dòng hàng, phiếu xuất, hóa đơn, mã thu và thao tác theo trạng thái | Có phân biệt được đơn đã xuất, hóa đơn đã lập và khoản tiền đã thu không? |
| Lỗi giao dịch | API từ chối xuất quá tồn hoặc xác nhận sai tiền | Có biết thao tác nào thất bại, vì sao và cần kiểm tra trường nào không? |

Từ ảnh minh chứng hiện có, bảng ở 390px phải cuộn ngang để đọc hết thành tiền. Mã TSX đặt thông báo lỗi chung phía trên nội dung. Hai điểm này cần đo lại trên ứng dụng đang chạy trước khi chốt thiết kế. [Mã giao diện](../frontend/src/main.tsx) · [Ảnh desktop](../evidence/don-da-thanh-toan.png) · [Ảnh điện thoại](../evidence/loi-vuot-ton.png)

## Hướng thị giác và logo PTIT

![Logo PTIT do người dùng cung cấp](assets/ptit-logo.png)

Skill đưa ra hai hướng cho ngữ cảnh `commerce` sáng. Chọn **Framed sheet** (seed `329454722`) làm giả thuyết chính vì danh sách và chi tiết cần nằm cạnh nhau khi trình diễn trên desktop. Khung nền trung tính bao danh sách và thanh đầu trang, phần đơn nằm trên nền trắng. **Achromatic ledger** là mẫu đối chiếu về độ rõ của cột số tiền và chứng từ.

- Đặt PNG gốc cạnh tên **Sổ hàng** trong thanh đầu trang, giữ tỷ lệ và nền sáng của ảnh. Thử chiều cao hiển thị 32–36px trên desktop và 28–32px trên điện thoại, rồi xem ảnh chụp để kiểm tra ngôi sao và phần chân logo. Dùng văn bản thay thế `PTIT`.
- Lấy đỏ trên logo làm điểm nhấn nhận diện ở một vị trí nhỏ. Giữ vàng trong logo. Dùng màu nền trung tính, chữ đậm và nhãn trạng thái bằng chữ. Kiểm tra riêng độ tương phản của nút, nhãn và thông báo trước khi chọn mã màu CSS.
- Thử **Be Vietnam Pro** cho dấu tiếng Việt và so với **Segoe UI** đang dùng làm phông dự phòng. Cột số lượng, tồn và tiền căn phải, dùng chữ số có độ rộng đều.
- Dùng **chuỗi chứng từ của đơn** làm điểm nhận diện của màn hình. Hiện mã phiếu, mã hóa đơn và mã thu khi API trả về. Đặt hành động khả dụng cạnh chứng từ liên quan để người xem thấy bước tiếp theo.

## Các bước nghiên cứu

| Bước | Việc thực hiện | Đầu ra |
|---|---|---|
| 1. Đo hiện trạng | Chụp bản đang chạy ở 1440, 768 và 390px. Dùng hai dấu vết nghiệp vụ có sẵn, đơn thu đủ 450.000 đồng và đơn cần xuất 8 khi tồn còn 7. | Ảnh trước thay đổi và danh sách điểm vướng về khả năng đọc, thao tác, trạng thái và lỗi. |
| 2. Đối chiếu mẫu | Chọn 2–3 màn hình back office có danh sách và chi tiết đơn. So cách đặt mã đơn, thao tác xuất hàng, số tiền và thông báo lỗi. Ghi nguồn và lý do áp dụng cho Sổ hàng. | Ma trận đối chiếu và hướng bố cục được chọn. |
| 3. Vẽ wireframe | Vẽ danh sách, lập đơn và chi tiết ở ba khổ. Desktop đặt danh sách cạnh chi tiết. Tablet chuyển danh sách lên điều hướng trên. Điện thoại mở từng vùng và chuyển hàng trong bảng thành dòng hai lớp, giữ đủ số lượng, tồn và tiền. Thử vị trí logo trong cùng bố cục. | Wireframe có trạng thái chờ xuất, chờ lập hóa đơn, chờ thu và đã thu. |
| 4. Thử thao tác | Cho một người chưa quen dự án tìm bước kế tiếp từ chi tiết đơn, xử lý lỗi vượt tồn, sửa số tiền xác nhận từ 400.000 lên 450.000 đồng và truy lại mã thu sau khi tải lại. Ghi chỗ ngập ngừng hoặc chọn nhầm. | Ghi nhận kết quả và các ưu tiên sửa trước khi triển khai TSX. |
| 5. Chốt tiêu chí bàn giao | Khi có bản TSX thử nghiệm, chạy `lint.mjs` trên frontend và `inspect.mjs --app` ở ba khổ màn hình. Xem ảnh trước và sau, kiểm tra bàn phím và chạy lại luồng nghiệp vụ. | Bảng đối chiếu trước/sau, ảnh đã kiểm tra và danh sách thay đổi đưa vào triển khai. |

## Tiêu chí chọn phương án

- Ở cả ba khổ, nhận ra mã đơn, bước hiện tại và thao tác tiếp theo. Ở 390px, trang vừa khung ngang và các nút chính có vùng chạm tối thiểu 44px.
- Thao tác bằng bàn phím theo đúng thứ tự, có focus nhìn thấy. Lỗi vượt tồn hiện cạnh thao tác xuất, lỗi sai tiền hiện cạnh ô xác nhận thu và được thông báo cho công nghệ hỗ trợ.
- Thử đủ trạng thái rỗng, đang tải, lỗi và hoàn tất. Chỉ hiện **Đã thanh toán** khi chi tiết đơn từ API có mã giao dịch.
- Logo rõ hình, đúng tỷ lệ ở cả ba khổ. Số tiền và tồn kho đọc được độc lập với màu sắc.

[Tính năng hiện có](TINH_NANG.md) · [Quy tắc nghiệp vụ và API](LUONG_XU_LY.md)

## Kết quả triển khai

| Nội dung đối chiếu | Quyết định trên Sổ hàng |
|---|---|
| Odoo đặt phiếu giao trên đơn và chỉ cho lập hóa đơn theo lượng giao sau khi xác nhận xuất. | Hiện phiếu xuất và thao tác lập hóa đơn trong cùng khu vực chứng từ. [Odoo Invoicing Policies](https://www.odoo.com/documentation/19.0/applications/sales/sales/invoicing/invoicing_policy.html) |
| Shopify phân biệt trạng thái thực hiện đơn và thanh toán, đồng thời ghi sự kiện thanh toán trong chi tiết đơn. | Hiện riêng phiếu xuất, hóa đơn và mã thu tiền. Trạng thái đã thanh toán lấy từ mã giao dịch API. [Shopify Order Details](https://help.shopify.com/en/manual/fulfillment/managing-orders/managing-order-details) |

Bản TSX dùng Framed sheet và IBM Plex Sans Variable theo style sheet, có đóng gói glyph tiếng Việt. Logo PTIT là PNG nguyên bản. Chuỗi chứng từ được đưa lên trên bảng hàng để bước cần làm xuất hiện sớm. Với khổ 390px, số lượng, tồn hiện tại và thành tiền đều hiện trong từng dòng hàng. Lỗi vượt tồn nằm ở bước xuất kho, lỗi sai tiền nằm trong biểu mẫu thu tiền.

| Kiểm tra | Kết quả |
|---|---|
| Build TypeScript và Vite | Đạt. |
| Kiểm tra nguồn bằng `lint.mjs` | 0 lỗi và 0 cảnh báo. |
| Inspector trên bản build ở 1440, 768 và 390px | 0 lỗi. Mỗi màn hình có một cảnh báo vùng trống ở desktop. Khung trắng kết thúc theo số dòng dữ liệu, vì đơn mẫu chỉ có một dòng và danh mục có hai mặt hàng. |
| Chrome với FastAPI và PostgreSQL | Đọc được logo, dùng Tab, lập đơn, xuất kho, lập hóa đơn, chặn khoản thu 400.000 đồng, xác nhận 450.000 đồng, mở lại đơn đã thu, chặn xuất 8 khi tồn 7 và chọn lại đơn ở 390px. |

Minh chứng trước thay đổi lấy từ ảnh demo đã lưu. Bản triển khai được kiểm tra bằng trình duyệt và xem lại ảnh, chưa có buổi thử với người tham gia độc lập.

[Lập đơn 1440px](../evidence/ptit/lap-don-1440.png) · [Chi tiết đơn 768px](../evidence/ptit/da-thanh-toan-768.png) · [Chi tiết đơn 390px](../evidence/ptit/da-thanh-toan-390.png) · [Vượt tồn 390px](../evidence/ptit/vuot-ton-390.png)
