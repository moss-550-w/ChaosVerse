/**
 * 实验手册数据结构。
 * 固定五段式（design.md 七）：想一下 / 动手做 / 观察 / 为什么 / 延伸。
 * 各业务模块各自提供一份内容，由 ExperimentManual.vue 统一渲染。
 */

/** 延伸资源链接 */
export interface ManualLink {
  label: string
  url?: string
}

/** 单份实验手册 */
export interface ExperimentManual {
  /** 模块标题，如「3D 吸引子实验室」 */
  title: string
  /** 想一下：一个引导性问题 */
  think: string
  /** 动手做：具体操作步骤 */
  doSteps: string[]
  /** 观察：现象描述 */
  observe: string
  /** 为什么：通俗的数学/物理机制解释 */
  why: string
  /** 延伸：相关论文、视频、历史轶事 */
  extend: ManualLink[]
}
