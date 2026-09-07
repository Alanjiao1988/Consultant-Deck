# Visual System & Layout Hierarchy Specification

本文档定义 consulting-deck 的核心视觉体系、版式骨架、功能带几何基准与排版安全约束。视觉服从信息架构：所有页面必须服务于证据链与高管决策，图元保持 PowerPoint 原生可编辑，字体严格采用 DrawingML 双字体（西文 Arial + 中文 Microsoft YaHei）。

---

## 1. 画布与全局几何基准（Canvas & Geometry Baseline）

| 维度 / 区域 | 物理尺寸（cm） | 来源 / Token | 视觉说明 |
|---|---|---|---|
| 画布尺寸 | 33.87 × 19.05 | `SLIDE_W`, `SLIDE_H` | 标准 16:9 宽屏比例 |
| 左右边距 | 1.2（左 / 右） | `MARGIN_L`, `MARGIN_R` | 确保在宽屏显示器与打印时不留切边 |
| 可用内容宽度 | 31.47 | `CONTENT_W` | `SLIDE_W - MARGIN_L - MARGIN_R` |
| 顶部页边距 | 1.0 | `TITLE_Y` | Action Title 起始 Y 轴坐标 |
| 底部页脚基线 | 18.15 | `FOOTER_Y` | 来源行与页码统一顶部基线 |
| 页脚高度 | 0.55 | `FOOTER_H` | 距离画布底部预留 0.35 cm 安全边缘 |

---

## 2. 功能带分层与排版防重叠规则（Functional Bands & Anti-Collision）

页面自上而下严格划分为三个物理不相交的功能带：**导航/标题带**、**分析/展品带**、**页脚/来源带**。

### 2.1 Action Title & Kicker 功能带
Action Title 是核心论证的结论陈述（非主题短语），支持单行与双行，严禁超过两行。

- **字号约束**：严格限定为 18–20 pt（默认 19 pt，`PRIMARY` 颜色 `#1F3864`），加粗。
- **单行标题预算**：高度为 `1.30 cm`（`TITLE_H`），覆盖区间 `[1.00, 2.30] cm`。
- **双行标题预算**：高度为 `1.85 cm`（`TITLE_H_TWO_LINE`），覆盖区间 `[1.00, 2.85] cm`；标题文本框使用零内边距，为 18–20pt 双行文字预留空间。
- **超行阻断**：若标题根据真实可用宽度估算超过 2 行，必须在修改幻灯片前抛出 `ValueError`，强制精简或拆页，严禁静默截断或缩小字号。
- **Kicker（前导/阶段标签）**：
  * 单行标题下：Kicker 位于 `Y = 2.35 cm`，保留原有 `0.60 cm` 高度。
  * 双行标题下：Kicker 动态顺延至 `Y = 1.0 + 1.85 + 0.20 = 3.05 cm`，覆盖区间 `[3.05, 3.65] cm`。
  * Kicker 与 Tracker 使用单行预算；超量时在添加任何图形前明确报错，不把细节挤入导航带。
- **Tracker（右上角分类胶囊）**：
  * 预留宽度 `5.4 cm`（`tracker_width`）+ 间距 `0.6 cm`（`tracker_gap`）= `6.0 cm`。
  * 存在 Tracker 时，标题宽度避让为 `CONTENT_W - 6.0 = 25.47 cm`；无 Tracker 时使用完整 `CONTENT_W = 31.47 cm`。

### 2.2 动态 Content Top 判定规则
分析/展品带的起始 Y 坐标必须物理低于标题带，杜绝硬编码 2.8 / 3.2 掩盖重叠：

```python
content_top(has_kicker=False, two_line=False)  # 2.60 cm
content_top(has_kicker=True,  two_line=False)  # 3.20 cm
content_top(has_kicker=False, two_line=True)   # 3.25 cm
content_top(has_kicker=True,  two_line=True)   # 3.90 cm
```

这些结果由当前 token 计算，不是硬编码常量。也可传入 `title` 自动估算行数；存在 Tracker 时须同时传入相同的 `tracker` 或 `usable_width`，避免使用错误的标题宽度。

### 2.3 Footer 功能带
页脚承载数据来源（Source）与页码（Page Number），支持咨询交付物的可追溯性。

- **水平带宽最大化**：
  * 页码位于右边界：`X = 31.67 cm`，宽 `1.0 cm`，右对齐。
  * 带页码时来源行宽度为 `30.12 cm`（`31.67 - 1.2 - 0.35`）；实际容纳量取决于文字、字号和字体，不以固定字符数承诺适配。
- **前缀幂等性**：自动识别并复用已存在的 `来源：`、`来源:` 或 `Source:`，避免产生 `来源：来源：` 等格式瑕疵。
- **高对比度色彩**：来源行与页码统一采用 `GRAY_2`（`#595959`），取代低对比度浅灰（`#A6A6A6`）。
- **单行与超量阻断**：页脚固定为单行（高度 0.55 cm，字号 8 pt）。若来源内容超出单行容量，必须在修改幻灯片前抛出 `ValueError`，明确要求调用方精简引用或将测算明细移至 Appendix，严禁字体缩小。

---

## 3. 标准布局槽位（Layout Skeletons）

为避免调用方随意手写魔法数字导致页面抖动，`consulting_layouts.py` 提供闭合纯几何槽位函数：

### 3.1 等分 / 比例双栏（`two_column_layout`）
- **函数签名**：`two_column_layout(content_top_y=None, gap=None, ratio=0.5, bottom_y=None, left_margin=None, slide_width=None)`；默认 gap 从 token 读取。
- **算术闭合性**：
  * 左栏：`x1 = MARGIN_L` (1.2 cm)
  * 右栏：`x2 = MARGIN_L + w1 + gap`
  * 边界：`x2 + w2 == SLIDE_W - MARGIN_R` (32.67 cm)，零累积误差。
- **典型应用**：方案对比（Before vs After）、情景分析（Base Case vs Bull Case）、图表并列。

### 3.2 展品 + 洞察轨（`insight_rail_layout`）
- **函数签名**：`insight_rail_layout(content_top_y=None, rail_w=8.5, gap=None, bottom_y=None, left_margin=None, slide_width=None)`。
- **主次层级**：
  * 左侧主展品区：`main_w = CONTENT_W - rail_w - gap` (默认 22.37 cm)，承载复杂图表、高密数据表或架构图。
  * 右侧洞察轨：`rail_w = 8.5 cm`，起始 `rail_x = 24.17 cm`，承载 2–4 条带量化证据的 Takeaway/Implication。
- **边界保证**：`rail_x + rail_w == 32.67 cm`，右侧完全对齐右边距。

---

## 4. Executive Summary 垂直预算与流式排版

`exec_summary_block` 严格执行“预先容量预算”：
1. **Mutation 前校验**：遍历所有 Block（Pill 胶囊 + 结论句 + 支撑要点），计算累计渲染高度与间距（`gap_block = 0.4 cm`）。若 `start_y + total_h > 17.80 cm`（距离页脚保留 0.35 cm 安全间隙），立即抛错阻断，不产生半成品残缺形状。
2. **段落级动态避让**：根据结论句与要点文字实际估算行数，动态递增 Y 轴位移，杜绝由于多行文字引起的文本框纵向重叠与压盖。
3. **字号层级**：
   - 胶囊标签：10 pt，加粗，`PRIMARY`；
   - 结论句：12 pt，加粗，`GRAY_TEXT`（#333333）；
   - 支撑要点：10.5 pt，`GRAY_2`（#595959），减号引导。

## 5. 图元与最终渲染边界

`x/y/w/h` 是组件的完整占用区，包含标签、注释和内部留白。容量不足时由调用方扩大区域或拆页，不截断证据或返回半成品。组合图保留两张原生可编辑 chart，但显式对齐内部绘图区与分类间距，并禁止相互重叠的自动标题。

功能带文字显式使用 TOP 锚点；胶囊与架构节点按容器中线居中。高行高、短内容的指标表可显式设置 `dense_table(..., vertical_anchor=MSO_ANCHOR.MIDDLE)`，使文字位于填充区域中部；文本密集表省略该参数即可保留原有样式，不强迫不同长度段落的首行对齐方式改变。

Harvey ball、带负值的瀑布图和节点布局需要几何回归；chart XML 也需要显式的 Arial + Microsoft YaHei。地图布局保留完整洞察和决策，标签避让全部标记；地图 caveat/来源为 8pt，短注释采用图表标注角色。

`text_metrics.py` 是共享估算，不是像素级保证。不能只根据字符数、相同外框或自动 QA 无 findings 就宣称视觉完全正确；必须查看真实渲染，尤其是双行标题、组合图点位、地图标签和图表字体。
