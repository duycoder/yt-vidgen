# Banana Wars · Codex v3

Bản v3 dùng Codex v2 đã sửa tiêu đề ở 03:26 làm nền. Thời lượng **14:33.621**, 1920 × 1080, 30 fps, H.264 + AAC.

## Thay đổi mới so với Codex v2

| Mốc | Thay đổi | Quyết định dựng |
|---|---|---|
| **01:32.533 và 01:38.200** | Thay hai đoạn chồng hình bằng cắt thẳng. Giữ thứ tự chuối cắt lộ hạt, người cầm buồng chuối, rồi bàn các giống chuối. | Đặt nhát cắt giữa mỗi chuyển cảnh cũ, theo mạch từ đặc điểm được chọn lọc sang sự đa dạng giống. Giữ chuyển động và chữ có sẵn của cả ba ảnh. |
| **05:13–05:25.233** | Giữ ảnh bốc dỡ lịch sử của v2 và cảnh “From Plantation to Port”. Thêm ảnh tư liệu cảng Limón với tàu và đường ray từ **05:21.300**. | Cắt sang cảng khi lời kể chuyển từ nơi trồng sang cách hàng đến thị trường. Ảnh có zoom nhẹ 4,5%. Trở về cảnh “Land and transport” ở 05:25.233, khi chuyển cảnh cũ đã kết thúc. |
| **13:30.6–13:51.400** | Bốn cảnh theo thứ tự đóng gói, đồn điền từ trên cao, container lạnh và chuối tập kết cạnh toa hàng. | Các nhịp khoảng **5,7 / 6,1 / 4,3 / 4,7 giây**. Cắt vào container ở 13:42.367 và sang đường sắt ở 13:46.667. Để cảnh đường sắt chạy hết câu về lượng hàng xuyên đại dương, rồi trở lại cảnh công nhân ở 13:51.400. |

## Các thay đổi tích lũy từ v2

- Phần mở đầu giữ nhịp dựng, ảnh báo chí và mốc năm Guatemala của bản gốc. V3 dùng nguyên phần mở của v2.
- Ở **03:26**, tiêu đề vẫn hiển thị **Central Valley → Limón**, với mũi tên và dấu tiếng Tây Ban Nha đúng.
- Đoạn United Fruit từ **04:59.900–05:16.333** giữ ảnh vận chuyển chuối bằng súc vật tại Jamaica năm 1894 và cảnh bốc dỡ cạnh tàu hơi nước ở New Orleans khoảng năm 1903. Phần Cavendish giữ cảnh container hiện đại của bản gốc gần **12:05**.
- V3 phát triển montage đã bắt đầu ở v2 bằng cảnh xuất khẩu đường sắt. Đoạn bệnh Panama, câu hỏi cuối và fade kết giữ thời điểm của v2.

## Kiểm tra chuyển cảnh và hình ảnh

Rà từng khung của hai chuyển cảnh phần chọn giống và các khung ngay trước, trong, sau từng thay đổi. Hai nhát cắt chuyển trực tiếp giữa các ảnh. Đoạn cảng có chuyển động nhẹ và montage cuối có bốn hình minh họa theo lời kể. FFmpeg lấy hình ở tất cả mốc trong brief để kiểm tra cả những đoạn được giữ lại.

## Kiểm tra phát và thời lượng

FFmpeg giải mã toàn bộ hình và tiếng đến hết video. Kiểm tra hình ảnh phủ hết các mốc của timeline và chi tiết hơn ở ba vùng chỉnh sửa. Video giữ nguyên **26.208 khung hình** cùng thời điểm hiển thị và **40.941 gói AAC** trùng payload, timestamp và thời lượng với v2. Chênh lệch thời lượng **0 giây**. Phần hình ngoài các đoạn ghép H.264 giữ payload của bản v2.

## Quyền sử dụng hình và màn hình kết

V3 dùng ảnh có sẵn trong dự án. Hai ảnh lưu trữ kế thừa từ v2 có ghi công trong `output/credits.txt`. Danh sách 12 ảnh được gắn cờ và kết quả đối chiếu từng ảnh nằm trong ghi chú v2. Những quyền sử dụng còn bỏ ngỏ và đề xuất thêm đuôi end screen 10 giây vẫn chờ quyết định của người làm kênh.
