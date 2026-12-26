<!-- src/views/admin/DatabaseAdmin.vue -->
<template>
  <div class="db-admin-page">
    <el-row :gutter="16">
      <!-- 左侧：表列表 -->
      <el-col :span="5">
        <el-card shadow="never" class="table-card">
          <template #header>
            <span class="card-header">数据表（{{ tables.length }}）</span>
          </template>
          <el-input
            v-model="tableFilter"
            placeholder="筛选表名 / 注释"
            size="small"
            clearable
            style="margin-bottom: 10px"
          />
          <div class="table-list">
            <div
              v-for="t in filteredTables"
              :key="t.name"
              class="table-item"
              :class="{ active: t.name === currentTable }"
              @click="selectTable(t.name)"
            >
              <div class="t-label">{{ t.comment || t.name }}</div>
              <div class="t-name">{{ t.name }}</div>
            </div>
            <el-empty v-if="!filteredTables.length" description="无匹配表" :image-size="60" />
          </div>
        </el-card>
      </el-col>

      <!-- 右侧：数据表格 -->
      <el-col :span="19">
        <el-card shadow="never">
          <div class="toolbar">
            <div class="title-box">
              <h3>{{ currentMeta?.comment || currentTable || '数据库管理' }}</h3>
              <span class="physical-name">{{ currentTable }}</span>
              <el-tag size="small" type="info">共 {{ total }} 条</el-tag>
            </div>
            <div class="actions">
              <el-input
                v-model="keyword"
                placeholder="搜索文本字段"
                clearable
                style="width: 210px"
                @keyup.enter="onSearch"
                @clear="onSearch"
              />
              <el-button @click="onSearch">查询</el-button>
              <el-button type="primary" @click="openCreate">+ 新增</el-button>
              <el-button @click="loadRows()">刷新</el-button>
            </div>
          </div>

          <el-table
            :data="rows"
            v-loading="loading"
            border
            stripe
            size="small"
            max-height="62vh"
          >
            <el-table-column type="index" label="#" width="48" fixed />
            <el-table-column
              v-for="col in columns"
              :key="col.name"
              :prop="col.name"
              :min-width="columnWidth(col)"
              show-overflow-tooltip
            >
              <template #header>
                <span>{{ col.label }}</span>
                <span class="col-name">{{ col.name }}</span>
              </template>
              <template #default="{ row }">
                <el-tag
                  v-if="col.type === 'boolean'"
                  :type="row[col.name] ? 'success' : 'info'"
                  size="small"
                >
                  {{ row[col.name] ? '是' : '否' }}
                </el-tag>
                <span v-else-if="isVirtualNull(row[col.name])" class="null-value">
                  {{ row[col.name] === '' ? '空字符串' : 'NULL' }}
                </span>
                <span v-else>{{ displayValue(col, row[col.name]) }}</span>
              </template>
            </el-table-column>
            <el-table-column label="操作" width="120" fixed="right">
              <template #default="{ row }">
                <el-button link type="primary" size="small" @click="openEdit(row)">
                  编辑
                </el-button>
                <el-button link type="danger" size="small" @click="onDelete(row)">
                  删除
                </el-button>
              </template>
            </el-table-column>
          </el-table>

          <el-pagination
            class="pager"
            v-model:current-page="page"
            v-model:page-size="pageSize"
            :total="total"
            :page-sizes="[20, 50, 100]"
            layout="total, sizes, prev, pager, next, jumper"
            @current-change="onPageChange"
            @size-change="onSizeChange"
          />
        </el-card>
      </el-col>
    </el-row>

    <!-- 新增 / 编辑对话框 -->
    <el-dialog
      v-model="dialogVisible"
      :title="`${isEdit ? '编辑' : '新增'}记录 · ${currentMeta?.comment || currentTable}`"
      width="660px"
      :close-on-click-modal="false"
      destroy-on-close
    >
      <el-form
        ref="formRef"
        :model="formData"
        :rules="formRules"
        label-width="180px"
        class="edit-form"
      >
        <el-form-item v-for="col in columns" :key="col.name" :label="col.label" :prop="col.name">
          <!-- 主键：编辑时禁用；自增主键新增时也禁用 -->
          <el-input
            v-if="col.pk"
            v-model="formData[col.name]"
            :disabled="isEdit || col.autoincrement"
            :placeholder="col.autoincrement ? '自增，无需填写' : '主键值'"
          />

          <!-- 密码：不回显，留空不改 -->
          <el-input
            v-else-if="col.password"
            v-model="formData[col.name]"
            type="password"
            show-password
            :placeholder="isEdit ? '留空表示不修改密码' : '请输入密码（必填）'"
          />

          <!-- 布尔 -->
          <el-switch
            v-else-if="col.type === 'boolean'"
            v-model="formData[col.name]"
          />

          <!-- 外键下拉 -->
          <el-select
            v-else-if="col.fk"
            v-model="formData[col.name]"
            filterable
            clearable
            :placeholder="`选择关联的 ${col.fk.ref_table} 记录`"
            style="width: 100%"
          >
            <el-option
              v-for="opt in fkOptions[col.fk.ref_table] || []"
              :key="opt.value"
              :label="opt.label"
              :value="opt.value"
            />
          </el-select>

          <!-- 日期时间 -->
          <el-date-picker
            v-else-if="col.type === 'datetime'"
            v-model="formData[col.name]"
            type="datetime"
            value-format="YYYY-MM-DD HH:mm:ss"
            placeholder="选择日期时间"
            style="width: 100%"
          />
          <el-date-picker
            v-else-if="col.type === 'date'"
            v-model="formData[col.name]"
            type="date"
            value-format="YYYY-MM-DD"
            placeholder="选择日期"
            style="width: 100%"
          />

          <!-- 数字 -->
          <el-input-number
            v-else-if="col.type === 'integer' || col.type === 'float'"
            v-model="formData[col.name]"
            :precision="col.type === 'integer' ? 0 : 2"
            controls-position="right"
            style="width: 100%"
          />

          <!-- 长文本 / JSON -->
          <el-input
            v-else-if="col.type === 'textarea' || col.type === 'json'"
            v-model="formData[col.name]"
            type="textarea"
            :rows="3"
            :placeholder="col.db_type"
          />

          <!-- 普通字符串 -->
          <el-input
            v-else
            v-model="formData[col.name]"
            :placeholder="col.comment || col.db_type"
          />

          <div class="field-hint">
            <span class="hint-name">{{ col.name }}</span>
            <span class="hint-type">{{ col.db_type }}</span>
            <span v-if="col.fk" class="hint-fk">→ {{ col.fk.ref_table }}</span>
          </div>
        </el-form-item>
      </el-form>

      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="onSave">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted, nextTick } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  getDbTables,
  getDbRows,
  getDbOptions,
  createDbRow,
  updateDbRow,
  deleteDbRow
} from '@/api/dbAdmin'

const tables = ref([])
const tableFilter = ref('')
const currentTable = ref('')
const rows = ref([])
const total = ref(0)
const page = ref(1)
const pageSize = ref(20)
const keyword = ref('')
const loading = ref(false)

const dialogVisible = ref(false)
const isEdit = ref(false)
const saving = ref(false)
const formRef = ref()
const formData = reactive({})
const editingPk = ref({})
const fkOptions = reactive({})

const filteredTables = computed(() => {
  const k = tableFilter.value.trim().toLowerCase()
  if (!k) return tables.value
  return tables.value.filter(
    (t) =>
      t.name.toLowerCase().includes(k) ||
      (t.comment || '').toLowerCase().includes(k)
  )
})

const currentMeta = computed(() =>
  tables.value.find((t) => t.name === currentTable.value)
)
const columns = computed(() => currentMeta.value?.columns || [])

const formRules = computed(() => {
  const rules = {}
  for (const col of columns.value) {
    if (col.password) {
      if (!isEdit.value) {
        rules[col.name] = [{ required: true, message: '请输入密码', trigger: 'blur' }]
      }
      continue
    }
    if (col.pk && col.autoincrement) continue
    // 非空、无任何默认值、非主键的字段才强制前端必填
    if (!col.nullable && !col.pk && !col.has_default) {
      rules[col.name] = [
        { required: true, message: `请填写${col.label}`, trigger: 'blur' }
      ]
    }
  }
  return rules
})

function columnWidth(col) {
  if (col.type === 'textarea' || col.type === 'json') return 220
  if (col.type === 'datetime') return 165
  if (col.password) return 110
  return 130
}

function isVirtualNull(value) {
  return value === null || value === undefined || value === ''
}

function displayValue(col, value) {
  if (value === null || value === undefined) return 'NULL'
  if (value === '') return '空字符串'
  if (col.type === 'json' && typeof value === 'object') return JSON.stringify(value)
  return String(value)
}

function pkOf(row) {
  const pk = {}
  for (const key of currentMeta.value.primary_keys) {
    pk[key] = row[key]
  }
  return pk
}

async function loadTables() {
  tables.value = (await getDbTables()) || []
  if (tables.value.length) {
    selectTable(tables.value[0].name)
  }
}

function selectTable(name) {
  currentTable.value = name
  page.value = 1
  keyword.value = ''
  loadRows()
}

async function loadRows() {
  if (!currentTable.value) return
  loading.value = true
  try {
    const res = await getDbRows(currentTable.value, {
      page: page.value,
      page_size: pageSize.value,
      keyword: keyword.value || undefined
    })
    rows.value = res.items || []
    total.value = res.total || 0
  } finally {
    loading.value = false
  }
}

function onSearch() {
  page.value = 1
  loadRows()
}

function onPageChange(p) {
  page.value = p
  loadRows()
}

function onSizeChange(size) {
  pageSize.value = size
  page.value = 1
  loadRows()
}

async function loadFkOptions() {
  const refTables = [
    ...new Set(columns.value.filter((c) => c.fk).map((c) => c.fk.ref_table))
  ]
  await Promise.all(
    refTables.map(async (t) => {
      if (!fkOptions[t]) {
        try {
          fkOptions[t] = (await getDbOptions(t)) || []
        } catch (e) {
          fkOptions[t] = []
        }
      }
    })
  )
}

function initFormData(mode, row) {
  Object.keys(formData).forEach((k) => delete formData[k])
  for (const col of columns.value) {
    if (mode === 'edit') {
      formData[col.name] = col.password ? '' : row?.[col.name] ?? null
      continue
    }
    // 新增：按类型 / 默认值初始化
    if (col.password) {
      formData[col.name] = ''
    } else if (col.type === 'boolean') {
      formData[col.name] = col.default !== null ? col.default : false
    } else if (col.type === 'integer' || col.type === 'float') {
      formData[col.name] = col.default !== null ? col.default : undefined
    } else if (col.default !== null) {
      formData[col.name] = col.default
    } else {
      formData[col.name] = col.nullable ? null : ''
    }
  }
}

async function openCreate() {
  isEdit.value = false
  editingPk.value = {}
  initFormData('create')
  dialogVisible.value = true
  await loadFkOptions()
  await nextTick()
  formRef.value?.clearValidate()
}

async function openEdit(row) {
  isEdit.value = true
  editingPk.value = pkOf(row)
  initFormData('edit', row)
  dialogVisible.value = true
  await loadFkOptions()
  await nextTick()
  formRef.value?.clearValidate()
}

async function onSave() {
  try {
    await formRef.value.validate()
  } catch (e) {
    return
  }
  saving.value = true
  try {
    const values = { ...formData }
    if (isEdit.value) {
      // 主键由 pk 条件传递，不放入更新字段
      for (const key of currentMeta.value.primary_keys) delete values[key]
      await updateDbRow(currentTable.value, editingPk.value, values)
      ElMessage.success('保存成功')
    } else {
      await createDbRow(currentTable.value, values)
      ElMessage.success('新增成功')
    }
    dialogVisible.value = false
    loadRows()
  } catch (e) {
    /* 错误提示由请求拦截器统一处理 */
  } finally {
    saving.value = false
  }
}

async function onDelete(row) {
  const pk = pkOf(row)
  const desc = Object.entries(pk)
    .map(([k, v]) => `${k}=${v}`)
    .join(', ')
  try {
    await ElMessageBox.confirm(
      `确定删除「${currentMeta.value?.comment || currentTable.value}」中 ${desc} 的记录吗？该操作不可恢复，且可能受外键关联限制。`,
      '删除确认',
      {
        type: 'warning',
        confirmButtonText: '确认删除',
        cancelButtonText: '取消',
        confirmButtonClass: 'el-button--danger'
      }
    )
  } catch (e) {
    return // 用户取消
  }
  try {
    await deleteDbRow(currentTable.value, pk)
    ElMessage.success('删除成功')
    loadRows()
  } catch (e) {
    /* 拦截器已提示 */
  }
}

onMounted(loadTables)
</script>

<style scoped>
.db-admin-page {
  max-width: 1500px;
  margin: 0 auto;
  padding: 20px;
}
.card-header {
  font-weight: 600;
}
.table-list {
  max-height: 72vh;
  overflow-y: auto;
}
.table-item {
  padding: 8px 10px;
  border-radius: 6px;
  cursor: pointer;
  margin-bottom: 4px;
  border: 1px solid transparent;
}
.table-item:hover {
  background: #f5f7fa;
}
.table-item.active {
  background: #ecf0ff;
  border-color: #c6d0ff;
}
.t-label {
  font-size: 13px;
  color: #303133;
  font-weight: 500;
}
.t-name {
  font-size: 11px;
  color: #909399;
  font-family: ui-monospace, monospace;
}
.toolbar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
  margin-bottom: 14px;
  flex-wrap: wrap;
}
.title-box {
  display: flex;
  align-items: center;
  gap: 10px;
}
.title-box h3 {
  margin: 0;
}
.physical-name {
  font-size: 12px;
  color: #909399;
  font-family: ui-monospace, monospace;
}
.actions {
  display: flex;
  gap: 8px;
}
.col-name {
  display: block;
  font-size: 10px;
  color: #b0b3bb;
  font-weight: normal;
}
.null-value {
  color: #c0c4cc;
  font-style: italic;
}
.pager {
  margin-top: 14px;
  display: flex;
  justify-content: flex-end;
}
.field-hint {
  font-size: 11px;
  color: #a8abb2;
  line-height: 1.4;
  margin-top: 2px;
}
.hint-name {
  font-family: ui-monospace, monospace;
  margin-right: 8px;
}
.hint-type {
  margin-right: 8px;
}
.hint-fk {
  color: #7c8cf0;
}
.edit-form :deep(.el-form-item) {
  margin-bottom: 14px;
}
</style>
