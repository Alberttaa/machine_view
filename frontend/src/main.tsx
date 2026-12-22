import React from 'react'
import ReactDOM from 'react-dom/client'
import App from './App'
import { initializeProfile } from './services/profiles'
import { Button, Result } from 'antd'
import './assets/styles/global.css'

const root = ReactDOM.createRoot(document.getElementById('root') as HTMLElement)
initializeProfile().then(() => {
  root.render(<React.StrictMode><App /></React.StrictMode>)
}).catch(error => {
  root.render(<Result status="warning" title="无法打开个人档案"
    subTitle={error.message}
    extra={<Button onClick={() => location.reload()}>重新加载</Button>} />)
})
