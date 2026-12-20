# Changelog

Tất cả những thay đổi đáng chú ý của dự án **Max Luka Loop** sẽ được ghi lại trong file này.

## [1.1.31] - 2026-12-21
Port từ Luka-Loop v1.1.94 (cùng đợt gia cố bảo mật cho `tools/src/` và `si_long_doc.md`, giữ nguyên bộ tách hình Egret và tiền tố `data-max-luka-*`).

### Security
- **Tăng cường phân tích thẻ HTML khi gắn CSP, khung đọc, lớp chắn MathJax và in PDF đúng khổ (`tools/src/reader_shell.py`, `mathjax_guard.py`, `pdf_export.py`, `chunk_ops.py`):** thay mẫu `[^>]*` bằng bộ khớp thuộc tính nhận biết ngoặc kép/đơn (`_TAG_ATTRS` / `_TAG_ATTRS_LAZY`), ngăn dấu `>` bên trong giá trị thuộc tính của `<head>`, `<body>`, `<style>`, `<script>`, `<meta>` hoặc `<section>` làm rơi thẻ CSP, hỏng chèn thanh công cụ hoặc bỏ sót bước tắt `@media print`.
- **Chặn tài nguyên ngoài qua thuộc tính trình bày của SVG (`tools/src/html_qa.py`):** quét thêm 10 thuộc tính `fill`, `stroke`, `filter`, `clip-path`, `mask`, `marker`, `marker-start`, `marker-mid`, `marker-end`, `cursor` với `allow_remote_fonts=False`, chặn mọi `url(...)` trỏ ra ngoài (kể cả qua chuỗi thoát CSS) trong khi vẫn cho phép tham chiếu nội bộ `#id` và ảnh raster `data:image/*`.
- **Chặn symlink/junction ở đầu vào và giới hạn `-SpecJson` (`tools/src/extract_assets.py`, `figure_detector/extract.py`, `image_ops.py`, `packager.py`, `pdf_export.py`):** kiểm tra `is_reparse_point` trước khi mở tệp PDF, HTML và tệp đặc tả cắt ảnh; bổ sung giới hạn đuôi `.json`, dung lượng tối đa `10 MB` (`MAX_CROP_SPEC_BYTES`) và số mục tối đa (`MAX_CROP_ITEMS`) cho `crop_from_json`.
- **Tuyến tính hóa regex và thoát dấu nháy đơn PowerShell trong brief subagent (`tools/src/chunk_ops.py`, `.agents/skills/pdf-to-html-vi-layout/si_long_doc.md`):** loại bỏ nguy cơ quay lui bậc hai `O(N²)` ở `_MD_TABLE_SEP_RX` và nhắc nhân đôi dấu `'` thành `''` khi điền `<WORKSPACE>` / `<RESOLVED_PDF>` vào cặp `'...'` của lệnh PowerShell trong brief mẫu. Đồng bộ với `skill-luka-loop` 1.0.47, `cn-skill-luka-loop` 0.2.5 và `Luka-Loop` v1.1.94.

## [1.1.30] - 2026-12-20
Port từ Luka-Loop v1.1.93 (chỉ tài liệu skill, không đổi mã sản phẩm).

### Changed
- **Giữ thống nhất tiêu đề lặp đầu/cuối trang (`[HEADER]`/`[FOOTER]`) qua `work\glossary.md` (`.agents/skills/pdf-to-html-vi-layout/si_translation.md`, `si_long_doc.md`):** bổ sung nhóm `(5)` vào mục *Bắt buộc ghi* (cùng ý thứ 4 trong *Quy tắc Vàng*) của bảng thuật ngữ lũy tiến cho `[HEADER]`/`[FOOTER]` lặp qua nhiều trang (tên sách/tạp chí, tên chương, kiểu ghi số trang; chỉ ghi phần lặp/mẫu chung, không ghi từng số trang; đổi header khi sang chương mới thì ghi nối thêm dòng mới) và nhắc rõ trong brief mẫu Subagent Dịch. Đồng bộ với `skill-luka-loop` 1.0.46, `cn-skill-luka-loop` 0.2.4 và `Luka-Loop` v1.1.93.

## [1.1.29] - 2026-12-18
Port từ Luka-Loop v1.1.91 và v1.1.92 (chỉ tài liệu skill, không đổi mã sản phẩm). Giữ nguyên các điểm riêng của Max: ngưỡng `> 35` trang, khúc `<= 25` trang, và quy tắc cắt tay hình trên trang scan theo bộ tách hình Egret.

### Changed
- **Brief mẫu gửi nguyên văn cho subagent ở chế độ tài liệu dài (`.agents/skills/pdf-to-html-vi-layout/si_long_doc.md`, `SKILL.md`, `.agents/adapters/claude-code.md`, `.agents/adapters/opencode.md`):** theo hướng của skill-luka-loop 1.0.44. Subagent không đọc `si_long_doc.md`, nên tệp này nay có sẵn một khối *Brief mẫu* cho Subagent Dịch và một cho Subagent Layout; Agent chính gửi nguyên văn, chỉ điền `<WORKSPACE>`, `<RESOLVED_PDF>`, `<XX>`, `<PREV_MD>`, `<ADAPTER_FILE>`, thay vì tự tóm tắt quy tắc. Cả hai brief cấm mở tệp PDF gốc bằng công cụ đọc tệp: đường dẫn PDF chỉ là tham số `-PdfPath` của `RenderPages`, nên agent đọc được PDF trực tiếp (Antigravity, OpenCode) không nạp cả cuốn vào ngữ cảnh của từng subagent; `opencode.md` thêm ngoại lệ tương ứng.
  - **Luôn nhìn tới 1 trang:** mọi khúc trừ khúc cuối luôn xem thêm trang `end_page + 1` (chỉ đọc, không dịch), thay vì tự đoán trang cuối khúc có dừng giữa câu hay không.
  - **Khúc sau tự nhìn lùi:** khúc sau đọc khối trang cuối trong bản dịch của khúc trước; nếu khối đó kết thúc bằng `<!-- cont -->` thì tự dịch nốt câu. Bỏ "mảnh câu nối" gửi qua báo cáo, nên Agent chính không còn chuyển nội dung giữa các khúc.
  - **Làm tiếp khi bị gián đoạn và sửa lỗi đúng chỗ:** còn `plan.json` thì không chạy lại Bước 1 hay `PlanChunks`, chỉ giao lại khúc mà `CheckChunks` báo thiếu (hoặc chia đôi một khúc lỗi). Lỗi Auto-QA ở chế độ khúc sửa trong `chunk_XX_sections.html` hoặc `theme_head.html`, không sửa `work\draft.html` vì tệp này được lắp ghép lại mỗi lần chạy.
  - `claude-code.md`: lời giao việc của `Agent` là đúng brief mẫu; mục 5 ghi rõ chỉ dành cho Agent chính.
- **Subagent Layout xem đủ ảnh trang của khúc và ghi từng cụm (`.agents/skills/pdf-to-html-vi-layout/si_long_doc.md`):** bước 3–4 của brief mẫu Subagent Layout nay ghi rõ khoảng trang là `start_page`–`end_page` của manifest khúc, phải mở ảnh của từng trang trong cụm (kể cả trang trông giống trang trước), không mở ảnh trang ngoài khúc, và mỗi lần ghi đúng một cụm 3–4 trang. Các lần dịch thử 50 trang bằng Sonnet 5.5 trên cả Luka-Loop và Max cho thấy subagent Layout bỏ xem nhiều trang chữ giống nhau và gộp cả khúc vào một lần ghi.
### Added
- **Tệp PDF thử cho luồng tài liệu dài (`dev/samples/long-doc-flow-test.pdf`):** báo cáo hư cấu 50 trang lấy từ skill-luka-loop (với khúc `<= 25` trang của Max, tệp chia 2 khúc 1–25 và 26–50).

## [1.1.28] - 2026-12-17
Port từ Luka-Loop v1.1.90 (chỉ tài liệu skill, không đổi mã sản phẩm).

### Changed
- **Vẽ sơ đồ Nhóm A bằng một SVG nội tuyến (`.agents/skills/pdf-to-html-vi-layout/si_layout.md`):** cho phép dựng lại sơ đồ Nhóm A (lưu đồ, cây quyết định, sơ đồ tổ chức, chu trình, làn xử lý, sơ đồ kiến trúc…) bằng **một** `<svg>` nội tuyến thay cho ô CSS Grid kèm lớp SVG phủ, nhất là khi sơ đồ có đường gấp khúc, vòng lặp, rẽ nhánh hay hợp nhánh. `viewBox` rộng xấp xỉ bề rộng thật của khung chứa (khoảng `680` khi chiếm cả bề ngang trang, `880` với `.page-wide`, `330` trong một cột của bố cục 2 cột) để 1 đơn vị ≈ 1px; chữ từ `13` đơn vị trở lên, tự ngắt dòng và nới ô cho vừa; mọi quy tắc về đường nối và nhãn vẫn áp dụng. Chỉ dành cho sơ đồ Nhóm A: biểu đồ dữ liệu, hình kỹ thuật và ảnh chụp (Nhóm B) vẫn giữ `<img>`, không vẽ lại.

## [1.1.27] - 2026-12-17
Port từ Luka-Loop v1.1.89 (đổi mã `tools/src/pdf_export.py`, giữ nguyên bộ tách hình Egret).

### Changed
- **PDF theo đúng khổ từng trang HTML ở chế độ giữ thiết kế (`tools/src/pdf_export.py`):** khi đóng gói bằng `-PreserveLayout -AlsoPdf` (và `-Action HtmlToPdf` với HTML có `<section class="pdf-page">`), mỗi trang HTML nay thành đúng một trang PDF có cùng chiều rộng và chiều cao như khi xem trên màn hình, thay vì dàn lại vào khổ A4: trang thưa không còn bị kéo ra cả tờ, trang dài không còn bị cắt sang tờ sau, và trang xoay ngang `.page-landscape` giữ bề rộng `1300px` ngay trong cùng tệp PDF. Màu nền, khung hộp, bảng và công thức MathJax in giống hệt bản HTML. Công cụ in một bản sao tạm (đo từng trang sau khi ảnh, font và MathJax đã sẵn sàng); tệp HTML giao cho người dùng không bị sửa và vẫn giữ khối `@media print` A4 cho ai muốn tự in ra giấy bằng Ctrl+P. Nếu khổ trang không áp được hoặc lần in này lỗi, công cụ tự in lại theo A4 như trước và ghi một dòng `WARNING`. Chế độ đọc một cột (`pdf-to-html-vi`) vẫn in A4. Thử trên 16 bản dịch thật (tới 50 trang, có trang ngang và MathJax): mọi tài liệu đều ra đúng một trang PDF cho mỗi trang HTML.
- **Nâng thời gian ảo (virtual time) khi xuất PDF từ 7 giây lên 30 giây:** trang có nhiều công thức MathJax có đủ thời gian dựng xong trước khi in; trang nhẹ vẫn xong sớm như cũ vì đồng hồ ảo tự nhảy tới cuối khi trang đã rảnh (đo thực tế 2–6 giây mỗi tài liệu).

## [1.1.26] - 2026-12-16
Port từ Luka-Loop v1.1.88 (chỉ tài liệu skill, không đổi mã sản phẩm), kèm thêm test.

### Changed
- **Sàn chiều cao trang trên màn hình ở chế độ giữ thiết kế (`.agents/skills/pdf-to-html-vi-layout/si_layout.md`):** Base CSS thêm biến `--page-min-height` (`800px`, trang `.page-landscape` `600px`) và quy tắc `@media screen { .pdf-page { min-height: var(--page-min-height); } }`, để trang gốc để trắng hoặc chỉ có vài dòng (trang mở chương, trang chuyển phần, mục lục ngắn) không còn co thành một dải mỏng khi xem HTML. Trang đầy nội dung vẫn tự giãn (`height: auto`); khối `@media print` giữ nguyên nên PDF xuất ra không đổi (đã in thử bằng Edge headless: cùng số tờ, cùng nội dung từng tờ; `min-height` nội tuyến Agent tự đặt vẫn được tôn trọng). Mục 2.2 yêu cầu giữ trang gốc để trắng thành một `<section class="pdf-page">` kèm dòng chú thích mờ *(Trang này để trống trong bản gốc.)*, không bỏ trang. Đối chiếu trên 445 trang bản dịch thật (16 tài liệu của Luka-Loop, 4 của skill-luka-loop): chỉ 2 trang thưa đổi chiều cao. Khớp hoàn toàn với Luka-Loop v1.1.88.

### Added
- **Test cho các nhánh lỗi của `chunk_ops` và `path_guards` (`tests/test_chunk_ops_validation.py`, `tests/test_path_guards.py`):** 51 test mới, chỉ cần thư viện chuẩn, kiểm tra `manifest.json`/`plan.json` hỏng, dấu trang Markdown sai, mảnh HTML lỗi khi lắp ghép, đường dẫn UNC/ADS/junction và dọn `work\` khi tệp bị khóa. Độ phủ `chunk_ops` từ 81% lên 97%, `path_guards` từ 81% lên 94%, toàn `tools/src` từ 89% lên 92%; so sánh đường dẫn trong test chịu được `TEMP` dạng tên ngắn 8.3 của máy chạy CI.

## [1.1.25] - 2026-12-14
Port chế độ dịch tài liệu dài bằng subagent từ Luka-Loop v1.1.85–v1.1.87 (có đổi mã `chunk_ops.py`, `extract_assets.py`, `pdf_fallback_tools.ps1`, `html_packager.ps1` và giữ nguyên bộ tách hình Egret cho PDF scan).

### Added
- **Chế độ dịch tài liệu dài bằng subagent ở skill giữ thiết kế (`> 35` trang, tối đa `25` trang/khúc — `.agents/skills/pdf-to-html-vi-layout/si_long_doc.md`, `SKILL.md`, `tools/src/chunk_ops.py`, `tools/src/extract_assets.py`, `tools/pdf_fallback_tools.ps1`, `tools/html_packager.ps1`):** với PDF dài trên 35 trang (tới 300 trang, kể cả PDF scan đã được Egret tách hình ở Bước 1), Agent chính chia tài liệu thành các khúc cân bằng tối đa 25 trang (`-Action PlanChunks`, mặc định `-MaxPages 25`) để mỗi subagent làm việc trong ngữ cảnh sạch hoàn toàn thay vì dồn toàn bộ vào một phiên dài. Pha Dịch chạy tuần tự từng khúc để nối thông `work\glossary.md` và gối đầu 1 trang ranh giới (kèm kiểm tra toàn vẹn `-Action CheckChunks` và chọn tối thiểu 10 trang mẫu tiêu biểu); Pha Dựng Layout chốt 1 bộ giao diện chung (`work\theme_head.html`) rồi chạy song song cuốn chiếu tối đa 3–4 subagent; Bước 4 (`-HeadPath` + `-PlanPath`) tự lắp ghép, chuyển `<style>` scoped lên `<head>`, kiểm đủ 100% số trang, chặn tụt trên 60% số từ rồi chạy Auto-QA, nhúng Base64 và xuất song song HTML + PDF.
- **Cập nhật tiến độ theo thời gian thực khi điều phối subagent (`si_long_doc.md`):** Agent chính xuất một dòng trạng thái ngắn bằng tiếng Việt ở mỗi mốc chuyển pha và chuyển khúc mà không dừng giữa chừng.

### Changed
- **Đồng bộ 3 bộ chuyển đổi môi trường (`.agents/adapters/antigravity.md`, `claude-code.md`, `opencode.md`) & `README.md`:** bổ sung hướng dẫn ánh xạ gọi subagent trong cùng workspace cho tài liệu trên 35 trang (Antigravity `invoke_subagent` `self`/`inherit`; Claude Code `Agent` kiểu `general-purpose`, cấm `fork`/`worktree`, không hạ model, không hỏi lại; OpenCode dùng subagent cùng workspace hoặc dự phòng 1 agent).
- **Thuật ngữ tiếng Anh mở ngoặc trong tài liệu giữ thiết kế (`.agents/skills/pdf-to-html-vi-layout/si_translation.md`, `si_layout.md`):** bổ sung chú giải tiếng Anh ngắn cho các khái niệm dễ hiểu nhầm (*cumulative glossary*, *de-hyphenate line-wrap breaks*, *cross-page split sentence*, *CSS multi-column layout*, *rotated 90° / broadside table*…), khớp hoàn toàn với Luka-Loop.

## [1.1.24] - 2026-12-12
Port từ Luka-Loop v1.1.84 (chỉ tài liệu skill, không đổi mã).

### Changed
- **Bảng in xoay ngang và độ rộng cột bảng ở chế độ giữ thiết kế (`.agents/skills/pdf-to-html-vi-layout/si_layout.md`, `SKILL.md`):** bảng mà bản gốc in xoay 90° trên trang dọc, hoặc bảng trên trang gốc khổ ngang, được dựng thẳng trên trang `.page-landscape` rộng `1300px`, cuộn ngang trên màn hình hẹp, và riêng các trang này in ra khổ A4 ngang. Mục 3.4 yêu cầu để trình duyệt tự chia độ rộng cột theo nội dung, không cắt giữa chữ trong ô bảng; Checklist kiểm cả hai. Đồng bộ thông số `si_layout.md` trong `SKILL.md` (`~295 dòng / ~37 KB`).

## [1.1.23] - 2026-12-11
### Changed
- **Dùng chung thẻ nối `<!-- LUKA-CONTINUE -->` với Luka-Loop (`.agents/skills/pdf-to-html-vi/SKILL.md`, `.agents/skills/pdf-to-html-vi-layout/SKILL.md`, `.agents/adapters/claude-code.md`, `.agents/adapters/opencode.md`):** tài liệu Max trước đây hướng dẫn agent dùng `<!-- MAX-LUKA-CONTINUE -->` khi ghi nối dần từng lô, khác tên nhưng cùng chức năng với thẻ của Luka-Loop, nên mỗi lần đồng bộ tài liệu từ Luka-Loop phải chừa riêng các dòng này. Nay dùng chung một tên. Auto-QA vẫn chặn cả hai tên nếu còn sót trong HTML thành phẩm (không đổi mã).
- **Câu phát hiện môi trường Antigravity trong hai `SKILL.md`** thêm tín hiệu `Artifact Directory Path` của Antigravity 2.0 (giữ `appDataDir` cho bản cũ), khớp với `AGENTS.md` và `.agents/adapters/antigravity.md`.

## [1.1.22] - 2026-12-11
Port từ Luka-Loop v1.1.83 (ghim MathJax và vá xuất PDF; có đổi mã `html_qa.py`, `pdf_export.py`).

### Security
- **Ghim MathJax đúng phiên bản `3.2.2` (`tools/src/html_qa.py`, `.agents/skills/pdf-to-html-vi/si_academic_html.md`, `.agents/skills/pdf-to-html-vi-layout/si_layout.md`, hai `SKILL.md`):** thẻ `<script>` mẫu trước đây trỏ tới `mathjax@3`, địa chỉ tự đi theo bản 3.x mới nhất; vì CSP tin cả thư mục MathJax, một bản 3.x bị chèn mã độc trong tương lai sẽ lọt vào mọi bản dịch đã giao. npm không cho đăng lại cùng số phiên bản với nội dung khác, nên thẻ mẫu nay dùng `mathjax@3.2.2` (bản 3.x cuối cùng, phát hành 2022; `mathjax@3` hiện trả về đúng tệp này nên hiển thị không đổi). Auto-QA chỉ chấp nhận `3.2.2` từ jsDelivr hoặc cdnjs, thông báo lỗi ghi sẵn thẻ đúng; test mới bảo đảm thẻ trong hai tệp SI khớp địa chỉ Auto-QA chấp nhận. Bản dịch đã giao không bị ảnh hưởng. Port từ skill-luka-loop (`cd43256`).

### Fixed
- **Xuất PDF không còn báo lỗi nhầm khi môi trường có biến `__COMPAT_LAYER` (`tools/src/pdf_export.py`):** khi tiến trình cha mang biến tương thích ứng dụng của Windows (gặp dạng `__COMPAT_LAYER=DetectorsAppHealth` trong một số ứng dụng desktop; PowerShell 7 truyền biến này xuống, Windows PowerShell 5.1 thì không), Edge tự khởi động lại và tiến trình được gọi thoát với mã 0 trước khi PDF được ghi, nên công cụ báo "Headless browser failed to export PDF (exit=0)" dù PDF xuất hiện ngay sau đó. Nay chỉ bản sao môi trường truyền cho Edge bỏ biến này; môi trường của máy và các lệnh khác giữ nguyên, các lớp an toàn khi in PDF (hồ sơ tạm, danh sách tên miền cho phép, CSP) không đổi. Bộ test PowerShell 7 chạy trong môi trường có biến này từ 14/17 lên 17/17.

## [1.1.21] - 2026-12-11
Port từ Luka-Loop v1.1.82 (chỉ tài liệu skill, không đổi mã).

### Changed
- **Danh sách ảnh bị cắt sai cần cắt lại ở cả hai skill (`.agents/skills/pdf-to-html-vi/SKILL.md`, `.agents/skills/pdf-to-html-vi-layout/SKILL.md`):** luật cắt lại ảnh bị cắt sai đã có sẵn; nay nêu rõ các trường hợp rõ ràng: thiếu một phần hình, mất nhãn trục (axis labels, tick labels), chú giải (legend) hay chữ trong hình, dính chữ ngoài hình (đoạn văn, chú thích hình). Bỏ trường hợp "gộp nhầm hai hình" vì các hình con thường thuộc cùng một hình, cắt tách ra dễ làm sai. Chỉ đổi câu chữ, không đổi luồng xử lý.

## [1.1.20] - 2026-12-11
Port từ Luka-Loop v1.1.81 (chỉ tài liệu skill, không đổi mã).

### Changed
- **Thuật ngữ web chuẩn trong chỉ dẫn của cả hai skill (`.agents/skills/pdf-to-html-vi-layout/si_layout.md`, `si_translation.md`, `SKILL.md`; `.agents/skills/pdf-to-html-vi/si_academic_html.md`, `SKILL.md`):** thay những từ dịch gượng hoặc sai nghĩa bằng thuật ngữ agent quen dùng trong ngành web: *Typography*, *sans-serif*, `font-weight` (thay cho "trọng số"), `badge`, *Base CSS*, *media query*, *Pre-flight Checklist*, "nhiễu (noise)" của bản scan (thay cho "tạp âm"), "thẻ trung gian (intermediate tags)", *reader shell*, *lightbox*, "khả năng truy cập (accessibility)", *semantic HTML*. Ba tệp `si_*.md` nay trùng hệt Luka-Loop; phần bộ tách hình Egret trong `SKILL.md` không đổi. Chỉ đổi câu chữ, không đổi luật.

## [1.1.19] - 2026-12-10
Port từ Luka-Loop v1.1.80 (chỉ tài liệu skill, không đổi mã).

### Changed
- **Chú giải tiếng Anh cho các từ tiếng Việt nhiều nghĩa trong chế độ giữ thiết kế (`.agents/skills/pdf-to-html-vi-layout/si_translation.md`, `.agents/skills/pdf-to-html-vi-layout/si_layout.md`):** thêm *(caption)* sau "chú thích ảnh/hình", *(node)* sau "ô" của sơ đồ (phân biệt với ô bảng và ô lưới `.col-grid`), *(horizontal band)* sau "dải", *(span all columns)* sau "vắt ngang toàn bộ bề rộng các cột" (phân biệt với đoạn văn vắt từ cột trái sang cột phải) và *(connector)* sau "đường nối". Chỉ đổi câu chữ, không đổi luật.

## [1.1.18] - 2026-12-09
Port từ Luka-Loop v1.1.79 (chỉ tài liệu skill, không đổi mã).

### Changed
- **Sơ đồ nhiều chữ lưu dưới dạng ảnh được dựng lại bằng HTML/CSS ở chế độ giữ thiết kế (`.agents/skills/pdf-to-html-vi-layout/si_translation.md`, `.agents/skills/pdf-to-html-vi-layout/si_layout.md`, `.agents/skills/pdf-to-html-vi-layout/SKILL.md`):** rà 5 phần của một báo cáo y khoa cho thấy các lưu đồ và chu trình được lưu trong PDF dưới dạng ảnh luôn bị giữ ảnh kèm khối "Nhãn trên hình (dịch)" dài, vì luật cũ xếp mọi hình `"raster"`/`"hybrid"` vào Nhóm B; trong khi sơ đồ cùng loại vẽ bằng nét vector lại được dựng lại đạt.
  - `si_translation.md`: chọn Nhóm A hay B theo nội dung hình, không theo `source`. Hình chủ yếu là chữ trong ô nối bằng mũi tên/đường kẻ/hình khối đơn giản (lưu đồ, cây quyết định, sơ đồ bậc, chu trình, sơ đồ tổ chức) gắn `[DIAGRAM-A]` kể cả khi là ảnh, dịch đủ chữ, ghi ô–mũi tên–nhãn nhánh theo thứ tự đọc, mở ảnh đã tách để đọc chữ nhỏ; chỉ giữ Nhóm B cho ảnh chụp, biểu đồ số liệu, hình giải phẫu/bản đồ hoặc hình nhiều biểu tượng minh họa.
  - `si_layout.md` Mục 4: thêm ngoại lệ cho luật `"raster"`/`"hybrid"` → Nhóm B và mục mới "Dựng sơ đồ Nhóm A" áp dụng cho mọi loại sơ đồ (lưu đồ, cây quyết định, sơ đồ tổ chức, làn song song, dòng thời gian, chu trình…): giữ lưới hàng–cột của bản gốc, chữ trong ô `0.8–0.85rem`; mọi đường nối phải là đường vẽ thật, cấm thay bằng chữ mô tả; nối thẳng giữa hai ô kề nhau dùng CSS, còn đường gấp khúc, quay lui, hợp/rẽ nhánh, chéo hoặc nối xa dùng một `<svg>` phủ vùng sơ đồ; nhãn trên đường nối giữ hình thức gốc; điểm đầu–điểm cuối của đường nối trung thành với bản gốc (chạm sát, chừa khoảng hay trỏ vào vùng như bản gốc) và độ dài co giãn theo bố cục HTML, không để đoạn mũi tên ngắn lơ lửng khi hàng lưới giãn ra. Bản dịch thử sau bước đầu cho thấy agent đã dựng đủ ô nhưng thay mọi mũi tên ngang/quay lui/hợp nhánh bằng dòng chữ mô tả và không dùng `<svg>` nào. Checklist điểm 4 kiểm tra không còn sơ đồ nhiều chữ bị giữ ảnh, số ô và số đường nối khớp bản gốc.
  - `si_layout.md` Mục 2.2: ngoại lệ nới rộng từng trang `.page-wide` (`--page-width: 960px`, trần `1000px`) chỉ cho trang mà nội dung chính là sơ đồ dựng lại cần thêm bề ngang; mọi trang khác bắt buộc giữ bề rộng chung của tài liệu. Bản in vẫn ép mọi trang về khổ A4 như cũ.
  - `si_translation.md`: khối `[DIAGRAM-A]` ghi vị trí hàng–cột từng ô và liệt kê đủ mọi đường nối `ô A → ô B`. Đồng bộ thông số dòng/KB của hai tệp SI trong `SKILL.md` (`12/12` `test_skill_contracts.py` PASS).

## [1.1.17] - 2026-12-09
Port từ Luka-Loop v1.1.78.

### Changed
- **Luật chia cột theo dải ở chế độ giữ thiết kế, kèm cổng Auto-QA (`.agents/skills/pdf-to-html-vi-layout/si_layout.md`, `.agents/skills/pdf-to-html-vi-layout/SKILL.md`, `tools/src/html_qa.py`, `tools/src/packager.py`):** rà 5 chương sách nhiều hình cho thấy agent tự đặt lớp lưới `.two-col` cho cả những dải chỉ có chữ, giữ hoặc dời chỗ ngắt cột của bản gốc nên tiếng Việt dài hơn làm một cột dài hẳn ra, cột kia bỏ trống (29 khối lưới chỉ có chữ, nặng nhất lệch ~20 dòng).
  - Mục 3.1 của `si_layout.md` viết lại: tách dải trước (hình/bảng/tiêu đề vắt ngang nằm ngoài khối cột); dải **chỉ có chữ** bắt buộc dùng một khối `.multi-column-flow`, không giữ chỗ ngắt cột gốc; dải có **hình/bảng nằm gọn trong một cột** dùng lớp lưới chuẩn mới `.col-grid` (thêm vào Global CSS và bộ CSS mẫu), đoạn văn vắt cột được cắt đúng chỗ bản gốc cắt, không dời về đầu câu/đầu mục; checklist điểm 2 và dòng mô tả Global CSS trong `SKILL.md` cập nhật theo.
  - Auto-QA dưới `-PreserveLayout` từ chối khối `.col-grid` mà không cột nào chứa hình hay bảng (`<img>`, `<svg>`, `<table>`, `<figure>`…), liệt kê các trang `pdf-page-N` cần viết lại thành cột liên tục (điểm 8 của cổng Auto-QA trong `SKILL.md`). Đo trên bản dịch lại chương 32 trang: kiểm tra chỉ đúng 13 dải chỉ có chữ bị dựng bằng lưới; bản thử 6 trang dựng đúng luật vẫn qua.

## [1.1.16] - 2026-12-09
Port từ Luka-Loop v1.1.77 (chỉ tài liệu skill, không đổi mã).

### Changed
- **Dựng bố cục bằng cách nhìn lại trang gốc thay vì dựa vào trí nhớ từ pha dịch ở chế độ giữ thiết kế (`.agents/skills/pdf-to-html-vi-layout/SKILL.md`, `.agents/skills/pdf-to-html-vi-layout/si_layout.md`):** với tài liệu dài, pha dựng bố cục từng dựng trang theo trí nhớ nên đổi số cột và mất màu bảng. Bước 2 nay ghi rõ quy tắc "không đọc lại tệp PDF lần 2" (kể cả trong các tệp adapter) chỉ áp dụng cho pha dịch, và ảnh trang đã render được giữ lại để Bước 3 mở xem lại; Bước 3 có mục mới "Độ dài tài liệu & nhìn lại trang gốc": xem các trang tiêu biểu trước khi viết Global CSS, và trước mỗi cụm trang mở xem song song `work\pages\page_<p>.png` của cụm đó (hoặc `RenderPages` với `-Scale` mặc định nếu chưa có) rồi đối chiếu từng trang (số cột, bảng/hình vắt ngang, màu nền/chữ/ô bảng, đường kẻ, vị trí), áp dụng cho mọi độ dài tài liệu. Checklist Mục 5 của `si_layout.md` thành 6 điểm: điểm 2 kiểm tra số cột của từng trang so với ảnh gốc (vùng 1 cột, bảng/hình vắt ngang không bị nhốt vào một cột), điểm 6 mới yêu cầu mỗi trang được dựng ngay sau khi xem lại ảnh trang gốc; đồng bộ thông số dòng/KB của `si_layout.md` trong `SKILL.md` (`12/12` `test_skill_contracts.py` PASS).

## [1.1.15] - 2026-12-08
Port từ Luka-Loop v1.1.75 – v1.1.76 (chỉ tài liệu skill, không đổi mã).

### Changed
- **Siết chuẩn độ rộng trang & lề ngang cho tài liệu 1 cột ở chế độ giữ thiết kế (`.agents/skills/pdf-to-html-vi-layout/si_layout.md`, `.agents/skills/pdf-to-html-vi-layout/SKILL.md`):** thay hướng dẫn độ rộng cũ ở Mục 2.2 bằng bảng chọn 3 bậc (`--page-width`, `--page-pad-x`, lề in `@page`) nhắm vùng chữ thực `640px–680px` cho tài liệu 1 cột tiêu chuẩn (`760px–780px`), tách biệt với 1 cột có sidebar/bảng rất rộng (`820px–860px`) và 2–3 cột/slide ngang (`920px–1000px`), kèm quy tắc không kéo cả tài liệu 1 cột lên `>= 840px` chỉ vì vài bảng ngắn; đổi CSS mẫu từ `--page-width: 900px` sang `780px` kèm `--page-pad-x: 52px`, `@page { margin: 12mm 16mm; }`, thêm bước rà độ rộng vào Checklist Mục 5 và đồng bộ thông số dòng/KB của `si_layout.md` trong `SKILL.md`.
- **Làm rõ dấu câu vắt trang `<!-- cont -->` thành cặp dấu ở ranh giới trang (`si_translation.md`, `si_layout.md`):** đặt `<!-- cont -->` ở cuối Trang `N` (sát ngay sau mảnh câu đầu, trước `[FN]`/`[FOOTER]`) và ở đầu Trang `N+1` (sát ngay trước phần câu còn lại, sau `[HEADER]`), chia câu tiếng Việt tại ranh giới cụm từ/mệnh đề tự nhiên thay vì "đánh dấu chính xác chỗ chia cắt" bên trong câu.

## [1.1.14] - 2026-12-06
### Added
- **Auto-QA chặn tag trung gian còn sót trong HTML thành phẩm (`tools/src/html_qa.py`, `.agents/skills/pdf-to-html-vi/SKILL.md`, `.agents/skills/pdf-to-html-vi-layout/SKILL.md`, `si_layout.md`; port từ Luka-Loop):** QA từ chối `<!-- cont -->`, `<!-- p:N -->`/`<!-- /p:N -->`, `<!-- MAX-LUKA-CONTINUE -->` và thẻ ngoặc vuông của chế độ giữ thiết kế (`[HEADER]`, `[FIG: ...]`, `[TBL-IMG: ...]`, `[CALLOUT]`, `[FN]`...) còn sót trong bản cuối, cả dạng comment lẫn dạng chữ hiển thị; bỏ qua `<pre>`/`<code>`/`<textarea>` và comment ghi chú thông thường; kèm unit test dương/âm.

## [1.1.13] - 2026-12-01
Port từ Luka-Loop v1.1.57 (chỉ tài liệu skill, không đổi mã).

### Changed
- **Chuẩn hóa bộ thẻ mở–đóng thống nhất cho tệp trung gian `work\translated.md` & lồng `[FIG-LABELS]` vào trong `[FIG]` (skill `pdf-to-html-vi-layout`):**
  - Mọi thẻ bọc nội dung trong `.agents/skills/pdf-to-html-vi-layout/si_translation.md` (`[HEADER]`, `[FOOTER]`, `[FIG: ...]`, `[FIG-LABELS]`, `[DIAGRAM-A]`, `[CALLOUT]`, `[FN]`) đều bắt buộc dùng cặp mở–đóng `[TAG] ... [/TAG]` (hỗ trợ cả 1 dòng lẫn nhiều dòng); chỉ 2 thẻ chèn vị trí không bọc văn bản (`[TBL-IMG: ...]` và `<!-- cont -->`) là thẻ đơn.
  - Quy định đặt `[FIG-LABELS] ... [/FIG-LABELS]` lồng bên trong `[FIG: ...] ... [/FIG]` (ngay sau chú thích, hoặc làm nội dung duy nhất khi ảnh không có chú thích gốc) để ánh xạ 1–1 sang `<figure><img><figcaption>...<span class="fig-labels">...</span></figcaption></figure>` ở Bước 3, kèm ví dụ cấu trúc đầy đủ trong Mục 4 của `si_translation.md`.
  - Đồng bộ quy tắc thẻ mở–đóng, danh sách chốt chặn rà sót thẻ thô và thông số kích thước `si_translation.md` (`~165 dòng / ~30 KB`) sang `.agents/skills/pdf-to-html-vi-layout/SKILL.md` và `.agents/skills/pdf-to-html-vi-layout/si_layout.md` (giữ nguyên phần mô tả đặc thù Egret của Max).

## [1.1.12] - 2026-12-01
Port hỗ trợ OpenCode từ Luka-Loop v1.1.55–v1.1.56 cùng tài liệu minh họa PDF scan (chỉ tài liệu, bộ chuyển đổi và demo phát triển; không đổi mã công cụ).

### Added
- **Hỗ trợ môi trường OpenCode (kiểm chứng trên OpenCode 2.4.3):**
  - Bổ sung bộ chuyển đổi riêng `.agents/adapters/opencode.md` (dùng neo nối dần `<!-- MAX-LUKA-CONTINUE -->` đồng bộ với `claude-code.md`, timeout `240000 ms` cho Bước 1 Egret / Bước 4 xuất PDF): xử lý đúng hai dạng tệp đính kèm theo năng lực model (có PDF input vs. dòng `Attached file:` kèm đường dẫn tuyệt đối + `Test-Path`), bắt tín hiệu `this model does not support pdf input` và ngưỡng cứng `20 MiB` (`Media exceeds 20971520 byte ingestion limit`) để chuyển sang `RenderPages`, ghi đủ hai ngưỡng cắt của `read` (2.000 dòng và 50 KiB) và cấm đọc `opencode.db`.
  - Cập nhật `AGENTS.md` (nhận diện OpenCode qua khối `<env>` để đọc `opencode.md` ngay lượt Bước 1), bổ sung mục *Dùng với OpenCode* & mô tả cấu trúc trong `README.md`, và ghi nhận trong `dev/DEVELOPMENT.md`.
- **Tài liệu minh họa PDF scan trong `demo/` & `README.md`:** bổ sung bộ mẫu scan mô phỏng `demo/Radon_Kit_Scan_Demo.pdf` (kèm script tạo lại `demo/build_scan_radon_kit_demo.py`), bản dịch HTML mẫu `demo/radon_test_kit_instructions_layout_vi.html`, ảnh minh họa `demo/demo-1.png` trên `README.md`, và loại trừ `demo/` khỏi gói `git archive` trong `.gitattributes`.

## [1.1.11] - 2026-11-30
Port từ Luka-Loop v1.1.54 (chỉ tài liệu skill & bộ chuyển đổi, không đổi mã).

### Added
- **Quy trình bảng thuật ngữ lũy tiến (`work\glossary.md`) cho tài liệu dài phải chia lô dịch (cả hai skill `pdf-to-html-vi` và `pdf-to-html-vi-layout`):**
  - **Cơ chế mô phỏng dịch giả con người theo từng lô:** kích hoạt tự động khi tài liệu phải chia lô (`> 10 trang` ở `pdf-to-html-vi`, `> 6 trang` ở `pdf-to-html-vi-layout`; áp dụng cho cả PDF chuẩn lẫn PDF scan dài; tài liệu ngắn dịch 1 lần thì bỏ qua). Lô 1 đọc lướt để khởi tạo `work\glossary.md` rồi bám sát dịch; từ Lô 2 trở đi luôn đọc lại bảng hiện có, ghi nối dần thuật ngữ mới phát sinh (không sửa đè mục cũ) rồi mới dịch, và tự dọn sạch cùng thư mục `work\` ở Bước 4.
  - **Tiêu chí chọn lọc tinh gọn trong `si_academic_html.md` và `si_translation.md` (Mục 3):** gồm *Quy tắc Vàng* tách thành 3 gạch đầu dòng rành mạch, 4 nhóm *Bắt buộc ghi*, 4 nhóm *Tuyệt đối không ghi* (kể cả thuật ngữ chỉ xuất hiện 1 lần đã được câu gốc giải thích ngay tại chỗ), định dạng 1 dòng tối giản `- <EN> → <VI dùng lại>` kèm nhãn thống nhất `[đã chú thích lần đầu]` (vế phải chỉ ghi dạng dùng lại sạch để tránh mở ngoặc lặp ở các lô sau) và ngân sách mềm (`15–35` mục cho Lô 1, `5–15` mục mới mỗi lô sau).
  - **Đồng bộ bộ chuyển đổi & thông số kích thước:** bổ sung `work\glossary.md` vào quy ước `"ghi nối dần"` trong `.agents/adapters/antigravity.md` và `.agents/adapters/claude-code.md`; cập nhật thông số kích thước `si_academic_html.md` (`~294 dòng / ~41 KB`) và `si_translation.md` (`~156 dòng / ~29 KB`) trong hai tệp `SKILL.md`.

## [1.1.10] - 2026-11-29
Port từ Luka-Loop v1.1.53 (chỉ tài liệu skill, không đổi mã).

### Fixed
- **Cải thiện thực chứng độ ổn định bố cục HTML & PDF trong `si_layout.md` (chế độ `pdf-to-html-vi-layout`):**
  - **Chặn vỡ bố cục nhiều cột / thẻ KPI / lề bên khi xuất PDF & chuẩn hóa khổ giấy A4:** bắt buộc mọi truy vấn responsive màn hình nhỏ phải viết `@media screen and (max-width: ...)` (cấm viết thiếu `screen and` khiến vùng in A4 `~703px` kích hoạt nhầm bố cục 1 cột di động) và đặt `@page { size: A4; margin: 10mm 12mm; }` trong Global CSS mẫu (khổ ngang vẫn đổi sang `size: A4 landscape;`).
  - **Chuẩn hóa công thức đánh số `.eq-row` / `.eq-main` / `.eq-num` & triệt tiêu thanh cuộn dọc thừa:** bổ sung bộ class công thức vào Global CSS mẫu (`overflow-x: auto; overflow-y: hidden; padding: 4px 0;` trên HTML, `.eq-main mjx-container { margin: 0 !important; }` và `overflow: visible !important;` trong `@media print`), đồng thời bắt buộc tách số hiệu `(1)`, `(4.3)` ra `<span class="eq-num">` thay vì nhồi `\qquad (1)` trong LaTeX — giúp số phương trình thẳng hàng sát mép phải trên HTML và xóa hoàn toàn thanh cuộn xám trên PDF.
  - **Chống gãy số trang ở thanh đầu/chân trang:** thêm `.running-header > :last-child, .page-footer > :last-child { flex-shrink: 0; white-space: nowrap; }` để nhãn `Trang X / Y` / `Slide X / Y` không bị bẻ thành 2 dòng.
- **Đồng bộ thông số kích thước `si_layout.md` trong `.agents/skills/pdf-to-html-vi-layout/SKILL.md`** (`~264 dòng / ~25 KB`).

## [1.1.9] - 2026-11-29
Port từ Luka-Loop v1.1.51 (chỉ tài liệu skill, không đổi mã).

### Changed
- **Mở rộng thang mức khẳng định, nhân quả, thống kê & đồng bộ ví dụ *few-shot* trong cả hai bộ SI dịch thuật (`si_academic_html.md`, `si_translation.md`):**
  - Mục 2.2 bổ sung đầy đủ các nhóm từ khoa học dễ dịch lệch bậc: rào đón yếu & tường thuật quan điểm tác giả khác (`appear/seem to`, `tend to`, `may not` ≠ `cannot`, `observe/find`, `is consistent with/supports`, tách `demonstrate` khỏi `prove`, `confirm/establish`, `hypothesize`, `argue/claim`); phân tách nhóm tương quan/đóng góp (`associated with`, `predict`, `contribute to`, `mediate/modulate`) với nhân quả trực tiếp (`cause/induce/lead to/drive`); tách `significant` (*có ý nghĩa thống kê*) khỏi `substantial/considerable` (*đáng kể*), `percentage points` (*điểm phần trăm*) khỏi `%`, bổ sung `negligible`/`marginal(ly)`/`comparable`; khóa biên logic (`no evidence of X` ≠ không có X, `necessary` ≠ `sufficient`, `if` ≠ `only if` ≠ `iff`, `at least/at most`) và cấm cả việc tự lược bỏ rào đón/phạm vi giới hạn.
  - Mục 2.1 đồng bộ toàn bộ 6 ví dụ *few-shot* cho nhất quán 100% với Mục 2.2 (sửa `significant` → `substantial` ở #1, giữ lực khẳng định `overcomes` ở #3, sửa `suggests` → *gợi ý* / `established` → *xác lập* / `correlation` → *mối tương quan* ở #4, chuẩn hóa #5/#6) và bổ sung ví dụ #7 minh họa kết quả thống kê, điểm phần trăm và phủ định bằng chứng (`no evidence`).
- **Chuẩn hóa độ chính xác quy đổi đơn vị & định dạng số liệu khoa học ở Mục 3 (`si_academic_html.md`, `si_translation.md`):**
  - Giải quyết mâu thuẫn giữa ví dụ quy đổi (`5 lbs → khoảng 2,3 kg`, `10 inches → 25,4 cm`) và quy tắc làm tròn: giữ số quy đổi gọn, chính xác (không làm tròn thô thành `2 kg`, không kéo dài đuôi thập phân thừa), giữ độ chi tiết tương đương khi số gốc có nhiều chữ số thập phân (`5,25 lbs → khoảng 2,38 kg`, `1,250 inches → 31,75 mm`), chỉ thêm *"khoảng"* khi có làm tròn và bỏ *"khoảng"* khi đúng tuyệt đối theo hệ số định nghĩa.
  - Thống nhất phạm vi dùng dấu `,` thập phân cho cả văn xuôi, bảng biểu (`<table>`) và nhãn sơ đồ Nhóm A, đồng thời quy ước đổi dấu phẩy phân cách trong khoảng tin cậy/cặp tọa độ thành dấu `;` (`95% CI [0.42, 0.89]` → `khoảng tin cậy 95% [0,42; 0,89]`).
- **Đồng bộ quy tắc cấm macro LaTeX và lệnh riêng của MathJax sang Pha 2 (`si_translation.md`):** bổ sung quy định không định nghĩa macro LaTeX (`\newcommand`, `\def`, `\let`, `\newenvironment`...), không dùng `\mmlToken`/`\bbox`/`\require` (đóng khung dùng `\boxed{...}`), và bọc tên lệnh LaTeX nhắc trong câu văn bằng backticks (`` `\url` ``) ngay từ bước tạo `work\translated.md` để tránh bị Auto-QA chặn lại ở Bước 4.
- **Giữ nhất quán thuật ngữ khi dịch súc tích cho cột bảng/hộp hẹp (`si_translation.md` Mục 4.4):** ưu tiên dùng ký hiệu/từ viết tắt đã định nghĩa trong bài (vd `RMSE`, `SD`, `CI`) hoặc lược từ nối thừa, tuyệt đối không đổi sang thuật ngữ khác làm lệch với thân bài và không cắt từ khóa bản chất của đại lượng (vd *trung bình* vs *trung vị*, *hiệu chỉnh* vs *thô*).
- **Làm rõ Ưu tiên #4 và chuẩn hóa văn phong thích ứng (*Adaptive Tone*) trong `si_academic_html.md`:** sửa Ưu tiên #4 thành *Bảo toàn cấu trúc & định dạng nhấn mạnh gốc* (giữ phân cấp mục, bảng, danh sách, đậm/nghiêng và bố cục phụ 2–3 cột khi an toàn; thân bài đa cột vẫn bắt buộc gộp về 1 cột theo Mục 4.2), đồng thời thay mục *Ưu tiên giọng chủ động (Có điều kiện)* ở Mục 2 bằng *Văn phong thích ứng* tách rõ tài liệu khoa học/kỹ thuật/y sinh (giữ giọng khách quan, câu bị động thực nghiệm khi đặt trọng tâm vào đối tượng nghiên cứu) và tài liệu xã hội/truyền thông/phổ thông (ưu tiên giọng chủ động sáng rõ).
- **Bỏ quy định chèn dấu `...` nhân tạo ở ngắt trang `<!-- cont -->` (`si_layout.md` Mục 3.2):** khi phần cuối câu ở đầu trang sau ngắn (và không kéo theo `[FN]` của trang sau) thì có thể kéo nốt sang cuối trang trước để câu trọn vẹn; nếu dài hơn hoặc cần giữ sát ranh giới trang gốc thì nối tiếp tự nhiên qua hai trang bằng `<p style="text-indent: 0;">` (giữ chữ thường), tuyệt đối không tự chèn `...` hai đầu gây nhầm là lược bớt nội dung hoặc lẫn ký hiệu toán học.
- **Làm rõ quy định cỡ chữ trong `si_academic_html.md` (Ưu tiên #3 & Mục 4.1):** tách rõ cỡ chữ thân bài mặc định `18px` với ngưỡng tối thiểu `14px` dành cho thành phần phụ (chú thích, ghi chú bảng, bảng nhiều cột), khớp quy định giữ nguyên `body { font-size: 18px }` và giữ `html` ở mức mặc định để tương thích `reader_shell.html`.

### Fixed
- **Sửa mâu thuẫn câu chữ về `<figcaption>` với dòng dịch nhãn ảnh (`fig-labels` / `[FIG-LABELS]`) trong `si_layout.md` và `si_academic_html.md`:** thống nhất điều kiện chỉ thêm `<figcaption>` khi bản gốc có chú thích hoặc khi ảnh có dòng dịch nhãn chữ trên hình, không tự bịa số hình hay chú thích.
- **Sửa lỗi gốc `rem` và phân tầng cỡ chữ trong `si_layout.md` (Mục 2.1 & 2.4):** đặt `html { font-size: 18px; }` (`body { font-size: 1rem; }`) và chuyển `@media print` sang `html { font-size: 10.5pt; }` để các thành phần dùng `rem` (`.running-header`, `.footnotes`, `.table-note`, `figcaption`, `table`, `pre`) hiển thị đúng ngưỡng `14,04px–16,2px` trên màn hình và không bị to hơn thân bài khi xuất PDF; thêm `font-size: 1em;` cho `pre code` chặn lỗi co chữ 2 lần; bổ sung phân tầng Mục 2.1 (`14px–16.5px` cho văn bản phụ đọc theo câu/đoạn, mở ngoại lệ `12px–13.5px` cho nhãn ngắn/sơ đồ Nhóm A/bảng quá dày, sàn tuyệt đối `12px`).

## [1.1.8] - 2026-11-29
### Fixed
Port từ Luka-Loop (chỉ tài liệu skill, không đổi mã).
- **Quy tắc font của chế độ giữ thiết kế tự mâu thuẫn với class `.cjk`:** `si_layout.md` Mục 2.1 cấm khai báo `font-family` nào ngoài `--font-sans`/`--font-mono`, nhưng bộ CSS bắt buộc ở Mục 2.4 lại có `.cjk` dùng font có chân (Noto Serif SC, Yu Mincho, SimSun). Nay:
  - Mục 2.1 ghi rõ ngoại lệ `.cjk` cho đoạn chữ Trung/Nhật/Hàn mà Inter không có, bọc trong `<span class="cjk" lang="zh|ja|ko">`;
  - `.cjk` ở cả hai skill dùng font không chân có sẵn trên Windows (Microsoft YaHei, Yu Gothic, Malgun Gothic), thêm `.cjk:lang(ja)` và `.cjk:lang(ko)` để chữ Nhật, chữ Hàn hiện đúng kiểu; mục tự kiểm 4 của `si_academic_html.md` nhắc ghi `lang`;
  - sơ đồ Nhóm A dựng lại bằng HTML dùng font `--font-sans` (trước đây ghi "font của `.pdf-page`", dễ hiểu nhầm thành font của PDF gốc).

## [1.1.7] - 2026-11-28
### Changed
- Hướng dẫn dịch (`si_academic_html.md`, `si_translation.md`):
  - **Giữ đúng mức khẳng định của bản gốc:** từ đồng nghĩa chỉ chọn trong cùng mức nghĩa (`understand` → *hiểu*, *nắm được*; không đẩy lên *thấu suốt*). Không đa dạng hóa thuật ngữ và các từ mang mức độ: mỗi từ gốc giữ một cách dịch trong cả tài liệu, kèm thang từ yếu đến mạnh (`may` → *có thể*, `suggest` → *gợi ý rằng*, `indicate` → *chỉ ra*, `show` → *cho thấy*, `demonstrate` → *chứng minh*) và các từ chỉ mức chênh lệch, tần suất, phạm vi. Không tự thêm từ nhấn (*rất*, *hoàn toàn*, *rõ ràng*, *đáng kể*).
  - **Quy đổi đơn vị:** số gốc đứng trước, số quy đổi trong ngoặc (`5 lbs (khoảng 2,3 kg)`, `77°F (25°C)`); số quy đổi không ghi chính xác hơn số gốc, làm tròn thì thêm "khoảng". Không quy đổi trong bảng, chỉ thêm một dòng chú thích quy đổi dưới bảng.
  - `si_academic_html.md`: mục xử lý mơ hồ 3 cấp độ chuyển lên ngay sau quy tắc ngôi xưng.
- Hai `SKILL.md`: cập nhật kích thước tệp SI (`si_academic_html.md` ~274 dòng / ~35 KB, `si_translation.md` ~141 dòng / ~22 KB).
- `README.md`: cập nhật dung lượng gói nén (khoảng 120 MB so với khoảng 30 MB của Luka-Loop) và chuyển mục Tuyên bố từ chối trách nhiệm lên trước Cấu trúc dự án.

## [1.1.6] - 2026-11-28
### Added
- Ghim nguồn trọng số của mô hình Egret: `dev\egret\export_onnx.py` chỉ xuất từ commit `77ede7cc…` của repo `docling-project/docling-layout-egret-medium` trên Hugging Face và từ chối nếu `model.safetensors` không có SHA-256 `e7fc5b9a…` (trước đây lấy bản mới nhất của `main`, nên xuất lại có thể ra mô hình khác mà không ai biết). Mô hình phát hành, exe và kết quả dịch không đổi.
- `dev\egret\verify_onnx_weights.py` (chỉ cần numpy + onnx): kiểm chứng tệp ONNX phát hành chứa đúng trọng số gốc đã ghim. Kết quả: 381 tensor trùng từng byte (67 ở dạng chuyển vị), 73 cặp Conv + BatchNorm gộp và 60 BatchNorm cố định của backbone khớp khi tính lại (sai lệch tối đa 1,6e-7); chỉ vắng các tensor dùng khi huấn luyện.
- Mô hình ONNX tái tạo được từng byte: `dev\egret\requirements-export.txt` ghim các phiên bản công cụ (torch 2.15.0+cpu, transformers 5.24.0, huggingface_hub 2.4.0, onnx 1.23.2, onnxscript 0.7.2, onnxruntime 1.32.0, numpy 2.5.5, Python 3.12.7); xuất lại bằng `export_onnx.py` từ trọng số đã ghim cho đúng tệp phát hành (SHA-256 `06da7202…`). Cách làm ghi trong `dev\DEVELOPMENT.md`.
- `THIRD_PARTY_LICENSES.md` mục 8 ghi commit, hash trọng số gốc và hash tệp ONNX, mô tả rõ phép gộp BatchNorm và các phần huấn luyện bị bỏ khi chuyển sang ONNX.

## [1.1.5] - 2026-11-28
### Changed
- `AGENTS.md`: dấu hiệu nhận diện Antigravity thêm nhãn `Artifact Directory Path` (`appDataDir` ghi rõ là của bản cũ).
- Hai `SKILL.md`: cập nhật kích thước các tệp SI cần đọc trọn 1 lần cho khớp tệp thật (`si_academic_html.md` ~269 dòng / ~33 KB, `si_translation.md` ~131 dòng / ~20 KB, `si_layout.md` ~249 dòng / ~23 KB).

Port từ Luka-Loop v1.1.34 và v1.1.47 (chỉ tài liệu skill, không đổi mã).
- **Chế độ giữ thiết kế không bắt chước font của bản gốc** (`si_layout.md` Mục 2.1): kể cả khi PDF gốc dùng font có chân, chữ thư pháp hay font trang trí, mọi văn bản trong `work\draft.html` vẫn dùng `--font-sans` (Inter); không khai báo `font-family` nào khác ngoài `--font-sans` và `--font-mono`.
- **Hai skill dịch thống nhất cách dịch nhãn chữ trên ảnh giữ dạng PNG (Nhóm B):** trước đây chỉ sơ đồ dựng lại bằng HTML/CSS (Nhóm A) được dặn dịch nhãn, nên với ảnh PNG agent lúc bỏ qua nhãn, lúc dịch, lúc đặt chữ dịch đè lên ảnh (xô lệch). Nay cả hai skill:
  - cấm đặt chữ dịch chồng lên ảnh, ảnh giữ nguyên;
  - ghi các cặp nhãn **gốc → dịch** in nghiêng trong `<span class="fig-labels">` ở cuối `<figcaption>`, ngay sau chú thích; hình không có chú thích thì `<figcaption>` chỉ chứa dòng nhãn, ngay dưới ảnh;
  - không dịch số, đơn vị, ký hiệu, chữ đánh dấu hình con, tên riêng, chữ đã là tiếng Việt; không còn nhãn cần dịch thì không thêm dòng;
  - `pdf-to-html-vi`: `si_academic_html.md` Mục 4.3 ý 5, CSS `.fig-labels`, mục tự kiểm 2;
  - `pdf-to-html-vi-layout`: tag mới `[FIG-LABELS]` trong `work\translated.md` (`si_translation.md`), quy tắc dựng và CSS trong `si_layout.md`, danh sách tag trong `SKILL.md`.

## [1.1.4] - 2026-11-27
### Security
Port từ Luka-Loop v1.1.43 (mã đóng gói/QA của Max trước đó giống hệt Luka v1.1.42).
- Khóa cứng đuôi tệp đầu ra (`tools/src/output_paths.py`: `prepare_sanitized_output_path`, `assert_expected_output_extension`): `-OutHtmlPath` (và `-HtmlPath` khi ghi tại chỗ) bắt buộc có đuôi `.html`, `-OutPdfPath` bắt buộc có đuôi `.pdf` (không phân biệt hoa/thường; từ chối tên chỉ có đuôi, dấu chấm cuối hay ký tự lạ trong đuôi trước khi làm sạch tên). Chặn việc lợi dụng lệnh đóng gói đã được cấp quyền sẵn để ghi tệp thực thi (`.bat`, `.cmd`, `.ps1`, `.hta`, `.exe`...).
- Trần an toàn cho PDF quá lớn: `extract_images` (`tools/src/figure_detector/extract.py`, cả Egret lẫn heuristic) và `render_pages` (`tools/src/image_ops.py`) từ chối PDF quá `MAX_PDF_PAGES = 300` trang ngay khi mở tài liệu (trước khi chạy mô hình trên trang nào hay tạo thư mục), và dừng khi vượt `MAX_EXTRACTED_FIGURES = 1000` hình (dọn sạch ảnh PNG dở dang). Gọi từ Python có thể truyền `max_pages=0` / `max_figures=0` để bỏ giới hạn. Kết quả tách hình không đổi. Hai `SKILL.md` và `README.md` ghi rõ giới hạn và dặn agent dừng, hướng dẫn người dùng tách PDF.
- Gia cố kiểm tra LaTeX trong `tools/src/html_qa.py`:
  - đọc đối số `\href`, `\url`, `\style` theo ngoặc nhọn cân bằng `{...}`, coi `%` trong đối số là ký tự thường như MathJax (URL mã hóa phần trăm `a%20b` hợp lệ), và bắt buộc có đối số `{...}` ngay sau lệnh;
  - **cấm mọi định nghĩa macro LaTeX** (`\def`, `\edef`, `\gdef`, `\xdef`, `\newcommand`, `\renewcommand`, `\providecommand`, `\DeclareRobustCommand`, `\newenvironment`, `\renewenvironment`, `\let`, `\futurelet`, `\DeclarePairedDelimiter`/`X`/`XPP`) cùng các lệnh riêng của MathJax `\mmlToken`, `\bbox` (đóng khung dùng `\boxed{...}`) và `\require`, vì macro cho phép giấu đích liên kết khỏi bộ kiểm tra; bản dịch từ PDF không cần macro (thêm dòng dặn vào `si_academic_html.md` và `si_layout.md`);
  - coi `U+FEFF` là khoảng trắng như MathJax, và quét lại toàn bộ chữ của trang nối liền để bắt lệnh bị tách qua `<wbr>`, comment HTML hay thẻ lạc (`\hr<wbr>ef{...}`);
  - nhắc tên lệnh LaTeX trong câu văn (vd `\url`) phải đặt trong `<code>`.
- Lớp chặn lúc hiển thị cho liên kết trong công thức (`tools/src/mathjax_guard.py`): khi trang có MathJax, `embed_images_and_package` tự chèn ngay trước thẻ MathJax (cả chế độ thường lẫn `-PreserveLayout`) một script cấu hình cố định dùng `renderActions` của MathJax để gỡ mọi `href` không phải `http(s):`/`mailto:`/`#` sau khi công thức được dựng, ở cả trang HTML lẫn bản PDF. Auto-QA cho phép đúng script này (CSP tự thêm mã băm SHA-256) và khi đóng gói bắt buộc nó đứng trước thẻ MathJax. Không dùng `ui/safe` của MathJax vì nó để lọt `search-ms:`/`ms-settings:` (có dấu gạch ngang) và mặc định cho phép `file:`.

## [1.1.3] - 2026-11-25
### Changed
- Bộ chuyển đổi Antigravity (`.agents\adapters\antigravity.md`): cập nhật bộ công cụ chính sang `read_file` / `write_file` (ưu tiên `Append: true` khi ghi nối dần) / `edit_file` / `run_command` (giữ chú thích tương thích ngược `view_file` / `write_to_file` / `replace_file_content`), khớp giới hạn đọc `800` dòng / `45 KB` (`46.080` bytes), chỉnh lại ghi chú về `StartLine`/`EndLine` ở lần mở đầu, bổ sung mục đọc PDF trực tiếp từ đĩa (Trường hợp 2), gợi ý `Artifact Directory Path`, xử lý lỗi sandbox/quyền truy cập ngoài workspace và quy tắc không tạo Artifact / `scratch\` khi dịch.
- `AGENTS.md` và hai `SKILL.md`: bổ sung nhãn `App Data Directory` cùng `appDataDir` trong dấu hiệu nhận diện Antigravity và nhắc đọc `antigravity.md` cùng lượt mở `SKILL.md` (trước khi chạy lệnh Bước 1).

## [1.1.2] - 2026-11-22
### Changed
- Auto-QA (`html_qa.py`): tách hàm kiểm tra thẻ mở `_process_start_tag` (212 dòng, 108 nhánh) thành các hàm nhỏ theo việc: cấu trúc, `<script>`, `<img>`, `<table>`, thuộc tính, và từng nhóm đường dẫn (`<a>`, `<link>`, `<img>`, `<script>`, còn lại). Mã lấy từ Luka-Loop (bản 1.1.22), nơi `html_qa.py` trước khi tách giống hệt bản ở đây. Không đổi quy tắc nào: bản cũ và bản mới cho trạng thái và kết luận giống hệt nhau trên HTML trong repo và 30.000 tài liệu sinh ngẫu nhiên.

## [1.1.1] - 2026-11-22
### Fixed
- Chọn chế độ giữ thiết kế: `AGENTS.md` và hai `SKILL.md` nhận diện theo quy tắc ("giữ/giữ nguyên/bảo toàn" + "định dạng/format/bố cục/layout/thiết kế/trình bày") kèm ví dụ, thay cho danh sách 5 cụm từ cố định. Trước đây câu "Giữ định dạng" bị chuyển sang skill mặc định (bản một cột). Thêm ví dụ các yêu cầu về nội dung ("dịch sát nghĩa", "giữ hình ảnh/bảng biểu") không được nhầm thành chế độ giữ thiết kế.

## [1.1.0] - 2026-11-22
### Changed
- `caption`, `placement` và `context` trong `manifest.json` giờ lấy theo cách của Docling, không còn dùng quy tắc cũ (regex `Figure N`, `find_tables` của PyMuPDF, quy tắc thẳng hàng). Mọi vùng Egret tìm thấy đi qua hậu xử lý bố cục và thứ tự đọc của Docling (port trong `tools\src\figure_detector\docling_layout.py`). Chú thích là vùng `Caption` liền kề hình trong thứ tự đọc. Ảnh là `table_cell` khi không có chú thích và nằm ≥ 80% trong vùng bảng. Kiểm chứng bằng chính Docling: kết quả trùng hoàn toàn trên 943 trang DocLayNet test.
- Trên DocLayNet test: `placement` hết 4 lỗi gán nhầm `table_cell`; nhận thêm chú thích kiểu `FIG. 3:` mà cách cũ bỏ sót. Đổi lại, như Docling, mỗi chú thích chỉ thuộc về **một** ảnh: hình nhiều panel tách thành nhiều ảnh thì chỉ một ảnh mang `caption`, các ảnh còn lại `caption: null`. Hai `SKILL.md` hướng dẫn agent nhìn ảnh để đặt các panel chung một `<figure>`. Tổng cộng trên 352 hình, số chú thích đúng là 333 (cách cũ 337). Có 2 chú thích bị gán sai do thứ tự đọc và do Egret nhận nhầm một dòng công thức là chú thích; đây là hành vi của Docling, không vá riêng.
- `context` của ảnh trong ô bảng tách các ô cùng hàng bằng ` | `.

### Added
- `dev\egret\verify_docling_port.py`: chạy Docling gốc (`docling-slim`) và bản port trên cùng đầu ra của Egret, báo trang nào khác nhau.
- `licenses\docling-core-MIT.txt` và mục 10 trong `THIRD_PARTY_LICENSES.md` cho phần port từ `docling-core`.

## [1.0.4] - 2026-11-22
### Changed
- Skill giữ bố cục: quy tắc thứ tự hình viết tổng quát hơn. Agent xếp hình đúng thứ tự như bản gốc (không chỉ theo cột), xác định vị trí bằng `page` + `box` trong `manifest.json` và quan sát trang gốc, đối chiếu nhãn/số in trên hình nếu có; chỉ cần biết số `Y` trong tên tệp `fig_pX_Y` không phải căn cứ thứ tự (`X` là số trang vật lý trong tệp PDF).

## [1.0.3] - 2026-11-22
### Fixed
- Skill giữ bố cục (`si_layout.md`, `si_translation.md`): agent phải giữ đúng thứ tự trên–dưới của hình trong từng cột theo `y0` và đối chiếu nhãn/số in trên hình (①, ②…), không suy thứ tự từ tên tệp `fig_pX_Y` (số chạy so le giữa các cột). Trước đây hai hình bước 6 và 7 ở cột phải có thể bị đảo chỗ.

## [1.0.2] - 2026-11-22
### Changed
- Ảnh hình được cắt sát đúng khung mà mô hình Egret tìm ra, không còn thêm lề 4 pt mỗi cạnh, đúng như cách Docling cắt ảnh. Trên DocLayNet test, ảnh lẹm ít chữ thân bài hơn mà không làm mất nội dung hình nào.
- Claude Code: PDF tới 10 trang được đọc bằng một lệnh `Read` không kèm tham số `pages`. Trước đây agent đôi khi tự thêm `pages: "1-5"`, gặp lỗi `pdftoppm is not installed` rồi phải render trang thành ảnh, mất lớp chữ chính xác của PDF.
- Hai `SKILL.md` mô tả đúng cách tách ảnh hiện tại: cắt sát khung, và hình nhiều panel có thể ra thành nhiều ảnh cùng một `caption`, cần đặt chung một chú thích (thay cho mô tả cũ "nới lề 4 pt", "gộp cụm hình theo chú thích" của bộ tách ảnh trước).

## [1.0.1] - 2026-11-22
### Fixed
- Lệnh ngay cho Claude dùng `RenderPages` để đọc các file PDF trên 10 trang (tránh việc tự tìm cách cài đặt các công cụ khác để xử lý);

## [1.0.0] - 2026-11-22
Bản phát hành đầu tiên của **Max Luka Loop** (`max-luka-loop`), dựng lại từ mã nguồn [Luka-Loop](https://github.com/kiencang/Luka-Loop) v1.1.17 (cùng tác giả). Lịch sử thay đổi trước đó xem tại dự án gốc.

### Added
- Tách ảnh bằng mô hình bố cục **Egret Medium** (docling-layout-egret-medium, Apache-2.0) chạy qua ONNX trên CPU. Mô hình chỉ thay khâu tìm khung hình (Pha 2–5); khung được hậu xử lý đúng như `LayoutPostprocessor` của Docling (ngưỡng theo nhãn, bỏ hình phủ > 90% trang, gom khung chồng nhau, bảng thắng hình trùng khung). PyMuPDF vẫn render trang, đọc chữ để ghép chú thích và cắt PNG, nên `manifest.json` giữ nguyên định dạng (thêm trường `"detector": "egret"`). Trên DocLayNet test (943 trang khoa học): 11 trang có lỗi nặng, so với 44 của bộ quy tắc cũ. Điểm mạnh chính: cắt được hình trên trang scan, nơi bộ tìm hình cũ chỉ báo `scanned_pages` để agent cắt tay; trang đã cắt được hình không còn nằm trong `scanned_pages`.
- Mô hình ONNX chỉ dùng float32 (position embedding của encoder được xuất thành hằng), nên chạy được trên cả các bản onnxruntime thiếu `Sin`/`Cos` cho float64 (vd 1.26).
- `dev\egret\export_onnx.py` (xuất ONNX và đối chiếu với PyTorch), `dev\egret\compare_detectors.py` (so sánh với bộ quy tắc cũ, kèm trang ảnh cắt cạnh nhau), `tests\test_egret_detector.py`.

### Changed
- `extract_pdf_assets.ps1` / `extract_assets.exe --mode extract` **chỉ dùng Egret**, không có tham số chọn bộ tìm hình và không có đường lùi: thiếu mô hình, onnxruntime hỏng hoặc mô hình lỗi khi chạy thì dừng ngay với `ERROR: …` (exit code 1) và không ghi ảnh hay manifest nào. Bộ quy tắc hình học cũ chỉ còn gọi được từ mã Python (`extract_images(detector="heuristic")`) cho test hồi quy và công cụ đánh giá trong `dev\`.
- Hai `SKILL.md`: `scanned_pages` nay chỉ là thông tin (trang scan không tìm thấy hình, thường chỉ có chữ), không còn là tín hiệu chạy fallback. Agent chỉ dùng `RenderPages` + `CropFromJson` khi tự thấy, lúc đối chiếu trang PDF với ảnh đã tách, một hình Nhóm B bị tách sót hoặc cắt sai. Khi bước tách ảnh báo `ERROR`, agent báo lỗi cho người dùng thay vì tự cắt hình thay thế.
- Đổi thương hiệu sang **Max Luka Loop**: gói phát hành `max-luka-loop-win-x64.zip`, thư mục `max-luka-loop`; thuộc tính CSP `data-max-luka-csp`, dấu ghi nối `<!-- MAX-LUKA-CONTINUE -->`, khóa `localStorage` `max-luka-loop-theme` / `max-luka-loop-max-width` (thiết lập giao diện đọc đã lưu của bản cũ không được mang sang), tiền tố thư mục tạm `max_luka_*`, biến môi trường `MAX_LUKA_UPDATE_GOLDEN`.
- `build_extractor.ps1` đóng gói thêm onnxruntime, numpy và `tools\models\egret_medium.onnx` (vào `_internal\models\`), có `-RequireEgretModel` để CI/phát hành dừng khi thiếu mô hình; gói `extract_assets` tăng từ ~61 MB lên ~217 MB. `requirements-build.txt` ghim thêm `onnxruntime==1.32.0`, `numpy==2.5.5` và ghim cả các gói phụ thuộc gián tiếp (`pyinstaller-hooks-contrib`, `altgraph`, `pefile`, `pywin32-ctypes`, `packaging`, `setuptools`, `flatbuffers`, `protobuf`) để cùng một mã nguồn luôn build ra cùng một gói.
- CI và phát hành: mô hình ONNX lấy từ release `model-egret-medium-v1` qua `dev\egret\fetch_model.ps1` (kiểm tra SHA-256); gói phát hành đổi tên thành `max-luka-loop-win-x64.zip` và được kiểm tra có chứa mô hình.
- `THIRD_PARTY_LICENSES.md` và `licenses\` bổ sung giấy phép ONNX Runtime (MIT), NumPy/OpenBLAS (BSD-3-Clause), mô hình Egret (Apache-2.0, kèm mô tả thay đổi khi chuyển sang ONNX) và thuật toán hậu xử lý bố cục port từ Docling (MIT, `licenses\docling-MIT.txt`).
