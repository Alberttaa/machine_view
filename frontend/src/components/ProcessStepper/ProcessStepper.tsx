import { Steps, Tag } from 'antd'
import PreferenceDecision from '@/components/PreferenceDecision'
import type { PreferenceReason, TaskStatus } from '@/types/task'

interface Props {
  status?: TaskStatus
  preferenceReason?: PreferenceReason | null
  enableCrop: boolean
  usesFusion: boolean
}

const STEPS: Array<{ key: TaskStatus; title: string; desc: string }> = [
  { key: 'cropping', title: '候选图片生成', desc: '原图与智能裁剪候选' },
  { key: 'preprocessing', title: '图片预处理', desc: '去重 / 方向校正 / 格式统一' },
  { key: 'quality', title: '图片质量筛查', desc: '曝光 / 模糊 / 重复检测' },
  { key: 'scoring', title: '美学评分', desc: '候选打分与初步排序' },
  { key: 'confidence', title: '置信度评估', desc: '判断排序是否可靠' },
  { key: 'preference', title: '偏好比较', desc: '参考个人选择记录，首次使用时按分差判断' },
  { key: 'explaining', title: '结果解释', desc: '生成推荐理由' }
]

const STATUS_INDEX: Record<TaskStatus, number> = {
  pending: -1,
  cropping: 0,
  preprocessing: 1,
  quality: 2,
  scoring: 3,
  confidence: 4,
  preference: 5,
  explaining: 6,
  completed: 7,
  all_poor: 2,
  failed: 6
}

export default function ProcessStepper({ status, preferenceReason, enableCrop, usesFusion }: Props) {
  const current = status ? STATUS_INDEX[status] : -1
  const isError = status === 'failed' || status === 'all_poor'
  const items = STEPS.map((step, index) => {
    const cropDisabled = step.key === 'cropping' && !enableCrop
    const stepStatus = cropDisabled
      ? 'finish'
      : index < current || status === 'completed'
        ? 'finish'
        : index === current
          ? isError
            ? 'error'
            : 'process'
          : 'wait'

    return {
      title: (
        <span style={{ fontSize: 13 }}>
          {usesFusion && step.key === 'scoring' ? '局部特征融合评分' : step.title}
          {cropDisabled && (
            <Tag style={{ marginInlineStart: 6, fontSize: 11 }} color="default">
              未启用
            </Tag>
          )}
        </span>
      ),
      description: step.key === 'preference' && preferenceReason ? (
        <PreferenceDecision reason={preferenceReason} active={status === 'preference'} />
      ) : (
        <span style={{ fontSize: 11.5, color: '#8a919c' }}>
          {step.desc}
        </span>
      ),
      status: stepStatus as 'finish' | 'process' | 'wait' | 'error'
    }
  })

  return <Steps current={Math.max(current, 0)} size="small" items={items} direction="vertical" />
}
