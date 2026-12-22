import { Progress } from 'antd'
import type { PreferenceReason } from '@/types/task'

const TEXT: Record<PreferenceReason, string> = {
  personal_history: '已根据你的历史选择调整全部合格照片的排序',
  small_score_gap: '置信度低 (分数接近)，已触发偏好比较',
  sufficient_margin: '置信度高 (Top1领先明显)，自动跳过偏好比较',
  single_candidate: '仅有一张合格照片，无需偏好比较',
  no_candidates: '没有合格照片，未进入偏好比较',
  disabled: '个性化偏好未启用，直接按分数排序'
}

export default function PreferenceDecision({ reason, active = false }: {
  reason: PreferenceReason
  active?: boolean
}) {
  return (
    <div>
      <span>{TEXT[reason]}</span>
      {reason === 'small_score_gap' && (
        <Progress
          aria-label="偏好比较进度"
          percent={100}
          status={active ? 'active' : 'normal'}
          strokeColor="#1677ff"
          showInfo={false}
          size="small"
        />
      )}
    </div>
  )
}
