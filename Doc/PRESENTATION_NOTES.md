# December 2 Presentation Notes

## Show the repository README

Start with the title, question, Method, and Expected Results. If time remains, scroll to Current Progress. The professor allows only the GitHub repository; the full Word plan is supporting documentation, not a slide deck.

## Approximately one minute

> Hi, I’m Char Song. My project builds on the kinetic-energy coloring idea from Assignment 7. I want to understand how often we should save an MD trajectory. Saving fewer snapshots reduces data, but may hide fast changes. I will use the course MD code to generate a dense reference and compare sampling intervals while keeping the integration timestep fixed. My programs will measure missed kinetic-energy peaks, statistical deviations, and data size, and use VMD animations to show the differences. So far, the baseline runs locally and a small temperature pilot is reproducible. Next, I will implement per-atom measurements and compare multiple seeds and offsets.

Practice once with a timer and stay within one minute.

## 中文理解

问题：轨迹少存一些，能省多少数据，又会漏掉多少变化？

方法：同一条模拟、固定积分步长，只改变保存间隔；比较峰值、统计量和数据量。

当前：原始模拟可在本机运行，已有可复现的全局温度小实验。

下一步：逐原子动能输出、多个种子和偏移，以及 VMD 对照动画。

## Likely questions

**How is this different from HW7?** HW7 suggests coloring atoms by energy. My extension evaluates how output frequency affects information retention and data cost.

**Are you changing the timestep?** No. Each seed uses one fixed-timestep reference trajectory; I subsample its saved states afterward.

**What is completed?** The baseline compiles and runs. Included output reproduces the small global-temperature pilot. Per-atom evaluation and VMD comparisons are still planned.

**Does the pilot establish your final result?** No. It uses one rounded global-temperature record and motivates checking several metrics, seeds, and offsets.

**Will the simulation run faster?** Main measurements concern saved data and downstream processing; offline sampling does not reduce reference force computations.

## Before class

Run the README commands and rehearse the script. Check repository accessibility. Local changes must be synchronized by the user before the professor can see them on GitHub; synchronization is separate from this local preparation.
