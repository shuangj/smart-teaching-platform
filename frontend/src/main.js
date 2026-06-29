import { createApp } from 'vue'
import ElementPlus from 'element-plus'
import 'element-plus/dist/index.css'
import App from './App.vue'

// 引入 KaTeX CSS 以支持数学公式渲染
import 'katex/dist/katex.min.css'

const app = createApp(App)
app.use(ElementPlus)
app.mount('#app')
