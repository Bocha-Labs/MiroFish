<template>
  <div class="bocha-panel">
    <div class="panel-header">
      <div>
        <div class="panel-title">{{ $t('home.bochaSearchTitle') }}</div>
        <div class="panel-desc">{{ $t('home.bochaSearchDesc') }}</div>
      </div>
      <div class="summary-lock">{{ $t('home.bochaSummaryLocked') }}</div>
    </div>

    <div class="form-grid">
      <label class="field field-span-2">
        <span class="field-label">{{ $t('home.bochaApiKey') }}</span>
        <input
          v-model="searchForm.apiKey"
          class="text-input"
          type="password"
          :placeholder="$t('home.bochaApiKeyPlaceholder')"
          :disabled="isDisabled"
        />
      </label>

      <label class="field field-span-2">
        <span class="field-label">{{ $t('home.bochaQuery') }}</span>
        <input
          v-model="searchForm.query"
          class="text-input"
          type="text"
          :placeholder="$t('home.bochaQueryPlaceholder')"
          :disabled="isDisabled"
          @keyup.enter="runSearch"
        />
      </label>

      <label class="field">
        <span class="field-label">{{ $t('home.bochaCount') }}</span>
        <input
          v-model.number="searchForm.count"
          class="text-input"
          type="number"
          min="1"
          max="50"
          :disabled="isDisabled"
        />
      </label>

      <label class="field">
        <span class="field-label">{{ $t('home.bochaFreshness') }}</span>
        <select v-model="searchForm.freshness" class="text-input" :disabled="isDisabled">
          <option
            v-for="option in freshnessOptions"
            :key="option.value"
            :value="option.value"
          >
            {{ option.label }}
          </option>
        </select>
      </label>

      <label class="field">
        <span class="field-label">{{ $t('home.bochaInclude') }}</span>
        <input
          v-model="searchForm.include"
          class="text-input"
          type="text"
          :placeholder="$t('home.bochaDomainPlaceholder')"
          :disabled="isDisabled"
        />
      </label>

      <label class="field">
        <span class="field-label">{{ $t('home.bochaExclude') }}</span>
        <input
          v-model="searchForm.exclude"
          class="text-input"
          type="text"
          :placeholder="$t('home.bochaDomainPlaceholder')"
          :disabled="isDisabled"
        />
      </label>
    </div>

    <div class="action-row">
      <button class="search-btn" :disabled="!canSearch" @click="runSearch">
        {{ searching ? $t('home.bochaSearching') : $t('home.bochaSearchButton') }}
      </button>
      <button class="add-btn" :disabled="selectedResults.length === 0 || isDisabled" @click="appendSelectedResults">
        {{ $t('home.bochaAddSelected', { count: selectedResults.length }) }}
      </button>
    </div>

    <div class="helper-row">
      <span>{{ $t('home.bochaHelper') }}</span>
      <span>{{ $t('home.bochaSessionHint') }}</span>
    </div>

    <div v-if="searchError" class="error-box">{{ searchError }}</div>

    <div v-if="searchSessions.length > 0" class="session-list">
      <div v-for="session in searchSessions" :key="session.id" class="session-card">
        <div class="session-meta">
          <div class="session-query">{{ session.query }}</div>
          <div class="session-submeta">
            <span>{{ $t('home.bochaResultCount', { count: session.results.length }) }}</span>
            <span v-if="session.totalEstimatedMatches !== null">
              {{ $t('home.bochaTotalMatches', { count: session.totalEstimatedMatches }) }}
            </span>
            <span v-if="session.logId">log_id: {{ session.logId }}</span>
          </div>
        </div>

        <div class="result-list">
          <label
            v-for="result in session.results"
            :key="result.id"
            class="result-item"
            :class="{ disabled: result.added || !result.summary }"
          >
            <input
              v-model="result.selected"
              type="checkbox"
              :disabled="result.added || !result.summary || isDisabled"
            />
            <div class="result-body">
              <div class="result-title-row">
                <a :href="result.url" target="_blank" rel="noreferrer" class="result-title">
                  {{ result.name || result.url }}
                </a>
                <span v-if="result.added" class="result-tag">{{ $t('home.bochaAdded') }}</span>
                <span v-else-if="!result.summary" class="result-tag muted">{{ $t('home.bochaSummaryMissing') }}</span>
              </div>
              <div class="result-meta">
                <span>{{ result.siteName || result.displayUrl || result.url }}</span>
                <span v-if="result.dateLastCrawled">{{ result.dateLastCrawled }}</span>
              </div>
              <div v-if="result.snippet" class="result-snippet">{{ result.snippet }}</div>
              <div class="result-summary">{{ result.summary || $t('home.bochaSummaryUnavailable') }}</div>
            </div>
          </label>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed, ref } from 'vue'
import { useI18n } from 'vue-i18n'
import { searchBochaWeb } from '../api/bocha'

const props = defineProps({
  loading: {
    type: Boolean,
    default: false
  }
})

const emit = defineEmits(['append-files'])
const { t } = useI18n()

const searchForm = ref({
  apiKey: '',
  query: '',
  freshness: 'noLimit',
  count: 10,
  include: '',
  exclude: ''
})

const searching = ref(false)
const searchError = ref('')
const searchSessions = ref([])

const freshnessOptions = computed(() => [
  { value: 'noLimit', label: t('home.bochaFreshnessNoLimit') },
  { value: 'oneDay', label: t('home.bochaFreshnessOneDay') },
  { value: 'oneWeek', label: t('home.bochaFreshnessOneWeek') },
  { value: 'oneMonth', label: t('home.bochaFreshnessOneMonth') },
  { value: 'oneYear', label: t('home.bochaFreshnessOneYear') }
])

const isDisabled = computed(() => props.loading || searching.value)
const canSearch = computed(() => searchForm.value.query.trim() !== '' && !isDisabled.value)
const selectedResults = computed(() =>
  searchSessions.value.flatMap(session =>
    session.results.filter(result => result.selected && !result.added && result.summary)
  )
)

const sanitizeFileName = (value) => {
  const base = (value || 'bocha-result')
    .replace(/[<>:"/\\|?*\u0000-\u001F]/g, ' ')
    .replace(/\s+/g, ' ')
    .trim()

  return (base || 'bocha-result').slice(0, 80)
}

const buildSeedContent = (result) => {
  const lines = [
    'Source: Bocha Web Search',
    `Title: ${result.name || ''}`,
    `URL: ${result.url || ''}`,
    `Site: ${result.siteName || ''}`,
    `Display URL: ${result.displayUrl || ''}`,
    `Snippet: ${result.snippet || ''}`,
    '',
    'Summary:',
    result.summary || ''
  ]

  return lines.join('\n')
}

const convertResultToFile = (result) => {
  const fileName = `${sanitizeFileName(result.name || result.siteName || 'bocha-result')}.txt`
  const file = new File([buildSeedContent(result)], fileName, { type: 'text/plain' })

  file.__bochaMeta = {
    sourceType: 'bocha',
    url: result.url,
    title: result.name
  }

  return file
}

const appendSelectedResults = () => {
  if (selectedResults.value.length === 0) return

  const files = selectedResults.value.map(convertResultToFile)
  emit('append-files', files)

  searchSessions.value.forEach(session => {
    session.results.forEach(result => {
      if (result.selected && result.summary) {
        result.added = true
        result.selected = false
      }
    })
  })
}

const runSearch = async () => {
  if (!canSearch.value) return

  searchError.value = ''
  searching.value = true

  try {
    const response = await searchBochaWeb({
      api_key: searchForm.value.apiKey.trim() || undefined,
      query: searchForm.value.query.trim(),
      freshness: searchForm.value.freshness,
      count: Number(searchForm.value.count) || 10,
      include: searchForm.value.include.trim() || undefined,
      exclude: searchForm.value.exclude.trim() || undefined
    })

    const sessionId = `bocha-${Date.now()}`
    const results = (response.data.results || []).map((result, index) => ({
      ...result,
      id: `${sessionId}-${index}`,
      selected: false,
      added: false
    }))

    searchSessions.value.unshift({
      id: sessionId,
      query: response.data.query || searchForm.value.query.trim(),
      logId: response.data.log_id || null,
      totalEstimatedMatches: response.data.total_estimated_matches ?? null,
      results
    })
  } catch (error) {
    searchError.value = error.message || t('home.bochaSearchFailed')
  } finally {
    searching.value = false
  }
}
</script>

<style scoped>
.bocha-panel {
  border: 1px solid #e6e6e6;
  background: #fafafa;
  padding: 18px;
}

.panel-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 16px;
  margin-bottom: 16px;
}

.panel-title {
  font-family: 'JetBrains Mono', monospace;
  font-size: 0.82rem;
  color: #333;
  margin-bottom: 6px;
}

.panel-desc {
  color: #666;
  font-size: 0.85rem;
  line-height: 1.6;
}

.summary-lock {
  padding: 4px 8px;
  background: #fff3ec;
  color: #c4551f;
  font-size: 0.75rem;
  white-space: nowrap;
}

.form-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 12px;
}

.field {
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.field-span-2 {
  grid-column: span 2;
}

.field-label {
  font-family: 'JetBrains Mono', monospace;
  font-size: 0.72rem;
  color: #666;
}

.text-input {
  width: 100%;
  border: 1px solid #d8d8d8;
  background: #fff;
  padding: 10px 12px;
  font-size: 0.9rem;
  outline: none;
}

.action-row {
  display: flex;
  gap: 12px;
  margin-top: 14px;
}

.search-btn,
.add-btn {
  border: 1px solid #000;
  background: #000;
  color: #fff;
  padding: 10px 16px;
  cursor: pointer;
  font-family: 'JetBrains Mono', monospace;
  font-size: 0.8rem;
}

.add-btn {
  background: #fff;
  color: #000;
}

.search-btn:disabled,
.add-btn:disabled {
  background: #ececec;
  border-color: #ececec;
  color: #888;
  cursor: not-allowed;
}

.helper-row {
  display: flex;
  justify-content: space-between;
  gap: 12px;
  margin-top: 12px;
  color: #8a8a8a;
  font-size: 0.75rem;
}

.error-box {
  margin-top: 12px;
  padding: 10px 12px;
  border: 1px solid #ffd5d5;
  background: #fff5f5;
  color: #c53030;
  font-size: 0.82rem;
}

.session-list {
  display: flex;
  flex-direction: column;
  gap: 16px;
  margin-top: 16px;
  max-height: 520px;
  overflow-y: auto;
}

.session-card {
  border: 1px solid #ececec;
  background: #fff;
  padding: 14px;
}

.session-meta {
  margin-bottom: 12px;
}

.session-query {
  font-weight: 600;
  margin-bottom: 6px;
}

.session-submeta {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
  color: #777;
  font-size: 0.75rem;
  font-family: 'JetBrains Mono', monospace;
}

.result-list {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.result-item {
  display: flex;
  align-items: flex-start;
  gap: 12px;
  padding: 12px;
  border: 1px solid #f0f0f0;
  background: #fafafa;
}

.result-item.disabled {
  opacity: 0.75;
}

.result-body {
  flex: 1;
  min-width: 0;
}

.result-title-row {
  display: flex;
  justify-content: space-between;
  gap: 12px;
  margin-bottom: 8px;
}

.result-title {
  color: #111;
  font-weight: 600;
  text-decoration: none;
}

.result-title:hover {
  color: #ff4500;
}

.result-tag {
  background: #eef7ee;
  color: #2f855a;
  padding: 2px 8px;
  font-size: 0.72rem;
  white-space: nowrap;
}

.result-tag.muted {
  background: #f5f5f5;
  color: #777;
}

.result-meta,
.result-snippet {
  color: #666;
  font-size: 0.8rem;
  margin-bottom: 8px;
}

.result-meta {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
}

.result-summary {
  color: #222;
  white-space: pre-wrap;
  line-height: 1.6;
  font-size: 0.85rem;
}

@media (max-width: 1024px) {
  .form-grid {
    grid-template-columns: 1fr;
  }

  .field-span-2 {
    grid-column: span 1;
  }

  .action-row,
  .helper-row,
  .panel-header,
  .result-title-row {
    flex-direction: column;
  }
}
</style>
