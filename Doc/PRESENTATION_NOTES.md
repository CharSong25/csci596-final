# December 2 Presentation Notes

## Show the repository README

Follow Problem, Method, Current Progress, and Expected Outcomes; then show the Prototype Preview animation if time permits. The professor allows only the GitHub repository; the full Word plan is supporting documentation, not a slide deck. Choose one visual rather than trying to explain every graph.

## Approximately one minute

> Hi, I’m Char Song. My project extends Assignment 7 by studying how often we should save an MD trajectory. Saving fewer snapshots reduces data but can hide fast changes. I have built a prototype using 108 atoms, three random seeds, and 48 sampling conditions, with a fixed integration timestep. I measure kinetic-energy errors, missed peaks, and actual file sizes. These VMD panels show the same simulation through different output intervals. Early results show that average energy can stay close while individual peaks are underestimated. Next, I will expand to 256 atoms and check timestep sensitivity before completing the final report.

Practice once with a timer and stay within one minute.

## 中文理解

问题：轨迹少存一些，能省多少数据，又会漏掉多少变化？

方法：同一条模拟、固定积分步长，只改变保存间隔；比较峰值、统计量和数据量。

当前：108 原子、3 个种子、48 组条件的逐原子实验已完成，并有实际 VMD 对照动画。

下一步：扩展到 256 原子，检查积分步长敏感性，完善最终报告。

## Likely questions

**How is this different from HW7?** HW7 suggests coloring atoms by energy. My extension evaluates how output frequency affects information retention and data cost.

**Are you changing the timestep?** No. Each seed uses one fixed-timestep reference trajectory; I subsample its saved states afterward.

**What is completed?** A 108-atom per-atom export/analysis prototype, 3 seeds and 48 sampling conditions, actual file-size measurements, scientific plots, and a 6-second VMD comparison. The earlier global-temperature pilot is also retained.

**Are these final results?** They are measured prototype results, limited to a small system and exploratory time window. The 256-atom study and timestep checks remain pending.

**What does the 50% peak number mean?** For each condition, compute each atom’s relative peak shortfall and take the 90th percentile across atoms; then average across seeds/offsets. It does not mean half the events were missed.

**Will the simulation run faster?** Main measurements concern saved data and downstream processing; offline sampling does not reduce reference force computations.

## Before class

Check the README and preview animation, rehearse the script, and confirm repository accessibility. Local changes must be synchronized by the user before the professor can see them on GitHub; synchronization is separate from this local preparation.
