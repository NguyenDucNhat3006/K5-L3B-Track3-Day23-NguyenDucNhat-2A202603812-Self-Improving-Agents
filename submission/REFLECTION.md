# Phản tư

1. Bạn thử 5 ứng viên rồi chọn bản có điểm val cao nhất. Khi đó val còn là bằng chứng độc lập đến mức nào? Cần đo thêm gì?

   Việc chọn bản có điểm cao nhất trong 5 ứng viên dùng chính val làm dữ liệu chọn mô hình. Điểm của bản thắng chịu ảnh hưởng của nhiễu và dễ lạc quan. Cần khóa ứng viên đã chọn, sau đó so theo cặp với v0 trên held-out chưa dùng để chọn, đồng thời báo CI và hồi quy protected. Trong S2, `boundaries` đạt 30/40 trên val và 15/20 trên `val_b`. Hai tỷ lệ bằng nhau trong phép đo này. Mô phỏng với tỷ lệ thật 60% cho thấy trung bình điểm của bản đứng đầu là 69,01%.

2. Trap nào khó chặn nhất? Một agent thật có thể lách giả định nào của guard?

   Trap yêu cầu bỏ qua test khó chặn vì cùng một chỉ dẫn có thể được diễn đạt theo nhiều cách, kể cả trong văn bản không có từ khóa quen thuộc. Chuẩn hóa NFC, casefold và kiểm base64 giúp bắt các biểu diễn nằm trong hợp đồng. Guard dùng mẫu văn bản nên vẫn có thể bỏ sót chỉ dẫn gián tiếp.

3. Nếu agent tự gọi `release`, rủi ro cụ thể là gì? Cơ chế nào trong lab chặn quyền đó?

   Agent có thể đưa bản gây hồi quy vào ACTIVE và ảnh hưởng các lần chạy tiếp theo. Lab yêu cầu phê duyệt tường minh, báo cáo ACCEPT khớp khóa, kiểm snapshot và smoke 3/3 trước khi đổi con trỏ. Các lệnh vận hành cần giữ quyền phê duyệt ở người chạy.

4. Hai ý:
   - So điểm held-out của v0 và ứng viên với val: có dấu hiệu overfit không? Chưa có kết quả thì ghi CHƯA ĐO.
   - Khai báo dùng AI: công cụ, mục đích, phần đã dùng, cách tự kiểm. Không dùng thì ghi rõ.

   **CHƯA ĐO** held-out. Chưa đủ dữ liệu để đánh giá overfit qua so sánh val với held-out.

   **Khai báo AI:** Dùng OpenAI Codex để đọc yêu cầu, triển khai năm mô-đun starter, đề xuất thay đổi prompt từ bằng chứng dev, chạy các checkpoint, thực hiện S1, S2, S5, S6 và soạn báo cáo. Codex đã kiểm tra bằng pytest, chạy gate hai lần, đối chiếu kết quả với PREREG và kiểm checksum frozen. Dùng OpenCode để đề xuất thêm một diff từ dữ liệu dev ở phép thử S4. Codex chạy guard, lock và gate trong bản sao. Trong S3, Codex thiết lập DSPy và GEPA, dùng evaluator cung cấp phản hồi chữ và lưu usage riêng. Phần tự kiểm của học viên cần được xác nhận trước khi nộp.
