<template>
  <el-container class="layout">
    <el-aside width="220px" class="sidebar">
      <div class="brand">NFC 趣味打卡</div>
      <el-menu
        :default-active="active"
        background-color="#111827"
        text-color="#cbd5e1"
        active-text-color="#ffffff"
        @select="active = $event"
      >
        <el-menu-item index="dashboard">数据总览</el-menu-item>
        <el-menu-item index="points">NFC 点位</el-menu-item>
        <el-menu-item index="tasks">打卡任务</el-menu-item>
        <el-menu-item index="rewards">奖励规则</el-menu-item>
        <el-menu-item index="announcements">公告通知</el-menu-item>
        <el-menu-item index="users">用户管理</el-menu-item>
        <el-menu-item index="records">数据记录</el-menu-item>
      </el-menu>
    </el-aside>

    <el-container>
      <el-header class="topbar">
        <strong>{{ pageTitle }}</strong>
        <div class="toolbar">
          <span v-if="me">{{ me.name }}</span>
          <el-button v-if="!me" type="primary" @click="handleMockLogin">开发登录</el-button>
          <el-button v-else @click="handleLogout">退出</el-button>
        </div>
      </el-header>

      <el-main class="content">
        <section v-if="active === 'dashboard'">
          <div class="stats-grid">
            <div v-for="item in statItems" :key="item.label" class="stat">
              <div class="stat-label">{{ item.label }}</div>
              <div class="stat-value">{{ item.value }}</div>
            </div>
          </div>
          <div class="panel">
            <div class="section-head">
              <h2 class="section-title">运营趋势</h2>
              <el-button @click="loadAll">刷新</el-button>
            </div>
            <div ref="chartRef" class="chart"></div>
          </div>
        </section>

        <section v-if="active === 'points'" class="panel">
          <div class="section-head">
            <h2 class="section-title">NFC 点位</h2>
            <el-button type="primary" @click="openPointDialog()">新增点位</el-button>
          </div>
          <el-table :data="points" border>
            <el-table-column prop="name" label="名称" min-width="140" />
            <el-table-column prop="location" label="位置" min-width="160" />
            <el-table-column prop="code" label="点位码" width="150" />
            <el-table-column label="状态" width="90">
              <template #default="{ row }">
                <el-tag :type="row.is_active ? 'success' : 'info'">{{ row.is_active ? '启用' : '停用' }}</el-tag>
              </template>
            </el-table-column>
            <el-table-column label="NFC URL" min-width="280">
              <template #default="{ row }">
                <span class="copy-url">{{ row.checkin_url }}</span>
              </template>
            </el-table-column>
            <el-table-column label="操作" width="190" fixed="right">
              <template #default="{ row }">
                <el-button size="small" @click="openPointDialog(row)">编辑</el-button>
                <el-button size="small" type="danger" @click="deleteItem(`/api/admin/points/${row.id}`, loadPoints)">删除</el-button>
              </template>
            </el-table-column>
          </el-table>
        </section>

        <section v-if="active === 'tasks'" class="panel">
          <div class="section-head">
            <h2 class="section-title">打卡任务</h2>
            <el-button type="primary" @click="openTaskDialog()">新增任务</el-button>
          </div>
          <el-table :data="tasks" border>
            <el-table-column prop="title" label="任务" min-width="150" />
            <el-table-column prop="repeat_type" label="循环" width="100" />
            <el-table-column label="点位规则" width="130">
              <template #default="{ row }">{{ completionRuleText(row) }}</template>
            </el-table-column>
            <el-table-column label="日期" min-width="180">
              <template #default="{ row }">{{ row.start_date }} 至 {{ row.end_date || row.start_date }}</template>
            </el-table-column>
            <el-table-column label="时间" width="170">
              <template #default="{ row }">{{ row.start_time }} - {{ row.end_time }}</template>
            </el-table-column>
            <el-table-column prop="base_points" label="积分" width="90" />
            <el-table-column label="点位" min-width="180">
              <template #default="{ row }">{{ row.points?.map((p) => p.name).join('、') }}</template>
            </el-table-column>
            <el-table-column label="状态" width="90">
              <template #default="{ row }">
                <el-tag :type="row.is_active ? 'success' : 'info'">{{ row.is_active ? '启用' : '停用' }}</el-tag>
              </template>
            </el-table-column>
            <el-table-column label="操作" width="190" fixed="right">
              <template #default="{ row }">
                <el-button size="small" @click="openTaskDialog(row)">编辑</el-button>
                <el-button size="small" type="danger" @click="deleteItem(`/api/admin/tasks/${row.id}`, loadTasks)">删除</el-button>
              </template>
            </el-table-column>
          </el-table>
        </section>

        <section v-if="active === 'rewards'" class="panel">
          <div class="section-head">
            <h2 class="section-title">奖励规则</h2>
            <el-button type="primary" @click="openRewardDialog()">新增规则</el-button>
          </div>
          <el-table :data="rewardRules" border>
            <el-table-column prop="name" label="名称" min-width="150" />
            <el-table-column prop="rule_type" label="类型" width="110" />
            <el-table-column prop="threshold_days" label="连续天数" width="110" />
            <el-table-column prop="bonus_points" label="奖励积分" width="110" />
            <el-table-column label="任务" min-width="150">
              <template #default="{ row }">{{ taskName(row.task_id) || '全部任务' }}</template>
            </el-table-column>
            <el-table-column label="状态" width="90">
              <template #default="{ row }">
                <el-tag :type="row.is_active ? 'success' : 'info'">{{ row.is_active ? '启用' : '停用' }}</el-tag>
              </template>
            </el-table-column>
            <el-table-column label="操作" width="190" fixed="right">
              <template #default="{ row }">
                <el-button size="small" @click="openRewardDialog(row)">编辑</el-button>
                <el-button size="small" type="danger" @click="deleteItem(`/api/admin/reward-rules/${row.id}`, loadRewardRules)">删除</el-button>
              </template>
            </el-table-column>
          </el-table>
        </section>

        <section v-if="active === 'announcements'" class="panel">
          <div class="section-head">
            <h2 class="section-title">公告通知</h2>
            <el-button type="primary" @click="openAnnouncementDialog()">新增公告</el-button>
          </div>
          <el-table :data="announcements" border>
            <el-table-column prop="title" label="标题" min-width="180" />
            <el-table-column prop="content" label="内容" min-width="280" show-overflow-tooltip />
            <el-table-column label="状态" width="90">
              <template #default="{ row }">
                <el-tag :type="row.is_published ? 'success' : 'info'">{{ row.is_published ? '已发布' : '草稿' }}</el-tag>
              </template>
            </el-table-column>
            <el-table-column prop="published_at" label="发布时间" width="190" />
            <el-table-column label="操作" width="190" fixed="right">
              <template #default="{ row }">
                <el-button size="small" @click="openAnnouncementDialog(row)">编辑</el-button>
                <el-button size="small" type="danger" @click="deleteItem(`/api/admin/announcements/${row.id}`, loadAnnouncements)">删除</el-button>
              </template>
            </el-table-column>
          </el-table>
        </section>

        <section v-if="active === 'users'" class="panel">
          <div class="section-head">
            <h2 class="section-title">用户管理</h2>
            <div class="toolbar">
              <el-input v-model="userQuery" placeholder="搜索姓名" clearable @keyup.enter="loadUsers" />
              <el-button @click="loadUsers">查询</el-button>
              <el-button @click="syncFeishu">同步飞书</el-button>
            </div>
          </div>
          <el-table :data="users" border>
            <el-table-column prop="name" label="姓名" min-width="140" />
            <el-table-column prop="email" label="邮箱" min-width="180" />
            <el-table-column prop="total_points" label="积分" width="100" sortable />
            <el-table-column label="角色" min-width="160">
              <template #default="{ row }">{{ row.roles?.map((role) => role.name).join('、') }}</template>
            </el-table-column>
            <el-table-column prop="status" label="状态" width="100" />
          </el-table>
        </section>

        <section v-if="active === 'records'" class="panel">
          <div class="section-head">
            <h2 class="section-title">数据记录</h2>
            <el-button @click="loadRecords">刷新</el-button>
          </div>
          <el-tabs>
            <el-tab-pane label="打卡记录">
              <el-table :data="checkins" border>
                <el-table-column prop="id" label="ID" width="80" />
                <el-table-column prop="user_id" label="用户" width="90" />
                <el-table-column prop="task_id" label="任务" width="90" />
                <el-table-column prop="point_id" label="点位" width="90" />
                <el-table-column prop="occurred_at" label="时间" min-width="190" />
                <el-table-column prop="total_points" label="积分" width="90" />
              </el-table>
            </el-tab-pane>
            <el-tab-pane label="点位扫描">
              <el-table :data="checkinScans" border>
                <el-table-column prop="id" label="ID" width="80" />
                <el-table-column prop="user_id" label="用户" width="90" />
                <el-table-column prop="task_id" label="任务" width="90" />
                <el-table-column prop="point_id" label="点位" width="90" />
                <el-table-column prop="occurred_at" label="扫描时间" min-width="190" />
              </el-table>
            </el-tab-pane>
            <el-tab-pane label="积分流水">
              <el-table :data="transactions" border>
                <el-table-column prop="id" label="ID" width="80" />
                <el-table-column prop="user_id" label="用户" width="90" />
                <el-table-column prop="transaction_type" label="类型" width="130" />
                <el-table-column prop="points" label="积分" width="90" />
                <el-table-column prop="reason" label="原因" min-width="220" />
                <el-table-column prop="created_at" label="时间" min-width="190" />
              </el-table>
            </el-tab-pane>
          </el-tabs>
        </section>
      </el-main>
    </el-container>
  </el-container>

  <el-dialog v-model="pointDialog" title="NFC 点位" width="520px">
    <el-form :model="pointForm" label-width="90px">
      <el-form-item label="名称"><el-input v-model="pointForm.name" /></el-form-item>
      <el-form-item label="位置"><el-input v-model="pointForm.location" /></el-form-item>
      <el-form-item label="说明"><el-input v-model="pointForm.description" type="textarea" /></el-form-item>
      <el-form-item label="启用"><el-switch v-model="pointForm.is_active" /></el-form-item>
    </el-form>
    <template #footer>
      <el-button @click="pointDialog = false">取消</el-button>
      <el-button type="primary" @click="savePoint">保存</el-button>
    </template>
  </el-dialog>

  <el-dialog v-model="taskDialog" title="打卡任务" width="680px">
    <el-form :model="taskForm" label-width="90px">
      <el-form-item label="标题"><el-input v-model="taskForm.title" /></el-form-item>
      <el-form-item label="说明"><el-input v-model="taskForm.description" type="textarea" /></el-form-item>
      <el-form-item label="循环">
        <el-select v-model="taskForm.repeat_type">
          <el-option label="单次" value="once" />
          <el-option label="每日" value="daily" />
          <el-option label="工作日" value="workday" />
          <el-option label="每周" value="weekly" />
        </el-select>
      </el-form-item>
      <el-form-item label="日期">
        <el-date-picker v-model="taskForm.start_date" value-format="YYYY-MM-DD" placeholder="开始日期" />
        <el-date-picker v-model="taskForm.end_date" value-format="YYYY-MM-DD" placeholder="结束日期" style="margin-left: 8px" />
      </el-form-item>
      <el-form-item label="时间">
        <el-time-picker v-model="taskForm.start_time" value-format="HH:mm:ss" placeholder="开始时间" />
        <el-time-picker v-model="taskForm.end_time" value-format="HH:mm:ss" placeholder="结束时间" style="margin-left: 8px" />
      </el-form-item>
      <el-form-item v-if="taskForm.repeat_type === 'weekly'" label="星期">
        <el-select v-model="taskForm.weekdays" multiple>
          <el-option v-for="day in weekdays" :key="day.value" :label="day.label" :value="day.value" />
        </el-select>
      </el-form-item>
      <el-form-item label="点位">
        <el-select v-model="taskForm.point_ids" multiple filterable>
          <el-option v-for="point in points" :key="point.id" :label="point.name" :value="point.id" />
        </el-select>
      </el-form-item>
      <el-form-item label="点位规则">
        <el-select v-model="taskForm.completion_rule">
          <el-option label="任一点位完成" value="any" />
          <el-option label="全部点位完成" value="all" />
          <el-option label="至少 N 个点位" value="at_least" />
        </el-select>
      </el-form-item>
      <el-form-item v-if="taskForm.completion_rule === 'at_least'" label="至少数量">
        <el-input-number v-model="taskForm.required_point_count" :min="1" :max="taskForm.point_ids?.length || 1" />
      </el-form-item>
      <el-form-item label="积分"><el-input-number v-model="taskForm.base_points" :min="0" /></el-form-item>
      <el-form-item label="启用"><el-switch v-model="taskForm.is_active" /></el-form-item>
    </el-form>
    <template #footer>
      <el-button @click="taskDialog = false">取消</el-button>
      <el-button type="primary" @click="saveTask">保存</el-button>
    </template>
  </el-dialog>

  <el-dialog v-model="rewardDialog" title="奖励规则" width="560px">
    <el-form :model="rewardForm" label-width="100px">
      <el-form-item label="名称"><el-input v-model="rewardForm.name" /></el-form-item>
      <el-form-item label="类型">
        <el-select v-model="rewardForm.rule_type">
          <el-option label="连续奖励" value="streak" />
          <el-option label="特殊奖励" value="special" />
        </el-select>
      </el-form-item>
      <el-form-item label="关联任务">
        <el-select v-model="rewardForm.task_id" clearable>
          <el-option v-for="task in tasks" :key="task.id" :label="task.title" :value="task.id" />
        </el-select>
      </el-form-item>
      <el-form-item label="连续天数"><el-input-number v-model="rewardForm.threshold_days" :min="1" /></el-form-item>
      <el-form-item label="奖励积分"><el-input-number v-model="rewardForm.bonus_points" :min="0" /></el-form-item>
      <el-form-item label="启用"><el-switch v-model="rewardForm.is_active" /></el-form-item>
    </el-form>
    <template #footer>
      <el-button @click="rewardDialog = false">取消</el-button>
      <el-button type="primary" @click="saveReward">保存</el-button>
    </template>
  </el-dialog>

  <el-dialog v-model="announcementDialog" title="公告通知" width="560px">
    <el-form :model="announcementForm" label-width="80px">
      <el-form-item label="标题"><el-input v-model="announcementForm.title" /></el-form-item>
      <el-form-item label="内容"><el-input v-model="announcementForm.content" type="textarea" :rows="5" /></el-form-item>
      <el-form-item label="发布"><el-switch v-model="announcementForm.is_published" /></el-form-item>
    </el-form>
    <template #footer>
      <el-button @click="announcementDialog = false">取消</el-button>
      <el-button type="primary" @click="saveAnnouncement">保存</el-button>
    </template>
  </el-dialog>
</template>

<script setup>
import * as echarts from 'echarts'
import { computed, nextTick, onMounted, ref, watch } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { api, getMe, logout, mockLogin } from './api'

const active = ref('dashboard')
const me = ref(null)
const stats = ref({})
const points = ref([])
const tasks = ref([])
const rewardRules = ref([])
const announcements = ref([])
const users = ref([])
const checkins = ref([])
const checkinScans = ref([])
const transactions = ref([])
const userQuery = ref('')
const chartRef = ref(null)
let chart

const pointDialog = ref(false)
const taskDialog = ref(false)
const rewardDialog = ref(false)
const announcementDialog = ref(false)

const pointForm = ref({})
const taskForm = ref({})
const rewardForm = ref({})
const announcementForm = ref({})

const weekdays = [
  { label: '周一', value: 0 },
  { label: '周二', value: 1 },
  { label: '周三', value: 2 },
  { label: '周四', value: 3 },
  { label: '周五', value: 4 },
  { label: '周六', value: 5 },
  { label: '周日', value: 6 },
]

const pageTitle = computed(() => ({
  dashboard: '数据总览',
  points: 'NFC 点位',
  tasks: '打卡任务',
  rewards: '奖励规则',
  announcements: '公告通知',
  users: '用户管理',
  records: '数据记录',
}[active.value]))

const statItems = computed(() => [
  { label: '用户数', value: stats.value.user_count ?? 0 },
  { label: '启用任务', value: stats.value.active_task_count ?? 0 },
  { label: '点位数', value: stats.value.point_count ?? 0 },
  { label: '今日打卡', value: stats.value.today_checkin_count ?? 0 },
  { label: '累计发放积分', value: stats.value.total_points_issued ?? 0 },
])

function today() {
  return new Date().toISOString().slice(0, 10)
}

async function loadMe() {
  try {
    me.value = (await getMe()).data
  } catch {
    me.value = null
  }
}

async function handleMockLogin() {
  await mockLogin()
  await loadAll()
  ElMessage.success('已登录')
}

async function handleLogout() {
  await logout()
  me.value = null
  ElMessage.success('已退出')
}

async function loadStats() {
  stats.value = (await api.get('/api/admin/stats')).data
  renderChart()
}

async function loadPoints() {
  points.value = (await api.get('/api/admin/points')).data
}

async function loadTasks() {
  tasks.value = (await api.get('/api/admin/tasks')).data
}

async function loadRewardRules() {
  rewardRules.value = (await api.get('/api/admin/reward-rules')).data
}

async function loadAnnouncements() {
  announcements.value = (await api.get('/api/admin/announcements')).data
}

async function loadUsers() {
  users.value = (await api.get('/api/admin/users', { params: { q: userQuery.value || undefined } })).data
}

async function loadRecords() {
  const [recordRes, scanRes, transactionRes] = await Promise.all([
    api.get('/api/admin/checkins'),
    api.get('/api/admin/checkin-scans'),
    api.get('/api/admin/point-transactions'),
  ])
  checkins.value = recordRes.data
  checkinScans.value = scanRes.data
  transactions.value = transactionRes.data
}

async function loadAll() {
  await loadMe()
  if (!me.value) return
  await Promise.all([
    loadStats(),
    loadPoints(),
    loadTasks(),
    loadRewardRules(),
    loadAnnouncements(),
    loadUsers(),
    loadRecords(),
  ])
}

function renderChart() {
  nextTick(() => {
    if (!chartRef.value) return
    chart ||= echarts.init(chartRef.value)
    chart.setOption({
      color: ['#2563eb', '#16a34a', '#f59e0b'],
      tooltip: {},
      grid: { left: 40, right: 20, top: 30, bottom: 30 },
      xAxis: { type: 'category', data: ['用户', '任务', '点位', '今日打卡', '积分'] },
      yAxis: { type: 'value' },
      series: [
        {
          type: 'bar',
          data: statItems.value.map((item) => item.value),
          barMaxWidth: 42,
        },
      ],
    })
  })
}

function taskName(taskId) {
  return tasks.value.find((item) => item.id === taskId)?.title
}

function completionRuleText(row) {
  if (row.completion_rule === 'all') return '全部点位'
  if (row.completion_rule === 'at_least') return `至少 ${row.required_point_count || 1} 个`
  return '任一点位'
}

function openPointDialog(row) {
  pointForm.value = row ? { ...row } : { name: '', location: '', description: '', is_active: true }
  pointDialog.value = true
}

async function savePoint() {
  const payload = {
    name: pointForm.value.name,
    location: pointForm.value.location || '',
    description: pointForm.value.description || '',
    is_active: pointForm.value.is_active,
  }
  if (pointForm.value.id) {
    await api.put(`/api/admin/points/${pointForm.value.id}`, payload)
  } else {
    await api.post('/api/admin/points', payload)
  }
  pointDialog.value = false
  await loadPoints()
  ElMessage.success('已保存')
}

function openTaskDialog(row) {
  taskForm.value = row
    ? { ...row, point_ids: row.points?.map((point) => point.id) || [] }
    : {
        title: '',
        description: '',
        repeat_type: 'daily',
        start_date: today(),
        end_date: null,
        start_time: '09:00:00',
        end_time: '18:00:00',
        weekdays: [],
        completion_rule: 'any',
        required_point_count: null,
        base_points: 1,
        is_active: true,
        point_ids: [],
      }
  taskDialog.value = true
}

async function saveTask() {
  const payload = { ...taskForm.value }
  delete payload.points
  delete payload.created_at
  if (payload.completion_rule !== 'at_least') {
    payload.required_point_count = null
  }
  if (payload.id) {
    await api.put(`/api/admin/tasks/${payload.id}`, payload)
  } else {
    await api.post('/api/admin/tasks', payload)
  }
  taskDialog.value = false
  await Promise.all([loadTasks(), loadStats()])
  ElMessage.success('已保存')
}

function openRewardDialog(row) {
  rewardForm.value = row
    ? { ...row }
    : {
        name: '',
        rule_type: 'streak',
        task_id: null,
        threshold_days: 7,
        bonus_points: 5,
        starts_at: null,
        ends_at: null,
        is_active: true,
      }
  rewardDialog.value = true
}

async function saveReward() {
  const payload = { ...rewardForm.value }
  if (payload.id) {
    await api.put(`/api/admin/reward-rules/${payload.id}`, payload)
  } else {
    await api.post('/api/admin/reward-rules', payload)
  }
  rewardDialog.value = false
  await loadRewardRules()
  ElMessage.success('已保存')
}

function openAnnouncementDialog(row) {
  announcementForm.value = row
    ? { ...row }
    : { title: '', content: '', is_published: false }
  announcementDialog.value = true
}

async function saveAnnouncement() {
  const payload = {
    title: announcementForm.value.title,
    content: announcementForm.value.content,
    is_published: announcementForm.value.is_published,
  }
  if (announcementForm.value.id) {
    await api.put(`/api/admin/announcements/${announcementForm.value.id}`, payload)
  } else {
    await api.post('/api/admin/announcements', payload)
  }
  announcementDialog.value = false
  await loadAnnouncements()
  ElMessage.success('已保存')
}

async function deleteItem(url, reload) {
  await ElMessageBox.confirm('确认删除该数据？', '删除确认', { type: 'warning' })
  await api.delete(url)
  await reload()
  ElMessage.success('已删除')
}

async function syncFeishu() {
  const res = await api.post('/api/admin/feishu/sync')
  ElMessage.success(res.data.message)
}

watch(active, async (value) => {
  if (!me.value) return
  if (value === 'dashboard') await loadStats()
  if (value === 'points') await loadPoints()
  if (value === 'tasks') await Promise.all([loadTasks(), loadPoints()])
  if (value === 'rewards') await Promise.all([loadRewardRules(), loadTasks()])
  if (value === 'announcements') await loadAnnouncements()
  if (value === 'users') await loadUsers()
  if (value === 'records') await loadRecords()
})

onMounted(loadAll)
</script>
