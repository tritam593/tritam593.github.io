# Personal Academic Website — Python edition

Website tĩnh gọn nhẹ, build bằng Python. Không cần Node.js, npm, Astro hay database.

## Yêu cầu

- Python 3.10+
- Chỉ một thư viện Python: `Markdown`

```bash
python -m pip install -r requirements.txt
python build.py
python -m http.server 8000 --directory dist
```

Mở http://localhost:8000 để xem website.

## Thêm bài blog

Tạo một file `.md` trong `content/blog/`, ví dụ `my-new-paper.md`:

```yaml
---
title: "My New Article"
date: 2026-12-01
description: "A short summary."
tags: [Machine Learning, Research]
---
```

Viết nội dung Markdown bên dưới front matter rồi chạy `python build.py`.

Builder tự động:
- Phát hiện mọi file Markdown trong `content/blog/`.
- Tạo trang HTML riêng cho từng bài.
- Thêm link bài viết vào trang Blog và Home.
- Tạo `search-index.json` để tìm kiếm.
- Sinh RSS `feed.xml` và `sitemap.xml`.

Không cần tự thêm link hoặc duy trì danh sách bài viết.

Đặt `draft: true` để ẩn bài nháp khỏi bản build public. Dùng `python build.py --include-drafts` để preview draft.

## Cá nhân hóa

Sửa `config.py` để thay tên, chức danh, email, GitHub, Google Scholar, LinkedIn, URL website và đường dẫn CV. Đặt CV PDF ở `static/cv.pdf`.

## Deploy GitHub Pages

1. Tạo repository tên `YOUR_USERNAME.github.io`.
2. Sửa `SITE["url"]` trong `config.py` thành `https://YOUR_USERNAME.github.io`.
3. Push project lên branch `main`.
4. Trong Settings → Pages, chọn **GitHub Actions**.
5. Workflow `.github/workflows/deploy.yml` tự cài Python, build `dist/` và deploy.

## Ghi chú

GitHub Pages chỉ host static files; Python chạy lúc build, không chạy trên máy người truy cập. Tìm kiếm chạy trên browser từ search index đã sinh tự động.

KaTeX được tải từ CDN để render công thức. Code block được định dạng bằng CSS, không cần cài thêm syntax-highlighting package.
