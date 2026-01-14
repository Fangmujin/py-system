import time
import mss
import pytesseract
from PIL import Image
from mss.windows import MONITORNUMPROC

# -------------------------- 优化：滑动时间窗口重复过滤类 --------------------------
class RecognitionFilter:
    def __init__(self, cache_retention_minutes: float = 5.0):
        # 存储格式：{识别结果: 最近一次出现的时间戳}
        self.result_cache = {}
        # 缓存保留时长（默认5分钟，转为秒便于计算）
        self.retention_seconds = cache_retention_minutes * 60

    def check_and_update(self, current_result: str) -> bool:
        """
        校验逻辑：
        1. 若结果在最近5分钟内出现过 → 拦截
        2. 若结果是新的/已超过5分钟 → 允许输出并更新缓存
        """
        current_time = time.time()
        # 先清理过期缓存（每次校验都执行，确保缓存只存最近5分钟数据）
        self._clean_expired_cache(current_time)

        # 检查当前结果是否在有效缓存中（最近5分钟内出现过）
        if current_result in self.result_cache:
            return False  # 重复，拦截输出
        else:
            # 新结果/过期结果，更新缓存（记录当前时间戳）
            self.result_cache[current_result] = current_time
            return True  # 不重复，允许输出

    def _clean_expired_cache(self, current_time: float):
        # 筛选出"当前时间 - 记录时间 ≤ 5分钟"的结果，保留在缓存中
        self.result_cache = {
            res: ts for res, ts in self.result_cache.items()
            if (current_time - ts) <= self.retention_seconds
        }

    def clear_cache(self):  # 手动清理缓存方法（可选）
        self.result_cache.clear()
# -------------------------- 优化结束 --------------------------

# 手动指定Tesseract.exe的路径（替换为你电脑上的实际安装路径）
pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"

def screen_ocr(
        monitor_area,
        lang="chi_sim",
        interval=0.5,
        save_result=False,
        save_path="ocr_results.txt"
):
    """屏幕指定区域定时OCR识别（5分钟滑动窗口去重，防缓存膨胀）"""
    # 初始化过滤工具（默认保留5分钟缓存，可改参数如：cache_retention_minutes=10 → 保留10分钟）
    repeat_filter = RecognitionFilter(cache_retention_minutes=5.0)

    with mss.mss() as sct:
        print(f"程序启动成功！每{interval}秒识别区域{monitor_area}，按Ctrl+C停止\n")
        print(f"缓存策略：仅保留最近5分钟识别结果，自动清理过期数据\n")
        while True:
            try:
                # 1. 截图→转格式→OCR识别
                sct_img = sct.grab(monitor_area)
                pil_img = Image.frombytes("RGB", sct_img.size, sct_img.bgra, "raw", "BGRX")
                ocr_result = pytesseract.image_to_string(pil_img, lang=lang).strip()
                ocr_result = ocr_result if ocr_result else "未识别到文字"

                # 2. 重复校验（自动清理过期缓存）
                if repeat_filter.check_and_update(ocr_result):
                    # 3. 输出+保存新结果（仅不重复时执行）
                    current_time = time.strftime("%Y-%m-%d %H:%M:%S")
                    print(f"[{current_time}] 识别结果：{ocr_result}")
                    if save_result:
                        with open(save_path, "a", encoding="utf-8") as f:
                            f.write(f"[{current_time}] 识别结果：{ocr_result}\n")

                # 4. 识别间隔
                time.sleep(interval)

            except KeyboardInterrupt:
                print(f"\n程序已手动停止，共运行{int(time.time() - start_time)}秒")
                break
            except Exception as e:
                print(f"[{time.strftime('%Y-%m-%d %H:%M:%S')}] 运行异常：{str(e)}")
                time.sleep(interval)


# -------------------------- 参数配置区 --------------------------
if __name__ == "__main__":
    start_time = time.time()

    MONITOR_AREA=(1970,1110,2500,1362)  # 必改：用微信截图Alt+A获取坐标
    RECOGNITION_LANG = "chi_sim"         # 识别语言：中文/英文/中英混合
    RECOGNITION_INTERVAL = 0.1          # 识别间隔（秒）
    SAVE_RESULT_TO_FILE = True          # 是否保存结果到文件
    RESULT_SAVE_PATH = "ocr_results.txt"# 结果保存路径

    screen_ocr(
        monitor_area=MONITOR_AREA,
        lang=RECOGNITION_LANG,
        interval=RECOGNITION_INTERVAL,
        save_result=SAVE_RESULT_TO_FILE,
        save_path=RESULT_SAVE_PATH
    )