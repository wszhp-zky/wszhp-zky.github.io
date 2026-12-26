# -*- coding: utf-8 -*-
"""
上海餐饮数据清洗脚本（result.py）
作者：朱海平
功能：读取原始“上海餐饮数据.csv”，完成探查、去无用列、文本去空格、缺失值处理、
     重复值处理、异常值处理与结果校验，导出新文件“上海餐饮_清洗后.csv”（不覆盖原始数据）。
运行环境：Python 3.11，依赖 pandas、numpy、openpyxl
离线安装：pip install --no-index --find-links=.\\whls numpy pandas openpyxl
"""

from pathlib import Path

import numpy as np
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent
RAW_FILE = BASE_DIR / "上海餐饮数据.csv"
OUT_FILE = BASE_DIR / "上海餐饮_清洗后.csv"


def clean_catering_data() -> pd.DataFrame:
    # 1. 读取数据并初步探查（保留原始文件不动，后续全部在新 DataFrame 上操作）
    df = pd.read_csv(RAW_FILE, encoding="utf-8-sig")
    print(f"[1] 原始数据规模：{df.shape[0]} 行 × {df.shape[1]} 列")
    print("原始各列缺失数量：")
    print(df.isnull().sum())

    # 2. 清理全空无用列：Unnamed: 10、Unnamed: 11 两列全部为空，直接删除
    df = df.dropna(axis=1, how="all")
    print(f"[2] 删除全空列后剩余列：{list(df.columns)}")

    # “城市”列所有行均为“上海市”，没有区分度且不属于目标 9 个分析字段，删除冗余列
    if "城市" in df.columns and df["城市"].nunique(dropna=True) == 1:
        df = df.drop(columns=["城市"])
        print("      已删除取值恒为“上海市”的冗余列：城市")

    # 3. 文本字段标准化：去掉首尾空格（如“ 浦东新区”），并将空字符串还原为 NaN
    #    决策理由：原表文本前导空格会导致看似相同的行政区/品类被当作不同分组统计
    for col in ["类别", "行政区"]:
        df[col] = (
            df[col]
            .astype(str)
            .str.strip()
            .replace({"nan": np.nan, "": np.nan})
        )
    print(f"      文本去空格后：类别缺失 {df['类别'].isna().sum()} 条，"
          f"行政区缺失 {df['行政区'].isna().sum()} 条")

    # 4. 异常坐标值过滤：上海范围大致在东经 120.8~122.0、北纬 30.6~31.9 之间
    #    原文件末尾混入了少量经度 106~119、纬度 18~24 的外地坐标记录，属于明显脏数据，剔除
    before_coord = len(df)
    df = df[
        df["Lng"].between(120.8, 122.0) & df["Lat"].between(30.6, 31.9)
    ]
    print(f"[3] 坐标异常值过滤：剔除 {before_coord - len(df)} 条上海范围外经纬度记录")

    # 5. 缺失值处理：
    #    - “类别”和“行政区”是核心分组维度，缺失样本占比极低（合计不足 0.3%），
    #      若强行填充“未知”或众数会扭曲品类与区划分布，因此选择删除缺失行（dropna）
    #    - 评分列（口味/环境/服务）中的 0 分是“未评分”占位（很多 0 点评商家三项全为 0），
    #      并非真实口味 0 分；若直接删除会丢掉大量有效商户的人均与坐标信息，
    #      因此将 0 转为缺失后用全体评分中位数水平（7.2 / 7.1 / 7.1）做固定值填充
    #    - “人均消费”的 0 元多为平台未收录人均价格，仍保留原值（消费统计时需按非零口径区分）
    df = df.dropna(subset=["类别", "行政区"])
    score_fill_map = {"口味": 7.2, "环境": 7.1, "服务": 7.1}
    for col, fill_val in score_fill_map.items():
        zero_cnt = int((df[col] == 0).sum())
        df[col] = df[col].replace(0, np.nan).fillna(fill_val)
    print(f"[4] 0 分评分占位已按 {score_fill_map} 填充；类别/行政区缺失行已删除")

    # 6. 处理重复值：
    #    原始数据中既有整行完全一致的重复（约 1.87 万条），也有“同一品类、同一行政区、
    #    同一经纬度坐标”但点评数/评分略有出入的重复抓取记录（如同一楼宇商户被重复收录）。
    #    以 (类别, 行政区, Lng, Lat) 作为商户唯一性判重字段，保留首次出现的记录
    before_dedup = len(df)
    df = df.drop_duplicates(subset=["类别", "行政区", "Lng", "Lat"], keep="first")
    df = df.reset_index(drop=True)
    print(f"[5] 判重去重：剔除 {before_dedup - len(df)} 条重复/重复采集记录")

    # 7. 最终校验与导出（index=False 避免多出行号列，utf-8-sig 防止中文 Excel 乱码）
    print(f"[6] 清洗后规模：{df.shape[0]} 行 × {df.shape[1]} 列")
    print(f"      剩余缺失单元格数：{int(df.isnull().sum().sum())}，"
          f"剩余整行重复数：{int(df.duplicated().sum())}")
    df.to_csv(OUT_FILE, index=False, encoding="utf-8-sig")
    print(f"      已导出清洗后文件：{OUT_FILE}")
    return df


if __name__ == "__main__":
    clean_catering_data()


# ========================= 劳动对比体会（人工 / Excel / Pandas 自动化） =========================
# 面对这份近 9.64 万行、包含十余种数据质量问题的上海餐饮数据，三种劳动方式的感受截然不同。
# 纯人工方式（逐行肉眼核对、手动删改）在几千行的小表上都容易疲劳出错，放到近十万行的量级
# 几乎不具备可行性：去空格要逐格看、找重复要两两比对、0 分占位要人工辨别，做完一遍也不知道
# 中间漏掉了哪几行，过程完全没有记录，别人也无法检查。而且人工最辛苦的地方在于大量低价值、
# 机械重复的体力性点击，真正需要判断的“0 分该不该删、按哪几个字段判重”反而被淹没了。
# Excel 半自动方式上手快、图形界面直观，用“定位空值”和“删除重复项”处理小表很方便；但在
# 这份数据上，近十万行加上多列联动筛选已经明显卡顿，按“类别+行政区+经纬度”多字段判重设置繁琐，
# 公式下拉填充一旦错位很难察觉，且筛选、删除步骤留不下来，换一份新数据又要从头点一遍，误删了
# 还没有可靠的回滚依据。Pandas 流程化劳动则把规则写进 result.py：strip、dropna、fillna、
# drop_duplicates 等语句一次执行只需几秒钟，规则统一、顺序明确，控制台每一步都打印处理前后的
# 行数与缺失数，结果可审计、可复现，换一批同格式数据只需改文件名重新运行。我也体会到，自动化
# 并没有取代人的劳动，而是把人的劳动从“机械重复操作”转移到了“制定清洗规则、核对业务合理性、
# 校验输出结果”上。例如“0 分是占位还是真实低分”“人均 0 元能不能删”“去重保留哪一行”，这些
# 判断工具自己不会决定，仍然要靠人对餐饮业务背景的理解来做取舍。写好代码、定好规则本身也是
# 一种更有创造力的劳动，数字化工具延伸了人的能力，让我们能把时间花在真正需要思考的环节上。
# ==========================================================================================
