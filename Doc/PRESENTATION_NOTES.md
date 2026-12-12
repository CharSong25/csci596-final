# December 2 Presentation Notes

These notes record the December 2 walkthrough of the 108-atom prototype. The final study is complete, including the 256-atom runs and timestep comparison. See the [final results](../results/final_sampling_tradeoff_v1/full/README.md).

## Show the repository README

Follow Problem, Method, Current Progress, and Expected Outcomes; then show the Prototype Preview animation if time permits. The professor allows only the GitHub repository; the full Word plan is supporting documentation, not a slide deck. Choose one visual rather than trying to explain every graph.

## Approximately one minute

> Hi, I’m Char Song. My project asks how often we should save a molecular dynamics trajectory. Saving fewer snapshots reduces data size, but can hide fast changes in atomic kinetic energy. Building on Assignment 7, I keep the integration timestep fixed and compare different output intervals from the same trajectory. My prototype uses 108 atoms, three random seeds, and 48 sampling conditions. Early results show that average energy can stay close while individual peaks are underestimated. This VMD animation shows the same simulation at three output intervals. Next, I’ll expand to 256 atoms and check timestep sensitivity. Thank you.

Approximately 100 written words; allow about 55–65 seconds at a clear pace, including saying the numbers. Rehearse with a timer.

README cues: title and Problem for the opening; Method for the fixed-timestep comparison; Current Progress for the prototype; Prototype Preview for the animation. Mention the next steps while the animation remains visible. Do not read the README word for word.

## 中文理解

问题：轨迹少存一些，能省多少数据，又会漏掉多少变化？

方法：同一条模拟、固定积分步长，只改变保存间隔；比较峰值、统计量和数据量。

当前：108 原子、3 个种子、48 组条件的逐原子实验已完成，并有实际 VMD 对照动画。

下一步：扩展到 256 原子，检查积分步长敏感性，完善最终报告。

## Likely questions

**How is this different from HW7?** HW7 suggests coloring atoms by energy. My extension evaluates how output frequency affects information retention and data cost.

**Are you changing the timestep?** No. Each seed uses one fixed-timestep reference trajectory; I subsample its saved states afterward.

**What is completed?** A 108-atom per-atom export/analysis prototype, 3 seeds and 48 sampling conditions, actual file-size measurements, scientific plots, and a 6-second VMD comparison. The earlier global-temperature pilot is also retained.

**Were the results shown on December 2 final?** The presentation used measurements from the 108-atom prototype. The completed [256-atom study](../results/final_sampling_tradeoff_v1/full/README.md) reports the timestep comparison and full sampling results.

**What does the 50% peak number mean?** For each condition, compute each atom’s relative peak shortfall and take the 90th percentile across atoms; then average across seeds/offsets. It does not mean half the events were missed.

**Will the simulation run faster?** Main measurements concern saved data and downstream processing; offline sampling does not reduce reference force computations.

## Before class

Check the README and preview animation, rehearse the script, and confirm repository accessibility. Local changes must be synchronized by the user before the professor can see them on GitHub; synchronization is separate from this local preparation.
