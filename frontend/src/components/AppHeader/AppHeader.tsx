import { DownOutlined, HeartOutlined, UserOutlined } from '@ant-design/icons'
import { App, Button, Input, Modal, Select, Space, Tag } from 'antd'
import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { activateProfile, currentProfile, getProfiles, type Profile } from '@/services/profiles'
import { USE_MOCK } from '@/services/request'

export default function AppHeader({ title }: { title: string }) {
  const navigate = useNavigate()
  const { message } = App.useApp()
  const [profiles, setProfiles] = useState<Profile[]>([])
  const [open, setOpen] = useState(false)
  const [pending, setPending] = useState(false)
  const [id, setId] = useState(currentProfile.id)
  const [name, setName] = useState('')

  const choose = async () => {
    try {
      setProfiles(await getProfiles())
      setId(currentProfile.id)
      setName('')
      setOpen(true)
    } catch (error) {
      message.error(error instanceof Error ? error.message : '无法加载档案')
    }
  }

  const apply = async () => {
    if (pending || id === currentProfile.id || (!id && !name.trim())) return
    setPending(true)
    try {
      await activateProfile(id, name.trim())
    } catch (error) {
      message.error(error instanceof Error ? error.message : '切换失败')
      setPending(false)
    }
  }

  return (
    <header className="app-header">
      <div className="app-header-left">
        <h2 className="app-header-title">{title}</h2>
        <span className="app-header-desc">智能选片系统 · 个人偏好版</span>
      </div>
      <div className="app-header-right">
        {USE_MOCK ? <Tag color="warning">演示数据</Tag> : (
          <>
            <Button type="text" icon={<HeartOutlined />} onClick={() => navigate('/preferences')}>
              我的偏好
            </Button>
            <Button icon={<UserOutlined />} onClick={choose} aria-label="切换或新建档案">
              <span style={{ maxWidth: 134, overflow: 'hidden', textOverflow: 'ellipsis' }}>
                {currentProfile.name}
              </span>
              <DownOutlined style={{ fontSize: 10 }} />
            </Button>
          </>
        )}
      </div>
      <Modal title="切换个人档案" open={open} onCancel={() => setOpen(false)}
        onOk={apply} okText={id ? '切换档案' : '创建并使用'} confirmLoading={pending}
        okButtonProps={{ disabled: id === currentProfile.id || (!id && !name.trim()) }}>
        <Space direction="vertical" size={14} style={{ width: '100%', margin: '12px 0' }}>
          <div>每个档案单独学习选片偏好。共用这份程序时，请为每个人新建档案。</div>
          <Select style={{ width: '100%' }} value={id} onChange={setId} aria-label="个人档案"
            options={[
              ...profiles.map(p => ({ value: p.id, label: p.name + (p.id === currentProfile.id ? '（当前）' : '') })),
              { value: '', label: '＋ 新建档案' }
            ]} />
          {!id && <Input placeholder="档案名称" value={name} maxLength={24} showCount
            onChange={e => setName(e.target.value)} onPressEnter={apply} />}
          <div className="muted" style={{ fontSize: 12 }}>
            切换会返回首页并清空当前上传列表。档案没有密码，使用这份程序的人均可切换查看。
          </div>
        </Space>
      </Modal>
    </header>
  )
}
