from paddleocr import PaddleOCR
import numpy as np
import traceback

print("Loading OCR...")

try:
    ocr = PaddleOCR()
    print("OCR loaded")

    dummy = np.zeros((80, 200, 3), dtype=np.uint8)

    print("Running inference...")
    result = ocr.ocr(dummy)

    print("SUCCESS")
    print(type(result))
    print(result)

except Exception:
    traceback.print_exc()
