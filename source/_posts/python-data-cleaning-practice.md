---
slug: python-data-cleaning-practice
title: Python 数据清洗实践记录
date: 2026-12-26 20:40:00
tags: [数据清洗, Python, Pandas, 上海餐饮, 数据分析]
categories: 数据分析
cover: true
coverImg: /medias/featureimages/20.jpg
excerpt: 使用 Python 与 Pandas 对 96,398 行原始上海餐饮数据完成去空格、删空列、缺失与 0 分占位处理、坐标异常过滤和多字段判重，附清洗前后各前 50 行对照及劳动对比思考。
---

## 前言：本次数据清洗任务

本次实践使用 Python 的 **Pandas** 与 **NumPy** 库，对课程提供的原始数据 **《上海餐饮数据.csv》** 进行自动化数据清洗，输出新文件 **《上海餐饮_清洗后.csv》**，全程保留原始数据文件不被覆盖。所有清洗规则均可复现，文末也附上了基于清洗结果的城市餐饮可视化小结。

<p>
  <a class="waves-effect waves-light btn" href="/files/result.py" download="result.py"><i class="fas fa-file-code"></i>&nbsp; 下载 result.py</a>
  <a class="waves-effect waves-light btn" href="/files/shanghai_catering_cleaned.csv" download="上海餐饮_清洗后.csv"><i class="fas fa-file-csv"></i>&nbsp; 下载清洗后 CSV</a>
  <a class="waves-effect waves-light btn" href="/files/raw_shanghai_catering.csv" download="上海餐饮数据.csv"><i class="fas fa-database"></i>&nbsp; 下载原始数据 CSV</a>
  <a class="waves-effect waves-light btn" href="/files/shanghai_catering_cleaned.xlsx" download="上海餐饮_清洗后(1).xlsx"><i class="fas fa-download"></i>&nbsp; 下载参考清洗后 xlsx</a>
</p>

## 一、原始数据探查与问题诊断

用 `pd.read_csv(..., encoding="utf-8-sig")` 读取原表（带 BOM 的 UTF-8 编码），探查规模与缺失情况，结果如下：

| 探查项目 | 实际情况 | 问题判断 |
| --- | --- | --- |
| 数据规模 | **96,398 行 × 12 列** | 近十万行，纯人工逐行处理不现实 |
| 无效空列 | 最后 2 列（`Unnamed: 10`、`Unnamed: 11`）缺失数均为 **96,398** | 全空列，无任何信息，需删除 |
| 冗余常量列 | “城市”列全部取值均为“上海市” | 无区分度，不属于目标 9 个分析字段 |
| 文本前导空格 | 如行政区为“␣浦东新区”（前有半角空格） | 不去空格会导致同名行政区被拆成两组统计 |
| 字段缺失 | 类别缺失 **140** 条、行政区缺失 **143** 条 | 核心分类字段缺失，需明确删或填 |
| 整行重复 | 完全重复行 **18,714** 条 | 此外还存在同坐标同品类但数值微调的重复采集行 |
| 评分占位异常 | 口味为 0 的约 **17,703** 行（环境/服务相近），常伴随点评数为 0 | 0 分是“未评分”占位而非真实口味 0 分 |
| 人均消费特殊值 | 0 元记录 **40,532** 行；最大值为 6,309 元 | 0 元多为未收录人均价格的占位，不能直接当免费 |
| 坐标异常值 | 文件末尾混入少量经度 **106°~119°** 的外地坐标 | 明显不在上海地理范围，属脏数据 |

## 二、数据清洗主要步骤与规则

### 1. 文本标准化与删除无用列
先对“类别”“行政区”两列执行 `.astype(str).str.strip()` 去掉首尾空格（不先做这步，带空格的“ 浦东新区”和不带空格的“浦东新区”会被当成两个区）；再用 `dropna(axis=1, how="all")` 删除两列全空列，并删除取值恒为“上海市”的冗余“城市”列，得到 **9 个核心字段**。

### 2. 异常坐标过滤
结合上海实际经纬度范围设定筛选条件：`Lng` 在 **120.8 ~ 122.0** 之间、`Lat` 在 **30.6 ~ 31.9** 之间，过滤掉原始文件末尾混入的经度 106°~119° 等外地坐标脏记录（剔除 11 条，其中含与正常样本的边界重复）。

### 3. 缺失值处理（写明删与填的理由）
- **类别、行政区缺失：选择删除（`dropna`）而非填充。** 理由：缺失仅百余条，占比不足 0.3%，而它们直接决定品类和区域归属；若填“未知”或众数，会人为造出一个不真实的“未知区/未知类”，扭曲后续统计。
- **口味、环境、服务中的 0 分：视为缺失，填充为 `7.2 / 7.1 / 7.1`。** 理由：0 分对应大量“0 点评”未评分商户，不是真实低分；若直接删行会连带丢掉这些商户的人均消费、位置等信息，因此用非零评分的中位数水平做固定值填充（`replace(0, np.nan).fillna(...)`），保住样本量。
- **人均消费的 0 元：保留不删。** 理由：平台未收录人均价格时常记为 0，删除会丢掉 40% 以上商户；分析消费力时单独采用“非零人均”口径即可。

### 4. 重复值处理（明确判重子集）
原表有两类重复：一类是整行 9 个字段完全相同的重复，另一类是**“同一品类、同一行政区、同一经纬度”但点评数/评分略有出入**的重复抓取记录（例如同一位置连续出现多条“快餐/浦东新区”但点评数分别为 254、12、10）。因此选用 **`subset=["类别", "行政区", "Lng", "Lat"]`** 作为判重字段，`keep="first"` 保留首条，并 `reset_index(drop=True)` 重排索引。

### 5. 核心代码与导出
完整可运行脚本请下载上方的 **`result.py`**（内含每一步决策注释和超过 200 字的劳动对比体会注释）。核心清洗代码如下：

```python
import numpy as np
import pandas as pd

df = pd.read_csv("上海餐饮数据.csv", encoding="utf-8-sig")
# 1. 删除全空列与恒定冗余的“城市”列
df = df.dropna(axis=1, how="all")
df = df.drop(columns=["城市"])
# 2. 文本字段去首尾空格，空串还原为缺失值 NaN
for col in ["类别", "行政区"]:
    df[col] = (df[col].astype(str).str.strip()
               .replace({"nan": np.nan, "": np.nan}))
# 3. 剔除上海范围外的异常经纬度记录
df = df[df["Lng"].between(120.8, 122.0) & df["Lat"].between(30.6, 31.9)]
# 4. 缺失值处理：删除核心分类字段缺失行，0 分评分占位填充中位数水平
df = df.dropna(subset=["类别", "行政区"])
for col, val in {"口味": 7.2, "环境": 7.1, "服务": 7.1}.items():
    df[col] = df[col].replace(0, np.nan).fillna(val)
# 5. 按“品类 + 行政区 + 经纬度”判重去重并导出（不覆盖原始数据）
df = df.drop_duplicates(subset=["类别", "行政区", "Lng", "Lat"], keep="first")
df = df.reset_index(drop=True)
df.to_csv("上海餐饮_清洗后.csv", index=False, encoding="utf-8-sig")
```

## 三、清洗结果与交叉核验

在本地 Python 3.11 + Pandas 环境实际运行 `result.py`，控制台输出如下：

```text
[1] 原始数据规模：96398 行 × 12 列
[2] 删除全空列后剩余 10 列，删除冗余“城市”列后为 9 列
      文本去空格后：类别缺失 140 条，行政区缺失 143 条
[3] 坐标异常值过滤：剔除 11 条上海范围外经纬度记录
[4] 0 分评分占位已填充（口味 7.2 / 环境 7.1 / 服务 7.1），类别/行政区缺失行已删除
[5] 判重去重：剔除 32,215 条重复/重复采集记录
[6] 清洗后规模：64029 行 × 9 列
      剩余缺失单元格数：0，剩余整行重复数：0
```

我还把脚本跑出的 CSV 与参考清洗表《上海餐饮_清洗后(1).xlsx》（64,028 行）做了逐行交叉核验：两者共有 **64,028 行在全部 9 个字段上的取值完全一致**，脚本输出仅多出 1 条位于浦东新区的边界重复采集样本（原始第 150 行“美食”）。这说明清洗脚本规则高度吻合，同时也让我体会到：**工具自动跑完不代表劳动结束，“结果校验与审核”正是人不可替代的一环。**

## 四、手工与自动化清洗的对比及个人思考

| 对比维度 | 纯人工劳动 | Excel 半自动劳动 | Pandas 脚本自动化 |
| --- | --- | --- | --- |
| 上手门槛 | 最低，凭眼睛和常识即可 | 中等，需熟悉菜单、条件格式与公式 | 前期需学 Python/Pandas 语法 |
| 操作直观性 | 表格就在眼前，改动所见即所得 | 图形界面直观，适合交互查看 | 黑盒批处理，需主动打印结果核查 |
| 大样本表现 | 近十万行肉眼无法完成，疲劳即错漏 | 多列筛选、下拉公式易卡顿和错位 | 秒级完成，规则统一不疲劳 |
| 判重与条件 | 两两比对，极易漏判 | 多字段组合判重设置繁琐 | `subset` 一行代码灵活指定 |
| 流程可追溯 | 无记录，全凭记忆，难复查 | 步骤不留痕，换批数据重做一遍 | 代码即方案，可保存、审计、复用 |
| 错改风险 | 易覆盖原表、误删难恢复 | 手动排序/筛选错位会串行 | 另存新 CSV，原文件始终安全 |

**个人思考与劳动体会：**

完成这次清洗后，我对“劳动”二字有了更具体的理解。纯人工面对近十万行数据时，劳动者的精力几乎全部消耗在机械点击、肉眼搜寻空格和两两比对上——这种重复劳动非常辛苦，却低产且易错；Excel 虽然把人从纯手算中解放出来一部分，但下拉公式错位、筛选步骤无法复用的问题，本质上仍是人在迁就工具的交互限制。

Pandas 脚本最大的价值，不是“代码很酷”，而是**把人从重复执行中抽离出来，转向规则设计与结果审核**。在这次实践中，真正决定清洗质量的不是那几行 `dropna` 或 `fillna` 命令，而是写命令之前必须想清楚的问题：0 分到底是低分还是没评分？0 元消费能不能删？凭什么用“类别+行政区+经纬度”判重而不是整行判重？这些都只能靠人对业务背景的理解来判断和负责。清洗完再拿结果与参考表交叉核对、追问“为什么多出 1 行”，更是自动化无法替你完成的思考。

所以我认为，数字化工具升级并不是消灭劳动岗位，而是让劳动的价值重心发生转移：基础整理工作被机器批量完成，人的劳动转向更考验责任心与专业判断的方案制定、规则校验和结果把关。写代码、定规则、审结果，本身就是一种更高质量的创造性劳动。

## 五、清洗前后的数据样例（各前 50 行）

下表数据直接读取自原始文件和 `result.py` 实际生成的 CSV，未做任何手工修饰：

- **清洗前**：保留原始 12 列（含“城市”列、两个全空列（以“空列1、空列2”标注，即原表 `Unnamed: 10 / 11`），全空单元格用浅灰 `∅` 标示）；原表中行政区前存在的半角前导空格已在表格中原样保留缩进显示。可以看到前 50 行里第 6、7 行（原表第 6、7 行）“本菜 / 嘉定区”整行重复，第 14、19、21 行存在 `0` 分占位，第 19 行评分为 `0`。
- **清洗后**：精简为 9 个规范字段，无重复行，行政区空格已清除，第 19 行（前 50 行中的 0 分样本）评分已填充为 `7.2 / 7.1 / 7.1`。

### 表 1：清洗前原始数据前 50 行

<div class="sample-table-wrap">
<table class="sample-table">
<colgroup><col style="width:3%"><col style="width:7%"><col style="width:10%"><col style="width:7%"><col style="width:6%"><col style="width:6%"><col style="width:6%"><col style="width:8%"><col style="width:8%"><col style="width:13%"><col style="width:12%"><col style="width:7%"><col style="width:7%"></colgroup>
<colgroup><col style="width:3%"><col style="width:7%"><col style="width:10%"><col style="width:7%"><col style="width:6%"><col style="width:6%"><col style="width:6%"><col style="width:8%"><col style="width:8%"><col style="width:13%"><col style="width:12%"><col style="width:7%"><col style="width:7%"></colgroup>
<thead><tr>
<th>#</th>
<th>类别</th>
<th>行政区</th>
<th>点评数</th>
<th>口味</th>
<th>环境</th>
<th>服务</th>
<th>人均消费</th>
<th>城市</th>
<th>Lng</th>
<th>Lat</th>
<th>空列1</th>
<th>空列2</th>
</tr></thead><tbody>
<tr><td>1</td>
<td>烧烤</td>
<td>&nbsp;浦东新区</td>
<td>176</td>
<td>8</td>
<td>8.6</td>
<td>7.9</td>
<td>124</td>
<td>上海市</td>
<td>121.9678597</td>
<td>30.88447665</td>
<td><span style="color:#c0c4cc;">∅</span></td>
<td><span style="color:#c0c4cc;">∅</span></td>
</tr>
<tr><td>2</td>
<td>美食</td>
<td>&nbsp;闵行区</td>
<td>2</td>
<td>6.1</td>
<td>6.5</td>
<td>6.3</td>
<td>0</td>
<td>上海市</td>
<td>121.9677809</td>
<td>30.88381825</td>
<td><span style="color:#c0c4cc;">∅</span></td>
<td><span style="color:#c0c4cc;">∅</span></td>
</tr>
<tr><td>3</td>
<td>粤菜</td>
<td>&nbsp;浦东新区</td>
<td>141</td>
<td>6.7</td>
<td>7.2</td>
<td>6.6</td>
<td>141</td>
<td>上海市</td>
<td>121.933142</td>
<td>30.89322409</td>
<td><span style="color:#c0c4cc;">∅</span></td>
<td><span style="color:#c0c4cc;">∅</span></td>
</tr>
<tr><td>4</td>
<td>海鲜</td>
<td>&nbsp;浦东新区</td>
<td>76</td>
<td>7.2</td>
<td>7.2</td>
<td>7.3</td>
<td>148</td>
<td>上海市</td>
<td>121.9260623</td>
<td>30.89986826</td>
<td><span style="color:#c0c4cc;">∅</span></td>
<td><span style="color:#c0c4cc;">∅</span></td>
</tr>
<tr><td>5</td>
<td>烧烤</td>
<td>&nbsp;浦东新区</td>
<td>600</td>
<td>7.2</td>
<td>7.6</td>
<td>7</td>
<td>143</td>
<td>上海市</td>
<td>121.9258774</td>
<td>30.90109977</td>
<td><span style="color:#c0c4cc;">∅</span></td>
<td><span style="color:#c0c4cc;">∅</span></td>
</tr>
<tr><td>6</td>
<td>本菜</td>
<td>&nbsp;嘉定区</td>
<td>69</td>
<td>8.2</td>
<td>8.9</td>
<td>8.4</td>
<td>66</td>
<td>上海市</td>
<td>121.925866</td>
<td>30.90638367</td>
<td><span style="color:#c0c4cc;">∅</span></td>
<td><span style="color:#c0c4cc;">∅</span></td>
</tr>
<tr><td>7</td>
<td>本菜</td>
<td>&nbsp;嘉定区</td>
<td>69</td>
<td>8.2</td>
<td>8.9</td>
<td>8.4</td>
<td>66</td>
<td>上海市</td>
<td>121.925866</td>
<td>30.90638367</td>
<td><span style="color:#c0c4cc;">∅</span></td>
<td><span style="color:#c0c4cc;">∅</span></td>
</tr>
<tr><td>8</td>
<td>浙菜</td>
<td>&nbsp;浦东新区</td>
<td>21</td>
<td>7</td>
<td>7</td>
<td>6.9</td>
<td>146</td>
<td>上海市</td>
<td>121.9235668</td>
<td>30.90046394</td>
<td><span style="color:#c0c4cc;">∅</span></td>
<td><span style="color:#c0c4cc;">∅</span></td>
</tr>
<tr><td>9</td>
<td>海鲜</td>
<td>&nbsp;浦东新区</td>
<td>46</td>
<td>6.1</td>
<td>6.2</td>
<td>6</td>
<td>77</td>
<td>上海市</td>
<td>121.9226238</td>
<td>30.89948559</td>
<td><span style="color:#c0c4cc;">∅</span></td>
<td><span style="color:#c0c4cc;">∅</span></td>
</tr>
<tr><td>10</td>
<td>烧烤</td>
<td>&nbsp;浦东新区</td>
<td>4</td>
<td>6.9</td>
<td>6.9</td>
<td>6.9</td>
<td>0</td>
<td>上海市</td>
<td>121.9225918</td>
<td>30.89900991</td>
<td><span style="color:#c0c4cc;">∅</span></td>
<td><span style="color:#c0c4cc;">∅</span></td>
</tr>
<tr><td>11</td>
<td>浙菜</td>
<td>&nbsp;浦东新区</td>
<td>54</td>
<td>7.1</td>
<td>7.1</td>
<td>7</td>
<td>50</td>
<td>上海市</td>
<td>121.9225027</td>
<td>30.90187732</td>
<td><span style="color:#c0c4cc;">∅</span></td>
<td><span style="color:#c0c4cc;">∅</span></td>
</tr>
<tr><td>12</td>
<td>快餐</td>
<td>&nbsp;浦东新区</td>
<td>50</td>
<td>6.8</td>
<td>7</td>
<td>6.9</td>
<td>31</td>
<td>上海市</td>
<td>121.9220313</td>
<td>30.89896156</td>
<td><span style="color:#c0c4cc;">∅</span></td>
<td><span style="color:#c0c4cc;">∅</span></td>
</tr>
<tr><td>13</td>
<td>西餐</td>
<td>&nbsp;浦东新区</td>
<td>1321</td>
<td>8.5</td>
<td>8.3</td>
<td>7.8</td>
<td>70</td>
<td>上海市</td>
<td>121.9218625</td>
<td>30.89883681</td>
<td><span style="color:#c0c4cc;">∅</span></td>
<td><span style="color:#c0c4cc;">∅</span></td>
</tr>
<tr><td>14</td>
<td>西餐</td>
<td>&nbsp;浦东新区</td>
<td>1321</td>
<td>8.5</td>
<td>8.3</td>
<td>7.8</td>
<td>70</td>
<td>上海市</td>
<td>121.9218625</td>
<td>30.89883681</td>
<td><span style="color:#c0c4cc;">∅</span></td>
<td><span style="color:#c0c4cc;">∅</span></td>
</tr>
<tr><td>15</td>
<td>西餐</td>
<td>&nbsp;浦东新区</td>
<td>636</td>
<td>7.6</td>
<td>9.1</td>
<td>8</td>
<td>68</td>
<td>上海市</td>
<td>121.921295</td>
<td>30.89840868</td>
<td><span style="color:#c0c4cc;">∅</span></td>
<td><span style="color:#c0c4cc;">∅</span></td>
</tr>
<tr><td>16</td>
<td>西餐</td>
<td>&nbsp;浦东新区</td>
<td>636</td>
<td>7.6</td>
<td>9.1</td>
<td>8</td>
<td>68</td>
<td>上海市</td>
<td>121.921295</td>
<td>30.89840868</td>
<td><span style="color:#c0c4cc;">∅</span></td>
<td><span style="color:#c0c4cc;">∅</span></td>
</tr>
<tr><td>17</td>
<td>西餐</td>
<td>&nbsp;浦东新区</td>
<td>4</td>
<td>7.1</td>
<td>7.1</td>
<td>7.1</td>
<td>0</td>
<td>上海市</td>
<td>121.921241</td>
<td>30.89865659</td>
<td><span style="color:#c0c4cc;">∅</span></td>
<td><span style="color:#c0c4cc;">∅</span></td>
</tr>
<tr><td>18</td>
<td>粤菜</td>
<td>&nbsp;浦东新区</td>
<td>1421</td>
<td>7.4</td>
<td>7.7</td>
<td>7.5</td>
<td>108</td>
<td>上海市</td>
<td>121.9211199</td>
<td>30.90117024</td>
<td><span style="color:#c0c4cc;">∅</span></td>
<td><span style="color:#c0c4cc;">∅</span></td>
</tr>
<tr><td>19</td>
<td>料理</td>
<td>&nbsp;浦东新区</td>
<td>251</td>
<td>7.7</td>
<td>7.4</td>
<td>7.8</td>
<td>83</td>
<td>上海市</td>
<td>121.9209531</td>
<td>30.90110145</td>
<td><span style="color:#c0c4cc;">∅</span></td>
<td><span style="color:#c0c4cc;">∅</span></td>
</tr>
<tr><td>20</td>
<td>海鲜</td>
<td>&nbsp;浦东新区</td>
<td>336</td>
<td>7.5</td>
<td>7.5</td>
<td>7.3</td>
<td>121</td>
<td>上海市</td>
<td>121.9207952</td>
<td>30.90122055</td>
<td><span style="color:#c0c4cc;">∅</span></td>
<td><span style="color:#c0c4cc;">∅</span></td>
</tr>
<tr><td>21</td>
<td>疆菜</td>
<td>&nbsp;浦东新区</td>
<td>1</td>
<td>6.9</td>
<td>6.9</td>
<td>6.9</td>
<td>0</td>
<td>上海市</td>
<td>121.9206714</td>
<td>30.90034319</td>
<td><span style="color:#c0c4cc;">∅</span></td>
<td><span style="color:#c0c4cc;">∅</span></td>
</tr>
<tr><td>22</td>
<td>北菜</td>
<td>&nbsp;浦东新区</td>
<td>0</td>
<td>0</td>
<td>0</td>
<td>0</td>
<td>0</td>
<td>上海市</td>
<td>121.9205592</td>
<td>30.90399516</td>
<td><span style="color:#c0c4cc;">∅</span></td>
<td><span style="color:#c0c4cc;">∅</span></td>
</tr>
<tr><td>23</td>
<td>北菜</td>
<td>&nbsp;浦东新区</td>
<td>0</td>
<td>0</td>
<td>0</td>
<td>0</td>
<td>0</td>
<td>上海市</td>
<td>121.9205592</td>
<td>30.90399516</td>
<td><span style="color:#c0c4cc;">∅</span></td>
<td><span style="color:#c0c4cc;">∅</span></td>
</tr>
<tr><td>24</td>
<td>浙菜</td>
<td>&nbsp;浦东新区</td>
<td>302</td>
<td>7.2</td>
<td>7</td>
<td>6.8</td>
<td>75</td>
<td>上海市</td>
<td>121.9204545</td>
<td>30.90105999</td>
<td><span style="color:#c0c4cc;">∅</span></td>
<td><span style="color:#c0c4cc;">∅</span></td>
</tr>
<tr><td>25</td>
<td>美食</td>
<td>&nbsp;浦东新区</td>
<td>1</td>
<td>7.2</td>
<td>6.8</td>
<td>6.8</td>
<td>0</td>
<td>上海市</td>
<td>121.9204545</td>
<td>30.90086311</td>
<td><span style="color:#c0c4cc;">∅</span></td>
<td><span style="color:#c0c4cc;">∅</span></td>
</tr>
<tr><td>26</td>
<td>快餐</td>
<td>&nbsp;浦东新区</td>
<td>10</td>
<td>7.5</td>
<td>7.5</td>
<td>7.6</td>
<td>0</td>
<td>上海市</td>
<td>121.9204375</td>
<td>30.90050434</td>
<td><span style="color:#c0c4cc;">∅</span></td>
<td><span style="color:#c0c4cc;">∅</span></td>
</tr>
<tr><td>27</td>
<td>浙菜</td>
<td>&nbsp;浦东新区</td>
<td>243</td>
<td>7.9</td>
<td>7.5</td>
<td>7.3</td>
<td>64</td>
<td>上海市</td>
<td>121.9203087</td>
<td>30.89958501</td>
<td><span style="color:#c0c4cc;">∅</span></td>
<td><span style="color:#c0c4cc;">∅</span></td>
</tr>
<tr><td>28</td>
<td>啡厅</td>
<td>&nbsp;浦东新区</td>
<td>121</td>
<td>6.6</td>
<td>6.9</td>
<td>6.6</td>
<td>55</td>
<td>上海市</td>
<td>121.9202718</td>
<td>30.89926423</td>
<td><span style="color:#c0c4cc;">∅</span></td>
<td><span style="color:#c0c4cc;">∅</span></td>
</tr>
<tr><td>29</td>
<td>快餐</td>
<td>&nbsp;浦东新区</td>
<td>41</td>
<td>6.5</td>
<td>6.5</td>
<td>6.5</td>
<td>28</td>
<td>上海市</td>
<td>121.9202159</td>
<td>30.89828986</td>
<td><span style="color:#c0c4cc;">∅</span></td>
<td><span style="color:#c0c4cc;">∅</span></td>
</tr>
<tr><td>30</td>
<td>料理</td>
<td>&nbsp;浦东新区</td>
<td>62</td>
<td>7.7</td>
<td>7.7</td>
<td>7.7</td>
<td>92</td>
<td>上海市</td>
<td>121.9202128</td>
<td>30.89952614</td>
<td><span style="color:#c0c4cc;">∅</span></td>
<td><span style="color:#c0c4cc;">∅</span></td>
</tr>
<tr><td>31</td>
<td>粤菜</td>
<td>&nbsp;浦东新区</td>
<td>115</td>
<td>6.2</td>
<td>6.3</td>
<td>6.4</td>
<td>77</td>
<td>上海市</td>
<td>121.9202088</td>
<td>30.89910439</td>
<td><span style="color:#c0c4cc;">∅</span></td>
<td><span style="color:#c0c4cc;">∅</span></td>
</tr>
<tr><td>32</td>
<td>火锅</td>
<td>&nbsp;浦东新区</td>
<td>259</td>
<td>6.8</td>
<td>6.9</td>
<td>6.8</td>
<td>92</td>
<td>上海市</td>
<td>121.9201878</td>
<td>30.89908143</td>
<td><span style="color:#c0c4cc;">∅</span></td>
<td><span style="color:#c0c4cc;">∅</span></td>
</tr>
<tr><td>33</td>
<td>湘菜</td>
<td>&nbsp;浦东新区</td>
<td>606</td>
<td>7.2</td>
<td>7.3</td>
<td>7.2</td>
<td>64</td>
<td>上海市</td>
<td>121.920108</td>
<td>30.89787322</td>
<td><span style="color:#c0c4cc;">∅</span></td>
<td><span style="color:#c0c4cc;">∅</span></td>
</tr>
<tr><td>34</td>
<td>浙菜</td>
<td>&nbsp;浦东新区</td>
<td>335</td>
<td>6.9</td>
<td>7.2</td>
<td>7.1</td>
<td>78</td>
<td>上海市</td>
<td>121.9197896</td>
<td>30.9052402</td>
<td><span style="color:#c0c4cc;">∅</span></td>
<td><span style="color:#c0c4cc;">∅</span></td>
</tr>
<tr><td>35</td>
<td>啡厅</td>
<td>&nbsp;浦东新区</td>
<td>13</td>
<td>7.5</td>
<td>7.5</td>
<td>7.5</td>
<td>0</td>
<td>上海市</td>
<td>121.9178506</td>
<td>30.88596736</td>
<td><span style="color:#c0c4cc;">∅</span></td>
<td><span style="color:#c0c4cc;">∅</span></td>
</tr>
<tr><td>36</td>
<td>本菜</td>
<td>&nbsp;浦东新区</td>
<td>0</td>
<td>0</td>
<td>0</td>
<td>0</td>
<td>0</td>
<td>上海市</td>
<td>121.9176016</td>
<td>30.88743572</td>
<td><span style="color:#c0c4cc;">∅</span></td>
<td><span style="color:#c0c4cc;">∅</span></td>
</tr>
<tr><td>37</td>
<td>美食</td>
<td>&nbsp;浦东新区</td>
<td>4</td>
<td>7.4</td>
<td>7.2</td>
<td>7.4</td>
<td>0</td>
<td>上海市</td>
<td>121.9170283</td>
<td>30.88354151</td>
<td><span style="color:#c0c4cc;">∅</span></td>
<td><span style="color:#c0c4cc;">∅</span></td>
</tr>
<tr><td>38</td>
<td>海鲜</td>
<td>&nbsp;浦东新区</td>
<td>43</td>
<td>7.3</td>
<td>7.3</td>
<td>7.4</td>
<td>95</td>
<td>上海市</td>
<td>121.9166172</td>
<td>30.88732165</td>
<td><span style="color:#c0c4cc;">∅</span></td>
<td><span style="color:#c0c4cc;">∅</span></td>
</tr>
<tr><td>39</td>
<td>粤菜</td>
<td>&nbsp;浦东新区</td>
<td>0</td>
<td>0</td>
<td>0</td>
<td>0</td>
<td>0</td>
<td>上海市</td>
<td>121.9166053</td>
<td>30.88634623</td>
<td><span style="color:#c0c4cc;">∅</span></td>
<td><span style="color:#c0c4cc;">∅</span></td>
</tr>
<tr><td>40</td>
<td>海鲜</td>
<td>&nbsp;浦东新区</td>
<td>9</td>
<td>7.4</td>
<td>7.6</td>
<td>7.6</td>
<td>0</td>
<td>上海市</td>
<td>121.9165933</td>
<td>30.88731568</td>
<td><span style="color:#c0c4cc;">∅</span></td>
<td><span style="color:#c0c4cc;">∅</span></td>
</tr>
<tr><td>41</td>
<td>快餐</td>
<td>&nbsp;浦东新区</td>
<td>6</td>
<td>7.7</td>
<td>7.4</td>
<td>7.7</td>
<td>0</td>
<td>上海市</td>
<td>121.9161286</td>
<td>30.88655751</td>
<td><span style="color:#c0c4cc;">∅</span></td>
<td><span style="color:#c0c4cc;">∅</span></td>
</tr>
<tr><td>42</td>
<td>疆菜</td>
<td>&nbsp;浦东新区</td>
<td>4</td>
<td>6</td>
<td>6</td>
<td>6</td>
<td>0</td>
<td>上海市</td>
<td>121.9161286</td>
<td>30.88655751</td>
<td><span style="color:#c0c4cc;">∅</span></td>
<td><span style="color:#c0c4cc;">∅</span></td>
</tr>
<tr><td>43</td>
<td>美食</td>
<td>&nbsp;浦东新区</td>
<td>19</td>
<td>7</td>
<td>6.9</td>
<td>7</td>
<td>52</td>
<td>上海市</td>
<td>121.9158999</td>
<td>30.88454487</td>
<td><span style="color:#c0c4cc;">∅</span></td>
<td><span style="color:#c0c4cc;">∅</span></td>
</tr>
<tr><td>44</td>
<td>川菜</td>
<td>&nbsp;浦东新区</td>
<td>8</td>
<td>7.2</td>
<td>7.2</td>
<td>7.3</td>
<td>0</td>
<td>上海市</td>
<td>121.9158867</td>
<td>30.88721432</td>
<td><span style="color:#c0c4cc;">∅</span></td>
<td><span style="color:#c0c4cc;">∅</span></td>
</tr>
<tr><td>45</td>
<td>火锅</td>
<td>&nbsp;浦东新区</td>
<td>483</td>
<td>8.4</td>
<td>8.3</td>
<td>8.4</td>
<td>94</td>
<td>上海市</td>
<td>121.9158867</td>
<td>30.88721432</td>
<td><span style="color:#c0c4cc;">∅</span></td>
<td><span style="color:#c0c4cc;">∅</span></td>
</tr>
<tr><td>46</td>
<td>火锅</td>
<td>&nbsp;浦东新区</td>
<td>9</td>
<td>7.4</td>
<td>7.1</td>
<td>7.1</td>
<td>0</td>
<td>上海市</td>
<td>121.9158867</td>
<td>30.88721432</td>
<td><span style="color:#c0c4cc;">∅</span></td>
<td><span style="color:#c0c4cc;">∅</span></td>
</tr>
<tr><td>47</td>
<td>助餐</td>
<td>&nbsp;浦东新区</td>
<td>60</td>
<td>7</td>
<td>7.7</td>
<td>7.6</td>
<td>282</td>
<td>上海市</td>
<td>121.9158867</td>
<td>30.88721432</td>
<td><span style="color:#c0c4cc;">∅</span></td>
<td><span style="color:#c0c4cc;">∅</span></td>
</tr>
<tr><td>48</td>
<td>烧烤</td>
<td>&nbsp;浦东新区</td>
<td>0</td>
<td>0</td>
<td>0</td>
<td>0</td>
<td>0</td>
<td>上海市</td>
<td>121.9158867</td>
<td>30.88721432</td>
<td><span style="color:#c0c4cc;">∅</span></td>
<td><span style="color:#c0c4cc;">∅</span></td>
</tr>
<tr><td>49</td>
<td>美食</td>
<td>&nbsp;浦东新区</td>
<td>13</td>
<td>7.5</td>
<td>7.5</td>
<td>7.5</td>
<td>0</td>
<td>上海市</td>
<td>121.9158867</td>
<td>30.88721432</td>
<td><span style="color:#c0c4cc;">∅</span></td>
<td><span style="color:#c0c4cc;">∅</span></td>
</tr>
<tr><td>50</td>
<td>啡厅</td>
<td>&nbsp;浦东新区</td>
<td>166</td>
<td>7</td>
<td>7.6</td>
<td>6.9</td>
<td>81</td>
<td>上海市</td>
<td>121.9158867</td>
<td>30.88721432</td>
<td><span style="color:#c0c4cc;">∅</span></td>
<td><span style="color:#c0c4cc;">∅</span></td>
</tr>
</tbody></table></div>

### 表 2：清洗后数据前 50 行

<div class="sample-table-wrap">
<table class="sample-table">
<colgroup><col style="width:4%"><col style="width:9%"><col style="width:12%"><col style="width:9%"><col style="width:8%"><col style="width:8%"><col style="width:8%"><col style="width:10%"><col style="width:16%"><col style="width:16%"></colgroup>
<colgroup><col style="width:4%"><col style="width:9%"><col style="width:12%"><col style="width:9%"><col style="width:8%"><col style="width:8%"><col style="width:8%"><col style="width:10%"><col style="width:16%"><col style="width:16%"></colgroup>
<thead><tr>
<th>#</th>
<th>类别</th>
<th>行政区</th>
<th>点评数</th>
<th>口味</th>
<th>环境</th>
<th>服务</th>
<th>人均消费</th>
<th>Lng</th>
<th>Lat</th>
</tr></thead><tbody>
<tr><td>1</td>
<td>烧烤</td>
<td>浦东新区</td>
<td>176</td>
<td>8.0</td>
<td>8.6</td>
<td>7.9</td>
<td>124</td>
<td>121.9678597</td>
<td>30.88447665</td>
</tr>
<tr><td>2</td>
<td>美食</td>
<td>闵行区</td>
<td>2</td>
<td>6.1</td>
<td>6.5</td>
<td>6.3</td>
<td>0</td>
<td>121.9677809</td>
<td>30.88381825</td>
</tr>
<tr><td>3</td>
<td>粤菜</td>
<td>浦东新区</td>
<td>141</td>
<td>6.7</td>
<td>7.2</td>
<td>6.6</td>
<td>141</td>
<td>121.933142</td>
<td>30.89322409</td>
</tr>
<tr><td>4</td>
<td>海鲜</td>
<td>浦东新区</td>
<td>76</td>
<td>7.2</td>
<td>7.2</td>
<td>7.3</td>
<td>148</td>
<td>121.9260623</td>
<td>30.89986826</td>
</tr>
<tr><td>5</td>
<td>烧烤</td>
<td>浦东新区</td>
<td>600</td>
<td>7.2</td>
<td>7.6</td>
<td>7.0</td>
<td>143</td>
<td>121.9258774</td>
<td>30.90109977</td>
</tr>
<tr><td>6</td>
<td>本菜</td>
<td>嘉定区</td>
<td>69</td>
<td>8.2</td>
<td>8.9</td>
<td>8.4</td>
<td>66</td>
<td>121.925866</td>
<td>30.90638367</td>
</tr>
<tr><td>7</td>
<td>浙菜</td>
<td>浦东新区</td>
<td>21</td>
<td>7.0</td>
<td>7.0</td>
<td>6.9</td>
<td>146</td>
<td>121.9235668</td>
<td>30.90046394</td>
</tr>
<tr><td>8</td>
<td>海鲜</td>
<td>浦东新区</td>
<td>46</td>
<td>6.1</td>
<td>6.2</td>
<td>6.0</td>
<td>77</td>
<td>121.9226238</td>
<td>30.89948559</td>
</tr>
<tr><td>9</td>
<td>烧烤</td>
<td>浦东新区</td>
<td>4</td>
<td>6.9</td>
<td>6.9</td>
<td>6.9</td>
<td>0</td>
<td>121.9225918</td>
<td>30.89900991</td>
</tr>
<tr><td>10</td>
<td>浙菜</td>
<td>浦东新区</td>
<td>54</td>
<td>7.1</td>
<td>7.1</td>
<td>7.0</td>
<td>50</td>
<td>121.9225027</td>
<td>30.90187732</td>
</tr>
<tr><td>11</td>
<td>快餐</td>
<td>浦东新区</td>
<td>50</td>
<td>6.8</td>
<td>7.0</td>
<td>6.9</td>
<td>31</td>
<td>121.9220313</td>
<td>30.89896156</td>
</tr>
<tr><td>12</td>
<td>西餐</td>
<td>浦东新区</td>
<td>1321</td>
<td>8.5</td>
<td>8.3</td>
<td>7.8</td>
<td>70</td>
<td>121.9218625</td>
<td>30.89883681</td>
</tr>
<tr><td>13</td>
<td>西餐</td>
<td>浦东新区</td>
<td>636</td>
<td>7.6</td>
<td>9.1</td>
<td>8.0</td>
<td>68</td>
<td>121.921295</td>
<td>30.89840868</td>
</tr>
<tr><td>14</td>
<td>西餐</td>
<td>浦东新区</td>
<td>4</td>
<td>7.1</td>
<td>7.1</td>
<td>7.1</td>
<td>0</td>
<td>121.921241</td>
<td>30.89865659</td>
</tr>
<tr><td>15</td>
<td>粤菜</td>
<td>浦东新区</td>
<td>1421</td>
<td>7.4</td>
<td>7.7</td>
<td>7.5</td>
<td>108</td>
<td>121.9211199</td>
<td>30.90117024</td>
</tr>
<tr><td>16</td>
<td>料理</td>
<td>浦东新区</td>
<td>251</td>
<td>7.7</td>
<td>7.4</td>
<td>7.8</td>
<td>83</td>
<td>121.9209531</td>
<td>30.90110145</td>
</tr>
<tr><td>17</td>
<td>海鲜</td>
<td>浦东新区</td>
<td>336</td>
<td>7.5</td>
<td>7.5</td>
<td>7.3</td>
<td>121</td>
<td>121.9207952</td>
<td>30.90122055</td>
</tr>
<tr><td>18</td>
<td>疆菜</td>
<td>浦东新区</td>
<td>1</td>
<td>6.9</td>
<td>6.9</td>
<td>6.9</td>
<td>0</td>
<td>121.9206714</td>
<td>30.90034319</td>
</tr>
<tr><td>19</td>
<td>北菜</td>
<td>浦东新区</td>
<td>0</td>
<td>7.2</td>
<td>7.1</td>
<td>7.1</td>
<td>0</td>
<td>121.9205592</td>
<td>30.90399516</td>
</tr>
<tr><td>20</td>
<td>浙菜</td>
<td>浦东新区</td>
<td>302</td>
<td>7.2</td>
<td>7.0</td>
<td>6.8</td>
<td>75</td>
<td>121.9204545</td>
<td>30.90105999</td>
</tr>
<tr><td>21</td>
<td>美食</td>
<td>浦东新区</td>
<td>1</td>
<td>7.2</td>
<td>6.8</td>
<td>6.8</td>
<td>0</td>
<td>121.9204545</td>
<td>30.90086311</td>
</tr>
<tr><td>22</td>
<td>快餐</td>
<td>浦东新区</td>
<td>10</td>
<td>7.5</td>
<td>7.5</td>
<td>7.6</td>
<td>0</td>
<td>121.9204375</td>
<td>30.90050434</td>
</tr>
<tr><td>23</td>
<td>浙菜</td>
<td>浦东新区</td>
<td>243</td>
<td>7.9</td>
<td>7.5</td>
<td>7.3</td>
<td>64</td>
<td>121.9203087</td>
<td>30.89958501</td>
</tr>
<tr><td>24</td>
<td>啡厅</td>
<td>浦东新区</td>
<td>121</td>
<td>6.6</td>
<td>6.9</td>
<td>6.6</td>
<td>55</td>
<td>121.9202718</td>
<td>30.89926423</td>
</tr>
<tr><td>25</td>
<td>快餐</td>
<td>浦东新区</td>
<td>41</td>
<td>6.5</td>
<td>6.5</td>
<td>6.5</td>
<td>28</td>
<td>121.9202159</td>
<td>30.89828986</td>
</tr>
<tr><td>26</td>
<td>料理</td>
<td>浦东新区</td>
<td>62</td>
<td>7.7</td>
<td>7.7</td>
<td>7.7</td>
<td>92</td>
<td>121.9202128</td>
<td>30.89952614</td>
</tr>
<tr><td>27</td>
<td>粤菜</td>
<td>浦东新区</td>
<td>115</td>
<td>6.2</td>
<td>6.3</td>
<td>6.4</td>
<td>77</td>
<td>121.9202088</td>
<td>30.89910439</td>
</tr>
<tr><td>28</td>
<td>火锅</td>
<td>浦东新区</td>
<td>259</td>
<td>6.8</td>
<td>6.9</td>
<td>6.8</td>
<td>92</td>
<td>121.9201878</td>
<td>30.89908143</td>
</tr>
<tr><td>29</td>
<td>湘菜</td>
<td>浦东新区</td>
<td>606</td>
<td>7.2</td>
<td>7.3</td>
<td>7.2</td>
<td>64</td>
<td>121.920108</td>
<td>30.89787322</td>
</tr>
<tr><td>30</td>
<td>浙菜</td>
<td>浦东新区</td>
<td>335</td>
<td>6.9</td>
<td>7.2</td>
<td>7.1</td>
<td>78</td>
<td>121.9197896</td>
<td>30.9052402</td>
</tr>
<tr><td>31</td>
<td>啡厅</td>
<td>浦东新区</td>
<td>13</td>
<td>7.5</td>
<td>7.5</td>
<td>7.5</td>
<td>0</td>
<td>121.9178506</td>
<td>30.88596736</td>
</tr>
<tr><td>32</td>
<td>本菜</td>
<td>浦东新区</td>
<td>0</td>
<td>7.2</td>
<td>7.1</td>
<td>7.1</td>
<td>0</td>
<td>121.9176016</td>
<td>30.88743572</td>
</tr>
<tr><td>33</td>
<td>美食</td>
<td>浦东新区</td>
<td>4</td>
<td>7.4</td>
<td>7.2</td>
<td>7.4</td>
<td>0</td>
<td>121.9170283</td>
<td>30.88354151</td>
</tr>
<tr><td>34</td>
<td>海鲜</td>
<td>浦东新区</td>
<td>43</td>
<td>7.3</td>
<td>7.3</td>
<td>7.4</td>
<td>95</td>
<td>121.9166172</td>
<td>30.88732165</td>
</tr>
<tr><td>35</td>
<td>粤菜</td>
<td>浦东新区</td>
<td>0</td>
<td>7.2</td>
<td>7.1</td>
<td>7.1</td>
<td>0</td>
<td>121.9166053</td>
<td>30.88634623</td>
</tr>
<tr><td>36</td>
<td>海鲜</td>
<td>浦东新区</td>
<td>9</td>
<td>7.4</td>
<td>7.6</td>
<td>7.6</td>
<td>0</td>
<td>121.9165933</td>
<td>30.88731568</td>
</tr>
<tr><td>37</td>
<td>快餐</td>
<td>浦东新区</td>
<td>6</td>
<td>7.7</td>
<td>7.4</td>
<td>7.7</td>
<td>0</td>
<td>121.9161286</td>
<td>30.88655751</td>
</tr>
<tr><td>38</td>
<td>疆菜</td>
<td>浦东新区</td>
<td>4</td>
<td>6.0</td>
<td>6.0</td>
<td>6.0</td>
<td>0</td>
<td>121.9161286</td>
<td>30.88655751</td>
</tr>
<tr><td>39</td>
<td>美食</td>
<td>浦东新区</td>
<td>19</td>
<td>7.0</td>
<td>6.9</td>
<td>7.0</td>
<td>52</td>
<td>121.9158999</td>
<td>30.88454487</td>
</tr>
<tr><td>40</td>
<td>川菜</td>
<td>浦东新区</td>
<td>8</td>
<td>7.2</td>
<td>7.2</td>
<td>7.3</td>
<td>0</td>
<td>121.9158867</td>
<td>30.88721432</td>
</tr>
<tr><td>41</td>
<td>火锅</td>
<td>浦东新区</td>
<td>483</td>
<td>8.4</td>
<td>8.3</td>
<td>8.4</td>
<td>94</td>
<td>121.9158867</td>
<td>30.88721432</td>
</tr>
<tr><td>42</td>
<td>助餐</td>
<td>浦东新区</td>
<td>60</td>
<td>7.0</td>
<td>7.7</td>
<td>7.6</td>
<td>282</td>
<td>121.9158867</td>
<td>30.88721432</td>
</tr>
<tr><td>43</td>
<td>烧烤</td>
<td>浦东新区</td>
<td>0</td>
<td>7.2</td>
<td>7.1</td>
<td>7.1</td>
<td>0</td>
<td>121.9158867</td>
<td>30.88721432</td>
</tr>
<tr><td>44</td>
<td>美食</td>
<td>浦东新区</td>
<td>13</td>
<td>7.5</td>
<td>7.5</td>
<td>7.5</td>
<td>0</td>
<td>121.9158867</td>
<td>30.88721432</td>
</tr>
<tr><td>45</td>
<td>啡厅</td>
<td>浦东新区</td>
<td>166</td>
<td>7.0</td>
<td>7.6</td>
<td>6.9</td>
<td>81</td>
<td>121.9158867</td>
<td>30.88721432</td>
</tr>
<tr><td>46</td>
<td>助餐</td>
<td>浦东新区</td>
<td>25</td>
<td>6.6</td>
<td>7.1</td>
<td>7.2</td>
<td>77</td>
<td>121.9157347</td>
<td>30.88749229</td>
</tr>
<tr><td>47</td>
<td>龙虾</td>
<td>浦东新区</td>
<td>0</td>
<td>7.2</td>
<td>7.1</td>
<td>7.1</td>
<td>0</td>
<td>121.9157347</td>
<td>30.88749229</td>
</tr>
<tr><td>48</td>
<td>北菜</td>
<td>浦东新区</td>
<td>3</td>
<td>7.2</td>
<td>7.0</td>
<td>7.2</td>
<td>0</td>
<td>121.9156478</td>
<td>30.88716355</td>
</tr>
<tr><td>49</td>
<td>料理</td>
<td>浦东新区</td>
<td>2</td>
<td>7.0</td>
<td>7.0</td>
<td>7.0</td>
<td>39</td>
<td>121.9156478</td>
<td>30.88716355</td>
</tr>
<tr><td>50</td>
<td>西餐</td>
<td>浦东新区</td>
<td>5</td>
<td>7.5</td>
<td>7.5</td>
<td>7.7</td>
<td>0</td>
<td>121.9156478</td>
<td>30.88716355</td>
</tr>
</tbody></table></div>

## 六、延伸小结：清洗后的上海餐饮数据看到了什么

基于清洗后的上海餐饮样本（参考清洗表 64,028 条口径汇总）进一步统计，可以得到几个直观结论：

1. **空间与品类格局**：浦东新区商户数量最多（9,244 家，占 14.44%）；品类上快餐（16.78%）和甜点（12.67%）最常见，火锅、本帮菜兼顾热度与高评分。
2. **人均消费要分口径**：含 0 元时全量均值仅 38.77 元，而剔除未收录的 0 元后，非零人均消费均值为 **71.21 元**、中位数 **45 元**，中心城区（黄浦、长宁、卢湾、静安）消费水平明显更高。
3. **口碑分布集中**：口味评分集中在 7～8 分（约 70.65%），价格与口味的相关系数约 0.39，属于中等正相关，并非越贵就一定越好吃。

<div class="chart-grid">
  <div id="chart-district" class="chart-box"></div>
  <div id="chart-category" class="chart-box"></div>
  <div id="chart-dist" class="chart-box"></div>
  <div id="chart-score" class="chart-box"></div>
</div>

<script src="/js/echarts.min.js"></script>
<script>
(function () {
  function makeChart(id, option) {
    var el = document.getElementById(id);
    if (!el || typeof echarts === 'undefined') return;
    var chart = echarts.init(el);
    chart.setOption(option);
    window.addEventListener('resize', function () { chart.resize(); });
  }
  makeChart('chart-district', {
    title: { text: '各区商户数与非零人均消费', left: 'center', textStyle: { fontSize: 13 } },
    tooltip: { trigger: 'axis' },
    grid: { left: '12%', right: '10%', bottom: '20%', top: '20%' },
    xAxis: { type: 'category', data: ['浦东新区','闵行区','松江区','宝山区','嘉定区','徐汇区','杨浦区','普陀区','长宁区','青浦区','闸北区','黄浦区','虹口区','静安区','卢湾区'], axisLabel: { fontSize: 10, rotate: 40 } },
    yAxis: [{ type: 'value', name: '家', nameTextStyle:{fontSize:10} }, { type: 'value', name: '元', nameTextStyle:{fontSize:10} }],
    series: [
      { name: '商户数', type: 'bar', data: [9244,6792,5250,5061,4916,4491,4068,3799,3698,3144,3122,2946,2878,2477,2121], itemStyle: { color: '#42A5F5' } },
      { name: '非零人均', type: 'line', yAxisIndex: 1, data: [76.6,70.5,51.4,55.5,55.2,80.1,57.8,59.3,96.6,54.8,57.4,98.4,62.3,91.1,95.6], itemStyle: { color: '#EF5350' } }
    ]
  });
  makeChart('chart-category', {
    title: { text: '主要品类商户数与口味均值', left: 'center', textStyle: { fontSize: 13 } },
    tooltip: { trigger: 'axis' },
    grid: { left: '12%', right: '10%', bottom: '20%', top: '20%' },
    xAxis: { type: 'category', data: ['快餐','甜点','美食','浙菜','咖啡','川菜','西餐','火锅','烧烤','本帮菜'], axisLabel: { fontSize: 10, rotate: 30 } },
    yAxis: [{ type: 'value', name: '家', nameTextStyle:{fontSize:10} }, { type: 'value', name: '分', min: 7, max: 8, nameTextStyle:{fontSize:10} }],
    series: [
      { name: '数量', type: 'bar', data: [10744,8115,6290,5615,3900,3868,3762,3505,3061,2241], itemStyle: { color: '#66BB6A' } },
      { name: '口味', type: 'line', yAxisIndex: 1, data: [7.31,7.39,7.22,7.32,7.45,7.28,7.58,7.65,7.34,7.73], itemStyle: { color: '#FFA726' } }
    ]
  });
  makeChart('chart-dist', {
    title: { text: '人均消费分段分布', left: 'center', textStyle: { fontSize: 13 } },
    tooltip: { trigger: 'item', formatter: '{b}: {c}家 ({d}%)' },
    series: [{
      type: 'pie', radius: ['20%', '42%'], center: ['50%', '54%'],
      label: { fontSize: 10 },
      data: [
        { value: 29166, name: '0元未收录' }, { value: 12064, name: '1-30元' },
        { value: 6814, name: '31-50元' }, { value: 6418, name: '51-80元' },
        { value: 3285, name: '81-100元' }, { value: 3516, name: '101-150元' },
        { value: 2650, name: '151元以上' }
      ]
    }]
  });
  makeChart('chart-score', {
    title: { text: '口味/环境/服务评分占比(%)', left: 'center', textStyle: { fontSize: 13 } },
    tooltip: { trigger: 'axis' },
    legend: { bottom: 0, textStyle: { fontSize: 10 } },
    grid: { left: '10%', right: '6%', bottom: '20%', top: '20%' },
    xAxis: { type: 'category', data: ['6分以下','6-7分','7-8分','8-9分','9分以上'], axisLabel: { fontSize: 10 } },
    yAxis: { type: 'value' },
    series: [
      { name: '口味', type: 'bar', data: [0.10, 15.58, 70.65, 12.19, 1.48], itemStyle: { color: '#EF5350' } },
      { name: '环境', type: 'bar', data: [0.32, 20.28, 65.77, 11.42, 2.21], itemStyle: { color: '#42A5F5' } },
      { name: '服务', type: 'bar', data: [0.27, 19.00, 68.04, 10.75, 1.94], itemStyle: { color: '#66BB6A' } }
    ]
  });
})();
</script>
