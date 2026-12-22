import {
  DownloadOutlined,
  DownOutlined,
  PictureOutlined,
  ReloadOutlined,
  RightOutlined
} from '@ant-design/icons'
import {
  Alert,
  App,
  Button,
  Card,
  Col,
  Collapse,
  Descriptions,
  Divider,
  Empty,
  Modal,
  Row,
  Skeleton,
  Space,
  Tag
} from 'antd'
import { useEffect, useMemo, useState } from 'react'
import { useNavigate, useParams } from 'react-router-dom'
import FeedbackPanel from '@/components/FeedbackPanel'
import { currentProfile } from '@/services/profiles'
import ImageCard from '@/components/ImageCard'
import ImagePreview from '@/components/ImagePreview'
import PreferenceDecision from '@/components/PreferenceDecision'
import ScorePanel from '@/components/ScorePanel'
import { useTaskStore } from '@/stores/taskStore'
import type { FeedbackType } from '@/types/task'
import { CANDIDATE_TYPE_TEXT, formatScore } from '@/utils/format'

export default function Result() {
  const { message } = App.useApp()
  const { taskId } = useParams()
  const navigate = useNavigate()
  const taskIdInStore = useTaskStore((s) => s.taskId)
  const setTaskId = useTaskStore((s) => s.setTaskId)
  const result = useTaskStore((s) => s.result)
  const fetchResult = useTaskStore((s) => s.fetchResult)
  const selectedId = useTaskStore((s) => s.selectedId)
  const selectCandidate = useTaskStore((s) => s.selectCandidate)
  const feedbackSubmitted = useTaskStore((s) => s.feedbackSubmitted)
  const submitFeedback = useTaskStore((s) => s.submitFeedback)
  const error = useTaskStore((s) => s.error)
  const params = useTaskStore((s) => s.params)

  const [loading, setLoading] = useState(true)
  const [submitting, setSubmitting] = useState(false)
  const [showAll, setShowAll] = useState(params.display_mode === 'full')
  const [sourcePreview, setSourcePreview] = useState<string | null>(null)

  /** 预处理跳过的图片（重复图/损坏图），正常结果与无推荐结果都展示。 */
  const renderSkipped = () =>
    (result?.skipped_images?.length ?? 0) > 0 ? (
      <Collapse
        className="section-gap"
        items={[
          {
            key: 'skipped',
            label: `预处理跳过（${result?.skipped_images?.length}）· 重复图或损坏图，未生成候选`,
            children: (
              <Space direction="vertical" size={8} style={{ width: '100%' }}>
                {result?.skipped_images?.map((item, idx) => (
                  <div key={`${item.image_id ?? 'skip'}-${idx}`}>
                    <span style={{ fontSize: 13 }}>
                      {item.source_filename || item.image_id || '未命名图片'}
                    </span>
                    {(item.reason ?? []).map((r) => (
                      <Tag key={r} style={{ marginLeft: 6 }}>{r}</Tag>
                    ))}
                  </div>
                ))}
              </Space>
            )
          }
        ]}
      />
    ) : null

  useEffect(() => {
    if (!taskId) return
    if (taskIdInStore !== taskId) setTaskId(taskId)
  }, [taskId, taskIdInStore, setTaskId])

  useEffect(() => {
    let cancelled = false
    const run = async () => {
      if (result?.task_id === taskId) {
        setLoading(false)
        return
      }
      await fetchResult()
      if (!cancelled) setLoading(false)
    }
    run()
    return () => {
      cancelled = true
    }
  }, [taskId, result?.task_id, fetchResult])

  const best = useMemo(
    () => result?.candidates.find((c) => c.candidate_id === result.best_candidate_id),
    [result]
  )
  const passed = useMemo(
    () => result?.candidates.filter((c) => c.quality_status === 'passed') ?? [],
    [result]
  )
  const rejected = useMemo(
    () => result?.candidates.filter((c) => c.quality_status === 'rejected') ?? [],
    [result]
  )
  /** 裁剪推荐对应的原图候选 */
  const originCandidate = useMemo(() => {
    if (!best || best.candidate_type !== 'crop') return undefined
    return result?.candidates.find(
      (c) =>
        c.candidate_type === 'original' &&
        c.source_image_id === best.source_image_id &&
        c.candidate_id !== best.candidate_id
    )
  }, [best, result])

  const handleFeedback = async (type: FeedbackType, reason?: string) => {
    setSubmitting(true)
    try {
      await submitFeedback(type, reason)
    } catch (error) {
      message.error(error instanceof Error ? error.message : '保存失败，请重试')
    } finally {
      setSubmitting(false)
    }
  }

  if (loading) {
    return (
      <div className="page">
        <Card>
          <Skeleton active paragraph={{ rows: 6 }} />
        </Card>
      </div>
    )
  }

  if (!result) {
    return (
      <div className="page">
        <Card>
          <Empty description={error ?? '未找到该任务的选片结果'}>
            <Space>
              <Button type="primary" onClick={() => navigate('/')}>
                重新开始选片
              </Button>
              <Button onClick={() => navigate('/history')}>查看历史任务</Button>
            </Space>
          </Empty>
        </Card>
      </div>
    )
  }

  /** 全部照片不合格：不展示虚假推荐 */
  if (result.status === 'all_poor' || !best) {
    return (
      <div className="page">
        <div className="page-head">
          <h1 className="page-title">选片结果</h1>
          <p className="page-sub">任务编号 {result.task_id}</p>
        </div>
        <Card>
          <Alert
            type="warning"
            showIcon
            message="本组照片质量均不理想，未生成推荐结果"
            description="所有候选照片均未通过质量筛查（失焦、过曝、重复等）。系统不会输出虚假的最佳推荐，建议改善拍摄条件后重新上传。"
          />
          <Divider />
          <div style={{ marginBottom: 10, fontSize: 13 }}>
            已筛除照片（{rejected.length}）
          </div>
          <Row gutter={[12, 12]}>
            {rejected.map((c) => (
              <Col xs={12} md={8} lg={6} key={c.candidate_id}>
                <ImageCard candidate={c} showRank={false} />
              </Col>
            ))}
          </Row>
          {renderSkipped()}
          <Divider />
          <Space>
            <Button type="primary" icon={<ReloadOutlined />} onClick={() => navigate('/')}>
              重新上传照片
            </Button>
            <Button onClick={() => navigate('/history')}>查看历史任务</Button>
          </Space>
        </Card>
      </div>
    )
  }

  const visibleCandidates = showAll ? passed : passed.slice(0, 1)
  const canLearn = passed.length > 1 && result.preference_reason !== 'disabled'

  return (
    <div className="page">
      <div className="page-head">
        <h1 className="page-title">选片结果</h1>
        <p className="page-sub">
          任务编号 {result.task_id} · 共 {result.candidates.length} 个候选 ·{' '}
          {passed.length} 个通过质量筛查
        </p>
      </div>

      <div className="best-wrap">
        <Card
          title={
            <Space size={8}>
              <span>最佳照片</span>
              <Tag color="blue">系统推荐</Tag>
              <Tag>{CANDIDATE_TYPE_TEXT[best.candidate_type]}</Tag>
            </Space>
          }
          extra={
            <Space size={6}>
              <a href={best.image_url} download>
                <Button size="small" icon={<DownloadOutlined />}>
                  保存
                </Button>
              </a>
              {originCandidate && (
                <Button
                  size="small"
                  icon={<PictureOutlined />}
                  onClick={() => setSourcePreview(originCandidate.image_url)}
                >
                  查看原图
                </Button>
              )}
            </Space>
          }
        >
          <div className="best-photo">
            <ImagePreview src={best.image_url} alt={best.candidate_id} />
            <span className="best-tag">推荐 · 第 1 名</span>
          </div>

          <Alert
            style={{ marginTop: 12 }}
            type="success"
            showIcon
            message={
              <span>
                原始图片选片 ID：
                <b style={{ fontSize: 16, letterSpacing: 0.5, marginLeft: 4 }}>
                  {result.best_image_id ?? '—'}
                </b>
                <span style={{ marginLeft: 10, fontSize: 12 }}>
                  （这是要提交给老师的选片结果，对应原始输入图片）
                </span>
              </span>
            }
          />

          <Descriptions column={2} size="small" style={{ marginTop: 14 }} colon={false}>
            <Descriptions.Item label="原始图片 ID（提交用）">
              <b>{result.best_image_id ?? '—'}</b>
            </Descriptions.Item>
            <Descriptions.Item label="候选编号">{best.candidate_id}</Descriptions.Item>
            <Descriptions.Item label="综合评分">
              <b>{formatScore(best.total_score)}</b>
            </Descriptions.Item>
            <Descriptions.Item label="来源照片">{best.source_image_id}</Descriptions.Item>
            <Descriptions.Item label="图片类型">
              {CANDIDATE_TYPE_TEXT[best.candidate_type]}
            </Descriptions.Item>
          </Descriptions>

          {best.candidate_type === 'crop' && (
            <Alert
              style={{ marginTop: 10 }}
              type="info"
              showIcon
              message="该推荐结果为智能裁剪候选"
              description={`由原始照片 ${best.source_image_id} 裁剪生成，可点击「查看原图」对比裁剪前后构图。`}
            />
          )}
        </Card>

        <Space direction="vertical" size={16} style={{ width: '100%' }}>
          <Card title="推荐理由" extra={<Tag>来自后端算法</Tag>}>
            {result.explanation ? (
              <>
                <div style={{ fontSize: 13.5, lineHeight: 1.9 }}>{result.explanation}</div>
                {result.explanation_points?.length ? (
                  <ul style={{ margin: '10px 0 0', paddingLeft: 18, fontSize: 12.5, lineHeight: 2 }}>
                    {result.explanation_points.map((point) => (
                      <li key={point}>{point}</li>
                    ))}
                  </ul>
                ) : null}
              </>
            ) : (
              <Alert
                type="info"
                showIcon
                message="后端未返回推荐理由"
                description="接入多模态解释模块后，此处将展示由模型生成的选片理由。"
              />
            )}
          </Card>

          <Card title="评分信息" extra={<span className="muted" style={{ fontSize: 12 }}>维度由后端返回</span>}>
            <div style={{ marginBottom: 10, fontSize: 13 }}>
              综合评分 <b style={{ fontSize: 18, color: '#1d4ed8' }}>{formatScore(best.total_score)}</b>
              <span className="muted" style={{ fontSize: 12 }}> / 100</span>
            </div>
            <ScorePanel scores={best.aesthetic_scores} fusion={best.fusion_scores} />
          </Card>

          {result.preference_reason && <Card title="偏好与排序">
            <Space direction="vertical" size={8} style={{ width: '100%', fontSize: 12.5 }}>
              {result.preference_source === 'personal' && (
                <div>
                  <Tag color="blue">个人模型 · {result.personal_sample_count} 组</Tag>
                  基础分 {formatScore(best.base_score ?? undefined)}　
                  偏好调整 {(best.personal_adjustment ?? 0) > 0 ? '+' : ''}{formatScore(best.personal_adjustment ?? undefined)}
                </div>
              )}
              {result.preference_source === 'pairwise' && <Tag color="cyan">通用成对偏好模型</Tag>}
              {result.preference_source === 'rules' && <Tag>通用规则比较</Tag>}
              {result.confidence != null && ['small_score_gap', 'sufficient_margin'].includes(result.preference_reason) && (
                <div>Top1 与 Top2 分差 <b>{result.confidence.toFixed(3)}</b></div>
              )}
              <PreferenceDecision reason={result.preference_reason} />
            </Space>
          </Card>}
        </Space>
      </div>

      <Card
        className="section-gap"
        title={`候选照片（${passed.length}）`}
        extra={
          !showAll ? (
            <Button size="small" type="link" onClick={() => setShowAll(true)}>
              查看完整排序 <DownOutlined />
            </Button>
          ) : (
            <span className="muted" style={{ fontSize: 12 }}>
              {canLearn ? '点选喜欢的照片，在下方确认' : '当前展示完整排序'}
            </span>
          )
        }
      >
        <Row gutter={[12, 12]}>
          {(visibleCandidates.length ? visibleCandidates : passed).map((c) => (
            <Col xs={12} md={8} lg={6} key={c.candidate_id}>
              <ImageCard
                candidate={c}
                best={c.candidate_id === result.best_candidate_id}
                selected={c.candidate_id === selectedId}
                clickable={canLearn && !submitting}
                onClick={() => selectCandidate(c.candidate_id)}
                onDetail={() => navigate(`/candidate/${result.task_id}/${c.candidate_id}`)}
              />
            </Col>
          ))}
        </Row>
        {!showAll && passed.length > 1 && (
          <div className="muted" style={{ fontSize: 12, marginTop: 10 }}>
            结果展示模式为「仅最佳」，已隐藏其余 {passed.length - 1} 个候选。
          </div>
        )}
      </Card>

      {rejected.length > 0 && (
        <Collapse
          className="section-gap"
          items={[
            {
              key: 'rejected',
              label: `已筛除照片（${rejected.length}）· 未通过质量筛查，点击展开查看原因`,
              children: (
                <Row gutter={[12, 12]}>
                  {rejected.map((c) => (
                    <Col xs={12} md={8} lg={6} key={c.candidate_id}>
                      <ImageCard candidate={c} showRank={false} />
                    </Col>
                  ))}
                </Row>
              )
            }
          ]}
        />
      )}

      {renderSkipped()}

      {canLearn ? <Card className="section-gap" title={`你的选择 · ${currentProfile.name}`}>
        <Row gutter={20}>
          <Col xs={24} md={10}>
            <FeedbackPanel
              recommendedId={result.best_candidate_id}
              selectedId={selectedId}
              submitted={feedbackSubmitted}
              submitting={submitting}
              onSubmit={handleFeedback}
              onRestore={() => selectCandidate(result.best_candidate_id ?? '')}
            />
          </Col>
          <Col xs={24} md={14}>
            <div className="muted" style={{ fontSize: 12, lineHeight: 1.9 }}>
              <div>点选你最喜欢的照片并确认。个人模型会比较它与同组其他照片的差异，下次选片时参考这些特征。</div>
              <div>每个任务只记录一次选择。改选后再次确认，会替换这组的旧选择。</div>
            </div>
            {!feedbackSubmitted && selectedId && selectedId !== result.best_candidate_id && (
              <Alert
                style={{ marginTop: 12 }}
                type="info"
                showIcon
                message={`当前选择已改为 ${selectedId}`}
                action={
                  <Button
                    size="small"
                    onClick={() => navigate(`/candidate/${result.task_id}/${selectedId}`)}
                  >
                    查看详情 <RightOutlined />
                  </Button>
                }
              />
            )}
          </Col>
        </Row>
      </Card> : <Alert className="section-gap" showIcon type="info"
        message={result.preference_reason === 'disabled'
          ? '本次已关闭个性化偏好，不会学习或保存选择。'
          : '仅一张照片通过筛查，没有可供学习的对比样本。'} />}

      <Modal
        open={!!sourcePreview}
        footer={null}
        onCancel={() => setSourcePreview(null)}
        width={760}
        title="原始照片（对照裁剪结果）"
      >
        {sourcePreview && <ImagePreview src={sourcePreview} alt="source" style={{ width: '100%' }} />}
      </Modal>
    </div>
  )
}
