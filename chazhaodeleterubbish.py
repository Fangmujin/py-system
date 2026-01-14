import re
import os


def count_chinese_chars(text):
    """统计中文字符数量"""
    return len(re.findall(r'[\u4e00-\u9fa5]', text))


def count_english_letters(text):
    """统计英文字母数量（不含空格）"""
    return len(re.findall(r'[a-zA-Z]', text))


def is_all_digit_or_symbol(text):
    """判断是否全是数字或数字+符号（不含字母、中文）"""
    # 匹配仅包含数字、符号、空格、制表符的内容（无字母和中文）
    pattern = re.compile(r'^[\d\W\s]+$')
    return bool(pattern.fullmatch(text.strip()))


def filter_single_txt(input_file_path, output_dir):
    """处理单个TXT文件的过滤逻辑"""
    # 生成输出文件名（保留原文件名前缀，添加"过滤后_"）
    file_name = os.path.basename(input_file_path)
    output_file_path = os.path.join(output_dir, f"过滤后_{file_name}")

    # 匹配 ≦ 商品******* ≧ 格式的正则（支持中间任意字符）
    product_pattern = re.compile(r'≦\s*商品.*?≧', re.DOTALL)

    # 统计删除和保留的行数
    delete_count = 0
    keep_count = 0

    print(f"\n{'=' * 50}")
    print(f"开始处理文件：{input_file_path}")
    print(f"输出文件路径：{output_file_path}")
    print(f"{'=' * 50}")

    try:
        # 尝试用utf-8编码读取，失败则用gbk（兼容大多数Windows文件）
        with open(input_file_path, 'r', encoding='utf-8', errors='ignore') as input_file:
            lines = input_file.readlines()
    except UnicodeDecodeError:
        with open(input_file_path, 'r', encoding='gbk', errors='ignore') as input_file:
            lines = input_file.readlines()

    # 写入过滤后的内容
    with open(output_file_path, 'w', encoding='utf-8') as output_file:
        for line_num, line in enumerate(lines, 1):
            clean_line = line.strip()
            original_line = line.rstrip()  # 保留原始行（去除末尾换行，便于打印）

            # 规则1：包含 ≦ 商品******* ≧ 格式
            if product_pattern.search(clean_line):
                print(f"行{line_num} [包含商品标记] 删除：{original_line}")
                delete_count += 1
                continue

            # 规则2：英文字母数 ≤7 个（且有英文字母）
            eng_count = count_english_letters(clean_line)
            if eng_count > 0 and eng_count <= 7:
                print(f"行{line_num} [英文字母≤7个({eng_count})] 删除：{original_line}")
                delete_count += 1
                continue

            # 规则3：中文字符数 ≤3 个（且有中文字符）
            chinese_count = count_chinese_chars(clean_line)
            if chinese_count > 0 and chinese_count <= 3:
                print(f"行{line_num} [中文字符≤3个({chinese_count})] 删除：{original_line}")
                delete_count += 1
                continue

            # 规则4：全是数字或数字+符号（无字母、中文）
            if is_all_digit_or_symbol(clean_line):
                print(f"行{line_num} [纯数字/数字+符号] 删除：{original_line}")
                delete_count += 1
                continue

            # 所有规则都不满足，保留该行
            output_file.write(line)
            keep_count += 1

    # 输出单个文件处理统计
    print(f"\n文件处理完成！")
    print(f"总行数：{len(lines)} | 保留行数：{keep_count} | 删除行数：{delete_count}")
    print(f"{'=' * 50}\n")


def batch_filter_txt_files():
    """批量处理文件夹内所有TXT文件的主逻辑"""
    # 1. 获取用户输入的文件夹路径
    while True:
        folder_path = input("请输入包含TXT文件的文件夹路径（直接回车默认当前脚本所在文件夹）：").strip()
        # 处理默认路径（当前脚本所在目录）
        if not folder_path:
            folder_path = os.path.dirname(os.path.abspath(__file__))
            print(f"使用默认路径：{folder_path}")

        # 验证路径是否存在且是文件夹
        if os.path.exists(folder_path) and os.path.isdir(folder_path):
            break
        else:
            print(f"错误：路径不存在或不是文件夹！请重新输入（示例：C:\\Users\\28928\\Desktop）")

    # 2. 查找文件夹内所有TXT文件（按文件名排序）
    txt_files = []
    for file in os.listdir(folder_path):
        if file.lower().endswith('.txt'):  # 忽略大小写，匹配.txt文件
            file_path = os.path.join(folder_path, file)
            if os.path.isfile(file_path):  # 确保是文件（不是子文件夹）
                txt_files.append(file_path)

    # 按文件名排序（确保处理顺序一致）
    txt_files.sort()

    # 3. 检查是否有TXT文件
    if not txt_files:
        print(f"\n警告：在文件夹 {folder_path} 中未找到任何TXT文件！")
        return

    # 4. 创建输出文件夹（如果不存在）
    output_dir = os.path.join(folder_path, "过滤后的TXT文件")
    os.makedirs(output_dir, exist_ok=True)
    print(f"\n已创建输出文件夹：{output_dir}")
    print(f"共找到 {len(txt_files)} 个TXT文件，即将开始批量处理...\n")

    # 5. 批量处理每个TXT文件
    for idx, txt_file in enumerate(txt_files, 1):
        print(f"\n【处理第 {idx}/{len(txt_files)} 个文件】")
        filter_single_txt(txt_file, output_dir)

    # 6. 输出总体统计
    print(f"\n{'=' * 60}")
    print(f"批量处理完成！")
    print(f"原始文件数量：{len(txt_files)}")
    print(f"过滤后文件保存位置：{output_dir}")
    print(f"{'=' * 60}")


# -------------------------- 运行入口 --------------------------
if __name__ == "__main__":
    print("=" * 60)
    print("          TXT文件批量过滤工具（支持多文件自动处理）")
    print("=" * 60)
    print("过滤规则：")
    print("1. 删除包含 ≦ 商品******* ≧ 格式的行")
    print("2. 删除英文字母（不含空格）≤7个的行")
    print("3. 删除仅含3个及以下中文字符的行")
    print("4. 删除全是数字或数字+符号的行")
    print("=" * 60)

    # 启动批量处理
    batch_filter_txt_files()