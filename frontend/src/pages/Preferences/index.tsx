import { CheckCircleOutlined, HeartOutlined, SwapOutlined, TrophyOutlined } from '@ant-design/icons'
import { Alert, App, Button, Card, Col, Empty, Popconfirm, Row, Statistic, Table, Tag } from 'antd'
import type { ColumnsType } from 'antd/es/table'
import { useEffect } from 'react'
import { useUserStore } from '@/stores/userStore'
import { useTaskStore } from '@/stores/taskStore'
import { resetPreferences } from '@/services/feedback'
import { currentProfile } from '@/services/profiles'
import { USE_MOCK } from '@/services/request'
import type { FeedbackRecord } from '@/types/result'
import { FEEDBACK_TEXT } from '@/utils/format'

const TYPE_COLOR: Record<string, string> = {
  accept: 'success',
  override: 'geekblue',
  manual_select: 'purple'
}

export default function Preferences() {
  const { preferences, loading, error, loadPreferences } = useUserStore()
  const { message } = App.useApp()

  const reset = async () => {
    try {
      await resetPreferences()
      useTaskStore.setState({ result: null, feedbackSubmitted: false, selectedId: null })
      await loadPreferences()
      message.success('当前档案已重置')
    } catch (e) {
      message.error(e instanceof Error ? e.message : '重置失败')
    }
  }

  useEffect(() => {
    void loadPreferences()
  }, [loadPreferences])

  const columns: ColumnsType<FeedbackRecord> = [
    {
      title: '任务',
      dataIndex: 'task_name',
      render: (value: string, record) => (
        <div>
          <div style={{ fontSize: 13 }}>{value}</div>
          <div className="muted mono" style={{ fontSize: 11.5 }}>
            {record.task_id.slice(-8)}
          </div>
        </div>
      )
    },
    { title: '系统推荐', dataIndex: 'recommended_id', width: 130 },
    { title: '最终选择', dataIndex: 'selected_id', width: 130 },
    {
      title: '反馈类型',
      dataIndex: 'feedback_type',
      width: 120,
      render: (value: FeedbackRecord['feedback_type']) => (
        <Tag color={TYPE_COLOR[value]}>{FEEDBACK_TEXT[value]}</Tag>
      )
    },
    {
      title: '反馈原因',
      dataIndex: 'reason',
      width: 150,
      render: (value?: string) => value ?? <span className="muted">—</span>
    },
    { title: '时间', dataIndex: 'created_at', width: 170 }
  ]

  const stats = preferences ?? {
    sample_count: 0,
    accept_count: 0,
    override_count: 0,
    manual_select_count: 0,
    records: []
  }

  return (
    <div className="page">
      <div className="page-head">
        <h1 className="page-title">我的偏好</h1>
        <p className="page-sub">当前档案 · {currentProfile.name}　每组仅保留最后确认的选择。</p>
      </div>

      <Alert
        style={{ marginBottom: 16 }}
        type={error ? 'error' : stats.sample_count ? 'success' : 'info'}
        showIcon
        message={error ?? (USE_MOCK ? '演示数据' : stats.sample_count
          ? `个人模型已学习 ${stats.sample_count} 组选择`
          : '还没有确认过选择')}
        description={!USE_MOCK && !error && (
          <div>
            <div>{stats.sample_count
              ? '开启个性化偏好后，系统将根据你选中的照片与同组其他照片的差异，调整新照片的排序。'
              : '先完成一次选片，在结果页点选喜欢的照片并确认。首次使用时，分数接近的候选由通用模型比较。'}</div>
            {preferences?.storage_path && <div style={{ fontSize: 12, overflowWrap: 'anywhere' }}>
              模型与记录保存在程序目录下的 <code>{preferences.storage_path}</code>，重启后仍然有效。
            </div>}
          </div>
        )}
      />

      <Row gutter={16} style={{ marginBottom: 16 }}>
        <Col xs={12} md={6}>
          <Card>
            <Statistic
              title="偏好样本数"
              value={stats.sample_count}
              prefix={<HeartOutlined />}
              valueStyle={{ fontSize: 24 }}
            />
          </Card>
        </Col>
        <Col xs={12} md={6}>
          <Card>
            <Statistic
              title="接受推荐"
              value={stats.accept_count}
              prefix={<CheckCircleOutlined />}
              valueStyle={{ fontSize: 24, color: '#16a34a' }}
            />
          </Card>
        </Col>
        <Col xs={12} md={6}>
          <Card>
            <Statistic
              title="更换推荐"
              value={stats.override_count}
              prefix={<SwapOutlined />}
              valueStyle={{ fontSize: 24, color: '#2563eb' }}
            />
          </Card>
        </Col>
        <Col xs={12} md={6}>
          <Card>
            <Statistic
              title="手动指定"
              value={stats.manual_select_count}
              prefix={<TrophyOutlined />}
              valueStyle={{ fontSize: 24, color: '#7c3aed' }}
            />
          </Card>
        </Col>
      </Row>

      <Card
        title="反馈记录"
        extra={!USE_MOCK && <Popconfirm
          title={`重置「${currentProfile.name}」的个人偏好？`}
          description="此操作会清除当前档案的选择记录和模型权重，无法撤销。其他档案不受影响。"
          okText="确认重置" cancelText="取消" okButtonProps={{ danger: true }}
          onConfirm={reset}>
          <Button danger size="small" disabled={loading || !stats.sample_count}>重置当前偏好</Button>
        </Popconfirm>}
      >
        <Table
          rowKey="id"
          scroll={{ x: 890 }}
          loading={loading}
          dataSource={stats.records}
          columns={columns}
          pagination={{ pageSize: 8, hideOnSinglePage: true }}
          locale={{ emptyText: <Empty description={error ?? '暂无反馈记录'} /> }}
        />
      </Card>
    </div>
  )
}
