import type { ExperimentManual } from './types'

/**
 * 分岔图与参数扫描手册内容。
 * 对应 design.md 3.4：倍周期分岔、混沌带、自定义映射、Lyapunov 热力图。
 */
export const bifurcationManual: ExperimentManual = {
  title: '分岔图与参数扫描',
  think: '把一个参数从小到大缓慢调大，系统的长期行为会怎样改变？「有序」到「混沌」之间，有没有清晰的路标？',
  doSteps: [
    '观察 Logistic 分岔图：横轴 r，纵轴是长期吸引子值；橙线是最大 Lyapunov 指数。',
    '点「播放扫描」，看绿色游标从左扫到右，越过分岔点与混沌带时给出提示。',
    '拖动 r 范围滑块放大某段（如 3.54~3.58）观察倍周期级联，或定位 r≈3.83 的周期 3 窗口。',
    '勾选「自定义映射」，输入如 r * x * (1 - x**2)，运行查看自定义分岔结构。',
    '切到「Lyapunov 热力图」，蓝色有序、红色混沌；点击任意列加载该参数附近的分岔图。',
  ],
  observe:
    '随 r 增大，单个稳定值分裂为 2、4、8……（倍周期分岔），间隔以 Feigenbaum 常数 δ≈4.669 收缩；越过 r≈3.5699 进入混沌带，但其中仍嵌着周期窗口（如周期 3）。Lyapunov 指数恰在混沌带由负转正。',
  why:
    '倍周期分岔是通向混沌的普适道路（Feigenbaum 普适性）：不动点失稳→2 周期→4 周期……几何级数加速，在有限 r 处累积为混沌。最大 Lyapunov 指数 λ 量化相邻轨道的指数分离率——λ<0 收敛（有序），λ>0 发散（混沌）。周期窗口对应 λ 重新短暂转负。',
  extend: [
    { label: 'May (1976) Simple mathematical models with complicated dynamics' },
    { label: 'Feigenbaum 常数 δ ≈ 4.6692' },
    { label: 'Sharkovskii 定理与「周期 3 蕴含混沌」' },
  ],
}
