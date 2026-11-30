<script setup>
import { nextTick, ref, watch } from 'vue'
import { streamChat } from './api'

const messages = ref([])
const input = ref('')
const sending = ref(false)
const error = ref('')
const chatEl = ref(null)
const stickToBottom = ref(true)

const suggestions = [
  '大模型可以用于哪些毕业设计方向？',
  'RAG 问答项目的技术路线是什么？',
  '流式输出卡住一般查什么？',
]

function onScroll() {
  const el = chatEl.value
  if (!el) return
  stickToBottom.value = el.scrollHeight - el.scrollTop - el.clientHeight < 80
}

async function scrollToBottom(force = false) {
  await nextTick()
  const el = chatEl.value
  if (!el) return
  if (force || stickToBottom.value) el.scrollTop = el.scrollHeight
}

function useSuggestion(text) {
  input.value = text
  send()
}

async function send() {
  const question = input.value.trim()
  if (!question || sending.value) return

  error.value = ''
  messages.value.push({ role: 'user', content: question })
  messages.value.push({
    role: 'assistant',
    content: '',
    sources: [],
    streaming: true,
  })
  const index = messages.value.length - 1
  input.value = ''
  sending.value = true
  await scrollToBottom(true)

  try {
    await streamChat(question, {
      onSources: (sources) => {
        messages.value[index].sources = sources
        scrollToBottom()
      },
      onToken: (token) => {
        messages.value[index].content += token
        scrollToBottom()
      },
      onDone: () => {
        messages.value[index].streaming = false
      },
    })
  } catch (e) {
    const assistant = messages.value[index]
    assistant.streaming = false
    if (!assistant.content) {
      assistant.content = '暂时无法回答，请检查后端服务是否已启动。'
    }
    error.value = e?.message || '请求失败'
  } finally {
    sending.value = false
    messages.value[index].streaming = false
    await scrollToBottom(true)
  }
}

function onKeydown(event) {
  if (event.key === 'Enter' && !event.shiftKey && !event.isComposing) {
    event.preventDefault()
    send()
  }
}

watch(
  messages,
  () => {
    scrollToBottom()
  },
  { deep: true },
)
</script>

<template>
  <div class="shell">
    <header class="topbar">
      <div class="brand">
        <div class="logo">AI</div>
        <div>
          <h1>知识库问答</h1>
          <p>Vue3 · FastAPI · LangChain · Chroma</p>
        </div>
      </div>
      <div class="status">
        <span class="dot"></span>
        RAG 已就绪
      </div>
    </header>

    <main ref="chatEl" class="chat" @scroll="onScroll">
      <section v-if="messages.length === 0" class="empty">
        <div class="empty-icon">✦</div>
        <h2>把你的文档，变成可追问的知识库</h2>
        <p>先在 <code>backend/data/source</code> 放入 PDF 或 Markdown，运行入库脚本，然后从这里开始提问。</p>
        <div class="suggestions">
          <button v-for="item in suggestions" :key="item" @click="useSuggestion(item)">
            {{ item }}
          </button>
        </div>
      </section>

      <div v-for="(message, index) in messages" :key="index" class="row" :class="message.role">
        <div class="avatar">{{ message.role === 'user' ? '你' : 'AI' }}</div>
        <div class="bubble">
          <div v-if="message.role === 'assistant' && !message.content && message.streaming" class="typing">
            <span></span><span></span><span></span>
          </div>
          <div v-else class="content">{{ message.content }}</div>

          <details v-if="message.role === 'assistant' && message.sources?.length" class="sources">
            <summary>参考来源 · {{ message.sources.length }} 条</summary>
            <article v-for="(source, sourceIndex) in message.sources" :key="sourceIndex" class="source">
              <div class="source-head">
                <span>{{ source.source || '知识库' }}</span>
                <span v-if="source.page !== null && source.page !== undefined">第 {{ source.page + 1 }} 页</span>
              </div>
              <p>{{ source.content }}</p>
            </article>
          </details>
        </div>
      </div>
    </main>

    <footer class="composer-wrap">
      <div v-if="error" class="error" @click="error = ''">
        {{ error }}<span>点击关闭</span>
      </div>
      <div class="composer">
        <textarea
          v-model="input"
          rows="1"
          placeholder="输入你的问题，Enter 发送，Shift + Enter 换行"
          @keydown="onKeydown"
        ></textarea>
        <button class="send" :disabled="sending || !input.trim()" @click="send">
          {{ sending ? '生成中' : '发送' }}
        </button>
      </div>
      <p class="hint">回答只基于已入库文档；知识库没有的内容会明确回答“文档中未提及”。</p>
    </footer>
  </div>
</template>
