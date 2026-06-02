import { createApp } from 'vue'
import { createPinia } from 'pinia'
import naive from 'naive-ui'
import router from './router'
import App from './App.vue'
import './assets/main.css'

const app = createApp(App)
app.use(createPinia())
app.use(router)
// 全局注册 naive-ui 全部组件（n-drawer / n-slider / n-select 等）。
// 缺失此步会导致模板内 n-* 标签退化为无行为原生元素。
app.use(naive)
app.mount('#app')
