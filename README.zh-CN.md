# Basket & Co.

超市购物篮数据管理与分析系统

WM9QF-15 Programming for Artificial Intelligence 个人作业

[English](README.md)

## 1. 安装

解压项目，在包含 `web_app.py` 和 `requirements.txt` 的目录打开终端。使用 **Python 3.12**。SQLite 随 Python 提供，网页使用 Flask，图表由 Matplotlib 生成。

**Windows（PowerShell）**

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe .\web_app.py
```

**macOS 或 Linux**

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python web_app.py
```

## 2. 打开网页

服务启动后，打开 [http://127.0.0.1:8765/](http://127.0.0.1:8765/)。系统使用 `data/supermarket.sqlite3`。如果首页没有数据，打开 **Manage data → Import dataset**，将文件选择框留空后提交。系统会导入随项目提供的 `data/Supermarket_dataset_PAI.csv`。按 **Ctrl+C** 停止服务。

如果 8765 端口已被占用，在启动命令末尾加 `--port 8766`，再打开 [http://127.0.0.1:8766/](http://127.0.0.1:8766/)。如需单独试用增删改，在启动命令末尾加 `--db data/assessment-demo.sqlite3`，再在 **Manage data** 导入数据。若要覆盖已有数据，需勾选 **Replace current records and manual changes**。

## 3. 快速验收

| 页面 | 操作 | 导入随项目提供的 CSV 后的预期结果 |
| --- | --- | --- |
| **Overview** | 检查首页总览。 | 38,765 件商品、14,963 个购物篮、3,898 位会员、167 种商品。 |
| **Transactions** | 会员输入 `1808`，商品输入 `candy`，起止日期都设为 `2015-07-21`。 | 1 条商品明细，数量为 1。**Download CSV** 导出这一条。 |
| **Recommendations** | 输入 `whole milk`，点击 **Find product pairings**。 | 与 `other vegetables` 同篮 222 次，排第一。`rolls/buns` 同篮 209 次，排第二。全局第一的组合是 `other vegetables` 和 `whole milk`。 |
| **Reports** | 查看图表，在 **Member purchases** 下查 `1808`。 | 三张图。该会员有 4 个购物篮，共购买 10 件商品。 |
| **Manage data** | 点击 **Download cleaned CSV**。 | 共导出 38,006 条购物篮商品明细，`quantity` 列合计 38,765。 |

购物篮以会员编号和日期定义。同篮重复商品计入购买数量。计算推荐时，每对商品在同一篮子中最多计一次共现。

## 4. 命令行入口

在项目根目录使用同一个虚拟环境运行以下命令。

```powershell
.\.venv\Scripts\python.exe .\main.py
.\.venv\Scripts\python.exe .\item_recommendations.py --sample --pairs
.\.venv\Scripts\python.exe .\update_basket.py
```

macOS 或 Linux 上分别使用 `.venv/bin/python main.py`、`.venv/bin/python item_recommendations.py --sample --pairs` 和 `.venv/bin/python update_basket.py`。

菜单中，**1** 用于导入，**2** 用于筛选，**3–5** 用于管理篮子里的商品，**6–9** 用于查看统计和推荐，**10–12** 用于生成图表和导出 CSV。可以给 `main.py` 加 `--db ":memory:"` 使用临时数据库，再选 **1** 并按回车导入 CSV。小样本的商品组合排行应为 `[('bread', 'milk', 2), ('eggs', 'milk', 1)]`。增删改演示脚本使用独立的内存数据库。

## 5. 自动化测试

安装依赖后，在项目根目录运行：

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

macOS 或 Linux 上使用 `.venv/bin/python -m unittest discover -s tests -v`。九个测试均使用临时数据库，覆盖删除、事务回滚、CSV 导入、筛选及含撇号的商品名、输入校验、推荐、图表和筛选导出。

## 6. 文件和运行证据

| 位置 | 内容 |
| --- | --- |
| `*.py`、`web/`、`requirements.txt` | Python 源码、网页文件和依赖。解压后请保留目录结构。 |
| `data/Supermarket_dataset_PAI.csv`、`schema.sql` | 原始数据和建表脚本。系统可以用它们重建 SQLite 数据库。 |
| [图表](outputs/charts/)及[清洗后的 CSV](outputs/cleaned_basket_items.csv) | 三张统计图和完整导出数据。 |
| [验收记录](outputs/evidence/verification.md) | 实际测试结果、示例 SQL 及输出、网页和终端运行截图。 |

首页布局参考了 [Tesco Groceries](https://www.tesco.com/shop/en-GB/)。首页照片使用 ImageGen 为本项目生成。
