import axios from 'axios'
import './styles.css'

const apiBase = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000'
const api = axios.create({ baseURL: apiBase, withCredentials: true })
const app = document.querySelector('#app')

const state = {
  me: null,
  tasks: [],
  rankings: [],
  announcements: [],
  transactions: [],
  checkins: [],
  checkinStatus: null,
  checkinError: null,
}

function escapeHtml(value = '') {
  return String(value)
    .replaceAll('&', '&amp;')
    .replaceAll('<', '&lt;')
    .replaceAll('>', '&gt;')
    .replaceAll('"', '&quot;')
    .replaceAll("'", '&#039;')
}

function loginUrl() {
  return `${apiBase}/api/auth/feishu/login?target=mobile`
}

async function mockLogin() {
  await api.post('/api/auth/mock-login')
  await load()
}

async function logout() {
  await api.post('/api/auth/logout')
  state.me = null
  render()
}

async function getMe() {
  try {
    state.me = (await api.get('/api/auth/me')).data
  } catch {
    state.me = null
  }
}

async function submitCheckinFromUrl() {
  const params = new URLSearchParams(window.location.search)
  const pointCode = params.get('p')
  const signature = params.get('s')
  if (!pointCode || !signature) return
  state.checkinStatus = 'loading'
  state.checkinError = null
  render()
  try {
    const res = await api.post('/api/mobile/checkins/submit', {
      point_code: pointCode,
      signature,
    })
    state.checkinStatus = res.data
  } catch (error) {
    state.checkinStatus = 'failed'
    state.checkinError = error.response?.data?.detail || error.message || '打卡失败'
  }
}

async function loadMobileData() {
  if (!state.me) return
  const [taskRes, rankingRes, announcementRes, transactionRes, checkinRes] = await Promise.all([
    api.get('/api/mobile/tasks/today'),
    api.get('/api/mobile/rankings', { params: { range: 'weekly' } }),
    api.get('/api/mobile/announcements'),
    api.get('/api/mobile/points/me'),
    api.get('/api/mobile/checkins/me'),
  ])
  state.tasks = taskRes.data
  state.rankings = rankingRes.data
  state.announcements = announcementRes.data
  state.transactions = transactionRes.data
  state.checkins = checkinRes.data
}

async function load() {
  await getMe()
  if (state.me) {
    await loadMobileData()
    if (window.location.pathname === '/checkin') {
      await submitCheckinFromUrl()
      await loadMobileData()
      await getMe()
    }
  }
  render()
}

function header() {
  const userBlock = state.me
    ? `<div class="text-right"><div class="font-semibold">${escapeHtml(state.me.name)}</div><div class="text-xs text-slate-500">${state.me.total_points} 积分</div></div>`
    : `<a class="btn primary" href="${loginUrl()}">飞书登录</a>`
  return `
    <header class="sticky top-0 z-10 border-b border-slate-200 bg-white/95 backdrop-blur">
      <div class="mx-auto flex max-w-md items-center justify-between px-4 py-3">
        <div>
          <div class="text-lg font-black">NFC 趣味打卡</div>
          <div class="text-xs text-slate-500">移动端</div>
        </div>
        ${userBlock}
      </div>
    </header>
  `
}

function checkinPanel() {
  if (window.location.pathname !== '/checkin') return ''
  if (!state.me) {
    return `
      <section class="panel">
        <div class="text-sm text-slate-500">NFC 打卡</div>
        <h2 class="mt-2 text-2xl font-black">需要登录</h2>
        <p class="mt-2 text-sm text-slate-600">请使用飞书身份完成登录后继续打卡。</p>
        <div class="mt-4 flex gap-2">
          <a class="btn primary flex-1 text-center" href="${loginUrl()}">飞书登录</a>
          <button class="btn" data-action="mock-login">开发登录</button>
        </div>
      </section>
    `
  }
  if (state.checkinStatus === 'loading') {
    return `
      <section class="panel">
        <div class="text-sm text-slate-500">NFC 打卡</div>
        <h2 class="mt-2 text-2xl font-black">正在提交</h2>
        <div class="mt-4 h-2 overflow-hidden rounded-full bg-slate-100">
          <div class="h-full w-2/3 animate-pulse rounded-full bg-blue-600"></div>
        </div>
      </section>
    `
  }
  if (state.checkinStatus?.success && state.checkinStatus.completed) {
    return `
      <section class="panel success">
        <div class="text-sm text-emerald-700">打卡成功</div>
        <h2 class="mt-2 text-3xl font-black">+${state.checkinStatus.awarded_points}</h2>
        <p class="mt-1 text-sm text-emerald-800">${escapeHtml(state.checkinStatus.message)}</p>
        <p class="mt-3 text-sm">当前总积分：<strong>${state.checkinStatus.total_points}</strong></p>
      </section>
    `
  }
  if (state.checkinStatus?.success && !state.checkinStatus.completed) {
    return `
      <section class="panel pending">
        <div class="text-sm text-blue-700">点位已记录</div>
        <h2 class="mt-2 text-2xl font-black">${state.checkinStatus.completed_point_count}/${state.checkinStatus.required_point_count}</h2>
        <p class="mt-1 text-sm text-blue-800">${escapeHtml(state.checkinStatus.message)}</p>
      </section>
    `
  }
  if (state.checkinStatus === 'failed') {
    return `
      <section class="panel danger">
        <div class="text-sm text-rose-700">打卡未完成</div>
        <h2 class="mt-2 text-2xl font-black">${escapeHtml(state.checkinError)}</h2>
      </section>
    `
  }
  return ''
}

function taskList() {
  const items = state.tasks.length
    ? state.tasks
        .map(
          (task) => `
            <li class="item">
              <div>
                <div class="font-semibold">${escapeHtml(task.title)}</div>
                <div class="text-xs text-slate-500">${task.start_time} - ${task.end_time}</div>
                <div class="text-xs text-slate-500">${completionRuleText(task)}</div>
              </div>
              <span class="pill">+${task.base_points}</span>
            </li>
          `,
        )
        .join('')
    : '<li class="empty">暂无进行中的任务</li>'
  return `<section class="panel"><h2 class="title">今日任务</h2><ul class="mt-3 space-y-2">${items}</ul></section>`
}

function rankingList() {
  const items = state.rankings.length
    ? state.rankings
        .map(
          (item) => `
            <li class="item">
              <div class="flex items-center gap-3">
                <span class="rank">${item.rank}</span>
                <span class="font-semibold">${escapeHtml(item.name)}</span>
              </div>
              <strong>${item.points}</strong>
            </li>
          `,
        )
        .join('')
    : '<li class="empty">暂无排行数据</li>'
  return `<section class="panel"><h2 class="title">本周排行</h2><ul class="mt-3 space-y-2">${items}</ul></section>`
}

function completionRuleText(task) {
  if (task.completion_rule === 'all') return '需完成全部点位'
  if (task.completion_rule === 'at_least') return `需完成至少 ${task.required_point_count || 1} 个点位`
  return '任一点位即可完成'
}

function announcementList() {
  const items = state.announcements.length
    ? state.announcements
        .map(
          (item) => `
            <article class="rounded-lg border border-slate-200 p-3">
              <h3 class="font-semibold">${escapeHtml(item.title)}</h3>
              <p class="mt-1 text-sm text-slate-600">${escapeHtml(item.content)}</p>
            </article>
          `,
        )
        .join('')
    : '<div class="empty">暂无公告</div>'
  return `<section class="panel"><h2 class="title">公告</h2><div class="mt-3 space-y-2">${items}</div></section>`
}

function transactionList() {
  const items = state.transactions.slice(0, 5).length
    ? state.transactions
        .slice(0, 5)
        .map(
          (item) => `
            <li class="item">
              <div>
                <div class="font-semibold">${escapeHtml(item.reason)}</div>
                <div class="text-xs text-slate-500">${new Date(item.created_at).toLocaleString()}</div>
              </div>
              <span class="pill">+${item.points}</span>
            </li>
          `,
        )
        .join('')
    : '<li class="empty">暂无积分流水</li>'
  return `<section class="panel"><h2 class="title">积分明细</h2><ul class="mt-3 space-y-2">${items}</ul></section>`
}

function signedOutView() {
  return `
    ${header()}
    <main class="mx-auto max-w-md px-4 py-4">
      ${checkinPanel()}
      <section class="panel">
        <div class="text-sm text-slate-500">欢迎</div>
        <h1 class="mt-2 text-3xl font-black">刷 NFC 完成趣味打卡</h1>
        <div class="mt-5 flex gap-2">
          <a class="btn primary flex-1 text-center" href="${loginUrl()}">飞书登录</a>
          <button class="btn" data-action="mock-login">开发登录</button>
        </div>
      </section>
    </main>
  `
}

function signedInView() {
  return `
    ${header()}
    <main class="mx-auto max-w-md space-y-4 px-4 py-4 pb-10">
      ${checkinPanel()}
      <section class="panel profile">
        <div class="text-sm text-slate-600">我的积分</div>
        <div class="mt-1 flex items-end justify-between">
          <div class="text-4xl font-black">${state.me.total_points}</div>
          <button class="btn small" data-action="logout">退出</button>
        </div>
      </section>
      ${taskList()}
      ${rankingList()}
      ${announcementList()}
      ${transactionList()}
    </main>
  `
}

function render() {
  app.innerHTML = state.me ? signedInView() : signedOutView()
  app.querySelectorAll('[data-action="mock-login"]').forEach((button) => {
    button.addEventListener('click', mockLogin)
  })
  app.querySelectorAll('[data-action="logout"]').forEach((button) => {
    button.addEventListener('click', logout)
  })
}

load()
