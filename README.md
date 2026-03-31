# DOE 三因素利润归因演示

打开 [index.html](./index.html) 即可查看静态演示页。

页面内容：

- 三因素 DOE 方法说明
- 情景按钮与拖拽式事件时间线
- 第 12 月与第 14 月的累计 DOE 卡片
- 累计 DOE 曲线图
- 单位准备金与实际状态轨迹图
- MTD / YTD 月度台账

内置示例：

- 情景一：期间无事故
- 情景二：第 10 月退保
- 情景三：第 10 月死亡
- 情景四：第 10 月重疾

当前模型假设：

- DOE driver 只有死亡、重疾、退保
- 事件发生后，保单退出后续 DOE 计算
- YTD 由各月 MTD 累加而成，不在后续评估时点重估历史事件

Excel 模板：

- [DOE_profit_attribution_template.xlsx](./DOE_profit_attribution_template.xlsx)
- [generate_doe_excel.py](./generate_doe_excel.py)

Excel 模板说明：

- `Dashboard`：输入区 + 输出区
- `Calc`：按月锁定 DOE 的底层计算台账
- `Lists`：下拉选项

输入项：

- 事件类型：`none / death / ci / lapse`
- 事件月份
- 统计起始月
- 统计终止月
- 展示月份数

输出项：

- Selected Interval 主 DOE
- Selected Interval Memo
- YTD 主 DOE
- YTD Memo
- 前 N 月月度明细与图表
