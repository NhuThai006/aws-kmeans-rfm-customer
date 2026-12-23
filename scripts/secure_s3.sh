#!/usr/bin/env bash
set -euo pipefail

# ==============================================================================
# Script chuẩn hóa bảo mật Amazon S3 cho đồ án:
# "Customer Clustering (RFM + K-means) and a Segmentation Dashboard"
# Môi trường: AWS Academy Learner Lab (KHÔNG tạo IAM User/Role mới)
#
# Các cấu hình áp dụng:
#   1. Block Public Access (bật cả 4 cờ = true)
#   2. Default Encryption: SSE-S3 (AES256)
#   3. Bucket Policy: bắt buộc truyền tải qua HTTPS (từ chối aws:SecureTransport=false)
#   4. S3 Lifecycle Rule: tự động xóa file tạm trong athena-results/ sau 7 ngày
#   5. Xuất bằng chứng CLI (get-*) để kiểm chứng sau khi áp dụng
# ==============================================================================

BUCKET_NAME="${1:-${BUCKET_NAME:-rfm-clustering-hk1-2026-24110117}}"
AWS_REGION="${2:-${AWS_REGION:-us-east-1}}"

echo "============================================================"
echo "0. Kiểm tra xác thực AWS Learner Lab (STS)..."
echo "   Bucket: s3://${BUCKET_NAME} | Region: ${AWS_REGION}"
echo "============================================================"
aws sts get-caller-identity --region "${AWS_REGION}"

echo ""
echo "============================================================"
echo "1. Bật S3 Block Public Access (cả 4 cờ = true)..."
echo "============================================================"
aws s3api put-public-access-block \
    --bucket "${BUCKET_NAME}" \
    --region "${AWS_REGION}" \
    --public-access-block-configuration \
    "BlockPublicAcls=true,IgnorePublicAcls=true,BlockPublicPolicy=true,RestrictPublicBuckets=true"
echo "[OK] Đã bật Block Public Access."

echo ""
echo "============================================================"
echo "2. Bật mã hóa mặc định SSE-S3 (AES256)..."
echo "============================================================"
aws s3api put-bucket-encryption \
    --bucket "${BUCKET_NAME}" \
    --region "${AWS_REGION}" \
    --server-side-encryption-configuration '{
      "Rules": [
        {
          "ApplyServerSideEncryptionByDefault": {
            "SSEAlgorithm": "AES256"
          }
        }
      ]
    }'
echo "[OK] Đã bật mã hóa mặc định SSE-S3 (AES256)."

echo ""
echo "============================================================"
echo "3. Áp dụng Bucket Policy bắt buộc HTTPS (TLS only)..."
echo "============================================================"
BUCKET_POLICY="$(cat <<EOF
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "DenyInsecureTransport",
      "Effect": "Deny",
      "Principal": "*",
      "Action": "s3:*",
      "Resource": [
        "arn:aws:s3:::${BUCKET_NAME}",
        "arn:aws:s3:::${BUCKET_NAME}/*"
      ],
      "Condition": {
        "Bool": {
          "aws:SecureTransport": "false"
        }
      }
    }
  ]
}
EOF
)"
aws s3api put-bucket-policy \
    --bucket "${BUCKET_NAME}" \
    --region "${AWS_REGION}" \
    --policy "${BUCKET_POLICY}"
echo "[OK] Đã áp dụng Bucket Policy chặn kết nối HTTP không mã hóa."

echo ""
echo "============================================================"
echo "4. Cấu hình Lifecycle Rule (xóa tạm athena-results/ sau 7 ngày)..."
echo "============================================================"
aws s3api put-bucket-lifecycle-configuration \
    --bucket "${BUCKET_NAME}" \
    --region "${AWS_REGION}" \
    --lifecycle-configuration '{
      "Rules": [
        {
          "ID": "ExpireAthenaResultsAfter7Days",
          "Status": "Enabled",
          "Filter": {
            "Prefix": "athena-results/"
          },
          "Expiration": {
            "Days": 7
          }
        },
        {
          "ID": "AbortIncompleteMultipartUploads7Days",
          "Status": "Enabled",
          "Filter": {
            "Prefix": ""
          },
          "AbortIncompleteMultipartUpload": {
            "DaysAfterInitiation": 7
          }
        }
      ]
    }'
echo "[OK] Đã cấu hình S3 Lifecycle Rule."

echo ""
echo "============================================================"
echo "5. XÁC MINH CẤU HÌNH BẢO MẬT (Bằng chứng CLI)"
echo "============================================================"
echo "--- [5.1] Public Access Block ---"
aws s3api get-public-access-block --bucket "${BUCKET_NAME}" --region "${AWS_REGION}"

echo ""
echo "--- [5.2] Default Bucket Encryption ---"
aws s3api get-bucket-encryption --bucket "${BUCKET_NAME}" --region "${AWS_REGION}"

echo ""
echo "--- [5.3] Bucket Policy (HTTPS Only) ---"
aws s3api get-bucket-policy --bucket "${BUCKET_NAME}" --region "${AWS_REGION}" --query Policy --output text

echo ""
echo "--- [5.4] Bucket Lifecycle Configuration ---"
aws s3api get-bucket-lifecycle-configuration --bucket "${BUCKET_NAME}" --region "${AWS_REGION}"

echo ""
echo "--- [5.5] Bucket Tags ---"
aws s3api get-bucket-tagging --bucket "${BUCKET_NAME}" --region "${AWS_REGION}"

echo ""
echo "[HOÀN TẤT] Đã chuẩn hóa bảo mật S3 cho bucket '${BUCKET_NAME}'!"
