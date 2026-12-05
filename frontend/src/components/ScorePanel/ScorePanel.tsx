import { Empty, Progress } from 'antd'
import type { FusionScores } from '@/types/image'
import { formatScore } from '@/utils/format'

interface Props {
  scores?: Record<string, number>
  fusion?: FusionScores | null
  emptyText?: string
}

/** 评分面板：只渲染后端返回的维度，不预设维度名称 */
export default function ScorePanel({ scores, fusion, emptyText = '后端未返回评分维度' }: Props) {
  const entries = Object.entries(fusion ? {
    ...(scores?.overall == null ? {} : { 'LAION 美学分': scores.overall }),
    '中心清晰度': fusion.normalized_sharpness,
    '中心对比度': fusion.normalized_contrast
  } : scores ?? {})

  if (!entries.length) {
    return (
      <Empty
        image={Empty.PRESENTED_IMAGE_SIMPLE}
        description={emptyText}
        style={{ margin: '8px 0' }}
      />
    )
  }

  return (
    <div>
      {entries.map(([key, value]) => (
        <div className="dim-row" key={key}>
          <span>{key}</span>
          <Progress
            percent={Math.round(value * 100)}
            showInfo={false}
            size="small"
            strokeColor="#2563eb"
          />
          <span className="dim-value">{formatScore(value)}</span>
        </div>
      ))}
      {fusion && (
        <div className="muted" style={{ marginTop: 8 }}>
          极端曝光像素 {(fusion.extreme_pixel_fraction * 100).toFixed(1)}%，曝光系数 ×{fusion.exposure_multiplier.toFixed(1)}
        </div>
      )}
    </div>
  )
}
