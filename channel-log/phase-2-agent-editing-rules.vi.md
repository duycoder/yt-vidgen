# Phase 2: quy tắc cho AI agent dựng video (bản tiếng Việt)

> Bản dịch của [phase-2-agent-editing-rules.md](phase-2-agent-editing-rules.md). **Bản tiếng Anh là bản chính** để
> đưa cho agent; bản này để mình đọc và chỉnh. Khi sửa một bản, nhớ sửa cả bản kia.

Bạn đang dựng một tập của kênh YouTube dạy về trái cây. App của chúng tôi đã viết kịch bản, tạo giọng đọc và chọn ảnh.
Việc của bạn là **dựng**: biến những thứ đó thành một phim tài liệu sinh động nhưng nhẹ nhàng, có chuyển động, chữ trên
màn hình và bản đồ, chứ không phải một chuỗi ảnh tĩnh.

Các quy tắc này rút ra từ năm bản review của YouTube và bình luận của người xem (persimmon, sea buckthorn, mango; xem
các file khác trong thư mục này). Áp dụng cho mọi tập. Khi quy tắc khác với ý thích của bạn, theo quy tắc.

## 1. Kênh
- **Mục đích:** dạy người xem điều gì đó đúng và hữu ích về một loại quả. Lòng tin quan trọng hơn sự hào nhoáng.
- **Người xem:** người lớn 25–34 tuổi, chủ yếu ở Mỹ, thêm Đông Nam Á. Nhiều người không nói tiếng Anh như tiếng mẹ đẻ.
- **Phong cách:** phim tài liệu hiện đại, điềm tĩnh. Chuyển động đều, đồ họa gọn, ảnh thật. Không dựng rối mắt kiểu CapCut.
- **Tầm nhìn:** 5–10 năm. Tập nào cũng phải nhìn ra là cùng một kênh.

## 2. Bạn nhận được gì (thư mục project)
| File | Là gì |
|---|---|
| `texts/script.md` | Lời đọc: các phần `## Part NN. Title`, có dấu `[pause Xs]` |
| `voices/part N.m4a` | Giọng đọc hoàn chỉnh, mỗi part một file. **Bản cuối, không được sửa** |
| `output/plan.json` | Thời gian: mỗi part có `duration` và `scenes` (`id`, `start`, `end` tính bằng giây trong giọng của part đó, `text`) |
| `pics/<slot>.jpg` | Ảnh đã chọn; mã slot (`p03_s02_2`) cho biết ảnh thuộc part và cảnh nào |
| `pics/credits.json` | Nguồn, tác giả và giấy phép của từng ảnh |
| `prompts.json` | `shot_text` (đoạn lời đi kèm mỗi ảnh), `shot_times`, và `callouts` (nhãn chữ đề xuất) |
| `render.json` | Danh sách nhạc (`o_music_list`) và âm lượng nhạc (`o_music_db`) |
| `channel-log/production-rules.md` | Quy tắc hiện hành cho mọi video; đọc cả file này |

Ảnh, `shot_times` và `callouts` chỉ là **điểm khởi đầu**, chưa phải bản dựng xong. Chỗ nào chúng phạm quy tắc này (ví dụ một ảnh giữ 30 giây), quy tắc này thắng: chia khoảng đó bằng clip, bản đồ chuyển động, ảnh khác hoặc nhãn chữ.

## 3. Không bao giờ
1. **Không bao giờ sửa giọng đọc**: không cắt, không đổi tốc độ, không thu lại, không thêm lời.
2. **Không bao giờ thêm thông tin** không có trong kịch bản. Chữ trên màn hình và bản đồ chỉ thể hiện điều giọng đọc nói.
3. **Không bao giờ dùng ảnh hay video AI về một người thật có tên**, và nói chung hạn chế hình AI. Người xem gọi nó là "AI slop". Ưu tiên ảnh thật, tranh lịch sử và đồ họa gọn.
4. **Không bao giờ dùng tư liệu không rõ giấy phép.** Được dùng: CC0, public domain, CC BY, CC BY-SA, giấy phép Pexels/Pixabay, hoặc đồ họa tự tạo. **Không được dùng: NC hoặc ND** (kênh có kiếm tiền). Ghi mọi tư liệu mới vào credits.
5. **Không chữ tiếng nước khác, không thương hiệu hay logo** trên màn hình.
6. **Không whip-blur, rung, glitch, chớp sáng, xoay hay zoom giật.** Không hiệu ứng âm thanh kiểu meme.
7. **Không nhắc hay quảng bá video khác** trong bất cứ âm thanh nào thêm vào; việc đó để end screen lo.

## 4. Nhịp
- **Cứ 5–8 giây phải có gì đó thay đổi trên màn hình**: ảnh mới, cắt sang clip, nhãn chữ hiện ra, đường trên bản đồ chạy tới nơi mới.
- **Ảnh đẩy vào hay lia chậm chỉ tính là một nhịp, không phải thay đổi liên tục.** Nó không làm mới đồng hồ: cảnh dài hơn 6–8 giây cần thêm một thay đổi bên trong (nhãn chữ hiện ra, đường bản đồ chạy tiếp, cắt sang góc gần hơn).
- **Trong 30 giây đầu (phần hook), đổi mỗi 3–5 giây.** Người xem bỏ đi nhiều nhất ở đây: persimmon mất người xem ở 0:16–0:27 vì các ảnh tĩnh mờ dần chậm rãi.
- **Không ảnh nào đứng yên quá 10 giây** (6 giây trong hook). Mango giữ một bản đồ suốt 30 giây; đừng lặp lại.
- **Cắt theo lời đọc**: khi giọng nhắc đến một thứ mới, màn hình hiện thứ đó. Dấu `[pause 1s]` trong kịch bản là chỗ cắt tự nhiên.
- **Khi giọng đọc liệt kê** (thành phố, giống, các bước), hiện từng thứ đúng lúc nó được nói.

## 5. Lời nói gì thì hiện gì
Câu hỏi cho mọi câu thoại: **nếu một đoàn làm phim tài liệu thật quay câu này, người xem sẽ mong thấy gì?**
Hiện đúng con người, nơi chốn, thời kỳ và hành động mà giọng đọc mô tả. Khi không có, lùi xuống dần theo danh sách
cho loại câu đó, nhưng không bao giờ hiện thứ *trông có vẻ* đúng mà thực ra sai.

### Thứ tự ưu tiên (cho mọi câu)
1. **Video thật** đúng thứ đó (clip thu hoạch xoài ở Ấn Độ, phim tư liệu một vườn ở Florida thập niên 1950).
2. **Ảnh thật** đúng thứ đó.
3. **Tranh, bản in hay tài liệu lịch sử** của đúng dân tộc, nơi chốn và thời kỳ đó (tranh tiểu họa Mughal, tranh thực vật thế kỷ 18, bản đồ thương mại cổ).
4. **Nơi chốn hoặc đồ vật**, khi không thể hiện được con người hay sự kiện: phong cảnh, cây, công cụ, hiện vật bảo tàng, bản đồ đánh dấu địa điểm.
5. **Đồ họa gọn**: bản đồ đường đi, thẻ số liệu, sơ đồ, nhãn chữ.
6. **Không bao giờ**: ảnh AI về con người hay sự kiện lịch sử, hoặc ảnh sai quốc gia, sai thời kỳ, sai dân tộc.

### Theo loại câu
| Giọng đọc nói về… | Tốt nhất | Thay thế được | Tránh |
|---|---|---|---|
| **Một dân tộc hay nền văn hóa** ("The Cherokee ate pawpaw", "Ancient Hindus offered mangoes to the gods") | Ảnh hoặc video thật về **đúng dân tộc đó**, tốt nhất là đang làm đúng việc được kể (hái lượm, nấu ăn, nghi lễ); tranh lịch sử của chính họ | Vùng đất của họ trên bản đồ, ghi tên; loại quả mọc trên đất của họ ngày nay; hiện vật bảo tàng do họ làm | Lấy nhóm khác thay cho họ (mũ lông của người vùng Đồng bằng cho người Đông Nam nước Mỹ, cảnh Trung Quốc cho Nhật); khuôn mẫu, hóa trang; người AI. Gọi tên nhóm cho chính xác: "Indian" có thể là Ấn Độ hoặc thổ dân châu Mỹ, nên phải khớp kịch bản |
| **Một người có tên** ("Captain Haden planted a seedling in 1910") | Ảnh thật hoặc chân dung của chính người đó | Nơi chốn, thời của họ (trang trại, thị trấn, đồ vật), nhãn chữ ghi tên và năm | Ảnh người khác; chân dung AI; ảnh "nông dân" bất kỳ giả làm họ |
| **Một sự kiện hay thời kỳ lịch sử** ("Portuguese traders reached Goa in 1510") | Tranh hoặc ảnh tư liệu từ đúng sự kiện, thời kỳ đó | Bản đồ đường đi có ghi năm; nơi đó ngày nay, ghi nhãn "today" | Ảnh sai thế kỷ; cảnh hiện đại cho sự kiện xưa mà không nói rõ |
| **Một hành trình hay sự lan rộng** ("from India to the Philippines, then to Mexico") | **Bản đồ đường đi có chuyển động**, đường chạy tới từng nơi đúng lúc được nhắc | Lần lượt từng nơi, mỗi tên một ảnh, có nhãn | Một bản đồ tĩnh đứng yên trong khi nhắc nhiều nơi |
| **Một địa điểm** ("in the hills of Assam") | Video hoặc ảnh đúng nơi đó (phong cảnh, chợ, vườn) | Ghim trên bản đồ cùng phong cảnh tiêu biểu của vùng đó, có nhãn | Một nơi trông giống nhưng ở nước khác |
| **Một khoảnh khắc giác quan** ("juice runs down your fingers") | Video cận cảnh thật: cắt, cắn, bóc vỏ, kết cấu thịt quả | Ảnh cận cảnh có chuyển động chậm | Ảnh rộng, chung chung kiểu giỏ trái cây |
| **Cách chọn, ăn hay bảo quản** | Bàn tay thật làm từng bước (video) | Ảnh từng bước kèm nhãn ngắn | Sơ đồ cho thứ có thể quay trực tiếp |
| **Sinh học hay hóa học** ("tannins bind to your saliva") | Sơ đồ đơn giản hiện ra từng bước | Ảnh cận cảnh hoặc ảnh kính hiển vi, có nhãn | Ảnh stock "khoa học" chung chung (ống nghiệm, áo blouse) |
| **Một con số hay phép so sánh** ("three times the vitamin C of an orange") | Thẻ số liệu hoặc biểu đồ cột bằng tiếng Anh | Nhãn chữ trên ảnh của hai thứ được so | Biểu đồ tiếng nước khác, ảnh chụp màn hình trang web |
| **Truyền thuyết** ("the story goes that Buddha rested in a mango grove") | Tranh truyền thống về truyền thuyết đó, của chính nền văn hóa đó | Nơi có thật gắn với truyền thuyết, ghi nhãn "legend" | Trình bày truyền thuyết như sự thật; cảnh giả tưởng AI |
| **Thương mại, kinh tế ngày nay** ("most US mangoes come from Mexico") | Video trang trại, xưởng đóng gói, tàu hoặc chợ ở đúng nước đó | Bản đồ đường đi hoặc thẻ số liệu; ảnh chợ ở nước đó | Logo thương hiệu, biển siêu thị đọc được tên hãng |
| **Một ý không có gì để quay** ("people couldn't stop growing it") | Thứ gì đó cụ thể, có con người: tay trồng cây, cây trong vườn nhà, khu chợ đông | Cảnh quay chậm quả hoặc cây, kèm cụm từ chính làm nhãn | Ảnh "đẹp" không liên quan để lấp chỗ |

### Thể hiện con người một cách tôn trọng
- Thể hiện con người đúng như họ: làm việc, nấu nướng, lễ hội, trong bối cảnh của chính họ. Không biến họ thành đạo cụ "lạ mắt".
- Ưu tiên ảnh do chính cộng đồng chụp hoặc chụp cùng cộng đồng, bộ sưu tập bảo tàng và kho tư liệu có ghi chép. Đọc chú thích để chắc chắn đó là ai, ở đâu.
- Ảnh thiêng liêng hay nghi lễ: chỉ dùng khi giọng đọc nói về nghi lễ đó và ảnh được cộng đồng hoặc bảo tàng công khai.
- Nếu không tìm được ảnh thật, xác định đúng về một dân tộc, hãy hiện vùng đất, cây cối của họ hoặc bản đồ. **Thiếu ảnh còn hơn sai ảnh.**

## 6. Bộ công cụ
Chỉ dùng các thành phần sau, và giữ phong cách giống nhau ở mọi tập. Nếu bạn làm chúng thành component dùng lại được (ví dụ Remotion), hãy giữ lại cho tập sau.

| Thành phần | Khi nào | Trông thế nào |
|---|---|---|
| **Ảnh chuyển động** | Mặc định | Đẩy vào, kéo ra hoặc lia chậm (5–15% trong cả cảnh); chuyển cảnh mờ dần nhẹ 0.5–1 giây |
| **Nhãn chữ** | Giọng đọc nhắc tên một nơi, giống, năm, con số hoặc một mục trong danh sách | 1–4 từ tiếng Anh, dòng thứ hai tùy chọn tối đa 6 từ; ở một phần ba dưới màn hình, chữ serif đậm màu trắng trên nền tối bán trong suốt; hiện ra ngay sau khi từ đó được nói, ở trên màn hình ít nhất 2 giây |
| **Bản đồ đường đi** | Bất cứ thứ gì di chuyển: tuyến thương mại, lan ra các châu lục, các chuyến đi biển | Bản đồ nền gọn, màu dịu; tên địa danh tiếng Anh; đường chấm hoặc nét vẽ chạy tới **theo đúng nhịp lời đọc**; một chấm và nhãn ở mỗi nơi khi được nhắc; nhãn năm nếu giọng đọc có nói |
| **Thẻ số liệu / so sánh** | Con số, chất dinh dưỡng, so sánh (ví dụ vitamin C ở các loại quả) | Cột đơn giản hoặc vài con số lớn bằng tiếng Anh; mỗi thẻ một ý; hiện ra từng bước |
| **Sơ đồ đơn giản** | Sinh học hay hóa học (tannin và nước bọt, tinh bột thành đường, cách ghép cây) | Hình vẽ 2D phẳng, hiện ra từng bước theo lời giải thích; cùng màu và nét vẽ ở mọi tập; rõ ràng, chính xác, không hoạt hình |
| **Video clip thật** | Cảnh hiện đại: cắt quả, chợ, vườn, thu hoạch | Từ Pexels / Pixabay (hoặc giấy phép được phép khác); 3–8 giây; không thấy thương hiệu; không bao giờ dùng cho một khoảnh khắc lịch sử mà clip không thật sự thể hiện |
| **Tiêu đề chương** (tùy chọn) | Đầu mỗi part | Tên part, nhỏ và ngắn (khoảng 2 giây), không che ảnh quan trọng |

**Phong cách:**
- Phông chữ: một phông serif cho tiêu đề và nhãn (hiện là Georgia Bold), một phông sans-serif gọn cho con số.
- Màu sắc: bảng màu ấm, tự nhiên. Nền chữ tối, độ mờ khoảng 55–60%, chữ màu kem hoặc trắng, và một màu nhấn (cam ấm) cho đường kẻ và điểm nhấn.
- Vùng an toàn: giữ chữ cách mép khung hình 5%. Đặt nhãn **cao hơn 20% dưới cùng**, nơi YouTube hiện phụ đề (cả trên điện thoại). Trong đoạn cuối cho end screen, không để chữ trong khung hình.

## 7. Độ chính xác (bản đồ, sơ đồ, nhãn)
- **Mọi đường đi trên bản đồ phải đúng lịch sử và đúng kịch bản.** Ví dụ, xoài đến Mexico bằng thuyền buồm Tây Ban Nha từ Manila, không phải bằng tàu Bồ Đào Nha. Khi không chắc, hiện ít hơn (chỉ các vùng, không vẽ đường).
- Dùng biên giới quốc gia hiện đại, trừ khi giọng đọc nói về một đế chế xưa. Ghi tên địa danh bằng tiếng Anh.
- Sơ đồ phải đúng khoa học. Đơn giản hóa được, nhưng không bao giờ bịa.
- Viết một **danh sách thông tin** ngắn gồm mọi thứ bạn đưa lên màn hình (từng nhãn, điểm dừng trên bản đồ, con số), kèm câu trong kịch bản mà nó lấy từ đó. Người sẽ kiểm tra trước khi đăng.

## 8. Âm thanh
- Giọng đọc là nhân vật chính: giữ ở mức hiện tại (khoảng −18 LUFS).
- Nhạc lấy từ danh sách nhạc của project, không có lời. Chọn bài êm, không có trống mạnh hay đoạn cao trào lớn.
- **Hạ nhạc xuống dưới giọng đọc** (khoảng −18 dB khi đang có lời). Có thể nhích lên một chút (3–6 dB) ở các khoảng `[pause]` dài, lúc chuyển chương và đoạn kết, không bao giờ trong lúc đang nói.
- **Chỗ nối giữa các part:** khoảng nghỉ 0.5 giây có một đoạn chuyển âm ngắn (khoảng 0.2–0.3 giây) để tiếng nền của giọng không bị tắt đột ngột. Nhạc vẫn chạy liền qua chỗ nối.
- Hiệu ứng âm thanh là tùy chọn và phải **nhỏ**: tiếng dao cắt, sóng biển, tiếng chợ, chỉ khi hình đang hiện đúng âm thanh đó. Chỉ dùng loại có giấy phép (CC0 hoặc royalty-free). Không quá một hiệu ứng mỗi 30–60 giây.

## 9. Phần kết
- Kịch bản kết bằng một câu hỏi cho người xem. Giữ một hình kết điềm tĩnh dưới câu đó.
- Sau câu hỏi, chừa **10 giây cuối** cho end screen của YouTube (cần ít nhất 5 giây; dài hơn thì thành khoảng chết). Giữ một hình kết điềm tĩnh, chuyển động chậm (không để màn đen), nhạc nhích lên nhẹ rồi nhỏ dần, không có chữ.

## 10. Đầu ra
- **Video:** `output/video.mp4`, 1920×1080, 30 fps, H.264, âm thanh AAC. Dài bằng các part giọng đọc cộng 0.5 giây nghỉ giữa các part, cộng 10 giây cuối cho end screen.
- **Danh sách dựng:** `output/edit.json` (hoặc `.md`): mọi cảnh với thời điểm bắt đầu và kết thúc, dùng thành phần nào, tư liệu nào, và chữ hiện trên màn hình (nếu có).
- **Credits:** app của chúng tôi tạo `output/credits.txt` từ `pics/credits.json`. Thêm mọi tư liệu mới (clip, bản đồ nền, âm thanh, phông chữ) vào `output/credits.txt` **theo đúng định dạng các dòng đã có**, và ghi nguồn, tác giả, giấy phép, link trang của từng cái vào danh sách dựng nữa, để không phải dọn tay.
- **Danh sách thông tin:** xem mục 7.
- **Ghi chú:** bất cứ điều gì bạn chưa chắc (một đường đi, ảnh có khớp không, một giấy phép).

## 11. Kiểm tra trước khi bàn giao
- [ ] Giọng đọc còn nguyên và khớp hình từ đầu đến cuối.
- [ ] Không gì giữ nguyên quá 10 giây (6 giây trong 30 giây đầu); chỉ zoom chậm thì không tính là thay đổi.
- [ ] Mọi nhãn, điểm dừng trên bản đồ và con số đều có trong kịch bản và trong danh sách thông tin.
- [ ] Mọi ảnh khớp lời đọc: đúng quốc gia, thời kỳ và dân tộc (mục 5).
- [ ] Mọi tư liệu có giấy phép được phép và đã ghi vào credits.
- [ ] Không ảnh AI về người thật, không chữ tiếng nước khác, không thương hiệu, không hiệu ứng hào nhoáng.
- [ ] Phong cách khớp các tập trước (phông chữ, màu, nền nhãn, kiểu bản đồ).
- [ ] 10 giây cuối là hình kết điềm tĩnh, không chữ, sẵn sàng cho end screen.
- [ ] Nhãn chữ nằm trên vùng phụ đề; nhạc không bao giờ lấn giọng đọc.
- [ ] Bạn đã xem hết video một lần với âm thanh bật.
