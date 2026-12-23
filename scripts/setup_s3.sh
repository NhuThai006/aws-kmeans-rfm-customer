#!/usr/bin/env bash
set -euo pipefail

# ==============================================================================
# Script thiết lập hạ tầng Amazon S3 cho đồ án:
# "Customer Clustering (RFM + K-means) and a Segmentation Dashboard"
# Môi trường: AWS Learner Lab (KHÔNG tạo IAM User/Role mới)
# ==============================================================================

# --- Cấu hình thông số (dễ dàng chỉnh sửa khi cần) ---
BUCKET_NAME="rfm-clustering-hk1-2026-24110117"   # Lưu ý: S3 không cho phép ký tự '<' hoặc '>'
AWS_REGION="us-east-1"                           # Có thể đổi sang "us-west-2" nếu cần
PROJECT_TAG="Customer-Clustering-RFM"
OWNER_TAG="THAINGOCTAMNHU"

# Xác định đường dẫn gốc của project để chạy đúng dù gọi từ thư mục nào
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
RAW_FILE="${PROJECT_ROOT}/data/raw/online_retail_raw.csv"

echo "============================================================"
echo "1. Kiểm tra thông tin xác thực AWS Learner Lab (STS)..."
echo "============================================================"
aws sts get-caller-identity --region "${AWS_REGION}"

echo ""
echo "============================================================"
echo "2. Tạo S3 Bucket: s3://${BUCKET_NAME} (Region: ${AWS_REGION})"
echo "============================================================"
if aws s3api head-bucket --bucket "${BUCKET_NAME}" 2>/dev/null; then
    echo "[INFO] Bucket '${BUCKET_NAME}' đã tồn tại."
else
    if [ "${AWS_REGION}" = "us-east-1" ]; then
        aws s3api create-bucket \
            --bucket "${BUCKET_NAME}" \
            --region "${AWS_REGION}"
    else
        aws s3api create-bucket \
            --bucket "${BUCKET_NAME}" \
            --region "${AWS_REGION}" \
            --create-bucket-configuration LocationConstraint="${AWS_REGION}"
    fi
    echo "[OK] Đã tạo bucket '${BUCKET_NAME}'."
fi

echo ""
echo "============================================================"
echo "3. Gắn Tags bắt buộc cho Bucket..."
echo "   - Project=${PROJECT_TAG}"
echo "   - Owner=${OWNER_TAG}"
echo "============================================================"
aws s3api put-bucket-tagging \
    --bucket "${BUCKET_NAME}" \
    --tagging "TagSet=[{Key=Project,Value=${PROJECT_TAG}},{Key=Owner,Value=${OWNER_TAG}}]"
echo "[OK] Đã gắn tag thành công."

echo ""
echo "============================================================"
echo "4. Áp dụng bảo mật S3 (Block Public Access, SSE-S3, TLS, Lifecycle)..."
echo "============================================================"
bash "${SCRIPT_DIR}/secure_s3.sh" "${BUCKET_NAME}" "${AWS_REGION}"

echo ""
echo "============================================================"
echo "5. Tạo 4 prefix thư mục trên S3..."
echo "============================================================"
PREFIXES=("raw/" "athena-results/" "rfm-features/" "model-output/")
for PREFIX in "${PREFIXES[@]}"; do
    aws s3api put-object \
        --bucket "${BUCKET_NAME}" \
        --key "${PREFIX}" \
        --region "${AWS_REGION}" > /dev/null
    echo "[OK] Đã tạo prefix: s3://${BUCKET_NAME}/${PREFIX}"
done

echo ""
echo "============================================================"
echo "6. Upload dữ liệu gốc lên s3://${BUCKET_NAME}/raw/..."
echo "============================================================"
if [ ! -f "${RAW_FILE}" ]; then
    echo "[ERROR] Không tìm thấy file dữ liệu tại: ${RAW_FILE}"
    exit 1
fi

aws s3 cp "${RAW_FILE}" "s3://${BUCKET_NAME}/raw/online_retail_raw.csv" --region "${AWS_REGION}"

echo ""
echo "============================================================"
echo "7. Kiểm tra danh sách đối tượng trên S3 Bucket..."
echo "============================================================"
aws s3 ls "s3://${BUCKET_NAME}/" --recursive --human-readable --summarize
echo "[HOÀN TẤT] Thiết lập S3 thành công!"
