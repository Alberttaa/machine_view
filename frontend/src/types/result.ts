import type { CandidateInfo } from './image'
import type { FeedbackType, PreferenceReason, TaskStatus } from './task'

/** 选片结果（对应设计文档 6.2 接口三） */
export interface SelectionResult {
  task_id: string
  status: TaskStatus
  /** 原始图片 ID——这是要提交给老师的选片结果，不得与裁剪候选 ID 混用 */
  best_image_id: string | null
  /** 系统内部最终选中的候选 ID（可能是裁剪图），仅用于内部追踪 */
  best_candidate_id: string | null
  /** 多模态模型生成的推荐理由；后端未返回时为 null，前端不得自行编造 */
  explanation: string | null
  /** 推荐理由的结构化拆分，可选 */
  explanation_points?: string[]
  candidates: CandidateInfo[]
  /** 预处理阶段跳过的图片（重复图/损坏图）及原因，来自 A 的 skipped_images */
  skipped_images?: {
    image_id?: string
    source_filename?: string
    reason?: string[]
  }[]
  /** 后端返回的置信度（若有），用于解释是否触发偏好比较 */
  confidence?: number | null
  /** 是否跳过了偏好比较环节 */
  preference_skipped?: boolean
  preference_reason?: PreferenceReason | null
  preference_source?: 'personal' | 'pairwise' | 'rules' | null
  personal_sample_count?: number
  saved_selection?: string | null
}

/** 历史任务列表项 */
export interface HistoryItem {
  task_id: string
  task_name: string
  created_at: string
  photo_count: number
  status: 'completed' | 'failed' | 'processing' | 'all_poor'
  cover_url?: string
  best_image_id?: string | null
  best_candidate_id?: string
  feedback_type?: FeedbackType | null
}

/** 反馈记录 */
export interface FeedbackRecord {
  id: string
  task_id: string
  task_name: string
  recommended_id: string
  selected_id: string
  feedback_type: FeedbackType
  reason?: string
  created_at: string
}

/** 我的偏好页统计 */
export interface PreferenceSummary {
  storage_path?: string
  sample_count: number
  accept_count: number
  override_count: number
  manual_select_count: number
  records: FeedbackRecord[]
}
