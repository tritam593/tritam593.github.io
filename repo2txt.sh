
#!/bin/bash

# Lấy thư mục project từ đối số thứ nhất.
# Nếu không có đối số, sử dụng thư mục hiện tại.
PROJECT_DIR="${1:-.}"

# Kiểm tra thư mục project có tồn tại hay không.
if [ ! -d "$PROJECT_DIR" ]; then
    echo "❌ Thư mục project không tồn tại: $PROJECT_DIR"
    exit 1
fi

# Chuyển thành đường dẫn tuyệt đối.
# PROJECT_DIR="$(cd "$PROJECT_DIR" && pwd)"

OUTPUT_FILE="project_code.txt"
IGNORE_PATTERN="node_modules|.git|dist|__pycache__|.vscode|.idea"

echo "=================================================="
echo " ĐANG QUÉT CÁC ĐỊNH DẠNG FILE TRONG PROJECT..."
echo " Project: $PROJECT_DIR"
echo "=================================================="

# 1. Tìm tất cả extension trong project.
mapfile -t EXTENSIONS < <(
    find "$PROJECT_DIR" -type f \
        -not -path '*/.*' \
        -not -path '*/node_modules/*' \
        -not -path '*/dist/*' \
        | grep -E '\.[^./]+$' \
        | awk -F. '{print $NF}' \
        | sort -u
)

if [ ${#EXTENSIONS[@]} -eq 0 ]; then
    echo "❌ Không tìm thấy file hợp lệ nào trong project!"
    exit 1
fi

# 2. Hiển thị danh sách extension.
echo "Tìm thấy các định dạng file sau. Hãy chọn định dạng bạn muốn gom:"

for i in "${!EXTENSIONS[@]}"; do
    printf "  [%2d] .%-10s\n" "$((i+1))" "${EXTENSIONS[$i]}"
done

echo "  [ A] Chọn TẤT CẢ các định dạng trên"
echo "=================================================="

# 3. Nhận lựa chọn từ người dùng.
read -p "Nhập số thứ tự (ví dụ: 4 6) hoặc chữ 'A': " USER_CHOICE

SELECTED_EXTS=()

case "$USER_CHOICE" in
    [Aa])
        SELECTED_EXTS=("${EXTENSIONS[@]}")
        ;;
    *)
        read -ra CHOICES <<< "$USER_CHOICE"

        for choice in "${CHOICES[@]}"; do
            if [[ "$choice" =~ ^[0-9]+$ ]] &&
               [ "$choice" -ge 1 ] &&
               [ "$choice" -le "${#EXTENSIONS[@]}" ]; then

                SELECTED_EXTS+=("${EXTENSIONS[$((choice-1))]}")
            else
                echo "⚠️ Lựa chọn '$choice' không hợp lệ và sẽ bị bỏ qua."
            fi
        done
        ;;
esac

if [ ${#SELECTED_EXTS[@]} -eq 0 ]; then
    echo "❌ Bạn chưa chọn định dạng file hợp lệ nào. Huỷ bỏ tiến trình."
    exit 1
fi

# Loại bỏ extension bị trùng nếu người dùng chọn nhiều lần.
mapfile -t SELECTED_EXTS < <(
    printf '%s\n' "${SELECTED_EXTS[@]}" | sort -u
)

echo -n "👉 Định dạng đã chọn: "
for ext in "${SELECTED_EXTS[@]}"; do
    echo -n ".$ext "
done
echo -e "\n"

# 4. Tạo arguments cho find.
FIND_EXT_ARGS=()

for ext in "${SELECTED_EXTS[@]}"; do
    if [ ${#FIND_EXT_ARGS[@]} -gt 0 ]; then
        FIND_EXT_ARGS+=(-o)
    fi

    FIND_EXT_ARGS+=(-name "*.$ext")
done

# Xác định file output.
# File kết quả được lưu tại thư mục chạy script.
SCRIPT_DIR="$(pwd)"
OUTPUT_PATH="$SCRIPT_DIR/$OUTPUT_FILE"

# 5. Tạo sơ đồ cây thư mục.
echo "⏳ Bước 1: Đang tạo sơ đồ cây thư mục..."

if ! command -v tree &> /dev/null; then
    echo "⚠️ Lệnh 'tree' chưa được cài đặt."
    > "$OUTPUT_PATH"
else
    TREE_PATTERN=""

    for ext in "${SELECTED_EXTS[@]}"; do
        if [ -z "$TREE_PATTERN" ]; then
            TREE_PATTERN="*.$ext"
        else
            TREE_PATTERN="$TREE_PATTERN|*.$ext"
        fi
    done

    tree "$PROJECT_DIR" \
        -I "$IGNORE_PATTERN" \
        -P "$TREE_PATTERN" \
        --prune > "$OUTPUT_PATH"
fi

# 6. Thêm thanh phân cách.
echo "⏳ Bước 2: Thêm thanh phân cách..."

echo -e "\n\n==================== NỘI DUNG CHI TIẾT ====================\n\n" \
    >> "$OUTPUT_PATH"

# 7. Gom nội dung các file.
echo "⏳ Bước 3: Đang đọc và nối nội dung file..."

find "$PROJECT_DIR" -type f \
    -not -path '*/.*' \
    -not -path '*/node_modules/*' \
    -not -path '*/dist/*' \
    \( "${FIND_EXT_ARGS[@]}" \) \
    -exec sh -c '
        for f do
            echo "--- FILE: $f ---"
            cat "$f"
            printf "\n\n"
        done
    ' _ {} + >> "$OUTPUT_PATH"

echo "=================================================="
echo "✅ HOÀN THÀNH THÀNH CÔNG!"
echo "📁 Project: $PROJECT_DIR"
echo "📁 Kết quả: $OUTPUT_PATH"
echo "=================================================="