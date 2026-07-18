from paddleocr import PaddleOCR
import traceback

print("Starting OCR test...")

try:
    ocr = PaddleOCR()
    print("SUCCESS: OCR loaded")
except Exception as e:
    print("ERROR:")
    traceback.print_exc()