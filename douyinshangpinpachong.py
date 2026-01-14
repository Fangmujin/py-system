import os
import time
import sys
from selenium import webdriver
from selenium.webdriver.edge.service import Service
from selenium.webdriver.edge.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import StaleElementReferenceException, NoSuchElementException, TimeoutException

# ====================== 核心配置（完全沿用你的设置）======================
DRIVER_PATH = r"C:\Users\28928\edgedriver_win64\msedgedriver.exe"
TARGET_URL = "https://cbpm.wku.edu.cn/zh-hans/our-faculty"
SAVE_FOLDER = "学院教授信息_批量链接版"
INFO_TXT_NAME = "教授信息汇总.txt"
ERROR_LOG_NAME = "教授抓取错误日志.txt"
WAIT_TIME = 10  # 显式等待超时时间
RETRY_TIMES = 2  # 单个教授抓取失败重试次数
# ================================================================================

# 创建保存文件夹和日志
if not os.path.exists(SAVE_FOLDER):
    os.makedirs(SAVE_FOLDER)
info_txt_path = os.path.join(SAVE_FOLDER, INFO_TXT_NAME)
error_log_path = os.path.join(SAVE_FOLDER, ERROR_LOG_NAME)

# 全局去重集合：存储已抓取的教授信息（避免重复）
GLOBAL_PROFESSOR_INFO = set()


def web_driver_init():
    """初始化 Edge 浏览器（整合你的反爬逻辑+稳定性优化）"""
    edge_options = Options()
    # 你的反爬配置
    edge_options.add_argument('--disable-blink-features=AutomationControlled')
    # 额外稳定性配置
    edge_options.add_experimental_option("excludeSwitches", ["enable-automation"])
    edge_options.add_experimental_option('useAutomationExtension', False)
    edge_options.add_argument("--no-sandbox")
    edge_options.add_argument("--disable-gpu")
    edge_options.add_argument("--start-maximized")  # 最大化窗口，避免元素遮挡

    # 检查驱动文件是否存在（你的逻辑）
    if not os.path.exists(DRIVER_PATH):
        print(f"❌ 驱动不存在: {DRIVER_PATH}")
        return None

    service = Service(executable_path=DRIVER_PATH)
    driver = webdriver.Edge(service=service, options=edge_options)
    driver.set_page_load_timeout(30)
    return driver


def extract_faculty_detail(driver, detail_url):
    """提取教授详情页邮箱（保留原有优势）"""
    email = "未公开"
    original_window = driver.current_window_handle
    try:
        # 打开新窗口
        driver.execute_script(f"window.open('{detail_url}', '_blank');")
        # 等待新窗口打开
        WebDriverWait(driver, 10).until(EC.number_of_windows_to_be(2))
        # 切换到新窗口
        driver.switch_to.window(driver.window_handles[1])
        time.sleep(2)  # 等待详情页加载

        # 提取邮箱（两种方式）
        try:
            # 方式1：寻找包含 @wku.edu.cn 的链接
            email_tag = driver.find_element(By.PARTIAL_LINK_TEXT, "@wku.edu.cn")
            email = email_tag.text.strip()
        except:
            try:
                # 方式2：寻找 mailto 链接
                mailto = driver.find_element(By.XPATH, "//a[contains(@href, 'mailto:')]")
                email = mailto.get_attribute("href").replace("mailto:", "").strip()
            except:
                pass

    except Exception as e:
        print(f"⚠️ 详情页邮箱提取失败：{str(e)}")
    finally:
        # 确保关闭新窗口，切换回原窗口
        try:
            if len(driver.window_handles) > 1:
                driver.close()
            driver.switch_to.window(original_window)
        except:
            pass
    return email


def scrape_letter_category(driver, wait, letter, letter_index, total_letters):
    """抓取单个字母分类下的教授信息（核心新增逻辑）"""
    professor_list = []
    try:
        print(f"\n🔤 [{letter_index}/{total_letters}] 正在切换到字母 [{letter}] 分类...")

        # 重新定位字母按钮（避免元素失效）
        buttons = wait.until(EC.presence_of_all_elements_located((By.CSS_SELECTOR, ".form-initial")))
        target_btn = None
        for btn in buttons:
            if btn.text.strip() == letter:
                target_btn = btn
                break

        if not target_btn:
            print(f"⚠️ 未找到字母 [{letter}] 对应的按钮，跳过")
            return []

        # 模拟真实点击（你的核心逻辑）
        driver.execute_script("arguments[0].click();", target_btn)
        time.sleep(2)  # 等待异步加载（你的逻辑）

        # 抓取当前分类下的教授卡片（你的选择器）
        faculty_cards = driver.find_elements(By.CSS_SELECTOR, "li.col-xs-12.col-md-4")
        if not faculty_cards:
            print(f"  - 字母 [{letter}] 下没有找到教职人员，跳过")
            return []

        print(f"  - 字母 [{letter}] 下发现 {len(faculty_cards)} 位教职人员，正在采集...")

        # 遍历当前分类下的所有教授卡片
        for card_index, card in enumerate(faculty_cards, 1):
            for retry in range(RETRY_TIMES + 1):
                try:
                    # 提取基础信息（你的核心逻辑）
                    name = card.find_element(By.CSS_SELECTOR, ".text-h3").text.strip()
                    title = card.find_element(By.CSS_SELECTOR, ".my-10").text.strip()
                    link = card.find_element(By.TAG_NAME, "a").get_attribute("href")

                    # 提取邮箱（新增逻辑）
                    email = extract_faculty_detail(driver, link)

                    # 全局去重（避免跨字母分类重复）
                    unique_key = f"{name}_{title}"
                    if unique_key not in GLOBAL_PROFESSOR_INFO:
                        GLOBAL_PROFESSOR_INFO.add(unique_key)
                        professor_info = {
                            "姓名": name,
                            "职称": title,
                            "个人主页": link,
                            "邮箱": email,
                            "字母分类": letter
                        }
                        professor_list.append(professor_info)
                        print(f"    ✅ [{card_index}/{len(faculty_cards)}] {name} - {title} (邮箱：{email})")
                    else:
                        print(f"    ⚠️ [{card_index}/{len(faculty_cards)}] {name} 已存在，跳过")
                    break  # 重试成功，退出重试循环

                except StaleElementReferenceException:
                    if retry < RETRY_TIMES:
                        print(f"    ⚠️ [{card_index}/{len(faculty_cards)}] 元素失效，第 {retry + 1} 次重试...")
                        time.sleep(1)
                        continue
                    else:
                        print(f"    ❌ [{card_index}/{len(faculty_cards)}] 抓取失败，重试次数用尽")
                        continue
                except Exception as e:
                    if retry < RETRY_TIMES:
                        print(f"    ⚠️ [{card_index}/{len(faculty_cards)}] 抓取失败，第 {retry + 1} 次重试：{str(e)}")
                        time.sleep(1)
                        continue
                    else:
                        print(f"    ❌ [{card_index}/{len(faculty_cards)}] 抓取失败，重试次数用尽：{str(e)}")
                        continue

        print(f"  ✅ 字母 [{letter}] 分类抓取完成，共获取 {len(professor_list)} 条新信息")
        return professor_list

    except Exception as e:
        error_msg = f"字母 [{letter}] 分类抓取失败：{str(e)}"
        print(f"❌ {error_msg}")
        with open(error_log_path, "a", encoding="utf-8") as f:
            f.write(f"{time.strftime('%Y-%m-%d %H:%M:%S')} - {error_msg}\n")
        return []


def scrape_full_site():
    """整合字母分类遍历+全量抓取+结果保存（核心入口）"""
    driver = web_driver_init()
    if not driver:
        return

    wait = WebDriverWait(driver, WAIT_TIME)
    all_faculty_data = []  # 用于保存你的格式数据
    all_professor_info = []  # 用于保存结构化数据

    try:
        # 访问目标URL（你的核心逻辑）
        driver.get(TARGET_URL)
        print("🚀 成功进入页面，准备执行全字母分类抓取...")

        # 1. 获取所有字母分类按钮（你的核心逻辑）
        alphabet_labels = wait.until(EC.presence_of_all_elements_located((By.CSS_SELECTOR, ".form-initial")))
        letter_texts = [label.text.strip() for label in alphabet_labels]
        total_letters = len(letter_texts)
        print(f"✅ 发现 {total_letters} 个字母分类：{letter_texts}")

        # 2. 遍历所有字母分类
        for letter_index, letter in enumerate(letter_texts, 1):
            professor_list = scrape_letter_category(driver, wait, letter, letter_index, total_letters)
            all_professor_info.extend(professor_list)

            # 转换为你指定的格式（姓名: xxx | 职称: xxx | 个人主页: xxx）
            for prof in professor_list:
                data_row = f"姓名: {prof['姓名']} | 职称: {prof['职称']} | 个人主页: {prof['个人主页']}"
                all_faculty_data.append(data_row)

        # 3. 保存到桌面（你的核心逻辑）
        desktop_path = os.path.join(os.path.expanduser("~"), 'Desktop')
        file_path = os.path.join(desktop_path, '温肯商学院全量师资.txt')
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(f"温州肯恩大学商学院师资全量名单\n总计: {len(all_faculty_data)} 人\n\n")
            f.write("\n".join(all_faculty_data))

        # 4. 同时保存结构化数据（含邮箱）到汇总文件
        with open(info_txt_path, 'w', encoding='utf-8') as f:
            f.write("温州肯恩大学商学院师资全量汇总（含邮箱）\n")
            f.write(f"抓取时间：{time.strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write(f"字母分类数：{total_letters}\n")
            f.write(f"总计抓取：{len(all_professor_info)} 人（全局去重后）\n\n")
            f.write("=" * 80 + "\n")
            for idx, prof in enumerate(all_professor_info, 1):
                f.write(f"{idx}. 字母分类：{prof['字母分类']}\n")
                f.write(f"   姓名：{prof['姓名']}\n")
                f.write(f"   职称：{prof['职称']}\n")
                f.write(f"   邮箱：{prof['邮箱']}\n")
                f.write(f"   个人主页：{prof['个人主页']}\n")
                f.write("-" * 60 + "\n")

        # 打印最终结果（你的格式）
        print(f"\n✨ 全站抓取完成！总计: {len(all_faculty_data)} 人")
        print(f"📁 简易版结果已存至桌面: {file_path}")
        print(f"📁 详细版结果（含邮箱）已存至: {info_txt_path}")

    except Exception as e:
        error_msg = f"全站抓取失败：{str(e)}"
        print(f"❌ {error_msg}")
        with open(error_log_path, "a", encoding="utf-8") as f:
            f.write(f"{time.strftime('%Y-%m-%d %H:%M:%S')} - {error_msg}\n")
    finally:
        print("\n🛑 正在关闭浏览器...")
        driver.quit()


if __name__ == "__main__":
    scrape_full_site()